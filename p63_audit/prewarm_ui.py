"""P63: translate the short redesign guide strings for all 76 languages.

Reuses P55's DeepSeek batch helper. Only 5 short strings; manual en/zh/ru,
one API batch per remaining language. Writes data/p63_ui_i18n.json.
"""
import json, time, sys, os
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.getcwd())
from src import util, translate

SRC = {
    "p63GuideTitle": "How to use",
    "p63Guide1": "Pick a date",
    "p63Guide2": "Choose an event",
    "p63Guide3": "Open the card for details",
    "p63MultiNote": "Ongoing multi-day events · also available today",
}
MANUAL = {
    "en": dict(SRC),
    "zh": {
        "p63GuideTitle": "怎么用",
        "p63Guide1": "选日期",
        "p63Guide2": "挑活动",
        "p63Guide3": "点开卡片看详情",
        "p63MultiNote": "跨多天的长期活动 · 今天也能参加",
    },
    "ru": {
        "p63GuideTitle": "Как пользоваться",
        "p63Guide1": "Выберите дату",
        "p63Guide2": "Выберите событие",
        "p63Guide3": "Откройте карточку, чтобы узнать подробности",
        "p63MultiNote": "Длительные события — доступны и в этот день",
    },
}
cfg = util.load_json("config/config.json")
cat = util.load_json("config/languages.json")
codes = [x["code"] for x in cat["languages"]]
tr = translate.Translator(cfg.get("settings"))
keys = list(SRC)
TODO = [c for c in codes if c not in MANUAL]
print("languages", len(codes), "todo", len(TODO), flush=True)


def job(code):
    last = None
    for attempt in range(4):
        try:
            got = tr._ds_translate_batch([SRC[k] for k in keys], code)
            if isinstance(got, list) and len(got) == len(keys) and all(isinstance(x, str) and x.strip() for x in got):
                return code, {k: v.strip() for k, v in zip(keys, got)}
            last = "bad shape"
        except Exception as e:
            last = repr(e)
        time.sleep(1.0 + attempt)
    return code, {"__error__": str(last)}


out = dict(MANUAL)
errors = {}
t0 = time.time()
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(job, c) for c in TODO]
    for n, f in enumerate(as_completed(futs), 1):
        code, d = f.result()
        if "__error__" in d:
            errors[code] = d["__error__"]
        else:
            out[code] = d
        if n % 10 == 0 or n == len(futs):
            print(f"{n}/{len(futs)} elapsed={time.time()-t0:.1f}s errors={len(errors)}", flush=True)
missing = [c for c in codes if c not in out or any(not out[c].get(k) for k in keys)]
print("missing", missing, "errors", errors)
if missing:
    raise SystemExit(2)
ordered = {c: out[c] for c in codes}
util.save_json("data/p63_ui_i18n.json", ordered)
tr.save()
u = translate.get_usage_totals()
util.save_json("p63_audit/p63_ui_usage.json", {"usage": u, "codes": len(codes), "keys": keys})
print("usage", u, "cache", len(tr.cache), flush=True)
