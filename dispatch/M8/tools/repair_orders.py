"""REPAIR-01 的写集声明（机器可判）：每个修补任务一份 order.json。"""

import json
from pathlib import Path

ORDERS = {
    "F01": ["src/codist/drawing_relations.py", "tests/test_drawing_relations.py",
            "tests/change_support.py", "tests/test_artifact_closure.py"],
    "F02": ["src/codist/drawing.py", "src/codist/drawing_codes.py", "tests/test_drawing_amend.py",
            "tests/test_audit_impact_grant_gate.py", "tests/gate_remedies.py", "arch/ratchet.json"],
    "F03": ["src/codist/alignment.py", "src/codist/impact_points.py",
            "tests/test_alignment_flow.py", "tests/test_arch_impact_gate.py"],
    "F04": ["src/codist/drawing_arch.py", "tests/test_drawing_arch_layers.py",
            "tests/test_drawing_arch_pin.py"],
    "F05": ["src/codist/worker.py", "src/codist/codes.py", "tests/test_worker_contract.py",
            "dispatch/M8/tools/run_worker.py"],
}

NO_WRITE = ["prd/**", "arch/ARCH-0001*.md", "drawings/**", "ledger/**", "reviews/**",
            "dispatch/DRW-*/dry-run*.md"]

for task, write in ORDERS.items():
    payload = {
        "schema": "codist/repair-order@1",
        "order": "REPAIR-01",
        "task": f"REPAIR-01/{task}",
        "issued_by": "supervisor",
        "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签",
        "at": "2026-11-24T00:25:00+08:00",
        "spec": "dispatch/M8/REPAIR-01/SPEC.md",
        "write": write,
        "no_write": NO_WRITE,
    }
    path = Path("dispatch/M8/REPAIR-01") / task / "order.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8", newline="\n")
    print(task, len(write))
