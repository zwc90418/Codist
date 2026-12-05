"""生成 ARCH rev21 的评审记录（reviews/ARCH-0001.rev21.review.json）。

按 `codist/review@2` 形状：artifact 绑定快照字节，pins 钉 PRD rev34，coverage 覆盖本版范围 REQ-94。
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"F:\codist")


def sha(path: str) -> str:
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


MATERIALS = [
    "arch/ARCH-0001.md",
    "arch/ARCH-0001.rev20.md",
    "arch/layers-allowlist.json",
    "arch/clock-allowlist.json",
    "arch/ratchet.json",
    "dispatch/C8-D/review-task.md",
    "dispatch/C8-D/review-task-r2.md",
    "dispatch/C8-D/confirm-task.md",
    "dispatch/C8-D/codex-r1.md",
    "dispatch/C8-D/codex-r2.md",
    "dispatch/C8-D/codex-r3.md",
    "dispatch/C8-B/report-r5.md",
]

BRIEF = (
    "rev21：层图修正（service.depends_on 补 io，§3 早已允许）、6 个模块归 service、4 个 IO 模块归层、"
    "钉 PRD rev34、三份例外清单清零（越层 49→0 去向 32+10+7、读钟 12→0、规模 46 条去到期日）。"
    "仅改数据与归层，不新增需求、不删模块/ADR；仍欠：5 个 service 模块的直接读盘（M4 收口前）。"
    "astra r1 判 blocked（动态加载倒挂、归层后的直接读盘、注记数字错），r2 pass；r3 只确认一处措辞。"
)


def main() -> None:
    snapshot = "arch/ARCH-0001.rev21.md"
    raw = (ROOT / snapshot).read_bytes()
    record = {
        "schema": "codist/review@2",
        "type": "arch",
        "mode": "delta",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "arch",
                "id": "ARCH-0001",
                "rev": 21,
                "label": "ARCH-0001 rev21（C8：层图与归层修正，钉 PRD rev34）",
                "path": "arch/ARCH-0001.md",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes_len": len(raw),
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
            "materials": {path: sha(path) for path in MATERIALS},
        },
        "coverage": {"anchors": [], "req_refs": ["REQ-94"], "ac_refs": [], "tasks": []},
        "findings": [],
        "exits": [
            {"cmd": "python -m codist.arch check arch/ARCH-0001.md", "exit_code": 0,
             "note": "0 error / 6 warning（棘轮审批 5、预算未校准 1）"},
            {"cmd": "python -m unittest tests.test_drawing_audit tests.test_drawing_checks "
                    "tests.test_drawing_selfproof tests.test_drawing_contract tests.test_deliverable_trace "
                    "tests.test_artifact_closure tests.test_m5c_rules tests.test_arch_progression "
                    "tests.test_code_registry tests.test_review_channel tests.test_run_debt "
                    "tests.test_plan_report tests.test_entry_relabel tests.test_entrypoint_reference",
             "exit_code": 0, "note": "430 项通过"},
        ],
        "conclusion": "pass",
        "reviewer": {"by": "codex-gpt-6.2-astra", "role": "independent-reviewer", "independence_declared": True},
        "at": "2026-11-19T17:05:00+08:00",
        "brief": BRIEF,
    }
    out = ROOT / "reviews" / "ARCH-0001.rev21.review.json"
    out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote", out, "artifact sha", record["input"]["artifact"]["sha256"])
    print("brief len", len(BRIEF))


if __name__ == "__main__":
    main()
