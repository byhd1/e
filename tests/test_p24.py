# -*- coding: utf-8 -*-
"""P24/P27/P34：私密看板「人工审核 · 活动」区 —— 39 条已复核（0 pending），7 条移出活动。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT))


def test_p24_review_data():
    a = json.loads((DOCS / "audit-review.json").read_text(encoding="utf-8"))
    s = a["summary"]
    assert s["audited"] == 630 and s["findings"] == 75 and s["applied_events"] == 36 and s["applied_fields"] == 59
    # P38：12-22 跨日重建后 687 个活动；3 条 pending 按 12-21 导出件 approve（39 条已复核不变）
    assert s["events_now"] == 702 and s["resolved"] == 39 and s["pending"] == 0 and s["hidden_events"] == 7 and s["decision_applied_events"] == 19
    assert s["decisions"] == {"approve": 28, "reject": 11, "undecided": 0, "hold": 0}, s["decisions"]
    assert s["by_category"] == {"non_event": 0, "duplicate": 0, "episodes": 0, "conflict": 0, "roundup": 0, "noop": 0, "lowconf": 0}, s["by_category"]
    assert len(a["pending"]) == 0 and len(a["resolved"]) == 39 and len(a["applied"]) == 36
    pend_ids = [x["id"] for x in a["pending"]]; res_ids = [x["id"] for x in a["resolved"]]; app_ids = [x["id"] for x in a["applied"]]
    assert len(set(pend_ids)) == 0 and len(set(res_ids)) == 39 and not (set(pend_ids) & set(res_ids)) and not (set(res_ids) & set(app_ids))
    assert {x["decision"] for x in a["pending"]} <= {"undecided", "hold"}
    assert {x["decision"] for x in a["resolved"]} <= {"approve", "reject"}
    assert sum(1 for x in a["resolved"] if x.get("effect") == "hidden") == 7
    assert sum(1 for x in a["resolved"] if x.get("effect") == "applied") == 19
    assert sum(1 for x in a["resolved"] if x.get("effect") == "kept") == 11
    assert sum(1 for x in a["resolved"] if x.get("effect") == "noop") == 2
    for x in a["pending"] + a["resolved"]:
        assert x["evidence"] and x["fields"] and x["suggested"] and x["title"] and x["url"].startswith("./?event=")
        assert "i18n" in x and "current" in x and isinstance(x["confidence"], (int, float)) and 0 <= x["confidence"] <= 1
        assert any(f in x["suggested"] for f in x["fields"]), x["id"]
    for x in a["resolved"]:
        if x["effect"] == "applied":
            assert x["applied_fields"] and x["applied_changes"] and x["decision"] == "approve"
        if x["effect"] in ("hidden", "kept", "noop"):
            assert x["decision"] in ("approve", "reject")
    # 数据原文不含中文（避免 RU/EN 页面 CJK 残留）
    assert not any(re.search(r"[\u3400-\u9fff]", str(x.get(k) or "")) for x in a["pending"] + a["resolved"] + a["applied"] for k in ("title", "evidence", "what", "city"))
    # 同步文件
    ov = json.loads((DOCS / "audit-overrides.json").read_text(encoding="utf-8"))
    src = json.loads((ROOT / "src" / "audit_overrides.json").read_text(encoding="utf-8"))
    assert ov["overrides"] == src["overrides"] and len(ov["overrides"]) == 36
    dec = json.loads((ROOT / "src" / "audit_decisions.json").read_text(encoding="utf-8"))
    assert dec["counts"] == {"approve": 28, "undecided": 0, "reject": 11, "hold": 0}
    assert len(dec["hidden_ids"]) == 7 and len(dec["approved_overrides"]) == 19 and len(dec["unresolved_ids"]) == 0
    assert sum(len(v) for v in dec["approved_overrides"].values()) == 24
    assert (DOCS / "audit-report.md").exists() and (DOCS / "llm-audit.json").exists()


def test_p24_owner_panel():
    h = (DOCS / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ['id="auditReviewTitle"', 'id="auditReviewBody"', "function auditRender()", "audit-review.json", "p12audit_decisions_v1",
              "data-audit-filter", "data-dec", "auditExportJson", "auditExportCsv", "人工审核 · 活动", "Manual review · events", "Ручная проверка · события",
              "audit-resolved", "resolvedTitle", "hidden_events"]:
        assert m in h, m
    assert h == (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    assert (ROOT / "tools" / "build_audit_review.py").exists()
    assert (DOCS / "audit-review.json").exists() and (ROOT / "site" / "audit-review.json").exists()


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P24 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P24 FAIL {fn.__name__}: {e}")
    print(f"P24 人工审核区测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
