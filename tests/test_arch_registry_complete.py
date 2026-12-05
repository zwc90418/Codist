"""注册了 ARCH 却没重建投影时，本测试会变红；这是预期的防回归信号。

修复方式：在仓库根运行 ``python -m codist.arch rebuild`` 并提交 registry。
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from codist import arch_snapshot
from codist.ledger_store import Ledger


ROOT = Path(__file__).resolve().parents[1]
REBUILD_HINT = "运行 python -m codist.arch rebuild 并提交 arch/REGISTRY.json"


class ArchRegistryCompleteTest(unittest.TestCase):
    def test_registry_matches_all_registered_revisions(self) -> None:
        projection = arch_snapshot.rebuild(ROOT, Ledger(ROOT).verified_events(), dry_run=True)
        self.assertTrue(projection["ok"], projection["findings"])

        expected = projection["registry"]["archs"]
        actual = json.loads((ROOT / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))["archs"]
        self.assertEqual(len(actual), len(expected), REBUILD_HINT)
        self.assertListEqual(actual, expected, REBUILD_HINT)
