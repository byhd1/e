# -*- coding: utf-8 -*-
"""P9 静态/构建测试：白色 3D 打印首府 + 六州民族刺绣纹样 Hero；动态日期；手机地图徽章；来源说明；
跨日复盘去重 / 复核条目补回（P9 顺带修复跨日回归）。"""
import gzip
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
PIPE = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
STORE = (ROOT / "src" / "store.py").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"
LANGS_UI = ["ru", "zh", "en", "si", "hi"]


def _built():
    h = SITE.read_text(encoding="utf-8")
    get = lambda ident: json.loads(re.search(r'<script id="' + ident + r'" type="application/json">(.*?)</script>', h, re.S).group(1))
    return h, get("events-data"), get("infos-data"), get("ui-data"), get("rejected-data")


def _hero_svg(h):
    m = re.search(r'<div class="hero-art" aria-hidden="true">\s*(<svg.*?</svg>)\s*</div>', h, re.S)
    assert m, "hero-art 里没有 v4 SVG"
    return m.group(1)


def test_p9_hero_map_structure():
    svg = _hero_svg(TPL)
    root = ET.fromstring(svg)
    assert root.get("viewBox") == "0 0 260 190"
    assert root.get("aria-hidden") == "true"
    nodes = list(root.iter())
    assert 500 < len(nodes) < 950, f"hero SVG 节点数异常：{len(nodes)}"
    tag = lambda e: e.tag.split("}")[-1]
    ids = {e.get("id") for e in nodes if e.get("id")}
    for c in ["brest", "grodno", "vitebsk", "minsk", "mogilev", "gomel"]:
        assert f"geo-{c}" in ids and f"pat-{c}" in ids and f"wm-{c}" in ids, f"缺 {c} 的轮廓/纹样/白模"
    assert "geo-minsk-city" in ids and "pat-minsk-city" in ids
    # 所有内部 use 都能解析；没有外链图片或外部资源
    for e in nodes:
        if tag(e) == "use":
            href = e.get("href") or e.get("xlink:href") or ""
            assert href.startswith("#") and href[1:] in ids, f"use 指向不存在：{href}"
        assert tag(e) not in ("image", "foreignObject"), "地图不应含位图/外部 HTML"
    assert "http://" not in svg and "https://" not in svg, "Hero SVG 不应含外链（离线、单文件）"
    # 全部纯 SVG；无 <img>
    hero = re.search(r'<div class="hero-art" aria-hidden="true">.*?</div>', TPL, re.S).group(0)
    assert "<img" not in hero and "data:image" not in hero
    # 六种刺绣 pattern 与渐变存在；MINSK 奶油标签牌、字重 900、深靛蓝
    pats = [e for e in nodes if tag(e) == "pattern" and (e.get("id") or "").startswith("pat-")]
    assert len(pats) == 7, len(pats)
    # 每个州图案都不一样（pattern 内形状数/内容不同）
    plens = {len(re.findall(r"<path|<circle|<rect|<polygon|<ellipse", TPL.split(f'id="pat-{c}"', 1)[1].split("</pattern>", 1)[0])) for c in ["brest", "grodno", "vitebsk", "minsk", "mogilev", "gomel"]}
    assert len(plens) >= 4, plens
    mintag = re.search(r'<g transform="rotate\(-1\.6 81 86\)">.*?</g>', svg, re.S).group(0)
    assert "MINSK" in mintag and "font-weight=\"900\"" in mintag and "#263352" in mintag and "#FFF9EE" in mintag and "#E08A4E" in mintag
    # 禁止官方符号/官方措辞
    low = svg.lower()
    for bad in ["герб", "дзяржаўны сцяг", "state emblem", "coat of arms", "official map", "официальная карта"]:
        assert bad not in low, bad
    assert "map-date" in svg and svg.count('class="map-date"') >= 1
    # 纹样/模型里没有使用用户照片或外部链接
    assert "data:image" not in svg and "<image" not in svg
    assert svg.count('class="wb"') >= 150, "白色模型细线应使用共享 .wb 样式以省字节"


def test_p9_dynamic_date_and_mobile_badge_markup():
    assert "function applyMapDates()" in TPL and "applyMapDates();" in TPL
    assert 'data-by="1"' in TPL, "手机徽章日期需要带 · BY"
    assert 'id="dayMapMiniTpl"' in TPL and "dayMapMini" in TPL
    assert "dayMapMiniTpl" in TPL and 'TODAY_ISO && dayMapMini' in TPL
    assert "day-map-mini" in TPL and ".day-map-mini" in TPL
    assert "<style id=\"p9\">" in TPL
    # 动态日期：只用明斯克 UTC+3；不把 18.12 写死给 JS 初始化
    seg = TPL.split("function applyMapDates()", 1)[1].split("function renderAll()", 1)[0]
    assert "3 * 3600 * 1000" in seg and "pad(d.getUTCDate())" in seg and "getUTCMonth() + 1" in seg
    assert "el.getAttribute(\"data-by\") === \"1\"" in seg
    m = re.search(r"<template id=\"dayMapMiniTpl\".*?>(.*?)</template>", TPL, re.S)
    assert m, "缺手机地图模板"
    mini = m.group(1)
    assert 'viewBox="0 0 88 88"' in mini and 'href="#geo-brest"' in mini and 'href="#wm-minsk"' in mini
    assert "data:image" not in mini and "<img" not in mini
    # 手机徽章只在今天组出现、不靠新增首屏高度：CSS 在 ≤720 显示，桌面隐藏
    assert ".day-map-mini{display:none}" in TPL
    assert "@media (max-width:720px)" in TPL and ".day-map-mini svg" in TPL
    assert "margin-inline-start:auto" in TPL
    # 手机 88px、≤360 缩到 56px（给 ta 等长日期留出一行空间）
    assert "width:88px;height:88px" in TPL and "width:56px;height:56px" in TPL
    # 2026-12-19 05:xx: 新活动 tab 在当日抓取前为空时，不应把空状态误当报错（UX 测试已做数据无关化）


def test_p9_attribution_and_i18n():
    assert 'id="mapCredit"' in TPL and "geoBoundaries" in TPL and "CC BY 4.0" in TPL
    assert 'https://www.geoboundaries.org/' in TPL and 'rel="noopener noreferrer"' in TPL
    assert "data-i18n=\"mapCreditPrefix\"" in TPL and "mapCreditPrefix:" in TPL
    # 5 个手写词典 + build_site 回退；构建后 17 个界面语言都含该键且非空
    assert TPL.count("      mapCreditPrefix:") == 5, TPL.count("      mapCreditPrefix:")
    assert '"mapCreditPrefix"' in BUILD
    if not SITE.exists():
        return  # CI 在生成 site 前先跑回归；构建产物相关断言在 run.py all 之后验证
    h, ev, infos, ui, rej = _built()
    assert len(ui) == 71, len(ui)  # P28
    for lg, obj in ui.items():
        s = obj.get("strings") or {}
        assert len(s) == 224, f"{lg} keys={len(s)}"
        assert s.get("mapCreditPrefix"), f"{lg} 缺 mapCreditPrefix"
        assert "geoBoundaries" in h and "CC BY 4.0" in h
    # 中文/英文/俄文手写本地化（在模板的手写词典里；自动 UI 词典 17 语言也已覆盖）
    assert "示意地图，非官方、非导航用途。轮廓来源：" in TPL
    assert "Schematic map — not official and not for navigation. Outline:" in TPL
    assert "Схематичная карта — не официальная и не для навигации. Контур:" in TPL
    # 页脚可见；说明“非官方、非导航”
    foot = h.split('id="mapCredit"', 1)[1].split("</p>", 1)[0]
    assert "geoBoundaries" in foot and "CC BY 4.0" in foot
    assert "Схематичная" in foot and "не официальная" in foot and "не для навигации" in foot
    assert "示意地图" in TPL and "非官方" in TPL and "非导航" in TPL


def test_p9_budget_and_p8_features_kept():
    if not SITE.exists():
        return  # CI 生成 site 之前：跳过构建产物断言
    b = SITE.read_bytes()
    # P9 v4 地图 + P11 真实地标白模：raw 观察上限 2MB→2.10MB；gzip 仍守 620KB；DOM 守 15,200
    # P28：76 语种全量内嵌，预算由 2.10MB / 620KB 调到 6.00MB / 2.10MB
    assert len(b) < 6_000_000, len(b)
    gz = len(gzip.compress(b, 9))
    assert gz < 2_100_000, gz
    h, ev, infos, ui, rej = _built()
    assert 580 <= len(ev) <= 800, len(ev)
    reviewed = [i for i in infos if i.get("checked")]
    assert len(reviewed) >= 12, len(reviewed)
    assert len(infos) >= 16
    assert all(i.get("checked") == "2026-12-18" and i.get("scope") for i in reviewed)
    # P8 层仍在：时间感知/折叠/回顶/明天 chip 的标记
    for marker in ["data-when", "day-ended", "day-multi", "toTop", "data-qk", '"tomorrow"']:
        assert marker in h, marker
    # P9 新文案和样式没有破坏 P8 UI keys
    any_ui = next(iter(ui.values()))["strings"]
    for key in ["endedLabel", "backToTop", "tripNew", "multiDayGroup", "endedToday", "mapCreditPrefix"]:
        assert key in any_ui, key
    # 页面没有新增外部脚本/样式（来源链接除外）；地图为内联 SVG
    assert h.count('<div class="hero-art" aria-hidden="true">') == 1
    assert "<script src=" not in h and '<link rel="stylesheet"' not in h
    # 地图日期签 + 手机模板各一处（模板内容不计入首屏可见）
    assert h.count("data-by=\"1\"") == 1


def test_p9_rollover_and_review_recovery():
    # 跨日：复盘去重必须在“只保留今天及以后”过滤前执行，否则 12/18 过期后 12/19 复盘会复活
    i_merge = PIPE.find("events, _pre_recap = merge_telegram_recap_dupes(events)")
    i_filter = PIPE.find('events = [e for e in events\n              if (e.get("end_date") or e.get("date") or "") >= today_iso]')
    assert i_merge > 0 and i_filter > 0 and i_merge < i_filter, (i_merge, i_filter)
    assert "去重：合并 {len(_pre_recap)} 条 Telegram 复盘/跨日重复活动（日期过滤前）" in PIPE
    # 复核保留条目必须按 URL 补回，不受 list_infos limit / 自动 >10 天规则影响
    assert "def infos_by_urls" in STORE and "法规复核补回" in PIPE and "_missing_review" in PIPE
    assert PIPE.find("法规复核补回") > PIPE.find("infos, _info_dropped, _info_cat = clean_infos")
    if not SITE.exists():
        return  # CI 生成 site 之前：跳过构建产物断言
    h, ev, infos, ui, rej = _built()
    assert not [e for e in ev if e.get("id") in ("2841d824c20e76cfe885", "14f7570ae22074a5a248") or "Снег! Лёд" in (e.get("t") or "")], "12/19 不应复活 Снег! Лёд 复盘重复"
    urls = {i.get("u") for i in infos}
    assert "https://t.me/official_orsha/35568" in urls, "滑出 list_infos limit 的 Orsha 复核条目应被补回"
    raw_scoped = [i for i in infos if i.get("scope") not in ("", "BY", "CITY")]
    assert len(raw_scoped) >= 4, len(raw_scoped)
    assert all(i.get("u", "").startswith("https://t.me/") for i in infos)


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P9 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P9 FAIL {fn.__name__}: {e}")
    print(f"P9 静态/回归测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
