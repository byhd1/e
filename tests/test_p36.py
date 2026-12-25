# -*- coding: utf-8 -*-
"""P36：开放时间（opening hours）全语种本地化。

- 用户反馈（2026-12-21）：活动卡片/弹窗的开放时间在中文界面仍显示俄文（如
  `Вт–Вс 11:00–19:00 · Пн — выходной`）。
- 7 条原文案翻译为 76 语种 → `data/opening_hours_i18n.json`；
- 构建时用机翻表补齐 `ohi`，并保留原有手动 override（62ca 等）优先；
- 构建产物与 docs 同步；旧会话/统计/模板不改。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _h(p):
    return p.read_text(encoding="utf-8")


def _catalog():
    return json.loads(_h(ROOT / "config" / "languages.json"))["languages"]


def _map():
    return json.loads(_h(ROOT / "data" / "opening_hours_i18n.json"))


def _index_events():
    h = _h(ROOT / "site" / "index.html")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    return json.loads(m.group(1))


def test_p36_map_covers_all_languages_and_preserves_times():
    cat = _catalog()
    langs = [x["code"] for x in cat]
    mp = _map()
    meta = mp["_meta"]
    strings = mp["strings"]
    assert meta["languages"] == 76 and meta["strings"] == 7
    assert meta["ordered_languages"] == langs, "language order must match config/languages.json"
    assert list(strings) == [
        "Пн–Пт 16:00–21:00 · Сб–Вс 12:00–22:00",
        "Ежедневно 08:00–20:00, без выходных · 31 декабря 08:00–16:00",
        "Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной",
        "12:00–20:00",
        "Ежедневно 12:00–22:00 · 25 декабря, 1, 2 и 7 января — до 20:00",
        "Ежедневно 11:00–20:00, без обеда и выходных",
        "Вт–Вс 11:00–19:00 · Пн — выходной",
    ]
    for src, vals in strings.items():
        assert set(vals) == set(langs), f"{src}: language keys mismatch"
        times = re.findall(r"\d{1,2}:\d{2}", src)
        digits = re.findall(r"\d+", src)
        for lang in langs:
            v = vals[lang]
            assert isinstance(v, str) and v.strip(), (lang, src)
            assert re.findall(r"\d{1,2}:\d{2}", v) == times, (lang, src, v)
            assert len(re.findall(r"\d+", v)) >= len(digits), (lang, src, v)
            if lang == "ru":
                assert v == src
    # natural wording for the exact event the user reported (5a1645761fdaeae37e34)
    src5 = "Вт–Вс 11:00–19:00 · Пн — выходной"
    assert "周二至周日" in strings[src5]["zh"] and "周一休息" in strings[src5]["zh"]
    assert "Tue–Sun" in strings[src5]["en"] and "Mon" in strings[src5]["en"] and "closed" in strings[src5]["en"]
    assert "Di–So" in strings[src5]["de"] and "Ruhetag" in strings[src5]["de"]
    assert "火～日" in strings[src5]["ja"] and "月曜休み" in strings[src5]["ja"]
    # the pure numeric string keeps the two times in every language (ja uses full-width wave dash)
    for lang in langs:
        v = strings["12:00–20:00"][lang]
        assert "12:00" in v and "20:00" in v, (lang, v)


def test_p36_build_helpers_prefer_manual_override():
    from src import build_site

    table = build_site._load_opening_hours_i18n()
    assert len(table) == 7 and all(len(v) == 76 for v in table.values())
    src = "Вт–Пт 12:00–19:00 · Сб–Вс 11:00–21:00 · Пн — выходной"
    assert build_site._merge_opening_hours_i18n(src, None)["zh"] == table[src]["zh"]
    assert build_site._merge_opening_hours_i18n(src, {"zh": "人工值"})["zh"] == "人工值"
    assert build_site._merge_opening_hours_i18n(src, {"zh": "人工值"})["en"] == table[src]["en"]
    assert build_site._merge_opening_hours_i18n("", {}) == {}
    bs = _h(ROOT / "src" / "build_site.py")
    for anchor in [
        "def _load_opening_hours_i18n()",
        "def _merge_opening_hours_i18n(oh, existing, table=None)",
        'opening_hours_i18n = _load_opening_hours_i18n()',
        '_merge_opening_hours_i18n(row["oh"], row["ohi"], opening_hours_i18n)',
        '"oh": e.get("opening_hours") or ""',
        '"ohi": e.get("opening_hours_i18n") or {}',
    ]:
        assert anchor in bs, anchor


def test_p36_built_events_have_localized_hours():
    ev = _index_events()
    assert len(ev) == 724  # P53
    langs = [x["code"] for x in _catalog()]
    oh_events = [e for e in ev if e.get("oh")]
    assert len(oh_events) == 6  # P54：原有带开放时间活动中有 1 条随跨日/新数据过期
    table = _map()["strings"]
    for e in oh_events:
        ohi = e.get("ohi") or {}
        assert set(ohi) == set(langs), (e["id"], len(ohi))
        for lang in langs:
            assert isinstance(ohi[lang], str) and ohi[lang].strip(), (e["id"], lang)
            if e["oh"] in table:
                assert ohi[lang] == table[e["oh"]][lang], (e["id"], lang)
    by_id = {e["id"]: e for e in ev}
    # the user's screenshot event: 5a1645761fdaeae37e34 (Витебская ратуша)
    x = by_id["5a1645761fdaeae37e34"]
    assert x["oh"] == "Вт–Вс 11:00–19:00 · Пн — выходной"
    assert "周二至周日 11:00–19:00" in x["ohi"]["zh"] and "周一休息" in x["ohi"]["zh"]
    assert "Tue–Sun 11:00–19:00" in x["ohi"]["en"] and "Mon — closed" in x["ohi"]["en"]
    # new approval 03441: title + opening hours applied; zh hours translated
    y = by_id["03441c1979d6c521ed5a"]
    assert y["ohi"]["zh"] == "周一至周五 16:00–21:00 · 周六至周日 12:00–22:00"
    assert y["ohi"]["de"] == "Mo–Fr 16:00–21:00 · Sa–So 12:00–22:00"
    # 62ca manual override wins over the generic table (all 3 languages)
    z = by_id["62ca52b139063891c48a"]
    assert z["ohi"]["zh"].startswith("周二至周五") and "周一闭馆" in z["ohi"]["zh"]
    assert z["ohi"]["en"].startswith("Tue–Fri") and "Mon closed" in z["ohi"]["en"]
    assert z["ohi"]["ru"].startswith("Вт–Пт")
    # source oh values untouched
    assert x["oh"].startswith("Вт–Вс") and y["oh"].startswith("Пн–Пт")


def test_p36_docs_synced_and_template_contract():
    tpl = _h(ROOT / "src" / "template.html")
    site = ROOT / "site" / "index.html"
    docs = ROOT / "docs" / "index.html"
    assert _h(site) == _h(docs), "docs/index.html must mirror site/index.html"
    sdata = _h(ROOT / "site" / "data.json")
    ddata = _h(ROOT / "docs" / "data.json")
    assert sdata == ddata, "docs/data.json must mirror site/data.json"
    data = json.loads(sdata)
    assert len(data) == 724  # P53
    oh = [e for e in data if e.get("oh")]
    assert len(oh) == 6 and all(len(e["ohi"]) == 76 for e in oh)
    # P36 only relied on the pre-existing eventHours() reader; P37 (and later
    # UI work) may extend the template, so no longer freeze the whole file.
    assert 'function eventHours(e)' in tpl and "e.ohi" in tpl and "return e.oh || \"\"" in tpl
    # P21/P35 critical markup kept
    for anchor in ['id="evOverlay"', 'id="dayNav"', 'id="list"', 'window.__p1Ready']:
        assert anchor in tpl, anchor
    # No new UI translation keys (224 existing keys only).
    m = re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', _h(site), re.S)
    assert m, "ui-data block missing from built page"
    ui = json.loads(m.group(1))
    assert len(ui) == 71 and all(len(v["strings"]) == 224 for v in ui.values())


def test_p36_cost_ledger_has_translation_usage():
    usage = json.loads(_h(ROOT / "p36_audit" / "translate_usage_total.json"))["usage"]
    assert usage["calls"] == 78 and usage["total_tokens"] == 41405
    assert usage["prompt_tokens"] == 24420 and usage["completion_tokens"] == 16985
    oc = json.loads(_h(ROOT / "docs" / "ops-costs.json"))
    day = next(d for d in oc["days"] if d["date"] == "2026-12-21")
    ds = day["deepseek"]
    assert ds["calls"] >= 78 and ds["total_tokens"] >= 41405
    assert ds["cost_cny"] >= 0.099 and ds["basis"] == "actual_usage"
    bs = oc["budget_status"]
    # "Today" rolls over at Minsk midnight; the P36 spend stays in the month
    # total and in the 2026-12-21 day bucket above, so only cap today safely.
    assert 0 <= bs["spent_today_cny"] < bs["daily_budget_cny"] * 0.8
    assert bs["spent_month_cny"] >= 4.199


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P36 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P36 FAIL {fn.__name__}: {e}")
    print(f"P36 开放时间本地化测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
