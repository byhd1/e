import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / 'src' / 'template.html'
D = ROOT / 'data' / 'p44_ui_i18n.json'
s = T.read_text(encoding='utf-8')
raw = json.loads(D.read_text(encoding='utf-8'))['strings']
key_order = list(raw['en'].keys())
assert len(raw) == 76 and len(key_order) == 32, (len(raw), len(key_order))
# build in catalog order (config/languages.json) so keys order follows site
cat = json.loads((ROOT / 'config' / 'languages.json').read_text(encoding='utf-8'))['languages']
order = [x['code'] for x in cat]
ordered = {}
for lang in order:
    d = raw.get(lang)
    if d:
        ordered[lang] = {k: d[k] for k in key_order}
assert len(ordered) == 76
block = '  /* P44_UI_START */\n'
block += '  var P44_UI = ' + json.dumps(ordered, ensure_ascii=False, separators=(',', ':')) + ';\n'
block += '  Object.keys(DATA).forEach(function(code){\n'
block += '    var p44src = P44_UI[code] || P44_UI.en || {};\n'
block += '    for(var p44k in p44src){ if(!DATA[code][p44k]) DATA[code][p44k] = p44src[p44k]; }\n'
block += '  });\n'
block += '  /* P44_UI_END */\n\n'

if '/* P44_UI_START */' in s:
    s = re.sub(r'  /\* P44_UI_START \*/.*?/\* P44_UI_END \*/\r?\n\r?\n?', block, s, count=1, flags=re.S)
else:
    anchor = '  var CITY_I18N = JSON.parse(document.getElementById("cities-data").textContent || "{}");'
    assert anchor in s
    s = s.replace(anchor, block + anchor, 1)
T.write_text(s, encoding='utf-8')
print('template chars', len(s), 'has P44_UI', '/* P44_UI_START */' in s)
