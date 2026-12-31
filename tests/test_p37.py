# -*- coding: utf-8 -*-
"""P37: 我的行程 · 住宿地址「地图选住宿」面板（Yandex 地图链接 + OSM 搜索结果自动填入）。

检查：
- 9 条 P37 文案 × 76 语种完整嵌入（独立于 UI_STRINGS 224 条）
- 模板/已构建站/文档站一致，城市包围盒覆盖 17 座城市
- 搜索逻辑（有界优先、全国兜底）、自动填入与持久化
- 不破坏既有 UI key 数量 / 语言数据
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

KEYS = [
    "lodgingPickBtn", "lodgingPickTitle", "lodgingPickLead", "lodgingPickPh",
    "lodgingPickSearch", "lodgingPickOpen", "lodgingPickNone", "lodgingPickError",
    "lodgingPickDone",
]


def _h(p):
    return p.read_text(encoding="utf-8")


def _catalog_codes():
    cat = json.loads(_h(ROOT / "config" / "languages.json"))
    return [x["code"] for x in cat["languages"]], [x["code"] for x in cat["languages"]]


def _p37_json(text):
    m = re.search(r"var P37_UI = (\{.*?\});\n  /\* P37_UI_END \*/", text, re.S)
    assert m, "P37_UI literal not found"
    return json.loads(m.group(1))


def _script_json(html, sid):
    m = re.search(r'<script id="%s" type="application/json">(.*?)</script>' % sid, html, re.S)
    assert m, sid
    return json.loads(m.group(1))


def test_p37_translations_complete():
    raw = json.loads(_h(ROOT / "data" / "p37_ui_i18n.json"))
    codes, _ = _catalog_codes()
    strings = raw["strings"]
    meta = raw["_meta"]
    assert meta["keys"] == KEYS
    assert list(strings) == codes, "language order must match config/languages.json"
    assert len(strings) == 76
    for lang, d in strings.items():
        assert list(d) == KEYS, lang
        for k in KEYS:
            v = d[k]
            assert isinstance(v, str) and v.strip(), (lang, k)
            assert "{" not in v and "}" not in v, (lang, k, v)
    assert strings["zh"]["lodgingPickBtn"] == "地图选住宿"
    assert strings["zh"]["lodgingPickTitle"] == "在地图上选住宿"
    assert strings["zh"]["lodgingPickDone"] == "已填入住宿地址"
    assert "Yandex" in strings["zh"]["lodgingPickOpen"]
    assert strings["ru"]["lodgingPickBtn"] == "Выбрать на карте"
    assert strings["en"]["lodgingPickBtn"] == "Pick on map"
    # the button label should be concise for all languages
    assert max(len(d["lodgingPickBtn"]) for d in strings.values()) <= 32


def test_p37_embedded_in_template_and_site():
    raw = json.loads(_h(ROOT / "data" / "p37_ui_i18n.json"))["strings"]
    tpl = _h(ROOT / "src" / "template.html")
    site = _h(ROOT / "site" / "index.html")
    for name, doc in (("template", tpl), ("site", site)):
        assert doc.count('<style id="p37">') == 1, name
        assert doc.count('id="stayPick"') == 1, name
        assert doc.count("P37_UI_START") == 1, name + ": duplicate P37_UI block"
        assert doc.count("/* ===== P37 stay picker ===== */") == 1, name
        assert doc.count("function stayPickCityBox") == 1, name
        assert doc.count("trip-lodging-pick") >= 3, name
        assert doc.count('data-act="pick-lodging"') >= 1, name
        assert _p37_json(doc) == raw, name + ": P37_UI differs from data file"
        for fn in ("stayPickSearchUrl", "stayPickCityBox", "stayPickTake", "stayPickRun", "stayPickOpen", "stayPickClose"):
            assert ("function " + fn) in doc, (name, fn)
        assert "bounded=1" in doc and "viewbox=" in doc, name
        assert "stayPickSearchUrl(q, box, true)" in doc and "stayPickSearchUrl(q, null, false)" in doc, name
        assert "lodgingPickError" in doc and "lodgingPickNone" in doc, name
    # HTML structure: pick button lives in the same row as the lodging input
    m = re.search(r"function tripDayHTML\(tp, day\)\{(.*?)\n  function tripPlanHas", tpl, re.S)
    assert m
    body = m.group(1)
    assert 'class="trip-lodging-row"' in body
    assert 'class="trip-lodging-pick"' in body
    assert 'data-act="pick-lodging"' in body
    assert 'data-tf="lodging"' in body
    # event wiring (a dedicated delegated click listener opens the picker for the clicked day)
    assert 'closest(\'[data-act="pick-lodging"]\')' in tpl
    assert "stayPickOpen(b.getAttribute(\"data-day\"))" in tpl
    assert "stayPickClose()" in tpl and "Escape" in tpl
    assert "stayPickTrigger" in tpl


def test_p37_ui_key_counts_unchanged():
    build = _h(ROOT / "src" / "build_site.py")
    i = build.index("UI_STRINGS = {")
    seg = build[i:]
    m = re.search(r"\n        \}\n", seg)
    assert m
    ui = ast.literal_eval(seg[:m.end()].split("=", 1)[1].strip())
    assert len(ui) == 224, len(ui)
    assert not (set(KEYS) & set(ui)), "P37 keys must stay in the separate P37 dictionary"
    site = _h(ROOT / "site" / "index.html")
    ui_data = _script_json(site, "ui-data")
    assert len(ui_data) == 71
    for lang, d in ui_data.items():
        assert len(d["strings"]) == 224, (lang, len(d["strings"]))
    # and the runtime DATA (via P37_UI) can resolve every key in ru / en / zh
    p37 = _p37_json(site)
    for lang in ("ru", "en", "zh"):
        assert all(p37[lang][k] for k in KEYS)


def test_p37_city_bboxes_cover_site_cities():
    site = _h(ROOT / "site" / "index.html")
    cities = _script_json(site, "cities-data")
    m = re.search(r"var STAY_CITY_BOX = (\{.*?\});\n  function stayPickCityBox", site, re.S)
    assert m, "STAY_CITY_BOX not found"
    box = json.loads(m.group(1))
    # P61：自动更新后站内城市 18（含 Красный Берег）；bbox 允许保留暂无活动的旧城（Берёза/Кобрин/Полоцк）；P62 增 Речица
    assert set(cities) <= set(box), set(cities) - set(box)
    assert 17 <= len(cities) <= 20 and len(cities) <= len(box) <= 23
    for k, v in box.items():
        assert len(v) == 4, (k, v)
        l, t, r, b = v
        assert 22 <= l < r <= 32, (k, v)
        assert 51 <= b < t <= 57, (k, v)
    # Minsk box must contain the city centre used for Yandex links
    l, t, r, b = box["Минск"]
    assert l <= 27.5615 <= r and b <= 53.9023 <= t
    # the city list includes the major cities (sanity against accidental data drop)
    assert {"Минск", "Брест", "Витебск", "Гомель", "Гродно", "Могилёв", "Лида", "Бобруйск"} <= set(cities)
    ls, ts, rs, bs = box["Слуцк"]
    assert ls <= 27.5530 <= rs and bs <= 53.0274 <= ts


def test_p37_docs_synced_and_safe_rendering():
    site = _h(ROOT / "site" / "index.html")
    docs = _h(ROOT / "docs" / "index.html")
    assert docs == site, "docs/index.html must match site/index.html"
    assert docs.count('<style id="p37">') == 1
    assert docs.count("P37_UI_START") == 1
    # untrusted geocoder strings must never be inserted with innerHTML
    m = re.search(r"function stayPickRender\(list\)\{(.*?)\n  function stayPickTake", site, re.S)
    assert m
    render = m.group(1)
    assert 'b.querySelector("b").textContent = nm' in render
    assert 'b.querySelector("small").textContent = r._addr' in render
    assert 'b.title = r.display_name' in render
    assert "innerHTML = \"\"" in render or "innerHTML = ''" in render


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P37 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P37 FAIL {fn.__name__}: {e}")
    print(f"P37 住宿地图选择测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
