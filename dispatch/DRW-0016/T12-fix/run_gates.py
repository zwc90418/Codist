"""DRW-0016/T12-fix 证据运行器：只追加 ``run/gates.log``（``out=`` + sha256）。

用法（在仓库根）::

    py dispatch/DRW-0016/T12-fix/run_gates.py

01 在 ``%TEMP%\\t12fix-copy`` 的**整仓副本**里跑（``prd confirm --resign`` 会写账本，
禁止在真实仓库根执行）；其余命令在仓库根跑，且 02 的 ``--root`` 指向夹具根。
``gates.log`` 只记 ``cmd / exit / expect / out / sha256``，不写精确时刻。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = Path(__file__).resolve().parent / "run"
COPY = Path(tempfile.gettempdir()) / "t12fix-copy"
FIXTURE_ROOT = "tests/fixtures/review/p2-debt/closed"

#: (编号, 文件名, argv, 期望退出码, 是否在副本里跑)
COMMANDS: list[tuple[str, str, list[str], int, bool]] = [
    ("02", "fixture-closure",
     ["-m", "codist.closure", "check", "--milestone", "M6", "--root", FIXTURE_ROOT],
     0, False),
    ("90", "unittest-all", ["-m", "unittest", "discover", "-s", "tests", "-t", "."],
     0, False),
    ("91", "plan", ["-m", "codist.plan", "--check"], 0, False),
    ("92", "claims", ["-m", "codist.claims", "check"], 0, False),
    ("93", "registry", ["-m", "codist.drawing", "registry", "rebuild", "--check"],
     0, False),
    ("94", "prd", ["-m", "codist.prd", "check", "prd/PRD-0001.md"], 0, False),
    ("95", "review-debt", ["-m", "codist.review_debt", "check"], 0, False),
    ("96", "doctor", ["-m", "codist.doctor", "--skills"], 0, False),
]

RESIGN_CMD = ["-m", "codist.prd", "confirm", "--resign",
              "tests/fixtures/audit/resign/PRD-0001.md"]


def _environment() -> dict[str, str]:
    return dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
                PYTHONUTF8="1")


def _prepare_copy() -> None:
    """整仓副本（去掉 .git/__pycache__），保证 01 每次从同一初始状态复跑。"""
    if COPY.exists():
        shutil.rmtree(COPY)
    shutil.copytree(
        ROOT, COPY,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".lock"),
    )


def _ledger_events(copy: Path) -> list[dict]:
    events: list[dict] = []
    for path in sorted((copy / "ledger").rglob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


def _run_resign() -> tuple[int, bytes]:
    """在副本根跑 ``prd confirm --resign``，并把副本账本新增事件贴进收据。"""
    _prepare_copy()
    before = _ledger_events(COPY)
    max_seq = max((int(event.get("seq", 0)) for event in before), default=0)
    completed = subprocess.run(
        [sys.executable, *RESIGN_CMD], cwd=COPY, env=_environment(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300, check=False,
    )
    after = _ledger_events(COPY)
    added = [event for event in after if int(event.get("seq", 0)) > max_seq]
    if completed.returncode == 0 and (
        len(added) != 1 or added[0].get("type") != "prd.resigned"
    ):
        raise RuntimeError(
            f"副本账本新增事件不是唯一一条 prd.resigned：{added!r}")
    header = (
        f"# 取自 {COPY} 副本（整仓复制；真实仓库根未执行，resign 会写账本）\n"
        f"# cwd: {COPY}\n"
        f"# cmd: py {' '.join(RESIGN_CMD)}\n"
        f"# exit: {completed.returncode}\n"
    ).encode("utf-8")
    footer_lines = [
        "",
        f"# --- 副本账本新增事件（tool-appended；before_seq={max_seq} "
        f"after_seq={max((int(e.get('seq', 0)) for e in after), default=0)}）---",
    ]
    footer_lines.extend(json.dumps(event, ensure_ascii=False, sort_keys=True)
                        for event in added)
    body = header + completed.stdout
    if not body.endswith(b"\n"):
        body += b"\n"
    body += ("\n".join(footer_lines) + "\n").encode("utf-8")
    return completed.returncode, body


def _run(argv: list[str], cwd: Path) -> tuple[int, bytes]:
    completed = subprocess.run(
        [sys.executable, *argv], cwd=cwd, env=_environment(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=2400, check=False,
    )
    return completed.returncode, completed.stdout


def _record(display: str, code: int, expected: int, output: Path,
            payload: bytes) -> bool:
    output.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    line = (
        f"cmd: {display}\texit={code}\texpect={expected}\t"
        f"out=run/{output.name}\tsha256={digest}"
    )
    print(line)
    with (RUN / "gates.log").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    return code == expected


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    code, payload = _run_resign()
    if not _record(
        "py -m codist.prd confirm --resign "
        "tests/fixtures/audit/resign/PRD-0001.md",
        code, 0, RUN / "01-resign.out", payload,
    ):
        failures.append(f"01-resign: exit {code} != 0")
    for number, name, argv, expected, in_copy in COMMANDS:
        cwd = COPY if in_copy else ROOT
        code, payload = _run(argv, cwd)
        if not _record(f"py {' '.join(argv)}", code, expected,
                       RUN / f"{number}-{name}.out", payload):
            failures.append(f"{number}-{name}: exit {code} != {expected}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
