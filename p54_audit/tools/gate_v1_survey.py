# -*- coding: utf-8 -*-
"""P54 gate v1 在 2 页样本（492 帖 / 198 候选）上的实测；只写临时库，不动正式 DB。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src import collector, extract, llm_extract, store, util  # noqa: E402
from src.collector import core, gate  # noqa: E402

cfg = util.load_json(util.CONFIG_DIR / "config.json")
raw = json.loads((ROOT / "p54_audit" / "raw_survey.json").read_text(encoding="utf-8"))
by_id = {s["id"]: s for s in cfg["sources"]}
now = util.now_minsk()
outdir = ROOT / "p54_audit"
db = outdir / "gate_v1_survey.db"
if db.exists():
    db.unlink()
st = store.Store(str(db))
collector.ensure_schema(st.conn)

cands = []
for sid in sorted({r["source_id"] for r in raw}):
    src = by_id[sid]
    items = []
    for r in raw:
        if r["source_id"] != sid:
            continue
        it = dict(r)
        it["posted_at"] = it.get("posted_local")
        items.append(it)
    cs = core._make_candidates(src, items, now)
    cands.extend(cs)
print("all candidates:", len(cands), file=sys.stderr)
cand_map = {c["external_id"]: c for c in cands}
selected = [c for c in cands if c["rule_ok"] or c["dates"] or c["has_time"]]
print("selected (rule_ok|dates|has_time):", len(selected), file=sys.stderr)

llm_extract.reset_usage()
t0 = time.time()
res = gate.evaluate_candidates(st, cfg, selected, now)
elapsed = time.time() - t0
usage = llm_extract.usage_totals()
decisions = res["decisions"]
print("elapsed", round(elapsed, 1), "usage", usage, "cost", round(float(res["stats"]["cost_cny"]), 4), file=sys.stderr)
print("stats", json.dumps(res["stats"], ensure_ascii=False), file=sys.stderr)

oldmap = {r["external_id"]: r for r in raw}
rows = []
for c in selected:
    d = decisions[(c["source_id"], c["external_id"])]
    o = oldmap[c["external_id"]]
    rows.append({"id": c["external_id"], "source": c["source_id"], "old_ok": o["old_ok"], "old_cat": o.get("old_cat"),
                 "hasdate": o.get("hasdate"), "hastime": o.get("hastime"), "rule_ok": c["rule_ok"],
                 "is_event": d["is_event"], "category": d["category"], "title": d["title"], "date": d["date"],
                 "time": d["time"], "city": d["city"], "confidence": d["confidence"], "reason": d["reason"],
                 "fallback": d.get("fallback"), "text": (c["text"] or "")[:500]})
out = {"at": util.iso_now(), "elapsed_s": round(elapsed, 1), "usage": usage, "stats": res["stats"],
       "rows": rows}
(outdir / "gate_v1_survey.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("old_ok true:", sum(1 for r in rows if r["old_ok"]), "LLM true:", sum(1 for r in rows if r["is_event"]))
print("old_ok & LLM true:", sum(1 for r in rows if r["old_ok"] and r["is_event"]))
print("old_ok & LLM false:", [r["id"] for r in rows if r["old_ok"] and not r["is_event"]])
print("old_rej & LLM true:", [(r["id"], r["title"], r["date"], r["category"], r["city"]) for r in rows if not r["old_ok"] and r["is_event"]])
print("fallback:", sum(1 for r in rows if r.get("fallback")))
st.close()
