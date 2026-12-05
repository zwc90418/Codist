import json,pathlib
frozen=[]
for p in pathlib.Path('ledger').glob('*.jsonl'):
    for line in p.read_text(encoding='utf-8').splitlines():
        if not line.strip(): continue
        e=json.loads(line)
        if e.get('type') in ('dispatch.requested','dispatch.ended','task.activated','task.completed','task.accepted'):
            s=json.dumps(e,ensure_ascii=False)
            if 'DRW-0016' in s or 'T0' in s:
                frozen.append((p.name,e.get('seq'),e.get('type'),e.get('payload',{}).get('target') or e.get('payload',{}).get('task_id')))
print(frozen[-20:])
print('count',len(frozen))
