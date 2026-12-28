# -*- coding: utf-8 -*-
"""P49：统计页历史访客修复 —— 归档近 7 天刷新 + 每日历史包含旧会话天（UV/旧会话数）+ CI 站点基线自举。

用户反馈（2026-12-23）：统计页面没有正确显示过去的访客数量。
根因：① 小时归档只刷新今天/昨天，12-21 的跨日最终值停在旧快照；② owner 的每日历史
只保留有 views 的新口径天，12-19/20 的 UV/旧会话被过滤；③ GitHub Actions checkout
没有 site/，测试在 build 前失败，归档停更。
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OWNER = ROOT / "src" / "assets" / "owner-b159195d.html"


def _owner():
    return OWNER.read_text(encoding="utf-8")


def _j(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_p49_archive_refreshes_last_seven_days():
    import tempfile
    from src.pageviews_archive import TZ, REFRESH_DAYS, build_archive

    assert REFRESH_DAYS == 7
    src = (ROOT / "src" / "pageviews_archive.py").read_text(encoding="utf-8")
    assert "recent_from = " in src and "or d >= recent_from" in src

    # Fixture: old ledger had stale values for 12-14..12-21, today is 12-22.
    # recent_from = 12-16 -> 12-14/15 must stay old; 12-16..12-21 must refresh; 12-22 new.
    dates = ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21"]
    old_days = []
    for d in dates:
        rec = {"date": d, "pv": 10, "uv": 1}
        if d >= "2026-12-21":
            rec["views"] = 1
        old_days.append(rec)
    fixture = {
        "schema": 1, "started": "2026-12-14", "views_since": "2026-12-21",
        "days": old_days, "snapshots": [], "totals": {"pv": 80, "uv": 8},
        "updated_at": "2026-12-21T00:00:00Z",
    }

    def fake_get(key):
        if key == "pv-total":
            return 500
        if key == "uv-total":
            return 60
        if key.startswith("pv-"):
            return 50
        if key.startswith("uv-"):
            return 20
        if key.startswith("v2-pv-"):
            return 11
        return None

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "docs").mkdir()
        (root / "docs" / "pageviews-history.json").write_text(json.dumps(fixture), encoding="utf-8")
        a, ok = build_archive(root=root, fetch=fake_get, now=datetime(2026, 12, 22, 12, 0, tzinfo=TZ),
                              sleep_s=0, fetch_geo=False)
        assert ok
        dm = {d["date"]: d for d in a["days"]}
        # older than 7-day window is not re-read and not rewritten
        assert dm["2026-12-14"]["pv"] == 10 and dm["2026-12-15"]["pv"] == 10
        # inside window is refreshed from Abacus (stale 10 -> 50)
        for d in dates[2:]:
            assert dm[d]["pv"] == 50 and dm[d]["uv"] == 20, (d, dm[d])
        assert dm["2026-12-21"]["views"] == 11
        assert dm["2026-12-22"]["views"] == 11 and dm["2026-12-22"]["pv"] == 50
        assert a["totals"]["views"] == 22  # 12-21 + 12-22 only
        assert a["updated_at"].startswith("2026-12-22T09:00:00Z")
        # both docs and site copies written
        assert (root / "site" / "pageviews-history.json").exists()
        assert json.loads((root / "site" / "pageviews-history.json").read_text(encoding="utf-8")) == a


def test_p49_current_archive_has_final_values_and_old_days():
    a = _j("docs/pageviews-history.json")
    assert (ROOT / "docs" / "pageviews-history.json").read_bytes() == (ROOT / "site" / "pageviews-history.json").read_bytes()
    days = a.get("days") or []
    assert len(days) >= 5, len(days)
    dm = {d["date"]: d for d in days}
    # P49 fixed stale 12-21 (was views 1/15/9 -> final 11/23/10)
    assert dm["2026-12-21"]["views"] == 11 and dm["2026-12-21"]["pv"] == 23 and dm["2026-12-21"]["uv"] == 10, dm["2026-12-21"]
    assert dm["2026-12-22"]["views"] == 56 and dm["2026-12-22"]["pv"] == 31 and dm["2026-12-22"]["uv"] == 10
    assert dm["2026-12-20"]["pv"] == 80 and dm["2026-12-20"]["uv"] == 19 and "views" not in dm["2026-12-20"]
    assert dm["2026-12-19"]["pv"] == 6 and dm["2026-12-19"]["uv"] == 5 and "views" not in dm["2026-12-19"]
    assert "2026-12-23" in dm and dm["2026-12-23"].get("views", 0) >= 1
    # totals and integrity are derived from days (UV-history rows are not lost)
    assert a["totals"]["views"] == sum(int(d.get("views", 0) or 0) for d in days)
    assert a["totals"]["uv"] >= dm["2026-12-23"]["uv"]
    assert a["totals"]["pv"] == sum(int(d.get("pv", 0) or 0) for d in days)
    integ = (a.get("metrics") or {}).get("integrity") or {}
    assert integ.get("views_days_sum") == a["totals"]["views"]
    assert integ.get("pv_days_sum") == a["totals"]["pv"]
    assert a.get("updated_at", "") >= "2026-12-22T21:30:47Z", a.get("updated_at")
    assert len(a.get("snapshots") or []) >= 11


def test_p49_owner_daily_history_keeps_legacy_uv_days():
    s = _owner()
    src = OWNER.read_bytes()
    for rel in ["site/owner-b159195d.html", "docs/owner-b159195d.html"]:
        assert (ROOT / rel).read_bytes() == src, rel
    # new history merge: all archive days, views null for old days, legacy pv kept
    assert "function dailyHistory()" in s and "var days = dailyHistory();" in s
    assert 'legacy: Number(d.pv) || 0' in s
    assert "pv: hasV ? (Number(d.views) || 0) : null" in s
    # old-day rendering: — + legacy note; no fake ratio/delta/bar
    assert 'pb.textContent = hasV ? fmtNum(pv) : "—"' in s
    assert 'oldn.className = "oldnote"' in s and 'oldn.textContent = "旧会话 " + fmtNum(d.legacy)' in s
    assert 'tdr.textContent = (hasV && uv) ? (pv / uv).toFixed(1) + "×" : "—"' in s
    assert 'if (all[i].pv != null && all[i - 1].pv != null)' in s
    # old metrics remain untouched: KPI PV only new-metric days, UV all rows
    assert "pvRows.forEach(function(d){" in s and "rows.forEach(function(d){ sumUv += Number(d.uv) || 0; });" in s
    # i18n: legacy note translations and new note
    assert 'Старые сессии: ' in s and 'Legacy sessions: ' in s
    assert '更早日期没有页面打开数据：表中 PV 显示为 —，并列出旧会话数（旧口径）' in s
    assert 'Старые сессии' in s or 'У более ранних дат нет данных' in s
    # daily panel stays inside existing page order
    assert s.index('id="chartTitle"') < s.index('id="dailyPanel"') < s.index('id="geoTitle"')


def test_p49_ci_bootstraps_site_from_docs_and_refresh_constant():
    tc = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert "site" in tc and "docs" in tc and "copytree" in tc
    assert 'not (_ROOT / "site" / "index.html").exists()' in tc
    assert '(_ROOT / "docs" / "index.html").exists()' in tc
    # P49b：CI 预检中版本快照（活动数/覆盖率/账本日期）过期只 WARN，继续自动重建与归档；
    # 本地运行仍严格（不设 GITHUB_ACTIONS 时 raise）。
    assert "def _run_legacy_tests()" in tc and 'GITHUB_ACTIONS' in tc and 'CI WARN' in tc
    # workflow basline explanation (local workflow remains intact; remote workflow cannot be pushed)
    w = (ROOT / ".github" / "workflows" / "update.yml").read_text(encoding="utf-8")
    assert "准备回归基线" in w and "cp -a docs/. site/" in w
    # P31 archive test expects uv<=pv only for new metrics; old 12-19 (6/5) still valid.
    a = _j("docs/pageviews-history.json")
    for d in a["days"]:
        assert d["uv"] <= d["pv"] or d["pv"] == 0, d


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P49 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P49 FAIL {fn.__name__}: {e}")
    print(f"P49 统计历史修复测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
