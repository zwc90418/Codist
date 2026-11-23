import json
import pathlib

block = json.loads(pathlib.Path("dispatch/M8/M8A/drawing-block.json").read_text(encoding="utf-8"))
print("keys:", sorted(block))
for key in ("schema", "drawing_id", "revision", "milestone", "entry", "verdict", "validator"):
    print(key, "=", json.dumps(block.get(key), ensure_ascii=False)[:200])
print("scope:", json.dumps(block.get("scope"), ensure_ascii=False)[:400])
print("forbidden:", json.dumps(block.get("forbidden"), ensure_ascii=False)[:400])
print("confirmation:", json.dumps(block.get("confirmation"), ensure_ascii=False)[:300])
arch = block["architecture"]
print("architecture keys:", sorted(arch))
print("modules:", len(arch.get("modules") or []))
for m in arch["modules"]:
    print("  -", m.get("id"), m.get("component"), m.get("layer"), "| paths:", m.get("paths"))
print("layers:", json.dumps(arch.get("layers"), ensure_ascii=False)[:300])
print("entrypoints:", len(arch.get("entrypoints") or []))
for e in arch["entrypoints"]:
    print("  -", json.dumps(e, ensure_ascii=False)[:200])
print("wiring count:", len(arch.get("wiring") or []))
print("wiring[0]:", json.dumps(arch["wiring"][0], ensure_ascii=False)[:500])
