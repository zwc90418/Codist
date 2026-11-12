import json,re,pathlib
text=pathlib.Path('drawings/DRW-0016.md').read_text(encoding='utf-8')
b=json.loads(re.search(r'```codist-drawing\n(.*?)\n```',text,re.S).group(1))
ep=[e for e in b['architecture']['entrypoints'] if e['id']=='EP-03'][0]
print(json.dumps(ep,ensure_ascii=False,indent=1))
for w in b['architecture']['wiring']:
    if w['id'] in ('W-07','W-08'):
        print(json.dumps(w,ensure_ascii=False,indent=1))
