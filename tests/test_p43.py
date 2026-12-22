# -*- coding: utf-8 -*-
"""P43：手机端“跳转链接”从横向裁切条改为带标题的完整工具卡（11 个链接换行全可见）。
静态/构建契约测试；真实浏览器交互见 tests/_cdp_p43_test.js。"""
import ast
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "src" / "template.html"
SITE = ROOT / "site" / "index.html"
DOCS = ROOT / "docs" / "index.html"


def _tpl():
    return TPL.read_text(encoding="utf-8")


def _p43(txt):
    assert txt.count('<style id="p43">') == 1, txt.count('<style id="p43">')
    return txt.split('<style id="p43">', 1)[1].split("</style>", 1)[0]


def _ui(txt):
    m = re.search(r'id="ui-data"[^>]*>(.*?)</script>', txt, re.S)
    assert m
    return json.loads(m.group(1))


def test_p43_template_css_contract():
    tpl = _tpl()
    p43 = _p43(tpl)
    assert tpl.index('<style id="p42">') < tpl.index('<style id="p43">') < tpl.index('</head>')
    for needle in [
        ".svc-head{display:none}",
        "@media (max-width:720px){",
        ".svc-box{margin-top:8px;padding:13px 12px 12px;",
        "background:linear-gradient(135deg,var(--blue-soft) 0%,var(--surface) 64%)",
        "border:1px solid var(--blue-line);border-radius:16px",
        ".svc-head{display:flex;align-items:center;gap:9px;margin-bottom:10px}",
        ".svc-box > .quick-links{display:flex!important;flex-wrap:wrap!important;overflow-x:visible!important;overflow-y:visible!important;",
        "gap:7px;margin:0;padding:0;border:0!important;border-radius:0!important;background:transparent!important",
        ".svc-box > .quick-links .qlink{display:inline-flex!important;align-items:center;gap:5px;min-height:44px;padding:8px 13px;",
        "font-size:12.5px;font-weight:650;line-height:1.25;text-decoration:none;white-space:nowrap}",
        "html[data-tab=\"trip\"] .svc-box{display:none!important}",
    ]:
        assert needle in p43, needle
    # 只改手机端：桌面端 .quick-links 维持原内联条；.svc-head 桌面隐藏
    assert ".svc-head{display:none}" in p43.split("@media (max-width:720px){", 1)[0]


def test_p43_markup_and_links_contract():
    tpl = _tpl()
    a = tpl.index('<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">')
    b = tpl.index('<div class="quick-links" id="svcLinks">', a)
    c = tpl.index('<div class="filter-head" id="filterHead">', b)
    block = tpl[a:c]
    head = tpl[a:b]
    assert 'class="svc-head"' in head
    for key in ['tripToolsKicker', 'tripTools', 'tripToolsSub']:
        assert 'data-i18n="%s"' % key in head, key
    assert 'id="svcTitle"' in head
    assert 'class="trip-links-ico"' in head and '<svg' in head
    links = re.findall(r'<a class="qlink[^"]*"', block)
    assert len(links) == 11, len(links)
    # 旧 11 个链接完全保留，点击目标未变
    for href in ["https://pass.rw.by/ru/", "https://www.ventusky.com", "https://myfin.by/converter", "https://atlasbus.by/",
                 "https://www.flightradar24.com/airport/2318/msq", "https://travel.kufar.by/", "https://kfc.by/",
                 "https://pravo.by/", "mailto:leimo724@gmail.com"]:
        assert href in block, href
    # svc-box 在 controls 内；包住 quick-links；filter-head 紧随其后；tripLinksWrap 仍是独立卡
    assert tpl.index('<section class="controls">') < a < b < c
    assert block.count('<div class="quick-links" id="svcLinks">') == 1 and block.count('<div class="quick-links">') == 0 and block.count('</div>') >= 2
    assert 'id="tripLinksWrap"' in tpl and 'id="tripLinks" class="quick-links trip-links"' in tpl


def test_p43_built_sync_sizes_and_no_new_keys():
    h = SITE.read_text(encoding="utf-8")
    d = DOCS.read_text(encoding="utf-8")
    tpl = _tpl()
    assert SITE.read_bytes() == DOCS.read_bytes()
    assert '<style id="p43">' in h and h.count('<style id="p43">') == 1
    assert 'id="svcBox"' in h and 'id="svcTitle"' in h
    # 模板、site、docs 的 P43 CSS 与头块一致
    assert _p43(h) == _p43(tpl) == _p43(d)
    assert h[h.index('    <div class="svc-box svc-collapsed" id="svcBox"'):h.index('    <div class="filter-head"', h.index('id="svcBox"'))] == tpl[tpl.index('    <div class="svc-box svc-collapsed" id="svcBox"'):tpl.index('    <div class="filter-head"', tpl.index('id="svcBox"'))]
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 4_800_000, f"raw too large: {len(raw)}"
    assert len(gz) < 1_600_000, f"gzip too large: {len(gz)}"
    # 不新增翻译 key：复用 P40_UI 的 3 个 key（由 P39_UI 合并进 globalP40UI）
    assert "P43_UI" not in h and "P43_UI" not in tpl
    assert not list((ROOT / "data").glob("p43*"))
    p40 = json.loads((ROOT / "data" / "p40_ui_i18n.json").read_text(encoding="utf-8"))["strings"]
    for k in ['tripToolsKicker', 'tripToolsSub']:
        assert len(p40) == 76 and all(k in p40[l] and p40[l][k] for l in p40), k
    ui = _ui(h)
    assert len(ui) == 71
    # ui-data 仍是 P28 的 71 个生成语种 × 224 key；tripTools 在其内，P40 的 2 个 key 在独立 P40_UI 块
    assert all(ui[l]["strings"].get("tripTools") for l in ui)
    assert all(len(ui[l]["strings"]) == 224 for l in ui)
    assert 'id="svcTitle"' in h and 'data-i18n="tripTools"' in h and "P40_UI" in h
    assert len(p40) == 76 and all(p40[l].get("tripToolsKicker") and p40[l].get("tripToolsSub") for l in p40)


def test_p43_regression_contracts_and_docs():
    p5 = (ROOT / "tests" / "_cdp_p5_test.js").read_text(encoding="utf-8")
    assert "P43" in p5 and "svcVis === 11" in p5 and "m.qOverflow === \"visible\"" in p5 and "m.cardTop < 1500" in p5 and "a.cardTop < 1500" in p5
    p9 = (ROOT / "tests" / "_cdp_p9_test.js").read_text(encoding="utf-8")
    assert "P43" in p9 and "M.cardTop < 1500" in p9
    p11 = (ROOT / "tests" / "_cdp_p11_test.js").read_text(encoding="utf-8")
    assert "P43" in p11 and "M.cardTop < 1500" in p11
    p42 = (ROOT / "tests" / "test_p42.py").read_text(encoding="utf-8")
    assert "M.cardTop < 1500" in p42
    # P40 的行程工具卡（9 links）/P6 的 trip 隐藏主工具条仍成立
    p6 = (ROOT / "tests" / "_cdp_p6_test.js").read_text(encoding="utf-8")
    assert "mainQLDisplay === \"none\"" in p6 and "toolsTop < e0.pickerTop" in p6
    p40 = (ROOT / "tests" / "test_p40.py").read_text(encoding="utf-8")
    assert "trip-links-wrap" in p40 and "tripLinksWrap" in p40
    # 测试接线
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p43"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p43.py" in gs and "tests/_cdp_p43_test.js" in gs
    # 流程/证据/文档
    for rel in ["p43_audit/backup/template.html", "p43_audit/tools/sync_p43.py", "p43_audit/tools/probe_p43.mjs", "p43_audit/P43报告.md"]:
        assert (ROOT / rel).is_file(), rel
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P43" in rd and "出行与预订工具" in rd and "p43_audit/P43报告.md" in rd


TESTS = [test_p43_template_css_contract, test_p43_markup_and_links_contract, test_p43_built_sync_sizes_and_no_new_keys, test_p43_regression_contracts_and_docs]


def main():
    ok = 0
    for fn in TESTS:
        fn()
        print("PASS", fn.__name__)
        ok += 1
    print("P43 静态测试：%d/%d 通过" % (ok, len(TESTS)))


if __name__ == "__main__":
    main()
