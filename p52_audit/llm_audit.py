# -*- coding: utf-8 -*-
import json,re,sys,os
sys.path.insert(0,os.getcwd())
from src import translate, util
cands=json.load(open('p52_audit/candidates.json',encoding='utf-8'))
cfg=util.load_json('config/config.json',{})
tr=translate.Translator(cfg)
print('key?',bool(tr.ds_key),'cands',len(cands))
SYS="""You audit an events calendar for Belarus. Today is 2026-12-24 (Europe/Minsk). Each candidate is a recent Telegram/web post that was NOT found in the calendar. For each candidate decide whether it announces one or more REAL upcoming public events (date >= 2026-12-24; note 'завтра' from a 2026-12-24 post = 2026-12-25; 'сегодня' = 2026-12-24) that are NOT already covered by the similar existing event (if similar title/date/city clearly refers to the same event, treat as duplicate).
EXCLUDE: past reports, ads/promotions/shops, personal stories, job/transport/utility/government news, conferences/seminars. INCLUDE public cultural/leisure/sport/social events, city holiday programmes, exhibitions, fairs, concerts, shows, master classes, etc.
If a post is a programme with several distinct events at different venues/times, return EACH event separately with the same idx.
Return ONLY JSON: {\"events\":[{\"idx\":int,\"title\":\"short Russian title\",\"date\":\"YYYY-MM-DD or null\",\"time\":\"e.g. 16:00-17:00 or null\",\"city\":\"Russian city name or null\",\"venue\":\"venue + address if known\",\"price\":\"free/price or null\",\"url\":\"candidate url\",\"evidence\":\"short quote\",\"confidence\":0.0-1.0,\"dup_risk\":\"low/medium/high\"}]} . No commentary."""
def payload(items):
    rows=[]
    for c in items:
        rows.append(dict(idx=c['i'],posted=c['posted'],src=c['src'],city=c['srccity'],url=c['url'],text=(c['text'] or '')[:1100],existing_similar=dict(title=c['simtitle'],date=c['simdate'],city=c['simcity'],sim=c['sim'])))
    return rows
out=[]; rawlog=[]
for bi in range(0,len(cands),46):
    chunk=cands[bi:bi+46]
    p={"model":tr.ds_model,"messages":[{"role":"system","content":SYS},{"role":"user","content":json.dumps(payload(chunk),ensure_ascii=False)}],"temperature":0.0,"response_format":{"type":"json_object"},"max_tokens":4000}
    try:
        c=tr._ds_chat(p,timeout=120)
        d=json.loads(c)
        evs=d.get('events',[]) if isinstance(d,dict) else []
        for e in evs:
            if isinstance(e,dict): e['_batch']=bi; out.append(e)
        print('batch',bi,'->',len(evs),'events')
    except Exception as ex:
        print('batch',bi,'ERROR',repr(ex)); rawlog.append({'batch':bi,'err':repr(ex)})
        try:
            print((c or '')[:500])
        except Exception: pass
json.dump({'events':out,'errors':rawlog,'usage':translate.get_usage_totals()},open('p52_audit/llm_audit_raw.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('total events',len(out)); print('usage',translate.get_usage_totals())
for e in out:
    print(e.get('date'),'|',e.get('city'),'|',e.get('title'),'| idx',e.get('idx'),'| conf',e.get('confidence'),'| dup',e.get('dup_risk'))
