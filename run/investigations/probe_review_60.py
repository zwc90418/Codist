import json
from pathlib import Path

p = Path(r"F:\codist\reviews\D-3c33dccd118c49fdabf033d6a421ba5a.json")
d = json.loads(p.read_text(encoding="utf-8"))
print("size:", p.stat().st_size)
print("top keys:", sorted(d))


def show(k, v, depth=0):
    print("  " * depth + f"{k}: {json.dumps(v, ensure_ascii=False)[:600]}")


print("\n-- verdict/lenses --")
for k in ("schema", "verdict", "task_id", "drawing_id", "revision", "dispatch", "generated_at"):
    if k in d:
        show(k, d[k])
lens = d.get("lenses") or {}
print("lenses keys:", sorted(lens))
for k, v in lens.items():
    if k in ("round", "mode", "prior", "input", "verdict", "gates", "counts"):
        show(k, v, 1)

inp = d.get("input") or {}
print("\n-- input keys --", sorted(inp))
for k, v in inp.items():
    if k == "prior":
        show("prior", v, 1)
    elif isinstance(v, (str, int, float, bool)) or v is None:
        show(k, v, 1)

print("\n-- findings --")
for f in d.get("findings") or []:
    print(json.dumps({k: f.get(k) for k in ("id", "severity", "status", "title", "summary", "recheck") if k in f}, ensure_ascii=False)[:400])
