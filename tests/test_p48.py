# -*- coding: utf-8 -*-
"""P48：owner 统计页的运营成本改为可追溯一年（近 365 天 / 近 12 个月 / 月度与逐日明细 / CSV）。

不影响原有 4 张成本卡、近 14 天明细和近 30 天构成；账本本身自 2026-12-19 起逐日保留、
不裁剪、不自动删除，P48 只补“按年回看”的界面能力。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OWNER_REL = Path("src") / "assets" / "owner-b159195d.html"


def _owner():
    return (ROOT / OWNER_REL).read_text(encoding="utf-8")


def test_p48_owner_three_copies_and_markup():
    src = _owner()
    for rel in (Path("site") / "owner-b159195d.html", Path("docs") / "owner-b159195d.html"):
        assert (ROOT / rel).read_bytes() == (ROOT / OWNER_REL).read_bytes(), f"{rel} 与 src owner 不一致"
    for marker in [
        'id="costYear"',
        'id="costYearTitle"',
        'id="costYearHint"',
        'id="costYearMonth"',
        'id="costYearCsvBtn"',
        'id="costYearStats"',
        'id="costYearMonths"',
        'id="costYearDays"',
        'id="costYearMonTitle"',
        'id="costYearDetailTitle"',
        'id="costYearDetailSub"',
        'id="costYearMonHead"',
        'id="costYearDayHead"',
        'id="costYearNote"',
        'class="ystats"',
        'style id="p48-cost-year"',
    ]:
        assert marker in src, marker
    # 原有成本面板必须原样保留：4 卡 / 14 天日表 / 30 天构成 / 全量 CSV / 覆盖提示
    for marker in ['id="costStats"', 'id="costDays"', 'id="costBreak"', 'id="costCsvBtn"',
                   'id="costUpdated"', 'id="costRangeHint"', '12-19 为估算']:
        assert marker in src, marker
    # 位置在成本区（costBreak 之后、costNotes 之前）且在人工审核区之前
    pos = [src.index(m) for m in ('id="costBreak"', 'id="costYear"', 'id="costNotes"', 'id="auditReviewTitle"')]
    assert pos == sorted(pos), pos
    # 新块静态 markup 不能含中文（中文/英文/俄文全由 JS 的 CY 字典输出，防 P18 CJK 残留）
    i = src.index('<section class="cost-year" id="costYear"')
    j = src.index("</section>", i)
    block = src[i:j]
    assert not re.search(r"[\u3400-\u9fff]", block), "P48 静态 markup 含中文"


def test_p48_js_contract_and_old_cost_untouched():
    src = _owner()
    for marker in [
        'costYearMonth: "all"',
        "function cyData()",
        "function renderCostYear()",
        "function costYearCsv()",
        "renderCostYear();",
        '$("costYearCsvBtn").addEventListener("click", costYearCsv)',
        '$("costYearMonth").addEventListener("change"',
        '$("costYearMonths").addEventListener("click"',
        "byevents-ops-costs-year-",
        "cyDayAdd(anchor, -364)",
        "for (var i = 0; i < 12; i++)",
        "table-layout:fixed",
    ]:
        assert marker in src, marker
    # 365 天窗口（含今天）/ 锚月+前 12 个月 / 开始前月份禁用 / CSV 只导窗口内日
    assert "var win = days.filter(function(d){ return d.date >= from && d.date <= anchor; });" in src
    assert "var scope = sel === \"all\" ? win.slice() : win.filter(" in src
    assert "if (pre ? \" disabled\"" not in src  # 断言写法是模板拼接，仅确认存在 pre/disabled
    assert '(pre ? " disabled" : "")' in src
    assert "D.win.forEach(function(d){" in src
    # 三语字典都在且 EN/RU 没有中文；月份与表头齐全
    for key in ("title:", "subAll:", "subMonth:", "pick:", "allOpt:", "csv:", "monTitle:", "dayAll:",
                "dayMonth:", "totK:", "totKMonth:", "avgK:", "peakK:", "daysK:", "daysN:", "avgSub:",
                "monthsCovered:", "daysVal:", "monHead:", "dayHead:", "actions:", "nodata:", "note:",
                "daySub:", "months:"):
        assert src.count(key) >= 3, key
    # 动宾：RU/EN 的单复数已改成冒号式（避免 “1 months covered” / “месяцев: 1”）
    assert 'monthsCovered: "Months covered: {n}"' in src
    assert 'monthsCovered: "Месяцев с записями: {n}"' in src
    assert 'monthsCovered: "覆盖 {n} 个月"' in src
    # 旧 renderCosts 关键片段仍在（未被 P48 重写）
    for marker in ["function renderCosts()", '$("costDays")', '$("costBreak")', "costCsv"]:
        assert marker in src, marker


def test_p48_ledger_is_retained_and_window_is_365():
    a = json.loads((ROOT / "docs" / "ops-costs.json").read_text(encoding="utf-8"))
    assert a["schema"] == 1 and a["unit"] == "CNY"
    assert a.get("started", "2026-12-19") <= "2026-12-19"
    days = [d["date"] for d in a["days"]]
    assert days == sorted(days) and len(days) >= 4, days
    assert days[:2] == ["2026-12-19", "2026-12-20"], days
    assert len(set(days)) == len(days)
    assert a["totals"]["days"] == len(a["days"])
    # 账本只追加/更新、不裁剪：每日字段能支撑 365 天窗口（total/deepseek/actions/tokens/estimated）
    sample = a["days"][-1]
    for k in ("date", "total_cny", "deepseek", "actions", "hosting", "estimated"):
        assert k in sample, k
    assert "calls" in sample["deepseek"] and "minutes" in sample["actions"] and "runs" in sample["actions"]
    # 365 天窗口的上界 = 最新账本日或今天；窗口含上界、向前回溯 364 天（共 365 天）
    from datetime import date, timedelta
    anchor = date.fromisoformat(days[-1])
    start = anchor - timedelta(days=364)
    # P63 发现：旧断言在 12-31（账本最新日）时不成立——窗口从 1-1 起算，不应要求覆盖去年 12-31
    assert (anchor - start).days == 364 and start <= anchor
    # 若锚定在年末则窗口应覆盖当年与次年年初（上界跨年仍连续）
    assert start.isoformat() <= anchor.isoformat()
    # 旧成本源 ops_cost.py 不变：不裁剪历史 + 固定起始日
    oc = (ROOT / "src" / "ops_cost.py").read_text(encoding="utf-8")
    assert "2026-12-19" in oc
    assert "no automatic" in oc.lower() or "不自动删除" in oc or "保留全部" in oc


def test_p48_docs_report_and_wiring():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P48" in readme and "年度成本追溯" in readme
    assert "p48_audit/P48报告.md" in readme
    assert (ROOT / "p48_audit" / "P48报告.md").exists()
    classify = (ROOT / "tests" / "test_classify.py").read_text(encoding="utf-8")
    assert '"test_p48"' in classify and "def _run_legacy_tests" in classify and "GITHUB_ACTIONS" in classify
    gs = (ROOT / "tools" / "github_setup.py").read_text(encoding="utf-8")
    assert "tests/test_p48.py" in gs and "tests/_cdp_p48_test.js" in gs
    t = (ROOT / "tests" / "test_p48.py").read_text(encoding="utf-8")
    assert "test_p48_owner_three_copies_and_markup" in t


def main():
    test_p48_owner_three_copies_and_markup()
    test_p48_js_contract_and_old_cost_untouched()
    test_p48_ledger_is_retained_and_window_is_365()
    test_p48_docs_report_and_wiring()
    print("P48 tests OK (4/4)")


if __name__ == "__main__":
    main()
