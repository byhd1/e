# -*- coding: utf-8 -*-
"""P23：修复 P22 条件免费修正引入的布尔 f 类型问题（false 不匹配前端 0/1 筛选，活动从免费/收费筛选消失）。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p23_f_type_and_buckets():
    from src.event_overrides import apply_overrides
    rows = [{"id": "52f853e465ebf2883a1d", "is_free": 1}]
    assert apply_overrides(rows) == 1
    assert rows[0]["is_free"] == 0 and isinstance(rows[0]["is_free"], int) and not isinstance(rows[0]["is_free"], bool)
    h = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert len(ev) == 725
    bad = [e["id"] for e in ev if isinstance(e.get("f"), bool) or e.get("f") not in (0, 1, None)]
    assert not bad, bad[:5]
    from collections import Counter
    c = Counter(str(e.get("f")) for e in ev)
    # P63（12-31 数据 725）：收费 562 + 免费 40 + 未标注 92
    assert c["0"] == 570 and c["1"] == 40 and c["None"] == 115 and sum(c.values()) == 725, c
    # P61：原 P38 的 974a45（2026-12-22 开幕场）、52f8（12-21 场）均已过期；其他不误标
    if any(e["id"] == "974a45fde275b29cf64f" for e in ev):
        assert next(e for e in ev if e["id"] == "974a45fde275b29cf64f")["f"] == 1
    x = next((e for e in ev if e["id"] == "52f853e465ebf2883a1d"), None)
    if x is not None:
        assert x["f"] == 0 and isinstance(x["f"], int) and x["p"] == ""
        assert x["t"] == "В Художественном музее покажут новогодние игрушки и открытки из прошлого века"
        assert x["d"] == "2026-12-27" and x["sd"] == "2026-11-26"
    else:
        assert c["0"] >= 500 and c["1"] >= 30 and c["None"] >= 60
    src = (ROOT / "src" / "event_overrides.py").read_text(encoding="utf-8")
    assert "is_free" in src and "isinstance(v, bool)" in src and "String(false)" in src


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P23 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P23 FAIL {fn.__name__}: {e}")
    print(f"P23 免费/收费筛选可见性测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
