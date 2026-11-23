import json
import pathlib

p = pathlib.Path("ledger/current.jsonl")
events = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
for e in events[-4:]:
    print(json.dumps(e, ensure_ascii=False))
