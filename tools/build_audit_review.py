# -*- coding: utf-8 -*-
"""P24：生成私密看板「人工审核 · 活动」数据 docs/audit-review.json。

输入：docs/llm-audit.json（75 findings）+ src/audit_overrides.json（36 已应用）+ site/index.html（当前展示字段）。
输出：39 条待人工复核（分类：非活动/重复/多次场次/分类冲突/汇总帖/无需处理/低置信）+ 36 条已应用摘要。
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = ROOT / "site" / "index.html"

CATS = {
    "non_event": ["199b0481536680c4624a", "59ba2b7af9c966176a91", "c1f6a223346a11720e7f", "6d69a7a3867c7a2a407d",
                  "3dc142f5f13afb7c8982", "848bdd8e393739f39b38", "4d87e49ffd440a365e2d"],
    "duplicate": ["ad7126f46bb745bd53ae", "03441c1979d6c521ed5a"],
    "episodes": ["003605fe05891977c5cf", "fc6b63c854a8c22ae47e", "9d10ffdb3763e375662e", "c992f1f242ea702c294e",
                 "0d33337e6aa203632847", "519efeb05ab6dacfd2fb", "444747af3f0ba6b20030", "d7ad8ba62e8b38430f29",
                 "eeb83d19db09488e7ca3", "6bb75a401a48ec597c52"],
    "conflict": ["34524f59c69713a1e40c", "0f1b05db128065a4cb9e"],
    "roundup": ["8a73e9751de99f0f5855", "e3d7299da01cf3118609"],
    "noop": ["db9e6c99c79ef9e21f07", "a0f04ec903add1b1d3c2"],
}
FIELD_MAP = {"title": "t", "date": "d", "start_date": "sd", "end_date": "e", "time": "tm", "opening_hours": "oh",
             "price": "p", "is_free": "f", "category": "cat", "city": "c", "venue": "v", "address": "a"}


def load_site_events():
    h = SITE.read_text(encoding="utf-8")
    return json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))


def main():
    audit = json.loads((DOCS / "llm-audit.json").read_text(encoding="utf-8"))
    applied = json.loads((ROOT / "src" / "audit_overrides.json").read_text(encoding="utf-8"))["overrides"]
    # P26：人工审核区三语化（zh/en 的标题、what、evidence、当前值/建议值/已应用新值）；缺失时回退原文
    try:
        i18n = json.loads((ROOT / "src" / "audit_review_i18n.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        i18n = {"pending": {}, "applied": {}}
    ev = {e["id"]: e for e in load_site_events()}
    cat_of = {}
    for cat, ids in CATS.items():
        for i in ids:
            cat_of[i] = cat
    findings = {f["id"]: f for f in audit["findings"]}
    pending_ids = [i for i in findings if i not in applied]
    for i in pending_ids:
        if i not in cat_of:
            cat_of[i] = "lowconf"
    # 修正：noop 类需要“建议与当前一致”
    pending = []
    for i in pending_ids:
        f = findings[i]; e = ev.get(i, {})
        cur = {k: e.get(FIELD_MAP[k]) for k in f["suggested"] if k in FIELD_MAP}
        pending.append({
            "id": i, "title": e.get("t") or f.get("title") or "", "date": e.get("d") or "", "city": e.get("c") or "",
            "fields": f["fields"], "current": cur, "suggested": f["suggested"], "what": f.get("what") or "",
            "evidence": f.get("evidence") or "", "confidence": f.get("confidence"), "category": cat_of[i],
            "url": "./?event=" + i, "source_url": e.get("u") or "",
            **({"i18n": i18n["pending"][i]} if i in (i18n.get("pending") or {}) else {}),
        })
    order = ["non_event", "duplicate", "episodes", "conflict", "roundup", "noop", "lowconf"]
    pending.sort(key=lambda x: (order.index(x["category"]), -(x["confidence"] or 0), x["date"]))
    applied_list = []
    for i, changes in applied.items():
        e = ev.get(i, {})
        applied_list.append({"id": i, "title": e.get("t") or "", "date": e.get("d") or "", "city": e.get("c") or "",
                             "fields": list(changes.keys()), "changes": changes,
                             "url": "./?event=" + i, "source_url": e.get("u") or "",
                             **({"i18n": i18n["applied"][i]} if i in (i18n.get("applied") or {}) else {})})
    applied_list.sort(key=lambda x: (x["date"], x["title"]))
    bycat = Counter(x["category"] for x in pending)
    d = audit.get("days", [])[-1] if audit.get("days") else {}
    out = {
        "schema": 1, "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "summary": {"audited": audit.get("total_audited", 0), "findings": len(findings),
                    "applied_events": len(applied), "applied_fields": sum(len(v) for v in applied.values()),
                    "pending": len(pending), "by_category": {k: bycat.get(k, 0) for k in order},
                    "audit_calls": d.get("calls", 0), "audit_tokens": d.get("total_tokens", 0),
                    "audit_cost_cny": d.get("cost_cny", 0)},
        "links": {"audit": "./llm-audit.json", "overrides": "./audit-overrides.json", "report": "./audit-report.md"},
        "i18n_langs": i18n.get("langs", ["zh", "en"]),
        "pending": pending, "applied": applied_list,
    }
    (DOCS / "audit-review.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 同步发布辅助文件
    (DOCS / "audit-overrides.json").write_text((ROOT / "src" / "audit_overrides.json").read_text(encoding="utf-8"), encoding="utf-8")
    print("pending", len(pending), dict(bycat), "applied", len(applied_list),
          "fields", out["summary"]["applied_fields"])


if __name__ == "__main__":
    main()
