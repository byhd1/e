from pathlib import Path
old_l = '.p44-float-line{display:flex;align-items:baseline;gap:6px;margin-top:1px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}\n.p44-float-line b{font-family:"Fraunces",Georgia,serif;font-size:20px;font-weight:600;letter-spacing:-.01em;line-height:1.1}\n'
new_l = '.p44-float-line{display:flex;align-items:baseline;flex-wrap:wrap;gap:0 6px;margin-top:1px}\n.p44-float-line b{font-family:"Fraunces",Georgia,serif;font-size:20px;font-weight:600;letter-spacing:-.01em;line-height:1.1;white-space:nowrap}\n'
for x in ['src/template.html','site/index.html','docs/index.html']:
    p=Path(x); s=p.read_text(encoding='utf-8')
    if new_l in s: print(x,'already'); continue
    assert old_l in s, x
    p.write_text(s.replace(old_l,new_l,1),encoding='utf-8'); print(x,'patched')
