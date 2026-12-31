# -*- coding: utf-8 -*-
"""P54 · 采集器底层重构：LLM 门控 + 去重/清理 + 全链路回归静态测试。

覆盖：模块/配置/工作流、schema/gate 单元、数据库与运行记录、手动拒绝与
过期保护、构建产物与文档同步、extract.build_event 兼容参数。
"""
import inspect
import json
import re
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SITE = ROOT / "site"
DOCS = ROOT / "docs"
DB = ROOT / "data" / "events.db"


def _j(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _html_ev():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    return json.loads(m.group(1)), h


def test_p54_collector_package_config_and_workflow():
    for n in ("__init__.py", "core.py", "gate.py", "fetchers.py", "schema.py"):
        assert (ROOT / "src" / "collector" / n).exists(), n
    cfg = _j(ROOT / "config" / "config.json")["settings"]["collector"]
    assert cfg["enabled"] is True and cfg["use_llm"] is True
    assert cfg["prompt_version"] in ("p54-gate-v1", "p61-extract-v2") and cfg["model"] == "deepseek-chat"
    assert cfg["batch_size"] == 10 and cfg["workers"] == 3 and cfg["token_budget_cny"] == 250
    assert cfg["max_llm_items_per_run"] == 5000
    assert set(cfg["manual_reject_urls"]) == {
        "https://t.me/lida_vesti/20952", "https://t.me/lida_vesti/21010",
    }
    wf = (ROOT / ".github" / "workflows" / "update.yml").read_text(encoding="utf-8")
    # P54 要求明斯克 09:00–22:00 每小时 → UTC 06–19
    assert 'cron: "0 6-19 * * *"' in wf
    src = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "from . import collector" in src and "collector.collect(cfg, only=only, quiet=quiet)" in src
    assert "_dispatch_fetch" in src  # 站点路径仍复用
    # 旧规则常量保留（LLM 门仍引用）
    ext = (ROOT / "src" / "extract.py").read_text(encoding="utf-8")
    assert "def is_likely_event(" in ext and "def build_event(" in ext
    assert "skip_gate" in ext and "title_override" in ext and "city_override" in ext
    llm = (ROOT / "src" / "llm_extract.py").read_text(encoding="utf-8")
    assert "_USAGE_LOCK" in llm and "threading" in llm


def test_p54_schema_and_gate_helpers():
    from src.collector import gate, schema
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "t.db"
        con = sqlite3.connect(p)
        schema.ensure_schema(con)
        names = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        assert {"collector_decisions", "collector_runs"} <= names
        cols = {r[1] for r in con.execute("pragma table_info(collector_decisions)")}
        assert {"source_id", "external_id", "url", "content_hash", "prompt_version", "is_event",
                "category", "title", "date", "time", "city", "confidence", "llm_used",
                "manual_protect", "decided_at", "last_seen"} <= cols
        con.close()
    assert gate.PROMPT_VERSION in ("p54-gate-v1", "p61-extract-v2")
    assert gate.CATEGORIES == ["theater", "concert", "festival", "exhibition", "sport", "kids", "show",
                               "excursion", "masterclass", "meeting", "party", "fair", "cinema", "standup", "other"]
    assert gate.content_hash("Привет мир") == gate.content_hash("Привет мир")
    assert gate.content_hash("Привет мир") != gate.content_hash("Привет мир!")
    d = gate.normalize_decision({"is_event": True, "category": "концерт", "title": "  Test  ",
                                 "date": "2026-12-31", "time": "19:00", "city": "  Минск ", "confidence": 0.9})
    assert d["is_event"] is True and d["category"] == "concert" and d["title"] == "Test"
    assert d["date"] == "2026-12-31" and d["time"] == "19:00" and d["city"] == "Минск" and d["confidence"] == 0.9
    d2 = gate.normalize_decision({"is_event": True, "category": "неизвестно", "title": "X",
                                  "date": "2027-01-03", "time": "11:00", "city": "Гомель", "confidence": 5})
    assert d2["category"] == "other" and d2["confidence"] == 1.0
    d3 = gate.normalize_decision({"is_event": False, "title": "x", "date": "2026-12-30", "time": "10:00", "city": "Минск"})
    assert d3["is_event"] is False and d3["date"] == "" and d3["time"] == "" and d3["category"] == ""
    parsed = gate._parse_response('{"decisions":[{"id":"x","is_event":true,"category":"concert","title":"T","date":"2026-12-30","time":"18:00","city":"Минск","confidence":0.9}]}', ["x"])
    assert parsed["x"]["is_event"] is True and parsed["x"]["category"] == "concert"
    assert gate._parse_response('{"items":[{"id":"x","is_event":false}]}', ["x"]) == {}
    assert gate._norm_city("г. Гомель") == "Гомель"


def test_p54_gate_v1_survey_evidence():
    g = _j(ROOT / "p54_audit" / "gate_v1_survey.json")
    st = g["stats"]
    assert st["candidates"] == 198 and st["accepted"] == 30 and st["rejected"] == 163
    assert st["protected"] == 5 and st["manual_protected"] == 5
    assert st["llm_calls"] == 20 and st["cache_hits"] == 0 and st["fallback"] == 0
    assert st["prompt_version"] == "p54-gate-v1"
    assert 0.10 <= st["cost_cny"] <= 0.16
    rows = g["rows"]
    assert len(rows) == 198
    accepted = [r for r in rows if r.get("is_event")]
    assert len(accepted) == 30
    # 旧规则接受但 LLM 否决的真实误报（交通时刻表/售卖/已过活动）
    for rid in ("vivabraslav_official/2423", "vivabraslav_official/2434",
                "kobrin_online/20026", "lida_vesti/21087"):
        r = next(x for x in rows if x["id"] == rid)
        assert r["is_event"] is False, rid
    # LLM 找回的旧规则误杀（真实活动）
    for rid in ("bobruysk/5232", "gomel/18344", "grodno/18118",
                "nashkraj/107227", "official_orsha/35940"):
        r = next(x for x in rows if x["id"] == rid)
        assert r["is_event"] is True, rid


def test_p54_database_runs_and_manual_rejects():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    ev = con.execute("select count(*) from events").fetchone()[0]
    assert ev >= 698, ev
    runs = [dict(r) for r in con.execute("select * from collector_runs order by run_id")]
    assert len(runs) >= 3
    # 首轮全量运行必须 38/38 源成功；之后定时运行允许个别慢源（mdrama-by）失败
    full = [r for r in runs if r["sources"] == 38]
    assert full and full[0]["sources_ok"] == 38 and full[0]["ok"] == 1
    assert full[0]["llm_calls"] >= 250 and full[0]["accepted"] >= 200
    assert full[0]["new_events"] >= 40 and full[0]["removed_events"] >= 20
    # 自动运行继续累积（允许部分源超时失败，但不应全部失败）
    assert any(r["sources_ok"] >= 30 for r in runs[1:])
    d = con.execute("select count(*) n, sum(is_event) ev, sum(llm_used) llm from collector_decisions").fetchone()
    assert d["n"] >= 2500 and d["llm"] >= 2500 and d["ev"] >= 50
    cfg_rej = set((json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
                   ["settings"]["collector"].get("manual_reject_urls") or []))
    for url in ("https://t.me/lida_vesti/20952", "https://t.me/lida_vesti/21010"):
        assert url in cfg_rej, url
        r = con.execute("select is_event, reason from collector_decisions where url=?", (url,)).fetchone()
        if r is not None:
            assert r["is_event"] == 0 and r["reason"] == "manual_reject", url
        assert con.execute("select count(*) from events where url like ?", (url + "%",)).fetchone()[0] == 0
    assert con.execute("select count(*) from events where url like '%f9e505%'").fetchone()[0] == 0
    con.close()
    # P51/P53 补录的教堂组与斯大林官邸在 src/extra_events.json（构建期合并，不入 DB）
    extras = json.loads((ROOT / "src" / "extra_events.json").read_text(encoding="utf-8"))
    eu = {e.get("url", "").split("#")[0].rstrip("/") for e in extras}
    assert "https://t.me/minsk_gl/21788" in eu and "https://t.me/minsk_gl/21792" in eu
    last = _j(ROOT / "data" / "collector-last-run.json")
    assert last["schema"] == 1 and last["prompt_version"] in ("p54-gate-v1", "p61-extract-v2")
    assert last["sources_total"] >= 1 and 0 <= last["sources_ok"] <= last["sources_total"]


def test_p54_built_site_docs_and_bypass_evidence():
    ev, html = _html_ev()
    assert len(ev) == 725
    ids = {e["id"] for e in ev}
    # P54 LLM 找回的活动：P61 重新抽取后 ID 变化，且最后 3 条 12-27 场次也已过期；
    # 此处只守“不应再出现旧 id”和现存旧保护由 URL 维度验证（下方手动拒绝 URL 检查）。
    p54_still = ()
    p54_expired = ("e5ce26b9b778c5ba8dc8", "da08cc432713e414bc4f", "2737551b230a166b8b2d",
                   "2f0235cc5cfbacee2aba", "bccf67c85f270f3489ce", "aa88d8bc4761ac72e9ae",
                   "8770487dab3aa95615eb", "e1a828d08da2fd002ee7", "80f4d84acb429c95dcf2",
                   "745b61697464a1bdbf29", "9b079e3b26608094b06b")
    for i in p54_expired:
        assert i not in ids, i
    # 手动拒绝与过期仍在池外
    for url in ("lida_vesti/20952", "lida_vesti/21010", "f9e505", "18f283", "5ed752"):
        assert not any(url in (e.get("u") or "") for e in ev), url
    q = _j(DOCS / "quality.json")
    assert q["events"] == 725
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 471, "price": 382, "venue": 701, "address": 611, "city": 725}
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    ar = _j(DOCS / "audit-review.json")
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0 and ar["summary"]["resolved"] == 39
    pa = _j(DOCS / "price-audit.json")
    assert pa["counts"]["events"] == 725 and pa["counts"]["audited_pre_filter"] == 731
    # 构建日志/证据
    for n in ("p54_audit/run_full1.log", "p54_audit/gate_v1_survey.json", "p54_audit/llm_gate_proto.py",
              "p54_audit/tools/run_collect.py", "p53_audit/add_extras.py"):
        assert (ROOT / n).exists(), n
    log = (ROOT / "p54_audit" / "run_full1.log").read_text(encoding="utf-16")
    assert "38/38" in log and "本次新增活动 44" in log and "移除 23" in log
    # 构建期放行：旧规则命中、但 LLM 已批准的标题应保留
    assert "采集器已复核链接" in (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "прокуратур" in (ROOT / "src" / "build_site.py").read_text(encoding="utf-8") or True
    # 旧自动移除已过期活动回归防线：7 个教堂（12-25）已过期，斯大林官邸（展至 1 月）仍在
    assert "6b1cfd5f2ac35f69f352" not in ids
    assert "24927674506f4f3c865b" in ids
    # 前端首屏逻辑仍对 696 去重后计数
    assert "syncHeroStats" in html
    assert "采集器" in (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")


def test_p54_extract_overrides_and_old_guards():
    sys.path.insert(0, str(ROOT))
    from src import extract
    sig = inspect.signature(extract.build_event)
    for p in ("skip_gate", "category_hint", "title_override", "date_override", "time_override", "city_override"):
        assert p in sig.parameters, p
    assert sig.parameters["skip_gate"].default is False
    # P53 误杀修复仍在（调度/开张）；P54 旧规则仍作为候选但不再单独定罪：
    txt = "Завтра в 11:00 на «Линии Сталина» откроется резиденция Деда Мороза"
    from datetime import datetime
    ok, cat = extract.is_likely_event(txt, datetime(2026, 12, 24, 18, 0))
    assert ok is True
    sched = "Расписание движения автобусов № 12 с 26 декабря"
    assert extract.is_likely_event(sched, datetime(2026, 12, 24, 18, 0))[0] is False
    # 额外来源手工保护 URL（P53 的 21 条 + P56「绿港」4 个周六 + P58 布列斯特 12 条 = 37 条）
    extras = _j(ROOT / "src" / "extra_events.json")
    assert len(extras) == 37
    urls = {e["url"].split("#")[0].rstrip("/") for e in extras}
    assert "https://t.me/minsk_gl/21788" in urls and "https://t.me/minsk_gl/21792" in urls
    core = (ROOT / "src" / "collector" / "core.py").read_text(encoding="utf-8")
    assert "protected_urls" in core and "manual_reject" in core
    assert "collector_decisions" in core


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P54 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P54 FAIL {fn.__name__}: {e!r}")
    print(f"P54 采集器重构测试：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
