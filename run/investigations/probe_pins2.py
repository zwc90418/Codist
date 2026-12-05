import io, json, re, sys
sys.path.insert(0, 'src')
from codist.ledger_store import Ledger

led = Ledger('.')
events = led.verified_events()
for e in events:
    if e.get('type') == 'arch.registered' and (e.get('object') or {}).get('rev') == 46:
        print('seq', e['seq'], 'at', e['at'])
        print(json.dumps(e.get('payload'), ensure_ascii=False)[:600])

# what does the arch pin gate compare? print drawings pin again and arch file hash
blk = None
t = io.open('drawings/DRW-0028.md', encoding='utf-8').read()
m = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S)
blk = json.loads(m.group(1))
print('pin hash', blk['architecture']['arch']['hash'])

from codist import arch_impact
print([n for n in dir(arch_impact) if 'pin' in n.lower()][:20])
