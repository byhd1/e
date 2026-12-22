# -*- coding: utf-8 -*-
"""P45：条件收费的持续审核（规则 + DeepSeek 复核 + 审核账本）。

在每次 `pipeline.build` 末尾（展示覆盖之后、render 之前）调用：
  * 规则层（price_conditions.annotate）：永久开启、零成本、确定性；
  * LLM 层：对所有「带免费信号」的当前活动做两类条件收费复核（period_split /
    partial_paid），按内容哈希缓存——以后每次采集只复核新增/改动过的活动；
  * 命中且经证据校验的活动自动写入 price_note（俄文），前端沿用 P38 的
    `pn` / `pni` / `price-note` 展示（有 P38 多语表的仍优先用人工译文）；
  * 账本 `docs/price-audit.json`（同时写 site/）保存本次规则命中、人工备注、
    LLM 复核缓存、两问结果与每日调用成本；不修改已有的 `docs/llm-audit.json`。
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import llm_extract
from . import ops_cost
from .price_conditions import (
    FREE_RE, ADMISSION_FREE_RE, PARTIAL_TERM_RE, OPENING_RE, OTHER_DAYS_RE,
    DAY_CONTRAST_RE, annotate as _annotate_rules, detect as _detect)

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = ROOT / "site"
LEDGER = "price-audit.json"
TZ = timezone(timedelta(hours=3))
VERSION = "p45.1"
BATCH = 10
MAX_NEW_PER_RUN = 140          # 单次构建最多复核这么多条（新活动多时逐次补齐）
LLM_DAILY_CAP_CNY = 2.0        # 独立子额度；仍是可选调用，预算不足自动跳过
CONF_MIN = 0.60
MAX_DESC = 950

_SYSTEM = (
    "Ты — аккуратный аудитор афиши Беларуси. Для каждого события по title и description "
    "проверь ТОЛЬКО два вопроса и не оценивай другие поля.\n"
    "A) period — в период действия события есть И бесплатные, И платные дни/часы? "
    "Например: «в день открытия бесплатно, в остальные дни 3–5 руб.»; "
    "«по будням бесплатно, по выходным 100 руб.»; «в первый день вход свободный, далее по билетам».\n"
    "B) partial — вход/входной билет бесплатный, но за отдельные площадки, комнаты, "
    "мастер-классы, экскурсии, услуги или прокат нужно платить? "
    "Например: «Вход свободный, а участие в мастер-классах — 5 рублей с человека».\n"
    "НЕ считай: бесплатный вход только для отдельных категорий (дети, именинники, студенты); "
    "полностью бесплатное событие, где упоминаются призы или сувениры; платное событие, "
    "где бесплатно только детям; бесплатные аттракционы при платном входе; просто слово "
    "«бесплатно» без денег/платности; обычную цену без бесплатного периода.\n"
    "Ничего не выдумывай. evidence — короткая дословная цитата из title/description "
    "(не короче 8 символов), подтверждающая условие. note — короткая русская фраза "
    "(до 160 символов) для посетителя: что именно бесплатно и когда/где платно; только факты из текста.\n"
    "Верни строго JSON: {\"items\":[{\"id\":\"...\",\"period\":false,\"partial\":false,"
    "\"confidence\":0.0,\"evidence\":\"\",\"note\":\"\"}]} — по одному на каждый id, в том же порядке."
)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("ё", "е")).strip().lower()


def _today(now):
    return now.astimezone(TZ).strftime("%Y-%m-%d")


def _iso(now):
    return now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now():
    return datetime.now(timezone.utc)


def _title(e):
    return e.get("title") or e.get("t") or ""


def _desc(e):
    return e.get("description") or e.get("desc") or e.get("ds") or ""


def _ev_text(e):
    return _title(e) + "\n" + _desc(e)


def _hash(e):
    # 仅用语义值（兼容 DB 事件 dict 与已构建的 site 行），避免字段名不同导致重复 LLM 调用
    raw = "|".join([
        str(e.get("id") or ""), _title(e), _desc(e),
        str(e.get("price") or e.get("p") or ""),
        str(e.get("date") or e.get("d") or ""),
        str(e.get("start_date") or e.get("sd") or ""),
        str(e.get("end_date") or e.get("ed") or ""),
        str(e.get("is_free") if e.get("is_free") is not None else e.get("f")),
    ])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def _load_ledger():
    for p in (DOCS / LEDGER, SITE / LEDGER):
        try:
            a = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(a, dict) and a.get("schema") == 1:
                return a
        except Exception:  # noqa: BLE001
            pass
    return {"schema": 1, "version": VERSION, "created_at": None, "updated_at": None,
            "counts": {}, "rule_hits": [], "manual": [], "llm_findings": [], "cache": {},
            "days": [], "runs": [], "errors": []}


def _save_ledger(a):
    raw = json.dumps(a, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    for d in (DOCS, SITE):
        d.mkdir(parents=True, exist_ok=True)
        p = d / LEDGER
        tmp = p.with_suffix(".json.tmp")
        tmp.write_bytes(raw)
        tmp.replace(p)


def _evidence_ok(ev, text):
    """LLM 引用的证据必须是原文/标题中的真实片段（允许省略号截断）。"""
    n = _norm(ev).strip(" «»\"'“”„")
    if len(n) < 8:
        return False
    body = _norm(text)
    if n in body:
        return True
    for k in (48, 32, 20):
        if len(n) >= k and n[:k] in body:
            return True
    return False


def _parse(content):
    try:
        obj = json.loads(content)
        arr = obj.get("items") if isinstance(obj, dict) else obj
        return arr if isinstance(arr, list) else []
    except Exception:  # noqa: BLE001
        m = re.search(r"\{.*\}", content, re.S)
        if m:
            try:
                obj = json.loads(m.group(0))
                return obj.get("items") or []
            except Exception:  # noqa: BLE001
                pass
    return []


def _call_batch(batch, key):
    lines = [{"id": e["id"], "title": _title(e), "date": e.get("date") or e.get("d") or "",
              "price": e.get("price") or e.get("p") or "", "is_free": e.get("is_free", e.get("f")),
              "description": _desc(e)[:MAX_DESC]}
             for e in batch]
    user = "События (JSON):\n" + json.dumps(lines, ensure_ascii=False)
    content, _u = llm_extract._chat(
        [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user}], key)
    return _parse(content)


def _note_ok(note):
    n = (note or "").strip()
    return 8 <= len(n) <= 220 and not re.search(r"[\u4e00-\u9fff]", n)


def run(events, now=None, fetch_llm=True, key=None, verbose=True, dry_run=False):
    """在主构建里调用：规则标注 + LLM 复核 + 账本。返回统计（永不抛出网络异常）。"""
    now = now or _now()
    today = _today(now)
    stats = {"events": len(events or []), "rule_hits": 0, "manual": 0, "candidates": 0,
             "llm_checked_now": 0, "llm_findings": 0, "cached_hits": 0, "calls": 0,
             "skipped_budget": 0, "errors": []}
    a = _load_ledger()
    cache = a.get("cache") if isinstance(a.get("cache"), dict) else {}
    days = {d.get("date"): d for d in (a.get("days") or []) if isinstance(d, dict)}
    if today not in days:
        days[today] = {"date": today, "calls": 0, "prompt_tokens": 0, "completion_tokens": 0,
                       "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 0,
                       "total_tokens": 0, "cost_cny": 0.0, "checked": 0}
    errors = []
    try:
        # ---- 1) 规则层（每次必跑，零成本）----
        by_id = {e.get("id"): e for e in events if isinstance(e, dict) and e.get("id")}
        # 规则命中（已有的 price_note 不动）
        rule_hits = []
        for e, info in _annotate_rules(events):
            rule_hits.append({"id": e.get("id"), "title": _title(e), "date": e.get("date") or e.get("d") or "",
                              "kinds": info["kinds"], "note": e.get("price_note") or "",
                              "evidence": info["evidence"][:300], "source": "rule"})
        stats["rule_hits"] = len(rule_hits)

        # 人工/覆盖备注（例如 P38 的 974a45）——不是规则命中，也不算 LLM 新发现
        manual = []
        for e in events:
            if isinstance(e, dict) and e.get("price_note") and not e.get("price_condition_source") == "rule":
                if e.get("price_condition_source") not in ("rule", "llm", "rule+llm"):
                    manual.append({"id": e.get("id"), "title": _title(e), "date": e.get("date") or e.get("d") or "",
                                   "kinds": ["period_split"], "note": e.get("price_note") or "",
                                   "source": "manual_override"})
        stats["manual"] = len(manual)

        # ---- 2) LLM 复核候选：描述带免费信号、且不是纯空描述 ----
        cand = []
        for e in events:
            if not isinstance(e, dict) or not e.get("id"):
                continue
            text = _ev_text(e)
            if len(text) < 30:
                continue
            if not FREE_RE.search(text):
                continue
            cand.append(e)
        stats["candidates"] = len(cand)
        cand_by_id = {e["id"]: e for e in cand}

        # 缓存命中：先应用到当前事件
        uncached = []
        for e in cand:
            h = _hash(e)
            c = cache.get(h) if isinstance(cache.get(h), dict) else None
            if c:
                stats["cached_hits"] += 1
                _apply(e, bool(c.get("period")), bool(c.get("partial")), c.get("evidence") or "",
                       c.get("note") or "", c.get("confidence") or 0.0, "llm")
            else:
                uncached.append((e, h))

        # ---- 3) 新候选 → DeepSeek（带缓存、独立日额度、预算闸门）----
        new_findings = []
        if fetch_llm and uncached:
            key = key if key is not None else llm_extract._find_key()
            if not key:
                errors.append("no DeepSeek key")
            else:
                spent_today = float(days[today].get("cost_cny") or 0.0)
                todo = uncached[:MAX_NEW_PER_RUN]
                for i in range(0, len(todo), BATCH):
                    try:
                        bs = ops_cost.budget_status(now=now)
                    except Exception as _e:  # noqa: BLE001
                        bs = {"optional_llm_allowed": True}
                    if (not bs.get("optional_llm_allowed")) or spent_today >= LLM_DAILY_CAP_CNY:
                        stats["skipped_budget"] += 1
                        break
                    batch = todo[i:i + BATCH]
                    before = llm_extract.usage_totals()
                    try:
                        items = _call_batch([e for e, _h in batch], key)
                        stats["calls"] += 1
                    except Exception as e:  # noqa: BLE001
                        errors.append("api " + str(e)[:120])
                        break
                    after = llm_extract.usage_totals()
                    du = {k: max(0, int(after.get(k, 0)) - int(before.get(k, 0))) for k in after}
                    pr = ops_cost.price_usage(du, now)
                    d = days[today]
                    for k in ("calls", "prompt_tokens", "completion_tokens",
                              "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
                        d[k] = int(d.get(k) or 0) + du[k]
                    d["cost_cny"] = round(float(d.get("cost_cny") or 0) + pr["cost_cny"], 4)
                    d["checked"] = int(d.get("checked") or 0) + len(batch)
                    spent_today += pr["cost_cny"]
                    by = {it.get("id"): it for it in items if isinstance(it, dict) and it.get("id")}
                    for e, h in batch:
                        it = by.get(e["id"]) or {}
                        conf = float(it.get("confidence") or 0)
                        ev = str(it.get("evidence") or "").strip()
                        note = str(it.get("note") or "").strip()
                        text = _ev_text(e)
                        period = bool(it.get("period"))
                        partial = bool(it.get("partial"))
                        ok = (period or partial) and conf >= CONF_MIN and _evidence_ok(ev, text)
                        if ok and not _note_ok(note):
                            note = ev[:200]
                        if ok and not note:
                            note = ev[:200]
                        # 保守：命中但证据不在原文 → 不自动应用，只记录待人工
                        rec = {"ts": _iso(now), "period": bool(ok and period), "partial": bool(ok and partial),
                               "confidence": round(conf, 2), "evidence": ev[:240], "note": note[:240],
                               "rejected": bool((period or partial) and not ok)}
                        cache[h] = rec
                        stats["llm_checked_now"] += 1
                        if ok:
                            _apply(e, period, partial, ev, note, conf, "llm")
                            new_findings.append({"id": e["id"], "title": _title(e),
                                                 "date": e.get("date") or e.get("d") or "", "ts": _iso(now),
                                                 "period": period, "partial": partial,
                                                 "confidence": round(conf, 2),
                                                 "evidence": ev[:240], "note": note[:240],
                                                 "source": "llm"})
                    time.sleep(0.25)
        # 缓存命中为 positive 的当前事件，也计入 findings 列表
        for e in cand:
            c = cache.get(_hash(e)) or {}
            if isinstance(c, dict) and (c.get("period") or c.get("partial")):
                rec = {"id": e["id"], "title": _title(e), "date": e.get("date") or e.get("d") or "",
                       "ts": c.get("ts") or "", "period": bool(c.get("period")),
                       "partial": bool(c.get("partial")), "confidence": c.get("confidence") or 0,
                       "evidence": c.get("evidence") or "", "note": c.get("note") or "",
                       "source": "llm_cache"}
                if not any(f["id"] == rec["id"] and f.get("ts") == rec["ts"] for f in new_findings):
                    new_findings.append(rec)

        # 合并缓存中的历史 findings（保留最近 200 条）
        hist = [f for f in (a.get("llm_findings") or []) if isinstance(f, dict)]
        for f in new_findings:
            hist = [x for x in hist if not (x.get("id") == f.get("id") and x.get("ts") == f.get("ts"))]
            hist.append(f)
        stats["llm_findings"] = len(new_findings)

        # 修剪缓存到最近 3000 条
        if len(cache) > 3000:
            for k in list(cache.keys())[:-3000]:
                cache.pop(k, None)
        runs = [r for r in (a.get("runs") or []) if isinstance(r, dict)]
        runs.append({"ts": _iso(now), "date": today, **{k: stats[k] for k in
                    ("events", "candidates", "rule_hits", "manual", "llm_checked_now", "llm_findings", "calls")}})
        a.update({"schema": 1, "version": VERSION, "updated_at": _iso(now),
                  "created_at": a.get("created_at") or _iso(now),
                  "counts": {"events": len(events), "candidates": stats["candidates"],
                             "rule_hits": stats["rule_hits"], "manual": stats["manual"],
                             "llm_findings": len(new_findings)},
                  "rule_hits": rule_hits, "manual": manual, "llm_findings": new_findings,
                  "cache": cache, "days": [days[k] for k in sorted(days)],
                  "runs": runs[-200:], "errors": (errors or [])[:20],
                  "sub_budget_cny": LLM_DAILY_CAP_CNY})
        if not dry_run:
            _save_ledger(a)
        if verbose:
            print(f"条件价格审核（P45）：规则命中 {stats['rule_hits']} · 人工备注 {stats['manual']} · "
                  f"LLM 候选 {stats['candidates']} · 本次复核 {stats['llm_checked_now']} · "
                  f"新发现 {stats['llm_findings']} · 调用 {stats['calls']}" +
                  (f" · 跳预算 {stats['skipped_budget']}" if stats["skipped_budget"] else ""))
    except Exception as e:  # noqa: BLE001
        # 审核永远不能阻断构建
        errors.append("audit " + str(e)[:160])
        a.update({"schema": 1, "version": VERSION, "updated_at": _iso(now),
                  "errors": errors[:20], "counts": stats})
        try:
            if not dry_run:
                _save_ledger(a)
        except Exception:  # noqa: BLE001
            pass
        if verbose:
            print("条件价格审核（P45）跳过：", errors[-1])
    stats["errors"] = errors
    return stats


def _apply(e, period, partial, evidence, note, conf, source):
    """把（已校验的）发现写入事件：不改 is_free/price，只补条件说明。"""
    if not (period or partial):
        return
    kinds = []
    if period:
        kinds.append("period_split")
    if partial:
        kinds.append("partial_paid")
    old = [k for k in (e.get("price_condition") or "").split(",") if k]
    merged = old + [k for k in kinds if k not in old]
    e["price_condition"] = ",".join(merged)
    src = e.get("price_condition_source") or source
    if src != source:
        e["price_condition_source"] = "rule+llm" if ("rule" in src and source == "llm") else src
    else:
        e["price_condition_source"] = source
    if not e.get("price_note"):
        e["price_note"] = (note or evidence or "")[:240]
        e["price_condition_evidence"] = (evidence or "")[:300]


def sync_displayed(out_path=None):
    """构建结束（build_site 最终黑名单过滤后）把账本收敛到实际展示活动集合。"""
    p = Path(out_path) if out_path else (SITE / "index.html")
    try:
        html = p.read_text(encoding="utf-8")
        m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', html, re.S)
        arr = json.loads(m.group(1)) if m else []
        ids = {e.get("id") for e in arr if isinstance(e, dict)}
        a = _load_ledger()
        before = int((a.get("counts") or {}).get("events") or 0)
        a["rule_hits"] = [x for x in (a.get("rule_hits") or []) if x.get("id") in ids]
        a["manual"] = [x for x in (a.get("manual") or []) if x.get("id") in ids]
        a["llm_findings"] = [x for x in (a.get("llm_findings") or []) if x.get("id") in ids]
        a["counts"] = {"events": len(ids), "audited_pre_filter": before or len(ids),
                       "candidates": (a.get("counts") or {}).get("candidates", 0),
                       "rule_hits": len(a["rule_hits"]), "manual": len(a["manual"]),
                       "llm_findings": len(a["llm_findings"])}
        _save_ledger(a)
        return a["counts"]
    except Exception:  # noqa: BLE001
        return None
