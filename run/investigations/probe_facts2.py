import io, json, sys
sys.path.insert(0, 'src')
from codist import next as next_mod

facts = next_mod.collect_facts('.')
print('pins', json.dumps(facts.get('pins'), ensure_ascii=False))
d = facts.get('drawing') or {}
print('drawing id/rev', d.get('id'), d.get('revision'), 'drift', facts.get('drawing_drift'), facts.get('drawing_drift_reason'))
print('drawing arch pin', json.dumps(d.get('architecture', {}).get('arch'), ensure_ascii=False))
print('drawing prd pin', json.dumps(d.get('prd'), ensure_ascii=False)[:300])
print('arch fact', json.dumps({k: v for k, v in (facts.get('arch') or {}).items() if k in ('id', 'revision', 'hash')}, ensure_ascii=False))
print('prd fact', json.dumps({k: v for k, v in (facts.get('prd') or {}).items() if k in ('id', 'revision', 'hash')}, ensure_ascii=False))
ms = facts.get('milestones') or {}
print('milestones arch pin', json.dumps((ms.get('arch') if isinstance(ms, dict) else None), ensure_ascii=False))
print('milestones prd pin', json.dumps((ms.get('prd') if isinstance(ms, dict) else None), ensure_ascii=False))
