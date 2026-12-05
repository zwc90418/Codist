"""Assemble T01's code-bundle@1 (machine-generated manifest) + the task diff it binds.

The bundle is evidence packaging, not prose: every byte it lists is read from the tree and
hashed. `declared` is T01's authorized write set; anything else in the commit is out of scope
and is named in code_facts.note instead of being smuggled into `declared`.
"""

import subprocess
import sys
from pathlib import Path

from codist import code_bundle

BASE = "3521ac6"          # last commit before T01's code landed
HEAD = "65ba05f"          # T01 + ARCH rev35
TASK = "dispatch/DRW-0025/T01"

FILES = [
    "src/codist/supervisor.py",
    "src/codist/supervisor_config.py",
    "src/codist/agents_config.py",
    "src/codist/config.py",
    "src/codist/codes.py",
    "docs/DRAWING-CODES.md",
    "docs/capability-baseline.json",
    "tests/test_supervisor_budget.py",
    "tests/test_gate_decoupling.py",
    "tests/fixtures/emitted-codes.json",
    "tests/test_capability_claim_binding.py",
    "tests/test_code_capability_trace.py",
]
DECLARED = list(FILES)

diff_path = f"{TASK}/task.diff"
diff = subprocess.run(["git", "diff", f"{BASE}..{HEAD}", "--", *FILES],
                      capture_output=True, check=True)
Path(diff_path).write_bytes(diff.stdout)
print("diff bytes:", len(diff.stdout), "->", diff_path)

facts = {
    "diff_path": diff_path,
    "tests": {"cmd": "py -X utf8 -m unittest discover -s tests -t .", "exit": 0,
              "detail": "3668 tests, OK (skipped=3)"},
    "arch_check": {"exit": 0, "detail": "codist.arch check arch/ARCH-0001.md：无 findings，仅 W_ARCH_BUDGET_UNCALIBRATED"},
    "gates": {"exit": 0, "detail": "12 道门全 exit=0（closure --milestone M8）"},
    "self_review": {"file": "dispatch/DRW-0025/T01/codex-r8.json", "verdict": "pass",
                    "findings": {"P0": 0, "P1": 0, "P2": 0}},
    "note": ("本 bundle 只覆盖 T01 的授权写集。同一提交 65ba05f 另含督导侧改动："
             "ARCH rev35（supervisor/supervisor_config 转正）、REVIEW-DEBT 第 35 行、"
             "ARCH-0001.rev35 占位与快照、impact@2 记录、OPS-LOG §41–42、SUPERVISOR-STATE，"
             "以及 T01FIX 的 tests/test_agents_config.py 宿主隔离修复——它们不属于 T01 的交付面。"),
}

bundle = code_bundle.build_bundle(".", "DRW-0025", "T01", FILES, DECLARED, facts,
                                 "2026-11-25T12:50:11+08:00")
target = Path(code_bundle.task_path("DRW-0025/T01"))
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(bundle.to_bytes())
print("wrote", target, "files:", len(bundle.files), "diff_hash:", bundle.diff_hash[:12])
