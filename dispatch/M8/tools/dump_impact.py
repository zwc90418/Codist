import json
import pathlib

doc = json.loads(pathlib.Path("arch/impacts/PRD-0001.rev37__ARCH-0001.rev29.json").read_text(encoding="utf-8"))
print("keys:", sorted(doc))
aff = doc.get("affected") or {}
for key, value in aff.items():
    if isinstance(value, list):
        print("affected.", key, "=", len(value), value[:12])
for key in ("align_required", "three_defenses", "scope_drift"):
    value = doc.get(key)
    if isinstance(value, list):
        print(key, "=", len(value), [str(v)[:80] for v in value[:6]])
    elif isinstance(value, dict):
        print(key, "keys", sorted(value))
