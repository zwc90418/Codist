"""Report AC case counts (AC-198…207) and which tasks claim which AC in the drawing."""

import io
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import arch_schema, prd_schema as ps  # noqa: E402

prd_text = io.open("prd/PRD-0001.md", encoding="utf-8").read()
prd = json.loads(prd_text.split("```codist-prd", 1)[1].split("```", 1)[0]) if "```codist-prd" in prd_text else None
if prd is None:
    # 反引号围栏标签可能不同，退化为解析整个机器块
    fence = "`" * 3
    start = prd_text.index(fence + "codist-prd") + len(fence) + len("codist-prd")
    end = prd_text.index(fence, start)
    prd = json.loads(prd_text[start:end])

cases = {}
for ac in prd["acceptance"]:
    if ac["ac_id"] in {f"AC-{i}" for i in range(198, 208)}:
        verify = ac.get("verify") or {}
        ids = [c.get("id") for c in (verify.get("cases") or [])]
        cases[ac["ac_id"]] = (verify.get("kind"), ids)
for ac_id in sorted(cases):
    kind, ids = cases[ac_id]
    print(f"{ac_id}: kind={kind} cases={len(ids)} {ids}")

d_text = io.open("drawings/DRW-0025.md", encoding="utf-8").read()
fence = "`" * 3 + "codist-drawing"
start = d_text.index(fence) + len(fence)
end = d_text.index("`" * 3, start)
drawing = json.loads(d_text[start:end])
print("\ndrawing scope.ac_refs:", (drawing.get("scope") or {}).get("ac_refs"))
for task in drawing["tasks"]:
    traces = task.get("traces") or {}
    print(f"  {task['task_id']}: ac_refs={traces.get('ac_refs')} steps={len(task.get('steps') or [])}")
