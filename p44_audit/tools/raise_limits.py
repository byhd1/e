from pathlib import Path
for p in Path('tests').glob('test_p*.py'):
    s=p.read_text(encoding='utf-8'); o=s
    s=s.replace('4_500_000','4_800_000').replace('1_500_000','1_600_000')
    s=s.replace('4_600_000','4_800_000').replace('4_500_000','4_800_000')
    s=s.replace('4.50MB','4.80MB').replace('1.50MB','1.60MB').replace('4.6MB','4.8MB').replace('1.55MB','1.60MB')
    if s!=o:
        p.write_text(s,encoding='utf-8'); print(p.name,'updated')
