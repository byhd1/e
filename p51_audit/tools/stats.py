import json, os
from pathlib import Path
root=Path('.')
q=json.loads((root/'docs/quality.json').read_text(encoding='utf-8'))
print('quality keys',list(q.keys())[:12]); print('events',q.get('events'),'updated',q.get('updated_at')); print('coverage',q.get('coverage'))
a=json.loads((root/'docs/audit-review.json').read_text(encoding='utf-8')); print('audit summary',{k:a['summary'].get(k) for k in ('events_now','resolved','pending','hidden_events','audit_cost')})
p=json.loads((root/'docs/pageviews-history.json').read_text(encoding='utf-8')); print('pv',p.get('updated_at'),'days',len(p.get('days',[])),'totals',p.get('totals')); print([(d['date'],d.get('pv'),d.get('uv'),d.get('views')) for d in p['days']])
c=json.loads((root/'docs/ops-costs.json').read_text(encoding='utf-8')); print('costs updated',c.get('updated_at'),'total',c.get('totals')); print('budget',c.get('budget_status'))
import re
h=(root/'site/index.html').read_text(encoding='utf-8')
u=json.loads(re.search(r'<script id="ui-data" type="application/json">(.*?)</script>',h,re.S).group(1)); print('ui langs',len(u))
ev=json.loads(re.search(r'<script id="events-data" type="application/json">(.*?)</script>',h,re.S).group(1)); print('events',len(ev),'tl75',sum(1 for e in ev if len(e.get('tl',{}))==75),'free',sum(1 for e in ev if str(e.get('f'))=='1'),'paid',sum(1 for e in ev if str(e.get('f'))=='0'),'none',sum(1 for e in ev if str(e.get('f')) not in ('0','1')))
print('vitebsk ev', [ (e['id'],e['t'],e.get('tm'),e.get('v'),e.get('f'),len(e.get('tl',{})),e.get('url')) for e in ev if e['id']=='452196969b3e03e25257'])
print('sizes', {p:os.path.getsize(p) for p in ['site/index.html','docs/index.html','site/data.json','docs/data.json','site/events.csv','docs/events.csv','data/events.db','data/translations.json','docs/price-audit.json','docs/ops-costs.json','docs/pageviews-history.json','docs/quality.json','docs/audit-review.json']})
