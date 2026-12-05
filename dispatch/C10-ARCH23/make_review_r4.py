import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(".")
artifact = (root / "arch/ARCH-0001.md").read_bytes()
materials = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev22.md",
    "arch/ratchet.json",
    "arch/ratchet-baselines/ARCH-0001.rev23.json",
    "src/codist/arch_ratchet.py",
    "tests/test_arch_ratchet_anchor.py",
    "dispatch/C10-ARCH23/simplify-decision.md",
    "dispatch/C10-ARCH23/prompt-r4.md",
    "dispatch/C10-ARCH23/codex-r4.md",
    "dispatch/C10-ARCH23/report-r4.md",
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
            "rev": 23,
            "label": "ARCH-0001 rev23（C10：ratchet 基线绑已注册锚 + 一次性 grant）",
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
    "coverage": {
        "anchors": [],
        "req_refs": ["REQ-94"],
        "ac_refs": [],
        "tasks": [],
    },
    "findings": [],
    "exits": [
        {
            "cmd": "python -m codist.arch check arch/ARCH-0001.md",
            "exit_code": 0,
            "note": "0 error，4 条 W_ARCH_RATCHET_APPROVED + 1 条 W_ARCH_BUDGET_UNCALIBRATED",
        },
        {
            "cmd": "python -m unittest tests.test_arch_ratchet_anchor tests.test_arch_review tests.test_arch_register tests.test_arch_snapshot tests.test_arch_v4_gates tests.test_arch_schema_versions tests.test_arch_progression",
            "exit_code": 0,
            "note": "85 tests OK；r4 收敛后的一轮定向套件",
        },
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6.2-astra",
        "role": "independent-reviewer",
        "independence_declared": True,
    },
    "at": datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds"),
    "brief": "rev23：把 arch/ratchet.json 绑到已注册 ARCH 快照的 codist-ratchet-baseline@1 marker 与固定基线快照；新增/改变基线必须有一条 supervisor grant.recorded，注册时严格核验对象、父序、有效期、撤销与 canonical reason。按操作员“阻塞风险最低”裁定，删除注册后 grant 重验与逐条 capability_ref 绑定：注册后基线是不可变事实，过期/撤销不追溯，撤销只阻止未来变更。不升 codist/arch@5，不改 ledger schema；astra r4 按该语义复审 pass。",
}
out = root / "reviews/ARCH-0001.rev23.review.json"
out.write_bytes((json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print(out)
print(record["input"]["artifact"]["sha256"])
