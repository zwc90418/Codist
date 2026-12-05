import json
from pathlib import Path

d = json.loads(Path(r"F:\codist\docs\prd-contract-baseline.json").read_text(encoding="utf-8"))
print("pin:", json.dumps(d["prd"], ensure_ascii=False))
print("frozen_at:", d["frozen_at"])
print("item keys:", sorted(d["items"][0]))
print(json.dumps(d["items"][0], ensure_ascii=False)[:500])
hits = [i for i in d["items"] if "AC-167" in json.dumps(i, ensure_ascii=False) or "REQ-142" in json.dumps(i, ensure_ascii=False)]
print("AC-167/REQ-142 items:", len(hits))
for h in hits:
    print(json.dumps(h, ensure_ascii=False)[:600])
