# -*- coding: utf-8 -*-
"""P26：人工审核区内容三语化（zh / en）——标题用站点既有翻译；what/evidence/建议值/当前值用 DeepSeek 翻译。
输出 src/audit_review_i18n.json（按活动/语言），供 tools/build_audit_review.py 合并进 docs/audit-review.json。
成本记入 docs/ops-costs.json（DeepSeek usage）。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DOCS = ROOT / "docs"
OUT = ROOT / "src" / "audit_review_i18n.json"
CACHE = ROOT / "p26_audit" / "i18n_cache.json"
TEXT_FIELDS = ("title", "opening_hours", "price", "venue", "address", "city")
CYR = re.compile(r"[А-Яа-яЁё]")
MODEL = "deepseek-chat"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _find_key():
    from src.llm_extract import _find_key as fk
    return fk()


def _chat(items, key, timeout=180):
    system = ("You are a professional Russian→Simplified Chinese and Russian→English translator for a Belarus events audit review UI. "
              "Translate every Russian string faithfully and completely. Preserve names, dates, numbers, prices, abbreviations and tone; "
              "transliterate proper names naturally; do not add explanations, facts or omissions. Keep the translation concise and natural for UI display. "
              'Return strict JSON: {"items":[{"k":"<original key>","zh":"...","en":"..."}]} with exactly the same keys, in the same order. If a string is already language-neutral, repeat it.')
    payload = {"model": MODEL, "temperature": 0, "max_tokens": 5500, "response_format": {"type": "json_object"},
               "messages": [{"role": "system", "content": system},
                            {"role": "user", "content": json.dumps({"items": [{"k": k, "ru": s} for k, s in items]}, ensure_ascii=False)}]}
    req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "byevents-audit-i18n/1.0"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))
    return data["choices"][0]["message"]["content"], (data.get("usage") or {})


def _load(p, d):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return d


def _save(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    from src.ops_cost import budget_status, price_usage, update_costs
    review = _load(DOCS / "audit-review.json", {})
    h = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    ev = {e["id"]: e for e in json.loads(m.group(1))}
    cache = _load(CACHE, {})
    # P27：pending 仅剩未决项；已复核/隐藏项仍保留 i18n，便于重跑翻译时不丢内容
    _seen_ids = set()
    all_pending = []
    for _x in (review.get("pending") or []) + (review.get("resolved") or []) + (review.get("hidden") or []):
        if _x.get("id") not in _seen_ids:
            _seen_ids.add(_x.get("id")); all_pending.append(_x)

    # 1) 收集需要 LLM 翻译的字符串（不含站点已有标题翻译；分类/日期/布尔由前端本地化）
    need = set()
    def add(s):
        if isinstance(s, str) and s and CYR.search(s):
            need.add(s)
    for x in all_pending:
        add(x.get("what")); add(x.get("evidence"))
        add(x.get("city"))
        for f, v in (x.get("suggested") or {}).items():
            if f in TEXT_FIELDS:
                add(v)
        for f, v in (x.get("current") or {}).items():
            if f in TEXT_FIELDS and f != "title":
                add(v)
    for x in review.get("applied", []):
        add(x.get("city"))
        for f, v in (x.get("changes") or {}).items():
            if f in TEXT_FIELDS and f != "title":
                add(v)
    # 标题缺失站点翻译时也加入 LLM
    for coll in (all_pending, review.get("applied", [])):
        for x in coll:
            tl = (ev.get(x["id"], {}).get("tl") or {})
            if not tl.get("zh") or not tl.get("en"):
                add(x.get("title"))
    todo = [s for s in sorted(need) if s not in cache]
    print(f"[i18n] 需翻译 {len(need)} 条，缓存 {len(cache)}，待调用 {len(todo)}")
    if todo:
        key = _find_key()
        if not key:
            raise SystemExit("no DeepSeek key")
        bs = budget_status()
        if not bs.get("optional_llm_allowed", True):
            raise SystemExit("budget gate closed")
        usage_total = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "prompt_cache_hit_tokens": 0,
                       "prompt_cache_miss_tokens": 0, "total_tokens": 0}
        # 按 12 条/批翻译，保证输出不超 max_tokens
        for bi in range(0, len(todo), 12):
            batch = todo[bi:bi + 12]
            items = [(hashlib.sha1(s.encode("utf-8")).hexdigest()[:16], s) for s in batch]
            content = None; err = ""
            for attempt in range(3):
                try:
                    content, u = _chat(items, key); break
                except Exception as e:  # noqa: BLE001
                    err = str(e)[:160]; time.sleep(2 + attempt * 2)
            if content is None:
                raise SystemExit(f"translate API failed: {err}")
            for k in ("prompt_tokens", "completion_tokens", "prompt_cache_hit_tokens", "prompt_cache_miss_tokens", "total_tokens"):
                usage_total[k] += int(u.get(k) or 0)
            usage_total["calls"] += 1
            obj = json.loads(content); got = {it.get("k"): it for it in obj.get("items", [])}
            for k, s in items:
                it = got.get(k) or {}
                if not it.get("zh") or not it.get("en"):
                    raise SystemExit(f"missing translation for key {k}: {s[:60]}")
                cache[s] = {"zh": str(it["zh"]).strip(), "en": str(it["en"]).strip()}
            _save(CACHE, cache)
            print(f"[i18n] {min(bi + 12, len(todo))}/{len(todo)} · tokens {usage_total['total_tokens']} · calls {usage_total['calls']}")
        c = price_usage(usage_total)
        u2 = dict(usage_total); u2["cost_cny"] = c["cost_cny"]; u2["cost_usd"] = c["cost_usd"]; u2["ts"] = _now()
        _save(ROOT / "p26_audit" / "translation_usage.json", u2)
        oc = update_costs(usage=usage_total)
        print(f"[i18n] 翻译完成：{usage_total['calls']} 次 · {usage_total['total_tokens']} tokens · ¥{c['cost_cny']:.4f} · 今日总成本 ¥{oc['budget_status']['spent_today_cny']}")

    # 2) 组装按活动的三语数据（zh/en；ru 用原文）
    def tr(s):
        return cache.get(s) if s else None

    def title_for(eid, fallback):
        tl = ev.get(eid, {}).get("tl") or {}
        out = {}
        for lang in ("zh", "en"):
            if tl.get(lang):
                out[lang] = tl[lang]
            elif fallback and tr(fallback):
                out[lang] = tr(fallback)[lang]
            else:
                out[lang] = fallback or ""
        return out

    pending_i18n = {}
    for x in all_pending:
        tt = title_for(x["id"], x.get("title"))
        ct_src = x.get("city") or ""; ctv = tr(ct_src)
        ct = {"zh": ctv["zh"], "en": ctv["en"]} if ctv else {"zh": ct_src, "en": ct_src}
        base = {"title": tt}
        for fld in ("what", "evidence"):
            src = x.get(fld) or ""
            tv = tr(src)
            base[fld] = {"zh": tv["zh"], "en": tv["en"]} if tv else {"zh": src, "en": src}
        base["current"] = {}; base["suggested"] = {}
        for which in ("current", "suggested"):
            for f, v in (x.get(which) or {}).items():
                if f in ("category", "is_free", "date", "start_date", "end_date", "time"):
                    continue
                if f == "title":
                    if which == "current":
                        base[which][f] = {"zh": tt["zh"], "en": tt["en"]}
                    else:
                        tv = tr(v)
                        base[which][f] = {"zh": tv["zh"], "en": tv["en"]} if tv else {"zh": str(v), "en": str(v)}
                elif f in TEXT_FIELDS and isinstance(v, str) and v:
                    tv = tr(v)
                    base[which][f] = {"zh": tv["zh"], "en": tv["en"]} if tv else {"zh": v, "en": v}
        # 转成 per-lang 结构
        pend_lang = {"zh": {"title": tt["zh"], "city": ct["zh"], "what": base["what"]["zh"], "evidence": base["evidence"]["zh"],
                            "current": {}, "suggested": {}},
                     "en": {"title": tt["en"], "city": ct["en"], "what": base["what"]["en"], "evidence": base["evidence"]["en"],
                            "current": {}, "suggested": {}}}
        for which in ("current", "suggested"):
            for f, vv in base[which].items():
                for lang in ("zh", "en"):
                    pend_lang[lang][which][f] = vv[lang]
        pending_i18n[x["id"]] = pend_lang

    applied_i18n = {}
    for x in review.get("applied", []):
        tt = title_for(x["id"], x.get("title"))
        ct_src = x.get("city") or ""; ctv = tr(ct_src)
        ct = {"zh": ctv["zh"], "en": ctv["en"]} if ctv else {"zh": ct_src, "en": ct_src}
        changes = {}
        for f, v in (x.get("changes") or {}).items():
            if f in ("category", "is_free", "date", "start_date", "end_date", "time"):
                continue
            if f == "title":
                changes[f] = {"zh": tt["zh"], "en": tt["en"]}
            elif f in TEXT_FIELDS and isinstance(v, str) and v:
                tv = tr(v)
                changes[f] = {"zh": tv["zh"], "en": tv["en"]} if tv else {"zh": v, "en": v}
        app_lang = {"zh": {"title": tt["zh"], "city": ct["zh"], "changes": {}}, "en": {"title": tt["en"], "city": ct["en"], "changes": {}}}
        for f, vv in changes.items():
            for lang in ("zh", "en"):
                app_lang[lang]["changes"][f] = vv[lang]
        applied_i18n[x["id"]] = app_lang

    out = {"schema": 1, "generated_at": _now(), "model": MODEL, "langs": ["zh", "en"],
           "note": "Titles use the site's existing zh/en translations; audit what/evidence/values translated by DeepSeek; category/date/time/is_free localized in the dashboard.",
           "pending": pending_i18n, "applied": applied_i18n}
    _save(OUT, out)
    print(f"[i18n] 写出 {OUT.name}: pending {len(pending_i18n)} · applied {len(applied_i18n)} · strings cache {len(cache)}")


if __name__ == "__main__":
    main()
