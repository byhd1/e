# -*- coding: utf-8 -*-
"""P56 · 2026-12-27「绿港新年节日活动」补全每周六 4 场（12-19 / 12-26 / 01-02 / 01-09）。

用户 2026-12-27 01:43 截图说明：原帖 12-18 发布，“自第二天（12-19）起每周六一名新角色，直到 1 月 9 日”。
旧数据只有 1/9 一场；本次在 src/extra_events.json 追加 4 个周六（12-19、12-26、01-02、01-09），
重建后 12-19/12-26 已过期，只需出现 01-02 与 01-09 两场。无代码逻辑改动。
"""
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SITE = ROOT / "site"
DOCS = ROOT / "docs"
EXTRA = ROOT / "src" / "extra_events.json"

P56 = {
    "11e834d435ed581427df": "2026-12-19",
    "9a69bdd0533685d00aea": "2026-12-26",
    "c99a95899508eea74536": "2027-01-02",
    "b3d20f2d208962d10156": "2027-01-09",
}
VISIBLE = ("c99a95899508eea74536", "b3d20f2d208962d10156")
EXPIRED = ("11e834d435ed581427df", "9a69bdd0533685d00aea")


def _j(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _html_ev():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    return json.loads(m.group(1)), h


def test_p56_extra_saturdays_and_source():
    extras = _j(EXTRA)
    # P58 布列斯特 12 条之后共 37 条
    assert len(extras) == 37, len(extras)
    by = {e["id"]: e for e in extras}
    assert set(P56) <= set(by)
    for i, d in P56.items():
        e = by[i]
        assert e["date"] == d and not e.get("end_date") and not e.get("start_date"), (i, d)
        assert date.fromisoformat(d).weekday() == 5, d  # Saturday
        assert e["title"] == "Новогодние праздники на Зелёной гавани", e["title"]
        assert e["category"] == "festival" and e["city"] == "Минск" and e["is_free"] == 1, i
        assert e["time"] is None and e["price"] is None and e["venue"] is None and e["address"] is None, i
        assert e["url"] == "https://t.me/minsk_gl/21660#" + str(list(P56).index(i) + 1), e["url"]
        assert e["sources"] == "tg-minsk-gl" and e["posted_at"] == "2026-12-18T18:13:12+03:00", i
        for frag in ("Каждую субботу с 19 декабря по 9 января", "бульваре Зелёной гавани, 5",
                     "героями белорусской мифологии", "семейные эстафеты", "фотоквесты",
                     "экскурсионный поезд", "мастер-классы", "горячий чай",
                     "На каждой встрече появится новый сказочный персонаж"):
            assert frag in e["description"], (i, frag)
    # 旧数据里同帖的 1/9 单场已被替换，不重复计入
    assert sum(1 for e in extras if "21660" in e.get("url", "")) == 4
    assert "b3d20f2d208962d10156" in P56


def test_p56_built_site_expiry_titles_and_no_dup():
    ev, html = _html_ev()
    assert len(ev) == 722, len(ev)
    ids = {e["id"] for e in ev}
    assert all(i in ids for i in VISIBLE)
    assert all(i not in ids for i in EXPIRED)
    for i in VISIBLE:
        e = next(x for x in ev if x["id"] == i)
        assert e["d"] == P56[i] and e["c"] == "Минск" and e["f"] == 1, i
        assert not e.get("e") and not e.get("sd") and not e.get("tm"), i  # single-day, time unknown
        assert len(e["tl"]) == 75 and e["tl"]["zh"] == "绿港新年节日活动" and e["tl"]["en"] == "New Year holidays at Zelyonaya Gavan", i
        assert "Каждую субботу с 19 декабря по 9 января" in (e.get("ds") or ""), i
    # 同帖 21660 只有 1/2 与 1/9 两个可见场次（旧 1/9 自动条目已去重）
    u = {}
    for e in ev:
        if "21660" in (e.get("u") or ""):
            u[e["id"]] = (e["u"], e["d"])
    assert set(u) == set(VISIBLE), u
    assert "21660#3" in u[VISIBLE[0]][0] and "21660#4" in u[VISIBLE[1]][0], u
    # 首屏计数与旧日过期一致
    assert "function syncHeroStats()" in html
    assert len(json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', html, re.S).group(1))) == 722


def test_p56_quality_audit_price_csv_and_ledger():
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    q = _j(DOCS / "quality.json")
    assert q["events"] == 722
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 476, "price": 386, "venue": 697, "address": 619, "city": 722}
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    ar = _j(DOCS / "audit-review.json")
    assert ar["summary"]["events_now"] == 722 and ar["summary"]["pending"] == 0 and ar["summary"]["resolved"] == 39
    pa = _j(DOCS / "price-audit.json")
    assert pa["counts"]["events"] == 722 and pa["counts"]["audited_pre_filter"] == 728
    assert pa["counts"]["candidates"] == 53 and len(pa["cache"]) >= 82
    rows = list(csv.reader((DOCS / "events.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 723, len(rows)  # header + 722
    oc = _j(DOCS / "ops-costs.json")
    bs = oc["budget_status"]
    assert bs["today"] == "2026-12-28"
    assert bs["spent_today_cny"] >= 0.0318 - 1e-6, bs["spent_today_cny"]
    assert oc["totals"]["total_cny"] >= 11.9719 - 1e-6, oc["totals"]["total_cny"]
    assert bs["warn"] is False
    day = next(d for d in oc["days"] if d["date"] == "2026-12-28")
    assert day["deepseek"]["calls"] >= 55 and day["deepseek"]["total_tokens"] >= 15557, day["deepseek"]


def test_p56_build_artifacts_and_readme_mentions():
    for f in ("p56_audit/build1.log", "p56_audit/build1_usage.json", "p56_audit/extra_events_before.json",
              "p56_audit/tools/probe_counts.mjs"):
        assert (ROOT / f).exists(), f
    b = (ROOT / "p56_audit" / "build1_usage.json").read_bytes()
    u = json.loads(b.decode("utf-8-sig"))
    assert u["translate"]["calls"] == 54 and u["llm"]["calls"] == 1, u
    assert u["translate"]["total_tokens"] + u["llm"]["total_tokens"] == 15557, u
    rep = (ROOT / "p56_audit" / "P56报告.md").read_text(encoding="utf-8")
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    # P56 报告是当时的发布快照（671 条），保留历史原值
    for txt in ("P56", "绿港新年节日活动", "2027-01-02", "2027-01-09", "671"):
        assert txt in rep, txt
    assert "P56" in rd and "绿港新年节日活动" in rd


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P56 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P56 FAIL {fn.__name__}: {e!r}")
    print(f"P56 绿港活动测试：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
