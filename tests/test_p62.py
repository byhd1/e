# -*- coding: utf-8 -*-
"""P62：维捷布斯克 1 月 1 日跨帖多活动取消误并、标题还原、免费标注与日期复核修复。"""
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DOCS = ROOT / "docs"


def _j(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _ev():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    return json.loads(m.group(1))


def test_p62_counts_and_quality():
    ev = _ev()
    assert len(ev) == 725, len(ev)
    c = Counter("free" if e.get("f") == 1 else ("paid" if e.get("f") == 0 else "none") for e in ev)
    assert c == {"free": 40, "paid": 570, "none": 115}, c
    q = _j(DOCS / "quality.json")
    assert q["events"] == 725
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 471, "price": 382, "venue": 701, "address": 611, "city": 725}
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] == 37, q["sources"]


def test_p62_vitebsk_18436_new_year_restored_and_free():
    ev = _ev()
    by = {e["id"]: e for e in ev}
    want = {
        "5b4a1b3a1f7332798180": "Новогодняя ночь на площади Победы",
        "0e61006888c3010d85de": "Новогодние гулянья в Билево",
        "3f8e1f57635b82ca9df6": "Новогодние гулянья в Рубе",
        "8122fb930ca4e3e15610": "Новогодние гулянья на Пролетарской площади",
        "415c463f6901680394b8": "Детская новогодняя программа на площади Победы",
        "15f8c715548cc1cad7f0": "Концерт кавер-бэнда G.O. Music и BELKA",
        "61ba92ac410968ab75b4": "Новогодний марафон от парка Партизанской Славы",
    }
    for eid, title in want.items():
        assert eid in by, eid
        assert by[eid]["t"] == title, (eid, by[eid]["t"])
        assert by[eid]["f"] == 1, (eid, by[eid].get("f"))
        assert by[eid]["d"] == "2027-01-01" and by[eid]["c"] == "Витебск"
    # 同帖 7 场都在（旧版被拼成 5 条并把 4 条改成同一描述片段）
    assert sum(1 for e in ev if "/18436" in (e.get("u") or "")) == 7
    # 另一帖「Новый год в Гомеле」不同活动仍各保留
    g = [e for e in ev if "/18376" in (e.get("u") or "")]
    assert len(g) == 2 and g[0]["t"] == "Новый год в Гомеле" and g[1]["t"] == "Новый год в Гомеле"


def test_p62_gomel_18146_dec31_and_recurrence_date_review():
    ev = _ev()
    rows = [e for e in ev if "/gomel/18146" in (e.get("u") or "")]
    assert len(rows) == 9, len(rows)
    assert "2026-12-31" in {e["d"] for e in rows}, [e["d"] for e in rows]
    assert any(e["d"] == "2026-12-31" and e["tm"] == "18:00–21:00" for e in rows)
    src = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "_cand_covers_cur" in src
    assert "P62" in src


def test_p62_store_title_and_city_fixes():
    store = (ROOT / "src" / "store.py").read_text(encoding="utf-8")
    assert "完整 URL 的同一场次" in store
    assert "P62" in store
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "_verified_urls" in pipe and "P62" in pipe
    tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    assert '"Речица":[' in tpl  # P62 新增城市住宿 bbox
    cities = re.search(r'<script id="cities-data" type="application/json">(.*?)</script>', (SITE / "index.html").read_text(encoding="utf-8"), re.S)
    cj = json.loads(cities.group(1))
    assert "Речица" in cj and len(cj) == 19


def test_p62_docs_sync():
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json", "pageviews-history.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n


def main():
    fns = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
        ok += 1
    print(f"P62 维捷布斯克跨帖活动修复测试：{ok}/{len(fns)} 通过")


if __name__ == "__main__":
    main()
