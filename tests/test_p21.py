# -*- coding: utf-8 -*-
"""P21：活动 62ca（剪纸图案/«Моя Беларусь»）人工核实展期与开放时间。
- 展期：2026-12-17（发布日）→ 2027-01-31；免费；分类 exhibition 不变；
- 开放时间：周二–周五 12:00–19:00，周六–周日 11:00–21:00，周一闭馆；
- build 覆盖展示字段，卡片/弹窗显示日期区间 + 本地化开放时间（zh/en/ru 人工值；P36 起其它语言由机翻表补齐，人工值优先）。
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
EID = "62ca52b139063891c48a"


def test_p21_overrides_unit_and_db():
    from src.event_overrides import OVERRIDES, apply_overrides
    assert EID in OVERRIDES
    ov = OVERRIDES[EID]
    assert ov["start_date"] == "2026-12-17" and ov["end_date"] == "2027-01-31"
    assert "周二至周五" in ov["opening_hours_i18n"]["zh"] and "周一闭馆" in ov["opening_hours_i18n"]["zh"]
    assert "Tue–Fri" in ov["opening_hours_i18n"]["en"] and "Mon closed" in ov["opening_hours_i18n"]["en"]
    assert "Пн — выходной" in ov["opening_hours_i18n"]["ru"]
    evs = [{"id": EID, "title": "x", "time": "12:00", "start_date": None, "end_date": None}, {"id": "other"}]
    assert apply_overrides(evs) == 1
    assert evs[0]["start_date"] == "2026-12-17" and evs[0]["end_date"] == "2027-01-31"
    assert evs[0]["opening_hours"] == ov["opening_hours"] and evs[0]["opening_hours_i18n"]["zh"] == ov["opening_hours_i18n"]["zh"]
    assert "start_date" not in evs[1]
    con = sqlite3.connect(str(ROOT / "data" / "events.db")); con.row_factory = sqlite3.Row
    r = dict(con.execute("select id,title,date,start_date,end_date,time,is_free,category,price,posted_at from events where id=?", (EID,)).fetchone()); con.close()
    assert r["start_date"] == "2026-12-17" and r["end_date"] == "2027-01-31" and r["date"] == "2027-01-31"
    assert r["time"] == "12:00" and r["is_free"] == 1 and r["category"] == "exhibition" and not r["price"]
    assert r["posted_at"][:10] == "2026-12-17"


def test_p21_built_site_and_template():
    p = ROOT / "site" / "index.html"
    if not p.exists():
        return
    h = p.read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert len(ev) == 722  # P53
    x = next(e for e in ev if e["id"] == EID)
    assert x["sd"] == "2026-12-17" and x["d"] == "2027-01-31" and x["e"] == "2027-01-31", (x["sd"], x["d"], x["e"])
    assert x["f"] == 1 and x["cat"] == "exhibition" and x["p"] == ""
    assert x["t"] == "Как вырезанный из бумаги узор рассказывает историю целого народа"
    assert "周二至周五 12:00–19:00" in x["ohi"]["zh"] and "周六至周日 11:00–21:00" in x["ohi"]["zh"] and "周一闭馆" in x["ohi"]["zh"]
    assert "Tue–Fri 12:00–19:00" in x["ohi"]["en"] and "Mon closed" in x["ohi"]["en"]
    assert "Вт–Пт 12:00–19:00" in x["oh"] and "Пн — выходной" in x["oh"]
    assert x.get("tm") == "12:00"  # 原时间字段保留，仅展示层改用 oh
    # 其它活动不受影响
    _ref = next((e for e in ev if e["id"] == "52f853e465ebf2883a1d"), None)
    if _ref is not None:
        assert _ref["t"].startswith("В Художественном музее")
    tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    for m in ["function eventHours", "e.ohi", "ohTxt", "eventHours(e)", "oh + \" · \"", "oh ? \" · \""]:
        assert m in tpl, m
    bs = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    assert '"oh": e.get("opening_hours")' in bs and '"ohi": e.get("opening_hours_i18n")' in bs
    assert "apply_overrides" in (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P21 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P21 FAIL {fn.__name__}: {e}")
    print(f"P21 展期/开放时间修正测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
