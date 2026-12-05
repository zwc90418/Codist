import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
t = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
b = json.loads(re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", t, re.S).group(1))
print("body revision:", b["revision"], "prd pin rev:", b["prd"]["rev"])
print("T01 traces prd rev:", next(x for x in b["tasks"] if x["task_id"] == "T01")["traces"]["prd"]["rev"])
reg = json.loads((ROOT / "drawings/REGISTRY.json").read_text(encoding="utf-8"))
rows = reg.get("drawings") or reg.get("entries") or []
mine = [x for x in rows if x.get("drawing_id") == "DRW-0028"]
print("registry rows:", [(x.get("revision"), x.get("hash", "")[:12]) for x in mine][-3:])
print("keys:", sorted(reg))
stale = ROOT / "reviews/DRW-0028.rev8.placeholder.json"
if stale.exists():
    stale.unlink()
    print("removed stale rev8 placeholder")
