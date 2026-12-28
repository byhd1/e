# -*- coding: utf-8 -*-
"""P25：调整私密看板版块顺序——把「运营成本」移到「人工审核 · 活动」之前（质量 → 成本 → 人工审核）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p25_section_order():
    h = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    positions = {}
    for key in ["qualityTitle", "costTitle", "auditReviewTitle", "tblTitle", "archTitle"]:
        marker = 'aria-labelledby="' + key + '"'
        assert marker in h, key
        positions[key] = h.index(marker)
    assert positions["qualityTitle"] < positions["costTitle"] < positions["auditReviewTitle"] < positions["tblTitle"] < positions["archTitle"], positions
    # 成本紧跟在质量之后（中间无其他 panel）
    between = h[positions["qualityTitle"]:positions["costTitle"]]
    assert between.count('<section class="panel"') == 1, between.count('<section class="panel"')
    # docs 与 src 同步（P24 测试也要求相等）
    assert (ROOT / "docs" / "owner-b159195d.html").read_text(encoding="utf-8") == h
    assert (ROOT / "site" / "owner-b159195d.html").read_text(encoding="utf-8") == h
    # 人工审核区仍在且未被删内容
    for m in ["auditReviewBody", "auditRender()", "audit-review.json", "p12audit_decisions_v1"]:
        assert m in h, m


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P25 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P25 FAIL {fn.__name__}: {e}")
    print(f"P25 版块顺序测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
