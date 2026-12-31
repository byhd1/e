# -*- coding: utf-8 -*-
"""P53 · 2026-12-25 缺失活动补录（教堂礼拜 9 城/场 + 斯大林防线官邸）与提取/跨日修复。

用户 2026-12-25 00:24 截图反馈：`Минск. Главное!` 刚发的两条活动——
(1) 7 座明斯克天主教堂 12-25 圣诞礼拜时刻表（minsk_gl/21788）
(2) 12-25 11:00 «Линия Сталина» 严寒老人官邸（minsk_gl/21792）
网站都没有。根因：提取器把 «расписание» 一律当交通时刻表、且活动动词未覆盖
«откроется резиденция…»；另 Пинск/Витебск/Гомель 的 3 条同日礼拜日程被同类规则误杀。
P53 另外修了跨日 extras 过期仍计入（首屏 701 vs 列表 700）、同帖自动条目与人工条目重复。
"""
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SITE = ROOT / "site"
DOCS = ROOT / "docs"
EXTRA = ROOT / "src" / "extra_events.json"

P53_CHURCH_IDS = {
    "6b1cfd5f2ac35f69f352",  # Архикафедральный собор, пл. Свободы 9
    "d4a071b18cea0d478841",  # Костёл Пресвятой Троицы, пр. Независимости 44-А
    "5703e535d01754fe7305",  # Костёл Матери Божьей Будславской, Притыцкого 107а
    "9a2b95ae0dc77dbb442e",  # Храм Иоанна Крестителя, Плеханова 28к1
    "3b6a5e51333d5004a5bc",  # Костёл Божьего Тела, Герасименко 6/1
    "12105bece31f5c8ad2c7",  # Костёл Святого Духа, проезд Голодеда 15В
    "819aa1bfa0bae3f8832e",  # Костёл Святого Антония, Есенина 68
}
P53_REGION_IDS = {
    "d7348e2ace2216edfa3c",  # Витебск, костёлы 25.12 (vitebsk/18378)
    "c6e952e3e64a68b21f90",  # Гомель, костёлы 25.12 (gomel/18316)
}
P53_STALIN_ID = "24927674506f4f3c865b"
P53_IDS = P53_CHURCH_IDS | P53_REGION_IDS | {P53_STALIN_ID}
# P55（12-26）：12-25 单日礼拜/节庆过期退出当前池；跨年的斯大林防线官邸仍保留
P53_EXPIRED_P55 = P53_CHURCH_IDS | P53_REGION_IDS
P52_EXPIRED_P55 = {"5147884ae6abba3aa4ba", "30a5fcadf2e27b0dc307", "01c5ddaf30d8821a8feb",
                   "881c2d37e54b621d8bbf", "211e238bb5ae12d6dabb", "945bd19a50fceb720c02"}
# P53 之前去重发现的同一活动（Барановичи 25.12 10:00–12:00）被旧版新增脚本重复写入，已删除
REMOVED_DUP_ID = "18f283e0c7e33c45a04c"


def _j(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _events():
    h = (SITE / "index.html").read_text(encoding="utf-8")
    m = re.search(r'<script id="events-data" type="application/json">(.*?)</script>', h, re.S)
    assert m
    return json.loads(m.group(1)), h


def test_p53_extra_source_and_church_schedules():
    data = _j(EXTRA)
    # P58 追加布列斯特 12 条（3 类 × 4 天），共 37 条
    assert len(data) == 37, len(data)
    by = {e["id"]: e for e in data}
    assert P53_IDS <= set(by), sorted(P53_IDS - set(by))
    assert REMOVED_DUP_ID not in by
    churches = [by[i] for i in P53_CHURCH_IDS]
    for e in churches:
        assert e["date"] == "2026-12-25" and not e.get("end_date"), e["id"]
        assert e["city"] == "Минск" and e["time"], e["id"]
        assert e["category"] == "festival" and e["is_free"] == 1, e["id"]
        assert e["url"] == "https://t.me/minsk_gl/21788", e["id"]
        assert "Рождественские" in e["title"], e["title"]
        assert e["venue"] and e["address"] and e["description"], e["id"]
        # 描述同时保留 24 日 Пастерка 与 25 日时刻，时间行取 25 日首末
        assert "24 декабря" in e["description"] and "25 декабря" in e["description"], e["id"]
        times = re.findall(r"(?<!\d)(\d{2})[:.](\d{2})", e["description"])
        assert len(times) >= 3, (e["id"], e["description"][:80])
    expected = {
        "6b1cfd5f2ac35f69f352": ("площадь Свободы, 9", "10:00–18:30", "21:45", "11:30"),
        "d4a071b18cea0d478841": ("проспект Независимости, 44-А", "09:00–12:30", "21:00", "12:30"),
        "5703e535d01754fe7305": ("ул. Притыцкого, 107а", "10:00–12:00", "19:30", "12:00"),
        "9a2b95ae0dc77dbb442e": ("ул. Плеханова, 28к1", "08:00–12:00", "24:00", "12:00"),
        "3b6a5e51333d5004a5bc": ("ул. Герасименко, 6/1", "09:00–19:00", "21:30", "10:30"),
        "12105bece31f5c8ad2c7": ("проезд Голодеда, 15В", "10:00–12:00", "22:00", "12:00"),
        "819aa1bfa0bae3f8832e": ("ул. Есенина, 68", "09:00–18:00", "20:00", "18:00"),
    }
    for i, (addr, tm, pa24, extra_t) in expected.items():
        e = by[i]
        assert e["address"] == addr and e["time"] == tm, (i, e["address"], e["time"])
        assert pa24 in e["description"] and extra_t in e["description"], i
    # 每条同一帖拆成 7 场：Плеханова / Герасименко / Есенина 三处都有 12:00，id/venue 必须各自独立
    assert len({by[i]["venue"] for i in P53_CHURCH_IDS}) == 7

    st = by[P53_STALIN_ID]
    assert st["date"] == "2026-12-25" and st["end_date"] == "2027-01-03", st
    assert st["time"] == "10:00–17:00" and st["is_free"] == 0 and st["price"] == "15–25 BYN"
    assert st["url"] == "https://t.me/minsk_gl/21792" and "Линия Сталина" in st["venue"]
    d = st["description"]
    for frag in ("11:00", "Т-50", "10:00–17:00", "31 декабря — 10:00–14:00",
                 "1 января — 12:00–17:00", "25 BYN", "20 BYN", "15 BYN", "до 6 лет"):
        assert frag in d, frag
    assert st["posted_at"] == "2026-12-24T20:05:11+03:00"

    for i in P53_REGION_IDS:
        e = by[i]
        assert e["date"] == "2026-12-25" and e["is_free"] == 1 and e["city"] in ("Витебск", "Гомель"), i
    assert by["d7348e2ace2216edfa3c"]["url"] == "https://t.me/vitebsk/18378"
    assert by["c6e952e3e64a68b21f90"]["url"] == "https://t.me/gomel/18316"


def test_p53_extractor_fixes_positive_and_negative():
    src = (ROOT / "src" / "extract.py").read_text(encoding="utf-8")
    assert "P53" in src and "_religious_sched" in src and "not _religious_sched" in src
    assert r"богослуж\w*|пастерк\w*" in src
    assert r"откро\w*[^.]{0,80}резиденц\w*" in src
    from src import extract

    data = _j(EXTRA)
    by = {e["id"]: e for e in data}
    ok_ids = sorted(P53_CHURCH_IDS) + [P53_STALIN_ID]
    for i in ok_ids:
        e = by[i]
        ref = datetime.fromisoformat(e["posted_at"])
        ok, cat = extract.is_likely_event(e["title"] + "\n" + e["description"], ref)
        assert ok, (i, cat)

    # 不把泛化的 «откроется» / «расписание» 放行：商业开业与公交时刻表仍需拒绝
    ref = datetime.fromisoformat("2026-12-24T20:00:00+03:00")
    for t in (
        "Завтра откроется Fix Price на Немиге. 25 декабря в 10:00.",
        "25 декабря изменится расписание автобусов № 1 и № 2.",
    ):
        ok, _ = extract.is_likely_event(t, ref)
        assert not ok, t
    # 纯文本里没有 «резиденц» 的开放通知不能仅凭 «откроется» 变活动
    ok, _ = extract.is_likely_event("25 декабря в 12:00 откроется новый СПА-комплекс", ref)
    assert not ok


def test_p53_built_data_extras_expiry_dedupe_and_hero_counts():
    ev, html = _events()
    assert len(ev) == 725, len(ev)
    ids = {e["id"] for e in ev}
    assert P53_IDS - ids == P53_EXPIRED_P55, sorted(P53_IDS - ids)
    # P52 的跨年/1 月活动仍在；12-25 单日的 5 条 P52 活动已过期
    for keep in ("6dff84ab373f353fe7f9",
                 "29e39d0d401ca4d6f107", "7bf54b395515646fc1fd"):
        assert keep in ids, keep
    assert not (P52_EXPIRED_P55 & ids), P52_EXPIRED_P55 & ids
    for gone in ("5ed752a3ebd219f094ee", "f9e505a2a56e261a04ab", REMOVED_DUP_ID):
        assert gone not in ids, gone
    # P55 后 raw 698：26 免费 / 583 收费 / 73 未标注
    from collections import Counter
    fc = Counter(str(e.get("f")) for e in ev)
    assert fc == {"0": 570, "1": 40, "None": 115}, fc
    assert all(e["d"] >= "2026-12-24" for e in ev), min(e["d"] for e in ev)
    d25 = [e for e in ev if e["d"] == "2026-12-25"]
    # P63（12-31 数据）：按主日期 d=12-25 还剩 3 条（Бобруйск 1、Гродно 1、Минск 1；其中两条跨年长区间仍未来）
    assert len(d25) == 3 and sum(1 for e in d25 if e["c"] == "Минск") == 1, (len(d25),)
    # 同帖 7 场：URL 相同不互相吞；自动同帖条目（若提取器修好后重启）会被同帖替换为空
    u = Counter((e.get("u") or "").split("#")[0].rstrip("/") for e in ev)
    assert u.get("https://t.me/minsk_gl/21788", 0) == 0  # 7 场礼拜已随 12-25 过期
    assert u["https://t.me/minsk_gl/21792"] == 1
    for e in ev:
        if e["id"] in ids & P53_IDS:
            if e["id"] != P53_STALIN_ID:
                assert e["d"] == "2026-12-25"
            assert e.get("tl") and len(e["tl"]) == 75 and all(e["tl"].values()), e["id"]
    church0 = next((e for e in ev if e["id"] == "6b1cfd5f2ac35f69f352"), None)
    if church0 is not None:
        assert church0["tl"]["zh"] == "自由广场总主教座堂的圣诞礼拜"
        assert "クリスマス" in church0["tl"]["ja"]
        assert "Weihnachtsgottesdienste" in church0["tl"]["de"]
    st = next(e for e in ev if e["id"] == P53_STALIN_ID)
    assert "斯大林防线" in st["tl"]["zh"] and st["f"] == 0 and st["p"] == "15–25 BYN"
    # 首屏静态初值来自 build；JS 会用去重后的 700/700 覆盖（P35 syncHeroStats）
    assert "function syncHeroStats()" in html
    assert 'UPCOMING_TOTAL = EV.filter(function(e){ return e._future; }).length;' in html
    # 卡片由前端按 EV 逐个渲染（静态 HTML 不含 data-id），数据全量 698 已在 events-data 中
    assert len(json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>', html, re.S).group(1))) == 725


def test_p53_pipeline_wiring_and_build_log():
    p = (ROOT / "src" / "pipeline.py").read_text(encoding="utf-8")
    assert "P53" in p
    assert 'if (e.get("end_date") or e.get("date") or "") >= today_iso' in p
    assert '人工补充漏采活动：跳过 {_expired_extras} 条已过期（P53）' in p
    assert '_extra_urls = {(e.get("url") or "").split("#")[0].rstrip("/")' in p
    assert 'if (e.get("url") or "").split("#")[0].rstrip("/") not in _extra_urls' in p
    assert '人工补充条目的同帖自动活动已替换：{_dup_auto} 条（P53）' in p
    assert '_seen_ids = {e.get("id") for e in events if e.get("id")}' in p
    # PowerShell 重定向写出的日志是 UTF-16LE BOM
    log = (ROOT / "p53_audit" / "build_final3.log").read_bytes().decode("utf-16")
    assert "跳过 1 条已过期（P53）" in log and "人工补充漏采活动（P52）：20 条" in log
    assert "网站已生成" in log and "界面翻译：71 种语言" in log


def test_p53_docs_quality_audit_cost_and_archives_synced():
    for n in ("index.html", "data.json", "events.csv", "quality.json", "audit-review.json",
              "price-audit.json", "ops-costs.json", "pageviews-history.json",
              "llm-extractions.json"):
        assert (SITE / n).read_bytes() == (DOCS / n).read_bytes(), n
    q = _j(DOCS / "quality.json")
    assert q["events"] == 725
    assert {k: v["n"] for k, v in q["coverage"].items()} == {
        "time": 471, "price": 382, "venue": 701, "address": 611, "city": 725}
    assert q["sources"]["total"] == 38 and q["sources"]["healthy"] >= 37
    ar = _j(DOCS / "audit-review.json")
    assert ar["summary"]["events_now"] == 725 and ar["summary"]["pending"] == 0 and ar["summary"]["resolved"] == 39
    pa = _j(DOCS / "price-audit.json")
    assert pa["counts"]["events"] == 725 and pa["counts"]["audited_pre_filter"] == 731
    assert pa["counts"]["candidates"] == 48 and len(pa["cache"]) >= 82
    rows = list(csv.reader((DOCS / "events.csv").open(encoding="utf-8-sig")))
    assert len(rows) == 726, len(rows)  # header + 725
    oc = _j(DOCS / "ops-costs.json")
    bs = oc["budget_status"]
    assert bs["today"] == "2026-12-31"
    # P58：标题预热补齐 23 个标题×75 语（¥0.0884）后今日约 ¥0.1623；历史成本仍保留
    assert 0.15 <= bs["spent_today_cny"] <= 6.5, bs["spent_today_cny"]
    assert bs["spent_month_cny"] >= 11.8 and bs["warn"] is False
    d25 = next(d for d in oc["days"] if d["date"] == "2026-12-25")
    d24 = next(d for d in oc["days"] if d["date"] == "2026-12-24")
    assert d25["deepseek"]["calls"] >= 560 and d25["deepseek"]["total_tokens"] >= 1416878, d25["deepseek"]
    assert d25["total_cny"] >= 4.23 and d24["total_cny"] >= 1.11
    pv = _j(DOCS / "pageviews-history.json")
    # P63 同步最新自动归档（12-31T06:54:04Z）：13 天；累计只增不减
    assert pv["updated_at"].startswith("2026-12-31T") and len(pv["days"]) >= 13
    assert pv["totals"]["views"] >= 190 and pv["totals"]["pv"] >= 238 and pv["totals"]["uv"] >= 72


def test_p53_prewarm_artifacts_and_readme_mentions():
    # 75 语种标题预热（20 个标题×75 语种；只成功写入缓存 53637 tokens）
    assert (ROOT / "p53_audit" / "tools" / "prewarm_titles_p53.py").exists()
    assert (ROOT / "p53_audit" / "add_extras.py").exists()
    tr = _j(ROOT / "data" / "translations.json")
    assert len(tr) >= 74861, len(tr)
    u = _j(ROOT / "p53_audit" / "translate_usage.json").get("usage") or {}
    assert u.get("calls") == 75 and u.get("total_tokens") == 53637, u
    # P53 报告与 README 存在
    rep = (ROOT / "p53_audit" / "P53报告.md").read_text(encoding="utf-8")
    rd = (ROOT / "README.md").read_text(encoding="utf-8")
    for txt in ("P53", "702", "Рождественские", "12:00"):
        assert txt in rep, txt
    assert "P53" in rd


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(f"P53 PASS {fn.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"P53 FAIL {fn.__name__}: {e}")
    print(f"P53 圣诞活动补录测试通过：{len(tests) - failed}/{len(tests)} 组")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
