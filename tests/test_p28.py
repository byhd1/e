# -*- coding: utf-8 -*-
"""P28 静态回归：76 语种目录 / 构建覆盖 / 文字系统 / 日期区域 / 体积预算。

用户请求（2026-12-20）：活动网页添加所有欧洲国家、中亚国家、东南亚国家以及日本、朝鲜的语言选项。
实现：22 个原有语种 + 54 个新增（欧洲 41、中亚 3、东南亚 9、日本 1；朝鲜语由原有 ko 覆盖）。
"""
import gzip
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG_RAW = json.loads((ROOT / "config" / "languages.json").read_text(encoding="utf-8"))
LANGS = CATALOG_RAW["languages"]
CODES = [x["code"] for x in LANGS]
BASE = [x["code"] for x in LANGS if x["region"] == "base"]
NEW = [x["code"] for x in LANGS if x["region"] != "base"]
NEW_SET = set(NEW)
TL_CODES = [c for c in CODES if c != "ru"]          # 75：事件/信息/城市译文
UI_CODES = [c for c in CODES if c not in ("ru", "zh", "en", "hi", "si")]  # 71：构建生成的界面译文
EUROPE = "sq hy az bs bg ca hr cs da nl et fo fi gl ka de el kl hu is ga it lv lb mk mt cnr se no pl pt ro rm gd sr sk sl es sv cy eu".split()
CENTRAL = "ky tg kaa".split()
SEA = "ms id th vi km lo my fil tet".split()
EAST = ["ja"]

TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
TRANS = (ROOT / "src" / "translate.py").read_text(encoding="utf-8")

SITE = None


def _ui_en():
    """从 build_site.py 取英文 UI 源（用于检查新语种是否回退英文）。"""
    i = BUILD.index("UI_STRINGS = {")
    seg = BUILD[i:]
    m = re.search(r"\n        \}\n", seg)
    assert m
    return ast.literal_eval(seg[:m.end()].split("=", 1)[1].strip())


def _site():
    global SITE
    if SITE is None:
        SITE = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    return SITE


def _j(sid):
    m = re.search(
        r'<script[^>]*\bid="%s"[^>]*\btype="application/json"[^>]*>(.*?)</script>' % re.escape(sid),
        _site(), re.S)
    assert m, f"site/index.html 缺少 {sid}"
    return json.loads(m.group(1))


def test_catalog_and_config():
    assert CATALOG_RAW["count"] == 76 == len(LANGS)
    assert len(CODES) == len(set(CODES)) == 76
    assert len(BASE) == 22 and len(NEW) == 54
    assert [x for x in NEW if x in EUROPE] == EUROPE
    assert [x for x in NEW if x in CENTRAL] == CENTRAL
    assert [x for x in NEW if x in SEA] == SEA
    assert [x for x in NEW if x in EAST] == EAST
    assert set(EUROPE) | set(CENTRAL) | set(SEA) | set(EAST) == NEW_SET
    # 每个目录项：本地名 / 英文名 / 中文名均非空，检索无歧义
    for x in LANGS:
        for k in ("code", "native", "en", "zh", "region"):
            assert str(x.get(k) or "").strip(), (x, k)
        for k in ("native", "en", "zh"):
            assert '"' not in x[k], (x["code"], k)
    # 关键新增语言在目录中（欧洲各国官方/共同官方/地区语言、中亚、东南亚、日本）
    for c in ["de", "fr", "es", "it", "pl", "uk", "sr", "bg", "el", "hy", "ka", "fi", "sv", "no",
              "ky", "tg", "kaa", "ms", "id", "th", "vi", "km", "lo", "my", "fil", "tet", "ja"]:
        assert c in CODES, c
    assert "ko" in BASE and "ko" not in NEW  # 朝鲜语由原有 한국어 选项覆盖（标签含 조선말）

    cfg = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
    tr = cfg["settings"]["translation"]
    cfg_codes = ["zh" if c == "zh-CN" else c for c in tr["langs"]]
    assert cfg_codes == TL_CODES, (len(cfg_codes), len(TL_CODES))
    assert len(tr["langs"]) == 75
    assert "ru" not in tr["langs"] and "zh-CN" in tr["langs"]
    assert tr["enabled"] is True and tr["deepseek_batch"] == 40


def test_ui_language_list_and_search_meta():
    m = re.search(r"var LANG_LIST = \[(.*?)\];", TPL, re.S)
    assert m
    rows = re.findall(r'\["([a-z]{2,3})","([^"]*)","([^"]*)","([^"]*)"\]', m.group(1))
    assert [r[0] for r in rows] == CODES, "LANG_LIST 顺序/内容与 config/languages.json 不一致"
    assert len(rows) == 76
    by = {x["code"]: x for x in LANGS}
    for code, native, en, zh in rows:
        assert native == by[code]["native"] and en == by[code]["en"] and zh == by[code]["zh"], code
    assert not re.search(r"[\U0001F1E6-\U0001F1FF]{2}", m.group(1)), "语言列表不得用国旗"
    # 语言面板搜索必须能按 母语名 / 英文名 / 中文名 / 代码 命中
    seg = TPL[TPL.index("function renderLangOptions"): TPL.index("function renderLangOptions") + 5000]
    assert "pair[1]" in seg and "pair[2]" in seg and "pair[3]" in seg, "语言搜索缺少英文/中文名匹配"
    assert ".toLowerCase()" in seg and "indexOf" in seg
    # 新语种搜索示例（静态数据）：中文名、英文名、母语名
    for code, q in [("de", "德语"), ("de", "German"), ("ja", "日语"), ("ja", "日本語"),
                    ("ky", "Kyrgyz"), ("tet", "Tetum"), ("ko", "조선말"), ("kaa", "Qaraqalpaqsha")]:
        row = next(r for r in rows if r[0] == code)
        assert q in " ".join(row) or (code == "ko" and "조선말" in row[1]), (code, q)


def test_locale_and_date_format_registration():
    # LOCALE_TAGS 覆盖所有新语种中 catalog.locale 非空的（52 个）；kaa/tet 手动月份格式
    m = re.search(r"var LOCALE_TAGS = \{(.*?)\n  \};", TPL, re.S)
    assert m
    block = m.group(1)
    for x in LANGS:
        if x["region"] == "base" or not x.get("locale"):
            continue
        assert f'{x["code"]}:"{x["locale"]}"' in block, (x["code"], x["locale"])
    assert 'kaa:"' not in block and 'tet:"' not in block
    # Chrome ICU 实测缺数据/坏格式的 23 个语种（含 kaa/tet）走手动月份/星期回退；不能回退成中文
    mm = re.search(r"var MANUAL_DATE_LANGS = \[(.*?)\];", TPL, re.S)
    assert mm
    manual_codes = re.findall(r'"([a-z]{2,3})"', mm.group(1))
    expected_manual = ["kaa", "tet", "sq", "hy", "az", "bs", "fo", "gl", "ka", "kl", "is", "ga",
                       "lb", "mk", "mt", "se", "rm", "gd", "cy", "eu", "ky", "tg", "km", "lo", "my"]
    assert manual_codes == expected_manual, (len(manual_codes), manual_codes)
    manual = TPL[TPL.index("var MANUAL_DATE_LANGS = ["): TPL.index("var MANUAL_DATE_LANGS = [") + 1000]
    assert "MANUAL_DATE_LANGS.forEach" in manual and "fmtDate" in manual and "months" in manual
    # UI 月份/星期与日期格式模板：base 的 be/uk/kk/mn/... 保留
    for code in ["be", "uk", "kk", "mn", "tk", "uz", "si", "dv"]:
        assert re.search(r"\b%s\s*:\s*\{" % code, TPL[TPL.index("var CUSTOM_DATE = {"): TPL.index("var CUSTOM_DATE = {") + 5000])


def test_build_translates_new_ui_codes():
    m = re.search(r"NEW_CODES = \[(.*?)\]", BUILD, re.S)
    assert m
    build_codes = re.findall(r'"([a-z]{2,3})"', m.group(1))
    assert build_codes == UI_CODES and len(build_codes) == 71
    # 5 个硬编码 UI + 71 个生成 = 76 个选项；UI_STRINGS 仍是 224 keys（P28 不新增 key）
    assert len(_ui_en()) == 224, "UI_STRINGS key 数变化"
    # LANG_NAMES：原有 + 新增全部有英文语言名（供 DeepSeek 翻译提示使用）
    tr_block = TRANS[TRANS.index("LANG_NAMES = {"): TRANS.index("LANG_NAMES = {") + 5000]
    tr_codes = set(re.findall(r'"([a-z]{2,3})"\s*:', tr_block))
    missing = [c for c in CODES if c not in tr_codes]
    assert not missing, f"translate.py LANG_NAMES 缺 {missing}"


def test_site_ui_all_71_languages():
    ui = _j("ui-data")
    assert len(ui) == 71
    assert list(ui.keys()) == UI_CODES  # 构建顺序：catalog 中除 ru/zh/en/hi/si
    for code in UI_CODES:
        obj = ui[code]
        s = obj.get("strings") or {}
        assert len(s) == 224, (code, len(s))
        assert all(isinstance(v, str) and v.strip() for v in s.values()), f"{code} 有空 UI 文案"
        cats = obj.get("cats") or {}
        assert len(cats) == 16 and all(str(v).strip() for v in cats.values()), code
        assert len(obj.get("months") or []) == 12 and all(str(v).strip() for v in obj["months"]), code
        assert len(obj.get("weekdays") or []) == 7 and all(str(v).strip() for v in obj["weekdays"]), code


def test_site_events_infos_cities_full_coverage():
    events = _j("events-data")
    infos = _j("infos-data")
    cities = _j("cities-data")
    assert len(events) >= 580, len(events)
    assert len(infos) >= 5 and len(cities) >= 15
    miss_ev = {}
    for e in events:
        tl = e.get("tl") or {}
        for c in TL_CODES:
            if not str(tl.get(c) or "").strip():
                miss_ev.setdefault(c, 0)
                miss_ev[c] += 1
        extra = set(tl) - set(TL_CODES)
        if extra:
            raise AssertionError(f"事件 {e.get('id')} 多出未知语种键 {extra}")
    assert not miss_ev, f"事件译文缺口: {miss_ev}"
    miss_info = {}
    for it in infos:
        tl = it.get("tl") or {}
        for c in TL_CODES:
            if not str(tl.get(c) or "").strip():
                miss_info[c] = miss_info.get(c, 0) + 1
    assert not miss_info, f"信息译文缺口: {miss_info}"
    bad_city = {}
    for name, row in cities.items():
        for c in TL_CODES:
            if not str(row.get(c) or "").strip():
                bad_city.setdefault(c, 0)
                bad_city[c] += 1
    assert not bad_city, f"城市译文缺口: {bad_city}"


def test_new_language_scripts_and_no_fallback():
    """新语种必须真翻译：不能回退中文/英文/俄文；文字系统 sanity。"""
    ui = _j("ui-data")
    en = _ui_en()
    cjk = re.compile(r"[\u3400-\u9fff]")
    cyr = re.compile(r"[\u0400-\u04ff]")
    script = {
        "hy": re.compile(r"[\u0530-\u058f]"),
        "ka": re.compile(r"[\u10a0-\u10ff\u1c90-\u1cbf]"),
        "el": re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]"),
        # sr 采用拉丁字母（Kalendar događaja…），不强制西里尔
        "bg": cyr, "mk": cyr, "ky": cyr, "tg": cyr,
        "ja": re.compile(r"[\u3040-\u30ff]"),
        "th": re.compile(r"[\u0e00-\u0e7f]"),
        "km": re.compile(r"[\u1780-\u17ff]"),
        "lo": re.compile(r"[\u0e80-\u0eff]"),
        "my": re.compile(r"[\u1000-\u109f]"),
    }
    bad = []
    for c in NEW:
        s = ui[c]["strings"]
        title = s["siteTitle"]
        if c in script:
            if not script[c].search(title):
                bad.append(f"{c} siteTitle 未出现预期文字: {title!r}")
        else:
            if cyr.search(title) or cjk.search(title):
                bad.append(f"{c} 拉丁语系 siteTitle 含西里尔/CJK: {title!r}")
        if c != "ja" and cjk.search(title):
            bad.append(f"{c} siteTitle 含中文（疑似回退）: {title!r}")
        if title in (en["siteTitle"], "Календарь событий Беларуси", "Календарь падзей Беларусі", "白俄罗斯活动日历"):
            bad.append(f"{c} siteTitle 回退源语言: {title!r}")
        # 核心 UI：搜索框占位、语言面板标题、Tab、免费 —— 逐语种检查中文/英文回退
        for k in ("siteTitle", "subtitle", "searchPh", "langTitle", "langSearchPh", "tabEvents", "tabInfo", "free"):
            v = s[k]
            if v == en[k]:
                bad.append(f"{c}.{k} 与英文源完全相同: {v!r}")
            if c != "ja" and cjk.search(v):
                bad.append(f"{c}.{k} 含中文: {v!r}")
            if c not in ("bg", "sr", "mk", "ky", "tg") and cyr.search(v):
                bad.append(f"{c}.{k} 含西里尔: {v!r}")
    assert not bad, "\n".join(bad[:40])


def test_size_budget_and_docs_copy():
    raw = _site().encode("utf-8")
    gz = len(gzip.compress(raw, 9))
    assert len(raw) < 6_000_000, len(raw)
    assert gz < 2_100_000, gz
    # 76 个语言按钮/选项来自同一 LANG_LIST；移动端面板已有滚动（.lang-list max-height + overflow:auto）
    assert ".lang-list" in TPL and "max-height" in TPL and "overflow" in TPL


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P28 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P28 FAIL {fn.__name__}: {e}")
    print(f"P28 语言扩展测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
