import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(".")
artifact = (root / "arch/ARCH-0001.md").read_bytes()
materials = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev24.md",
    "arch/ratchet.json",
    "arch/ratchet-baselines/ARCH-0001.rev24.json",
    "arch/ratchet-baselines/ARCH-0001.rev25.json",
    "src/codist/worker_runtime.py",
    "src/codist/worker_receipt.py",
    "src/codist/channel_probe.py",
    "src/codist/submit.py",
    "src/codist/activation.py",
    "src/codist/dry_run.py",
    "src/codist/teaching.py",
    "dispatch/C10-M7/codex-review-rev25-r2.md",
    "dispatch/C10-M7/rev25-meta.json",
    "dispatch/DRW-0021/T06/receipt.md",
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
            "rev": 25,
            "label": "ARCH-0001 rev25（M7 worker runtime 七模块 existing + teaching 归层 service）",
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
            "note": "0 error；1 条 W_ARCH_BUDGET_UNCALIBRATED",
        },
        {
            "cmd": "python -m unittest tests.test_worker_contract.Regression",
            "exit_code": 0,
            "note": "8 tests OK",
        },
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6.2-astra",
        "role": "independent-reviewer",
        "independence_declared": True,
    },
    "at": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
    "brief": "rev25：DRW-0020 T01-T06 与 DRW-0021 T01-T06 的七个 worker runtime 模块 planned→existing，并补 7 条现状证据；teaching 按实现从 domain 归层 service（已在 confirmation.reason 声明）；dispatch/ledger_store/submit 登记容量上限 800。不改组件、层定义、gaps、PRD 与 drivers。",
}
out = root / "reviews/ARCH-0001.rev25.review.json"
out.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(out, record["input"]["artifact"]["sha256"])
