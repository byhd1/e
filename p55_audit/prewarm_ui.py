import json, time, sys, os
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.path.insert(0, os.getcwd())
from src import util, translate, ops_cost

SRC = {
 "p55Pick": "Choose dates",
 "p55Hint": "Tap a start date, then an end date. Tap the same day twice to show only that day.",
 "p55Apply": "Apply",
 "p55Start": "Start",
 "p55End": "End",
 "p55Prev": "Previous month",
 "p55Next": "Next month",
}
MANUAL = {
 "en": dict(SRC),
 "zh": {"p55Pick":"选择日期","p55Hint":"先点开始日期，再点结束日期；同一天点两次只看当天。","p55Apply":"应用","p55Start":"开始","p55End":"结束","p55Prev":"上个月","p55Next":"下个月"},
 "ru": {"p55Pick":"Выбрать даты","p55Hint":"Сначала нажмите дату начала, затем дату окончания. Дважды нажмите одну дату, чтобы оставить только этот день.","p55Apply":"Применить","p55Start":"Начало","p55End":"Конец","p55Prev":"Предыдущий месяц","p55Next":"Следующий месяц"},
}
cfg = util.load_json('config/config.json')
cat = util.load_json('config/languages.json')
codes = [x['code'] for x in cat['languages']]
tr = translate.Translator(cfg.get('settings'))
keys = list(SRC)
TODO = [c for c in codes if c not in MANUAL]
print('languages', len(codes), 'todo', len(TODO), flush=True)

def job(code):
    last = None
    for attempt in range(4):
        try:
            got = tr._ds_translate_batch([SRC[k] for k in keys], code)
            if isinstance(got, list) and len(got) == len(keys) and all(isinstance(x, str) and x.strip() for x in got):
                return code, {k: v.strip() for k, v in zip(keys, got)}
            last = f'bad shape {type(got)} {len(got) if hasattr(got,"__len__") else ""}'
        except Exception as e:
            last = repr(e)
        time.sleep(1.0 + attempt)
    return code, {'__error__': str(last)}

out = dict(MANUAL)
errors = {}
t0 = time.time()
with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(job, c) for c in TODO]
    for n, f in enumerate(as_completed(futs), 1):
        code, d = f.result()
        if '__error__' in d:
            errors[code] = d['__error__']
        else:
            out[code] = d
        if n % 10 == 0 or n == len(futs):
            print(f'{n}/{len(futs)} elapsed={time.time()-t0:.1f}s errors={len(errors)}', flush=True)
missing = [c for c in codes if c not in out or any(not out[c].get(k) for k in keys)]
print('missing', missing, 'errors', errors)
if missing:
    raise SystemExit(2)
ordered = {c: out[c] for c in codes}
util.save_json('data/p55_ui_i18n.json', ordered)
tr.save()
u = translate.get_usage_totals()
cost = ops_cost.price_usage(u)
util.save_json('p55_audit/p55_ui_usage.json', {'usage': u, 'cost_cny': cost.get('cost_cny'), 'codes': len(codes), 'keys': keys})
print('usage', u, 'cost', cost, 'cache', len(tr.cache), flush=True)
