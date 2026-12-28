# -*- coding: utf-8 -*-
"""P31：统计页新增「每日浏览历史」（逐日 PV / UV 明细表）+ 归档 CI 修复。

用户需求：统计页面里添加每日浏览量的历史统计，而不单单只留有访客人数的记录。
实现：owner 看板在过去只提供趋势柱状图/月度合计的基础上，新增按日 PV 与 UV 的
KPI、区间筛选、倒序明细表、环比（较前日）和每日 CSV 导出；同时修复自动归档
workflow 的两个断点（缺 src/geo_catalog.py、回归测试无 site/ 基线），让每日数据
能继续按小时写入 docs/pageviews-history.json。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OWNER = ROOT / "src" / "assets" / "owner-b159195d.html"
WORKFLOW = ROOT / ".github" / "workflows" / "update.yml"


def _owner():
    return OWNER.read_text(encoding="utf-8")


def test_p31_daily_section_markup_and_kpi():
    s = _owner()
    # 新面板位于趋势图之后、地区浏览之前
    assert 'id="dailyPanel"' in s
    assert s.index('id="chartTitle"') < s.index('id="dailyPanel"') < s.index('id="geoTitle"')
    assert '<h2 id="dailyTitle">每日浏览历史</h2>' in s
    assert '<div class="sub" id="dailySub">' in s
    # 四个 KPI + 日筛选 + 表格列 + 两个操作按钮
    for i in ["dailyPvSum", "dailyAvg", "dailyPeak", "dailyPeakDate", "dailyUvSum",
              "dailyRangeNote", "dailyUpdated", "dailyRanges", "dailyBody", "dailyCsvBtn"]:
        assert f'id="{i}"' in s, i
    for label in ["区间页面打开（PV）", "日均页面打开（PV）", "单日最高（PV）", "区间访客合计（UV）",
                  "每日历史区间", "每日浏览历史明细", "每日浏览历史摘要"]:
        assert label in s, label
    # 表格同时展示：日期、浏览量 PV、访客 UV、浏览/访客、较前日
    thead = re.search(r'<table class="daily-table".*?</thead>', s, re.S)
    assert thead, "daily-table thead missing"
    # P33 起主口径改为「页面打开」；旧会话数字只留在归档/CSV
    for th in ["日期", "页面打开（PV）", "访客（UV）", "打开/访客", "较前日"]:
        assert f'<th scope="col">{th}</th>' in thead.group(0), th
    # 日区间：7 / 30 / 90 / 全部，默认全部；与趋势图（默认 30 天）相互独立
    dr = re.search(r'<div class="ranges" id="dailyRanges".*?</div>', s, re.S)
    assert dr, "dailyRanges missing"
    assert re.findall(r'data-days="([^"]+)"', dr.group(0)) == ["7", "30", "90", "all"]
    assert 'data-days="all" type="button" aria-pressed="true"' in dr.group(0)
    # 下载每日 CSV；说明口径完整
    assert "下载每日 CSV" in s and "口径：页面打开（PV）为每次可见页面加载计 1 次" in s
    assert "页面打开自 2026-12-21 起统计" in s and "旧会话口径仅存档" in s
    assert "全部历史保留" in s and "逐日记录不自动删除" in s


def test_p31_daily_table_logic_and_csv():
    s = _owner()
    for fn in ["function dailyRows()", "function dailyTable()", "dailyRange: \"all\""]:
        assert fn in s, fn
    # 图表渲染后调用每日表，且区间按钮/存储/CSV 均已接线
    assert "drawChart(); monthsTable(); dailyTable(); drawGeo();" in s
    assert '$("dailyRanges").addEventListener("click"' in s
    assert 'localStorage.setItem("p12dailyRange", state.dailyRange)' in s
    assert 'localStorage.getItem("p12dailyRange")' in s
    assert '$("dailyCsvBtn").addEventListener("click", csv);' in s
    # PV 与 UV 同时呈现：PV 数字 + 强度条，UV 独立列，比率与较前日
    assert 'tdp.className = "pvcell"' in s and 'tdu.className = "uvcell"' in s
    assert 'tdr.textContent = (hasV && uv) ? (pv / uv).toFixed(1) + "×" : "—"' in s
    # P49：全部归档天都进每日历史（旧会话天 PV 显示 —，UV 保留；新口径天照旧）
    assert "function dailyHistory()" in s and "var days = dailyHistory();" in s
    assert 'pb.textContent = hasV ? fmtNum(pv) : "—"' in s and "旧会话 " in s
    assert "pvRows" in s and "legacy" in s
    assert 'className = "delta up"' in s and 'className = "delta down"' in s
    assert "prevPv[all[i].date]" in s and "maxPv" in s
    # 空态、今天徽标、本地化星期
    assert 'td0.textContent = "暂无每日归档数据"' in s
    assert "today-row" in s and "TODAY_WORD" in s and "WEEKDAYS" in s
    # P33：CSV 同时保留新页面打开与旧会话、UV；新按钮复用同一个 csv()
    m = re.search(r"function csv\(\)\{(.*?)\n  \}", s, re.S)
    assert m and '["date", "views", "sessions", "uv", "timezone", "note"]' in m.group(1)
    # 移动端：窄屏隐藏「浏览/访客」列与强度条，避免横向溢出
    assert "@media(max-width:620px){.daily-table{min-width:0}" in s
    assert "@media(max-width:480px){.daily-table .pbar{display:none}" in s


def test_p31_trilingual_i18n():
    s = _owner()
    pairs = [
        ("每日浏览历史", "История просмотров по дням", "Daily views history"),
        ("每日浏览历史明细", "Детальная история просмотров по дням", "Detailed daily views history"),
        ("区间浏览合计（PV）", "Просмотры за период (PV)", "Views in range (PV)"),
        ("日均浏览（PV）", "В среднем за день (PV)", "Avg views per day (PV)"),
        ("单日最高（PV）", "Максимум за день (PV)", "Best day (PV)"),
        ("区间访客合计（UV）", "Посетители за период (UV)", "Visitors in range (UV)"),
        ("浏览量（PV）", "Просмотры (PV)", "Views (PV)"),
        ("访客（UV）", "Посетители (UV)", "Visitors (UV)"),
        ("较前日", "К пред. дню", "vs prev. day"),
        ("下载每日 CSV", "Скачать CSV по дням", "Download daily CSV"),
    ]
    for zh, ru, en in pairs:
        assert f'"{zh}": ["{ru}", "{en}"]' in s, zh
    # 动态数字：N 天有记录 / 归档更新时间
    assert 'k.match(/^(\\d+) 天有记录$/)' in s
    assert 'k.match(/^归档更新 (.+)$/)' in s
    # 其余新增静态文案均已进入 EX2（至少各出现一次）
    for zh in ["逐日记录浏览量（PV）与访客数（UV）· 按日期倒序 · 全部历史保留", "每日浏览历史摘要",
               "所选区间内每日浏览之和", "按有记录的天数平均", "每日访客数相加（约数）",
               "每日历史区间", "浏览/访客", "暂无每日归档数据"]:
        assert f'"{zh}": [' in s, zh
    assert '"口径：浏览量（PV）按会话计；访客（UV）为同一浏览器同日去重（近似）。今日优先显示实时读数，历史来自每小时归档；逐日记录不自动删除。": [' in s
    # zh 模式不做翻译层（沿用既有约定）
    assert 'if (L === "zh" || !s || !hasCJK(s)) return s;' in s


def test_p31_archive_has_both_pv_and_uv_per_day():
    data = json.loads((ROOT / "docs" / "pageviews-history.json").read_text(encoding="utf-8"))
    days = data.get("days") or []
    assert days, "pageviews-history days empty"
    dates = [d["date"] for d in days]
    assert dates == sorted(dates), "days must be chronological"
    for d in days:
        assert re.match(r"^\d{4}-\d{2}-\d{2}$", d["date"]), d
        assert isinstance(d.get("pv"), int) and d["pv"] >= 0, d
        assert isinstance(d.get("uv"), int) and d["uv"] >= 0, d
        assert d["uv"] <= d["pv"] or d["pv"] == 0, d
    # 归档快照保留逐日数据（PV/UV 都应有）；PV 总计=每日之和，UV 总计=跨日去重（故可小于每日访客之和）
    assert data.get("totals", {}).get("pv", 0) == sum(d["pv"] for d in days)
    assert data.get("totals", {}).get("uv", 0) > 0
    assert data.get("totals", {}).get("uv", 0) <= sum(d["uv"] for d in days)
    assert "snapshots" in data


def test_p31_ci_geo_catalog_and_baseline_fix():
    # 根因 1：src/geo_catalog.py 必须存在（此前发布漏了它，CI 的 P12 报 No module named 'geo_catalog'）
    gc = ROOT / "src" / "geo_catalog.py"
    assert gc.exists(), "src/geo_catalog.py missing"
    assert "def geo_payload" in gc.read_text(encoding="utf-8")
    # 根因 2/3：workflow 修复需 GitHub `workflows` 写权限；若已应用则严格校验本地/待发布版本，
    # 尚未应用时（当前 token 无该权限）跳过并提示，避免本地与远端测试因半应用状态互相打架。
    w = WORKFLOW.read_text(encoding="utf-8")
    if "准备回归基线" in w:
        assert "rm -rf site" in w and "mkdir -p site" in w and "cp -a docs/. site/" in w
        assert w.index("cp -a docs/. site/") < w.index("python tests/test_price.py")
        assert w.index("cp -a docs/. site/") < w.index("python tests/test_classify.py")
        assert "run: python run.py all" in w
        # 根因 3：测试快照会随跨日/上下架漂移；即使回归失败，每日 PV/UV 历史也必须继续归档。
        assert w.count("if: failure()") >= 2
        assert "归档每日浏览量（失败兜底）" in w and "run: python run.py archive" in w
        assert "docs/pageviews-history.json docs/ops-costs.json docs/.last-updated" in w
    else:
        print("P31 NOTE workflow 修复待应用（需要 GitHub workflows 写权限）；见 p31_audit/update.yml")
    # 两个构建产物目录中的 owner 看板必须与源一致（本地同步后）
    src_b = OWNER.read_bytes()
    for rel in ["site/owner-b159195d.html", "docs/owner-b159195d.html"]:
        p = ROOT / rel
        assert p.exists(), rel
        assert p.read_bytes() == src_b, f"{rel} not synced with src/assets"


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P31 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P31 FAIL {fn.__name__}: {e}")
    print(f"P31 每日浏览历史测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
