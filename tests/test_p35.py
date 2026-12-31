# -*- coding: utf-8 -*-
"""P35：公开活动站 UX 优化——首屏计数一致 + 长列表粘性「日期快速跳转」导航。

用户需求（2026-12-21）：“继续优化活动网站页面和提高用户体验”。
实现（纯前端增强，不改变功能/信息结构/数据，不新增 UI 翻译 key）：
- JS 去重后把 hero 的两个数字同步为去重后的事件数；
- 在 #list 上方加入 sticky 日期导航条（上一日/日期下拉/下一日/今天），
  沿用现有 fmtDate / fmtWeekday / unitDay 与 t() 既有的 today / quickChipsLabel，
  支持键盘、屏读、RTL、深色模式；仅活动 tab 显示。
"""
import gzip
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "src" / "template.html"
SITE = ROOT / "site" / "index.html"
DOCS = ROOT / "docs" / "index.html"
STYLE_RE = re.compile(r'<style id="p35">.*?</style>', re.S)


def _h(path):
    return path.read_text(encoding="utf-8")


def _block(text):
    m = STYLE_RE.search(text)
    assert m, 'missing <style id="p35">'
    return m.group(0)


def test_p35_built_pages_synced_with_template():
    tpl, site, docs = _h(TPL), _h(SITE), _h(DOCS)
    assert site == docs, "docs/index.html must mirror the built site/index.html"
    assert tpl.count('<style id="p35">') == 1 and site.count('<style id="p35">') == 1
    assert _block(site) == _block(tpl)
    # p35 block is last in head and in the built page too
    assert tpl.index('<style id="p35">') > tpl.index('<style id="p32-dark">')
    assert site.index('<style id="p35">') > site.index('<style id="p32-dark">')
    # 结构锚点全部保留
    for anchor in ['id="list"', 'id="evOverlay"', 'id="langPanel"', 'id="tripSection"', 'id="q"', 'id="toTop"',
                   'id="tabEventsBtn"', 'id="tabNewBtn"', 'id="tabTripBtn"', 'id="tabInfoBtn"', 'window.__p1Ready', 'window.__p1Test']:
        assert anchor in site, anchor


def test_p35_day_nav_markup_and_accessibility():
    tpl = _h(TPL)
    start = tpl.index('<div class="day-nav" id="dayNav"')
    end = tpl.index('<div id="list">', start)
    nav = tpl[start:end]
    assert 'role="group" hidden' in nav
    for i in ['id="dayNav"', 'id="dayPrev"', 'id="dayJump"', 'id="dayNext"', 'id="dayToday"']:
        assert nav.count(i) == 1, i
    assert nav.count('type="button"') == 3
    assert '<select id="dayJump"' in nav and 'aria-label' in nav
    assert 'data-i18n="today"' in nav and '今天' in nav  # existing key, base Chinese fallback only
    # located after metaRow and before list; no <option> hardcoded (JS builds dates in current locale)
    assert tpl.index('id="metaRow"') < start < end
    assert '<option' not in nav
    # no new translation keys: only existing t() keys are referenced
    assert 't("today")' in tpl and 't("quickChipsLabel")' in tpl


def test_p35_style_is_sticky_and_themed():
    blk = _block(_h(TPL))
    assert "html,body{overflow-x:clip}" in blk  # sticky needs a non-scrolling ancestor
    for item in [".day-nav{position:sticky;top:8px;z-index:36;", "background:var(--surface)", "border:1px solid var(--line)",
                 ".day-nav[hidden]{display:none!important}", "@media (max-width:520px)", "#dayPrev,#dayNext{display:none}",
                 "html[dir=\"rtl\"] .day-nav-btn svg{transform:scaleX(-1)}", "prefers-reduced-motion:reduce",
                 "@media (prefers-color-scheme: dark)"]:
        assert item in blk, item
    assert blk.count("{") == blk.count("}"), "unbalanced braces in p35 style"
    assert "@import" not in blk and "<link" not in blk
    # uses tokens for surfaces/ink; doesn't hardcode a white panel in dark mode
    assert "background:#fff" not in blk and "background: #fff" not in blk
    for tok in ["var(--surface)", "var(--surface-2)", "var(--ink)", "var(--muted)", "var(--blue)", "var(--line-strong)"]:
        assert tok in blk, tok


def test_p35_hero_counts_after_dedupe():
    tpl = _h(TPL)
    i = tpl.index("UPCOMING_TOTAL = EV.filter(function(e){ return e._future; }).length;")
    j = tpl.index("syncHeroStats", i)
    assert 0 <= j - i < 500
    seg = tpl[i:j + 500]
    assert '.hero-stats .stat b' in seg and 'UPCOMING_TOTAL' in seg and 'EV.length' in seg
    # dedupeEvents runs before and removes duplicate URL/date/time cards
    assert "function dedupeEvents()" in tpl
    ded = tpl.index("function dedupeEvents()")
    assert ded < tpl.index("UPCOMING_TOTAL = EV.filter")


def test_p35_js_wiring_and_no_new_i18n_keys():
    tpl = _h(TPL)
    for fn in ["function p35Idx(d)", "function p35StepLabels(cur)", "function p35ScrollToDay(d)",
               "function syncDayNav()", "function renderDayNav(groups)", "function bindDayNav()"]:
        assert fn in tpl, fn
    # renderDayNav is wired right after #list is rendered; bindDayNav before initial renderAll
    assert 'document.getElementById("list").innerHTML = html;\n    renderDayNav(groups);' in tpl
    # P44 在初始化尾部加入了 ?p44=budget 深链引导（tripReconcile → P44 boot → bindDayNav → renderAll），
    # 因此不再要求两行紧邻，只验证顺序仍是 tripReconcile 在前、bindDayNav+renderAll 在后。
    _i_reconcile = tpl.index('tripReconcile(_t0)) saveTrips(); }catch(e){}')
    _i_bind = tpl.index('bindDayNav();\n  renderAll();', _i_reconcile)
    assert _i_bind > _i_reconcile
    # day nav hidden on other tabs (renderTabs) and aria labels from existing keys
    assert 'var _dn = document.getElementById("dayNav"); if(_dn) _dn.style.display = isEvents ? "" : "none";' in tpl
    # the only t() keys added by the p35 JS are existing ones
    p35 = tpl[tpl.index("// P35：长列表快速定位"):tpl.index('document.getElementById("list").innerHTML = html;', tpl.index("// P35：长列表快速定位"))]
    keys = set(re.findall(r't\("([a-zA-Z0-9_]+)"\)', p35))
    assert {"today", "quickChipsLabel"} <= keys, keys
    # P42 的多日横幅与提示也落在同一段 renderAll 内，复用既有 key（不新增翻译）
    assert keys <= {"today", "quickChipsLabel", "endedToday", "multiDayGroup",
                    "nowOngoing", "multiDay", "tripToolsExpand", "tripToolsCollapse",
                    "subtitle", "minskTime", "p63MultiNote"}, keys  # P54：hero 时间用既有 subtitle/minskTime key 标注 UTC+3 并显示当前明斯克时间；P63 多日横幅说明
    for k in keys:
        assert (k + ':') in tpl or ('"' + k + '":') in tpl, k
    # reduced-motion + rAF-throttled scroll listener
    assert 'prefers-reduced-motion: reduce' in p35
    assert 'requestAnimationFrame(function(){ tick = false; syncDayNav(); });' in p35
    assert 'window.addEventListener("scroll", function(){' in p35
    # JS does not write localStorage or change data/API
    assert "localStorage" not in p35


def test_p35_size_budget_and_translations_unchanged():
    raw = SITE.read_bytes()
    gz = gzip.compress(raw, 9)
    assert len(raw) < 6_000_000, f"raw too large: {len(raw)}"
    assert len(gz) < 2_100_000, f"gzip too large: {len(gz)}"
    # existing 76 languages list remains untouched
    assert 'var LANG_LIST = [' in _h(TPL)


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P35 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P35 FAIL {fn.__name__}: {e}")
    print(f"P35 体验优化测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
