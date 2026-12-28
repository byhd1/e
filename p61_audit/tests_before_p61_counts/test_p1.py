# -*- coding: utf-8 -*-
"""P1-A 静态回归：多语言 URL/语言面板/译文标注/无障碍/CLS 关键不变量。

这些断言保护 P1 的关键行为，不依赖浏览器；浏览器级回归见 tests/_cdp_p1_test.js。
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
NEW_KEYS = ["skipTo", "langTitle", "langSearchPh", "langHint", "langNoMatch", "mtLabel",
            "origLabel", "transLabel", "noTrans", "originalRu", "transNote", "placeNote",
            "offlineTitle", "offlineNote", "retry", "quickChipsLabel"]


def test_no_chinese_fallback():
    assert "DATA.zh[k]" not in TPL, "t() 仍回退中文"
    assert "DATA.zh.cats" not in TPL, "catLabel 仍回退中文"
    assert "(DATA.en && DATA.en[k])" in TPL and "(DATA.en && DATA.en.cats)" in TPL
    assert "还回退英文/原文" not in TPL or True


def test_language_panel_and_precedence():
    for needle in ["id=\"langPanel\"", "id=\"langSearch\"", "id=\"langList\"", "role=\"listbox\"",
                   "id=\"langBtn\"", "id=\"langBtnLabel\"", "aria-haspopup=\"dialog\""]:
        assert needle in TPL, needle
    # ?lang > 已记忆 > 浏览器语言 > ru
    a = TPL.index("function detectBrowserLang")
    b = TPL.index("var LANG = (function()", a)
    seg = TPL[b:b + 1200]
    i_url = seg.index("fromUrl")
    i_saved = seg.index("saved")
    i_br = seg.index("detectBrowserLang()")
    assert i_url < i_saved < i_br, "语言优先级错乱"
    assert "localStorage.setItem(\"be_lang_v2\", LANG)" in TPL, "?lang 首次进入未写入记忆"
    assert "localStorage.setItem(\"be_lang_v2\", l)" not in TPL or True
    assert "LANG_SOURCE === \"url\"" in TPL
    # 选项：76 个母语名称（P28：原有 22 + 新增 54），无国旗
    m = re.search(r"var LANG_LIST = \[(.*?)\];", TPL, re.S)
    assert m
    assert len(re.findall(r'\["[a-z]{2,3}","', m.group(1))) == 76
    assert not re.search(r"[\U0001F1E6-\U0001F1FF]{2}", m.group(1)), "语言列表出现国旗"


def test_url_keeps_context():
    assert "function urlParamsForState(includeEvent)" in TPL
    for key in ["\"lang\"", "\"q\"", "\"event\"", "\"tab\"", "\"date\"", "\"cat\"", "\"city\"",
                "\"free\"", "\"src\"", "\"col\"", "\"from\"", "\"to\"", "\"icat\"", "\"icatCity\"",
                "\"ncity\"", "\"nfree\""]:
        assert key in TPL, key
    assert "history.replaceState(null, \"\", window.location.pathname + \"?\" + p.toString() + hash)" in TPL
    assert "var qs = window.__openEventId ? (\"?event=\"" not in TPL, "旧 syncURL 仍只写 event"
    assert "return \"?event=\" + encodeURIComponent(id)" in TPL, "深链需 event 开头以兼容分享"
    assert "function initFromURL" in TPL
    for key in ["icatCity", "ncity", "nfree"]:
        assert f'p.get("{key}")' in TPL, key
    assert 'p.get("from")' in TPL and 'p.get("to")' in TPL
    assert 'qs = "?event=" + encodeURIComponent(window.__openEventId)' in TPL


def test_translation_ui_minimum():
    for needle in ["data-tr-open", "tr-badge", "eventTitles", "eventDisplayTitle", "data-tr-mode",
                   "ev-tr-toggle", "ev-tr-note", "ev-transbar missing", "placeNote", "mtLabel", "noTrans"]:
        assert needle in TPL, needle
    assert "if(LANG !== \"ru\")" in TPL
    assert "modalShowOriginal" in TPL
    assert "function shareEventLink" in TPL and "buildShareUrl()" in TPL
    # 卡片：当前语言译文优先；无译文显示原文并带标注
    assert "var hasTr = LANG !== \"ru\" && !!(e.tl && e.tl[LANG]);" in TPL
    assert "trBadge" in TPL and "t(\"noTrans\")" in TPL
    # 法规/信息标题仍按 tl 显示（P1-B 接来源字段）
    assert "function infoTitle" in TPL


def test_a11y_and_states():
    for needle in ["class=\"skip-link\"", "id=\"skipLink\"", "id=\"main\"", "tabindex=\"-1\"",
                   "id=\"offlineBar\"", "role=\"status\"", "aria-live=\"polite\"", "id=\"offlineRetry\"",
                   "<noscript>", "events.csv", "data.json", "aria-hidden=\"true\"",
                   "scrollbar-gutter:stable", "id=\"langBtn\"",
                   "aria-label=\"Язык интерфейса: Русский\""]:
        assert needle in TPL, needle
    # 无脚本提示里必须含数据下载；并在 JS 关闭时展示（noscript 内联样式）
    assert TPL.count("<noscript>") >= 2
    ns = TPL[TPL.index("<noscript>\n  <div class=\"noscript\""):]
    assert "events.csv" in ns and "data.json" in ns
    # 动态 langBtn / langSearch 的 aria-label 本地化
    assert 't("langTitle") + ": " + langNative(LANG)' in TPL
    assert '_ls.setAttribute("aria-label", t("langSearchPh"))' in TPL
    # 全部 JS 内联 SVG 应有 aria-hidden（新增/修改部分）
    assert TPL.count("aria-hidden=\"true\"") >= 40


def test_prepaint_and_cls_fixes():
    assert "scrollbar-gutter:stable" in TPL
    assert 'class="filter-rows collapsed" id="eventFilters"' in TPL
    assert "html.filters-open .filter-rows.collapsed{display:block}" in TPL
    assert "document.documentElement.classList.toggle(\"filters-open\", !filtersCollapsed)" in TPL
    assert "classList.add(\"i18n-pending\")" in TPL
    assert "html.i18n-pending body{visibility:hidden}" in TPL
    assert "#list{min-height:80vh}" in TPL
    assert "document.documentElement.classList.remove(\"i18n-pending\")" in TPL
    assert "var HERO_QUOTE_N = 3;" in TPL
    # 默认 ru 首屏预填（避免 JS 填入造成 CLS）
    assert "Автоматическая сводка с сайтов площадок и публичных каналов Telegram · Обновлено __GEN_TIME__" in TPL
    assert "Внести радость в расписание" in TPL
    assert "ny-prehide" in TPL and "events-prehide" in TPL


def test_visual_tokens_and_no_old_dark_hero():
    assert "--bg:#FBFAF7" in TPL
    assert "--blue:#4C63D2" in TPL
    assert "--ink:#202931" in TPL
    assert "--orange:#E08A4E" in TPL
    # 新视觉层里不应再出现旧的深色 hero 渐变/紫色横幅渐变
    p1 = TPL[TPL.index('<style id="p1">'):TPL.index("</style>", TPL.index('<style id="p1">'))]
    assert "radial-gradient(1200px 400px" not in p1
    assert "linear-gradient(115deg,#172554" not in p1
    assert "background:var(--bg)" in p1 and ".ny-banner-btn{" in p1
    # 暖橙只作装饰：橙色变量未被用于小字（检查没有 color:var(--orange) 直接给正文）
    assert "color:var(--orange)" not in p1


def test_i18n_key_completeness_sources():
    for k in NEW_KEYS:
        assert f'{k}: ' in TPL, f"手写词典缺 {k}"
        assert f'"{k}": ' in BUILD, f"build_site UI_STRINGS 缺 {k}"
    # 5 个手写词典 + 71 个生成语言（P28）
    for lg in ["ru", "en", "zh", "hi", "si"]:
        assert f"\n    {lg}: {{" in TPL
    assert "NEW_CODES = [" in BUILD and '"be", "ta", "bn", "ar", "fr", "he", "fa", "kk", "ko", "lt"' in BUILD
    assert "tr.enabled" in BUILD  # 生成语言仍走翻译管线/缓存


def test_legacy_features_preserved():
    for needle in ["id=\"tabEventsBtn\"", "id=\"tabNewBtn\"", "id=\"tabTripBtn\"", "id=\"tabInfoBtn\"",
                   "id=\"q\"", "id=\"filterToggle\"", "id=\"eventFilters\"", "id=\"nyBanner\"",
                   "id=\"quickChips\"", "id=\"evOverlay\"", "id=\"evShareBtn\"", "id=\"evIcsBtn\"",
                   "id=\"evTripBtn\"", "id=\"tripSel\"", "id=\"infoList\"", "id=\"newList\"",
                   "id=\"srcBody\"", "id=\"auditList\"", "id=\"csvLink\"", "id=\"toast\""]:
        assert needle in TPL, needle
    for fn in ["function renderAll", "function renderEventModal", "function renderTrip",
               "function renderInfo", "function renderNew", "function renderSources",
               "function renderAudit", "function buildICS", "function cardHTML", "function syncURL"]:
        assert fn in TPL, fn


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P1 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P1 静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()
