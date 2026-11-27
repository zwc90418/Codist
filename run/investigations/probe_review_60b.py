import json
from pathlib import Path

p = Path(r"F:\codist\reviews\D-3c33dccd118c49fdabf033d6a421ba5a.json")
d = json.loads(p.read_text(encoding="utf-8"))
print("mode:", d.get("mode"), "| stage:", d.get("stage"), "| type:", d.get("type"), "| at:", d.get("at"))
print("reviewer:", json.dumps(d.get("reviewer"), ensure_ascii=False))
print("\nbrief:", json.dumps(d.get("brief"), ensure_ascii=False)[:1500])
print("\nconclusion:", json.dumps(d.get("conclusion"), ensure_ascii=False)[:2500])
print("\ncoverage:", json.dumps(d.get("coverage"), ensure_ascii=False)[:1200])
print("\nexits:", json.dumps(d.get("exits"), ensure_ascii=False)[:1200])
print("\nrubric:", json.dumps(d.get("rubric"), ensure_ascii=False)[:1500])
print("\nfor each finding, full fields:")
for f in d.get("findings") or []:
    print("=" * 70)
    print(json.dumps(f, ensure_ascii=False, indent=1)[:2600])
