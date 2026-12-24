import json,re,sys
sys.path.insert(0,r'E:\Deepseek工作区\belarus-events')
d=json.load(open('p52_audit/fetched_items.json',encoding='utf-8'))
for u in ['vitebsk/18378','minsk_gl/21788','gomel/18316','nashkraj/107090','lida_vesti/20964']:
    x=next(x for x in d if u in x.get('url','')); t=x['text']; low=t.lower()
    print('====',u,len(t)); print(t[:260].replace('\n',' '))
    print('religious', [m.group(0) for m in re.finditer(r'(служб\w*|богослуж\w*|пастерк\w*|месс\w*|кост[её]л\w*|храм\w*|собор\w*)',low)][:8])
    print('verbs', [m.group(0) for m in re.finditer(r'(состоится|пройд\w*|приглаша\w+|жд[её]м\w*|билет\w*|откро\w*|служб\w*|пастерк\w*|богослуж\w*)',low)][:15])
