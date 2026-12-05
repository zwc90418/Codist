import json
import pathlib

p = pathlib.Path("ledger/current.jsonl")
events = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
kinds = {}
for e in events:
    kinds[e["type"]] = kinds.get(e["type"], 0) + 1
for k in sorted(kinds):
    print(f"{k:28s} {kinds[k]}")
print("total", len(events))
