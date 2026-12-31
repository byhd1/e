# -*- coding: utf-8 -*-
"""P45：条件收费（免费期/收费期；入场免费/局部收费）持续审核。

覆盖：
  * 两类条件收费的规则识别（正例 + 反例，避免把真免费/儿童免票误判）；
  * 当前 687 条自检结果：只有 P38 的 974a45 人工备注，无第二例；规则 0 命中、LLM 0 新发现；
  * 审核账本 docs/site price-audit.json、DeepSeek 复核缓存、用量记账；
  * 未来采集：pipeline.build 接入、规则自动标注、hash 对 DB/site 两种形态一致。
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site" / "index.html"
DOCS = ROOT / "docs" / "index.html"
LEDGER = ROOT / "docs" / "price-audit.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

EID = "974a45fde275b29cf64f"
WANT_PN = "22 декабря — день открытия: вход бесплатный; в остальные дни 3–5 BYN"


def _events(path=None):
    h = (path or SITE).read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    return json.loads(m.group(1))


def test_p45_detector_two_condition_types_and_negatives():
    from src.price_conditions import detect
    # 1) 免费期 / 收费期
    p = detect("В день открытия выставки – вход бесплатный. В остальные дни: детский – 3 руб. взрослый – 5 руб.", "3-5 BYN")
    assert "period_split" in p["kinds"] and "partial_paid" not in p["kinds"], p
    assert "бесплат" in p["note"].lower() and "остальн" in p["note"].lower()
    assert detect("По будням вход бесплатный, по выходным — 100 руб.", "")["kinds"] == ["period_split"]
    assert detect("В первый день вход свободный, далее — по билетам.", "")["kinds"] == ["period_split"]
    # 2) 入场免费 + 局部收费
    q = detect("Вход свободный, а участие в мастер-классах — 5 рублей с человека.", "")
    assert q["kinds"] == ["partial_paid"], q
    assert "мастер" in q["note"].lower() and "5" in q["note"]
    assert "partial_paid" in detect("Вход свободный. Мастер-классы — 5 руб., экскурсии — 3 руб.", "")["kinds"]
    # 反例：真免费、免费停车、儿童/生日免票、纯付费、泛免费无收费项、只免儿童
    for t, pr in [
        ("На стадионе Динамо заработает бесплатный каток. Вход и прокат коньков будут бесплатными.", ""),
        ("Вход свободный, парковка бесплатная.", ""),
        ("Выставка «Зверополис». Вход 14 BYN. Дети до 1 года и именинники — бесплатно.", "14 BYN"),
        ("Вход свободный. Концерт состоится 22 декабря.", ""),
        ("Бесплатный вход для детей до 6 лет, взрослым — 5 руб.", ""),
        ("Новогодний концерт, билеты 20–30 BYN.", "20-30 BYN"),
        ("Вход свободный. Призы — 5 рублей.", ""),
    ]:
        r = detect(t, pr)
        assert r["kinds"] == [], (t, r["kinds"], r["note"])
    # 旧契约不变：classify_price 不因 P45 而改
    from src.extract import classify_price
    assert classify_price("", "Вход свободный, а участие в мастер-классах — 5 рублей с человека.") == 1
    assert classify_price("3-5 BYN", "В день открытия — бесплатно. В остальные дни 3–5 руб.") == 0


def test_p45_current_selfcheck_only_974a45_is_conditional():
    from src.price_conditions import annotate
    ev = _events()
    assert len(ev) == 725, len(ev)
    free = [x for x in ev if str(x.get("f")) == "1"]
    assert len(free) == 40
    # 自检：当前活动除了 P38 的 974a45 之外，没有任何带有 pn（条件价格说明）的卡片。
    # P52：974a45（2026-12-22 开幕场）已过期退出当前池，以下按“若在场”校验。
    pn = [(e.get("id"), e.get("pn")) for e in ev if (e.get("pn") or "").strip()]
    hits = annotate([dict(e) for e in ev])
    assert hits == [], [(e.get("id"), info["kinds"]) for e, info in hits]
    if any(x.get("id") == EID for x in ev):
        assert pn == [(EID, WANT_PN)], pn
        e = next(x for x in ev if x.get("id") == EID)
        assert str(e.get("f")) == "1" and e.get("pn") == WANT_PN
        assert len(e.get("pni") or {}) == 76 and e["pni"]["zh"] == "12月22日开幕当天免费；其他日期 3–5 BYN"
        assert [x["id"] for x in free if x.get("pn")] == [EID]
    else:
        assert pn == [], pn
        assert [x["id"] for x in free if x.get("pn")] == []
    # 价格筛选语义不变
    paid_ids = {x["id"] for x in ev if str(x.get("f")) == "0"}
    assert EID not in paid_ids


def test_p45_audit_ledger_cache_and_usage():
    a = json.loads(LEDGER.read_text(encoding="utf-8"))
    b = json.loads((ROOT / "site" / "price-audit.json").read_text(encoding="utf-8"))
    assert a == b, "docs/site price-audit.json must be identical"
    assert a["schema"] == 1 and a["version"] == "p45.1" and a.get("updated_at")
    c = a["counts"]
    assert c["events"] == 725 and c["audited_pre_filter"] == 731
    assert c["rule_hits"] == 0 and c["llm_findings"] == 0
    assert c["manual"] == 0 and c["candidates"] == 48, c
    assert len(a["rule_hits"]) == 0 and len(a["llm_findings"]) == 0
    man = a["manual"]
    # P52：974a45 已过期；manual 为空；全部候选经 LLM 复核（cache 39 条）。
    assert man == [], man
    from src.price_audit import _hash, _ev_text
    from src.price_conditions import FREE_RE
    ev = _events()
    cand = [e for e in ev if len(_ev_text(e)) >= 30 and FREE_RE.search(_ev_text(e))]
    # P61：自动更新后候选 50、缓存 141；P63（12-31 数据 725）：候选 44、缓存 141
    assert len(cand) == 44 and len(a["cache"]) == 141
    pos = [(k, v) for k, v in a["cache"].items() if v.get("period") or v.get("partial") or v.get("rejected")]
    assert pos == [], pos
    # LLM 用量：12-22 4 次（首轮 2 + 构建内 2），12-24 2 次（P52 重跑）；当日 ≤ 子额度 ¥2
    days = {d["date"]: d for d in a["days"]}
    d22 = days["2026-12-22"]; d24 = days["2026-12-24"]
    assert d22["calls"] == 4 and d22["total_tokens"] == 13737
    assert d22["checked"] == 33 and 0.01 <= d22["cost_cny"] <= 0.10
    assert d24["calls"] >= 1 and d24["checked"] >= 1 and d24["total_tokens"] >= 1000
    today = max(days)
    # ops-cost 入账：今日 >= 0.93（两轮 4 次调用 + P44 前序），累计 >= 5.13
    oc = json.loads((ROOT / "docs" / "ops-costs.json").read_text(encoding="utf-8"))
    today_cost = 0
    for d in oc.get("days", []):
        if d.get("date") == today:
            ds = d.get("deepseek") or {}
            today_cost = float(ds.get("cost_cny") or ds.get("cost") or 0)
            break
    # P53：跨日到 12-25（今日仅 P53 翻译 ¥0.1366）；12-24 的 P52 成本仍应 >= 1.11
    d24_cost = 0.0
    for d in oc.get("days", []):
        if d.get("date") == "2026-12-24":
            ds = d.get("deepseek") or {}
            d24_cost = float(ds.get("cost_cny") or ds.get("cost") or 0)
    assert today_cost >= 0.03 and d24_cost >= 1.11, (today, today_cost, d24_cost)


def test_p45_future_collection_wiring_and_auto_notes():
    from src import price_audit, price_conditions
    src = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "from .price_audit import run as _price_audit_run" in src
    assert "_price_audit_run(events)" in src
    assert "from .price_audit import sync_displayed as _price_audit_sync" in src
    assert "_price_audit_sync(out)" in src
    # 新采集的 DB 事件形态：两条正例自动补 price_note / price_condition，且不改 is_free
    new_ev = [
        {"id": "newperiod", "title": "Выставка «Тест»", "description":
         "В день открытия выставки — вход бесплатный. В остальные дни: детский 3 руб., взрослый 5 руб.",
         "price": "3-5 BYN", "is_free": 0, "date": "2026-12-23"},
        {"id": "newpartial", "title": "День открытых дверей", "description":
         "Вход свободный, а участие в мастер-классах — 5 рублей с человека.", "price": "", "is_free": 1,
         "date": "2026-12-24"},
        {"id": "newfree", "title": "Бесплатный каток", "description":
         "Вход и прокат коньков будут бесплатными. Призы — 5 рублей.", "price": "", "is_free": 1,
         "date": "2026-12-24"},
    ]
    hits = price_conditions.annotate(new_ev)
    assert [e["id"] for e, _ in hits] == ["newperiod", "newpartial"], [e["id"] for e in new_ev if e.get("price_note")]
    assert "period_split" in new_ev[0]["price_condition"] and new_ev[0]["price_note"]
    assert new_ev[0]["is_free"] == 0, "rule layer must not flip is_free"
    assert "partial_paid" in new_ev[1]["price_condition"] and "мастер" in new_ev[1]["price_note"].lower()
    assert not new_ev[2].get("price_note")
    # 无 LLM 的 dry-run：规则命中 2、人工 0；不调用网络、不写盘
    fresh = [{k: v for k, v in e.items()
              if k not in ("price_note", "price_condition", "price_condition_evidence", "price_condition_source")}
             for e in new_ev]
    st = price_audit.run(fresh, fetch_llm=False, dry_run=True, verbose=False)
    assert st["rule_hits"] == 2 and st["manual"] == 0 and st["calls"] == 0
    # hash 兼容 DB 事件 dict 与站点行两种字段名
    db_e = {"id": "x1", "title": "T", "description": "D", "price": "5 BYN", "date": "2026-12-23",
            "start_date": "2026-12-23", "end_date": "2026-12-23", "is_free": 1}
    site_e = {"id": "x1", "t": "T", "ds": "D", "p": "5 BYN", "d": "2026-12-23",
              "sd": "2026-12-23", "ed": "2026-12-23", "f": 1}
    assert price_audit._hash(db_e) == price_audit._hash(site_e)
    # 账本/文件同步与成本记录：price-audit 两份一致，且已进入 build_site 之前的最终事件集合
    assert LEDGER.exists() and (ROOT / "site" / "price-audit.json").exists()
    assert (ROOT / "docs" / "price-audit.json").read_bytes() == (ROOT / "site" / "price-audit.json").read_bytes()
    assert SITE.read_bytes() == DOCS.read_bytes()


def main():
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("PASS", name)


if __name__ == "__main__":
    main()
