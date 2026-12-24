# -*- coding: utf-8 -*-
import re, html, sys, pathlib
from datetime import datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import extract, dates, util

s = pathlib.Path('p53_audit/minsk_gl.html').read_text(encoding='utf-8')
parts = re.split(r'(?=<div class="tgme_widget_message )', s)
msgs = {}
for p in parts:
    m = re.search(r'data-post="([^"]+)"', p)
    if not m: continue
    post = m.group(1)
    tm = re.search(r'<time datetime="([^"]+)"', p)
    text = re.sub(r'<br\s*/?>', '\n', p)
    text = re.sub(r'<[^>]+>', '', text)
    text = html.unescape(text)
    text = re.sub(r'\n\s*\n+', '\n', text).strip()
    # strip channel header & footer
    lines = text.splitlines()
    # remove known junk tail
    out = []
    for ln in lines:
        if 'Please open Telegram' in ln or 'VIEW IN TELEGRAM' in ln: break
        out.append(ln)
    text = '\n'.join(out).strip()
    text = re.sub(r'^Минск\. Главное!\s*', '', text).strip()
    msgs[post] = (tm.group(1) if tm else '', text)

for post in ['minsk_gl/21788', 'minsk_gl/21792']:
    dt, text = msgs[post]
    ref = datetime.fromisoformat(dt)
    print('=' * 80)
    print(post, dt, 'len', len(text))
    print(text)
    print('is_likely_event', extract.is_likely_event(text, ref))
    print('datetimes', dates.extract_datetimes(text, ref)[:10])
    print('category', extract.detect_category(text), 'neg', extract.negativity(text))
    print('matches:')
    for name, val in vars(extract).items():
        if isinstance(val, re.Pattern):
            try:
                m = val.search(text)
            except Exception:
                m = None
            if m:
                print('  ', name, '=>', repr(m.group(0)[:120]))
    try:
        ev = extract.build_event({'text': text, 'url': 'https://t.me/' + post, 'posted_at': dt, 'kind': 'raw'}, {'type': 'telegram', 'url': 'https://t.me/minsk_gl', 'city': 'Минск', 'id': 'tg-minsk-gl'}, ref)
        print('build_event =>', None if ev is None else {k: ev.get(k) for k in ('title', 'date', 'end_date', 'time', 'category', 'venue', 'address', 'city', 'is_free', 'price')})
    except Exception as e:
        print('build_event error', type(e).__name__, e)
