# -*- coding: utf-8 -*-
"""P22（标准档）：用 DeepSeek Flash 对当前展示的【全部活动】做一次全量审核。

审核字段：标题 / 展期(date,start_date,end_date) / 时间或开放时间 / 价格与免费 / 分类 / 城市·场馆·地址 / 取消·改期。
- 仅报告有原文依据的明确问题；好的标题不重写；无依据不猜。
- 预算：全局 ¥10/天、¥300/月（80/100% 闸门）+ LLM 子额度 ¥3/天（含 llm_extract 已用）。
- 结果写 docs/llm-audit.json（cache / findings / days / runs）；本轮只收集问题，人工/规则确认后再应用（apply_audit.py）。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DB = ROOT / "data" / "events.db"
LEDGER = "llm-audit.json"
MODEL = "deepseek-chat"
TZ = timezone(timedelta(hours=3))
LLM_DAILY_CAP_CNY = 3.0
CATS = ["theater", "concert", "sport", "kids", "exhibition", "other", "festival", "show", "cinema", "fair",
        "excursion", "masterclass", "party", "meeting", "standup", "quiz", "lecture", "other"]
FIELDS = ("title", "date", "start_date", "end_date", "time", "opening_hours", "price", "is_free", "category", "city", "venue", "address", "cancelled", "rescheduled")


def _now():
    return datetime.now(timezone.utc)


def _today(now=None):
    return (now or _now()).astimezone(TZ).strftime("%Y-%m-%d")


def _iso(now=None):
    return (now or _now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load(name):
    try:
        return json.loads((DOCS / name).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}


def _save_ledger(a):
    raw = json.dumps(a, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for d in (DOCS, ROOT / "site"):
        d.mkdir(parents=True, exist_ok=True)
        p = d / LEDGER; tmp = p.with_suffix(".json.tmp"); tmp.write_bytes(raw); tmp.replace(p)


def _find_key():
    from .llm_extract import _find_key as fk
    return fk()


def _load_ledger():
    a = _load(LEDGER)
    if isinstance(a, dict) and a.get("schema") == 1:
        return a
    return {"schema": 1, "model": MODEL, "updated_at": None, "sub_budget_cny": LLM_DAILY_CAP_CNY,
            "days": [], "cache": {}, "findings": [], "runs": []}


def _chat(messages, key, timeout=150):
    payload = {"model": MODEL, "messages": messages, "temperature": 0, "max_tokens": 3000,
               "response_format": {"type": "json_object"}}
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 method="POST", headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                                         "User-Agent": "byevents-audit-all/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data["choices"][0]["message"]["content"], (data.get("usage") or {})


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").lower().replace("ё", "е")).strip()


def _desc_in(ev, dbrow):
    return (dbrow.get("description") or ev.get("ds") or "").strip()


SYSTEM = (
    "Ты — строгий редактор-аудитор афиши Беларуси. Тебе дан список событий с текущими полями и исходным текстом (title+description источника). "
    "Проверь КАЖДОЕ событие: заголовок, даты (date/start_date/end_date), время/часы работы, цену/бесплатность, категорию, город/площадку/адрес, отмену/перенос.\n"
    "Правила:\n"
    "1) Сообщай ТОЛЬКО о явных ошибках или пропусках, подтверждаемых исходным текстом. Не придирайся к стилю; хорошие/полные заголовки не переписывай; не выдумывай факты.\n"
    "2) Если всё корректно или в тексте недостаточно данных — не включай событие в ответ.\n"
    "3) Заголовок: если текущий — только дата/время, обрезан, CTA/«Расписание», не соответствует событию или вводит в заблуждение — предложи точный заголовок (официальная первая содержательная фраза источника, ≤120 символов).\n"
    "4) Даты: только ISO YYYY-MM-DD; относительные «завтра/сегодня» разрешай относительно posted_at (Europe/Minsk, UTC+3). «С X по Y» → start_date=X, end_date=Y; для длительных выставок date = дата окончания. «Работает по Y» + дата публикации X → start_date=X, end_date=Y, если это выставка/длительное событие. Не меняй уже верные даты.\n"
    "5) Время: конкретное начало — HH:MM. Если в тексте график работы по дням — заполни opening_hours (например «Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной») и не заполняй time. Нет времени/графика — не сообщай.\n"
    "6) Цена/бесплатность: is_free=true только если вход/участие бесплатны БЕЗ условий; если бесплатно только в определённый день или для категории — это НЕ бесплатное событие (is_free=false; поясни в what). price — кратко как в тексте («от 10 BYN», «10–15 BYN»).\n"
    "7) Категория: одна из " + ", ".join(CATS) + ". Меняй только при явном несоответствии.\n"
    "8) Город/площадка/адрес: меняй только при явной ошибке/пропуске, подтверждённом текстом.\n"
    "9) cancelled=true / rescheduled=true — только при прямом указании об отмене/переносе.\n"
    "Формат ответа: {\"issues\":[{\"id\":\"...\",\"fields\":[\"title\"],\"suggested\":{\"title\":\"...\"},\"what\":\"кратко что не так\",\"evidence\":\"точная цитата из исходного текста\",\"confidence\":0.0}]}. "
    "В suggested только поля, требующие изменения; evidence обязательна (точная цитата); confidence 0..1. Одно событие = один объект. Если проблем нет — {\"issues\":[]}."
)


def _batch_payload(events):
    items = []
    for e in events:
        items.append({
            "id": e["id"], "title": e.get("title") or e.get("t") or "",
            "date": e.get("d") or "", "start_date": e.get("sd") or "", "end_date": e.get("e") or "",
            "time": e.get("tm") or "", "opening_hours": e.get("oh") or "",
            "price": e.get("p") or "", "is_free": e.get("f"),
            "category": e.get("cat") or "", "city": e.get("c") or "", "venue": e.get("v") or "", "address": e.get("a") or "",
            "source": e.get("s") or "", "posted_at": e.get("_posted_at") or "", "description": (e.get("_desc") or "")[:1300],
        })
    return items


def run_audit(batch_size=10, max_events=700, now=None, key=None, limit_batches=None, stop_after_events=None, verbose=True):
    from .ops_cost import budget_status, price_usage
    now = now or _now(); today = _today(now)
    a = _load_ledger()
    cache = a.get("cache") if isinstance(a.get("cache"), dict) else {}
    days = {d.get("date"): d for d in (a.get("days") or []) if isinstance(d, dict) and d.get("date")}
    if today not in days:
        days[today] = {"date": today, "calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                       "total_tokens": 0, "cost_usd": 0.0, "cost_cny": 0.0, "events": 0, "issues": 0}
    # 当前展示活动 + DB 完整描述
    h = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    evs = json.loads(m.group(1)) if m else []
    con = sqlite3.connect(str(DB)); con.row_factory = sqlite3.Row
    ids = [e["id"] for e in evs if e.get("id")]
    qm = ",".join("?" * len(ids))
    dbrows = {r["id"]: dict(r) for r in con.execute(
        f"select id,title,description,posted_at,source_name,url,time,price,is_free,category,date,start_date,end_date from events where id in ({qm})", ids)} if ids else {}
    con.close()
    for e in evs:
        r = dbrows.get(e.get("id")) or {}
        e["_desc"] = _desc_in(e, r); e["_posted_at"] = (r.get("posted_at") or "")[:16] + (" +03" if r.get("posted_at") and "+" not in (r.get("posted_at") or "")[:26] else "")
        # posted_at ISO with offset already; keep clean
        e["_posted_at"] = r.get("posted_at") or ""
    # 估算已用 LLM 子额度：extraction + audit
    ext = _load("llm-extractions.json")
    ext_today = next((float(d.get("cost_cny") or 0) for d in (ext.get("days") or []) if d.get("date") == today), 0.0)
    audit_today = float(days[today].get("cost_cny") or 0.0)
    spent_llm = ext_today + audit_today

    stats = {"events": len(evs), "pending": 0, "batches": 0, "calls": 0, "new_issues": 0, "new_events": 0,
             "skipped_budget": 0, "errors": []}
    todo = []
    for e in evs:
        hh = hashlib.sha1(("|".join([str(e.get("id")), e.get("t") or "", e.get("d") or "", e.get("sd") or "", e.get("e") or "",
                                    e.get("tm") or "", e.get("p") or "", str(e.get("f")), e.get("cat") or "", e.get("c") or "",
                                    e.get("v") or "", e.get("a") or "", (e.get("_desc") or "")[:1400]])).encode("utf-8")).hexdigest()[:16]
        if hh in cache:
            continue
        e["_hash"] = hh; todo.append(e)
    todo = todo[:max_events]
    stats["pending"] = len(todo)
    if verbose:
        print(f"[audit] 当前 {len(evs)} 活动；待审核 {len(todo)}（缓存 {len(cache)}）；LLM 今日已用 ¥{spent_llm:.3f} / 子额度 ¥{LLM_DAILY_CAP_CNY}")
    key = key if key is not None else _find_key()
    if not key:
        stats["errors"].append("no DeepSeek key"); return stats
    findings = a.get("findings") if isinstance(a.get("findings"), list) else []
    seen = {(f.get("id"), f.get("hash")) for f in findings if isinstance(f, dict)}
    new_findings = []
    batches = [todo[i:i + batch_size] for i in range(0, len(todo), batch_size)]
    if limit_batches is not None:
        batches = batches[:limit_batches]
    for bi, batch in enumerate(batches):
        if stop_after_events is not None and stats["new_events"] >= stop_after_events:
            break
        # 预算闸门
        bst = budget_status(now=now)
        if not bst.get("optional_llm_allowed", True) or spent_llm + 0.05 >= LLM_DAILY_CAP_CNY:
            stats["skipped_budget"] += 1
            if verbose: print(f"[audit] 预算闸门停止：LLM 今日 ¥{spent_llm:.3f} / cap ¥{LLM_DAILY_CAP_CNY}")
            break
        items = _batch_payload(batch)
        user = "Проверь события (JSON):\n" + json.dumps(items, ensure_ascii=False)
        content = None; err = ""
        for attempt in range(3):
            try:
                content, u = _chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], key)
                break
            except Exception as e:  # noqa: BLE001
                err = str(e)[:140]; time.sleep(2 + attempt * 2)
        if content is None:
            stats["errors"].append(f"batch {bi}: {err}")
            if verbose: print(f"[audit] batch {bi} API 失败：{err}")
            continue
        stats["batches"] += 1; stats["calls"] += 1
        pr = price_usage(u, now)
        d = days[today]
        for k in ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
            d[k] = int(d.get(k) or 0) + int(u.get(k) or 0)
        d["calls"] = int(d.get("calls") or 0) + 1
        d["cost_usd"] = round(float(d.get("cost_usd") or 0) + pr["cost_usd"], 6)
        d["cost_cny"] = round(float(d.get("cost_cny") or 0) + pr["cost_cny"], 4)
        spent_llm += pr["cost_cny"]
        try:
            obj = json.loads(content)
            arr = obj.get("issues") if isinstance(obj, dict) else obj
            if not isinstance(arr, list):
                arr = []
        except Exception:  # noqa: BLE001
            m2 = re.search(r"\{.*\}", content, re.S)
            try: arr = json.loads(m2.group(0)).get("issues", []) if m2 else []
            except Exception:  # noqa: BLE001
                arr = []; stats["errors"].append(f"batch {bi} bad json")
        idmap = {x["id"]: x for x in batch}
        for it in arr:
            if not isinstance(it, dict): continue
            eid = it.get("id"); ev = idmap.get(eid)
            if not ev: continue
            iss = {"id": eid, "title": ev.get("t") or "", "date": ev.get("d") or "", "city": ev.get("c") or "",
                   "fields": it.get("fields") or list((it.get("suggested") or {}).keys()),
                   "suggested": it.get("suggested") or {}, "what": str(it.get("what") or "")[:200],
                   "evidence": str(it.get("evidence") or "")[:400], "confidence": float(it.get("confidence") or 0),
                   "ts": _iso(now), "hash": ev.get("_hash")}
            # 基本校验：证据非空、建议字段合法、confidence 合法
            iss["fields"] = [f for f in iss["fields"] if f in FIELDS]
            iss["suggested"] = {k: v for k, v in iss["suggested"].items() if k in FIELDS and v is not None and v != ""}
            if not iss["fields"] or not iss["suggested"] or not iss["evidence"] or not (0 <= iss["confidence"] <= 1):
                continue
            if (eid, ev.get("_hash")) not in seen:
                new_findings.append(iss); seen.add((eid, ev.get("_hash"))); stats["new_issues"] += 1
        for ev in batch:
            cache[ev["_hash"]] = {"ts": _iso(now), "id": ev["id"], "issues": sum(1 for x in new_findings if x["id"] == ev["id"] and x["hash"] == ev.get("_hash"))}
            stats["new_events"] += 1
            d["events"] = int(d.get("events") or 0) + 1
        findings.extend(new_findings); new_findings = []
        d["issues"] = int(d.get("issues") or 0) + sum(1 for x in findings if x.get("ts") == _iso(now) and x.get("hash") in {ev.get("_hash") for ev in batch})
        # 保存（可断点续跑）
        a["cache"] = cache; a["findings"] = findings; a["days"] = [days[k] for k in sorted(days)]; a["updated_at"] = _iso(now)
        a["sub_budget_cny"] = LLM_DAILY_CAP_CNY; a["model"] = MODEL
        runs = a.get("runs") if isinstance(a.get("runs"), list) else []
        if not runs or runs[-1].get("ts") != _iso(now):
            runs.append({"ts": _iso(now), "date": today, "target_events": stats["events"], "pending": stats["pending"],
                         "calls": stats["calls"], "new_events": stats["new_events"], "new_issues": stats["new_issues"],
                         "llm_cost_cny": round(float(days[today].get("cost_cny") or 0), 4), "done": False})
        else:
            runs[-1].update({"calls": stats["calls"], "new_events": stats["new_events"], "new_issues": stats["new_issues"],
                             "llm_cost_cny": round(float(days[today].get("cost_cny") or 0), 4)})
        a["runs"] = runs[-30:]
        a["llm_subcap_used_today_cny"] = round(spent_llm, 4)
        _save_ledger(a)
        if verbose and (bi % 5 == 0 or bi == len(batches) - 1):
            print(f"[audit] {bi + 1}/{len(batches)} 批 · 审核 {stats['new_events']} 条 · 发现 {stats['new_issues']} 项 · LLM 今日 ¥{spent_llm:.3f}")
    # 汇总
    a = _load_ledger()
    runs = a.get("runs") if isinstance(a.get("runs"), list) else []
    if runs:
        runs[-1]["done"] = (stats["new_events"] + len(cache) - stats["new_events"]) >= len(evs) or stats["new_events"] == len(todo) or stats["new_events"] > 0
    a["updated_at"] = _iso(now); a["days"] = [days[k] for k in sorted(days)]
    a["cache"] = cache; a["findings"] = findings
    a["total_audited"] = len([1 for e in evs if hashlib.sha1(("|".join([str(e.get("id")), e.get("t") or "", e.get("d") or "", e.get("sd") or "", e.get("e") or "",
                                    e.get("tm") or "", e.get("p") or "", str(e.get("f")), e.get("cat") or "", e.get("c") or "",
                                    e.get("v") or "", e.get("a") or "", (e.get("_desc") or "")[:1400]])).encode("utf-8")).hexdigest()[:16] in cache])
    a["total_events"] = len(evs)
    _save_ledger(a)
    if verbose:
        print(f"[audit] 完成：审核 {stats['new_events']}/{stats['pending']}（待审核）· 新问题 {stats['new_issues']} · 调用 {stats['calls']} · 今日 LLM ¥{spent_llm:.3f} · 已审 {a['total_audited']}/{a['total_events']}")
    return stats


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=10)
    ap.add_argument("--limit-batches", type=int, default=None)
    ap.add_argument("--max-events", type=int, default=700)
    args = ap.parse_args()
    run_audit(batch_size=args.batch_size, limit_batches=args.limit_batches, max_events=args.max_events)
