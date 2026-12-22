# -*- coding: utf-8 -*-
"""P43: apply the same mobile quick-links card patch to src, site/index.html and docs/index.html."""
from pathlib import Path
import hashlib, re, sys
ROOT = Path(__file__).resolve().parents[2]
FILES = [ROOT/'src/template.html', ROOT/'site/index.html', ROOT/'docs/index.html']
tpl = (ROOT/'src/template.html').read_text(encoding='utf-8')
m = re.search(r'<style id="p43">.*?</style>\n', tpl, re.S)
assert m, 'p43 style missing in template'
CSS = m.group(0)
a = tpl.index('    <!-- P43: mobile-discoverable quick-links card (desktop keeps the inline strip) -->')
b = tpl.index('    <div class="quick-links">', a)
HEAD = tpl[a:b]
END_OLD = '''        <span data-i18n="feedback">Обратная связь</span>
      </a>
    </div>
    <div class="filter-head" id="filterHead">'''
END_NEW = '''        <span data-i18n="feedback">Обратная связь</span>
      </a>
    </div>
    </div>
    <div class="filter-head" id="filterHead">'''
for path in FILES:
    t = path.read_text(encoding='utf-8')
    if '<style id="p43">' in t:
        print('already p43', path.relative_to(ROOT), len(t)); continue
    assert t.count('<div class="quick-links">') == 1, (path, t.count('<div class="quick-links">'))
    assert t.count('</head>') == 1, (path, t.count('</head>'))
    assert t.count(END_OLD) == 1, (path, t.count(END_OLD))
    t = t.replace('</head>', CSS + '</head>', 1)
    t = t.replace('    <div class="quick-links">\n', HEAD + '    <div class="quick-links">\n', 1)
    t = t.replace(END_OLD, END_NEW, 1)
    path.write_text(t, encoding='utf-8', newline='')
    print('patched', path.relative_to(ROOT), len(t), hashlib.sha256(t.encode()).hexdigest()[:16])
for p in FILES:
    t = p.read_text(encoding='utf-8')
    print(p.relative_to(ROOT), {k: (k in t) for k in ['<style id="p43">', 'id="svcBox"', 'id="svcTitle"']}, 'len', len(t))
