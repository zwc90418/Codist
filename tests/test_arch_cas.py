"""CAS 与 worker 守卫收据（DRW-0010/T02）。"""

from __future__ import annotations

import unittest

from codist import arch_cas


class CasTest(unittest.TestCase):
    def test_head_match_passes_and_conflict_raises(self) -> None:
        arch_cas.compare_head("h1", "h1")
        with self.assertRaises(arch_cas.CasConflict):
            arch_cas.compare_head("h1", "h2")

    def test_worker_append_is_rejected(self) -> None:
        with self.assertRaises(PermissionError):
            arch_cas.guard_append("worker")
        arch_cas.guard_append("validator")

    def test_digest_binds_head(self) -> None:
        self.assertNotEqual(arch_cas.evidence_digest(1, {"a": 1}),
                            arch_cas.evidence_digest(2, {"a": 1}))
        self.assertEqual(arch_cas.evidence_digest(1, {"a": 1}),
                         arch_cas.evidence_digest(1, {"a": 1}))


if __name__ == "__main__":
    unittest.main()
