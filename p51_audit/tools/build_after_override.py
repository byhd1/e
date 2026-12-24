# -*- coding: utf-8 -*-
import sys, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
sys.argv = ["run.py", "build"]
from src import pipeline, translate, ops_cost
translate.reset_usage()
pipeline.main()
u = translate.get_usage_totals()
print("TRANSLATE_USAGE", {k: int(v) for k, v in u.items()})
if u.get("calls"):
    ops_cost.update_costs(usage=u)
    print("COSTS_RECORDED")
