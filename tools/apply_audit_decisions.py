# -*- coding: utf-8 -*-
"""P27：导入人工审核导出结果（byevents-audit-review-*.json），生成 src/audit_decisions.json。

规则（与审核区提示一致）：
- approve + 非活动（non_event）→ 移出活动列表（hidden，构建时过滤；DB 不删，可恢复）
- approve + 其他类别 → 应用该条建议字段（duplicate 仅采纳的条目应用；未决的另一条保持待定；episodes/roundup 等按字段应用）
- reject → 保持原样（已复核）
- undecided / hold → 仍在待复核列表（不修改）
- noop → 建议与现状一致，无需改动（已复核）
"""
from __future__ import annotations

import json
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DEC_SRC = Path(r"D:\Downloads\byevents-audit-review-2026-12-20 (3).json")
OUT = ROOT / "src" / "audit_decisions.json"
KEEP = ROOT / "p27_audit"


def main():
    KEEP.mkdir(exist_ok=True)
    if DEC_SRC.exists():
        shutil.copyfile(DEC_SRC, KEEP / "decisions_export.json")
    d = json.loads((KEEP / "decisions_export.json").read_text(encoding="utf-8"))
    review = json.loads((ROOT / "docs" / "audit-review.json").read_text(encoding="utf-8"))
    pend = {x["id"]: x for x in review["pending"]}
    rows = d["decisions"]
    assert len(rows) == len(pend) == 39 and set(x["id"] for x in rows) == set(pend), "decisions file does not match current 39 pending"
    counts = Counter(x.get("decision") for x in rows)
    approved, hidden, resolved, unresolved = {}, [], [], []
    decisions = {}
    for x in rows:
        i = x["id"]; dec = x.get("decision") or "undecided"; p = pend[i]
        decisions[i] = dec
        if dec in ("undecided", "hold"):
            unresolved.append(i); continue
        resolved.append(i)
        if dec == "reject":
            continue
        if dec != "approve":
            raise ValueError(f"unknown decision {dec} for {i}")
        if p["category"] == "non_event":
            hidden.append(i); continue
        ch = {}
        for f, v in (x.get("suggested") or {}).items():
            # 只应用有建议值且与当前值不同的字段；不把未给出的 suggested 当修改
            cur = (p.get("current") or {}).get(f)
            if cur == v:
                continue
            if f in ("date", "start_date", "end_date", "time", "price", "is_free", "category", "title", "opening_hours", "venue", "address", "city"):
                ch[f] = v
        if ch:
            approved[i] = ch
    out = {
        "schema": 1,
        "source": d.get("exported_at"),
        "applied_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "decisions": decisions,
        "counts": dict(counts),
        "resolved_ids": resolved,
        "unresolved_ids": unresolved,
        "hidden_ids": hidden,
        "hide_reasons": {i: "人工审核：疑似非活动/新闻（approved）" for i in hidden},
        "approved_overrides": approved,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("counts", dict(counts), "resolved", len(resolved), "unresolved", len(unresolved), "hidden", len(hidden), "approved override events", len(approved), "fields", sum(len(v) for v in approved.values()))
    for i, ch in approved.items():
        print(" APPLY", i, json.dumps(ch, ensure_ascii=False)[:200])
    print(" HIDDEN", hidden)
    print(" UNRESOLVED", [(i, decisions[i], pend[i]["category"]) for i in unresolved])


if __name__ == "__main__":
    main()
