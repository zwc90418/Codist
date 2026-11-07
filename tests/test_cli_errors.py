"""AC-128 / T04：未知子命令与缺参数退出 2，且与 ``-m`` 一致。"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(module: str, args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


class ErrorExitTest(unittest.TestCase):
    def test_no_subcommand_exits_two(self) -> None:
        self.assertEqual(_run("codist", ()).returncode, 2)

    def test_unknown_subcommand_exits_two(self) -> None:
        self.assertEqual(_run("codist", ("nope",)).returncode, 2)

    def test_init_without_project_exits_two(self) -> None:
        self.assertEqual(_run("codist", ("init",)).returncode, 2)

    def test_init_with_extra_argument_exits_two(self) -> None:
        self.assertEqual(_run("codist", ("init", "demo", "extra")).returncode, 2)

    def test_prd_confirm_missing_file_exits_two(self) -> None:
        unified = _run("codist", ("prd", "confirm", "missing.md"))
        direct = _run("codist.prd", ("confirm", "missing.md"))
        self.assertEqual(unified.returncode, 2)
        self.assertEqual(unified.returncode, direct.returncode)
        self.assertIn("E_INPUT", unified.stderr)

    def test_impact_candidates_missing_file_exits_two(self) -> None:
        unified = _run("codist", ("impact", "prd-candidates", "missing.md"))
        direct = _run("codist.impact", ("prd-candidates", "missing.md"))
        self.assertEqual(unified.returncode, 2)
        self.assertEqual(unified.returncode, direct.returncode)

    def test_next_bad_flag_exits_two_on_both_routes(self) -> None:
        unified = _run("codist", ("next", "--bad-flag"))
        direct = _run("codist.next", ("--bad-flag",))
        self.assertEqual(unified.returncode, 2)
        self.assertEqual(unified.returncode, direct.returncode)

    def test_prd_confirm_without_file_exits_two(self) -> None:
        unified = _run("codist", ("prd", "confirm"))
        direct = _run("codist.prd", ("confirm",))
        self.assertEqual(unified.returncode, 2, unified.stderr)
        self.assertEqual(unified.returncode, direct.returncode)

    def test_prd_usage_error_is_two_on_both_routes(self) -> None:
        for args in ((), ("nope",), ("check",)):
            unified = _run("codist", ("prd", *args))
            direct = _run("codist.prd", args)
            self.assertEqual(unified.returncode, 2, (args, unified.stderr))
            self.assertEqual(unified.returncode, direct.returncode)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
