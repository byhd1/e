# -*- coding: utf-8 -*-
import sys, os, copy, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from src import util, translate, ops_cost
from concurrent.futures import ThreadPoolExecutor, as_completed
cfg = util.load_json(util.CONFIG_DIR / "config.json", {}) or {}
tr_cfg = copy.deepcopy(cfg.get("settings", {}).get("translation", {}))
tr_cfg["max_seconds_per_run"] = 900
tr = translate.Translator({"translation": tr_cfg})
title = "Праздничное мероприятие, посвящённое Рождеству"
codes = tr_cfg.get("langs") or []
missing = [c for c in codes if tr._key(title, c) not in tr.cache]
print("missing before:", len(missing), missing)
translate.reset_usage()
def work(code):
    r = tr.translate([title], code)
    return code, bool(r and str(r[0]).strip())
if missing:
    with ThreadPoolExecutor(max_workers=6) as ex:
        fs = [ex.submit(work, c) for c in missing]
        for f in as_completed(fs):
            try:
                code, ok = f.result()
                print("done", code, ok)
            except Exception as e:
                print("ERR", repr(e))
tr.save()
left = [c for c in codes if tr._key(title, c) not in tr.cache]
print("missing after:", len(left), left)
u = translate.get_usage_totals(); print("USAGE", {k:int(v) for k,v in u.items()})
if u.get("calls"):
    ops_cost.update_costs(usage=u); print("COSTS_RECORDED")
