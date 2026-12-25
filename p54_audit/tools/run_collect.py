# -*- coding: utf-8 -*-
import json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src import pipeline, util, llm_extract, ops_cost
only = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else None
cfg = util.load_json(util.CONFIG_DIR / 'config.json')
llm_extract.reset_usage()
t0 = time.time()
n = pipeline.update(cfg, only=only)
u = llm_extract.usage_totals()
cost = ops_cost.price_usage(u, util.now_minsk())
rec = {'at': util.iso_now(), 'only': only, 'new': n, 'elapsed_s': round(time.time()-t0,1), 'usage': u, 'cost_cny': cost.get('cost_cny')}
with open(ROOT/'p54_audit'/'usage_log.jsonl', 'a', encoding='utf-8') as f:
    f.write(json.dumps(rec, ensure_ascii=False)+'\n')
print('RESULT', json.dumps(rec, ensure_ascii=False))
