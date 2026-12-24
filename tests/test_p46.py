# -*- coding: utf-8 -*-
"""P46/P47：手机端「出行与预订工具」卡加收放按钮；P47 起页面打开时默认折叠（每次打开/刷新都折叠，不记忆）。
静态/构建契约测试；浏览器交互见 tests/_cdp_p46_test.js。"""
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


def _p46(txt):
    assert txt.count('<style id="p46">') == 1, txt.count('<style id="p46">')
    return txt.split('<style id="p46">', 1)[1].split("</style>", 1)[0]


def _block(txt):
    a = txt.index('<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">')
    b = txt.index('<div class="filter-head" id="filterHead">', a)
    return txt[a:b]


def _jsblock(txt):
    a = txt.index('  /* ===== P46/P47: collapse/expand for the mobile travel-tools card (collapsed by default on every load) ===== */')
    b = txt.index('  /* ===== /P46 ===== */', a)
    return txt[a:b]


def _ui(txt):
    m = re.search(r'id="ui-data"[^>]*>(.*?)</script>', txt, re.S)
    assert m
    return json.loads(m.group(1))


def test_p46_css_and_markup_contract():
    tpl = _tpl()
    p46 = _p46(tpl)
    assert tpl.index('<style id="p44">') < tpl.index('<style id="p46">') < tpl.index('</head>')
    before_media = p46.split('@media (max-width:720px){', 1)[0]
    assert '.svc-toggle{display:none}' in before_media
    assert '@media (max-width:720px){' in p46 and '.svc-box.svc-collapsed > .quick-links{display:none!important}' in p46
    for needle in [
        '.svc-toggle{display:inline-flex;align-items:center;justify-content:center;gap:5px;flex:0 0 auto;margin-inline-start:auto;min-height:40px;min-width:64px;',
        '.svc-toggle[aria-expanded="false"] .svc-chev{transform:rotate(180deg)}',
        '.svc-head .trip-links-title{flex:1 1 auto;min-width:0}',
    ]:
        assert needle in p46, needle
    # 按钮在头部内、紧跟在标题块后；P47 起默认折叠（初始 class/aria/文案均为折叠态）；语义化 aria
    block = _block(tpl)
    head = block.split('<div class="quick-links" id="svcLinks">', 1)[0]
    assert 'class="svc-toggle" id="svcToggle" aria-expanded="false" aria-controls="svcLinks"' in head
    assert '<span id="svcToggleTxt">Развернуть</span>' in head and 'class="svc-chev"' in head
    assert head.index('class="trip-links-name"') < head.index('class="svc-toggle"') < head.index('id="svcToggle"')
    assert '<div class="quick-links" id="svcLinks">' in block
    assert len(re.findall(r'<a class="qlink[^"]*"', block)) == 11
    # P43 的 11 链接、桌面隐藏头、trip 隐藏卡必须保持
    assert 'html[data-tab="trip"] .svc-box{display:none!important}' in tpl
    assert '.svc-head{display:none}' in tpl.split('<style id="p43">', 1)[1].split('</style>', 1)[0]


def test_p46_default_collapsed_and_toggle_js_contract():
    tpl = _tpl()
    js = _jsblock(tpl)
    assert 'var p46SvcCollapsed = true;' in js
    assert 'var p46SvcCollapsed = false;' not in js
    assert 'box.classList.toggle("svc-collapsed", p46SvcCollapsed);' in js
    assert 'btn.setAttribute("aria-expanded", p46SvcCollapsed ? "false" : "true");' in js
    assert 'lb.textContent = t(p46SvcCollapsed ? "tripToolsExpand" : "tripToolsCollapse");' in js
    assert 'btn.addEventListener("click", function(){' in js and 'p46SvcCollapsed = !p46SvcCollapsed;' in js
    assert 'localStorage' not in js and 'sessionStorage' not in js  # 不记忆折叠态，每次打开/刷新都默认折叠
    # renderAll 的 data-i18n 重涂之后同步一次（语言切换时按钮文案也正确）
    assert '    try{ p46SvcSync(); }catch(e){}\n' in tpl
    pos = tpl.index('    try{ p46SvcSync(); }catch(e){}')
    assert pos < tpl.index('    var sel = document.getElementById("langSel");', pos)
    assert '  tripImportFromHash();\n' in tpl and tpl.index('/* ===== /P46 ===== */') < tpl.index('  tripImportFromHash();')
    # 复用已有翻译 key，不新增语种/翻译文件
    assert not list((ROOT / "data").glob("p46*"))
    ui = _ui(SITE.read_text(encoding="utf-8"))
    assert len(ui) == 71 and all(len(ui[l]["strings"]) == 224 for l in ui)
    for k in ("tripToolsCollapse", "tripToolsExpand"):
        assert all(ui[l]["strings"].get(k) for l in ui), k
    # 5 个手写语种也都有这两条文案（t() 对它们回退到 DATA）
    for code in ("zh", "ru", "en", "hi", "si"):
        assert 'tripToolsCollapse: "' in tpl and 'tripToolsExpand: "' in tpl


def test_p46_built_sync_sizes_and_no_new_keys():
    h = SITE.read_text(encoding="utf-8")
    d = DOCS.read_text(encoding="utf-8")
    tpl = _tpl()
    assert SITE.read_bytes() == DOCS.read_bytes()
    assert _p46(h) == _p46(tpl) == _p46(d)
    ha, hb = h.index('<div class="svc-box svc-collapsed" id="svcBox"'), h.index('<div class="filter-head" id="filterHead"', h.index('id="svcBox"'))
    ta, tb = tpl.index('<div class="svc-box svc-collapsed" id="svcBox"'), tpl.index('<div class="filter-head" id="filterHead"', tpl.index('id="svcBox"'))
    assert h[ha:hb] == tpl[ta:tb]
    assert 'id="svcToggle"' in h and 'id="svcLinks"' in h and h.count('id="svcToggle"') == 1
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 6_000_000, f"raw too large: {len(raw)}"
    assert len(gz) < 2_100_000, f"gzip too large: {len(gz)}"
    assert 5_200_000 < len(raw) < 5_600_000, len(raw)
    # 原 P43 卡片/头部/链接与桌面内联条保持；只增加开关与折叠态
    assert '<style id="p43">' in h and h.count('<style id="p43">') == 1
    assert 'id="tripLinks" class="quick-links trip-links"' in h and 'id="tripLinksWrap"' in h


def test_p46_tests_docs_and_wiring():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p46"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p46.py" in gs and "tests/_cdp_p46_test.js" in gs
    p43 = (ROOT / "tests" / "test_p43.py").read_text(encoding="utf-8")
    assert 'id="svcLinks"' in p43 and '<div class="quick-links" id="svcLinks">' in p43
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P46" in rd and "p46_audit/P46报告.md" in rd
    for rel in ["p46_audit/backup/template.html", "p46_audit/tools/sync_p46.py", "p46_audit/tools/probe_p46.mjs", "p46_audit/P46报告.md"]:
        assert (ROOT / rel).is_file(), rel


TESTS = [test_p46_css_and_markup_contract, test_p46_default_collapsed_and_toggle_js_contract, test_p46_built_sync_sizes_and_no_new_keys, test_p46_tests_docs_and_wiring]


def main():
    ok = 0
    for fn in TESTS:
        fn()
        print("PASS", fn.__name__)
        ok += 1
    print("P46 静态测试：%d/%d 通过" % (ok, len(TESTS)))


if __name__ == "__main__":
    main()
