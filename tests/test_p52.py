# -*- coding: utf-8 -*-
"""P52 区域漏采补充（11 条：Гомель/Гродно/Барановичи/Лида）+ 跨日 588→687 收尾。

用户 2026-12-24 反馈其他城市可能漏采：抓取 38 来源后，把 Telegram 地区频道里
近期可核对的 11 条活动写入 `src/extra_events.json`，由 pipeline 在构建最后并入；
同时把 Кобрин 加入地图住宿城市 bbox 表。P53 之后 extras 已扩大到 21 条、站点 698 活动；
本文件只守 P52 的原始 11 条与既有契约（过期/被过滤的 2 条见 EXPECTED_MISSING）。
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SITE = ROOT / "site"
DOCS = ROOT / "docs"
EXTRA = ROOT / "src" / "extra_events.json"
EXTRA_IDS = {
    "5147884ae6abba3aa4ba", "30a5fcadf2e27b0dc307", "01c5ddaf30d8821a8feb",
    "881c2d37e54b621d8bbf", "f9e505a2a56e261a04ab", "6dff84ab373f353fe7f9",
    "5ed752a3ebd219f094ee", "211e238bb5ae12d6dabb", "945bd19a50fceb720c02",
    "29e39d0d401ca4d6f107", "7bf54b395515646fc1fd",
}
# Гродно 12-31 «Новогодние гуляния…» 的原始描述含 «обращение Президента»，
# 命中既有审核关键词黑名单（президент → 新闻/政治过滤），不展示；其余 10 条并入。
EXPECTED_BLOCKED = {"f9e505a2a56e261a04ab"}
# P53：5ed752…（12-24 Барановичи）跨日后被 pipeline 主动过滤；P52 其余 9 条仍在。
# P55（12-26）：12-25 单日活动自然过期，5 条 P52 补充活动退出当前池。
EXPECTED_EXPIRED = {"5147884ae6abba3aa4ba", "30a5fcadf2e27b0dc307", "01c5ddaf30d8821a8feb",
                    "881c2d37e54b621d8bbf", "211e238bb5ae12d6dabb", "945bd19a50fceb720c02"}
EXPECTED_MISSING = EXPECTED_BLOCKED | {"5ed752a3ebd219f094ee"} | EXPECTED_EXPIRED


def _site_events():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    return json.loads(m.group(1)), h


def test_p52_extra_events_source_shape_and_regions():
    data = json.loads(EXTRA.read_text(encoding="utf-8"))
    assert isinstance(data, list) and len(data) >= 11, len(data)
    p52 = [e for e in data if e["id"] in EXTRA_IDS]
    ids = [e["id"] for e in p52]
    assert len(ids) == 11 and set(ids) == EXTRA_IDS
    cities = {}
    for e in p52:
        cities[e["city"]] = cities.get(e["city"], 0) + 1
        assert e["title"].strip() and e["description"].strip() and e["venue"].strip()
        assert e["date"] >= "2026-12-24" and e["url"].startswith("https://t.me/")
        assert e["source_name"] and e["category"] and e["is_free"] == 1
    assert cities == {"Гомель": 4, "Гродно": 2, "Барановичи": 2, "Лида": 3}, cities
    g = next(e for e in p52 if e["id"] == "5147884ae6abba3aa4ba")
    assert "Танцуют все" in g["title"] and g["date"] == "2026-12-25" and g["time"] == "16:00–17:00"
    assert g["city"] == "Гомель" and g["url"] == "https://t.me/gomel/18345"


def test_p52_pipeline_override_and_readme_wiring():
    from src import event_overrides
    assert len(event_overrides.EXTRA_EVENTS) >= 11
    assert EXTRA_IDS <= {e["id"] for e in event_overrides.EXTRA_EVENTS}
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "from .event_overrides import EXTRA_EVENTS" in pipe
    assert "人工补充漏采活动（P52）" in pipe
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p52.py" in gs
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p52"' in tc
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P52" in rd and "687" in rd and "extra_events" in rd
    assert (ROOT / "p52_audit" / "P52报告.md").exists()


def test_p52_built_events_counts_cities_and_csv():
    ev, h = _site_events()
    assert len(ev) == 725, len(ev)
    by = {e["id"]: e for e in ev}
    assert EXTRA_IDS - EXPECTED_MISSING <= set(by), EXTRA_IDS - EXPECTED_MISSING - set(by)
    assert (EXTRA_IDS - set(by)) == EXPECTED_MISSING, EXTRA_IDS - set(by)
    if "5147884ae6abba3aa4ba" in by:
        g = by["5147884ae6abba3aa4ba"]
        assert g["t"].startswith("«Танцуют все»") and g["d"] == "2026-12-25" and g["tm"] == "16:00–17:00"
        assert g["c"] == "Гомель" and g["v"].startswith("площадка перед Дворцом культуры") and g["a"] == "пр-т Космонавтов, 22"
        assert g["u"] == "https://t.me/gomel/18345" and g["f"] == 1 and g["cat"] == "festival"
        assert len(g.get("tl") or {}) == 75 and "大家跳舞" in g["tl"]["zh"]
    # 跨日：P52 已把 974a45 等过期/重复移出；P55 后 12-25 的单日活动不再在当前池
    assert "974a45fde275b29cf64f" not in by
    assert "452196969b3e03e25257" not in by
    from collections import Counter
    cnt = Counter("free" if x.get("f") == 1 else ("paid" if x.get("f") == 0 else "none") for x in ev)
    assert cnt == {"free": 40, "paid": 570, "none": 115}, cnt
    # 所有 extra 都在 data.json / events.csv；Кобрин 进入住宿 bbox 表
    data = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
    assert len(data) == 725 and EXTRA_IDS - EXPECTED_MISSING <= {x["id"] for x in data}
    rows = list(csv.DictReader((SITE / "events.csv").open(encoding="utf-8", newline="")))
    assert len(rows) == 725
    csv_txt = (SITE / "events.csv").read_text(encoding="utf-8")
    assert "площадка перед Дворцом культуры ОАО «Гомсельмаш»" not in csv_txt
    assert "«Зажигаем по-лидски»" in csv_txt and "Фарном костёле" in csv_txt
    tpl = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
    assert '"Кобрин":[' in tpl and '"Городок":[' not in tpl
    cities = json.loads(re.search(r'<script id="cities-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    # P63（12-31 数据 725）：19 城（新增 Речица；Берёза 回来；Столин 已无活动暂退）；bbox 保留 Кобрин，并已补 Речица
    assert len(cities) == 19 and "Речица" in cities and "Берёза" in cities and "Столин" not in cities and "Кобрин" not in cities
    assert "Красный Берег" in cities and '"Красный Берег":[' in tpl and '"Речица":[' in tpl


def test_p52_docs_quality_audit_cost_sync():
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json", "pageviews-history.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    q = json.loads((DOCS / "quality.json").read_text(encoding="utf-8"))
    assert q["events"] == 725
    assert {k: v["n"] for k, v in q["coverage"].items()} == {"time": 471, "price": 382, "venue": 701, "address": 611, "city": 725}
    # P53：mdrama-by 本轮临时断连 → 37/38 健康（38 个来源仍启用）
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    ar = json.loads((DOCS / "audit-review.json").read_text(encoding="utf-8"))
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0 and ar["summary"]["resolved"] == 39
    pa = json.loads((DOCS / "price-audit.json").read_text(encoding="utf-8"))
    assert pa["counts"]["events"] == 725 and pa["counts"]["manual"] == 0 and pa["counts"]["candidates"] == 48
    # P53：条件审核缓存 39→40（多 1 条新文本），历史运行记录仍保留
    assert len(pa["cache"]) >= 82 and len(pa["runs"]) >= 9
    oc = json.loads((DOCS / "ops-costs.json").read_text(encoding="utf-8"))
    bs = oc["budget_status"]
    # P56：今天（12-27）成本仅 P56 重建 55 次调用 ¥0.0318；历史 P52/P53 成本仍保留
    assert bs["spent_today_cny"] >= 0.03 and bs["spent_month_cny"] >= 11.95
    day24 = next(d for d in oc["days"] if d["date"] == "2026-12-24")
    assert day24["total_cny"] >= 1.11
    # P52 没有修改 P45 的收费/免费交互；P53 新增的 10 条中 9 条免费 + 1 条收费（斯大林防线）
    assert "function priceNote(e)" in (ROOT / "src" / "template.html").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P52 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P52 FAIL {fn.__name__}: {e}")
    print(f"P52 区域漏采补充测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
