"""只读探针：打印 PRD 里 AC-203/AC-201 的 cases 与 DRW-0028 的 T03/T04 机器块。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

prd = (ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8")
blocks = re.findall(r"```codist-prd\n(.*?)\n```", prd, re.S) or re.findall(r"```json\n(.*?)\n```", prd, re.S)
data = None
for raw in blocks:
    try:
        cand = json.loads(raw)
    except ValueError:
        continue
    if isinstance(cand, dict) and "acceptance" in cand:
        data = cand
        break
print("prd block keys:", list(data.keys())[:12] if data else None)
for ac in (data or {}).get("acceptance", []):
    if ac.get("ac_id") in ("AC-203", "AC-201"):
        print("\n==", ac["ac_id"], ac.get("kind"))
        print("criterion:", ac.get("criterion", "")[:400])
        for case in ac.get("verify", {}).get("cases", []) or []:
            print("  -", case.get("id"), "|", case.get("cmd", "")[:110])

raw = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
m = re.search(r"```codist-drawing\n(.*?)\n```", raw, re.S)
block = json.loads(m.group(1))
print("\nreachable tasks:", [t["task_id"] for t in block["tasks"]])
for task in block["tasks"]:
    if task["task_id"] in ("T03", "T04"):
        print("\n==", task["task_id"], task["title"])
        print("  shape:", task.get("shape", "")[:300])
        print("  evidence:", task.get("done_when", {}).get("evidence"))
        print("  gates:", [s["run"]["id"] for s in task.get("steps", []) if s.get("run")])
