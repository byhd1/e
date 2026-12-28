# -*- coding: utf-8 -*-
"""P17（标准档 P1）：DeepSeek Flash 低置信条目二次抽取/校验。

- 只处理“规则已收进站、但缺时间/票价/场馆/地址”的 Telegram 类来源活动（附原文，不重跑全部）。
- 严格从原文抽取：输出 JSON + 原文证据；高置信（>=0.78）且证据/原文核对通过才补空字段；
  不覆盖已有值；不编造无原文依据的日期/价格；取消/改期只进 watch 提醒，不自动删除。
- 预算：先用 ops_cost.budget_status()（¥10/天、¥300/月，80%/100%）；另设 LLM 子额度 ¥3/天；
  达到任一上限即停止调用。每次实际 token usage 记入 docs/llm-extractions.json，并合并进运营成本账本。
- 缓存：同一活动（id+title+desc+date+缺失字段）哈希只调用一次；重复运行不重复花钱。
- 审计：docs/llm-extractions.json 保留 cache / applied / watch / days（月度不裁剪）。
"""
from __future__ import annotations

import hashlib
import json
import threading
import os
import re
import sqlite3
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "events.db"
DOCS = ROOT / "docs"
SITE = ROOT / "site"
LEDGER = "llm-extractions.json"
TZ = timezone(timedelta(hours=3))
MODEL = "deepseek-chat"
LLM_DAILY_CAP_CNY = 3.0
CONF_MIN = 0.78
USAGE = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0,
         "prompt_cache_miss_tokens": 0, "total_tokens": 0}
_USAGE_LOCK = threading.Lock()


def usage_totals():
    return dict(USAGE)


def reset_usage():
    for k in USAGE:
        USAGE[k] = 0


def _now():
    return datetime.now(timezone.utc)


def _today(now=None):
    return (now or _now()).astimezone(TZ).strftime("%Y-%m-%d")


def _iso(now=None):
    return (now or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _find_key(cfg=None):
    cfg = cfg or {}
    tr = (cfg.get("settings") or {}).get("translation") or cfg
    key = (tr.get("deepseek_api_key") or "").strip()
    if key:
        return key
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    for name in ("deepseek_key.txt", ".deepseek_key"):
        p = ROOT / "config" / name
        try:
            if p.is_file():
                k = p.read_text(encoding="utf-8").strip()
                if k:
                    return k
        except Exception:  # noqa: BLE001
            pass
    return ""


def _chat(messages, key, base="https://api.deepseek.com", model=MODEL, timeout=90, max_tokens=2500):
    payload = {"model": model, "messages": messages, "temperature": 0, "max_tokens": int(max_tokens or 2500),
               "response_format": {"type": "json_object"}}
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 method="POST", headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                                        "User-Agent": "byevents-llm-extract/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    u = data.get("usage") or {}
    with _USAGE_LOCK:
        USAGE["calls"] += 1
        for k in ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
            USAGE[k] += int(u.get(k) or 0)
    return data["choices"][0]["message"]["content"], u


def _load_ledger():
    for p in (DOCS / LEDGER, SITE / LEDGER):
        try:
            a = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(a, dict) and a.get("schema") == 1:
                return a
        except Exception:  # noqa: BLE001
            pass
    return {"schema": 1, "model": MODEL, "updated_at": None, "sub_budget_cny": LLM_DAILY_CAP_CNY,
            "days": [], "cache": {}, "applied": [], "watch": [], "runs": []}


def _save_ledger(a):
    raw = json.dumps(a, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for d in (DOCS, SITE):
        d.mkdir(parents=True, exist_ok=True)
        p = d / LEDGER; tmp = p.with_suffix(".json.tmp"); tmp.write_bytes(raw); tmp.replace(p)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").lower().replace("ё", "е")).strip()


def _evidence_has(evidence, desc, needle):
    if not needle:
        return False
    n = _norm(needle)
    if re.fullmatch(r"[\d:.,\- ]+", n):
        pat = r"(?<![\d:.,])" + re.escape(n) + r"(?![\d:.,])"
        return bool(re.search(pat, _norm(desc)) or (bool(evidence) and re.search(pat, _norm(evidence))))
    return n in _norm(desc) or (bool(evidence) and n in _norm(evidence))


def _norm_price(raw, desc, evidence, is_free_flag=False):
    """从 LLM 输出价格归一；仅当数字/免费词在原文或证据里出现才接受。返回 (price, is_free) 或 (None,None)。"""
    raw = str(raw or "").strip()
    ev_ok = _norm(evidence)
    low_desc = _norm(desc) + " " + ev_ok
    # 免费：必须明确“入场/参与免费”，且不能是“免费 каток/прокат”或仅某时段免费
    admission = re.compile(
        r"(вход\s+(?:будет\s+)?(?:свободн|бесплатн)|свободный\s+вход|вход\s*[:—\-]?\s*(?:свободн|бесплатн)|"
        r"участие[^.]{0,40}бесплатн|бесплатн\w*\s+(?:каток|посещение|вход)|бесплатно\s+покататься|"
        r"вход\s+и\s+прокат\s+коньков\s+будут\s+бесплатн|вход\s+свободный|free\s+(?:admission|entry))")
    free_intent = bool(re.search(r"(бесплат|вход\s+свобод|свободн\w*\s+вход|free\s+(?:admission|entry))", _norm(raw))) or bool(is_free_flag)
    if free_intent and admission.search(low_desc) and "в этот день" not in low_desc:
        return "", 1
    nums = re.findall(r"\d+(?:[.,]\d{1,2})?", raw)
    if not nums:
        return None, None
    # 原文需出现价格数字（或证据里出现）
    if not any(_evidence_has(evidence, desc, x) for x in nums):
        return None, None
    vals = []
    for x in nums[:4]:
        try:
            vals.append(float(x.replace(",", ".")))
        except Exception:  # noqa: BLE001
            pass
    if not vals:
        return None, None
    vals = sorted(set(v for v in vals if 0 < v < 100000))
    if not vals:
        return None, None
    if len(vals) >= 2 and re.search(r"[–—\-]|до", raw):
        return f"{vals[0]:.2f}–{vals[-1]:.2f} BYN", 0
    if len(vals) == 1:
        if re.search(r"от\b|from\b", raw, re.I):
            return "от " + (f"{vals[0]:.2f}" if vals[0] % 1 else str(int(vals[0]))).replace(".", ","), 0
        return f"{vals[0]:.2f} BYN", 0
    return None, None


def _venue_supported(evidence, desc, venue):
    """场馆名可能有格变化（Дом Кино / в Доме Кино）：精确匹配或各词前 4 字符词干命中。"""
    if _evidence_has(evidence, desc, venue):
        return True
    low = _norm(desc + " " + (evidence or ""))
    words = low.split()
    stems = [t[:4] for t in _norm(venue).split() if len(t) >= 3]
    return bool(stems) and all(any(w.startswith(s) for w in words) for s in stems)


def _parse_time(raw, desc, evidence):
    raw = (raw or "").strip()
    m = re.match(r"^([01]?\d|2[0-3]):([0-5]\d)$", raw)
    if not m:
        return None
    hhmm = f"{int(m.group(1)):02d}:{m.group(2)}"
    if _evidence_has(evidence, desc, hhmm) or _evidence_has(evidence, desc, raw):
        return hhmm
    return None


def _call_items(batch, key):
    """batch: [{id, title, city, date, time, price, venue, desc}] → list of parsed items."""
    lines = []
    for it in batch:
        lines.append({"id": it["id"], "title": it["title"], "city": it["city"], "date": it["date"],
                      "existing_time": it.get("time") or "", "existing_price": it.get("price") or "",
                      "existing_venue": it.get("venue") or "", "existing_address": it.get("address") or "",
                      "description": (it.get("desc") or "")[:1100]})
    system = (
        "Ты — аккуратный редактор афиши Беларуси. По ТОЛЬКО приведённому тексту (title+description) извлеки недостающие поля события. "
        "Ничего не придумывай: если в тексте нет явного времени/цены/места — верни null. "
        "Для каждого id верни объект: {id, time: 'HH:MM'|null (только явное время начала, не диапазон/не часы работы), "
        "price: строка|'Бесплатно'|null (только явно указанная цена; 'от X' или 'X–Y BYN'), "
        "is_free: true|false|null (true только если явно вход свободный/бесплатно без условий), "
        "venue: строка|null, address: строка|null, "
        "cancelled: true|false (только если прямо сказано отмена/не состоится), rescheduled: true|false (прямо сказано перенос/отложено), "
        "category: одна из concert|theater|exhibition|festival|fair|cinema|excursion|masterclass|kids|sport|party|standup|quiz|show|meeting|other, "
        "confidence: 0..1, evidence: короткая цитата из текста, подтверждающая извлечённые поля}. "
        "address указывай с типом улицы и номером дома (например «ул. Кульман, 1/8»); если в тексте только деревня/район без улицы — оставь null. "
        "Особое внимание: если в тексте встречаются «Стоимость билета», «Цена», «руб.», «BYN», «вход свободный», «бесплатно» — обязательно извлеки price (строкой с числом, например «25 BYN» или «от 10 BYN») и is_free. "
        "Верни JSON: {\"items\": [...]} — по одному на каждый id, в том же порядке."
    )
    user = "Тексты событий (JSON):\n" + json.dumps(lines, ensure_ascii=False)
    content, u = _chat([{"role": "system", "content": system}, {"role": "user", "content": user}], key)
    try:
        obj = json.loads(content)
        arr = obj.get("items") if isinstance(obj, dict) else obj
        if not isinstance(arr, list):
            return []
        return arr
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}", content, re.S)
        if not m:
            return []
        try:
            obj = json.loads(m.group(0)); return obj.get("items") or []
        except Exception:  # noqa: BLE001
            return []


def run_extraction(db_path=None, max_items=80, now=None, verbose=True, key=None, model=MODEL,
                   llm_cap=LLM_DAILY_CAP_CNY, dry_run=False, fetch_site=True):
    """主入口：从 site events 里挑 Telegram 类缺字段条目 → LLM → 保守应用 + 审计。返回统计。"""
    from .ops_cost import budget_status, price_usage
    now = now or _now(); today = _today(now)
    stats = {"candidates": 0, "batches": 0, "calls": 0, "applied_time": 0, "applied_price": 0, "applied_free": 0,
             "applied_venue": 0, "applied_address": 0, "watch": 0, "skipped_budget": 0, "errors": []}
    a = _load_ledger()
    cache = a.get("cache") if isinstance(a.get("cache"), dict) else {}
    days = {d.get("date"): d for d in (a.get("days") or []) if isinstance(d, dict) and d.get("date")}
    if today not in days:
        days[today] = {"date": today, "calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                       "total_tokens": 0, "cost_usd": 0.0, "cost_cny": 0.0, "applied": 0}
    llm_spent_today = float(days[today].get("cost_cny") or 0.0)
    # 读 site events（只看当前真正展示的活动）与 DB 描述
    site_html = ""
    if fetch_site:
        for p in (SITE / "index.html", DOCS / "index.html"):
            try:
                site_html = p.read_text(encoding="utf-8"); break
            except Exception:  # noqa: BLE001
                pass
    site_events = []
    if site_html:
        m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', site_html, re.S)
        if m:
            try: site_events = json.loads(m.group(1))
            except Exception:  # noqa: BLE001
                site_events = []
    dbp = Path(db_path or DB)
    if not dbp.exists() or not site_events:
        return stats
    con = sqlite3.connect(str(dbp)); con.row_factory = sqlite3.Row
    try:
        ids = [e.get("id") for e in site_events if e.get("id")]
        qmarks = ",".join("?" * len(ids))
        dbrows = {r["id"]: dict(r) for r in con.execute(
            f"select id,title,description,source_name,city,venue,address,date,end_date,time,price,is_free,category,url from events where id in ({qmarks})", ids)} if ids else {}
        cand = []
        for e in site_events:
            r = dbrows.get(e.get("id")) or {}
            src = r.get("source_name") or ""
            if not any(k in src for k in ("Telegram", "новости", "Наш край", "города")):
                continue
            is_free_now = bool(e.get("f")) or int(r.get("is_free") or 0) == 1
            miss = (not (e.get("tm") or "").strip()) or ((not (e.get("p") or "").strip()) and not is_free_now) or (not (e.get("v") or "").strip()) or (not (e.get("a") or "").strip())
            desc = (r.get("description") or "").strip()
            if not miss or len(desc) < 40:
                continue
            h = hashlib.sha1(("|".join([str(e.get("id")), e.get("t") or "", desc[:1400], e.get("d") or "", e.get("tm") or "", e.get("p") or "", e.get("v") or "", e.get("a") or "", "f" if is_free_now else ""])).encode("utf-8")).hexdigest()[:16]
            if h in cache:  # 已处理（同一描述/字段状态）→ 不重复调用
                continue
            cand.append({"id": e.get("id"), "title": e.get("t") or r.get("title") or "", "city": e.get("c") or r.get("city") or "",
                         "date": e.get("d") or r.get("date") or "", "time": e.get("tm") or "", "price": e.get("p") or "",
                         "venue": e.get("v") or "", "address": e.get("a") or "", "desc": desc, "hash": h,
                         "source": src, "url": e.get("u") or r.get("url") or "", "is_free": is_free_now})
        stats["candidates"] = len(cand)
        cand = cand[:max_items]
        key = key if key is not None else _find_key()
        if not key:
            stats["errors"].append("no DeepSeek key")
            if verbose:
                print("[llm] no key; skip")
            return stats
        applied = a.get("applied") if isinstance(a.get("applied"), list) else []
        watch = a.get("watch") if isinstance(a.get("watch"), list) else []
        BATCH = 5
        for i in range(0, len(cand), BATCH):
            # 预算闸门：全局（¥10/天、¥300/月，80%/100%）+ LLM 子额度 ¥3/天
            st = budget_status(now=now)
            if (not st.get("optional_llm_allowed")) or llm_spent_today >= llm_cap:
                stats["skipped_budget"] += 1; break
            batch = cand[i:i + BATCH]
            try:
                items = _call_items(batch, key)
                stats["batches"] += 1; stats["calls"] += 1
            except Exception as e:  # noqa: BLE001
                stats["errors"].append(f"api {str(e)[:100]}"); break
            # usage → 成本 & LLM 子额度
            u = usage_totals(); du = {k: u[k] for k in u}  # 本次累计→按增量处理
            # 重新用本次调用前后差：简单用最近一次 _chat 的 usage 无法取，改为按总增量累计
            # （调用后重新读 USAGE，累计到 days；batch 内多次调用仅一次）
            # 用全局 USAGE 与上次已计入值做差
            prev = a.get("_usage_seen") or {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0, "total_tokens": 0}
            delta = {k: max(0, int(USAGE.get(k, 0)) - int(prev.get(k, 0))) for k in ("calls", "prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens")}
            pr = price_usage(delta, now); llm_spent_today += pr["cost_cny"]
            d = days[today]
            for k in ("calls", "prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
                d[k] = int(d.get(k) or 0) + delta[k]
            d["cost_usd"] = round(float(d.get("cost_usd") or 0) + pr["cost_usd"], 6)
            d["cost_cny"] = round(float(d.get("cost_cny") or 0) + pr["cost_cny"], 4)
            a["_usage_seen"] = usage_totals()
            by_id = {it.get("id"): it for it in items if isinstance(it, dict) and it.get("id")}
            for c in batch:
                it = by_id.get(c["id"]) or {}
                conf = float(it.get("confidence") or 0)
                ev = str(it.get("evidence") or "").strip()
                desc = c["desc"]
                changes = {}
                wflag = None
                # 取消/改期：只进 watch 提醒；需原文关键词
                low = _norm(desc + " " + c["title"])
                if it.get("cancelled") and re.search(r"(отмен|не состоится|аннулир|не пройдет)", low) and ev and _norm(ev)[:8] in _norm(desc + " " + ev):
                    wflag = "cancelled"
                elif it.get("rescheduled") and re.search(r"(перенос|перенес|отложен)", low):
                    wflag = "rescheduled"
                if wflag and conf >= 0.6:
                    rec = {"id": c["id"], "title": c["title"], "date": c["date"], "city": c["city"], "url": c["url"],
                           "kind": wflag, "evidence": ev[:200], "confidence": conf, "ts": _iso(now)}
                    watch = [w for w in watch if w.get("id") != c["id"] or w.get("kind") != wflag] + [rec]
                    stats["watch"] += 1
                if conf >= CONF_MIN:
                    if not (c["time"] or "").strip():
                        t = _parse_time(it.get("time"), desc, ev)
                        if t:
                            changes["time"] = (None, t); stats["applied_time"] += 1
                    if not (c["price"] or "").strip() and not c.get("is_free"):
                        prc, isf = _norm_price(it.get("price") or ("Бесплатно" if it.get("is_free") else ""), desc, ev, bool(it.get("is_free")))
                        if isf == 1:
                            changes["is_free"] = (0, 1); stats["applied_free"] += 1
                        elif prc:
                            changes["price"] = (None, prc); stats["applied_price"] += 1
                    if not (c["venue"] or "").strip():
                        v = str(it.get("venue") or "").strip()
                        if 3 <= len(v) <= 90 and _venue_supported(ev, desc, v):
                            changes["venue"] = (None, v); stats["applied_venue"] += 1
                    if not (c["address"] or "").strip():
                        ad = str(it.get("address") or "").strip()
                        if 4 <= len(ad) <= 90 and _evidence_has(ev, desc, ad):
                            try:
                                from .venue_addresses import is_valid_address
                                if not is_valid_address(ad):
                                    for pref in ("ул. ", "пр. ", "пер. ", "бул. ", "ш. "):
                                        if is_valid_address(pref + ad):
                                            ad = pref + ad
                                            break
                                if is_valid_address(ad):
                                    changes["address"] = (None, ad); stats["applied_address"] += 1
                            except Exception:  # noqa: BLE001
                                pass
                if changes and not dry_run:
                    sets = ", ".join(f"{k}=?" for k in changes)
                    cur = con.execute(f"update events set {sets} where id=?", [v[1] for v in changes.values()] + [c["id"]])
                    if cur.rowcount > 0:
                        days[today]["applied"] = int(days[today].get("applied") or 0) + 1
                        for fld, (old, new) in changes.items():
                            applied.append({"id": c["id"], "title": c["title"], "date": c["date"], "city": c["city"], "field": fld,
                                            "old": old, "new": new, "confidence": conf, "evidence": ev[:240], "ts": _iso(now)})
                cache[c["hash"]] = {"ts": _iso(now), "confidence": conf, "changes": {k: v[1] for k, v in changes.items()},
                                    "watch": wflag, "evidence": ev[:200]}
            con.commit()
            time.sleep(0.4)
        if not dry_run:
            con.commit()
        # 修剪 cache（保留最近 400 条）
        if len(cache) > 400:
            for k in list(cache.keys())[:-400]:
                cache.pop(k, None)
        a["cache"] = cache
        a["applied"] = applied[-600:]
        a["watch"] = watch[-200:]
        a["days"] = [days[k] for k in sorted(days)]
        a["updated_at"] = _iso(now)
        a["model"] = model
        a["sub_budget_cny"] = llm_cap
        # 记录每次运行摘要（保留最近 120 次）
        runs = a.get("runs") if isinstance(a.get("runs"), list) else []
        runs.append({"ts": _iso(now), "date": today, **{k: stats[k] for k in ("candidates", "calls", "applied_time", "applied_price", "applied_free", "applied_venue", "applied_address", "watch", "skipped_budget")}, "llm_cost_cny": round(float(days[today].get("cost_cny") or 0), 4)})
        a["runs"] = runs[-120:]
        a.pop("_usage_seen", None)
        if not dry_run:
            _save_ledger(a)
        if verbose:
            print(f"[llm] 候选 {stats['candidates']} · 调用 {stats['calls']} · 补时 {stats['applied_time']} · 补价 {stats['applied_price']} · 免费标 {stats['applied_free']} · 场馆 {stats['applied_venue']} · 地址 {stats['applied_address']} · watch {stats['watch']} · LLM 今日 ¥{llm_spent_today:.3f}")
    finally:
        con.close()
    return stats


if __name__ == "__main__":
    reset_usage()
    run_extraction()
