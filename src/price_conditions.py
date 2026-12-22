# -*- coding: utf-8 -*-
"""P45：条件收费识别（免费时段 / 免费入场但局部收费）。

用户 2026-12-22 要求采集器以后持续审核两类情况：
  1. period_split  —— 活动存续期间「某些时段免费、其他时段收费」
     （典型：2026-12-22 «Стеклянные браслеты Витебска» 开幕当天免费，
      其余日期 3–5 BYN）
  2. partial_paid  —— 入场免费，但进入特定场地/房间或参加特定活动要收费
     （典型：2026-12-02 «Вход свободный, а участие в мастер-классах — 5 рублей»）

本模块只负责「规则识别 + 标注」，不调用网络、不改变 is_free/price 分类，
避免破坏既有 P10/P38 行为；LLM 复核与审核账本见 price_audit.py。
"""
from __future__ import annotations

import re

from .extract import MONEY_RE, strip_non_ticket_amounts

# 泛免费信号（用于筛选候选与证据句）
FREE_RE = re.compile(
    r"(?:бесплат\w*|свободн\w*\s+вход|вход\w*\s+(?:—|-|:)?\s*(?:свободн|бесплатн)|"
    r"вход\w*\s+без\s+плат|даром|free\s+(?:entry|admission))", re.I)
# 明确「入场免费」——用于局部收费判定，尽量不放宽到「бесплатный каток」
ADMISSION_FREE_RE = re.compile(
    r"(?:вход\w*\s*(?:—|-|:)?\s*(?:свободн|бесплатн|без\s+плат)|"
    r"(?:свободн|бесплатн)\w*\s+вход|свободный\s+вход|"
    r"free\s+(?:entry|admission))", re.I)
PAID_WORD_RE = re.compile(
    r"(?:(?<!бес)платн\w*|по\s+билетам|за\s+билет|вход\s+по\s+билет|стоимост\w*|"
    r"по\s+отдельной\s+плате|дополнительн\w*\s+плат\w*)", re.I)

OPENING_RE = re.compile(
    r"(?:в\s+день\s+открыти|в\s+дни\s+открыти|в\s+первый\s+день|"
    r"в\s+день\s+премьер|на\s+открыти[ея]|на\s+премьер)", re.I)
OTHER_DAYS_RE = re.compile(
    r"(?:в\s+остальн\w*\s+дн|в\s+други\w*\s+дн|в\s+последующ\w*\s+дн|"
    r"со\s+следующ\w*\s+дн|начиная\s+со\s+следующ|после\s+открыти|"
    r"в\s+остальное\s+время|далее|дальше)", re.I)
DAY_CONTRAST_RE = re.compile(
    r"(?:по\s+будням|в\s+будни|по\s+выходным|в\s+выходные|"
    r"по\s+субботам|по\s+воскресеньям|по\s+средам|по\s+четвергам|"
    r"по\s+пятницам|по\s+понедельникам|по\s+вторникам|"
    r"кажд\w*\s+(?:сред\w*|четверг\w*|пятниц\w*|суббот\w*|"
    r"воскресень\w*|понедельник\w*|вторник\w*))", re.I)

# 入场免费时仍可能单独收费的「局部」：场地/房间/活动/服务
PARTIAL_TERM_RE = re.compile(
    r"(?:мастер[-\s]?класс\w*|мастерск\w*|лекц\w*|семинар\w*|тренинг\w*|"
    r"экскурс\w*|концерт\w*|спектакл\w*|представлен\w*|каток|прокат\w*|"
    r"коньк\w*|снаряж\w*|бассейн\w*|саун\w*|хаммам\w*|аттракцион\w*|"
    r"карусел\w*|батут\w*|игров\w*|квест\w*|фотосесс\w*|фотосъ\w*|пленэр\w*|"
    r"дегустац\w*|обед\w*|ужин\w*|завтрак\w*|буфет\w*|кафе\b|ресторан\w*|"
    r"питани\w*|напитк\w*|проживан\w*|гостиниц\w*|комнат\w*|павильон\w*|"
    r"территор\w*|шат[её]р\w*|беседк\w*|мангал\w*|барбекю|прогулочн\w*|"
    r"лодк\w*|катамаран\w*|велосипед\w*|самокат\w*|лыж\w*|сноуборд\w*|"
    r"тюбинг\w*|горк\w*|аквапарк\w*)", re.I)

KIND_LABELS = {
    "period_split": "存续期免费/收费时段不同",
    "partial_paid": "入场免费，特定场地/活动另收费",
}


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("ё", "е")).replace("\u00a0", " ").strip()


def _sentences(text):
    """按句切分；保留原文标点，去掉空句。"""
    t = _norm(text)
    if not t:
        return []
    return [s.strip() for s in re.split(r"(?<=[.!?;])\s+|\n+", t) if s.strip()]


def _has_money(text):
    stripped = strip_non_ticket_amounts(text or "")
    for m in MONEY_RE.finditer(stripped):
        try:
            if float(str(m.group(1)).replace(",", ".")) > 0:
                return True
        except (TypeError, ValueError):
            pass
    return False


def _shorten(text, limit=240):
    s = _norm(text)
    if len(s) <= limit:
        return s
    cut = s[:limit]
    for sep in (". ", "; ", ", "):
        i = cut.rfind(sep)
        if i >= limit * 0.55:
            return cut[: i + (1 if sep.startswith(".") else 0)].strip()
    return cut.rstrip(" ,;—-") + "…"


def detect(text, price=""):
    """识别条件收费。返回 {kinds:[...], evidence:str, note:str, free:bool, paid:bool}。

    规则保守：必须同时出现免费信号、收费信号（金额或 платно/по билетам），
    以及明确的时段对比（period_split）或「入场免费 + 局部项目」证据（partial_paid）。
    """
    raw = _norm(text or "")
    sents = _sentences(raw)
    free_sents = [s for s in sents if FREE_RE.search(s)]
    paid_sents = [s for s in sents if _has_money(s) or PAID_WORD_RE.search(s)]
    has_free = bool(free_sents or FREE_RE.search(raw))
    has_paid = bool(paid_sents or _has_money(raw) or PAID_WORD_RE.search(raw))
    kinds, evidence_sents = [], []

    # 1) 免费期 vs 收费期：开场日/首日 + 其余日子，或 工作日/周末 的双向对比
    day_hits = {m.group(0).lower() for m in DAY_CONTRAST_RE.finditer(raw)}
    time_contrast = bool(OTHER_DAYS_RE.search(raw)) or len(day_hits) >= 2
    if has_free and has_paid and time_contrast and (OPENING_RE.search(raw) or day_hits):
        kinds.append("period_split")
        evidence_sents += free_sents[:1] + paid_sents[:1]

    # 2) 入场免费 + 特定场地/活动/服务收费（入场免费句 + 局部收费句都要有）
    free_adm = [s for s in sents if ADMISSION_FREE_RE.search(s)]
    paid_partial = [s for s in sents
                    if (_has_money(s) or PAID_WORD_RE.search(s)) and PARTIAL_TERM_RE.search(s)]
    if has_free and has_paid and free_adm and paid_partial:
        kinds.append("partial_paid")
        evidence_sents += free_adm[:1] + paid_partial[:1]

    # 去重并保持原文顺序（按句在原文中首次出现的位置）
    uniq = []
    for s in evidence_sents:
        if s and s not in uniq:
            uniq.append(s)
    uniq.sort(key=lambda x: raw.find(x[:24]) if raw.find(x[:24]) >= 0 else 10**6)
    evidence = " ".join(uniq)[:480]
    note = _shorten(" ".join(uniq), 240) if kinds else ""
    return {"kinds": kinds, "evidence": evidence, "note": note,
            "free": has_free, "paid": has_paid}


def annotate(events):
    """给尚未有人工 price_note 的事件加规则备注；返回 [(event, info)]。原对象原地修改。"""
    hits = []
    for e in events or []:
        if not isinstance(e, dict) or e.get("price_note"):
            continue
        title = e.get("title") or e.get("t") or ""
        desc = e.get("description") or e.get("desc") or e.get("ds") or ""
        price = e.get("price") or e.get("p") or ""
        info = detect(title + "\n" + desc, price)
        if not info["kinds"]:
            continue
        e["price_note"] = info["note"]
        e["price_condition"] = ",".join(info["kinds"])
        e["price_condition_evidence"] = info["evidence"]
        e["price_condition_source"] = "rule"
        hits.append((e, info))
    return hits
