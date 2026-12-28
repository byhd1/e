# -*- coding: utf-8 -*-
"""P61 gate 多活动/周期样本实测（历史帖，固定 2026-12-24 晚上作为 now）。"""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from src import util, store as store_mod  # noqa: E402
from src.collector import core, fetchers, gate, schema  # noqa: E402

cfg = util.load_json(str(ROOT / "config" / "config.json"))
now = datetime(2026, 12, 24, 22, 0, tzinfo=timezone(timedelta(hours=3)))
src = dict(next(s for s in cfg["sources"] if s["id"] == "tg-minsk-gl"))
src["pages"] = 8
items, meta = fetchers.fetch_telegram(src, cfg["settings"], log=lambda *a, **k: None)
wanted = {"minsk_gl/21788", "minsk_gl/21792", "minsk_gl/21804", "minsk_gl/21807", "minsk_gl/21839", "minsk_gl/21832"}
items = [it for it in items if it["external_id"] in wanted]
print("selected", [(it["external_id"], it.get("posted_at")) for it in items])
db_path = ROOT / "p61_audit" / "eval_sample2.db"
if db_path.exists():
    db_path.unlink()
st = store_mod.Store(db_path)
schema.ensure_schema(st.conn)
cands = core._make_candidates(src, items, now)
res = gate.evaluate_candidates(st, cfg, cands, now, log=print)
print("stats=", json.dumps({k: v for k, v in res["stats"].items() if k != "usage"}, ensure_ascii=False))
out = {"at": "2026-12-24T22:00+03", "stats": res["stats"], "posts": []}
for c in cands:
    d = res["decisions"].get((c["source_id"], c["external_id"])) or {}
    out["posts"].append({"ext": c["external_id"], "is_event": d.get("is_event"), "events": d.get("events") or [],
                         "reason": d.get("reason"), "text": c.get("text")})
    print("\n===", c["external_id"], "is_event=", d.get("is_event"), "reason=", (d.get("reason") or "")[:120])
    for e in (d.get("events") or []):
        print("  -", e.get("title"), "|", e.get("category"), "| time", e.get("time"), "| city", e.get("city"),
              "| free", e.get("is_free"), "| conf", e.get("confidence"))
        print("    occ:", [(o["date"], o.get("end_date"), o.get("time")) for o in e.get("occurrences") or []][:20])
(ROOT / "p61_audit" / "eval_sample2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
st.close()
