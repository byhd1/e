# -*- coding: utf-8 -*-
import sys, os, re, json, copy, collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); os.chdir(ROOT)
from src import util, translate, ops_cost
cfg = util.load_json(util.CONFIG_DIR / "config.json", {}) or {}
tr_cfg = copy.deepcopy(cfg.get("settings", {}).get("translation", {}))
tr_cfg["max_seconds_per_run"] = 1200
tr = translate.Translator({"translation": tr_cfg})
codes = tr_cfg.get("langs") or []
def short(c): return "zh" if c.lower().startswith("zh") else c.lower().split("-")[0]
ev = json.load(open("site/data.json", encoding="utf-8"))
s = open("site/index.html", encoding="utf-8").read()
inf = json.loads(re.search(r'<script id="infos-data" type="application/json">(.*?)</script>', s, re.S).group(1))
cit = json.loads(re.search(r'<script id="cities-data" type="application/json">(.*?)</script>', s, re.S).group(1))
need = collections.defaultdict(list)  # fullcode -> list texts
seen = set()
def add(text, tl, kind):
    if not text: return
    for c in codes:
        if tl is not None and isinstance(tl, dict) and tl.get(short(c)):
            continue
        if tr._key(text, c) in tr.cache:
            continue
        k = (c, text)
        if k in seen: continue
        seen.add(k); need[c].append(text)
for e in ev: add(e.get("t"), e.get("tl"), "event")
for x in inf: add(x.get("t"), x.get("tl"), "info")
for city, tl in cit.items(): add(city, tl, "city")
print("missing pairs", sum(len(v) for v in need.values()), "langs", len(need), {c: len(v) for c, v in need.items()})
translate.reset_usage()
def work(c, texts):
    try:
        r = tr.translate(texts, c)
        return c, len(texts)
    except Exception as e:
        return c, "ERR:" + repr(e)
if need:
    with ThreadPoolExecutor(max_workers=6) as ex:
        fs = [ex.submit(work, c, texts) for c, texts in need.items()]
        for f in as_completed(fs):
            print("done", f.result())
tr.save()
# rescan
miss = 0
for e in ev:
    for c in codes:
        if e.get('tl', {}).get(short(c)): continue
        if tr._key(e.get('t'), c) not in tr.cache: miss += 1
for x in inf:
    for c in codes:
        if x.get('tl', {}).get(short(c)): continue
        if tr._key(x.get('t'), c) not in tr.cache: miss += 1
for city, tl in cit.items():
    for c in codes:
        if tl.get(short(c)): continue
        if tr._key(city, c) not in tr.cache: miss += 1
print("missing after (cache check)", miss)
u = translate.get_usage_totals(); print("USAGE", {k: int(v) for k, v in u.items()})
if u.get("calls"):
    ops_cost.update_costs(usage=u); print("COSTS_RECORDED")
