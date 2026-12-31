# -*- coding: utf-8 -*-
"""P22：标准档全量审核（630 活动，DeepSeek Flash）+ 高置信修正应用。
- docs/llm-audit.json：630/630 审核、75 条 findings、63 次调用、¥0.1945；
- src/audit_overrides.json：36 条活动的筛选后字段修正（build 最终展示前应用）；
- 低置信/重复/疑似非活动保留人工复核，不自动改/删。
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_p22_audit_ledger_and_budget():
    a = json.loads((ROOT / "docs" / "llm-audit.json").read_text(encoding="utf-8"))
    assert a["schema"] == 1 and a["total_audited"] == 630 and a["total_events"] == 630
    assert len(a["findings"]) == 75, len(a["findings"])
    assert len(a["cache"]) >= 630
    d = [x for x in a["days"] if x["date"] == "2026-12-20"][0]
    assert d["calls"] == 63 and d["events"] == 630 and d["total_tokens"] == 180648
    assert abs(d["cost_cny"] - 0.1945) < 0.001, d["cost_cny"]
    assert all(f.get("evidence") and f.get("suggested") and 0 <= f.get("confidence", -1) <= 1 for f in a["findings"])
    # 总成本已合并进今日账本（extraction 22 次 + audit 63 次 + 新标题翻译 42 次 + P28 翻译预热/探测 942 次）
    oc = json.loads((ROOT / "docs" / "ops-costs.json").read_text(encoding="utf-8"))
    d20 = [x for x in oc["days"] if x["date"] == "2026-12-20"][0]
    assert d20["deepseek"]["calls"] >= 1101 and d20["deepseek"]["total_tokens"] >= 1553945
    assert 3.80 <= d20["deepseek"]["cost_cny"] <= 4.50, d20["deepseek"]["cost_cny"]
    bs = oc["budget_status"]
    assert bs["spent_today_cny"] <= oc["budget"]["daily_cny"] and bs["optional_llm_allowed"] is True
    assert oc["budget"]["daily_cny"] == 10.0 and oc["budget"]["monthly_cny"] == 300.0


def test_p22_overrides_and_built_site():
    from src.event_overrides import AUDIT_OVERRIDES, apply_overrides
    assert len(AUDIT_OVERRIDES) == 36, len(AUDIT_OVERRIDES)
    assert apply_overrides([{"id": "52f853e465ebf2883a1d", "x": 1}]) == 1
    assert apply_overrides([{"id": "none"}]) == 0
    h = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    assert len(ev) == 725  # P53
    by = {e["id"]: e for e in ev}
    # 关键修正示例（P61 后 12-21 场次会随日期滚动过期；在场时仍校验）
    if "52f853e465ebf2883a1d" in by:
        x = by["52f853e465ebf2883a1d"]
        assert x["t"] == "В Художественном музее покажут новогодние игрушки и открытки из прошлого века"
        assert not x["f"] and x["p"] == ""           # 仅开幕日条件免费 → 不标全局免费（P22 审核）
    # P34：f613…、3d3c…、9162… 已随 12-21 跨日/合并移出列表；P53 后 698
    if "974a45fde275b29cf64f" in by:  # P52：2026-12-22 开幕场已过期
        assert by["974a45fde275b29cf64f"]["f"] == 1 and by["974a45fde275b29cf64f"]["pn"]
    for gone in ("f613ccc9bdf486c2cf04", "3d3cd7eebf46fb374018", "916254e419a0c4099660"):
        assert gone not in by, gone
    x = by["33acedc96401b9f0fb24"]
    assert x["t"] == "Гарри Поттер в Доме Кино" and x["sd"] == "2026-11-19" and x["e"] == "2027-01-13" and x["p"] == "от 10 до 15 BYN"
    if "f91c88148c3039939adb" in by:  # P60：该样例已随跨日/新数据移出，若在场仍校验
        assert by["f91c88148c3039939adb"]["v"] == "сквер «Манифест»"
    assert by["607456b48246d04990c7"]["cat"] == "theater"
    # P53：cbe41f…（12-24）已随跨日重建过期；若仍在池中才校验旧样例
    if "cbe41f6ee81fa3cb067c" in by:
        assert by["cbe41f6ee81fa3cb067c"]["cat"] == "concert"
    assert by["b36b21f0f289fe5d2432"]["cat"] == "standup"
    # P62：远端自动更新新增的 ticketpro 长周期「Стас Михайлов」(b3c3…) 会先吸收同巡演中间场次；
    # 若 32f4 仍在池中仍校验 audit override 的 concert。至少应有同巡演卡片。
    assert any(e.get("t") == "Стас Михайлов" for e in ev)
    if "32f4366b3d0951dd602e" in by:
        assert by["32f4366b3d0951dd602e"]["cat"] == "concert"
    if "9d3788d2351e8491cf82" in by:
        assert by["9d3788d2351e8491cf82"]["cat"] == "show"
    if "880ea79dce53a70e8c1d" in by:
        assert by["880ea79dce53a70e8c1d"]["cat"] == "show"
    # P63：f2a7ab… 已随跨日移出活动池；3338908… 仍在时校验 17:30
    if "f2a7ab964e8bf9ca6fda" in by:
        assert by["f2a7ab964e8bf9ca6fda"]["tm"] == "17:30"
    assert by["3338908c7d847ae282d4"]["tm"] == "17:30"
    # P54：f3114（official_orsha/35729，圣诞树市集售卖）被 LLM 门控判为非活动移除；若仍在池中才校验旧样例
    if "f3114fd6fb1c211ac5e9" in by:
        assert "Ежедневно 08:00–20:00" in by["f3114fd6fb1c211ac5e9"]["oh"]
    if "573b869f9a8c3f865b59" in by:  # P52：该场已随跨日移出
        assert "Ежедневно 12:00–22:00" in by["573b869f9a8c3f865b59"]["oh"]
    if "17fd866d81e709e6e8b6" in by:
        assert by["17fd866d81e709e6e8b6"]["sd"] == "2026-12-19" and by["17fd866d81e709e6e8b6"]["e"] == "2027-01-18"
    assert by["5a1645761fdaeae37e34"]["sd"] == "2026-12-11" and by["5a1645761fdaeae37e34"]["e"] == "2027-01-20"
    # P38/P52：bc84… 与 8c50… 均已随跨日移出当前池
    assert "bc84cb61dc02f97a1ecf" not in by and "8c504149b397b0a3f207" not in by
    assert by["2a8ee5bb9267e7134bd0"]["v"] == "Минскконцерт, большой зал"
    assert "19b131d3b53b6142befb" not in by  # P52：已随跨日移出
    # P21 人工核实活动保持
    p21 = by["62ca52b139063891c48a"]
    assert p21["sd"] == "2026-12-17" and p21["d"] == "2027-01-31" and "周二至周五 12:00–19:00" in p21["ohi"]["zh"]
    # 构建钩子在最终展示前应用覆盖
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "展示覆盖（P21/P22 核实字段）" in pipe
    eo = (ROOT / "src" / "event_overrides.py").read_text(encoding="utf-8")
    assert "audit_overrides.json" in eo and "AUDIT_OVERRIDES" in eo


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn(); print(f"P22 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1; print(f"P22 FAIL {fn.__name__}: {e}")
    print(f"P22 全量审核+修正测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
