"""AC-127 / T03：空目录骨架与 OWNERS 初表。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import bootstrap


class SkeletonTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_empty_directory_gets_the_full_skeleton(self) -> None:
        result = bootstrap.init_skeleton(self.root, "demo")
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
            self.assertTrue((self.root / relative).is_dir(), relative)
        owners = self.root / "OWNERS.json"
        self.assertTrue(owners.is_file())
        self.assertGreater(owners.stat().st_size, 0)
        data = json.loads(owners.read_text(encoding="utf-8"))
        self.assertEqual(data, {"schema": "codist/owners@1", "entries": []})
        self.assertEqual(result["project"], "demo")
        self.assertTrue(result["created"])
        self.assertEqual(result["created_directories"], result["directories"])

    def test_project_name_is_not_hardcoded(self) -> None:
        bootstrap.init_skeleton(self.root, "another-project")
        self.assertTrue((self.root / "reqdiscuss" / "another-project").is_dir())

    def test_illegal_project_name_is_rejected_before_writing(self) -> None:
        for name in ("", "..", "a/b", "a\\b", " demo", "-demo"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    bootstrap.init_skeleton(self.root, name)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_owners_content_is_canonical_and_lf_terminated(self) -> None:
        bootstrap.init_skeleton(self.root, "demo")
        raw = (self.root / "OWNERS.json").read_bytes()
        self.assertTrue(raw.endswith(b"\n"))
        self.assertNotIn(b"\r\n", raw)
        self.assertIn(b'"schema": "codist/owners@1"', raw)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
