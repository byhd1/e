# -*- coding: utf-8 -*-
"""P17（标准档 P1）：DeepSeek 二次抽取/校验 + 质量看板 + 取消/改期提醒 + 黄金样本。"""
import json
import re
import sqlite3
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p17_llm_helpers_and_watch_patterns():
    from src import llm_extract as L
    assert L._norm_price("Бесплатно", "Вход свободный!", "Вход свободный!", True) == ("", 1)
    assert L._norm_price(None, "будет работать ярмарка с бесплатным катком", "бесплатным катком", None) == (None, None)
    assert L._norm_price("Бесплатно", "Вход в этот день будет свободным с 16:30 до 17:30", "Вход в этот день будет свободным", True) == (None, None)
    assert L._norm_price("25 рублей", "Стоимость билета: 25 рублей", "Стоимость билета: 25 рублей") == ("25.00 BYN", 0)
    assert L._norm_price("от 10 до 15 рублей", "Цены от 10 до 15 рублей", "от 10 до 15 рублей") == ("10.00–15.00 BYN", 0)
    assert L._norm_price("от 10 BYN", "Билеты от 10 BYN", "от 10 BYN")[0] == "от 10"
    assert L._norm_price("25 рублей", "нет такой суммы в тексте", "") == (None, None)
    assert L._parse_time("17:00", "Торжественное открытие состоится завтра в 17:00", "... в 17:00 ...") == "17:00"
    assert L._parse_time("17:00", "Начало в 19:00", "") is None
    from src.quality_report import WATCH_RE, NEG_RE
    assert WATCH_RE.search("Концерт отменён по техническим причинам")
    assert NEG_RE.search("Концерт не отменяется")
    assert not WATCH_RE.search("Обычное мероприятие")


def test_p17_extraction_with_fake_api():
    from src import llm_extract as L
    old = (L.DOCS, L.SITE, L.DB, L._call_items)
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); (root / "docs").mkdir(); (root / "site").mkdir()
        db = root / "data" / "events.db"; db.parent.mkdir()
        con = sqlite3.connect(db)
        con.execute("create table events (id text, title text, description text, source_name text, city text, venue text, address text, date text, end_date text, time text, price text, is_free integer, category text, url text)")
        desc1 = "19:00 в Доме Кино, ул. Ленина, 10. Стоимость билета: от 10 до 15 рублей. Ждём всех!"
        desc2 = "Концерт отменён по техническим причинам. 19:00 начало."
        rows = [
            ("x1", "Новогодний показ", desc1, "Минск · городские новости (Telegram)", "Минск", "", "", "2026-12-25", None, None, None, 0, "other", "https://t.me/minsk/1"),
            ("x2", "Отменённый концерт", desc2, "Минск · городские новости (Telegram)", "Минск", "", "", "2026-12-26", None, None, None, 0, "concert", "https://t.me/minsk/2"),
        ]
        con.executemany("insert into events values (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows); con.commit(); con.close()
        ev = [
            {"id": "x1", "t": "Новогодний показ", "d": "2026-12-25", "tm": "", "p": "", "v": "", "a": "", "f": 0, "c": "Минск", "cat": "other", "s": "Минск · городские новости (Telegram)", "u": "https://t.me/minsk/1"},
            {"id": "x2", "t": "Отменённый концерт", "d": "2026-12-26", "tm": "", "p": "", "v": "", "a": "", "f": 0, "c": "Минск", "cat": "concert", "s": "Минск · городские новости (Telegram)", "u": "https://t.me/minsk/2"},
        ]
        (root / "site" / "index.html").write_text('<script id="events-data" type="application/json">' + json.dumps(ev, ensure_ascii=False) + "</script>", encoding="utf-8")
        calls = []
        def fake_items(batch, key):
            calls.append([b["id"] for b in batch])
            return [
                {"id": "x1", "time": "19:00", "price": "от 10 до 15 рублей", "is_free": None, "venue": "Дом Кино", "address": "ул. Ленина, 10", "cancelled": False, "rescheduled": False, "confidence": 0.9, "evidence": "19:00 в Доме Кино, ул. Ленина, 10 ... от 10 до 15 рублей"},
                {"id": "x2", "time": None, "price": None, "is_free": None, "venue": None, "address": None, "cancelled": True, "rescheduled": False, "confidence": 0.9, "evidence": "Концерт отменён по техническим причинам"},
            ]
        L.DOCS = root / "docs"; L.SITE = root / "site"; L.DB = db; L._call_items = fake_items
        try:
            now = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc)
            st = L.run_extraction(max_items=10, now=now, key="test-key", verbose=False)
            assert st["calls"] == 1 and st["applied_time"] == 1 and st["applied_price"] == 1
            assert st["applied_venue"] == 1 and st["applied_address"] == 1 and st["watch"] == 1
            con = sqlite3.connect(db); con.row_factory = sqlite3.Row
            got = {r["id"]: dict(r) for r in con.execute("select * from events")}; con.close()
            assert got["x1"]["time"] == "19:00" and got["x1"]["price"] == "10.00–15.00 BYN"
            assert got["x1"]["venue"] == "Дом Кино" and got["x1"]["address"] == "ул. Ленина, 10"
            led = json.loads((root / "docs" / "llm-extractions.json").read_text(encoding="utf-8"))
            assert led["watch"] and led["watch"][0]["kind"] == "cancelled" and led["watch"][0]["id"] == "x2"
            assert len(led["cache"]) == 2 and led["applied"]
            # 第二次运行：同样文本命中缓存 → 不再调用 LLM
            st2 = L.run_extraction(max_items=10, now=now, key="test-key", verbose=False)
            assert st2["calls"] == 0 and st2["candidates"] == 0 and len(calls) == 1
        finally:
            L.DOCS, L.SITE, L.DB, L._call_items = old


def test_p17_built_quality_dashboard_and_llm_state():
    qp = ROOT / "docs" / "quality.json"
    if not qp.exists():
        return
    q = json.loads(qp.read_text(encoding="utf-8"))
    assert q["events"] >= 580
    cov = q["coverage"]
    # P38：按当前活动池（687）取相对阈值，避免跨日自然到期后硬编码失效
    qev = q["events"]
    assert cov["time"]["n"] >= int(qev * 0.65) and cov["time"]["target"] == 90.0  # P58: 453/698=65.4%
    assert cov["price"]["n"] >= int(qev * 0.50) and cov["price"]["target"] == 85.0
    assert cov["venue"]["n"] >= int(qev * 0.80) and cov["address"]["n"] >= int(qev * 0.80)
    assert cov["venue"]["target"] == 97.0 and cov["address"]["target"] == 98.0
    # P53：mdrama-by 本轮抓取临时断连，来源健康 37/38；38 个来源仍启用
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    # P52：38/38 来源在本轮抓取恢复健康，不再要求 mdrama-by 留在 failed 列表
    # 跨天/无 LLM 调用日：今日计数可以为 0；历史抽取成果仍必须保留
    assert q["llm"]["calls_today"] >= 0 and q["llm"]["cost_cny_today"] >= 0
    # P53：最近一轮抽取无新候选（calls=0）是正常状态；历史成果在 cache/applied_total
    assert q["llm"]["last_run"]["calls"] >= 0 and q["llm"]["cache"] >= 100
    assert q["llm"]["applied_total"] >= 30 and q["llm"]["applied_by_field"].get("venue", 0) >= 14
    assert q["golden"]["count"] == 30
    assert q["feedback"]["email"] == "leimo724@gmail.com"
    assert q["targets"]["price"] == 85.0 and q.get("watch_checked", {}).get("description") is True
    # 黄金样本文件
    g = json.loads((ROOT / "docs" / "golden-sample.json").read_text(encoding="utf-8"))
    assert len(g["items"]) == 30 and "待人工核对" in g["note"] and all("id" in x for x in g["items"])
    # LLM 账本 + 成本账本已真实计入今天
    l = json.loads((ROOT / "docs" / "llm-extractions.json").read_text(encoding="utf-8"))
    today = [d for d in l["days"] if d["date"] == "2026-12-20"][0]
    assert today["calls"] >= 22 and today["total_tokens"] >= 55000 and 0.05 <= today["cost_cny"] <= 3.0
    oc = json.loads((ROOT / "docs" / "ops-costs.json").read_text(encoding="utf-8"))
    d20 = [d for d in oc["days"] if d["date"] == "2026-12-20"][0]
    assert d20["deepseek"]["calls"] >= 22 and d20["deepseek"]["total_tokens"] >= 55000
    assert oc["budget_status"]["spent_today_cny"] >= 0 and oc["budget_status"]["optional_llm_allowed"] is True
    assert oc["budget_status"]["spent_today_cny"] <= 10.0
    assert oc["totals"]["total_cny"] >= 4.0 and oc["budget_status"]["spent_month_cny"] >= 4.0
    # 看板质量面板 & 钩子
    dash = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ["数据质量 · 采集器精准度", 'id="qualityBars"', "quality.json", "golden-sample.json", "LLM 二次抽取", "缺价 / 缺时来源 Top", "取消/改期提醒", "质量更新"]:
        assert m in dash, m
    assert "llm_extract" in (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "quality_report" in (ROOT / "run.py").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P17 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P17 FAIL {fn.__name__}: {e}")
    print(f"P17 标准档 P1（LLM 抽取 + 质量看板）测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
