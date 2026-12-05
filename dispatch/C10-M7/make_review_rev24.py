import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(".")
artifact = (root / "arch/ARCH-0001.md").read_bytes()
materials = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev23.md",
    "arch/ratchet.json",
    "arch/ratchet-baselines/ARCH-0001.rev23.json",
    "arch/ratchet-baselines/ARCH-0001.rev24.json",
    "src/codist/worker_config.py",
    "src/codist/dispatch.py",
    "src/codist/doctor.py",
    "src/codist/ledger_shapes.py",
    "tests/test_worker_contract.py",
    "dispatch/C10-M7/codex-review-rev24b.md",
    "dispatch/C10-M7/T01/codex-review-r4.md",
    "dispatch/C10-M7/T01/receipt.md",
]
record = {
    "schema": "codist/review@2",
    "type": "arch",
    "mode": "delta",
    "stage": "已完工",
    "input": {
        "artifact": {
            "kind": "arch",
            "id": "ARCH-0001",
            "rev": 24,
            "label": "ARCH-0001 rev24（M7 T01：worker_config 落地 + M7 容量审批）",
            "path": "arch/ARCH-0001.md",
            "sha256": hashlib.sha256(artifact).hexdigest(),
            "bytes_len": len(artifact),
        },
        "pins": [
            {
                "kind": "prd",
                "id": "PRD-0001",
                "rev": 34,
                "hash": "190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075",
            }
        ],
        "rubric": "codist/review-rubric@1",
        "materials": {
            path: hashlib.sha256((root / path).read_bytes()).hexdigest()
            for path in materials
        },
    },
    "coverage": {"anchors": [], "req_refs": ["REQ-94"], "ac_refs": [], "tasks": []},
    "findings": [],
    "exits": [
        {
            "cmd": "python -m codist.arch check arch/ARCH-0001.md",
            "exit_code": 0,
            "note": "0 error；7 条规模审批 warning + 1 条预算未校准",
        },
        {
            "cmd": "python -m unittest tests.test_worker_contract.Types tests.test_worker_contract.PromptDocs tests.test_skills_inventory tests.test_m6_review",
            "exit_code": 0,
            "note": "144 tests OK",
        },
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6.2-astra",
        "role": "independent-reviewer",
        "independence_declared": True,
    },
    "at": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
    "brief": "rev24：T01 已落地 worker_config，模块 planned→existing 并补证据；为 M7 T01-T06 / DRW-0021 中实际交付物覆盖的 doctor/ledger_shapes/dispatch/ledger_core/closure 登记容量审批（review_checks/drawing 因无交付物依据被 astra 要求撤回）。不改组件/层/其他模块/gaps/prd，不改变实现判据。",
}
out = root / "reviews/ARCH-0001.rev24.review.json"
out.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(out, record["input"]["artifact"]["sha256"])
