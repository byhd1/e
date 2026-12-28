# -*- coding: utf-8 -*-
"""P61 新 gate 小样本实测（真实 DeepSeek）：多事件 + 周期日程。"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import util, store as store_mod  # noqa: E402
from src.collector import core, fetchers, gate, schema  # noqa: E402

cfg = util.load_json(str(ROOT / "config" / "config.json"))
now = util.now_minsk()
items_all = []
srcs = []
for sid in ("tg-minsk-gl", "tg-vitebsk"):
    src = next(s for s in cfg["sources"] if s["id"] == sid)
    s2 = dict(src)
    s2["pages"] = 2
    t0 = time.time()
    items, meta = fetchers.fetch_telegram(s2, cfg["settings"], log=lambda *a, **k: None)
    print(f"fetch {sid}: {len(items)} posts in {time.time()-t0:.1f}s")
    srcs.append(s2)
    items_all.append((s2, items))

db_path = ROOT / "p61_audit" / "eval_sample.db"
for p in (db_path,):
    if p.exists():
        p.unlink()
st = store_mod.Store(db_path)
schema.ensure_schema(st.conn)
cands = []
for s2, items in items_all:
    cands.extend(core._make_candidates(s2, items, now))
print("candidates:", len(cands), "protected:", sum(1 for c in cands if c.get("protected")))
t0 = time.time()
res = gate.evaluate_candidates(st, cfg, cands, now, log=print)
print(f"evaluate: {time.time()-t0:.1f}s; stats={json.dumps(res['stats'], ensure_ascii=False)}")
out = {"at": now.isoformat(), "stats": res["stats"], "candidates": len(cands), "posts": []}
for c in cands:
    d = res["decisions"].get((c["source_id"], c["external_id"]))
    out["posts"].append({
        "source": c["source_id"], "ext": c["external_id"], "url": c["url"],
        "text_head": (c.get("text") or "")[:110].replace("\n", " "),
        "is_event": None if d is None else d.get("is_event"),
        "events": [] if not d else [
            {"title": e.get("title"), "cat": e.get("category"), "occ": e.get("occurrences"),
             "time": e.get("time"), "city": e.get("city"), "venue": e.get("venue"),
             "addr": e.get("address"), "is_free": e.get("is_free"), "price": e.get("price"),
             "conf": e.get("confidence")} for e in (d.get("events") or [])],
        "reason": None if not d else (d.get("reason") or "")[:110],
    })
(ROOT / "p61_audit" / "eval_sample.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print("\n=== DECISIONS ===")
for p in out["posts"]:
    if p["is_event"]:
        print(f"[{p['source']}/{p['ext']}] TRUE {len(p['events'])}: " + " || ".join(
            f"{e['title']} | {e['cat']} | {[ (o['date'], o.get('end_date'), o.get('time')) for o in e['occ'] ]} | "
            f"{e['time']} | {e['city']} | free={e['is_free']} | {e['price']} | conf={e['conf']}" for e in p["events"]))
        print("    tx:", p["text_head"])
    else:
        print(f"[{p['source']}/{p['ext']}] NO: {p['reason']} | {p['text_head'][:70]}")
st.close()
