# -*- coding: utf-8 -*-
"""P19：地区浏览细分——各州/各城市的免费 vs 收费活动浏览。
- 上报：打开活动详情时，在总数 g-r-/g-c- 之外，免费活动加 g-rf-/g-cf-，收费活动加 g-rp-/g-cp-；
  f=null（未标注）只计总数（看板显示为“未细分”）。
- 归档：只对累计>0 的 geo 读免费/收费；snapshots 带 split 字段；split 从 2026-12-20 开始，历史计入 unsplit。
- 看板：州表/城市表新增 免费、收费、未细分 列 + 顶部三格汇总 + 口径说明（三语）。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p19_tracker_and_source_keys():
    tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    for key in ['g-rf-', 'g-cf-', 'g-rp-', 'g-cp-', 'ev.f === 1', 'ev.f === 0']:
        assert key in tpl, key
    pa = (ROOT / "src" / "pageviews_archive.py").read_text(encoding="utf-8")
    for key in ['"g-cf-"', '"g-cp-"', '"g-rf-"', '"g-rp-"', "regions_free", "cities_paid", "unsplit"]:
        assert key in pa, key
    # 未标注（null/undefined）不得被误判为收费：只走 total 分支
    seg = tpl[tpl.index("g-rf-"):tpl.index("g-rf-") + 700]
    assert "else if (ev.f === 0)" in seg and "ev.f == null" not in seg.split("else if")[0]


def test_p19_geo_split_merge_unit():
    from src import pageviews_archive as pa
    a = {"schema": 1, "started": "2026-12-19", "days": [], "snapshots": []}
    # 12-19：只有总数（P13 旧格式）→ 无 split，计入未细分
    ok = pa._merge_geo(a, {"minsk": 1, "borisov": 1}, {"minsk-city": 1, "minsk": 1}, "2026-12-19", "2026-12-19T10:00:00Z")
    assert ok
    g = a["geo"]
    assert "split" not in g["days"][0] and g["regions"][0].get("free") is None
    # 12-20：开始有免费/收费（minsk-city 累计 3 = free 1 + paid 1 + 历史 1；minsk 累计 2 = free 1 + 历史 1）
    ok = pa._merge_geo(a, {"minsk": 2, "borisov": 1}, {"minsk-city": 3, "minsk": 2}, "2026-12-20", "2026-12-20T09:00:00Z",
                       city_free={"minsk": 1}, city_paid={"minsk": 1},
                       region_free={"minsk-city": 1, "minsk": 1}, region_paid={"minsk-city": 1})
    assert ok
    g = a["geo"]; d19, d20 = g["days"]
    assert "split" not in d19 and d19["regions"] == {"minsk-city": 1, "minsk": 1}
    assert d20["split"] is True and d20["regions"] == {"minsk-city": 2, "minsk": 1}
    assert d20["regions_free"] == {"minsk-city": 1, "minsk": 1} and d20["regions_paid"] == {"minsk-city": 1}
    assert d20["cities_free"] == {"minsk": 1} and d20["cities_paid"] == {"minsk": 1}
    assert g["split_from"] == "2026-12-20"
    rm = {r["id"]: r for r in g["regions"]}; cm = {c["id"]: c for c in g["cities"]}
    assert (rm["minsk-city"]["pv"], rm["minsk-city"]["free"], rm["minsk-city"]["paid"], rm["minsk-city"]["unsplit"]) == (3, 1, 1, 1)
    assert (rm["minsk"]["pv"], rm["minsk"]["free"], rm["minsk"]["paid"], rm["minsk"]["unsplit"]) == (2, 1, 0, 1)
    assert (cm["minsk"]["pv"], cm["minsk"]["free"], cm["minsk"]["paid"], cm["minsk"]["unsplit"]) == (2, 1, 1, 0)
    # 同日更新：free 增到 2、paid 仍 1；旧 12-19 不动
    pa._merge_geo(a, {"minsk": 3, "borisov": 1}, {"minsk-city": 4, "minsk": 2}, "2026-12-20", "2026-12-20T10:00:00Z",
                  city_free={"minsk": 2}, city_paid={"minsk": 1},
                  region_free={"minsk-city": 2, "minsk": 1}, region_paid={"minsk-city": 1})
    g = a["geo"]; d20 = g["days"][1]
    assert g["days"][0]["regions"] == {"minsk-city": 1, "minsk": 1}
    assert d20["regions"] == {"minsk-city": 3, "minsk": 1}
    assert d20["regions_free"] == {"minsk-city": 2, "minsk": 1} and d20["regions_paid"] == {"minsk-city": 1}
    rm = {r["id"]: r for r in g["regions"]}
    assert (rm["minsk-city"]["pv"], rm["minsk-city"]["free"], rm["minsk-city"]["paid"], rm["minsk-city"]["unsplit"]) == (4, 2, 1, 1)
    cm = {c["id"]: c for c in g["cities"]}
    assert (cm["minsk"]["pv"], cm["minsk"]["free"], cm["minsk"]["paid"], cm["minsk"]["unsplit"]) == (3, 2, 1, 0)
    # 次日：总数增加但免费/收费都没涨 → 增量全部进 unsplit（未标注/历史）
    pa._merge_geo(a, {"minsk": 3, "borisov": 1}, {"minsk-city": 6, "minsk": 2}, "2026-12-21", "2026-12-21T09:00:00Z",
                  city_free={"minsk": 2}, city_paid={"minsk": 1},
                  region_free={"minsk-city": 2, "minsk": 1}, region_paid={"minsk-city": 1})
    g = a["geo"]; d21 = g["days"][2]
    assert d21["split"] is True and d21["regions"] == {"minsk-city": 2} and d21["regions_free"] == {} and d21["regions_paid"] == {}
    rm = {r["id"]: r for r in g["regions"]}
    assert (rm["minsk-city"]["pv"], rm["minsk-city"]["free"], rm["minsk-city"]["paid"], rm["minsk-city"]["unsplit"]) == (6, 2, 1, 3)
    assert len(g["snapshots"]) == 4
    # 免费+收费+未细分 == 总浏览（所有 geo）
    for r in g["regions"]:
        assert r["free"] + r["paid"] + r["unsplit"] == r["pv"], r
    for c in g["cities"]:
        if "free" in c:
            assert c["free"] + c["paid"] + c["unsplit"] == c["pv"], c


def test_p19_built_archive_and_dashboard():
    hist = ROOT / "docs" / "pageviews-history.json"
    if not hist.exists():
        return
    a = json.loads(hist.read_text(encoding="utf-8")); g = a.get("geo") or {}
    assert g.get("split_from") == "2026-12-20", g.get("split_from")
    split_days = [d for d in g["days"] if d.get("split")]
    assert split_days and split_days[0]["date"] == "2026-12-20"
    assert all("split" not in d for d in g["days"] if d["date"] < "2026-12-20")
    for key in ("regions", "cities"):
        for x in g[key]:
            if "free" in x:
                assert x["free"] + x["paid"] + x["unsplit"] == x["pv"], x
    # split 日起的每日增量之和 == 累计免费/收费
    for rid, rec in ((r["id"], r) for r in g["regions"]):
        if "free" in rec:
            assert sum(d.get("regions_free", {}).get(rid, 0) for d in split_days) == rec["free"]
            assert sum(d.get("regions_paid", {}).get(rid, 0) for d in split_days) == rec["paid"]
    for cid, rec in ((c["id"], c) for c in g["cities"]):
        if "free" in rec and rec["pv"]:
            assert sum(d.get("cities_free", {}).get(cid, 0) for d in split_days) == rec["free"]
            assert sum(d.get("cities_paid", {}).get(cid, 0) for d in split_days) == rec["paid"]
    # snapshots 含 split 字段（最新），老快照保留
    assert any("regions_free" in s for s in g["snapshots"][-2:])
    dash = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ['id="geoBreak"', 'id="geoFree"', 'id="geoPaid"', 'id="geoUnsplit"', 'id="geoSplitNote"', "免费", "收费", "未细分",
              "免费活动浏览", "收费活动浏览", "未细分（历史/未标注）", "splitOf", "tscroll", "geosplit",
              "Беспл.", "Платно", "Неразд.", "Просмотры бесплатных событий", "Free event views", "Paid event views"]:
        assert m in dash, m
    # 看板仍只读归档，不直接拉 geo 计数键
    assert "g-rf-" not in dash and "g-cf-" not in dash and "geo-data" not in dash


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P19 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P19 FAIL {fn.__name__}: {e}")
    print(f"P19 免费/收费地区细分测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
