import json, re, os
p = 'data/p44_ui_i18n.json'
d = json.load(open(p, encoding='utf-8'))
s = d['strings']
s['tk']['p44UndoPwaToast'] = 'Nyşan aýryldy (baş ekran nyşanyny basyp saklap pozuň)'
s['kaa']['p44UndoPwaText'] = s['kaa']['p44UndoPwaText'].replace('Telefonıńızдыń', 'Telefonıńızdıń')
s['my']['p44EntryTitle'] = 'ဖုန်း အတိုကောက်များ'
d['note'] = d.get('note', '') + ' | manual validation fixes: tk p44UndoPwaToast, kaa p44UndoPwaText, my p44EntryTitle'
json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

cyr = re.compile(r'[\u0400-\u04FF]')
notcyr = {'tk', 'kaa', 'my', 'ja', 'th', 'km', 'lo', 'ar', 'he', 'fa', 'ur', 'dv', 'fil', 'ms', 'id', 'vi', 'tet'}
bad = []
for lang, x in s.items():
    if lang in notcyr:
        for k, v in x.items():
            if cyr.search(v):
                bad.append((lang, k, 'cyr', v))
    for k, v in x.items():
        if len(v) > 44:
            bad.append((lang, k, 'len', len(v), v))
print('problems:', bad[:20], 'count', len(bad))
print('keys', len(s['zh']), 'langs', len(s))
print('tk toast:', s['tk']['p44UndoPwaToast'])
print('kaa text:', s['kaa']['p44UndoPwaText'])
print('my title:', s['my']['p44EntryTitle'], len(s['my']['p44EntryTitle']))
