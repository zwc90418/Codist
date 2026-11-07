"""AC-126 / T02：预检只读与确定性排序。"""

from __future__ import annotations

import hashlib
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from codist import next as next_cli

ROOT = Path(__file__).resolve().parents[1]


def _snapshot(root: Path) -> dict[str, str]:
    files = [
        root / "prd" / "REGISTRY.json",
        root / "drawings" / "REGISTRY.json",
    ]
    ledger = [
        path
        for path in sorted((root / "ledger").rglob("*"))
        if path.is_file()
    ]
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in [*files, *ledger]
        if path.is_file()
    }


def _run_json(root: Path) -> dict:
    buffer = io.StringIO()
    current = os.getcwd()
    try:
        os.chdir(root)
        with redirect_stdout(buffer):
            code = next_cli.main(("--preflight", "--json"))
    finally:
        os.chdir(current)
    assert code == 0, buffer.getvalue()
    return json.loads(buffer.getvalue())


class PreflightReadonlyTest(unittest.TestCase):
    def test_preflight_does_not_write_ledger_or_registries(self) -> None:
        before = _snapshot(ROOT)
        before_root = sorted(path.name for path in ROOT.iterdir())
        first = _run_json(ROOT)
        second = _run_json(ROOT)
        self.assertEqual(first, second)
        self.assertEqual(_snapshot(ROOT), before)
        self.assertEqual(sorted(path.name for path in ROOT.iterdir()), before_root)

    def test_missing_entries_are_sorted_by_kind_and_object(self) -> None:
        document = _run_json(ROOT)
        missing = document["missing"]
        keys = [(item["kind"], item["object"], item["reason"]) for item in missing]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(list(document), sorted(document))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
