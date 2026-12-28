# -*- coding: utf-8 -*-
"""P13：地区浏览量（州 → 城市）——活动详情按活动所在城市/州计数，看板按州汇总并下钻城市；历史归档保留。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"
OWNER = list((ROOT / "src" / "assets").glob("owner-*.html"))


def test_p13_geo_markup_and_mapping():
    # 模板：geo-data 占位、按活动城市/州上报、在 openEventModal 里触发、同活动同标签页去重
    for m in ["__GEO_JSON__", 'id="geo-data"', "window.__p12GeoView", "g-r-", "g-c-", "sessionStorage", "p12g_",
              'location.hostname === "byhd1.github.io"', "navigator.webdriver", "__p12NoStats", "window.__p12GeoView(e)"]:
        assert m in TPL, m
    # build 注入 geo payload
    assert "geo_payload" in (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
    from src.geo_catalog import REGIONS, CITIES, city_info
    assert len(REGIONS) == 8 and any(r["id"] == "minsk-city" for r in REGIONS) and any(r["id"] == "minsk" for r in REGIONS)
    # 关键归因：明斯克市独立；明斯克州是周边城市；其他州正确
    assert city_info("Минск")["id"] == "minsk" and city_info("Минск")["region"] == "minsk-city"
    for c in ["Борисов", "Дзержинск", "Молодечно", "Слуцк"]:
        assert city_info(c)["region"] == "minsk", c
    assert city_info("Барановичи")["region"] == "brest" and city_info("Бобруйск")["region"] == "mogilev"
    assert city_info("Орша")["region"] == "vitebsk" and city_info("Лида")["region"] == "grodno" and city_info("Мозырь")["region"] == "gomel"
    assert city_info("Несуществующий город")["id"] == "other" and city_info("Несуществующий город")["region"] == "other"
    # 内置 geo payload：所有当前活动城市都有非 other 映射（除 truly unknown）
    if SITE.exists():
        h = SITE.read_text(encoding="utf-8")
        gd = json.loads(re.search(r'<script id="geo-data" type="application/json">(.*?)</script>', h, re.S).group(1))
        assert "Минск" in gd["cities"] and gd["cities"]["Минск"]["region"] == "minsk-city"
        ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
        cities = sorted({(e.get("c") or "").strip() for e in ev if e.get("c")})
        missing = [c for c in cities if c not in gd["cities"]]
        assert not missing, f"未映射的当前城市: {missing}"
        assert "__GEO_JSON__" not in h


def test_p13_geo_archive_and_dashboard():
    hist = ROOT / "docs" / "pageviews-history.json"
    if not hist.exists():
        return
    a = json.loads(hist.read_text(encoding="utf-8"))
    g = a.get("geo") or {}
    assert g, "archive 缺 geo 块"
    assert {r["id"] for r in g["regions"]} >= {"minsk-city", "minsk", "brest", "vitebsk", "gomel", "grodno", "mogilev", "other"}
    assert isinstance(g["snapshots"], list) and g["snapshots"]
    assert isinstance(g["days"], list) and g["days"] and g["days"][-1]["date"] >= "2026-12-19"
    assert any(d["date"] == "2026-12-19" for d in g["days"])
    # 当前真实归因（E2E）：明斯克市 1 / 明斯克州 1（鲍里索夫）/ 布列斯特州 1（布列斯特）
    rp = {r["id"]: r["pv"] for r in g["regions"]}
    cp = {c["id"]: c for c in g["cities"] if c.get("pv")}
    assert rp.get("minsk-city", 0) >= 1 and rp.get("minsk", 0) >= 1 and rp.get("brest", 0) >= 1
    assert cp.get("minsk", {}).get("region") == "minsk-city" and cp.get("minsk", {}).get("pv", 0) >= 1
    assert cp.get("borisov", {}).get("region") == "minsk" and cp.get("borisov", {}).get("pv", 0) >= 1
    assert cp.get("brest", {}).get("region") == "brest" and cp.get("brest", {}).get("pv", 0) >= 1
    # 日增量（snapshot 差值）与累计一致；旧日期永不裁剪
    d19 = next(d for d in g["days"] if d["date"] == "2026-12-19")
    assert d19["cities"].get("minsk", 0) >= 1 and d19["regions"].get("minsk-city", 0) >= 1
    dash = (ROOT / "src" / "assets" / OWNER[0].name).read_text(encoding="utf-8") if OWNER else ""
    for m in ["地区浏览（州 → 城市）", "regionList", "cityList", "明斯克市", "明斯克州", "州内占比", "geotable"]:
        assert m in dash, m
    assert "geo-data" not in dash  # dashboard 只读归档，不再拉 30+ 城市计数


def test_p13_geo_daily_merge_retention():
    from src import pageviews_archive as pa
    a = {"schema": 1, "started": "2026-12-19", "days": [], "snapshots": []}
    ok = pa._merge_geo(a, {"minsk": 2, "borisov": 1}, {"minsk-city": 2, "minsk": 1}, "2026-12-19", "2026-12-19T10:00:00Z")
    assert ok and a["geo"]["days"][-1]["cities"] == {"minsk": 2, "borisov": 1}
    ok = pa._merge_geo(a, {"minsk": 3, "borisov": 2}, {"minsk-city": 3, "minsk": 2}, "2026-12-19", "2026-12-19T11:00:00Z")
    assert a["geo"]["days"][-1]["cities"] == {"minsk": 3, "borisov": 2}  # 同日累计（相对昨日前基线）
    ok = pa._merge_geo(a, {"minsk": 5, "borisov": 3, "brest": 4}, {"minsk-city": 5, "minsk": 3, "brest": 4}, "2026-12-20", "2026-12-20T09:00:00Z")
    g = a["geo"]
    assert [d["date"] for d in g["days"]] == ["2026-12-19", "2026-12-20"]  # 旧日保留
    assert g["days"][0]["cities"] == {"minsk": 3, "borisov": 2}  # 旧日不变（保留）
    assert g["days"][1]["cities"] == {"minsk": 2, "borisov": 1, "brest": 4}  # 次日增量
    assert g["days"][1]["regions"] == {"minsk-city": 2, "minsk": 1, "brest": 4}
    assert any(c["id"] == "brest" and c["region"] == "brest" and c["pv"] == 4 for c in g["cities"])
    # 再次同日合并 → 天数不增加、快照追加、历史保留
    pa._merge_geo(a, {"minsk": 7}, {"minsk-city": 7}, "2026-12-20", "2026-12-20T10:00:00Z")
    assert len(a["geo"]["days"]) == 2 and a["geo"]["days"][1]["cities"]["minsk"] == 4 and a["geo"]["days"][0]["cities"] == {"minsk": 3, "borisov": 2}
    assert len(a["geo"]["snapshots"]) == 4


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P13 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P13 FAIL {fn.__name__}: {e}")
    print(f"P13 地区浏览统计测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
