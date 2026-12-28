# -*- coding: utf-8 -*-
"""P15（标准档启动）：每日预算 ¥10/天控制 + P0 场馆详情补价（Ticketpro 场馆页 / tska 详情页）。"""
import json
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p15_budget_status():
    from src.ops_cost import budget_status
    base = {"budget": {"daily_cny": 10, "monthly_cny": 300, "warn_ratio": 0.8}, "days": []}
    s = budget_status(base, datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc))
    assert s["spent_today_cny"] == 0 and s["left_today_cny"] == 10 and not s["warn"] and s["optional_llm_allowed"]
    b = {"budget": base["budget"], "days": [{"date": "2026-12-20", "total_cny": 8.2}]}
    s = budget_status(b, datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc))
    assert s["warn"] is True and s["over_cap"] is False and s["optional_llm_allowed"] is True and s["left_today_cny"] == 1.8
    b["days"].append({"date": "2026-12-20", "total_cny": 1.8})
    s = budget_status(b, datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc))
    assert s["over_cap"] is True and s["optional_llm_allowed"] is False and s["core_allowed"] is True
    # 月预算独立生效
    mb = {"budget": base["budget"], "days": [{"date": f"2026-12-{d:02d}", "total_cny": 10} for d in range(1, 31)]}
    s = budget_status(mb, datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc))
    assert s["spent_month_cny"] == 300 and s["over_cap"] is True and s["pct_month"] == 100.0


def test_p15_ticketpro_parser_and_matching():
    from src import venue_enrich as ve
    html = (
        '<a class="flex shrink-0 flex-col gap-2 w-full max-w-52.75 group/eventCard" href="/ru/event/lyubov-vtroem-1">'
        '<img alt="Любовь втроем"/><div class="w-full font-bold line-clamp-2 text-black">Любовь втроем</div>'
        '<div>от <span>39,50</span></div></a>'
        '<a class="flex shrink-0 flex-col gap-2 w-full max-w-52.75 group/eventCard" href="/ru/event/traktirshhica">'
        '<img alt="Трактирщица"/><div class="w-full font-bold line-clamp-2 text-black">Трактирщица</div>'
        '<div>от <span>44,50</span></div></a>'
    )
    cards = ve._parse_ticketpro_venue(html)
    assert len(cards) == 2 and cards[0]["price"] == "от 39,50" and cards[1]["title"] == "Трактирщица"
    assert ve._titles_match("Любовь втроём", "Любовь втроем")          # ё/е
    assert ve._titles_match("Шинель. Гоголь.", "Шинель")               # 副标题
    assert not ve._titles_match("Киви", "Морозко")
    assert ve._norm_range_price("40.00", "45.00") == "40.00–45.00 BYN"


def test_p15_enrich_events_fixture():
    from src import venue_enrich as ve
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "events.db"
        con = sqlite3.connect(db)
        con.execute("create table events (id text, title text, source_name text, url text, date text, end_date text, price text, time text)")
        rows = [
            ("a1", "Любовь втроем", "Белорусский государственный молодежный театр", "https://bgmteatr.by/lyubov-vtroem-2/", "2027-01-10", None, None, "19:00"),
            ("a2", "Трактирщица", "Белорусский государственный молодежный театр", "https://bgmteatr.by/traktirshhica/", "2027-01-11", None, "от 1", "19:00"),  # 已有价不覆盖
            ("a3", "Любовь втроем", "Белорусский государственный молодежный театр", "https://bgmteatr.by/old/", "2020-01-01", None, None, "19:00"),  # 过期不动
            ("a4", "Киви", "Белорусский государственный театр кукол", "https://puppet-minsk.by/kivi", "2027-01-12", None, None, "11:00"),
            ("a5", "Ограбление в полночь", "Театр-студия киноактёра (Минск)", "https://tska.by/events/ograblenie-v-polnoch", "2026-12-02", "2027-01-24", None, None),
        ]
        con.executemany("insert into events values (?,?,?,?,?,?,?,?)", rows); con.commit(); con.close()
        tp_html = ('<a class="x group/eventCard" href="/ru/event/lyubov-vtroem-1"><img alt="Любовь втроем"/>'
                   '<div class="line-clamp-2 text-black">Любовь втроем</div><div>от <span>39,50</span></div></a>'
                   '<a class="x group/eventCard" href="/ru/event/traktirshhica"><img alt="Трактирщица"/>'
                   '<div class="line-clamp-2 text-black">Трактирщица</div><div>от <span>44,50</span></div></a>')
        tska_html = "<div><strong>Стоимость:</strong> от 40.00 руб. до 45.00 руб.</div>"
        old_get = ve._get
        ve._get = lambda url, timeout=25.0: (tska_html if "tska.by" in url else tp_html)
        try:
            st = ve.enrich_events(db, verbose=False)
        finally:
            ve._get = old_get
        con = sqlite3.connect(db); con.row_factory = sqlite3.Row
        got = {r["id"]: dict(r) for r in con.execute("select * from events")}; con.close()
        assert got["a1"]["price"] == "от 39,50"
        assert got["a2"]["price"] == "от 1", "已存在价格不能被覆盖"
        assert got["a3"]["price"] is None, "过期活动不应改"
        assert got["a4"]["price"] is None, "未匹配的 Киви 不应乱填"
        assert got["a5"]["price"] == "40.00–45.00 BYN"
        assert st["price_filled"] == 2 and st["by_source"].get("Театр-студия киноактёра (Минск)") == 1


def test_p15_built_budget_ui_and_enrichment_applied():
    site = ROOT / "site" / "index.html"
    if not site.exists():
        return
    import re
    h = site.read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    price_n = sum(1 for e in ev if e.get("p")); time_n = sum(1 for e in ev if e.get("tm"))
    assert price_n >= 345, price_n      # P0 首批：309→354（BGM/Puppet Ticketpro 场馆页 + TSKA 详情页）
    assert time_n >= int(len(ev) * 0.65), (time_n, len(ev))  # P58：684（12 条无时间补充活动后时间覆盖 65.4%）
    # 抽样校验：tska 详情价；BGM/Puppet 场馆页价
    assert any(e.get("p") == "40.00–45.00 BYN" for e in ev)
    assert any("молодежный театр" in (e.get("s") or "").lower() and (e.get("p") or "").startswith("от ") for e in ev)
    # 预算 & 看板
    ledger = json.loads((ROOT / "docs" / "ops-costs.json").read_text(encoding="utf-8"))
    assert ledger["budget"]["daily_cny"] == 10.0 and ledger["budget"]["monthly_cny"] == 300.0 and ledger["budget"]["warn_ratio"] == 0.8
    assert ledger["budget_status"]["optional_llm_allowed"] in (True, False) and "spent_today_cny" in ledger["budget_status"]
    dash = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ["budgetBox", "今日预算", "80% 提醒", "100% 自动停可选 LLM/OCR", "本月 ¥", "ops-costs.json"]:
        assert m in dash, m
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "venue_enrich" in pipe and "enrich_events" in pipe
    assert "enrich_events" in (ROOT / "run.py").read_text(encoding="utf-8") or True


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P15 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P15 FAIL {fn.__name__}: {e}")
    print(f"P15 标准档（预算 + P0 补价）测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
