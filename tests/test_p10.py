# -*- coding: utf-8 -*-
"""P10 票价更正回归：gck.by «Стеклянные браслеты Витебска» 是“开幕日免费、其余日 3/5 BYN”的收费展览。

P10 曾要求不能把整场标成免费；P38 用户反馈后，对 974a45 这一个活动按“22.12 开幕当天免费、
其他日期 3–5 BYN”展示：is_free=1 仅适用于 22 日当天，其余日期用 price_note 说明。
其他 gck.by 活动仍不得误标免费；数据库原始抽取/分类规则（is_free=0）保持不变。"""
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import extract, site  # noqa: E402

SITE = ROOT / "site" / "index.html"
DB = ROOT / "data" / "events.db"
CFG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
EID = "974a45fde275b29cf64f"


def test_p10_conditional_free_rules():
    note = "В день открытия выставки – вход бесплатный. В остальные дни: детский – 3 руб. взрослый – 5 руб."
    assert extract.classify_price("Вход бесплатный", note) == 0
    assert extract.classify_price("3.00–5.00 BYN", note) == 0
    assert extract.classify_price(None, note) == 0
    assert extract.classify_price("Вход бесплатный", "В день открытия выставки — вход бесплатный.") == 1
    assert extract.is_free_event("Вход бесплатный", note, {"id": "gck-by"}) == 0
    # 规则来自用户截图里的 gck 页面原文；不能误伤普通免费活动
    assert extract.classify_price("Вход свободный, приходите!", ) == 1


def test_p10_detail_price_parser():
    html = ("<html><body><h1>«СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА» 6+</h1>"
            "<div class='poster-price'>Вход бесплатный</div>"
            "<div class='body'><p>В Витебске откроется выставка «СТЕКЛЯННЫЕ БРАСЛЕТЫ ВИТЕБСКА».</p>"
            "<p>В день открытия выставки – вход бесплатный.</p>"
            "<p>В остальные дни:</p><p>детский – 3 руб.</p><p>взрослый – 5 руб.</p></div>"
            "</body></html>")
    res = site._detail_price_note(html)
    assert res, "详情页应识别出收费说明"
    price, note = res
    assert price == "3.00–5.00 BYN", price
    assert "В день открытия" in note and "выставк" in note.lower()
    assert "детский — 3 руб." in note and "взрослый — 5 руб." in note
    # 没有条件免费说明的详情页不误改
    assert site._detail_price_note("<html><body><p>Вход бесплатный.</p></body></html>") is None


def test_p10_config_and_persistence_wiring():
    src = next(s for s in CFG["sources"] if s.get("id") == "gck-by")
    assert (src.get("parser") or {}).get("verify_free_detail") is True
    stxt = (ROOT / "src" / "site.py").read_text(encoding="utf-8")
    assert "def _detail_price_note" in stxt and "def _verify_free_detail" in stxt
    assert 'it["price_verified"] = True' in stxt
    # P54：采集主流程迁入 src/collector/core.py（pipeline.update 委托给它）
    ptxt = (ROOT / "src" / "collector" / "core.py").read_text(encoding="utf-8")
    assert 'raw.get("price_verified")' in ptxt and "apply_verified_details" in ptxt
    dbstxt = (ROOT / "src" / "store.py").read_text(encoding="utf-8")
    assert "def apply_verified_details" in dbstxt
    if not DB.exists():
        return
    con = sqlite3.connect(str(DB))
    con.row_factory = sqlite3.Row
    row = con.execute("SELECT * FROM events WHERE id=?", (EID,)).fetchone()
    assert row, "玻璃手镯活动应在库中"
    assert row["price"] == "3.00–5.00 BYN", row["price"]
    assert row["is_free"] == 0, row["is_free"]
    assert row["category"] == "exhibition", row["category"]
    # 卡片/详情不再出现“免费”说明（用户要求更正）；来源页仍可查开幕日信息
    assert not (row["description"] or ""), row["description"]
    # gck.by 其他活动不应被这条规则误改；若出现 gck 免费活动，必须来自来源页明确的“Вход бесплатный”
    # （P62 自动采集到 gck.by «DJ SMASH»：price=«Вход бесплатный»，不是 P38 那条规则误改）
    free_gck = con.execute("SELECT id, title, price FROM events WHERE sources LIKE '%gck-by%' AND is_free=1").fetchall()
    assert all(x["id"] == EID or "бесплат" in (x["price"] or "").lower() for x in free_gck), [(x["id"], x["title"]) for x in free_gck]


def test_p10_built_event_and_budget():
    if not SITE.exists():
        return  # CI 生成 site 之前
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    e = next((x for x in ev if x.get("id") == EID), None)
    if e is None:
        # 2026-12-22 开幕场已过期（P52 起跨日退出当前活动池）：只验证它没有复活
        assert all(x.get("id") != EID for x in ev), "过期的玻璃手镯活动不应出现在当前池"
        assert 580 <= len(ev) <= 800, len(ev)
        assert len(raw) < 6_000_000, len(raw)
        assert len(gzip.compress(raw, 9)) < 2_100_000
        assert "verify_free_detail" in (ROOT / "config" / "config.json").read_text(encoding="utf-8")
        return
    # P38：开幕日（2026-12-22）免费；is_free=1 仅对该场次当日有效，其他日期 3–5 BYN 由 pn/pni 说明
    assert e.get("f") == 1, "P38：12-22 开幕当天免费"
    assert e.get("p") == "3.00–5.00 BYN", e.get("p")
    assert e.get("pn") == "22 декабря — день открытия: вход бесплатный; в остальные дни 3–5 BYN", e.get("pn")
    assert len(e.get("pni") or {}) == 76
    assert "12月22日开幕当天免费" in e["pni"]["zh"] and "3–5 BYN" in e["pni"]["zh"]
    assert "Free on 22 December" in e["pni"]["en"] and "3–5 BYN" in e["pni"]["en"]
    assert e.get("cat") == "exhibition", e.get("cat")
    assert not (e.get("ds") or ""), "卡片不再显示含“免费”的俄文说明"
    assert "免费" not in e.get("ds", "")
    assert (e.get("tl") or {}).get("zh") == "“维捷布斯克的玻璃手镯”"
    free_gck = [x for x in ev if x.get("sid") == "gck-by" and x.get("f") == 1]
    assert [x["id"] for x in free_gck] == [EID], [x["id"] for x in free_gck]
    assert 580 <= len(ev) <= 800, len(ev)
    # P28：76 语种全量内嵌，预算由 2.10MB / 620KB 调到 6.00MB / 2.10MB
    assert len(raw) < 6_000_000, len(raw)
    assert len(gzip.compress(raw, 9)) < 2_100_000
    assert "verify_free_detail" in (ROOT / "config" / "config.json").read_text(encoding="utf-8")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P10 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P10 FAIL {fn.__name__}: {e}")
    print(f"P10 票价更正测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
