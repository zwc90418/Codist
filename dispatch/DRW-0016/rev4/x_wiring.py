import json,re,pathlib
text=pathlib.Path('drawings/DRW-0016.md').read_text(encoding='utf-8')
b=json.loads(re.search(r'```codist-drawing\n(.*?)\n```',text,re.S).group(1))
for i,e in enumerate(b['architecture']['wiring']):
    if 'closure' in e['from'] or 'closure' in e['to'] or 'prd_schema' in e['from'] or 'prd_schema' in e['to'] or 'drawing_selfproof' in e['from'] or 'drawing_selfproof' in e['to']:
        print(i,json.dumps(e,ensure_ascii=False))
