"""ARCH 收口 e2e：注册、CAS、评审、重建串一遍（DRW-0010/T04）。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_cas, arch_register, arch_review, arch_truth
from codist.ledger_store import Ledger

BLOCK = {
    "schema": "codist/arch@1", "arch_id": "ARCH-0002", "revision": 1, "title": "e2e",
    "components": [{"id": "core"}], "layers": [{"id": "domain"}],
    "modules": [{"id": "m", "component": "core", "layer": "domain"}],
    "drivers": [{"id": "D1", "priority": 1, "scenario": "s", "budget": "b"}],
    "conflict_rule": "安全优先",
    "adrs": [{"gap": "g", "options": "o", "decision": "d", "owner": "op",
              "revisit": "当并发 > 100 时重审"}],
    "current_state": [{"claim": "c", "evidence": [{"path": "x.py", "line": 1}]}],
}


class E2ETest(unittest.TestCase):
    def test_register_cas_review_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "x.py").write_text("x\n", encoding="utf-8")
            path = root / "ARCH-0002.md"
            path.write_text("```codist-arch\n" + json.dumps(BLOCK) + "\n```\n", encoding="utf-8")
            result = arch_register.register_file(path, root)
            self.assertTrue(result["ok"], result)
            events = Ledger(root).verified_events()
            rebuilt = arch_truth.rebuild(events, {result["arch_hash"]: BLOCK, "orphan": {}})
            self.assertIn(result["arch_hash"], rebuilt["kept"])
            self.assertEqual(rebuilt["orphans"], ["orphan"])
            with self.assertRaises(arch_cas.CasConflict):
                arch_cas.compare_head("a", "b")
            self.assertEqual(arch_review.check_adrs(BLOCK), [])


if __name__ == "__main__":
    unittest.main()
