import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = (ROOT / 'src' / 'template.html').read_text(encoding='utf-8').replace('\r\n', '\n')


def extract(start, end):
    i = T.index(start)
    j = T.index(end, i)
    return T[i:j + len(end)]


style = extract('<style id="p46">', '</style>\n')
jsblock = extract('  /* ===== P46: collapse/expand for the mobile travel-tools card (always starts expanded) ===== */',
                  '  /* ===== /P46 ===== */\n')
button_line = '        <button type="button" class="svc-toggle" id="svcToggle" aria-expanded="true" aria-controls="svcLinks"><span id="svcToggleTxt">收起</span><span class="svc-chev" aria-hidden="true">▴</span></button>\n'
sync_call = '    try{ p46SvcSync(); }catch(e){}\n'
assert len(style) > 300 and len(jsblock) > 300

for name in ('site', 'docs'):
    path = ROOT / name / 'index.html'
    s = path.read_text(encoding='utf-8').replace('\r\n', '\n')
    if '<style id="p46">' in s:
        print(name, 'already has P46, skip')
        continue
    assert '<style id="p46">' not in s
    assert s.count('</head>') == 1
    s = s.replace('</head>', style + '</head>', 1)

    old_head = '        </div>\n      </div>\n    <div class="quick-links">\n'
    new_head = '        </div>\n' + button_line + '      </div>\n    <div class="quick-links" id="svcLinks">\n'
    assert s.count(old_head) == 1, ('head anchor', s.count(old_head))
    s = s.replace(old_head, new_head, 1)

    old_i18n = '    document.querySelectorAll("[data-i18n]").forEach(function(el){\n      var k = el.getAttribute("data-i18n");\n      if(k) el.textContent = t(k);\n    });\n'
    assert s.count(old_i18n) == 1, ('i18n anchor', s.count(old_i18n))
    s = s.replace(old_i18n, old_i18n + sync_call, 1)

    old_js = '  tripImportFromHash();\n'
    assert s.count(old_js) == 1, ('js anchor', s.count(old_js))
    s = s.replace(old_js, jsblock + old_js, 1)
    # Site/docs are built with CRLF on Windows; keep it so the git diff stays minimal.
    path.write_bytes(s.replace('\n', '\r\n').encode('utf-8'))
    print(name, 'patched', len(s.encode('utf-8')))

# sanity checks
for name in ('site', 'docs'):
    s = (ROOT / name / 'index.html').read_text(encoding='utf-8')
    for needle in ('<style id="p46">', 'id="svcToggle"', 'id="svcLinks"', 'p46SvcSync()', 'var p46SvcCollapsed = false;'):
        assert needle in s, (name, needle)
print('P46 sync OK')
