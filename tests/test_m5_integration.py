"""T08 / M5 集成：七个入口 e2e（写盘步骤只在临时副本里跑）。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(args: tuple[str, ...], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        check=False,
    )


class SevenEntrypointsTest(unittest.TestCase):
    def test_ep01_next(self) -> None:
        result = _run(("-m", "codist.next"), ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("阶段:", result.stdout)
        self.assertIn("建议动作:", result.stdout)

    def test_ep02_next_preflight_json(self) -> None:
        result = _run(("-m", "codist", "next", "--preflight", "--json"), ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        document = json.loads(result.stdout)
        self.assertEqual(document["schema"], "codist/next-preflight@1")
        self.assertIn("stage", document)
        self.assertIn("missing", document)
        self.assertIn("blocked_by", document)

    def test_ep03_init_in_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            result = _run(("-m", "codist", "init", "demo"), root)
            self.assertEqual(result.returncode, 0, result.stderr)
            for relative in (
                "prd",
                "arch",
                "drawings",
                "docs",
                "reviews",
                "dispatch",
                "ledger",
                "reqdiscuss/demo",
            ):
                self.assertTrue((root / relative).is_dir(), relative)
            self.assertTrue((root / "OWNERS.json").is_file())
            self.assertEqual(list((root / "ledger").iterdir()), [])

    def test_ep04_help(self) -> None:
        result = _run(("-m", "codist", "--help"), ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)
        for token in ("init", "next", "prd", "claims", "impact"):
            self.assertIn(token, result.stdout)

    def test_ep05_prd_confirm_in_temp_copy(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "prd").mkdir()
            source = ROOT / "prd" / "PRD-0001.md"
            shutil.copy2(source, root / "prd" / "PRD-0001.md")
            before = (root / "prd" / "PRD-0001.md").read_bytes()
            result = _run(("-m", "codist", "prd", "confirm", "prd/PRD-0001.md"), root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((root / "prd" / "PRD-0001.md").read_bytes(), before)

    def test_ep06_claims_init_write_in_temp_copy(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            shutil.copytree(
                ROOT / "reqdiscuss" / "codist",
                root / "reqdiscuss" / "codist",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
            target = root / "reqdiscuss" / "codist" / "claims.json"
            before = target.read_bytes()
            result = _run(("-m", "codist.claims", "init", "--write"), root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(target.read_bytes(), before)
            self.assertIn("未改动", result.stdout)

    def test_ep07_impact_prd_candidates(self) -> None:
        result = _run(
            ("-m", "codist.impact", "prd-candidates", "prd/PRD-0001.md"), ROOT
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PRD 候选集", result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
