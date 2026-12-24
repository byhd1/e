# -*- coding: utf-8 -*-
import json,re,sqlite3,difflib,unicodedata,os
from datetime import datetime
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
        if dt and dt>=datetime.fromisoformat('2026-12-19T00:00:00+03:00'): recent.append((dt,it))
recent.sort(key=lambda x:x[0], reverse=True)
EV_RE=re.compile(r'пройд|пройдут|состо́ит|состоит|состоятся|приглаша|концерт|выставк|ярмарк|праздник|спектакл|фестивал|мастер[- ]класс|вход|билет|мероприят|каток|ёлк|елк|новогод|рождеств|афиш|показ|премьер|турнир|соревнован|конкурс|встреч|лекц|экскурс|вечер|вечерин|игр|шоу|цирк|флешмоб|акци[яи]|праздничн|забег|выстав|открыт|откроет|зажг|гуляни|утренник|день города',re.I)
EXC_RE=re.compile(r'погиб|пожар|дтп|авари|задержан|задержа|подозрева|убий|происшеств|розыск|пропал|суд |штраф|тариф|расписан|пробк|погод|гололёд|гололед|отключ|ремонт|водоканал|энерго|жильц|мошенник|наркотик|корон|полиц|мвд|следствен|прокуратур|указ|постановлен|закон|выбор|митинг|пикет|опрос|вакансии|работа|зарплат|пенси|пособ|цены на|бензин|курс валют|кредит|банк|налог|субсиди|лесхоз|рыбохран|эпидем|грипп|ковид|больниц|поликлиник|диспансер|роддом|каникул|урок|олимпиад|конференц|семинар|форум|совещан|сесси|депутат|губернатор|лукашенко|назнач|уволен|награжд',re.I)
out=[]; recent_with_url=0
for dt,it in recent:
    text=it.get('text') or ((it.get('title') or '')+'\n'+(it.get('description') or ''))
    url=it.get('url') or ''
    if urln(url) in ev_by_url: recent_with_url+=1; continue
    if not EV_RE.search(text or ''): continue
    if EXC_RE.search(text or ''): continue
    tt=toks((it.get('title') or '')+' '+text)
    sims=[]
    for et,e in ev_titles:
        if not et: continue
        j=len(tt&et)/max(1,len(tt|et)); sims.append((j,str(e['title'] or ''),str(e['date'] or ''),str(e['city'] or '')))
    sims.sort(reverse=True); best=sims[0] if sims else (0,'','','')
    if best[0]>=0.55: continue
    out.append(dict(i=len(out), posted=dt.isoformat()[:16], src=it.get('_source'), srcname=it.get('_srcname'), srccity=it.get('_srccity') or it.get('city') or '', url=url, text=(it.get('title') or '')+'\n'+(text or ''), sim=round(best[0],2), simtitle=best[1], simdate=best[2], simcity=best[3]))
json.dump(out,open('p52_audit/candidates.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('recent',len(recent),'with_url',recent_with_url,'cands',len(out))
from collections import Counter
print(Counter(x['src'] for x in out))
