import re,json,sqlite3
from pathlib import Path
h=Path('site/index.html').read_text(encoding='utf-8'); evs=json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>',h,re.S).group(1))
con=sqlite3.connect('data/events.db'); con.row_factory=sqlite3.Row; db={r['id']:dict(r) for r in con.execute('select * from events')}
free=re.compile(r'бесплат|свободн\w*\s+вход|вход\w*\s+(?:—|-|:)?\s*(?:бесплатн|свободн)|без\s+плат|free\s+(?:entry|admission)',re.I)
paid=re.compile(r'\d[\d\s.,]*\s*(?:руб|byn|бел\.?\s*руб|р\.|br\.?|бр|\$|€|usd|eur|долл|евро)|платн|за\s+отдельную\s+плату|по\s+билетам|стоимост|цен[аы]|прайс',re.I)
hits=[]
for e in evs:
    d=re.sub(r'\s+',' ',db[e['id']].get('description') or '')
    if free.search(d) and paid.search(d):
        hits.append(e)
print('hits',len(hits))
for e in hits:
    d=re.sub(r'\s+',' ',db[e['id']].get('description') or '')
    print('\n===',e['id'],'f=',e.get('f'),'p=',e.get('p'),'|',e.get('t','')[:90])
    # print sentence(s) containing both relevant terms
    sents=re.split(r'(?<=[.!?])\s+',d)
    for s in sents:
        if free.search(s) or paid.search(s): print('  *',s[:330])
