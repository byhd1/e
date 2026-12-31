# -*- coding: utf-8 -*-
"""P58 · 布列斯特 12-27~30 新年集市 / «Город мастеров» / 列宁广场（补录 12 条并替换旧自动条目）。

用户 2026-12-27 14:20 指出布列斯特遗漏活动；原帖 brest_gl/18156 被旧自动提取成 1 条
`d=12-27..12-30`，因 1–3 天连续展期被 flatten 成单日 12-27，午后即被客户端判为已结束。
本次按 3 类 × 4 天写入 src/extra_events.json（37 条 = 25 + 12），同帖 URL 自动替换旧条，
不修改旧采集器代码。
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
DOCS = ROOT / "docs"
EXTRA = ROOT / "src" / "extra_events.json"

# 3 类 × 4 天
P58 = [
    ("993e1b49ed410763afad", "2026-12-27", "fair", "11:00–20:00", "Новогодняя ярмарка на улице Гоголя",
     "果戈里街新年集市", "New Year Fair on Gogol Street", "улица Гоголя", "торговые ряды от Советской до Куйбышева"),
    ("d264369cbf378d7a7806", "2026-12-28", "fair", "11:00–20:00", "Новогодняя ярмарка на улице Гоголя",
     "果戈里街新年集市", "New Year Fair on Gogol Street", "улица Гоголя", "торговые ряды от Советской до Куйбышева"),
    ("510dd0675495385f1e52", "2026-12-29", "fair", "11:00–20:00", "Новогодняя ярмарка на улице Гоголя",
     "果戈里街新年集市", "New Year Fair on Gogol Street", "улица Гоголя", "торговые ряды от Советской до Куйбышева"),
    ("0ea3d7ebe59afbfbdc56", "2026-12-30", "fair", "11:00–20:00", "Новогодняя ярмарка на улице Гоголя",
     "果戈里街新年集市", "New Year Fair on Gogol Street", "улица Гоголя", "торговые ряды от Советской до Куйбышева"),
    ("e2918938144522b19647", "2026-12-27", "fair", None, "«Город мастеров» и фудкорт на улице Гоголя",
     "果戈里街“工匠之城”与美食广场", "\"City of Masters\" and food court on Gogol Street", "улица Гоголя", "улица Гоголя"),
    ("c5865a13a1f68495733e", "2026-12-28", "fair", None, "«Город мастеров» и фудкорт на улице Гоголя",
     "果戈里街“工匠之城”与美食广场", "\"City of Masters\" and food court on Gogol Street", "улица Гоголя", "улица Гоголя"),
    ("03fdbc177f37a31da5dd", "2026-12-29", "fair", None, "«Город мастеров» и фудкорт на улице Гоголя",
     "果戈里街“工匠之城”与美食广场", "\"City of Masters\" and food court on Gogol Street", "улица Гоголя", "улица Гоголя"),
    ("48c8b925cc8cfbc561f1", "2026-12-30", "fair", None, "«Город мастеров» и фудкорт на улице Гоголя",
     "果戈里街“工匠之城”与美食广场", "\"City of Masters\" and food court on Gogol Street", "улица Гоголя", "улица Гоголя"),
    ("d1d166dc476ae8ef2975", "2026-12-27", "festival", None, "Новогодняя площадка на площади Ленина",
     "列宁广场新年活动场地", "New Year venue on Lenin Square", "площадь Ленина", "площадь Ленина"),
    ("a86c0a2cbe940ee40e8d", "2026-12-28", "festival", None, "Новогодняя площадка на площади Ленина",
     "列宁广场新年活动场地", "New Year venue on Lenin Square", "площадь Ленина", "площадь Ленина"),
    ("345751cd49b26909a5ef", "2026-12-29", "festival", None, "Новогодняя площадка на площади Ленина",
     "列宁广场新年活动场地", "New Year venue on Lenin Square", "площадь Ленина", "площадь Ленина"),
    ("f077d24a73eed8a79ac2", "2026-12-30", "festival", None, "Новогодняя площадка на площади Ленина",
     "列宁广场新年活动场地", "New Year venue on Lenin Square", "площадь Ленина", "площадь Ленина"),
]
P58_IDS = {x[0] for x in P58}
P58_TODAY = "2026-12-31"
P58_EXPIRED = {x[0] for x in P58 if x[1] < P58_TODAY}  # P63（12-31）：12-27~30 全部已过期
P58_LIVE = P58_IDS - P58_EXPIRED
OLD_AUTO_ID = "3c84"


def _j(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _events():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    return json.loads(m.group(1)), h


def test_p58_extra_events_shape_and_schedule():
    extras = _j(EXTRA)
    assert len(extras) == 37, len(extras)
    by = {e["id"]: e for e in extras}
    assert P58_IDS <= set(by), sorted(P58_IDS - set(by))
    for k, (i, d, cat, tm, title, zh, en, venue, addr) in enumerate(P58, 1):
        e = by[i]
        assert e["date"] == d and not e.get("end_date") and not e.get("start_date"), i
        assert e["title"] == title and e["category"] == cat and e["city"] == "Брест", i
        assert e.get("time") == tm, (i, e.get("time"), tm)
        assert e["venue"] == venue and e["address"] == addr, i
        assert e["is_free"] is None and e.get("price") is None, i
        assert e["url"] == "https://t.me/brest_gl/18156#" + str(k), e["url"]
        assert e["sources"] == "tg-brest-gl", i
        assert e["posted_at"] == "2026-12-26T20:21:20+03:00", i
        desc = e["description"].lower()
        for frag in ("праздничные мероприятия", "27–30 декабря"):
            assert frag in desc, (i, frag)
        if tm:
            assert "11:00–20:00" in e["description"], i
    assert len({e["url"].split("#")[0] for e in extras if e["id"] in P58_IDS}) == 1


def test_p58_built_site_titles_replacement_and_counts():
    ev, html = _events()
    assert len(ev) == 725, len(ev)
    by = {e["id"]: e for e in ev}
    assert P58_LIVE <= set(by) and not (P58_EXPIRED & set(by))
    for i, d, cat, tm, title, zh, en, venue, addr in P58:
        if i not in by:
            continue
        e = by[i]
        assert e["d"] == d and e["c"] == "Брест" and e["cat"] == cat, i
        assert (e.get("tm") or None) == tm, (i, e.get("tm"))
        assert e.get("e") in (None, ""), (i, e.get("e"))  # 不能再被 flatten 成已结束
        tl = e["tl"]
        assert len(tl) == 75 and tl["zh"] == zh and tl["en"] == en, i
        assert e.get("v") == venue and e.get("a") == addr, i
        assert e.get("f") is None, (i, e.get("f"))
    # 旧自动条目（同一帖无 # 锚点）已被替换，不再出现
    assert not any((e.get("u") or "") == "https://t.me/brest_gl/18156" for e in ev)
    u = [e for e in ev if (e.get("u") or "").startswith("https://t.me/brest_gl/18156#")]
    assert len(u) == len(P58_LIVE) and {e["id"] for e in u} == P58_LIVE
    # hero 计数仍由 syncHeroStats 在客户端同步
    assert "function syncHeroStats()" in html


def test_p58_docs_quality_audit_ledger_and_archives():
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json", "pageviews-history.json", "llm-extractions.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    ev, _ = _events()
    assert len(ev) == 725
    fc = Counter(str(e.get("f")) for e in ev)
    # P63（12-31 数据 725）：收费 562 / 免费 40 / 未标注 92
    assert fc["0"] == 570 and fc["1"] == 40 and fc["None"] == 115, fc
    q = _j(DOCS / "quality.json")
    assert q["events"] == 725
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 471, "price": 382, "venue": 701, "address": 611, "city": 725}
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    ar = _j(DOCS / "audit-review.json")
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0 and ar["summary"]["resolved"] == 39
    pa = _j(DOCS / "price-audit.json")
    assert pa["counts"]["events"] == 725 and pa["counts"]["audited_pre_filter"] == 731
    rows = list(csv.reader((DOCS / "events.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 726, len(rows)  # header + 725
    oc = _j(DOCS / "ops-costs.json")
    bs = oc["budget_status"]
    assert bs["today"] == "2026-12-31"
    # P58 标题预热 23 标题×75 语：75 calls / 18,710 tokens；今日累计约 ¥0.1623，账本总累计 >= ¥12.1
    assert 0.15 <= bs["spent_today_cny"] <= 6.5, bs["spent_today_cny"]
    assert bs["spent_month_cny"] >= 12.0 and oc["totals"]["total_cny"] >= 12.1
    assert bs["warn"] is False


def test_p58_artifacts_readme_and_report():
    for f in ("p58_audit/build1.log", "p58_audit/prewarm_usage.json", "p58_audit/prewarm.log",
              "p58_audit/probe.mjs", "p58_audit/probe.log", "p58_audit/before_extras.json"):
        assert (ROOT / f).exists(), f
    u = _j(ROOT / "p58_audit" / "prewarm_usage.json").get("usage") or {}
    assert u.get("calls") == 75 and u.get("total_tokens") == 18710, u
    log = (ROOT / "p58_audit" / "build1.log").read_bytes().decode("utf-16", errors="ignore") if \
        (ROOT / "p58_audit" / "build1.log").read_bytes()[:2] == b"\xff\xfe" else \
        (ROOT / "p58_audit" / "build1.log").read_text(encoding="utf-8", errors="ignore")
    assert "网站已生成" in log and "同帖自动活动已替换" in log
    qb = (ROOT / "p58_audit" / "quality1.log").read_bytes()
    qlog = qb.decode("utf-16", errors="ignore") if qb[:2] == b"\xff\xfe" else qb.decode("utf-8", errors="ignore")
    assert "684" in qlog and _j(DOCS / "quality.json")["events"] == 725
    rep_path = ROOT / "p58_audit" / "P58报告.md"
    assert rep_path.exists(), rep_path
    rep = rep_path.read_text(encoding="utf-8")
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    for txt in ("P58", "布列斯特", "Город мастеров", "новогодняя ярмарка", "2026-12-30"):
        assert txt in rep, txt
    assert "P58" in rd and "布列斯特" in rd


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P58 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P58 FAIL {fn.__name__}: {e!r}")
    print(f"P58 布列斯特补录测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
