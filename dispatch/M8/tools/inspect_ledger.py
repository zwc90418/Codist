import json
import pathlib

p = pathlib.Path("ledger/current.jsonl")
events = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
print("events", len(events), "last seq", events[-1]["seq"])
kinds = {}
for e in events:
    kinds[e["type"]] = kinds.get(e["type"], 0) + 1
print("types:", kinds.get("task.accepted", 0), "accepted;", kinds.get("task.activated", 0), "activated;",
      "drawing.activated:", kinds.get("drawing.activated", 0), "drawing.validated:", kinds.get("drawing.validated", 0))
last_acc = [e for e in events if e["type"] == "task.accepted"][-3:]
for e in last_acc:
    print(json.dumps(e, ensure_ascii=False))
print("--- tail types ---")
for e in events[-12:]:
    print(e["seq"], e["type"], json.dumps(e.get("payload", {}), ensure_ascii=False)[:220], e.get("actor", {}).get("role"))
