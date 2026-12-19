# -*- coding: utf-8 -*-
"""P24：私密看板新增「人工审核 · 活动」区（P22 的 39 条待复核 + 36 条已应用）。"""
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
    assert s["audited"] == 630 and s["findings"] == 75 and s["applied_events"] == 36 and s["applied_fields"] == 59 and s["pending"] == 39
    cats = s["by_category"]
    assert cats == {"non_event": 7, "duplicate": 2, "episodes": 10, "conflict": 2, "roundup": 2, "noop": 2, "lowconf": 14}, cats
    assert sum(cats.values()) == 39 and len(a["pending"]) == 39 and len(a["applied"]) == 36
    ids = [x["id"] for x in a["pending"]]
    assert len(ids) == len(set(ids))
    applied = {x["id"] for x in a["applied"]}
    assert not (set(ids) & applied)
    for x in a["pending"]:
        assert x["category"] in cats and x["evidence"] and x["fields"] and x["suggested"] and x["title"] and x["url"].startswith("./?event=")
        assert "current" in x and isinstance(x["confidence"], (int, float)) and 0 <= x["confidence"] <= 1
        assert any(f in x["suggested"] for f in x["fields"]), x["id"]
    # 38 个非 noop + 2 noop；非活动/重复/场次等分类齐全
    assert sum(1 for x in a["pending"] if x["category"] == "lowconf") == 14
    assert sum(1 for x in a["pending"] if x["category"] == "non_event") == 7
    # 数据全部为俄文/拉丁，不含中文（避免 RU/EN 页面 CJK 残留）
    assert not any(re.search(r"[\u3400-\u9fff]", str(x.get(k) or "")) for x in a["pending"] + a["applied"] for k in ("title", "evidence", "what", "city"))
    # 同步文件
    ov = json.loads((DOCS / "audit-overrides.json").read_text(encoding="utf-8"))
    src = json.loads((ROOT / "src" / "audit_overrides.json").read_text(encoding="utf-8"))
    assert ov["overrides"] == src["overrides"] and len(ov["overrides"]) == 36
    assert (DOCS / "audit-report.md").exists() and (DOCS / "llm-audit.json").exists()


def test_p24_owner_panel():
    h = (DOCS / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ['id="auditReviewTitle"', 'id="auditReviewBody"', "function auditRender()", "audit-review.json", "p12audit_decisions_v1",
              "data-audit-filter", "data-dec", "auditExportJson", "auditExportCsv", "人工审核 · 活动", "Manual review · events", "Ручная проверка · события"]:
        assert m in h, m
    assert (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8") == h
    # 默认/中文/RU/EN 均有审核区文案；数值随数据加载
    assert (ROOT / "tools" / "build_audit_review.py").exists()
    # 数据文件与看板同目录可相对 fetch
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
