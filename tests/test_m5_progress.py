"""T08 / M5 集成：临时副本内 ``plan --write`` 再生后 ``--check`` 一致。"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp")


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
        timeout=300,
        check=False,
    )


class ProgressRegenerationTest(unittest.TestCase):
    def test_write_then_check_matches_real_progress(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-m5-plan-") as name:
            root = Path(name) / "repo"
            root.mkdir()
            (root / "prd").mkdir()
            for path in (ROOT / "prd").glob("*.md"):
                shutil.copy2(path, root / "prd" / path.name)
            shutil.copy2(ROOT / "prd" / "REGISTRY.json", root / "prd" / "REGISTRY.json")
            (root / "drawings").mkdir()
            for path in (ROOT / "drawings").glob("*.md"):
                shutil.copy2(path, root / "drawings" / path.name)
            shutil.copy2(
                ROOT / "drawings" / "REGISTRY.json",
                root / "drawings" / "REGISTRY.json",
            )
            (root / "docs").mkdir()
            shutil.copy2(
                ROOT / "docs" / "plan.milestones.json",
                root / "docs" / "plan.milestones.json",
            )
            shutil.copytree(ROOT / "ledger", root / "ledger", ignore=IGNORE)

            wrote = _run(("-m", "codist.plan", "--write"), root)
            self.assertEqual(wrote.returncode, 0, wrote.stdout + wrote.stderr)
            generated = root / "docs" / "PROGRESS.md"
            self.assertTrue(generated.is_file())
            checked = _run(("-m", "codist.plan", "--check"), root)
            self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
            self.assertIn("与派生结果一致", checked.stdout)
            self.assertEqual(generated.read_bytes(), (ROOT / "docs" / "PROGRESS.md").read_bytes())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
