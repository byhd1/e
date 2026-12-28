# -*- coding: utf-8 -*-
"""P33：统计采集口径修正 —— 页面打开（新口径）+ 旧会话仅存档 + 归档自检/逐日合计。

用户需求：把统计网页里的统计采集机制做得更准确，数据做准后判断多少用户使用与浏览。
改动：
1. 公共站新增统一统计发送器 window.__p33Send（仅正式站 / 非自动化爬虫 / 未 DNT / 在线 /
   可见才发送；keepalive + 有限重试）；新增页面打开计数 v2-pv-YYYY-MM-DD（每次可见加载计 1 次）。
2. 旧会话 pv-* 计数原样保留（只作历史存档）；UV 估算不变。
3. pageviews_archive：新增 views / views_since / metrics.version=2 / integrity 自检；累计 PV 改为逐日相加。
4. owner 看板：主视图只使用页面打开新口径；旧会话只在 CSV/归档保留；顶部数字、图表、每日历史、
   CSV 口径说明全部同步；350+ 个 76 语种译本不涉及公共站界面。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

TEMPLATE = ROOT / "src" / "template.html"
ARCHIVE_PY = ROOT / "src" / "pageviews_archive.py"
OWNER = ROOT / "src" / "assets" / "owner-b159195d.html"
ARCHIVE = ROOT / "docs" / "pageviews-history.json"
SITE_INDEX = ROOT / "site" / "index.html"
DOCS_INDEX = ROOT / "docs" / "index.html"


def _t():
    return TEMPLATE.read_text(encoding="utf-8")


def _o():
    return OWNER.read_text(encoding="utf-8")


def test_p33_tracker_helper_guards_and_retry():
    s = _t()
    assert "window.__p33Send = send;" in s
    for needle in [
        'var API = "https://abacus.jasoncameron.dev/hit/byhd1-e-calendar/";',
        "function liveOk(){", "function isBot(){", "function send(key, opts){",
        'location.hostname === "byhd1.github.io"', 'location.pathname.indexOf("/e/") === 0',
        "!window.__p12NoStats", "!navigator.webdriver", 'navigator.doNotTrack !== "1"',
        'navigator.onLine === false', 'opts.visibleOnly && document.visibilityState !== "visible"',
        "opts.maxTries || 2", "600 * tries", "encodeURIComponent(key)", "keepalive: true",
        "cache: \"no-store\"", '?t=" + Date.now()',
    ]:
        assert needle in s, needle
    blk = s[s.index("/* P33 统计发送器"):]
    blk = blk[:blk.index("</script>")]
    # 只向上报固定计数器，不带页面 URL/UA/个人信息
    assert "document.cookie" not in blk
    assert "navigator.userAgent" in blk  # 仅用于 isBot 判断
    assert "encodeURIComponent(key)" in blk


def test_p33_page_open_counter_new_metric():
    s = _t()
    assert "页面打开（准确浏览）" in s
    assert 'hit("v2-pv-" + md);' in s
    assert s.count('hit("v2-pv-" + md);') == 1, "page-open hit should be emitted only by countPageOpen"
    i = s.index("var __v2sent = false;")
    blk = s[i:i + 800]
    assert "if(__v2sent) return;" in blk
    assert 'if(document.visibilityState && document.visibilityState !== "visible") return;' in blk
    assert "__v2sent = true;" in blk
    assert "countPageOpen();" in blk
    assert 'document.addEventListener("visibilitychange"' in blk
    # 页面打开不写 localStorage/sessionStorage（刷新/新标签均计 1 次）；旧会话仍按原逻辑去重并存档
    assert "p12s_" in s and "p12v_" in s
    assert 'hit("pv-total"); hit("pv-" + md);' in s and 'hit("uv-" + md);' in s
    # 地理浏览与旧会话计数都走统一发送器（可靠性/过滤一致）
    assert "if (window.__p33Send) window.__p33Send(k, {maxTries: 2});" in s
    assert "if(window.__p33Send) window.__p33Send(k, {maxTries: 2});" in s


def test_p33_archive_metrics_and_new_views():
    a = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    days = a["days"]
    vs = a.get("views_since")
    assert vs == "2026-12-21", vs
    m = a.get("metrics") or {}
    assert m.get("version") == 2
    assert m.get("views_since") == vs
    assert m.get("views_key") == "v2-pv-YYYY-MM-DD"
    ig = m.get("integrity") or {}
    pv_days = [d for d in days if isinstance(d.get("pv"), (int, float))]
    assert ig.get("pv_days_sum") == sum(d["pv"] for d in pv_days)
    assert ig.get("uv_max_day") == max(d["uv"] for d in days if isinstance(d.get("uv"), (int, float)))
    assert ig.get("pv_gap") == ig["pv_days_sum"] - ig["pv_total_raw"]
    new_days = [d for d in days if d["date"] >= vs]
    assert new_days, "no days in new metric window"
    for d in new_days:
        assert isinstance(d.get("views"), int) and d["views"] >= 0, d
    assert ig.get("views_days_sum") == sum(d["views"] for d in new_days)
    assert ig.get("views_known_days") == len(new_days)
    tot = a["totals"]
    assert tot["views"] == ig["views_days_sum"]
    assert tot["views_today"] == new_days[-1]["views"]
    assert tot["views_since"] == vs
    assert tot["raw_pv_total"] == ig["pv_total_raw"]
    assert tot["pv"] == ig["pv_days_sum"]
    assert all(d.get("views") is None for d in days if d["date"] < vs), "pre-P33 days must not fake views"
    # 采集代码常量 & 写入位置
    src = ARCHIVE_PY.read_text(encoding="utf-8")
    assert 'VIEWS_START = "2026-12-21"' in src
    assert "METRICS_VERSION = 2" in src
    assert '"v2-pv-" + d' in src
    assert '"metrics"' in src and '"views_since"' in src and '"views_days_sum"' in src


def test_p33_owner_uses_page_opens_only():
    s = _o()
    assert 'var VIEWS_SINCE = "2026-12-21";' in s
    # 5 个只读实时 key，含新增 v2-pv-YYYY-MM-DD
    assert 'var liveKeys = ["pv-total", "uv-total", "pv-" + today, "uv-" + today, "v2-pv-" + today];' in s
    assert 'getVal(k, 3)' in s
    # 主视图只接收新口径 days（旧会话 pv 不进 daysMap / 图 / 每日表 / 顶部）
    assert 'if (!d || !d.date || d.date < since || typeof d.views !== "number") return;' in s
    assert 'daysMap[d.date] = { date: d.date, pv: Number(d.views) || 0, uv: Number(d.uv) || 0 };' in s
    assert 'daysMap[today] = { date: today, pv: Number(live.viewsToday) || 0, uv: Number(live.uvToday) || 0 };' in s
    assert '$("sToday").textContent = fmtNum(today.pv || 0);' in s
    assert 'var tot = { pv: sumPv,' in s
    assert '旧口径自检：逐日会话合计 ' in s and '（累计改用逐日相加）' in s
    # CSV 保留新旧两口径；旧会话列不丢
    m = re.search(r"function csv\(\)\{(.*?)\n  \}", s, re.S)
    assert m
    assert '["date", "views", "sessions", "uv", "timezone", "note"]' in m.group(1)
    assert "hasV ? d.views : \"\"" in m.group(1) and "d.pv || 0" in m.group(1)
    # 文案/口径标注
    for needle in ["逐日记录页面打开（PV，新口径自 2026-12-21 起）与访客数（UV）",
                   "口径：页面打开（PV）为每次可见页面加载计 1 次",
                   "页面打开自 2026-12-21 起统计", "旧会话口径仅存档",
                   "区间页面打开（PV）", "日均页面打开（PV）", "单日最高（PV）",
                   "打开/访客", "每日浏览量（页面打开）"]:
        assert needle in s, needle


def test_p33_i18n_and_build_sync():
    s = _o()
    for zh, ru, en in [
        ("今日页面打开", "Открытия страниц сегодня", "Page opens today"),
        ("页面打开（PV）", "Открытия страниц (PV)", "Page opens (PV)"),
        ("打开/访客", "Откр./посет.", "Opens/visitor"),
    ]:
        assert f'"{zh}": ["{ru}", "{en}"]' in s, zh
    assert 'Daily page opens (PV, new metric since 2026-12-21)' in s
    assert 'Открытия страниц (PV, новая метрика с 2026-12-21)' in s
    # 动态 KPI 文案（N 天有记录）兼容旧 regex
    assert 'k.match(/^(\\d+) 天有记录$/)' in s
    assert 'k.match(/^归档更新 (.+)$/)' in s
    # 构建产物同步 & 新发送器已注入
    sb, db = SITE_INDEX.read_bytes(), DOCS_INDEX.read_bytes()
    assert sb == db, "docs/index.html must equal site/index.html before deploy"
    site = sb.decode("utf-8")
    for needle in ["window.__p33Send = send;", 'hit("v2-pv-" + md);', 'id="p32-dark"', "prefers-color-scheme: dark"]:
        assert needle in site, needle
    # owner 源/构建产物三方一致
    ow = OWNER.read_bytes()
    for rel in ["site/owner-b159195d.html", "docs/owner-b159195d.html"]:
        assert (ROOT / rel).read_bytes() == ow, rel


def test_p33_regression_cores():
    # P12 旧会话归档仍存在；P31 的每日历史面板仍在；P32 深色块仍在
    s = _t()
    assert 'id="p12GeoView"' not in s and "window.__p12GeoView" in s
    assert "data-i18n" in s
    o = _o()
    assert 'id="dailyPanel"' in o and 'id="dailyBody"' in o
    assert "if (L === \"zh\" || !s || !hasCJK(s)) return s;" in o
    assert "P33" in s or "P33" in o


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P33 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P33 FAIL {fn.__name__}: {e}")
    print(f"P33 统计采集测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
