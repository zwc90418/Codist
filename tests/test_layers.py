"""T01 模块边界与 HEAD 快路径的可执行断言。"""

from __future__ import annotations

import ast
import importlib
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist.ledger_store import Ledger
from tests.test_ledger_split import seed


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src/codist"


def imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            found.add(node.module or "")
            found.update(f"{node.module + '.' if node.module else ''}{alias.name}" for alias in node.names)
    return found


class LayersTest(unittest.TestCase):
    def test_no_module_imports_ledger_cli(self) -> None:
        for directory in (SOURCE, ROOT / "tests"):
            for path in sorted(directory.rglob("*.py")):
                with self.subTest(path=path.relative_to(ROOT)):
                    self.assertFalse({"ledger", "codist.ledger"} & imports(path))

    def test_domain_does_not_depend_on_io_cli_or_filesystem(self) -> None:
        names = imports(SOURCE / "ledger_core.py")
        forbidden = {"ledger", "ledger_store", "pathlib", "os", "io", "shutil", "tempfile", "glob"}
        self.assertFalse({name.split('.')[0] for name in names} & forbidden)
        self.assertFalse({"codist.ledger", "codist.ledger_store"} & names)
        tree = ast.parse((SOURCE / "ledger_core.py").read_text(encoding="utf-8"))
        self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open" for node in ast.walk(tree)))

    def test_store_does_not_import_cli(self) -> None:
        self.assertFalse({"ledger", "codist.ledger"} & imports(SOURCE / "ledger_store.py"))

    def test_codes_only_imports_future(self) -> None:
        tree = ast.parse((SOURCE / "ledger_codes.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            self.assertFalse(isinstance(node, ast.Import))
            if isinstance(node, ast.ImportFrom):
                self.assertEqual(node.module, "__future__")

    def test_cli_does_not_reexport_legacy_symbols(self) -> None:
        cli = importlib.import_module("codist.ledger")
        for symbol in ("Ledger", "LedgerBusy", "LedgerError", "verify_events", "EVENT_TYPES"):
            self.assertFalse(hasattr(cli, symbol), symbol)

    def test_current_head_hit_uses_zero_full_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = seed(root)
            ledger = Ledger(root)
            with mock.patch.object(ledger, "_scan", wraps=ledger._scan) as scan, mock.patch.object(ledger, "_read_tail", wraps=ledger._read_tail) as tail:
                self.assertEqual(ledger.last(), expected[-1])
                self.assertEqual(scan.call_count, 0)
                self.assertEqual(tail.call_count, 1)
                ledger.append("loop.started", {"role": "supervisor", "id": "sup"}, {"kind": "system", "id": "loop"}, {"degraded": False})
                self.assertEqual(scan.call_count, 0)

    def test_archived_head_hit_uses_zero_full_reads(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = seed(root)
            ledger = Ledger(root)
            ledger.rotate()
            with mock.patch.object(ledger, "_scan", wraps=ledger._scan) as scan, mock.patch.object(ledger, "_read_tail", wraps=ledger._read_tail) as tail:
                self.assertEqual(ledger.last(), expected[-1])
                self.assertEqual(scan.call_count, 0)
                self.assertEqual(tail.call_count, 1)


if __name__ == "__main__":
    unittest.main()
