"""把只读门禁的输出与退出码写进 gates.log（UTF-8，逐条带 exit）。"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(r"F:\codist")
OUT = ROOT / "dispatch" / "PRD-REV31" / "gates.log"

COMMANDS = [
    ("prd check --stage list", ["-m", "codist.prd", "check", "prd/PRD-0001.md", "--stage", "list"]),
    ("sources check", ["-m", "codist.sources", "check"]),
    ("claims check --strict", ["-m", "codist.claims", "check", "--strict"]),
    ("impact check", ["-m", "codist.impact", "check"]),
    ("portability check --all", ["-m", "codist.portability", "check", "--all"]),
    ("prd_revision scan --root .", ["-m", "codist.prd_revision", "scan", "--root", "."]),
]


def main() -> None:
    env = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
    lines: list[str] = []
    for label, args in COMMANDS:
        result = subprocess.run(
            [sys.executable, *args], cwd=ROOT, env=env,
            capture_output=True, text=True, encoding="utf-8", timeout=300, check=False,
        )
        lines.append(f"### {label}")
        lines.append(f"exit={result.returncode}")
        lines.append(result.stdout.rstrip("\n"))
        if result.stderr.strip():
            lines.append("--- stderr ---")
            lines.append(result.stderr.rstrip("\n"))
        lines.append("")
    OUT.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("wrote", OUT.name, "bytes", OUT.stat().st_size)


if __name__ == "__main__":
    main()
