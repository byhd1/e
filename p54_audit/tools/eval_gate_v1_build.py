# -*- coding: utf-8 -*-
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src import collector, extract, util
from src.collector import core
from datetime import datetime

cfg = util.load_json(util.CONFIG_DIR / "config.json")
sources = cfg["sources"]
srcmap = {s["id"]: s for s in sources}
raws = {(r["source_id"], r["external_id"]): r for r in json.load(open("p54_audit/raw_survey.json", encoding="utf-8"))}
g = json.load(open("p54_audit/gate_v1_survey.json", encoding="utf-8"))
now = util.now_minsk(); today = now.date().isoformat()
out = []
for row in g["rows"]:
    if not row["is_event"]: continue
    raw = raws[(row["source"], row["id"])]; src = srcmap[raw["source_id"]]
    dec = {k: row[k] for k in ("is_event", "category", "title", "date", "time", "city", "confidence", "reason")}
    dec.update(llm_used=1, fallback=False, manual_protect=0)
    ref = datetime.fromisoformat(raw["posted_at_utc"].replace("Z", "+00:00"))
    try:
        ev = core._build_event(raw, src, ref, dec)
    except Exception as e:
        print("ERR", row["id"], repr(e)); continue
    if not ev:
        print("NOEV", row["id"]); continue
    variants, expanded, multi = core._split_variants(ev)
    keep = [v for v in variants if (v.get("end_date") or v.get("date") or "") >= today]
    out.append(dict(id=row["id"], source=row["source"], old=row["old_ok"], dec_date=row["date"], dec_time=row["time"], dec_city=row["city"], title=ev.get("title"), cat=ev.get("category"), city=ev.get("city"), date=ev.get("date"), end=ev.get("end_date"), occ=len(ev.get("occurrences") or []), variants=len(variants), keep=len(keep), kept=[(k.get("date"), k.get("time"), k.get("end_date")) for k in keep[:4]], expanded=expanded, multi=multi))
json.dump(out, open("p54_audit/gate_v1_build_eval.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("accepted", len(out), "total keep", sum(x["keep"] for x in out), "kept_any", sum(1 for x in out if x["keep"]))
for x in out:
    print(f"{x['id']} | old={int(x['old'])} | dec={x['dec_date']} {x['dec_time']} {x['dec_city']} | ev={x['date']}..{x['end']} {x['city']} | keep={x['keep']}/{x['variants']} | {x['title']}")
    if x["keep"] == 0: print("   PAST/EMPTY dec=", x["dec_date"], x["dec_time"], "kept=", x["kept"])
