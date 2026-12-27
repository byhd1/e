"""P59：用修好的重复日程解析回填 DB 中已抓取但只落了起止端点的活动。

安全边界：
- 只补“真正缺失”的日期（existing date 不删、不改）；
- protected URLs（P53 手补、P56 绿港、P58 Brest 等）不动；
- 多事件汇总帖（17467）与已由 21411 覆盖的同场地重复帖（21746）不展开；
- 仅补 date >= 今天 的场次；已过日期不回填。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "data/events.db"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", default=str(ROOT / "p59_audit/backfill_report.json"))
    args = ap.parse_args()

    sys.path.insert(0, str(ROOT))
    from src import dates, util, store as store_mod  # noqa: E402
    from src.collector.core import protected_urls, _base_url  # noqa: E402

    cfg = json.loads((ROOT / "config/config.json").read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in cfg.get("sources", [])}
    helpers = {"tg-minsk-gl", "tg-gomel", "tg-brest-gl", "tg-mogilev", "tg-minsk-gl"}
    today = util.now_minsk().date().isoformat()
    # 手工维护的例外（见模块 docstring）
    skip = {
        "https://t.me/brest_gl/17467": "多事件汇总帖（fair/rink 多段日程，非单一重复活动）",
        "https://t.me/minsk_gl/21746": "与 21411 同一 Динамио 免费冰场重复帖，避免同场地重复卡片",
    }
    prot = protected_urls()

    st = store_mod.Store(args.db)
    rows = st.conn.execute("SELECT * FROM events ORDER BY url, date, time").fetchall()
    groups = {}
    for r in rows:
        groups.setdefault(_base_url(r["url"]), []).append(dict(r))

    planned = []
    skipped = []
    added_ids = []
    for base, rs in sorted(groups.items()):
        rep = rs[0]
        try:
            ref = datetime.fromisoformat(rep["posted_at"])
        except Exception:
            ref = util.now_minsk()
        rec = dates.recurring_occurrences(
            rep.get("description") or "", ref,
            {"date": rep["date"], "end_date": rep.get("end_date"), "time": rep.get("time")},
            rep.get("time"), rep.get("category"))
        if len(rec) < 2:
            continue
        want = sorted({o["date"]: o for o in rec if o["date"] >= today}.items())
        have = {r["date"] for r in rs}
        missing = [(d, o) for d, o in want if d not in have]
        if not missing:
            continue
        if base in prot:
            skipped.append({"url": base, "reason": "protected (手工 extras)", "missing": [d for d, _ in missing]})
            continue
        if base in skip:
            skipped.append({"url": base, "reason": skip[base], "missing": [d for d, _ in missing]})
            continue
        # 用有排期的最早行作为模板；保留标题/描述/类别/价格/地址等。
        planned.append((base, rep, rs, missing))

    print(f"today={today} groups={len(groups)} events={len(rows)} "
          f"plan_groups={len(planned)} plan_add={sum(len(x[3]) for x in planned)}")
    for base, rep, rs, missing in planned:
        print(f"  {base}: have={len(rs)} add={len(missing)} "
              f"first={missing[0][0]} last={missing[-1][0]} "
              f"time={missing[0][1]['time']} title={rep['title'][:54]}")
    for s in skipped:
        print(f"  SKIP {s['url']} {s['reason']} n={len(s['missing'])}")

    if args.dry_run:
        Path(args.report).write_text(json.dumps({
            "today": today, "events_before": len(rows),
            "planned": [{"url": b, "add": [d for d, _ in m], "title": r["title"]}
                        for b, r, rs, m in planned],
            "skipped": skipped, "added": 0,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0

    # 备份 DB
    bak = ROOT / "p59_audit" / "backup" / ("events_before_backfill_%s.db" % datetime.now().strftime("%H%M%S"))
    bak.parent.mkdir(parents=True, exist_ok=True)
    st.close()
    shutil.copy2(args.db, bak)
    st = store_mod.Store(args.db)

    for base, rep, rs, missing in planned:
        sid = (rep.get("sources") or "").split(",")[0].strip() or "unknown"
        src = sources.get(sid) or {"id": sid, "name": rep.get("source_name") or sid, "type": "telegram"}
        for i, (d, occ) in enumerate(missing):
            ev = {
                "title": rep["title"], "description": rep.get("description"),
                "category": rep.get("category"), "city": rep.get("city"),
                "venue": rep.get("venue"), "address": rep.get("address"),
                "date": d, "start_date": None, "end_date": None,
                "time": occ.get("time"), "price": rep.get("price"),
                "is_free": rep.get("is_free"),
                # 同帖不同日，_find_url_dup 以 base 开头但按 date 区分；用唯一后缀避免重复。
                "url": "%s#p59-%s" % (base, d.replace("-", "")),
                "posted_at": rep.get("posted_at"),
            }
            eid, created = st.upsert_event(ev, src)
            if created:
                added_ids.append({"id": eid, "url": ev["url"], "date": d, "time": ev["time"],
                                  "title": ev["title"]})
    st.conn.commit()
    st.close()
    print(f"inserted={len(added_ids)}")
    Path(args.report).write_text(json.dumps({
        "today": today, "events_before": len(rows), "events_after_added": len(added_ids),
        "backup": str(bak), "planned": [{"url": b, "add": [d for d, _ in m], "title": r["title"]}
                                        for b, r, rs, m in planned],
        "skipped": skipped, "added": added_ids,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
