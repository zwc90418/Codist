"""生成 reviews/ARCH-0001.rev22.review.json（材料哈希按当前字节计算）。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(".")
ARTIFACT = "arch/ARCH-0001.md"
MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev21.md",
    "arch/ratchet.json",
    "arch/impacts/PRD-0001.rev34__ARCH-0001.rev22.json",
    "dispatch/C10-ARCH22/review-task-r1.md",
    "dispatch/C10-ARCH22/review-task-r2.md",
    "dispatch/C10-ARCH22/codex-r1.md",
    "dispatch/C10-ARCH22/codex-r2.md",
    "dispatch/C10-A1/report.md",
    "dispatch/C10-B1/report.md",
    "docs/TODO.md",
    "docs/HANDOFF-C10.md",
]


def digest(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


data = (ROOT / ARTIFACT).read_bytes()
record = {
    "schema": "codist/review@2",
    "type": "arch",
    "mode": "delta",
    "stage": "已完工",
    "input": {
        "artifact": {
            "kind": "arch",
            "id": "ARCH-0001",
            "rev": 22,
            "label": "ARCH-0001 rev22（C10：五模块读盘清零 + §2.1 补到 106 行）",
            "path": ARTIFACT,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes_len": len(data),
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
        "materials": {path: digest(path) for path in MATERIALS},
    },
    "coverage": {"anchors": [], "req_refs": ["REQ-94"], "ac_refs": [], "tasks": []},
    "findings": [],
    "exits": [
        {
            "cmd": "python -m codist.arch check arch/ARCH-0001.md",
            "exit_code": 0,
            "note": "0 error，4 warning（棘轮审批 4、预算未校准 1）；`drawing_arch_pin` 已降到基线以下",
        },
        {
            "cmd": "python -m codist.impact record --base arch/ARCH-0001.rev21.md --head arch/ARCH-0001.md --prd-rev 34 --arch-rev 22 --level minor",
            "exit_code": 0,
            "note": "affected: gates/review/spec-sources + 三个新模块 + M3/M6/M7",
        },
    ],
    "conclusion": "pass",
    "reviewer": {
        "by": "codex-gpt-6.2-astra",
        "role": "independent-reviewer",
        "independence_declared": True,
    },
    "at": "2026-11-20T05:25:00+08:00",
    "brief": (
        "rev22：C10 收口五个 service 模块的直接读盘（新增 checklist_inputs/review_inputs/"
        "sources_inputs 三个 io 模块），§2.1 补到 106 个 existing 模块、§2 组件计数重算、"
        "§4 债务段改“已清零”；不新增需求、不删模块/组件/ADR、层图不变，钉 PRD rev34。"
        "astra r1 指 impact 记录缺失与 TODO/HANDOFF 相反事实源，r2 已修复并复核。"
    ),
}

path = ROOT / "reviews" / "ARCH-0001.rev22.review.json"
path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("wrote", path, "artifact sha", record["input"]["artifact"]["sha256"])
