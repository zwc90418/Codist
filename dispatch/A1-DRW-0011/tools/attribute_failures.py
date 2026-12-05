"""Attribute the full-suite failures: run the failing tests on a rev1 working copy.

The real repo keeps rev2 (unregistered until the supervisor registers it).  This script
copies the *already copied* full-stage tree, restores ``drawings/DRW-0011.md`` from the
rev1 backup and removes ``reviews/DRW-0011.rev2.review.json``, then runs exactly the
tests that failed in the current tree.  A test that passes on rev1 but fails on rev2 is
attributable to the unregistered revision; a test that fails on both is pre-existing.

Run from the repo root::

    py dispatch/A1-DRW-0011/tools/attribute_failures.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FULL = Path(os.environ.get("TEMP", ".")) / "codist-drw11-full"
BASE = Path(os.environ.get("TEMP", ".")) / "codist-drw11-base-clean"
OUT = ROOT / "dispatch" / "A1-DRW-0011" / "run" / "baseline-attribution.out"
TESTS = (
    "tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings",
    "tests.test_cli_exit.CliExitTest.test_clean_copy_commands_succeed",
    "tests.test_code_capability_trace.BaselineMatchesEnumerationTest"
    ".test_infrastructure_claim_must_be_produced_by_that_task",
    "tests.test_code_capability_trace.RepoLevelRatchetTest"
    ".test_registered_drawing_infrastructure_claim_counts",
    "tests.test_contract_e2e.EightEntrypointsE2ETest.test_first_line_matches_entrypoint",
    "tests.test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green",
    "tests.test_drawing_arch_pin.IntegrationTest.test_registered_drawings_stay_clean",
    "tests.test_impact_prd_readonly.ReadonlyTest.test_candidates_write_nothing_and_are_deterministic",
    "tests.test_m5_integration.SevenEntrypointsTest.test_ep07_impact_prd_candidates",
    "tests.test_m5b_checks.Legacy.test_latest_registered_drawings_are_not_backscanned",
)


def _remove(path: Path) -> None:
    def clear(func, target, _exc):
        try:
            os.chmod(target, 0o777)
        except OSError:
            pass
        func(target)

    if path.exists():
        shutil.rmtree(path, onexc=clear)


def prepare() -> None:
    _remove(BASE)
    # Copy the real tree, not the full-stage copy: ``--stage full`` writes
    # ``drawings/DRW-0011.rev2.json`` and that projection would poison the baseline.
    shutil.copytree(ROOT, BASE, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
                    symlinks=True)
    backup = BASE / "dispatch" / "A1-DRW-0011" / "tools" / "DRW-0011.rev1.md.bak"
    shutil.copyfile(backup, BASE / "drawings" / "DRW-0011.md")
    record = BASE / "reviews" / "DRW-0011.rev2.review.json"
    if record.exists():
        record.unlink()


def run(cwd: Path, names: tuple[str, ...]) -> tuple[int, str]:
    env = dict(os.environ, PYTHONPATH=str(cwd / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    done = subprocess.run(
        [sys.executable, "-m", "unittest", "-v", *names],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=1200, check=False,
    )
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def main() -> int:
    prepare()
    code, output = run(BASE, TESTS)
    OUT.write_text(
        f"tree: {BASE} (drawings/DRW-0011.md restored to rev1; rev2 review record removed)\n"
        f"cmd: {{python}} -m unittest -v <10 failing tests>\n"
        f"exit: {code}\n"
        f"--- output ---\n{output}",
        encoding="utf-8",
        newline="\n",
    )
    verdicts = []
    for line in output.splitlines():
        if line.startswith(("ok ", "FAIL ", "ERROR ")):
            verdicts.append(line)
    print(f"exit={code}")
    for line in verdicts:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
