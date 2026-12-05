"""rev17 机器块自审：步骤/交付物/wiring/pin 计数与缺项。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing import read_document  # noqa: E402


def main(argv: list[str]) -> int:
    block, problems = read_document(argv[0])
    assert block is not None and not problems, problems
    steps = [step for task in block["tasks"] for step in task["steps"]]
    deliverables = [item for task in block["tasks"] for item in task["deliverables"]]
    wiring = block["architecture"]["wiring"]
    print("schema", block["schema"], "revision", block["revision"])
    print("prd", block["prd"])
    print("arch", block["architecture"]["arch"])
    print("tasks", len(block["tasks"]), "steps", len(steps), "deliverables", len(deliverables), "wiring", len(wiring))
    print("missing step fields", [step.get("n") for step in steps if not all(step.get(k) for k in ("do", "intent", "expect"))])
    print("bad intents", [step.get("n") for step in steps if step.get("intent") not in ("red", "green")])
    print("deliverables without index", [item.get("id") for item in deliverables if not ({"produces", "infrastructure"} & set(item))])
    print("wiring without code", [edge["id"] for edge in wiring if not (edge.get("negative") or {}).get("error_code")])
    print("entrypoints", [(e["id"], e.get("resolution_by")) for e in block["architecture"]["entrypoints"]])
    print("EP-03", json.dumps([e for e in block["architecture"]["entrypoints"] if e["id"] == "EP-03"], ensure_ascii=False))
    print("confirmation", block["confirmation"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
