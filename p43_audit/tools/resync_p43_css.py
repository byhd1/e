from pathlib import Path
import re
root=Path('.')
tpl=(root/'src/template.html').read_text(encoding='utf-8')
css=re.search(r'<style id="p43">.*?</style>\n', tpl, re.S).group(0)
for rel in ['site/index.html','docs/index.html']:
    p=root/rel; t=p.read_text(encoding='utf-8')
    t2=re.sub(r'<style id="p43">.*?</style>\n', lambda m: css, t, count=1, flags=re.S)
    assert t2!=t, rel
    p.write_text(t2, encoding='utf-8', newline='')
    print(rel, len(t2))
