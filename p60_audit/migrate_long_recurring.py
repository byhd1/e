# -*- coding: utf-8 -*-
"""P60：把 P59 回填的“连续每日长活动”从逐日行压成一条区间行（多日卡）。

只处理同时满足以下条件的帖：
- 该源帖有 P59 回填行（url 带 #p59-）；
- 用新的 extract.build_event（P60 折叠）能得到 end_date 且跨度 >= 7 天；
- 区间外（> end_date）仍有离散场次的行保留（如 21807 的 1 月 7 日）。
"""
import json
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

from src import extract, util

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "events.db"
BAK = Path(__file__).resolve().parent / "events_before_migrate.db"
CFG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
SRCS = {s["id"]: s for s in CFG["sources"]}


def main():
    if not BAK.exists():
        shutil.copy2(DB, BAK)
        print("backup ->", BAK)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    bases = {}
    for r in con.execute("SELECT * FROM events WHERE url LIKE '%#p59-%'"):
        b = r["url"].split("#")[0].rstrip("/")
        bases.setdefault(b, []).append(dict(r))
    done = []
    skipped = []
    for b, back_rows in sorted(bases.items()):
        rows = [dict(x) for x in con.execute(
            "SELECT * FROM events WHERE url LIKE ? ORDER BY date", (b + "%",)).fetchall()]
        rows = [x for x in rows if (x["url"] or "").split("#")[0].rstrip("/") == b]
        base = sorted(back_rows, key=lambda x: x["date"])[0]
        src = SRCS.get((base.get("sources") or "").split(",")[0]) or None
        if src is None:
            for sid, s in SRCS.items():
                if s.get("type") == "telegram" and (s.get("url") or "").rstrip("/").endswith(b.rsplit("/", 1)[-1]):
                    # 不可靠，跳过
                    pass
        if src is None:
            # 从 sources 字段推断来源（tg-minsk-gl / tg-brest-gl 等）
            sid = (base.get("sources") or "").split(",")[0]
            src = SRCS.get(sid) or {"id": sid, "type": "telegram", "city": base.get("city"),
                                    "name": base.get("source_name"), "default_category": None}
        ref = datetime.fromisoformat(base["posted_at"]) if base.get("posted_at") else util.now_minsk()
        raw = {"kind": "raw", "title": "", "text": base.get("description") or "",
               "url": b, "posted_at": base.get("posted_at"), "city": base.get("city") or src.get("city")}
        try:
            ev = extract.build_event(raw, src, ref, skip_gate=True, title_override=base.get("title"))
        except Exception as e:  # noqa: BLE001
            skipped.append((b, f"build error {e}"))
            continue
        if not ev or not ev.get("end_date"):
            skipped.append((b, "not collapsed"))
            continue
        from datetime import date as _date
        span = (_date.fromisoformat(ev["end_date"]) - _date.fromisoformat(ev["date"])).days
        if span < 7:
            skipped.append((b, f"span {span}"))
            continue
        # 保留区间结束日之后的离散行（如 21807 的 2027-01-07）
        keep_after = [x for x in rows if x["date"] > ev["end_date"]]
        drop = [x for x in rows if x["date"] <= ev["end_date"]]
        sources = sorted({s.strip() for x in rows for s in (x.get("sources") or "").split(",") if s.strip()})
        first_seen = min([x["first_seen"] for x in rows if x.get("first_seen")] or [util.iso_now()])
        src_vals = list(src.values()) if isinstance(src, dict) else []
        eid = util.sha1(util.norm_key(base["title"])[:70], ev["date"], ev.get("time") or "",
                        util.norm_key(base.get("city") or base.get("venue") or "")[:40])[:20]
        con.execute("DELETE FROM events WHERE url LIKE ?", (b + "%",))
        # 只删区间内行；区间后单行补回
        for x in keep_after:
            con.execute("INSERT INTO events(id,title,description,category,city,venue,address,date,start_date,end_date,time,price,is_free,url,sources,source_name,posted_at,first_seen,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (x["id"], x["title"], x.get("description"), x.get("category"), x.get("city"), x.get("venue"),
                         x.get("address"), x["date"], x.get("start_date"), x.get("end_date"), x.get("time"),
                         x.get("price"), x.get("is_free"), x.get("url"), x.get("sources"), x.get("source_name"),
                         x.get("posted_at"), x.get("first_seen"), x.get("last_seen")))
        con.execute("INSERT INTO events(id,title,description,category,city,venue,address,date,start_date,end_date,time,price,is_free,url,sources,source_name,posted_at,first_seen,last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (eid, ev["title"], ev.get("description"), ev.get("category"), ev.get("city"), ev.get("venue"),
                     ev.get("address"), ev["date"], None, ev["end_date"], ev.get("time"), ev.get("price"), ev.get("is_free"),
                     ev.get("url"), ",".join(sources), base.get("source_name"), base.get("posted_at"), first_seen, util.iso_now()))
        done.append({"base": b, "title": ev["title"], "date": ev["date"], "end_date": ev["end_date"],
                     "time": ev.get("time"), "deleted": len(drop), "kept_after": [x["date"] for x in keep_after],
                     "id": eid, "url": ev.get("url")})
    con.commit()
    total = con.execute("SELECT COUNT(*) c FROM events").fetchone()["c"]
    con.close()
    out = {"done": done, "skipped": skipped, "total_events": total}
    Path(__file__).with_name("migrate_report.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
