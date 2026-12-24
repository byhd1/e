# -*- coding: utf-8 -*-
"""P47：手机「出行与预订工具」取消默认展开——每次打开/刷新默认折叠，不记忆。
静态契约 + 构建同步/体积 + 测试接线。浏览器交互见 tests/_cdp_p47_test.js。"""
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


def _js(txt):
    a = txt.index("  /* ===== P46/P47: collapse/expand for the mobile travel-tools card (collapsed by default on every load) ===== */")
    b = txt.index("  /* ===== /P46 ===== */", a)
    return txt[a:b]


def _block(txt):
    a = txt.index('<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">')
    b = txt.index('<div class="filter-head" id="filterHead">', a)
    return txt[a:b]


def _ui(txt):
    m = re.search(r'id="ui-data"[^>]*>(.*?)</script>', txt, re.S)
    assert m
    return json.loads(m.group(1))


def test_p47_markup_and_js_default_collapsed():
    tpl = _tpl()
    # 首屏静态 HTML 就是折叠态（避免 JS 执行前先展开再收起的闪烁）
    assert '<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">' in tpl
    block = _block(tpl)
    head = block.split('<div class="quick-links" id="svcLinks">', 1)[0]
    assert 'id="svcToggle" aria-expanded="false" aria-controls="svcLinks"' in head
    assert '<span id="svcToggleTxt">Развернуть</span>' in head
    assert 'aria-expanded="true" aria-controls="svcLinks"' not in head
    assert 'id="svcToggleTxt">收起</span>' not in head
    assert len(re.findall(r'<a class="qlink[^"]*"', block)) == 11
    # JS 初始状态也必须是折叠（true = collapsed）
    js = _js(tpl)
    assert "var p46SvcCollapsed = true;" in js
    assert "var p46SvcCollapsed = false;" not in js
    assert 'box.classList.toggle("svc-collapsed", p46SvcCollapsed);' in js
    assert 'btn.setAttribute("aria-expanded", p46SvcCollapsed ? "false" : "true");' in js
    assert 'lb.textContent = t(p46SvcCollapsed ? "tripToolsExpand" : "tripToolsCollapse");' in js
    assert "localStorage" not in js and "sessionStorage" not in js  # 不记忆，重新打开永远折叠
    assert 'btn.addEventListener("click", function(){' in js and "p46SvcCollapsed = !p46SvcCollapsed;" in js
    # CSS 是原有 P46 规则（折叠时隐藏链接），只换默认态
    assert ".svc-box.svc-collapsed > .quick-links{display:none!important}" in tpl
    assert '.svc-toggle[aria-expanded="false"] .svc-chev{transform:rotate(180deg)}' in tpl
    assert "collapses by default on every load" in tpl
    # renderAll 的 data-i18n 重涂后仍会同步按钮文案；P47 未新增任何 UI key/翻译文件
    assert "    try{ p46SvcSync(); }catch(e){}\n" in tpl
    assert not list((ROOT / "data").glob("p47*"))
    ui = _ui(SITE.read_text(encoding="utf-8"))
    assert len(ui) == 71 and all(len(ui[l]["strings"]) == 224 for l in ui)
    for k in ("tripToolsExpand", "tripToolsCollapse"):
        assert all(ui[l]["strings"].get(k) for l in ui), k


def test_p47_built_sync_and_size():
    tpl = _tpl()
    h = SITE.read_text(encoding="utf-8")
    d = DOCS.read_text(encoding="utf-8")
    assert SITE.read_bytes() == DOCS.read_bytes()
    # 首屏 HTML（非 JS）折叠：初始 class、aria、默认俄文按钮文案
    for doc, name in ((tpl, "template"), (h, "site"), (d, "docs")):
        assert '<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">' in doc, name
        assert 'id="svcToggle" aria-expanded="false" aria-controls="svcLinks"' in doc, name
        assert '<span id="svcToggleTxt">Развернуть</span>' in doc, name
        assert "var p46SvcCollapsed = true;" in doc, name
        assert "var p46SvcCollapsed = false;" not in doc, name
    # 与模板一致（site/docs 只应做与模板相同的替换）
    ha, hb = h.index('<div class="svc-box svc-collapsed" id="svcBox"'), h.index('<div class="filter-head" id="filterHead"', h.index("id=\"svcBox\""))
    ta, tb = tpl.index('<div class="svc-box svc-collapsed" id="svcBox"'), tpl.index('<div class="filter-head" id="filterHead"', tpl.index("id=\"svcBox\""))
    assert h[ha:hb] == tpl[ta:tb] == d[d.index('<div class="svc-box svc-collapsed" id="svcBox"'):d.index('<div class="filter-head" id="filterHead"', d.index("id=\"svcBox\""))]
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert 5_200_000 < len(raw) < 5_600_000, len(raw)
    assert len(gz) < 2_100_000, len(gz)
    # 桌面内联条 / P43 / P46 的其余契约仍保持
    assert '<style id="p43">' in h and '<style id="p46">' in h
    assert 'id="tripLinks" class="quick-links trip-links"' in h and 'id="tripLinksWrap"' in h
    assert 'html[data-tab="trip"] .svc-box{display:none!important}' in h


def test_p47_updated_p46_contract_and_wiring():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p47"' in tc and "def _run_legacy_tests" in tc and "GITHUB_ACTIONS" in tc
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p47.py" in gs and "tests/_cdp_p47_test.js" in gs
    # P46 回归用例已按 P47 新契约更新（旧“默认展开”断言不能残留）
    p46 = (ROOT / "tests" / "test_p46.py").read_text(encoding="utf-8")
    assert "var p46SvcCollapsed = true;" in p46
    # P46 测试现在反过来防回归：确保模板没有旧的 false 默认值
    assert "assert 'var p46SvcCollapsed = false;' not in js" in p46
    assert 'aria-expanded="false" aria-controls="svcLinks"' in p46
    p46c = (ROOT / "tests" / "_cdp_p46_test.js").read_text(encoding="utf-8")
    assert "collapsed" in p46c and "默认折叠" in p46c
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P47" in rd and "p47_audit/P47报告.md" in rd
    for rel in [
        "p47_audit/P47报告.md",
        "p47_audit/tools/sync_p47.py",
        "p47_audit/backup/site_index.html",
        "tests/test_p47.py",
        "tests/_cdp_p47_test.js",
    ]:
        assert (ROOT / rel).is_file(), rel


TESTS = [
    test_p47_markup_and_js_default_collapsed,
    test_p47_built_sync_and_size,
    test_p47_updated_p46_contract_and_wiring,
]


def main():
    ok = 0
    for fn in TESTS:
        fn()
        print("PASS", fn.__name__)
        ok += 1
    print("P47 静态测试：%d/%d 通过" % (ok, len(TESTS)))


if __name__ == "__main__":
    main()
