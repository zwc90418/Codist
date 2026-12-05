"""Contract tests for the ARCH check CLI's split JSON report."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory

from tests.support import ROOT
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry


def run_check(path: Path, root: Path, *flags: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "codist.arch", "check", str(path),
         "--root", str(root), *flags],
        capture_output=True, check=False,
    )


class ArchCliJsonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(TemporaryDirectory()))
        write_prd_registry(self.root)
        self.block = deepcopy(SAMPLE)
        self.block.pop("confirmation")

    def run_fixture(self, *flags: str) -> subprocess.CompletedProcess[bytes]:
        result = run_check(write_arch(self.root, self.block), self.root, *flags)
        self.assertEqual(result.stderr, b"")
        return result

    def test_cold_import_does_not_load_clock(self) -> None:
        result = subprocess.run(
            [sys.executable, "-c", "import sys, codist.arch; assert 'codist.clock' not in sys.modules"],
            capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))

    def test_cold_check_reports_broken_clock_in_both_formats(self) -> None:
        package = self.root / "src/codist"
        copytree(ROOT / "src/codist", package, ignore=ignore_patterns("__pycache__"))
        env = dict(os.environ, PYTHONPATH=str(package.parent))
        clock = package / "clock.py"
        clock.unlink()
        for state in ("missing", "invalid syntax"):
            if state == "invalid syntax":
                clock.write_bytes(b"def broken(\n")
            for flags in ((), ("--json",)):
                with self.subTest(state=state, flags=flags):
                    result = subprocess.run(
                        [sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "unused.md", *flags],
                        cwd=self.root, env=env, capture_output=True, check=False,
                    )
                    self.assertEqual(result.stderr, b"")
                    self.assertEqual(result.returncode, 2)
                    if flags:
                        report = json.loads(result.stdout)
                        [finding] = report["findings"]
                        self.assertEqual(finding["code"], "E_ARCH_CLOCK_STRUCTURE")
                        self.assertEqual(finding["path"], "src/codist/clock.py")
                        self.assertEqual(finding["severity"], "block")
                        self.assertTrue(finding["message"])
                        self.assertEqual(report["warnings"], [])
                    else:
                        self.assertTrue(result.stdout.startswith(b"E_ARCH_CLOCK_STRUCTURE src/codist/clock.py:"))

    def test_valid_arch_outputs_exact_json_keys(self) -> None:
        result = self.run_fixture("--json")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"arch.line_limit": 400, "findings": [], "warnings": []})

    def test_uncalibrated_budget_warns_without_blocking(self) -> None:
        self.block["drivers"][0]["calibrated"] = False
        result = self.run_fixture("--json")
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report["findings"], [])
        self.assertEqual([row["code"] for row in report["warnings"]],
                         ["W_ARCH_BUDGET_UNCALIBRATED"])

    def test_missing_priority_blocks_without_mixing_warnings(self) -> None:
        driver = self.block["drivers"][0]
        driver.pop("priority")
        driver["calibrated"] = False
        result = self.run_fixture("--json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual([row["code"] for row in report["findings"]], ["E_ARCH_DRIVER"])
        self.assertEqual([row["code"] for row in report["warnings"]],
                         ["W_ARCH_BUDGET_UNCALIBRATED"])

    def test_text_prints_warnings_after_findings(self) -> None:
        driver = self.block["drivers"][0]
        driver.pop("priority")
        driver["calibrated"] = False
        result = self.run_fixture()
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stdout.splitlines()[0].startswith(b"E_ARCH_DRIVER "))
        self.assertTrue(result.stdout.splitlines()[-1].startswith(b"W_ARCH_BUDGET_UNCALIBRATED "))

    def assert_register_text_warns(self, *, blocked: bool) -> None:
        block = deepcopy(SAMPLE)
        block["drivers"][0]["calibrated"] = False
        if blocked:
            del block["drivers"][0]["priority"]
        path = write_arch(self.root, block)
        result = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "codist.arch", "register", str(path),
             "--root", str(self.root), "--no-placeholder"], capture_output=True, check=False,
        )
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 2 if blocked else 0, result.stdout.decode("utf-8"))
        expected = "E_ARCH_DRIVER " if blocked else "已注册 "
        self.assertTrue(result.stdout.decode("utf-8").startswith(expected))
        self.assertTrue(any(line.startswith(b"W_ARCH_BUDGET_UNCALIBRATED ")
                            for line in result.stdout.splitlines()))

    def test_register_text_keeps_warning_on_success(self) -> None:
        self.assert_register_text_warns(blocked=False)

    def test_register_text_keeps_warning_on_failure(self) -> None:
        self.assert_register_text_warns(blocked=True)

    def test_placeholder_still_blocks_in_text_and_json(self) -> None:
        text = self.run_fixture("--placeholder")
        self.assertEqual(text.returncode, 2)
        self.assertTrue(text.stdout.startswith(b"E_PLACEHOLDER_MISSING "))
        result = self.run_fixture("--placeholder", "--json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual([row["code"] for row in report["findings"]], ["E_PLACEHOLDER_MISSING"])
        self.assertEqual(report["warnings"], [])

    def test_repeated_json_stdout_is_byte_identical(self) -> None:
        self.block["drivers"][0]["calibrated"] = False
        path = write_arch(self.root, self.block)
        first = run_check(path, self.root, "--json")
        second = run_check(path, self.root, "--json")
        self.assertEqual((first.returncode, second.returncode), (0, 0))
        self.assertEqual(first.stdout, second.stdout)
