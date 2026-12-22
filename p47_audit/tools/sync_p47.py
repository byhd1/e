# -*- coding: utf-8 -*-
"""P47: make the mobile travel-tools card collapsed by default in site/docs (same source edits as template)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
T = (ROOT / "src" / "template.html").read_text(encoding="utf-8").replace("\r\n", "\n")

REPL = [
    (
        '/* P46: the mobile "travel & booking tools" card can collapse; it opens expanded on every load. */',
        '/* P46/P47: the mobile "travel & booking tools" card collapses by default on every load (P47 2026-12-22). */',
    ),
    (
        '<div class="svc-box" id="svcBox" role="region" aria-labelledby="svcTitle">',
        '<div class="svc-box svc-collapsed" id="svcBox" role="region" aria-labelledby="svcTitle">',
    ),
    (
        '<button type="button" class="svc-toggle" id="svcToggle" aria-expanded="true" aria-controls="svcLinks"><span id="svcToggleTxt">收起</span><span class="svc-chev" aria-hidden="true">▴</span></button>',
        '<button type="button" class="svc-toggle" id="svcToggle" aria-expanded="false" aria-controls="svcLinks"><span id="svcToggleTxt">Развернуть</span><span class="svc-chev" aria-hidden="true">▴</span></button>',
    ),
    (
        '  /* ===== P46: collapse/expand for the mobile travel-tools card (always starts expanded) ===== */\n  var p46SvcCollapsed = false;',
        '  /* ===== P46/P47: collapse/expand for the mobile travel-tools card (collapsed by default on every load) ===== */\n  var p46SvcCollapsed = true;',
    ),
]
for old, new in REPL:
    assert T.count(new) == 1, ("template already edited", T.count(new), new[:60])

for name in ("site", "docs"):
    path = ROOT / name / "index.html"
    s = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    for old, new in REPL:
        if s.count(old) == 0 and s.count(new) == 1:
            continue  # already synced
        assert s.count(old) == 1, (name, s.count(old), old[:70])
        s = s.replace(old, new, 1)
    path.write_bytes(s.replace("\n", "\r\n").encode("utf-8"))
    print(name, "patched", len(s.encode("utf-8")))

for name in ("site", "docs"):
    s = (ROOT / name / "index.html").read_text(encoding="utf-8")
    for needle in [
        '<div class="svc-box svc-collapsed" id="svcBox"',
        'aria-expanded="false" aria-controls="svcLinks"><span id="svcToggleTxt">Развернуть</span>',
        'var p46SvcCollapsed = true;',
    ]:
        assert needle in s, (name, needle)
    assert 'var p46SvcCollapsed = false;' not in s
assert (ROOT / "site" / "index.html").read_bytes() == (ROOT / "docs" / "index.html").read_bytes()
print("P47 sync OK", (ROOT / "site" / "index.html").stat().st_size)
