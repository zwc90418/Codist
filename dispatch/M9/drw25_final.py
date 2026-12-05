"""Report DRW-0025 final block hash, structure and a coarse diff vs the dispatched draft."""

import difflib
import io
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing_schema  # noqa: E402

FENCE = "`" * 3 + "codist-drawing"


def load(path: str) -> tuple[dict, str]:
    text = io.open(path, encoding="utf-8").read()
    start = text.index(FENCE) + len(FENCE)
    end = text.index("`" * 3, start)
    return json.loads(text[start:end]), text


block, text = load("drawings/DRW-0025.md")
print("drawing_hash:", drawing_schema.drawing_hash(block) if hasattr(drawing_schema, "drawing_hash") else "n/a")
print("revision:", block["revision"], "tasks:", [t["task_id"] for t in block["tasks"]])
print("prd pin:", block["prd"])
print("arch pin:", block["architecture"]["arch"])
print("crlf:", text.count("\r\n"), "chars:", len(text))
print("scope:", json.dumps(block["scope"], ensure_ascii=False))
for task in block["tasks"]:
    traces = task.get("traces") or {}
    print(f"  {task['task_id']}: ac={traces.get('ac_refs')} req={len(traces.get('req_refs') or [])} steps={len(task.get('steps') or [])}")

draft, _ = load("dispatch/M9/DRAW-M9A/DRW-0025.draft.md")
print("\n-- structural diff (draft -> final) --")
d1 = json.dumps(draft, ensure_ascii=False, indent=1).splitlines()
d2 = json.dumps(block, ensure_ascii=False, indent=1).splitlines()
diff = list(difflib.unified_diff(d1, d2, "draft", "final", n=0, lineterm=""))
print("diff lines:", len(diff))
added = [ln for ln in diff if ln.startswith("+") and not ln.startswith("+++")]
removed = [ln for ln in diff if ln.startswith("-") and not ln.startswith("---")]
print("added:", len(added), "removed:", len(removed))
