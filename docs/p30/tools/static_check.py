# -*- coding: utf-8 -*-
"""Lightweight static sanity checks for the P30 single-file concept page."""
from collections import Counter
from pathlib import Path
import re

root = Path(__file__).resolve().parent.parent
s = (root / "index.html").read_text(encoding="utf-8")
ids = re.findall(r'\bid="([^"]+)"', s)
dups = [k for k, v in Counter(ids).items() if v > 1]
print("ids:", len(ids), "duplicates:", dups)
for tag in ("h1", "h2", "h3", "main", "header", "footer", "nav", "button", "input"):
    print(f"{tag}: {len(re.findall(r'<' + tag + r'[ >]', s))}")
print("title:", re.search(r"<title>(.*?)</title>", s).group(1))
print("buttons without type:", re.findall(r"<button(?![^>]*type=)[^>]*>", s))
print("img tags:", len(re.findall(r"<img", s)))
print("placeholder # links:", len(re.findall(r'href="#"', s)))
print("aria-labelledby targets:", [(x, x in ids) for x in re.findall(r'aria-labelledby="([^"]+)"', s)])
print("aria-controls targets:", [(x, x in ids) for x in re.findall(r'aria-controls="([^"]+)"', s)])
print("size bytes:", len(s.encode("utf-8")))
assert not dups
assert len(re.findall(r"<h1[ >]", s)) == 1
assert s.count("<main") == 1 and s.count("</main>") == 1
assert 'href="#main"' in s and 'id="main"' in s
assert not re.findall(r"<button(?![^>]*type=)", s)
assert not [x for x in re.findall(r'aria-controls="([^"]+)"', s) if x not in ids]
print("static checks OK")
