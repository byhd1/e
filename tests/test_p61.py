# -*- coding: utf-8 -*-
"""P61 采集器 2.0：多活动结构化抽取 + 日程契约 + 按帖安全替换。"""
import json
import sqlite3
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
NOW = datetime(2026, 12, 28, 10, 0, tzinfo=timezone(timedelta(hours=3)))


def _contracts():
    from src.collector import contracts
    return contracts


def test_p61_schedule_contracts():
    c = _contracts()
    td = date(2026, 12, 28)
    # 连续每天 >=7 天 → 单个区间（time 置空；与 P60 长活动一致）
    o = c.expand_schedule({"start_date": "2026-12-26", "end_date": "2027-01-07", "time": "19:00"}, td)
    assert len(o) == 1 and o[0]["date"] == "2026-12-26" and o[0]["end_date"] == "2027-01-07" and o[0]["time"] is None
    # 2–6 天：逐日；过去日过滤
    o = c.expand_schedule({"start_date": "2026-12-28", "end_date": "2026-12-31", "time": "12:00"}, td)
    assert [x["date"] for x in o] == ["2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31"]
    assert all(x["time"] in ("12:00", "12:00") for x in o)
    # 周末 + 时间
    o = c.expand_schedule({"start_date": "2026-12-26", "end_date": "2027-01-04",
                           "weekdays": [6, 7], "time": "17:00"}, td)
    assert [x["date"] for x in o] == ["2027-01-02", "2027-01-03"]
    # 每周无截止 → 4 周左右；不折叠成区间
    o = c.expand_schedule({"start_date": "2026-12-26", "weekdays": [6], "time": "19:00"}, td)
    assert len(o) >= 3 and all(x["date"] >= "2026-12-28" and x["end_date"] is None for x in o)
    # 明确日期列表
    o = c.expand_schedule({"dates": ["2026-12-30", "2027-01-02", "2026-12-01"], "time": "18:00"}, td)
    assert [x["date"] for x in o] == ["2026-12-30", "2027-01-02"]
    # 时间段
    assert c.norm_time("19:00–22:00") == "19:00–22:00"
    assert c.norm_time("19:00-22:00") == "19:00–22:00"
    assert c.norm_time("10:00, 12:00 и 14:00") == ""
    assert c.norm_time("10:00, 12:00, 14:00") == "10:00, 12:00, 14:00"
    # P61 回归：只写了结束日期（«до 31 января»）的已在进行事件，可回退到发帖日；
    # «ежедневно с 22 декабря» + 文本里 сокращённые дни «1 и 7 января» → 区间到 01-07。
    o = c.expand_schedule({"start_date": None, "end_date": "2027-01-31", "time": ""},
                          td, default_start="2026-12-26")
    assert o == [{"date": "2026-12-26", "end_date": "2027-01-31", "time": None, "all_day": True}]
    o = c.expand_schedule({"start_date": "2026-12-22", "end_date": None,
                           "weekdays": [1, 2, 3, 4, 5, 6, 7], "time": "12:00–22:00"},
                          td, text="Ежедневно с 12:00 до 22:00. 25 и 31 декабря, 1 и 7 января — сокращённые дни.")
    assert o == [{"date": "2026-12-22", "end_date": "2027-01-07", "time": None, "all_day": True}]
    bad = c.normalize_decision({"is_event": True, "events": [
        {"title": "X", "start_date": "2026-12-22", "end_date": None, "weekdays": [1, 2, 3, 4, 5, 6, 7]}]},
        "", td)
    assert bad["is_event"] is False and bad["llm_claimed_event"] is True


def test_p61_llm_dates_are_enriched_by_raw_recurrence():
    c = _contracts()
    text = ("Каждую пятницу, субботу и воскресенье с 26 декабря по 13 января "
            "приглашаем в резиденцию Деда Мороза. 31 декабря, 1, 2 и 3 января — "
            "праздничные программы. 7, 8, 9, 10 и 13 января — встречи. Время: 18:00–21:00.")
    raw = {"is_event": True, "events": [{
        "title": "Резиденция Деда Мороза", "city": "Гомель",
        "start_date": "2026-12-31", "end_date": "2027-01-13",
        "dates": ["2026-12-31", "2027-01-07", "2027-01-13"],
        "time": "18:00–21:00", "category": "festival", "is_free": True,
    }]}
    dec = c.normalize_decision(raw, text, date(2026, 12, 28), src_city="Гомель",
                               src_start="2026-12-26T10:00:00+03:00")
    assert dec["is_event"] is True
    got = sorted(x["date"] for x in dec["events"][0]["occurrences"])
    assert got == ["2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03",
                   "2027-01-07", "2027-01-08", "2027-01-09", "2027-01-10", "2027-01-13"], got


def test_p61_multi_event_normalization_and_free_guard():
    c = _contracts()
    td = date(2026, 12, 28)
    raw = {"is_event": True, "events": [
        {"title": "🎄 Новогодняя ярмарка", "category": "ярмарка", "start_date": "2026-12-28",
         "end_date": "2027-01-03", "time": "11:00–20:00", "city": "г. Минск",
         "venue": "улица Гоголя", "address": "ул. Гоголя", "is_free": True, "confidence": 2},
        {"title": "Город мастеров", "category": "unknown", "dates": ["2026-12-29", "2026-12-30"],
         "time": "12:00", "city": "Минск", "is_free": True, "confidence": 0.8},
    ], "confidence": 0.9, "reason": "два события"}
    text = "Ярмарка бесплатно, вход свободный. Город мастеров."
    d = c.normalize_decision(raw, text, td)
    assert d["is_event"] is True and len(d["events"]) == 2
    e1, e2 = d["events"]
    assert e1["title"] == "Новогодняя ярмарка" and e1["category"] == "fair"
    assert e1["city"] == "Минск" and e1["confidence"] == 1.0 and e1["is_free"] == 1
    assert len(e1["occurrences"]) == 1 and e1["occurrences"][0]["end_date"] == "2027-01-03"
    assert e2["category"] == "other" and [x["date"] for x in e2["occurrences"]] == ["2026-12-29", "2026-12-30"]
    # is_free 守卫：原文没有免费线索时模型说 true 也不记
    d2 = c.normalize_decision({"is_event": True, "events": [
        {"title": "Концерт", "start_date": "2026-12-29", "time": "19:00", "is_free": True}]}, "Концерт в зале", td)
    assert d2["events"][0]["is_free"] is None
    # 非活动
    d3 = c.normalize_decision({"is_event": False, "events": [], "info_title": "Закрытие улицы",
                               "info_category": "road", "reason": "информация"}, "Дорога закрыта", td)
    assert d3["is_event"] is False and d3["events"] == [] and d3["info_category"] == "road"


def test_p61_gate_prompt_parser_compat():
    from src.collector import gate
    assert gate.PROMPT_VERSION == "p61-extract-v2"
    assert "events" in gate._system("2026-12-28") and "weekdays" in gate._system("2026-12-28")
    p = gate._parse_response('{"decisions":[{"id":"x","is_event":true,"events":[{"title":"T"}]}]}', ["x"])
    assert "x" in p and p["x"]["events"][0]["title"] == "T"
    # 兼容旧 P54 单元测试的扁平归一化
    d = gate.normalize_decision({"is_event": True, "category": "концерт", "title": "  Test  ",
                                 "date": "2026-12-31", "time": "19:00", "city": "  Минск ", "confidence": 0.9})
    assert d["is_event"] is True and d["category"] == "concert" and d["title"] == "Test"
    assert d["date"] == "2026-12-31" and d["time"] == "19:00" and d["city"] == "Минск" and d["confidence"] == 0.9
    d3 = gate.normalize_decision({"is_event": False, "title": "x", "date": "2026-12-30", "time": "10:00", "city": "Минск"})
    assert d3["is_event"] is False and d3["date"] == "" and d3["time"] == "" and d3["category"] == ""


def test_p61_core_multi_event_safe_replace_and_info():
    from src import store as store_mod, util
    from src.collector import core, contracts
    td = date(2026, 12, 28)
    with tempfile.TemporaryDirectory() as tmp:
        st = store_mod.Store(Path(tmp) / "t.db")
        cfg = {"settings": {"collector": {"enabled": True, "use_llm": False, "prompt_version": "p61-extract-v2",
                                           "delete_rejected_events": True, "manual_reject_urls": []},
                            "dates": {"days_ahead": 180}, "purge_past_days": 90},
               "sources": [{"id": "tg-test", "name": "Test TG", "type": "telegram",
                            "city": "Минск", "default_category": "festival", "url": "https://t.me/test"}]}
        item_a = {"external_id": "1001", "url": "https://t.me/test/1001", "posted_at": "2026-12-27T12:00:00+03:00",
                  "text": "🎄 Новогодняя ярмарка 29–31 декабря 11:00–20:00, Минск, вход свободный. "
                          "30 декабря гала-концерт 19:00, 10 BYN."}
        item_b = {"external_id": "1002", "url": "https://t.me/test/1002", "posted_at": "2026-12-27T13:00:00+03:00",
                  "text": "Закрытие улицы Ленина 29 декабря — объезд."}
        item_c = {"external_id": "1003", "url": "https://t.me/test/1003", "posted_at": "2026-12-27T14:00:00+03:00",
                  "text": "Реклама скидок магазина."}
        rawa = {"is_event": True, "events": [
            {"title": "Новогодняя ярмарка", "category": "festival", "start_date": "2026-12-29",
             "end_date": "2026-12-31", "time": "11:00–20:00", "city": "Минск", "is_free": True, "confidence": 0.9},
            {"title": "Гала-концерт", "category": "concert", "start_date": "2026-12-30", "time": "19:00",
             "city": "Минск", "price": "10 BYN", "confidence": 0.8}], "confidence": 0.9, "reason": "два"}
        rawb = {"is_event": False, "events": [], "info_title": "Закрытие улицы Ленина", "info_category": "road",
                "reason": "инфо"}
        rawc = {"is_event": False, "events": [], "reason": "реклама"}

        def gate1(s, cfg_, cands, now_, log=None):
            decs = {}
            for c in cands:
                raw = {"1001": rawa, "1002": rawb, "1003": rawc}.get(c["external_id"])
                if raw is None:
                    continue
                d = contracts.normalize_decision(raw, c["text"], now_.date(), 180, c.get("city_hint") or "",
                                                 c.get("default_category") or "")
                d["llm_used"] = 1; d["manual_protect"] = 0; d["fallback"] = False
                d["prompt_version"] = "p61-extract-v2"; d["content_hash"] = c["content_hash"]
                decs[(c["source_id"], c["external_id"])] = d
            return {"decisions": decs, "stats": {"candidates": len(cands), "accepted": 1, "events_accepted": 2,
                                                  "cache_hits": 0, "llm_items": 0, "llm_calls": 0, "cost_cny": 0.0,
                                                  "rejected": 2, "manual_protected": 0, "fallback": 0, "invalid_llm": 0}}

        def fetcher(src, settings, all_sources, log=None):
            return [dict(item_a), dict(item_b), dict(item_c)], {}

        # 预置帖子 B 的旧自动活动（LLM 判非活动且信息帖时，应删旧+入库信息）
        st.upsert_event({"title": "Старое событие", "description": "x", "category": "other", "city": "Минск",
                         "venue": "", "address": "", "date": "2026-12-29", "time": "10:00",
                         "is_free": None, "price": "", "url": "https://t.me/test/1002",
                         "posted_at": "2026-12-27T13:00:00+03:00"}, cfg["sources"][0])
        st.conn.commit()
        n = core.collect(cfg, store=st, fetcher=fetcher, gate_runner=gate1, now=NOW, write_report=False,
                         log=lambda *a, **k: None)
        evs = [dict(r) for r in st.conn.execute("SELECT * FROM events ORDER BY url").fetchall()]
        urls = sorted(e["url"] for e in evs)
        assert urls == ["https://t.me/test/1001", "https://t.me/test/1001#2", "https://t.me/test/1001#3",
                        "https://t.me/test/1001#4"], urls
        assert n == 4
        ev1 = next(e for e in evs if e["url"].endswith("1001"))
        assert ev1["title"] == "Новогодняя ярмарка" and ev1["date"] == "2026-12-29" and ev1["is_free"] == 1
        assert ev1["end_date"] is None and ev1["time"] == "11:00–20:00"
        ev2 = next(e for e in evs if e["url"].endswith("#2"))
        assert ev2["date"] == "2026-12-30" and ev2["title"] == "Новогодняя ярмарка"
        ev3 = next(e for e in evs if e["url"].endswith("#3"))
        assert ev3["date"] == "2026-12-31" and ev3["title"] == "Новогодняя ярмарка"
        ev4 = next(e for e in evs if e["url"].endswith("#4"))
        assert ev4["date"] == "2026-12-30" and ev4["title"] == "Гала-концерт" and ev4["time"] == "19:00"
        # 旧事件被删、信息入库
        assert st.conn.execute("SELECT count(*) FROM events WHERE url='https://t.me/test/1002'").fetchone()[0] == 0
        infos = [dict(r) for r in st.conn.execute("SELECT * FROM infos").fetchall()]
        assert infos and infos[0]["title"] == "Закрытие улицы Ленина" and infos[0]["category"] == "road"
        # 原始帖/运行统计可追溯
        posts = st.conn.execute("SELECT count(*) FROM collector_posts").fetchone()[0]
        assert posts == 3
        run = dict(st.conn.execute("SELECT * FROM collector_runs ORDER BY run_id DESC LIMIT 1").fetchone())
        assert run["sources"] == 1 and run["sources_ok"] == 1 and run["new_events"] == 4
        assert run["events_found"] == 2 and run["raw_posts"] == 3 and run["rejected"] == 2
        # 第二次：同一帖改为一个 7 天连续区间（url=base），旧 #2..#4 应被“按帖安全替换”删掉
        rawb2 = {"is_event": False, "events": [], "reason": "x"}
        rawa2 = {"is_event": True, "events": [
            {"title": "Новогодняя ярмарка", "category": "festival", "start_date": "2026-12-28",
             "end_date": "2027-01-03", "time": "11:00", "city": "Минск", "is_free": True, "confidence": 0.9}],
            "confidence": 0.9, "reason": "range"}

        def gate2(s, cfg_, cands, now_, log=None):
            decs = {}
            for c in cands:
                raw = rawa2 if c["external_id"] == "1001" else rawb2
                d = contracts.normalize_decision(raw, c["text"], now_.date(), 180, c.get("city_hint") or "",
                                                 c.get("default_category") or "")
                d["llm_used"] = 1; d["manual_protect"] = 0; d["fallback"] = False
                d["prompt_version"] = "p61-extract-v2"; d["content_hash"] = c["content_hash"]
                decs[(c["source_id"], c["external_id"])] = d
            return {"decisions": decs, "stats": {"candidates": len(cands), "accepted": 1, "events_accepted": 1,
                                                  "cache_hits": 0, "llm_items": 0, "llm_calls": 0, "cost_cny": 0.0,
                                                  "rejected": 2, "manual_protected": 0, "fallback": 0, "invalid_llm": 0}}

        def fetcher2(src, settings, all_sources, log=None):
            return [dict(item_a), dict(item_b), dict(item_c)], {}
        core.collect(cfg, store=st, fetcher=fetcher2, gate_runner=gate2,
                     now=datetime(2026, 12, 28, 11, 0, tzinfo=timezone(timedelta(hours=3))),
                     write_report=False, log=lambda *a, **k: None)
        evs2 = [dict(r) for r in st.conn.execute("SELECT * FROM events ORDER BY url").fetchall()]
        assert len(evs2) == 1, [(e["url"], e["title"], e["date"], e["end_date"]) for e in evs2]
        assert evs2[0]["url"] == "https://t.me/test/1001"
        assert evs2[0]["date"] == "2026-12-28" and evs2[0]["end_date"] == "2027-01-03"
        assert evs2[0]["time"] in (None, "")
        st.close()


def test_p61_pipeline_wiring_and_llm_chat_max_tokens():
    import inspect
    from src import llm_extract, pipeline
    src = inspect.getsource(llm_extract._chat)
    assert "max_tokens=2500" in src and "int(max_tokens" in src
    ptxt = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "from . import collector" in ptxt and "collector.collect(cfg, only=only, quiet=quiet)" in ptxt
    cfg = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
    assert cfg["settings"]["collector"]["prompt_version"] == "p61-extract-v2"
    ctxt = (ROOT / "src" / "collector" / "core.py").read_text(encoding="utf-8")
    for needle in ("collector_posts", "_replace_covered_events", "_variants_from_decision", "raw_posts",
                   "events_found"):
        assert needle in ctxt, needle
    gtxt = (ROOT / "src" / "collector" / "gate.py").read_text(encoding="utf-8")
    assert "result_json" in gtxt and "weekdays" in gtxt and "p61-extract-v2" in gtxt


def main():
    fns = [test_p61_schedule_contracts, test_p61_llm_dates_are_enriched_by_raw_recurrence,
           test_p61_multi_event_normalization_and_free_guard,
           test_p61_gate_prompt_parser_compat, test_p61_core_multi_event_safe_replace_and_info,
           test_p61_pipeline_wiring_and_llm_chat_max_tokens]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print(f"P61 测试通过：{len(fns)}/{len(fns)}")


if __name__ == "__main__":
    main()
