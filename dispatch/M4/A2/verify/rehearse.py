"""督导复演：在临时副本里把 A2 候选提升、注册、确认并跑全门禁 + 全量。

不碰真实仓库的 ledger/**；只读真实仓库，写只发生在 %TEMP% 与 dispatch/M4/A2/verify/。
用法：py -3 dispatch/M4/A2/verify/rehearse.py [--full-suite]
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOG_DIR = ROOT / "dispatch" / "M4" / "A2" / "verify"
ARCH_CANDIDATE = ROOT / "dispatch" / "M4" / "A2" / "ARCH-0001.rev4.md"
DRAFT_CANDIDATE = ROOT / "dispatch" / "M4" / "A2" / "MILESTONES.rev10.draft.md"


def log(lines: list[str], text: str) -> None:
    print(text)
    lines.append(text)


def run(lines: list[str], root: Path, argv: list[str], *, expect: int = 0) -> bool:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    started = time.monotonic()
    done = subprocess.run(argv, cwd=str(root), env=env, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", timeout=1800)
    elapsed = time.monotonic() - started
    status = "OK" if done.returncode == expect else f"FAIL(expect {expect})"
    log(lines, f"\n$ {' '.join(argv)}  [{status} exit={done.returncode} {elapsed:.1f}s]")
    tail = (done.stdout or "") + (("\n--stderr--\n" + done.stderr) if done.stderr else "")
    log(lines, tail.strip()[-4000:])
    return done.returncode == expect


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--full-suite", action="store_true", help="run unittest discover (slow)")
    parser.add_argument("--keep", action="store_true", help="keep the temporary copy")
    args = parser.parse_args()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%S")
    log_path = LOG_DIR / f"rehearse-{stamp}.txt"
    lines: list[str] = []
    log(lines, f"# supervisor rehearsal {stamp}")
    log(lines, f"root={ROOT}")
    log(lines, f"arch_candidate={ARCH_CANDIDATE} sha256={_sha(ARCH_CANDIDATE)}")
    log(lines, f"draft_candidate={DRAFT_CANDIDATE} sha256={_sha(DRAFT_CANDIDATE)}")

    temp = tempfile.mkdtemp(prefix="codist-rehearse-")
    copy = Path(temp) / "root"
    log(lines, f"copy -> {copy}")
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(
        ".git", "__pycache__", ".pytest_cache", "*.lock"))
    shutil.copyfile(ARCH_CANDIDATE, copy / "arch" / "ARCH-0001.md")
    shutil.copyfile(DRAFT_CANDIDATE, copy / "docs" / "MILESTONES.draft.md")

    ok = True
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.arch", "check", "arch/ARCH-0001.md"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.arch", "register", "arch/ARCH-0001.md"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.milestones", "confirm",
                            "docs/MILESTONES.draft.md"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.arch", "check", "arch/ARCH-0001.md"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.milestones", "check"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.plan", "--check"])
    drawings = sorted((copy / "drawings").glob("DRW-*.md"))
    for drawing in drawings:
        ok &= run(lines, copy, ["py", "-3", "-m", "codist.drawing", "check",
                                "--stage", "list", str(drawing.relative_to(copy))])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.prd_revision", "scan"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.claims", "check", "--strict"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.sources", "check"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.sources", "check",
                            "--prd", "prd/PRD-0001.md"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.ledger", "verify", "--full"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.impact", "status"])
    ok &= run(lines, copy, ["py", "-3", "-m", "codist.review_debt", "check"])
    if args.full_suite:
        ok &= run(lines, copy, ["py", "-3", "-m", "unittest", "discover", "-s", "tests", "-t", "."])
    ledger_count = sum(1 for _ in (copy / "ledger" / "current.jsonl").open(encoding="utf-8"))
    log(lines, f"\ntemp ledger events={ledger_count} (expect 172)")
    ok &= ledger_count == 172
    real_ledger = sum(1 for _ in (ROOT / "ledger" / "current.jsonl").open(encoding="utf-8"))
    log(lines, f"real ledger events={real_ledger} (must stay 170)")
    ok &= real_ledger == 170
    log(lines, f"\nRESULT {'PASS' if ok else 'FAIL'}")
    log_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"log: {log_path}")
    if not args.keep:
        shutil.rmtree(temp, ignore_errors=True)
    return 0 if ok else 1


def _sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
