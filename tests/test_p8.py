# -*- coding: utf-8 -*-
"""P8 晚间体验测试：时间感知状态/排序/折叠、明日快捷 chip、回顶、详情完整日期。"""
from pathlib import Path
import gzip
import json
import re

ROOT = Path(__file__).resolve().parent.parent
TPL = (ROOT / "src" / "template.html").read_text(encoding="utf-8")
BUILD = (ROOT / "src" / "build_site.py").read_text(encoding="utf-8")
SITE = ROOT / "site" / "index.html"
NEW_KEYS = ["nowOngoing", "endedLabel", "endedToday", "multiDayGroup", "backToTop"]


def test_p8_static_contracts():
    assert TPL.count('<style id="p8">') == 1
    assert TPL.index('<style id="p8">') > TPL.index('<style id="p6">')
    for needle in [
        'id="toTop"', 'class="to-top"', 'data-when="', "when-badge", "is-past",
        'class="day-ended', "day-multi", "de-count", "eventTimeText",
        "MINSK_TODAY_ISO", "MINSK_NOW", "window.__p8Now", "_eventTimeRange", "_eventWhen", "_whenRank",
        'data-date="', "bindToTop", "tripReconcile",
    ]:
        assert needle in TPL, needle
    # 多日进行中与已结束分开折叠；排序含 ongoing/upcoming/ended 分支
    assert 'return "multiday"' in TPL and 'return "allday"' in TPL and 'return "ended"' in TPL
    assert 'collapseMulti' in TPL and 'collapseEnded' in TPL and 'multiDayGroup' in TPL
    # 明日快速 chip 使用已有 tomorrow 文案；回顶有新 key
    assert 'k:"tomorrow", label:t("tomorrow")' in TPL
    assert 'state.date === "tomorrow"' in TPL
    assert "backToTop" in TPL
    # 详情日期+星期
    assert 'fmtDate(e.d) + " · " + fmtWeekday(e.d)' in TPL
    # 既有 P6/P7 行为不丢
    for needle in ["tripReconcile", "tripEventLookup", "_tripUrlKey", "tripPickEventDay"]:
        assert needle in TPL, needle
    assert BUILD.count('"nowOngoing"') == 1 and BUILD.count('"backToTop"') == 1


def test_p8_built_i18n_and_budget():
    if not SITE.exists():
        return
    raw = SITE.read_bytes()
    h = raw.decode("utf-8")
    # P28：76 语种全量内嵌（原 2.10MB / 620KB → 6.00MB / 2.10MB；实测 raw 4.24MB / gzip 1.43MB）
    assert len(raw) < 6_000_000, f"index {len(raw)} B 超过 6.00MB"
    assert len(gzip.compress(raw, 9)) < 2_100_000, f"gzip {len(gzip.compress(raw, 9))} 超过 2.10MB"
    assert '<style id="p8">' in h and 'id="toTop"' in h
    m = re.search(r'<script id="ui-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    ui = json.loads(m.group(1))
    assert len(ui) == 71, len(ui)  # P28
    for lg, obj in ui.items():
        s = obj.get("strings", {})
        assert len(s) == 224, f"{lg} keys={len(s)}"
        for k in NEW_KEYS:
            assert s.get(k), f"{lg} 缺 {k}"
        if lg == "dv":
            assert not any(0x0400 <= ord(ch) <= 0x04FF for ch in "".join(s.values())), "dv UI 含西里尔"
    # 构建后仍含时间感知/回顶脚本
    assert "window.__p8Now" in h and "MINSK_TODAY_ISO" in h and "bindToTop" in h


def test_p8_time_rules_edge_cases():
    """静态检查关键边界：多日不按开始时刻判结束、无时间不判结束、缺省 2h、仅今天且明斯克同日。"""
    assert 'if(multi) return "multiday"' in TPL
    assert 'if(!r) return "allday"' in TPL
    assert 'var en = m2 ?' in TPL and ': st + 120;' in TPL
    assert 'TODAY_ISO === MINSK_TODAY_ISO' in TPL
    assert 'if(disp === TODAY_ISO) return "allday"' in TPL
    # 折叠只在「有可见的今日活动」时发生，避免把整天都藏进折叠
    assert 'multiItems.length > 0 && liveItems.length > 0' in TPL
    assert 'endedItems.length > 0 && (liveItems.length > 0 || (!collapseMulti && multiItems.length > 0))' in TPL
    # 排序：正在进行 → 即将开始 → 无时间 → 多日进行中 → 已结束
    assert 'w === "ongoing" ? 0 : (w === "upcoming" ? 1 : (w === "allday" ? 2 : (w === "multiday" ? 3 : 4)))' in TPL
    assert 'if(wa===4)' in TPL
    # 逐日折叠：非今天不改变原排序/不折叠
    assert 'if(timeToday){' in TPL


def test_p8_no_regression_structure():
    # 四个 P8 新 UI key 只用于展示，不改四标签、单文件、无外链样式/脚本契约
    for tab in ["tabEventsBtn", "tabNewBtn", "tabTripBtn", "tabInfoBtn"]:
        assert f'id="{tab}"' in TPL
    assert not re.search(r'<script[^>]+\bsrc\s*=', TPL, re.I)
    assert not re.search(r'<link[^>]+rel=["\']stylesheet', TPL, re.I)
    # 默认 upcoming 筛选不因“已结束”而丢卡：折叠把卡保留在 DOM
    assert 'endedItems.map(cardHTML).join("")' in TPL
    assert 'multiItems.map(cardHTML).join("")' in TPL


def test_p8_pseudo_event_cleanup():
    """P8 内容清洁：早安问候帖、公园装饰新闻从活动列表剔除；真实演出/讲座保留。"""
    pipe = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    for reason in ["规则：问候语/早安帖", "规则：景点/装饰新闻", "规则：体育赛果/赛后回顾"]:
        assert reason in pipe, reason
    if not SITE.exists():
        return
    h = SITE.read_text(encoding="utf-8")
    ev = json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    rej = json.loads(re.search(r'<script id="rejected-data" type="application/json">(.*?)</script>', h, re.S).group(1))
    urls = {e.get("u") for e in ev}
    assert "https://t.me/zlobin_21/151335" not in urls, "早安问候帖不应出现在活动列表"
    # P60/P61：该帖经新门复核为「Парк Мира 灯光音乐展演，12-18～01-20 每晚」的持续活动，
    # 不再是“公园装饰新闻”；保留为长周期活动（f75a…），旧规则样本改由 zlobin 早安帖守住。
    assert "https://t.me/brest_gl/18012" in urls, "经复核的 Парк Мира 灯光音乐展演应保留"
    rmap = {r.get("u"): r for r in rej}
    # 12/18 的样例在跨日后会随过去活动一起离开窗口/rejected 列表；仍在列表里时校验原因
    if "https://t.me/zlobin_21/151335" in rmap:
        assert rmap["https://t.me/zlobin_21/151335"].get("r") == "规则：问候语/早安帖"
    # P9 跨日后：真实演出/展览保留（M.@RT КОНТАКТ 多场在列）；12/18 的讲座若已过期则不再强制
    lecture = [e for e in ev if e.get("u", "").startswith("https://artmuseum.by/events-news/lektcyia")]
    # 日期滚出窗口时 lecture 自然为 0；若还有讲座则确保未被误删
    if lecture:
        assert all("лекц" in (e.get("t") or "").lower() or "лекц" in (e.get("u") or "").lower() for e in lecture)
    # P63（12-31）：P61 收口 + 跨日窗口后 M.@RT КОНТАКТ 的 12 月场已过期，仅剩 2027-03-27 一场；
    # 这里只要求真实演出仍有在列，不再要求"多场"。
    assert len([e for e in ev if "M.@RT КОНТАКТ" in (e.get("t") or "")]) >= 1


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P8 FAIL {fn.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print(f"P8 晚间体验静态/回归测试通过：{len(tests)} 组")


if __name__ == "__main__":
    main()
