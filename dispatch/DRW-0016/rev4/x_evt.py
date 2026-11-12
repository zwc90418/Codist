import json,pathlib
for line in pathlib.Path('ledger/current.jsonl').read_text(encoding='utf-8').splitlines()[-1:]:
    e=json.loads(line)
    print(json.dumps(e,ensure_ascii=False,indent=1)[:2000])
