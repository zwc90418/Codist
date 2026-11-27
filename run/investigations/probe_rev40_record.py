import json
from pathlib import Path

d = json.loads(Path(r"F:\codist\reviews\PRD-0001.rev40.review.json").read_text(encoding="utf-8"))


def shape(value, depth=0):
    if isinstance(value, dict):
        return {k: shape(v, depth + 1) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(value[0], depth + 1)] + ([f"...{len(value)} items"] if len(value) > 1 else []) if value else []
    if isinstance(value, str):
        return value[:80]
    return value


print(json.dumps(shape(d), ensure_ascii=False, indent=1)[:6000])
print("\ncoverage sizes:", {k: len(v) for k, v in (d.get("coverage") or {}).items()})
print("input keys:", sorted(d["input"]))
print("materials:", json.dumps(d["input"].get("materials"), ensure_ascii=False)[:600])
print("lens_answer:", json.dumps(d["input"].get("lens_answer"), ensure_ascii=False)[:400])
print("prior:", json.dumps(d["input"].get("prior"), ensure_ascii=False)[:400])
print("run_report:", d["input"].get("run_report"))
print("pins:", json.dumps(d["input"].get("pins"), ensure_ascii=False)[:400])
