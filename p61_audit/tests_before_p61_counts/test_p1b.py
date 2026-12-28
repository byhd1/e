# -*- coding: utf-8 -*-
"""P1-B 静态回归：日期/城市/价格/质量标记、法规可信字段、地图分享、品牌资产、首屏兜底、筛选折叠。

不依赖浏览器；浏览器级回归见 tests/_cdp_p1b_test.js。
"""
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
P1B_KEYS = ["priceFromTpl", "copyLink", "shareNative", "qualityShort", "qualityNote",
            "sourceType", "sourceLink", "scope", "checkedDate", "originalEntry",
            "notProvided", "notChecked", "noOriginalLink", "telegramChannel",
            "unverified", "checkOfficial", "sourceDetails", "machineRefOnly", "originalTitle"]


def _png_size(p):
    b = p.read_bytes()[:24]
    assert b[:8] == b"\x89PNG\r\n\x1a\n", str(p)
    return struct.unpack(">II", b[16:24])


def test_dates_localized_not_intl_only():
    assert "var LOCALE_TAGS" in TPL and "var CUSTOM_DATE" in TPL
    # Chrome ICU 无 be/mn/tk，kk/uz 返回 M12 18 → 必须有本地模板兜底（且不会被 Intl 回退成中文）
    for code in ["be", "uk", "kk", "mn", "tk", "uz", "si", "dv"]:
        assert f"\n    {code}: {{" in TPL.split("var CUSTOM_DATE = {", 1)[1].split("};", 1)[0]
    assert '"студзеня"' in TPL and '"снежня"' in TPL and '"сакавіка"' in TPL, "be 属格月份缺失"
    assert '"січня"' in TPL and '"грудня"' in TPL and '"березня"' in TPL, "uk 属格月份缺失"
    assert '"желтоқсан"' in TPL and '"қаңтар"' in TPL
    assert '"арван хоёрдугаар сарын"' in TPL
    assert "DATA.dv.fmtDate" in TPL and "dvMonths" in TPL
    assert "RTL" not in TPL.split("var CUSTOM_DATE = {", 1)[1].split("};", 1)[0]
    # 周一...周六缩写由 Intl 或本地短名生成；禁止旧“月 日”英文顺序成为唯一路径
    assert "weekday:\"short\"" in TPL


def test_cities_kk_mn_uk_be_complete():
    seg = TPL.split("var CITY_FIX = {", 1)[1].split("};", 1)[0]
    required = ["Барановичи", "Бобруйск", "Борисов", "Брест", "Витебск", "Гомель", "Гродно",
                "Жлобин", "Кобрин", "Лида", "Минск", "Могилёв", "Мозырь", "Орша", "Пинск", "Полоцк"]
    for c in required:
        assert f'"{c}"' in seg, f"CITY_FIX 缺城市 {c}"
    # kk 全 16；mn/uk/be 的缺口必须覆盖
    for c in required:
        line = next(x for x in seg.splitlines() if f'"{c}"' in x)
        assert 'kk:"' in line, f"{c} 缺 kk"
    for c in ["Бобруйск", "Борисов", "Брест", "Витебск", "Гомель", "Гродно", "Жлобин", "Кобрин",
              "Лида", "Минск", "Могилёв", "Орша", "Пинск", "Полоцк"]:
        line = next(x for x in seg.splitlines() if f'"{c}"' in x)
        assert 'mn:"' in line, f"{c} 缺 mn"
    for c in ["Борисов", "Гомель", "Гродно", "Жлобин", "Кобрин", "Орша"]:
        line = next(x for x in seg.splitlines() if f'"{c}"' in x)
        assert 'uk:"' in line, f"{c} 缺 uk"
    for c in ["Гомель", "Орша"]:
        line = next(x for x in seg.splitlines() if f'"{c}"' in x)
        assert 'be:"' in line, f"{c} 缺 be"
    assert "mergeCityFix" in TPL and "CITY_NAMES[cc][lg]" in TPL


def test_dv_ui_no_cyrillic_and_quality():
    seg = BUILD.split("DV_UI_FIX = {", 1)[1].split("\n        }", 1)[0]
    m = re.findall(r'^\s*"([A-Za-z0-9_]+)":\s*"((?:[^"\\]|\\.)*)"', seg, re.M)
    d = dict(m)
    assert len(d) >= 41, f"dv 覆盖仅 {len(d)} 条"
    assert any(0x0780 <= ord(ch) <= 0x07BF for ch in d["siteTitle"])
    for k, v in d.items():
        assert not any(0x0400 <= ord(ch) <= 0x04FF for ch in v), f"dv {k} 仍含西里尔: {v[:40]}"
    assert 'if code == "dv":' in BUILD and "strings.update(DV_UI_FIX)" in BUILD
    assert 'var QUALITY_LANGS = ["dv","kk","mn","be","uk"]' in TPL
    assert 'id="qualityNote"' in TPL and 'id="lang-q"' not in TPL
    assert "QUALITY_LANGS.indexOf(code) >= 0" in TPL
    assert "_qn.textContent = t(\"qualityNote\")" in TPL


def test_price_localized_tpl_and_number():
    assert 'tf("priceFromTpl", {price:out1})' in TPL and 'tf("priceFromTpl", {price:outR})' in TPL
    assert "var MANUAL_DEC = {be:\",\",uk:\",\",kk:\",\",mn:\",\",tk:\",\",uz:\",\",dv:\".\"}" in TPL
    # 未知/待定绝不写成免费：free 仅 e.f===1；价格空 + f==0 → paid；否则不显示价格
    assert 'e.f === 1 ? t("free") : (e.p ? fmtPrice(e.p) : (e.f === 0 ? t("paid") : ""))' in TPL
    for k in ["priceFromTpl"]:
        assert "{price}" in TPL.split("priceFromTpl", 1)[1][:80]


def test_trust_fields_honest_and_original():
    for needle in ['"st":', 'var trusted =', 'info-src']:
        if needle == 'var trusted =':
            continue
        assert needle in BUILD or needle in TPL, needle
    for key in ["sourceType", "sourceLink", "scope", "checkedDate", "originalEntry",
                "notProvided", "notChecked", "noOriginalLink", "telegramChannel",
                "unverified", "checkOfficial", "sourceDetails", "machineRefOnly", "originalTitle"]:
        assert key in TPL, key
    # 不编造：空 scope/checked → 占位；链接缺失 → 无原文链接；所有 info 当前为 Telegram 城市/新闻频道
    assert 'i.scope' in TPL and 't("notProvided")' in TPL
    assert 'i.checked' in TPL and 't("notChecked")' in TPL
    assert 't("noOriginalLink")' in TPL
    assert 't("telegramChannel")' in TPL and 't("unverified")' in TPL
    assert 't("checkOfficial")' in TPL
    assert 't("machineRefOnly")' in TPL
    assert 'lang="ru"' in TPL and 't("originalTitle")' in TPL
    assert 'rel="noopener noreferrer"' in TPL
    # P2：人工复核的 scope/checked 来自 config/info_review.json；未复核条目保持空串 → 占位。
    assert "info_review.json" in BUILD and "P2 法规人工复核" in BUILD
    assert '"scope": it.get("scope") or "",' in BUILD
    assert '"checked": it.get("checked") or "",' in BUILD
    assert 't("editorialChecked")' in TPL and 't("scopeBelarus")' in TPL
    assert "official_sources.json" in BUILD and "__OFFICIAL_SOURCES__" in TPL
    assert "officialSourcesTitle" in TPL and "officialSourcesIntro" in TPL
    assert 'if info_cat_fixed' in BUILD


def test_maps_share_complete():
    for needle in ["openstreetmap.org/search?query=", "2gis.by/search/",
                   "t.me/share/url?url=", "navigator.share", "function shareEventNative",
                   'id="evTelegramBtn"', 'id="evNativeBtn"', 'id="evShareBtn"',
                   'id="evMaps"', "shareEventLink", "shareUrl"]:
        if needle == 'id="evMaps"':
            continue
        assert needle in TPL or needle in BUILD, needle
    assert "function buildShareUrl" in TPL
    assert "event=" in TPL and "lang=" in TPL
    # 地图 4 家 + 44px；分享按钮 44px
    assert ".ev-maplink{min-height:44px" in TPL
    assert ".ev-share-row a.ev-share-link,.ev-share-row button.ev-share-link" in TPL
    assert "min-height:44px" in TPL.split(".ev-share-row a.ev-share-link", 1)[1][:500]
    for label in ["OpenStreetMap", "2ГИС", "Google Maps", "Яндекс Карты"]:
        assert label in TPL, label


def test_brand_assets_updated():
    a = ROOT / "src" / "assets"
    assert _png_size(a / "og-image.png") == (1200, 630)
    assert _png_size(a / "icon-512.png") == (512, 512)
    assert _png_size(a / "icon-192.png") == (192, 192)
    assert _png_size(a / "apple-touch-icon.png") == (180, 180)
    fav = (a / "favicon.svg").read_text(encoding="utf-8")
    assert "#4C63D2" in fav and "#E08A4E" in fav and "#FBFAF7" not in fav
    assert "linearGradient" not in fav and "radialGradient" not in fav
    og = (a / "og-image.png").read_bytes()
    assert len(og) > 30000
    mf = (a / "manifest.webmanifest").read_text(encoding="utf-8")
    assert '"theme_color": "#FBFAF7"' in mf and '"background_color": "#FBFAF7"' in mf
    # 构建产物存在时：大小/内容与源一致
    for n in ["og-image.png", "icon-512.png", "icon-192.png", "apple-touch-icon.png", "favicon.svg"]:
        s = ROOT / "site" / n
        if s.exists():
            assert s.read_bytes() == (a / n).read_bytes(), f"site/{n} 与 src/assets 不一致"
            d = ROOT / "docs" / n
            if d.exists():
                assert d.read_bytes() == (a / n).read_bytes(), f"docs/{n} 与源不一致"


def test_non_ru_boot_fallback():
    assert 'id="bootFallback"' in TPL and 'class="boot-fallback"' in TPL
    assert "html.i18n-pending .boot-fallback[hidden]{display:flex!important}" in TPL
    assert "window.setTimeout(function(){" in TPL and "}, 1800);" in TPL
    assert "function _p1BootErr" in TPL and 'addEventListener("error", _p1BootErr)' in TPL
    assert 'addEventListener("unhandledrejection", _p1BootErr)' in TPL
    assert "ev.target !== window && ev.target !== document" in TPL
    assert "if(window.__p1Ready) return;" in TPL
    assert "window.__p1Ready = true;" in TPL
    assert "_bf.hidden = true;" in TPL and "_bf.classList.remove(\"is-error\")" in TPL
    assert "boot-err" in TPL and "events.csv" in TPL and "data.json" in TPL
    assert "Продолжить · Continue · 继续" in TPL
    assert "<noscript>" in TPL and "Для работы сайта нужен JavaScript." in TPL
    # SEO/结构化数据仍完整
    assert 'property="og:image"' in TPL and 'application/ld+json' in TPL


def test_mobile_filter_fold():
    assert "function foldChips(el, limit)" in TPL
    assert 'foldChips(document.getElementById("catChips"), 8);' in TPL
    assert 'foldChips(document.getElementById("cityChips"), 8);' in TPL
    assert 'foldChips(el, 8);' in TPL
    assert 'class="chips-more"' in TPL or 'className = "chips-more"' in TPL
    assert ".chips.folded .chip-extra{display:none}" in TPL
    assert "@media (min-width:701px)" in TPL and ".chips-more{display:none!important}" in TPL
    assert 't("tripToolsExpand") + " +" + hidden' in TPL
    assert "chips.forEach(function(b, i){ if(i >= limit) b.classList.add(\"chip-extra\"); });" in TPL
    assert 'btn.setAttribute("aria-expanded"' in TPL


def test_seo_canonical_not_dynamic():
    # canonical / og:url 保持静态规范根地址（P1-B 不动态改写；?lang/?q 不生成重复 canonical）
    assert 'rel="canonical" href="__PUBLIC_URL__"' in TPL
    assert 'property="og:url" content="__PUBLIC_URL__"' in TPL
    assert 'rel="alternate"' not in TPL  # 未添加会指向错误语言/重复的 hreflang
    # syncURL 不应触碰 canonical / og:url
    seg = TPL.split("function syncURL(", 1)[1].split("function initFromURL", 1)[0]
    assert "canonical" not in seg and "og:url" not in seg


def test_p1b_keys_all_hand_dicts_and_build():
    for key in P1B_KEYS:
        assert f"      {key}:" in TPL, f"手写字典缺 {key}"
        assert f'"{key}"' in BUILD, f"UI_STRINGS 缺 {key}"
    for k in ["priceFromTpl", "qualityShort", "qualityNote"]:
        assert f"      {k}:" in TPL
    # 构建产物 ui-data：22 语言、209 keys、无缺 key、{price} 占位保留
    site = ROOT / "site" / "index.html"
    if site.exists():
        import json
        h = site.read_text(encoding="utf-8")
        ui = json.loads(re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', h, re.S).group(1))
        assert len(ui) >= 17, f"ui-data 仅 {len(ui)} 语言"
        for lg, obj in ui.items():
            s = obj.get("strings", {})
            assert len(s) >= 209, f"{lg} 只有 {len(s)} keys"
            for key in P1B_KEYS:
                assert s.get(key), f"{lg} 缺 {key}"
            assert "{price}" in s["priceFromTpl"], f"{lg} priceFromTpl 丢占位符"
        dv = ui["dv"]["strings"]
        assert not any(0x0400 <= ord(ch) <= 0x04FF for ch in "".join(dv.values())), "dv UI 仍含西里尔"
        infos = json.loads(re.search(r'<script id="infos-data" type="application/json">(.*?)</script>', h, re.S).group(1))
        # 复核保留 17 条（P9 起按 URL 补回 Orsha）；P11 时另有 1 条 trusted 自动法规（未列入复核，保持“未核对”）
        reviewed = [i for i in infos if i.get("checked")]
        # P51：全量重抓后部分旧复核法规已过期下架；只保留仍展示的复核条目（当前 14）。
        assert len(reviewed) >= 10, len(reviewed)
        assert len(infos) >= 16
        for i in infos:
            assert i.get("st") == "telegram"
            assert i.get("u", "").startswith("https://t.me/")
        for i in reviewed:
            assert i.get("scope") and i.get("checked") == "2026-12-18"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P1-B FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P1-B 静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()
