"""P60：长周期循环活动折成“持续多日”区间卡的静态/数据测试。"""
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import extract  # noqa: E402


def _site_data():
    return json.loads((ROOT / "site/data.json").read_text(encoding="utf-8"))


def _base(u):
    return str(u or "").split("#")[0].rstrip("/")


def test_collapse_daily_series_contract():
    d0 = date(2026, 12, 26)
    daily = [{"date": (d0 + timedelta(days=i)).isoformat(), "time": "19:00"} for i in range(12)]
    out = extract._collapse_daily_series(daily)
    assert out == [{"date": "2026-12-26", "end_date": "2027-01-06", "time": "19:00", "all_day": False}], out
    # 连续不足 7 天不折叠（仍逐日）
    assert extract._collapse_daily_series(daily[:6]) is None
    # 稀疏（每周/周末）不折叠，避免把“每周六”误显示为连续区间
    weekly = [{"date": d, "time": None} for d in
              ("2026-12-19", "2026-12-26", "2027-01-02", "2027-01-09")]
    assert extract._collapse_daily_series(weekly) is None
    # 时间不统一的每日活动 → 区间无单一时刻，展示为全天/多日（时间在简介里）
    mixed = [dict(o, time=("12:00" if date.fromisoformat(o["date"]).weekday() >= 5 else "17:00"))
             for o in daily]
    m = extract._collapse_daily_series(mixed)
    assert m and m[0]["date"] == "2026-12-26" and m[0]["end_date"] == "2027-01-06" and m[0]["time"] is None


def test_build_event_synthetic_snow_show_is_range():
    from datetime import datetime
    ref = datetime.fromisoformat("2026-12-27T10:00:00+03:00")
    text = ("🎄 У Дворца спорта каждый вечер будут проходить концерты, а с 26 декабря "
            "минчан ждёт снежное шоу. Развлекательные программы будут проходить ежедневно "
            "с 19:00 до 22:00. С 26 декабря по 7 января — снежное шоу и интерактивная "
            "программа. Начинаться оно будет ежедневно в 19:00.")
    ev = extract.build_event(
        {"text": text, "url": "https://t.me/minsk_gl/21688", "title": "Снежное шоу у Дворца спорта"},
        {"id": "tg-minsk-gl", "type": "telegram", "city": "Минск"}, ref)
    assert ev["date"] == "2026-12-26" and ev["end_date"] == "2027-01-07", (ev["date"], ev["end_date"])
    assert ev["time"] == "19:00" and ev["url"] == "https://t.me/minsk_gl/21688#1"
    assert ev.get("occurrences") == []  # 单条区间，不再拆成每日行


def test_site_ranges_and_counts():
    ev = _site_data()
    assert len(ev) == 725, len(ev)
    by = {}
    for e in ev:
        by.setdefault(_base(e.get("u")), []).append(e)
    # 连续 ≥7 天的每日活动都折成一条区间（sd..d），不是每天一张卡
    for base, first, last, tm in [
        # 长周期（P60 后统一按“全天/多日”展示；具体时刻仍在简介/原文；区间行 tm 为空）
        ("https://t.me/minsk_gl/21688", "2026-12-26", "2027-01-07", ""),
        ("https://t.me/minsk_gl/21411", "2026-12-22", "2027-01-07", ""),
        ("https://t.me/minsk_gl/21493", "2026-12-19", "2027-01-17", ""),
        ("https://t.me/minsk_gl/21839", "2026-12-26", "2027-01-04", ""),
        ("https://t.me/minsk_gl/21807", "2026-12-25", "2027-01-04", ""),
        ("https://t.me/brest_gl/18012", "2026-12-18", "2027-01-20", ""),
    ]:
        rows = [e for e in by.get(base, []) if e.get("sd")]
        assert len(rows) == 1, (base, len(rows))
        e = rows[0]
        assert (e.get("sd"), e.get("d"), e.get("e"), e.get("tm") or "") == (first, last, last, tm), (base, e.get("sd"), e.get("d"), e.get("e"), e.get("tm"))
    # 21807：P61 归一为 12-25..01-04 区间 + 01-01/02/03/07 四个单日
    remain = sorted(e["d"] for e in by["https://t.me/minsk_gl/21807"] if not e.get("sd"))
    assert remain == ["2027-01-01", "2027-01-02", "2027-01-03", "2027-01-07"], remain
    assert all(e["tm"] == "18:00–19:30" for e in by["https://t.me/minsk_gl/21807"] if not e.get("sd"))
    # 稀疏/短周期仍逐日；随时间推进，12-28 的场次已过期。
    # P61：Гомель 18146 的原始文本还写了「каждую пятницу, субботу и воскресенье」，
    # 确定性循环补全后现存 9 个未来场次；Могилёв 18328 仍 3。
    assert len(by["https://t.me/gomel/18146"]) == 9
    # P63（12-31）：Могилёв 18328 的 12-30 场次已过期，当前池中 0 条
    assert len(by.get("https://t.me/mogilev/18328", [])) == 0
    # 多活动汇总帖、重复场地仍不误扩
    assert len(by.get("https://t.me/brest_gl/17467", [])) <= 2
    # 免费/收费/未标注
    from collections import Counter
    c = Counter(str(e.get("f")) for e in ev)
    assert (c.get("1", 0), c.get("0", 0), c.get("None", 0)) == (40, 570, 115), c


def test_site_and_docs_sync_and_quality():
    for rel in ["index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
                "price-audit.json", "ops-costs.json", "pageviews-history.json", "owner-b159195d.html",
                "audit-overrides.json"]:
        assert (ROOT / "site" / rel).read_bytes() == (ROOT / "docs" / rel).read_bytes(), rel
    q = json.loads((ROOT / "docs/quality.json").read_text(encoding="utf-8"))
    assert q["events"] == 725, q["events"]
    cov = q["coverage"]
    assert cov["time"]["n"] == 471 and cov["price"]["n"] == 382 and cov["venue"]["n"] == 701 and cov["address"]["n"] == 611, (cov["time"], cov["price"], cov["venue"], cov["address"])
    assert cov["city"]["n"] == 725, cov["city"]
    # 来源自查：mdrama 备用站仍失败，其余 37 源在线
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] == 37, q["sources"]
    ar = json.loads((ROOT / "docs/audit-review.json").read_text(encoding="utf-8"))
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0
    pa = json.loads((ROOT / "docs/price-audit.json").read_text(encoding="utf-8"))
    assert pa["counts"]["events"] == 725 and pa["counts"]["audited_pre_filter"] == 731
    assert pa["counts"]["candidates"] == 48


def test_schema_migration_and_code_wiring():
    code = (ROOT / "src/extract.py").read_text(encoding="utf-8")
    assert "def _collapse_daily_series" in code
    assert "_collapse_daily_series(" in code.split("def _expand_occurrences")[1]
    # 单条区间会覆盖 build_event 顶层主日期，_split_variants 不再拆
    assert '_collapse_long = occl[0]' in code or "len(_occs) == 1" in code or "collapsed" in code
    db = ROOT / "data/events.db"
    if not db.exists():
        print("  (skip: data/events.db 不存在)")
        return
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT url, date, end_date, time FROM events").fetchall()
    con.close()
    by = {}
    for r in rows:
        by.setdefault(_base(r["url"]), []).append((r["date"], r["end_date"], r["time"]))
    assert by.get("https://t.me/minsk_gl/21688") == [("2026-12-26", "2027-01-07", None)]
    assert by.get("https://t.me/minsk_gl/21411") == [("2026-12-22", "2027-01-07", None)]
    assert by.get("https://t.me/minsk_gl/21493") == [("2026-12-19", "2027-01-17", None)]
    assert by.get("https://t.me/minsk_gl/21839") == [("2026-12-26", "2027-01-04", None)]
    assert by.get("https://t.me/brest_gl/18012") == [("2026-12-18", "2027-01-20", None)]
    assert by.get("https://t.me/minsk_gl/21807") and len(by["https://t.me/minsk_gl/21807"]) == 6  # P64（12-31 晚重抽）：DB 多 1 条同范围 #2，build 仍合并为 EV 5
    # P61 循环补全后 18146 共 10 行（1 条 12-27 历史 + 9 条未来）
    assert len(by.get("https://t.me/gomel/18146", [])) == 10
    assert len(by.get("https://t.me/mogilev/18328", [])) == 4
    rep = json.loads((ROOT / "p60_audit/migrate_report.json").read_text(encoding="utf-8"))
    assert len(rep["done"]) == 6 and len(rep["skipped"]) >= 2


def test_readme_and_report_p60():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "### P60" in readme
    assert "P60" in readme and "持续多日" in readme
    assert "698" in readme
    assert (ROOT / "p60_audit/P60报告.md").exists()
    assert "P60" in (ROOT / "p60_audit/P60报告.md").read_text(encoding="utf-8")


def main():
    fns = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    ok = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
            ok += 1
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {fn.__name__}: {e}")
            raise
    print(f"P60 长周期区间测试：{ok}/{len(fns)} 通过")


if __name__ == "__main__":
    main()
