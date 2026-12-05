"""T06/C-01 的 red 探针：``drawing#main`` 的结构损坏出口。

修前半账本上 ``drawing check`` 退 3「内部错误」或直接 traceback。实现之后它转成
退出 2 与首行 ``{code}: {detail}``——C-03 是它的绿灯收据（tests.test_cli_exit）。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[3]


class Probe(unittest.TestCase):
    def test_c1_drawing_half_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for directory in ("prd", "drawings", "docs", "ledger", "arch"):
                shutil.copytree(
                    ROOT / directory, root / directory,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
                )
            (Ledger(root).path).unlink()
            environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
            done = subprocess.run(
                [sys.executable, "-m", "codist.drawing", "check",
                 str(root / "drawings/DRW-0001.md"), "--root", str(root)],
                cwd=ROOT, env=environment, capture_output=True, text=True,
                encoding="utf-8", timeout=120, check=False,
            )
            self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
            self.assertNotIn("Traceback", done.stderr)
            first = done.stderr.splitlines()[0]
            self.assertTrue(first.startswith("E_SEGMENT_TAMPERED: "), first)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
