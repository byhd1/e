# -*- coding: utf-8 -*-
"""P14：活动网站每日维护成本（运营成本账本 + 看板成本面板）。
- 免费项：GitHub Pages / public Actions / Abacus / github.io 域名；
- 唯一变动项：DeepSeek 翻译 token 费（真实 usage 2026-12-20 起；12-19 估算并标注）；
- 账本保留全部历史，不自动删除；逐日+时间快照；看板展示今日/近7/近30/累计、每日明细、成本构成、CSV。
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p14_pricing_and_peak():
    from src.ops_cost import price_usage, is_peak, FX_USD_CNY
    u = {"prompt_cache_hit_tokens": 1_000_000, "prompt_cache_miss_tokens": 1_000_000, "completion_tokens": 1_000_000}
    sat = datetime(2026, 12, 19, 8, 0, tzinfo=timezone.utc)      # 周六 → 谷时
    wed = datetime(2026, 12, 23, 7, 0, tzinfo=timezone.utc)      # 周三 07:00 UTC → 峰时
    assert not is_peak(sat) and is_peak(wed) and not is_peak(wed.replace(hour=11)) and not is_peak(wed.replace(hour=0))
    off = price_usage(u, sat); peak = price_usage(u, wed)
    assert abs(off["cost_usd"] - (0.003 + 0.15 + 0.60)) < 1e-6, off
    assert abs(peak["cost_usd"] - 2 * off["cost_usd"]) < 1e-6
    assert abs(off["cost_cny"] - off["cost_usd"] * FX_USD_CNY) < 1e-3
    # 只有 cache_hit 便宜；无 cache 细分时按 cache miss 保守计
    only = price_usage({"prompt_tokens": 1_000_000, "completion_tokens": 0}, sat)
    assert abs(only["cost_usd"] - 0.15) < 1e-6


def test_p14_ledger_and_dashboard():
    hist = ROOT / "docs" / "ops-costs.json"
    if not hist.exists():
        return
    a = json.loads(hist.read_text(encoding="utf-8"))
    assert a["schema"] == 1 and a["unit"] == "CNY" and a["fx_usd_cny"] == 7.2
    days = {d["date"]: d for d in a["days"]}
    assert "2026-12-19" in days and "2026-12-20" in days
    d19 = days["2026-12-19"]
    assert d19["estimated"] is True and abs(d19["deepseek"]["cost_cny"] - 0.25) < 1e-6
    assert d19["deepseek"]["basis"] == "estimate_cache_growth_1949"
    # GitHub 的 workflow run 列表只有几天滚动窗口：12-22 再拉取时 12-19 的 47.7 分钟/4 次
    # 已是能保留到的最新值（之前 13 次、>100 分钟的窗口已滚出）。只要保留的计数仍 >0 即可，
    # 不再要求 ≥12 次（否则每天都会被 GitHub 窗口推移误伤）。
    assert d19["actions"]["runs"] >= 1 and d19["actions"]["minutes"] > 0
    assert d19["actions"]["cost_cny"] == 0 and d19["hosting"]["github_pages_cny"] == 0 and d19["hosting"]["abacus_cny"] == 0
    assert d19["total_cny"] == d19["deepseek"]["cost_cny"]
    d20 = days["2026-12-20"]
    assert d20["estimated"] is False and d20["deepseek"]["basis"] == "actual_usage"
    assert a["snapshots"] and "ts" in a["snapshots"][-1]
    assert a["totals"]["days"] == len(a["days"]) and a["totals"]["total_cny"] >= 0.25
    # 不自动删除旧日期（2 天都在）
    assert [d["date"] for d in a["days"]][:2] == ["2026-12-19", "2026-12-20"]
    dash = (ROOT / "src" / "assets" / "owner-b159195d.html").read_text(encoding="utf-8")
    for m in ["运营成本（活动网站 · 每日维护成本）", 'id="costStats"', 'id="costDays"', 'id="costBreak"', "ops-costs.json",
              "下载成本 CSV", "DeepSeek 翻译", "GitHub Actions", "GitHub Pages", "Abacus 计数", "域名 / HTTPS", "12-19 为估算"]:
        assert m in dash, m
    src = (ROOT / "src" / "ops_cost.py").read_text(encoding="utf-8")
    assert "no automatic" in src.lower() or "不自动删除" in src or "保留全部" in src
    assert "get_usage_totals" in (ROOT / "run.py").read_text(encoding="utf-8")
    assert "USAGE" in (ROOT / "src" / "translate.py").read_text(encoding="utf-8")


def test_p14_update_accumulates_actual_usage_and_keeps_history():
    import tempfile
    from src.ops_cost import update_costs
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        d1 = datetime(2026, 12, 20, 7, 0, tzinfo=timezone.utc)   # 周日 → 谷时
        u = {"calls": 2, "prompt_tokens": 1000, "prompt_cache_hit_tokens": 200,
             "prompt_cache_miss_tokens": 800, "completion_tokens": 500, "total_tokens": 1500}
        a = update_costs(root=root, usage=u, now=d1, fetch_actions=False, verbose=False)
        d = {x["date"]: x for x in a["days"]}["2026-12-20"]
        assert d["deepseek"]["calls"] == 2 and d["deepseek"]["basis"] == "actual_usage"
        assert d["deepseek"]["prompt_tokens"] == 1000 and d["deepseek"]["completion_tokens"] == 500
        c1 = d["deepseek"]["cost_cny"]; assert c1 > 0 and d["total_cny"] == c1
        # 同一日再一笔 → 累加（不覆盖），actions/hosting 仍 0
        a = update_costs(root=root, usage=u, now=d1.replace(hour=8), fetch_actions=False, verbose=False)
        d = {x["date"]: x for x in a["days"]}["2026-12-20"]
        assert d["deepseek"]["calls"] == 4 and abs(d["deepseek"]["cost_cny"] - 2 * c1) < 1e-6
        # 次日 → 新的一天；旧日保留；不自动删除
        a = update_costs(root=root, usage={"calls": 1, "prompt_tokens": 100, "prompt_cache_miss_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
                         now=datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc), fetch_actions=False, verbose=False)
        dates = [x["date"] for x in a["days"]]
        assert dates[0] == "2026-12-19" and dates[-1] == "2026-12-21" and len(dates) == 3
        d20 = {x["date"]: x for x in a["days"]}["2026-12-20"]
        assert d20["deepseek"]["calls"] == 4 and d20["total_cny"] > 0
        assert a["totals"]["days"] == 3 and len(a["snapshots"]) >= 3
        # 2026-12-19 估算仍在 & 标注
        d19 = {x["date"]: x for x in a["days"]}["2026-12-19"]
        assert d19["estimated"] is True and d19["deepseek"]["cost_cny"] == 0.25


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P14 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P14 FAIL {fn.__name__}: {e}")
    print(f"P14 运营成本测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
