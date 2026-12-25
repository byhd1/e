# -*- coding: utf-8 -*-
"""P12：站长私密浏览统计（匿名无 Cookie 计数 + 未公开口令看板）。
- 首页只发匿名计数（仅线上正式站；WebDriver/DNT/本地/?nostats=1 不计），不显示任何数字，不链接看板。
- 看板 owner-*.html 未公开、noindex、需口令（SHA-256 哈希）；文件不落明文口令。
- 不破坏 P11 真实地标白模 / P10 票价 / P9 动态日期 / 预算。
"""
import gzip
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
ASSETS = ROOT / "src" / "assets"
SITE = ROOT / "site" / "index.html"
OWNER = list(ASSETS.glob("owner-*.html"))


def test_p12_tracker_markup_and_privacy_guards():
    h = TPL
    # 计数脚本内联在首页，无外链 script / img
    for marker in ["P12 站长私密浏览统计", "byhd1-e-calendar", "abacus.jasoncameron.dev/hit/",
                   'location.hostname !== "byhd1.github.io"', 'location.pathname.indexOf("/e/") !== 0',
                   "navigator.webdriver", "navigator.doNotTrack", "nostats=1", "__p12NoStats",
                   'hit("pv-total")', 'hit("pv-" + md)', 'hit("uv-" + md)', 'hit("uv-total")',
                   "sessionStorage", "localStorage"]:
        assert marker in h, marker
    # 无 Cookie；不记录 IP/UA/来源等个人字段
    tracker = h[h.index("P12 站长私密浏览统计"):]
    tracker = tracker[:tracker.index("</script>")]
    assert "document.cookie" not in tracker and "cookie" not in tracker.lower().replace("无 cookie", "")
    for bad in ["navigator.userAgent", "navigator.language", "geo", "ip", "referrer", "fingerprint"]:
        assert bad not in tracker, bad
    # 首页不显示任何浏览数字、不链接看板、不暴露看板文件名
    assert "仅站长可见" in h and "匿名浏览计数" in h  # 页脚透明说明（不含数字）
    assert not OWNER or (OWNER[0].name not in h), "首页不应出现看板文件名"
    assert 'id="dash"' not in h and 'id="gate"' not in h and "站长私密看板" not in h
    # 跟踪键只命中计数端点
    assert "abacus.jasoncameron.dev/get/" not in tracker
    # P11 真实地标白模仍在（未被 P12 破坏）
    assert 'data-landmark="Ворота Минска"' in h and h.count("data-landmark=") == 6
    # 无外链 script/img
    assert len(re.findall(r'<script[^>]+src=', h)) == 0 and "<img" not in h.split("</head>")[0]


def test_p12_owner_dashboard_private_gate():
    assert len(OWNER) == 1, f"应恰好有 1 个 owner-*.html，实际 {len(OWNER)}"
    p = OWNER[0]; s = p.read_text(encoding="utf-8")
    assert p.name.startswith("owner-") and len(p.name) >= 18
    assert '<meta name="robots" content="noindex,nofollow,noarchive,nosnippet">' in s
    assert '<meta name="referrer" content="no-referrer">' in s
    # 口令哈希（不落明文）；页面有门禁 + 看板
    m = re.search(r'var KEYHASH = "([0-9a-f]{64})";', s)
    assert m, "看板缺少口令 SHA-256 哈希"
    assert "byv_" not in s, "看板/仓库中不能出现明文口令"
    assert 'id="gate"' in s and 'id="dash"' in s and 'type="password"' in s
    for marker in ['abacus.jasoncameron.dev/get/', 'byhd1-e-calendar', '"pv-total"', '"uv-total"', 'pv-" + ', 'uv-" + ',
                   'localStorage', 'crypto.subtle', 'SHA-256']:
        assert marker in s, marker
    # 看板自身无外链脚本/图片/字体；只 fetch 计数 API
    assert '<script src=' not in s and '<link rel="stylesheet"' not in s and "<img" not in s
    assert "fonts.googleapis" not in s and "cdn." not in s
    # 无公开入口：首页/robots/sitemap 不提及看板
    for f in [ROOT / "src" / "assets" / "robots.txt", ROOT / "src" / "assets" / "sitemap.xml"]:
        if f.exists():
            assert p.name not in f.read_text(encoding="utf-8")
    # 本地访问信息若存在：校验文件名/哈希/口令一致（CI 无此文件则跳过）
    acc = ROOT / "p12_audit" / "owner_access.json"
    if acc.exists():
        a = json.loads(acc.read_text(encoding="utf-8"))
        assert a["filename"] == p.name
        assert hashlib.sha256(a["key"].encode()).hexdigest() == m.group(1)
        assert a["key"] not in s


def test_p12_built_budget_and_p11_kept():
    if not SITE.exists():
        return  # GitHub Actions 预构建阶段只跑源码级检查
    raw = SITE.read_bytes(); h = raw.decode("utf-8")
    # P28：76 语种全量内嵌，预算由 2.10MB / 620KB 调到 6.00MB / 2.10MB
    assert len(raw) < 6_000_000, len(raw)
    assert len(gzip.compress(raw, 9)) < 2_100_000
    # P12 跟踪脚本 & 隐私说明已进构建页
    assert "P12 站长私密浏览统计" in h and "byhd1-e-calendar" in h and 'id="viewNote"' in h
    # 看板随 assets 一起构建到 site，但首页不链接
    assert len(OWNER) == 1
    dash = SITE.parent / OWNER[0].name
    assert dash.exists() and dash.stat().st_size > 15000
    assert OWNER[0].name not in h
    # P11 白模 / P10+P38 票价（开幕日免费+条件说明）/ 动态日期 / 手机徽章 仍保留
    assert h.count("data-landmark=") == 6 and 'data-landmark="Ворота Минска"' in h
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    inf = json.loads(re.search(r'<script id="infos-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert 580 <= len(ev) <= 800, len(ev)
    assert len([i for i in inf if i.get("checked")]) >= 12
    e = next((x for x in ev if x.get("id") == "974a45fde275b29cf64f"), None)
    if e is not None:  # P52：2026-12-22 开幕场已过期
        assert e.get("f") == 1 and e.get("p") == "3.00–5.00 BYN" and e.get("pn") and len(e.get("pni") or {}) == 76
    for m in ["applyMapDates", "dayMapMiniTpl", "data-by=\"1\"", "geoBoundaries", "mapCredit"]:
        assert m in h, m
    # P12.1：1 年长期归档已生成并随站点发布；看板读归档（不是只读最近 14 天）
    hist = SITE.parent / "pageviews-history.json"
    assert hist.exists(), "site/pageviews-history.json missing"
    a = json.loads(hist.read_text(encoding="utf-8"))
    assert a["schema"] == 1 and a["started"] == "2026-12-19"
    assert "1 year" in a["retention"] and "no automatic pruning" in a["retention"]
    assert isinstance(a.get("days"), list) and a["days"] and a["days"][0]["date"] == "2026-12-19"
    assert isinstance(a.get("snapshots"), list) and a["snapshots"] and "ts" in a["snapshots"][-1]
    dash_txt = (SITE.parent / OWNER[0].name).read_text(encoding="utf-8")
    for m in ["./pageviews-history.json", "近 365 天", "全部", "下载全部 CSV", "月度归档", "不自动删除", "Git 历史"]:
        assert m in dash_txt, m
    assert "14 天" not in dash_txt.split("近 365 天")[0][-200:]  # 不再是 14 天上限
    # 单文件/无图片仍成立；DOM 计数脚本不新增可见节点
    assert "<img" not in h.split("</head>")[0] and len(re.findall(r'<script[^>]+src=', h)) == 0


def test_p12_archive_retention_over_one_year_and_backfill():
    """单元验证归档逻辑：保留 >365 天旧记录、不裁剪；补齐缺失日期；追加时间快照；失败不毁旧档。"""
    sys.path.insert(0, str(ROOT))
    from src import pageviews_archive as pa

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        start = "2025-12-01"
        old_end = "2026-12-17"
        d = datetime.strptime(start, "%Y-%m-%d").date(); e = datetime.strptime(old_end, "%Y-%m-%d").date()
        days = []
        i = 0
        while d <= e:
            days.append({"date": d.isoformat(), "pv": i % 5, "uv": 1, "updated_at": "2026-12-18T00:00:00Z"}); i += 1; d += timedelta(days=1)
        a0 = {"schema": 1, "started": start, "retention": pa.RETENTION, "days": days,
              "snapshots": [{"ts": "2026-12-18T00:00:00Z", "pv_total": 1, "uv_total": 1}]}
        pa._write_archive(a0, root)
        expected = len(days) + 2  # 旧日 + 12-18 + 12-19
        assert expected >= 365
        calls = []
        def fake_get(key):
            calls.append(key)
            if key == "pv-total": return 999
            if key == "uv-total": return 321
            if key.startswith("pv-"): return 7
            if key.startswith("uv-"): return 3
            return 0
        now = datetime(2026, 12, 19, 15, 0, 0, tzinfo=timezone.utc)
        a1, ok = pa.build_archive(root=root, fetch=fake_get, now=now, sleep_s=0)
        assert ok
        # 365+ 天旧记录全部保留、没有裁剪；补上今天（+ 之前缺失的 12-18）
        dates = [x["date"] for x in a1["days"]]
        assert dates[0] == start and dates[-1] == "2026-12-19"
        assert len(a1["days"]) == expected and len(a1["days"]) >= 365
        assert "2026-12-18" in dates  # 原档案缺的昨天自动补齐
        today = next(x for x in a1["days"] if x["date"] == "2026-12-19")
        assert today["pv"] == 7 and today["uv"] == 3
        # P33：累计浏览改为逐日相加；原始 pv-total 仅保留用于自检
        assert a1["totals"]["pv"] == sum(x["pv"] for x in a1["days"])
        assert a1["totals"]["raw_pv_total"] == 999 and a1["totals"]["uv"] == 321
        assert len(a1["snapshots"]) == 2 and a1["snapshots"][-1]["ts"].endswith("Z")
        assert a1["coverage"]["days"] == expected and "1 year" in a1["retention"]
        # 再跑一次：旧快照/旧日期还在，快照追加（不裁剪）
        a2, ok2 = pa.build_archive(root=root, fetch=fake_get, now=now + timedelta(hours=1), sleep_s=0)
        assert ok2 and len(a2["days"]) == expected and len(a2["snapshots"]) == 3
        # 网络全挂：不毁旧档（保留原天数/快照），返回 ok=False 但不抛异常
        a3, ok3 = pa.build_archive(root=root, fetch=lambda k: None, now=now + timedelta(hours=2), sleep_s=0)
        assert ok3 is False and len(a3["days"]) == expected and len(a3["snapshots"]) == 3
        assert "1 year" in a3["retention"] and a3["started"] == start


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P12 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P12 FAIL {fn.__name__}: {e}")
    print(f"P12 私密浏览统计测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
