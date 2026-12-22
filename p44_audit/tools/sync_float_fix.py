from pathlib import Path
old = '    var inBudget = (state.tab === "trip" && p39.view === "budget");\n    var show = !!(s.float && p44IsMobile() && !inBudget);'
new = '    var show = !!(s.float && p44IsMobile());'
for x in ['site/index.html', 'docs/index.html']:
    p = Path(x)
    s = p.read_text(encoding='utf-8')
    assert old in s, x
    p.write_text(s.replace(old, new, 1), encoding='utf-8')
    print(x, 'ok')
