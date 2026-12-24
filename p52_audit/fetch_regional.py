# -*- coding: utf-8 -*-
import sys, os, json, re, time, sqlite3, difflib
from datetime import datetime, date
sys.path.insert(0, os.getcwd())
from src.pipeline import load_config, _dispatch_fetch
from src import util
OUT='p52_audit'; os.makedirs(OUT, exist_ok=True)
cfg=load_config(); settings=cfg.get('settings',{})
all_sources=cfg.get('sources',[])
minsk_ids={'palace-by','artmuseum-by','beltuz-by','puppet-minsk','rustheatre-by','estrada-by','rtbd-by','bgmteatr-by','tska','ticketpro','ticketpro-more'}
want=[]
for s in all_sources:
    if not s.get('enabled',True): continue
    if s.get('type')=='site' and s['id'] in minsk_ids: continue
    want.append(s)
print('fetching',len(want),'sources')
itemsall=[]
for i,s in enumerate(want,1):
    t0=time.time()
    try:
        items,meta=_dispatch_fetch(s, settings, all_sources)
        print(i,s['id'],len(items),'%.1fs'%(time.time()-t0), flush=True)
        for it in items:
            x=dict(it); x['_source']=s['id']; x['_srcname']=s.get('name'); x['_srccity']=s.get('city'); itemsall.append(x)
    except Exception as e:
        print('ERR',s['id'],repr(e)[:120], flush=True)
json.dump(itemsall, open(OUT+'/fetched_items.json','w',encoding='utf-8'), ensure_ascii=False)
print('saved',len(itemsall))
