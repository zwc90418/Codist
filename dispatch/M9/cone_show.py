"""Summarize a cone dry-run JSON: first/second order + findings (read-only)."""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
doc = json.load(io.open("dispatch/M9/cone-dryrun.json", encoding="utf-8"))
cone = doc["cone"]
print("keys:", sorted(cone))
for order in ("first_order", "second_order"):
    part = cone.get(order) or {}
    print(f"-- {order}")
    for key, val in sorted(part.items()):
        if isinstance(val, list):
            print(f"   {key}: {len(val)} {val[:12]}")
        else:
            print(f"   {key}: {val}")
print("affected:", json.dumps(doc["affected"], ensure_ascii=False))
print("source_callers_hint:", json.dumps(doc.get("source_callers_hint"), ensure_ascii=False)[:400])
