import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = (ROOT / 'src' / 'template.html').read_text(encoding='utf-8')
T = T.replace('\r\n', '\n')


def extract(start, end, include_end=True):
    i = T.index(start)
    j = T.index(end, i)
    return T[i:j + len(end)] if include_end else T[i:j]


style = extract('<style id="p44">', '</style>\n')
uiblock = extract('  /* P44_UI_START */', '  /* P44_UI_END */\n\n')
htmlblock = extract('<!-- P44 mobile shortcut + floating expense card -->', '<!-- /P44 -->\n')
jsblock = extract('  /* ===== P44 mobile shortcuts & floating expense card ===== */', '  /* ===== /P44 ===== */\n')
boot = "  try{\n    var _p44boot = new URLSearchParams(window.location.search).get(\"p44\");\n    if(_p44boot === \"budget\"){ ensureTrip(); state.tab = \"trip\"; p39.view = \"budget\"; }\n  }catch(e){}\n"
assert len(style) > 3000 and len(uiblock) > 1000 and len(htmlblock) > 1000 and len(jsblock) > 1000

for name in ('site', 'docs'):
    path = ROOT / name / 'index.html'
    s = path.read_text(encoding='utf-8').replace('\r\n', '\n')
    if '<style id="p44">' in s or '*/P44' in s or '/* ===== P44' in s:
        print(name, 'already has P44, skip'); continue
    assert '<style id="p44">' not in s

    # 1. CSS before </head>
    assert s.count('</head>') == 1
    s = s.replace('</head>', style + '</head>', 1)

    # 2. UI translations before CITY_I18N
    anchor = '  var CITY_I18N = JSON.parse(document.getElementById("cities-data").textContent || "{}");'
    assert s.count(anchor) == 1
    s = s.replace(anchor, uiblock + anchor, 1)

    # 3. static HTML before toTop
    anchor = '<button type="button" class="to-top" id="toTop" hidden>'
    assert s.count(anchor) == 1
    s = s.replace(anchor, htmlblock + anchor, 1)

    # 4. P44 JS block before tripImportFromHash call
    anchor = '  tripImportFromHash();\n  try{ var _t0 = activeTrip();'
    assert s.count(anchor) == 1
    s = s.replace(anchor, jsblock + anchor, 1)

    # 5. boot deep link before bindDayNav call
    anchor = '  bindDayNav();\n  renderAll();'
    assert s.count(anchor) == 1
    s = s.replace(anchor, boot + anchor, 1)

    # 6. entry in renderBudget
    anchor = "    h += '</div>';\n\n    h += '<div class=\"bud-block\"><div class=\"bud-block-head\"><h4>' + esc(t(\"budgetBreakdown\")) + '</h4></div><div class=\"bud-cats\">';"
    assert s.count(anchor) == 1, s.count(anchor)
    s = s.replace(anchor, "    h += '</div>';\n\n    h += p44EntryHTML();\n\n    h += '<div class=\"bud-block\"><div class=\"bud-block-head\"><h4>' + esc(t(\"budgetBreakdown\")) + '</h4></div><div class=\"bud-cats\">';", 1)

    # 7. renderAll tail sync
    anchor = '    if(_lp && !_lp.hidden) renderLangOptions(document.getElementById("langSearch") ? document.getElementById("langSearch").value : "");\n  }'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '    if(_lp && !_lp.hidden) renderLangOptions(document.getElementById("langSearch") ? document.getElementById("langSearch").value : "");\n    try{ p44SyncFloat(); }catch(e){}\n  }', 1)

    # 8. renderTrip wrapper tail sync
    anchor = '    if(budget){\n      if(isB && tp){ renderBudget(tp); budget.hidden = false; }\n      else { budget.hidden = true; budget.innerHTML = ""; }\n    }\n  };'
    assert s.count(anchor) == 1, s.count(anchor)
    s = s.replace(anchor, '    if(budget){\n      if(isB && tp){ renderBudget(tp); budget.hidden = false; }\n      else { budget.hidden = true; budget.innerHTML = ""; }\n    }\n    try{ p44SyncFloat(); }catch(e){}\n  };', 1)

    path.write_text(s, encoding='utf-8')
    print(name, 'bytes', path.stat().st_size, 'chars', len(s), 'has P44', 'p44EntryHTML' in s)

for name in ('site', 'docs'):
    dst = ROOT / name / 'manifest.webmanifest'
    dst.write_bytes((ROOT / 'src' / 'assets' / 'manifest.webmanifest').read_bytes())
    print(name, 'manifest', dst.stat().st_size)
