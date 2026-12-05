import json
import pathlib

p = pathlib.Path("ledger/current.jsonl")
events = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
seen = 0
for e in events:
    if e.get("type") in {"grant.recorded", "capability.denied", "review.requested", "operator.override"}:
        print(e["seq"], e["type"], json.dumps(e.get("payload", {}), ensure_ascii=False)[:400])
        print("   actor:", json.dumps(e.get("actor", {}), ensure_ascii=False))
        seen += 1
        if seen >= 6:
            break
