"""AC-127 / T03：重复 init 不改已有文件、不写账本事件。"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from codist import bootstrap
from codist.__main__ import main as cli_main


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


class InitIdempotentTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_second_run_changes_no_bytes(self) -> None:
        first = bootstrap.init_skeleton(self.root, "demo")
        before = _snapshot(self.root)
        second = bootstrap.init_skeleton(self.root, "demo")
        self.assertEqual(_snapshot(self.root), before)
        self.assertFalse(second["created"])
        self.assertEqual(second["created_directories"], [])
        self.assertTrue(first["files"][0]["created"])

    def test_existing_files_are_not_overwritten(self) -> None:
        (self.root / "prd").mkdir()
        (self.root / "prd" / "keep.md").write_text("已有内容\n", encoding="utf-8")
        (self.root / "OWNERS.json").write_text('{"schema":"custom"}\n', encoding="utf-8")
        before = _snapshot(self.root)
        bootstrap.init_skeleton(self.root, "demo")
        self.assertEqual(_snapshot(self.root), before)

    def test_init_writes_no_ledger_event(self) -> None:
        bootstrap.init_skeleton(self.root, "demo")
        ledger = self.root / "ledger"
        self.assertTrue(ledger.is_dir())
        self.assertEqual(list(ledger.iterdir()), [])

    def test_cli_init_is_idempotent(self) -> None:
        import os

        current = os.getcwd()
        try:
            os.chdir(self.root)
            self.assertEqual(cli_main(("init", "demo")), 0)
            before = _snapshot(self.root)
            self.assertEqual(cli_main(("init", "demo")), 0)
        finally:
            os.chdir(current)
        self.assertEqual(_snapshot(self.root), before)
        self.assertEqual(list((self.root / "ledger").iterdir()), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
