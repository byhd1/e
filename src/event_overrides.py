# -*- coding: utf-8 -*-
"""P21/P38：人工核实过的活动字段覆盖（只在 build 时覆盖展示字段，不改 event_id/时间排序键）。

来源：用户 2026-12-20 反馈 — 活动 62ca52b139063891c48a（«Как вырезанный из бумаги узор…» / «剪纸图案如何讲述一个民族的故事»）
- 展期：发布日 2026-12-17 至 2027-01-31（来源：t.me/nashkraj/106722，posted_at 2026-12-17）；
- 免费入场（is_free=1，保持）；
- 开放时间：周二–周五 12:00–19:00，周六–周日 11:00–21:00，周一闭馆。
build_site 输出 oh / ohi 字段，前端在卡片与详情弹窗优先显示（中文/英文/俄文；其它语言回退俄文原文，符合“场馆/地址/简介保留原文”）。

P38（用户 2026-12-22 反馈）：活动 974a45… 是 gck.by «Стеклянные браслеты Витебска»。
来源页写明“22 日开幕当天免费，其他日期儿童 3 / 成人 5 BYN”；该活动在 22 日举行，
因此展示为免费，并用 price_note (+76 语种表 data/price_notes_i18n.json) 说明其他日期收费。

P51（用户 2026-12-24 反馈）：活动 4521969… 是 t.me/vitebsk/18366 «Завтра на площади Победы
пройдёт праздничное мероприятие, посвящённое Рождеству»（2026-12-25，免费公共活动）。
自动抽取把正文中的“Время проведения: с 11:”粘进了标题，时间只抓到 11:00，场地为空；
这里人工修正标题/时间/场地，标为免费并保留来源原文为简介。
"""
from __future__ import annotations

import json
from pathlib import Path

OVERRIDES = {
    "62ca52b139063891c48a": {
        "start_date": "2026-12-17",
        "end_date": "2027-01-31",
        "opening_hours": "Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной",
        "opening_hours_i18n": {
            "zh": "周二至周五 12:00–19:00 · 周六至周日 11:00–21:00 · 周一闭馆",
            "en": "Tue–Fri 12:00–19:00 · Sat–Sun 11:00–21:00 · Mon closed",
            "ru": "Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной",
        },
    },
    "974a45fde275b29cf64f": {
        "is_free": 1,
        "price_note": "22 декабря — день открытия: вход бесплатный; в остальные дни 3–5 BYN",
    },
    "452196969b3e03e25257": {
        "title": "Праздничное мероприятие, посвящённое Рождеству",
        "time": "11:00–15:00, 18:00–20:00",
        "venue": "площадь Победы",
        "category": "festival",
        "is_free": 1,
        "description": "Завтра на площади Победы пройдёт праздничное мероприятие, посвящённое Рождеству. Время проведения: с 11:00 до 15:00 и с 18:00 до 20:00.",
    },
    # P62（用户 2026-12-30 反馈）：t.me/vitebsk/18436 的 7 场跨年/元旦活动为城市免费公共活动：
    # 原文未逐条写 «бесплатно»，但同频道 18465（12-30 19:20）明确 «Вход свободный»，
    # 官网节目表亦列出白天场（12:00–15:00 儿童、18:00–20:00 音乐会、12:00 马拉松）。
    # build 的价格复核会把无“免费”字样的 LLM 结果降为“未标注”，故在 build 末尾按 id 人工恢复免费。
    "5b4a1b3a1f7332798180": {"is_free": 1},
    "0e61006888c3010d85de": {"is_free": 1},
    "3f8e1f57635b82ca9df6": {"is_free": 1},
    "8122fb930ca4e3e15610": {"is_free": 1},
    "61ba92ac410968ab75b4": {"is_free": 1},
    "415c463f6901680394b8": {"is_free": 1},
    "15f8c715548cc1cad7f0": {"is_free": 1},
}

# P52（用户 2026-12-24）：区域性 Telegram 近期漏采活动人工补充清单（见 src/extra_events.json）。
# 这些活动不在自动采集库中（或首轮抓取时间晚于当前构建窗口），在 pipeline.build 最终阶段并入 events。
_EXTRA_PATH = Path(__file__).with_name("extra_events.json")


def _load_extra_events() -> list:
    try:
        data = json.loads(_EXTRA_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:  # noqa: BLE001
        return []


EXTRA_EVENTS = _load_extra_events()

_AUDIT_PATH = Path(__file__).with_name("audit_overrides.json")


def _load_audit_overrides() -> dict:
    """P22：全量审核后人工筛选的高置信字段修正（build 时应用）。"""
    try:
        a = json.loads(_AUDIT_PATH.read_text(encoding="utf-8"))
        return a.get("overrides") if isinstance(a, dict) and isinstance(a.get("overrides"), dict) else {}
    except Exception:  # noqa: BLE001
        return {}


AUDIT_OVERRIDES = _load_audit_overrides()

_DEC_PATH = Path(__file__).with_name("audit_decisions.json")


def _load_decisions() -> dict:
    """P27：人工审核导出结果 → 采纳字段 + 移出活动（hidden）清单。"""
    try:
        a = json.loads(_DEC_PATH.read_text(encoding="utf-8"))
        return a if isinstance(a, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


_DEC = _load_decisions()
DECISION_OVERRIDES = _DEC.get("approved_overrides") if isinstance(_DEC.get("approved_overrides"), dict) else {}
HIDDEN_IDS = set(_DEC.get("hidden_ids") or [])


def apply_overrides(events) -> int:
    """就地应用展示覆盖；返回命中条数。"""
    n = 0
    for e in events or []:
        eid = e.get("id")
        ov = OVERRIDES.get(eid)
        aov = AUDIT_OVERRIDES.get(eid)
        dov = DECISION_OVERRIDES.get(eid)
        hidden = eid in HIDDEN_IDS
        if not ov and not aov and not dov and not hidden:
            continue
        merged = {}
        if ov:
            merged.update(ov)
        if aov:
            merged.update(aov)
        if dov:
            merged.update(dov)
        for k, v in merged.items():
            if k == "opening_hours_i18n":
                e[k] = dict(v)
            elif k == "is_free" and isinstance(v, bool):
                # 前端筛选把 f 当 0/1/null：bool 会 String(false)="false"，导致活动从免费/收费筛选里消失
                e[k] = 1 if v else 0
            else:
                e[k] = v
        if hidden:
            e["_hidden"] = True
        n += 1
    return n
