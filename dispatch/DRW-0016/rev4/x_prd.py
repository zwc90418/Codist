import json,re,pathlib
text=pathlib.Path('prd/PRD-0001.md').read_text(encoding='utf-8')
b=json.loads(re.search(r'```codist-prd\n(.*?)\n```',text,re.S).group(1))
for req in b['requirements']:
    if req['req_id'] in ('REQ-115','REQ-127','REQ-130'):
        print('=====',req['req_id'])
        print(json.dumps(req,ensure_ascii=False,indent=1))
for ac in b['acceptance']:
    if ac['ac_id'] in ('AC-132','AC-139','AC-140','AC-141','AC-152','AC-153','AC-155'):
        print('=====AC',ac['ac_id'])
        print(json.dumps(ac,ensure_ascii=False,indent=1))
