import sys, json
sys.path.insert(0, 'src')
import ops_cost
u = json.load(open('p44_audit/translate_usage.json', encoding='utf-8'))['usage']
print('usage', u)
ops_cost.update_costs(usage=u)
c = json.load(open('docs/ops-costs.json', encoding='utf-8'))
print('today', c.get('today'), 'month', c.get('month'), 'total', c.get('total'), 'updated', c.get('updated_at'))
print('deepseek today', c.get('today', {}).get('deepseek'))
