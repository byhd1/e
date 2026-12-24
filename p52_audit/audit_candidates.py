# -*- coding: utf-8 -*-
import json,re,sqlite3,difflib,unicodedata,os
from datetime import datetime,date
items=json.load(open('p52_audit/fetched_items.json',encoding='utf-8'))
con=sqlite3.connect('data/events.db'); con.row_factory=sqlite3.Row
evs=[dict(r) for r in con.execute('select * from events')]
def norm(s): return re.sub(r'\s+',' ',str(s or '')).strip().lower()
def urln(u):
    u=str(u or '').split('#')[0].split('?')[0].rstrip('/'); return u.replace('http://','https://')
ev_by_url={}
for e in evs:
    for u in (e.get('url') or '').split(','):
        if u: ev_by_url.setdefault(urln(u),[]).append(e)
def toks(s): return set(re.findall(r'[a-zа-яё0-9]{3,}', norm(s)))
ev_titles=[(toks(e['title']),e) for e in evs]
recent=[]
for it in items:
    pt=it.get('posted_at') or it.get('posted_at_utc') or ''
    if pt:
        try: dt=datetime.fromisoformat(str(pt).replace('Z','+00:00'))
        except: dt=None
        if dt and dt>=datetime.fromisoformat('2026-12-19T00:00:00+03:00'):
            recent.append((dt,it))
recent.sort(key=lambda x:x[0], reverse=True)
print('recent items since 12-19:',len(recent))
# match / candidate
EV_RE=re.compile(r'пройд|пройдут|состо́ит|состоит|состоятся|приглаша|концерт|выставк|ярмарк|праздник|спектакл|фестивал|мастер[- ]класс|вход|билет|мероприят|каток|ёлк|елк|новогод|рождеств|афиш|показ|премьер|турнир|соревнован|конкурс|встреч|лекц|экскурс|вечер|вечерин|игр|шоу|цирк|ярмарк|флешмоб|акци[яи]|праздничн|забег|концерт|выстав|открыт|откроет|зажг|гуляни|спектак|утренник|ёлоч|елоч|день города',re.I)
EXC_RE=re.compile(r'погиб|пожар|дтп|авари|задержан|задержа|подозрева|убий|происшеств|розыск|пропал|суд |штраф|тариф|расписан|пробк|погод|гололёд|гололед|отключ|ремонт|водоканал|энерго|жильц|мошенник|наркотик|корон|полиц|мвд|следствен|прокуратур|указ|постановлен|закон|выбор|митинг|пикет|опрос|вакансии|работа|зарплат|пенси|пособ|цены на|бензин|курс валют|кредит|банк|налог|субсиди|лесхоз|рыбохран|эпидем|грипп|ковид|больниц|поликлиник|диспансер|роддом|школ.*(закрыт|карантин)|каникул|урок|олимпиад|конференц|семинар|форум|совещан|сесси|депутат|губернатор|лукашенко|назнач|уволен|награжд|юбилей.*(работ|журнал)|конкурс.*(проф|наставник)|опрос|голосован')
hits=[]; recent_with_url=0
for dt,it in recent:
    text=it.get('text') or ((it.get('title') or '')+'\n'+(it.get('description') or ''))
    url=it.get('url') or ''
    if urln(url) in ev_by_url: recent_with_url+=1; continue
    if not EV_RE.search(text or ''): continue
    if EXC_RE.search(text or ''): continue
    tt=toks((it.get('title') or '')+' '+text)
    best=0;be=None
    for et,e in ev_titles:
        if not et: continue
        j=len(tt&et)/max(1,len(tt|et))
        if j>best: best=j; be=e
    if best>=0.55: continue
    title=it.get('title') or ''
    city=it.get('city') or it.get('_srccity') or ''
    hits.append((dt,it.get('_source'),city,title,url,text,best,be['title'] if be else ''))
print('recent with event URL in DB:',recent_with_url,'unmatched candidates:',len(hits))
from collections import Counter
print('by source',Counter(h[1] for h in hits))
lines=[]
for dt,sid,city,title,url,text,best,bt in hits:
    lines.append(f"{dt.isoformat()[:16]} | {sid} | {city or ''} | {url} | sim={best:.2f} ({bt[:40]})\n  TITLE: {title[:120]}\n  {re.sub(r'\s+',' ',text)[:650]}\n")
open('p52_audit/candidates.txt','w',encoding='utf-8').write('\n'.join(lines))
for l in lines[:50]: print(l[:900])
