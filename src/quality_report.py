# -*- coding: utf-8 -*-
"""P17（标准档）：数据质量指标 + 取消/改期 7 天回查 + 黄金样本（docs/quality.json）。

- 覆盖率：基于当前 site/index.html 的 events-data（时间/票价/场馆/地址/城市），对照目标（时间 90%、票价 85%、场馆 97%、地址 98%）。
- 来源健康：DB sources_meta 的 last_ok / last_error（如 mdrama.by 偶发断连）。
- LLM 二次抽取：读 docs/llm-extractions.json（calls / cost / applied / watch / 缓存）。
- 取消/改期：① LLM watch；② 活跃活动标题+描述关键词；③ 未来 7 天活动官网详情页回查（最多 25 个非票务外链，失败跳过）。
- 黄金样本：确定性抽 30 条分层活动（data/golden-sample.json → docs/site），供人工抽检建立准确率基线。
- 已有反馈：活动卡片 ⚑ → mailto leimo724@gmail.com（前端已有，无需新服务）。
"""
from __future__ import annotations

import json
import os
import random
import re
import sqlite3
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = ROOT / "site"
TZ = timezone(timedelta(hours=3))
TARGETS = {"time": 90.0, "price": 85.0, "venue": 97.0, "address": 98.0}
WATCH_RE = re.compile(
    r"(мероприятие\s+отменено|концерт\s+отмен[её]н|спектакль\s+отмен[её]н|праздник\s+отмен[её]н|"
    r"показ\s+отмен[её]н|отмена\s+(?:мероприятия|концерта|спектакля|праздника|показа)|"
    r"не\s+состоится|перенес[её]н[оа]?\s+на|перенос\s+(?:мероприятия|концерта|спектакля)\s+на)", re.I)
NEG_RE = re.compile(r"(не\s+отменя|не\s+перенос|без\s+перенос|если\s+.*перенос)", re.I)


def _now():
    return datetime.now(timezone.utc)


def _iso(now=None):
    return (now or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def _write_json(name, obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for d in (DOCS, SITE):
        d.mkdir(parents=True, exist_ok=True)
        p = d / name; tmp = p.with_suffix(p.suffix + ".tmp"); tmp.write_bytes(raw); tmp.replace(p)


def _fetch(url, timeout=9.0):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
                                              "Accept-Language": "ru-RU,ru;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def _detail_watch(events, dbrows, today, now, max_pages=25):
    """未来 7 天活动官网详情页回查取消/改期（跳过票务/megavenue/Telegram 链接）。"""
    out = []; tried = 0
    limit = (datetime.strptime(today, "%Y-%m-%d").date() + timedelta(days=7)).isoformat()
    skip = ("ticketpro.by", "megavenue.by", "t.me/", "bezkassira.by", "instagram.com", "vk.com")
    for e in sorted(events, key=lambda x: x.get("d") or ""):
        if tried >= max_pages:
            break
        d = e.get("d") or ""
        if not d or d > limit or d < today:
            continue
        url = e.get("u") or ""
        if not url.startswith("http") or any(s in url for s in skip):
            continue
        tried += 1
        try:
            html = _fetch(url)
            txt = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S))
            txt = re.sub(r"<[^>]+>", " ", txt)
            m = WATCH_RE.search(txt)
            if m and not NEG_RE.search(txt[max(0, m.start() - 60):m.end() + 60]):
                kind = "cancelled" if re.search(r"отмен|не\s+состоится", m.group(0), re.I) else "rescheduled"
                out.append({"id": e.get("id"), "title": e.get("t"), "date": d, "city": e.get("c"), "url": url,
                            "kind": kind, "evidence": txt[max(0, m.start() - 80):m.end() + 120][:240],
                            "source": "detail_page", "ts": _iso(now)})
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.12)
    return out, tried


def make_golden(events, now=None):
    """确定性分层抽 30 条黄金样本（按城市/类别轮转），当前抽取结果作为待核对基线（非人工真值）。"""
    rng = random.Random(20261220)
    by = {}
    for e in events:
        by.setdefault((e.get("c") or "?", e.get("cat") or "other"), []).append(e)
    keys = sorted(by.keys(), key=lambda k: (-len(by[k]), k))
    for k in keys:
        rng.shuffle(by[k])
    picked = []; idx = 0
    while len(picked) < 30 and any(by.values()):
        for k in keys:
            if by[k] and len(picked) < 30:
                picked.append(by[k].pop())
        idx += 1
    return {"schema": 1, "generated_at": _iso(now), "note": "确定性分层 30 条；字段为当前自动抽取结果（待人工核对，非人工真值）；核对时可标出 time/price/venue/address 是否正确。",
            "fields": ["id", "title", "date", "time", "price", "city", "venue", "address", "category", "source", "url"],
            "items": [{"id": e.get("id"), "title": e.get("t"), "date": e.get("d"), "time": e.get("tm") or "", "price": e.get("p") or "",
                       "city": e.get("c") or "", "venue": e.get("v") or "", "address": e.get("a") or "",
                       "category": e.get("cat") or "", "source": e.get("s") or "", "url": e.get("u") or ""} for e in picked]}


def update_quality(root=None, now=None, fetch_watch=True, verbose=True):
    root = Path(root or ROOT); now = now or _now(); today = now.astimezone(TZ).strftime("%Y-%m-%d")
    site = root / "site" / "index.html"
    q = {"schema": 1, "updated_at": _iso(now), "today": today, "targets": TARGETS}
    events = []
    try:
        h = site.read_text(encoding="utf-8")
        m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
        if m:
            events = json.loads(m.group(1))
    except Exception:  # noqa: BLE001
        pass
    n = len(events)
    cov = {}
    for key, field in (("time", "tm"), ("price", "p"), ("venue", "v"), ("address", "a"), ("city", "c")):
        k = sum(1 for e in events if (e.get(field) or "").strip())
        cov[key] = {"n": k, "total": n, "pct": round(k / n * 100, 1) if n else 0.0, "target": TARGETS.get(key)}
    q["events"] = n; q["coverage"] = cov
    # 缺价/缺时来源 top
    for key, field in (("missing_price_by_source", "p"), ("missing_time_by_source", "tm")):
        c = {}
        for e in events:
            if not (e.get(field) or "").strip():
                c[e.get("s") or "?"] = c.get(e.get("s") or "?", 0) + 1
        q[key] = [{"source": k, "n": v} for k, v in sorted(c.items(), key=lambda kv: -kv[1])[:8]]
    # 来源健康
    try:
        con = sqlite3.connect(str(root / "data" / "events.db")); con.row_factory = sqlite3.Row
        sm = [dict(r) for r in con.execute("select source_id,name,last_ok,last_error,fetched,kept,total from sources_meta")]
        con.close()
        failed = [{"source_id": s["source_id"], "name": s["name"], "error": (s["last_error"] or "")[:160]} for s in sm if not s["last_ok"]]
        q["sources"] = {"total": len(sm), "healthy": len(sm) - len(failed), "failed": failed}
    except Exception as _e:  # noqa: BLE001
        q["sources"] = {"total": 0, "healthy": 0, "failed": [], "error": str(_e)[:120]}
    # LLM 账本
    llm = _read_json(root / "docs" / "llm-extractions.json", {}) or {}
    ld = {}
    for d in (llm.get("days") or []):
        if d.get("date") == today:
            ld = d
    applied = llm.get("applied") or []
    fields = {}
    for x in applied:
        fields[x.get("field")] = fields.get(x.get("field"), 0) + 1
    q["llm"] = {"model": llm.get("model") or "deepseek-chat", "calls_today": ld.get("calls", 0), "tokens_today": ld.get("total_tokens", 0),
                "cost_cny_today": ld.get("cost_cny", 0.0), "sub_budget_cny": llm.get("sub_budget_cny", 3.0),
                "applied_total": len(applied), "applied_by_field": fields, "cache": len(llm.get("cache") or {}),
                "last_run": (llm.get("runs") or [{}])[-1] if llm.get("runs") else {}, "recent_applied": applied[-8:]}
    # watch：LLM + 描述关键词 + 详情页回查
    watch = list(llm.get("watch") or [])
    try:
        con = sqlite3.connect(str(root / "data" / "events.db")); ids = [e.get("id") for e in events if e.get("id")]
        dbrows = {}
        if ids:
            qm = ",".join("?" * len(ids))
            dbrows = {r[0]: (r[1] or "") for r in con.execute(f"select id,description from events where id in ({qm})", ids)}
        con.close()
        for e in events:
            blob = (e.get("t") or "") + " " + dbrows.get(e.get("id"), "")
            m = WATCH_RE.search(blob)
            if m and not NEG_RE.search(blob[max(0, m.start() - 60):m.end() + 60]):
                kind = "cancelled" if re.search(r"отмен|не\s+состоится", m.group(0), re.I) else "rescheduled"
                watch.append({"id": e.get("id"), "title": e.get("t"), "date": e.get("d"), "city": e.get("c"), "url": e.get("u"),
                              "kind": kind, "evidence": blob[max(0, m.start() - 60):m.end() + 100][:240], "source": "description", "ts": _iso(now)})
    except Exception:  # noqa: BLE001
        dbrows = {}
    tried = 0
    if fetch_watch and events:
        try:
            w2, tried = _detail_watch(events, dbrows, today, now); watch += w2
        except Exception:  # noqa: BLE001
            pass
    # 去重（同 id+kind）
    seen = set(); ww = []
    for w in watch:
        k = (w.get("id"), w.get("kind"))
        if k in seen:
            continue
        seen.add(k); ww.append(w)
    q["watch"] = ww[:100]; q["watch_checked"] = {"detail_pages": tried, "description": True, "llm": True}
    q["feedback"] = {"email": "leimo724@gmail.com", "note": "活动卡片/详情已有 ⚑ 举报/反馈按钮（mailto，预填活动标题/日期/城市/来源/URL）；无需新服务。"}
    q["budget"] = (_read_json(root / "docs" / "ops-costs.json", {}) or {}).get("budget_status") or {}
    # 黄金样本
    try:
        gp = root / "docs" / "golden-sample.json"
        g = _read_json(gp)
        if not g or (g.get("generated_at") or "")[:10] != today or len(g.get("items") or []) != 30:
            g = make_golden(events, now); _write_json("golden-sample.json", g)
        q["golden"] = {"file": "golden-sample.json", "count": len(g.get("items") or []), "generated_at": g.get("generated_at"), "note": g.get("note")}
    except Exception as _e:  # noqa: BLE001
        q["golden"] = {"file": "golden-sample.json", "count": 0, "error": str(_e)[:100]}
    _write_json("quality.json", q)
    if verbose:
        print(f"[quality] {n} 活动 · 时间 {cov['time']['pct']}% · 票价 {cov['price']['pct']}% · 场馆 {cov['venue']['pct']}% · 地址 {cov['address']['pct']}% · 来源 {q['sources']['healthy']}/{q['sources']['total']} · LLM 今日 {q['llm']['calls_today']} 次 ¥{q['llm']['cost_cny_today']} · watch {len(q['watch'])} · 黄金样本 {q['golden']['count']}")
    return q


if __name__ == "__main__":
    update_quality()
