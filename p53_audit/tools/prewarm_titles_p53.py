# -*- coding: utf-8 -*-
import sys, os, json, copy, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from src import util, translate, ops_cost
extras = json.loads((ROOT / "src" / "extra_events.json").read_text(encoding="utf-8"))
titles = list(dict.fromkeys(e["title"] for e in extras))
print("titles", len(titles), "chars", sum(len(t) for t in titles))
cfg = util.load_json(util.CONFIG_DIR / "config.json", {}) or {}
tr_cfg = copy.deepcopy(cfg.get("settings", {}).get("translation", {}))
tr_cfg["max_seconds_per_run"] = 900
tr = translate.Translator({"translation": tr_cfg})
codes = tr_cfg.get("langs") or []
missing=[]
for c in codes:
    if any(tr._key(t,c) not in tr.cache for t in titles): missing.append(c)
print("langs with missing", len(missing), "of", len(codes))
translate.reset_usage()
def work(code):
    r = tr.translate(titles, code)
    return code, len(r or []), sum(1 for t in titles if tr._key(t,code) in tr.cache)
if missing:
    with ThreadPoolExecutor(max_workers=8) as ex:
        for f in as_completed([ex.submit(work,c) for c in missing]):
            try:
                code,n,have=f.result(); print("done",code,n,have)
            except Exception as e: print("ERR",repr(e))
tr.save()
left = [(c,t[:20]) for c in codes for t in titles if tr._key(t,c) not in tr.cache]
print("missing after:", len(left), left[:10])
u = translate.get_usage_totals(); print("USAGE", {k:int(v) for k,v in u.items()})
json.dump({"titles":len(titles),"missing_langs":len(missing),"missing_after":len(left),"usage":{k:int(v) for k,v in u.items()}}, open("p53_audit/translate_usage.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
if u.get("calls"):
    ops_cost.update_costs(usage=u); print("COSTS_RECORDED")
