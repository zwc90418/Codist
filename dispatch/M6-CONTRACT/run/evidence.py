"""M6-CONTRACT 证据运行器（工具追加 gates.log，人工不写精确时刻）。

用法：``py dispatch/M6-CONTRACT/run/evidence.py``

每个步骤把子进程的 stdout/stderr **原样字节**写进 ``run/NN-*.out``，再按
``NN name exit=<code> out=<path> sha256=<64 位> cmd=<命令>`` 追加到 ``run/gates.log``。
``gates.log`` 只由本脚本追加；需要补记时由人写 ``ANNOTATION ...`` 行。
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "dispatch" / "M6-CONTRACT" / "run"
GATES = RUN / "gates.log"

#: (编号, 名字, 命令, 预期退出码)
STEPS: tuple[tuple[str, str, tuple[str, ...], int], ...] = (
    ("01", "prd-check", ("py", "-m", "codist.prd", "check", "prd/PRD-0001.md"), 0),
    ("02", "prd-strict", ("py", "-m", "codist.prd", "check", "prd/PRD-0001.md", "--strict"), 2),
    ("03", "baseline-tests", ("py", "-m", "unittest", "tests.test_prd_contract_baseline", "-v"), 0),
    ("04", "manual-policy", ("py", "-m", "unittest", "tests.test_m5b_checks.ManualPolicy", "-v"), 0),
    ("05", "unittest-all", ("py", "-m", "unittest", "discover", "-s", "tests", "-t", "."), 0),
    ("06", "drawing", ("py", "-m", "codist.drawing", "check", "drawings/DRW-0016.md", "--stage", "list"), 0),
    ("07", "plan", ("py", "-m", "codist.plan", "--check"), 0),
    ("08", "claims", ("py", "-m", "codist.claims", "check"), 0),
    ("09", "registry", ("py", "-m", "codist.drawing", "registry", "rebuild", "--check"), 0),
    ("10", "review-debt", ("py", "-m", "codist.review_debt", "check"), 0),
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    selected = set(argv or [])
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    RUN.mkdir(parents=True, exist_ok=True)
    header = (
        "ANNOTATION base=dispatch/M6-CONTRACT; env PYTHONPATH=src "
        "PYTHONIOENCODING=utf-8; runner=run/evidence.py"
    )
    if not GATES.exists():
        GATES.write_text(header + "\n", encoding="utf-8", newline="\n")
    lines: list[str] = []
    failures: list[str] = []
    for number, name, command, expected in STEPS:
        if selected and number not in selected and name not in selected:
            continue
        out = RUN / f"{number}-{name}.out"
        with out.open("wb") as handle:
            done = subprocess.run(
                list(command), cwd=ROOT, env=env, stdout=handle,
                stderr=subprocess.STDOUT, check=False,
            )
        digest = sha256(out)
        line = (
            f"{number} {name} exit={done.returncode} out=run/{out.name} "
            f"sha256={digest} cmd={' '.join(command)}"
        )
        lines.append(line)
        if done.returncode != expected:
            failures.append(f"{line}（预期 {expected}）")
        print(line)
    if lines:
        with GATES.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write("\n".join(lines) + "\n")
    if failures:
        print("FAILED:", *failures, sep="\n  ", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
