import json,pathlib
lines=pathlib.Path('ledger/current.jsonl').read_text(encoding='utf-8').splitlines()
for line in lines[-4:]:
    e=json.loads(line)
    print(e.get('seq'),e.get('type'),json.dumps(e.get('payload',{}),ensure_ascii=False)[:300])
print('---registry---')
import glob
reg=json.loads(pathlib.Path('drawings/REGISTRY.json').read_text(encoding='utf-8'))
for entry in reg['entries']:
    if entry['drawing_id']=='DRW-0016':
        print(entry)
print('---snapshot exists---', pathlib.Path('drawings/DRW-0016.rev4.json').exists())
