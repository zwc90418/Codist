import io, json, re, sys
sys.path.insert(0, 'src')
from codist.ledger_store import Ledger

t = io.open('drawings/DRW-0028.md', encoding='utf-8').read()
m = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S)
blk = json.loads(m.group(1))
print('architecture pin:', json.dumps(blk.get('architecture'), ensure_ascii=False)[:400])
print('prd pin:', json.dumps(blk.get('prd'), ensure_ascii=False)[:300])

led = Ledger('.')
events = led.verified_events()
arch = [e for e in events if e.get('object', {}).get('id') == 'ARCH-0001' or 'arch' in str(e.get('type', ''))]
seen = []
for e in events:
    obj = e.get('object') or {}
    if e.get('type') in ('arch.registered', 'arch.validated'):
        seen.append((e['seq'], e['type'], obj.get('id'), obj.get('rev'), e['at']))
print('last arch events:', seen[-4:])
