"""T05 收口：逐条跑图纸 T05 的 C-01 / C-02 与退出条件，输出写进 ``exit_commands.txt``。

只读：不改 PRD / 图纸 / 真实账本 / 真实 plan。命令一律用当前解释器与本仓 ``src``。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "exit_commands.txt"
ENV = dict(os.environ)
ENV["PYTHONPATH"] = str(ROOT / "src")
ENV["PYTHONIOENCODING"] = "utf-8"
ENV["PYTHONUTF8"] = "1"
ENV["PYTHONDONTWRITEBYTECODE"] = "1"

COMMANDS: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    ("C-01 AC-138 c1…c6",
     0, ("-m", "unittest", "tests.test_audit_fixes.UpstreamPin", "-v")),
    ("退出条件②：三组离线套件",
     0, ("-m", "unittest", "tests.test_milestones_confirm",
         "tests.test_anchor_baseline", "tests.test_prd_registration")),
    ("退出条件③：真实仓库里程碑校验",
     0, ("-m", "codist.milestones", "check", "--root", ".")),
    ("退出条件④：真实 PRD 校验",
     0, ("-m", "codist.prd", "check", "prd/PRD-0001.md")),
    ("C-02 计划 pin 与账本不一致",
     2, ("-m", "codist.milestones", "check",
         "--root", "tests/fixtures/audit/stale-prd")),
    ("C-02 变体：账本不可读",
     2, ("-m", "codist.milestones", "check",
         "--root", "tests/fixtures/audit/stale-prd-ledger-broken")),
    ("回归：既有里程碑/注册/来源门",
     0, ("-m", "unittest", "tests.test_milestones", "tests.test_prd_register",
         "tests.test_sources", "tests.test_milestone_arch_gate",
         "tests.test_milestone_hold", "tests.test_audit_impact_channel")),
)


def main() -> int:
    lines: list[str] = []
    failed = False
    for label, expect, argv in COMMANDS:
        result = subprocess.run(
            [sys.executable, *argv], cwd=str(ROOT), env=ENV,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=1800, check=False,
        )
        ok = result.returncode == expect
        failed = failed or not ok
        lines.append(f"### {label}")
        lines.append(f"$ py -3 {' '.join(argv)}")
        lines.append(f"# 期望 exit={expect}  实际 exit={result.returncode}  "
                     f"{'PASS' if ok else 'FAIL'}")
        if result.stdout.strip():
            lines.append("--- stdout ---")
            lines.append(result.stdout.rstrip())
        if result.stderr.strip():
            lines.append("--- stderr ---")
            lines.append(result.stderr.rstrip())
        lines.append("")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"写入 {OUT.relative_to(ROOT).as_posix()}：{len(COMMANDS)} 条命令，"
          f"{'全部符合期望' if not failed else '有命令与期望不符'}")
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
