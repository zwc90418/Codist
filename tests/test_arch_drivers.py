"""ARCH 驱动与层闭包收据（DRW-0008/T04、T05）。"""

from __future__ import annotations

import unittest

from codist import arch_drivers, arch_layers, check_context


def codes(findings):
    return [item["code"] for item in findings]


BLOCK = {
    "drivers": [
        {"id": "D1", "priority": 1, "scenario": "并发写", "budget": "100 写者 < 2s"},
        {"id": "D2", "priority": 2, "scenario": "恢复", "budget": "崩溃后 < 30s"},
    ],
    "conflict_rule": "安全优先于吞吐",
    "layers": [{"id": "domain"}, {"id": "io"}],
    "modules": [{"id": "m", "layer": "domain"}],
    "violations": [],
}


class DriverTest(unittest.TestCase):
    def test_valid(self) -> None:
        self.assertEqual(arch_drivers.check(BLOCK), [])

    def test_duplicate_priority_and_missing_budget(self) -> None:
        block = {"drivers": [{"id": "D1", "priority": 1, "scenario": "x", "budget": "b"},
                             {"id": "D2", "priority": 1, "scenario": "y", "budget": ""}],
                 "conflict_rule": "r"}
        found = codes(arch_drivers.check(block))
        self.assertIn("E_ARCH_PRIORITY", found)
        self.assertIn("E_ARCH_BUDGET", found)

    def test_missing_conflict_rule(self) -> None:
        block = dict(BLOCK)
        del block["conflict_rule"]
        self.assertIn("E_ARCH_CONFLICT_RULE", codes(arch_drivers.check(block)))

    def test_same_clock_same_bytes(self) -> None:
        self.assertEqual(arch_drivers.stable_view(BLOCK, "2026-11-02"),
                         arch_drivers.stable_view(BLOCK, "2026-11-02"))


class LayerTest(unittest.TestCase):
    def test_valid(self) -> None:
        self.assertEqual(arch_layers.check(BLOCK), [])

    def test_unknown_layer_and_duplicate(self) -> None:
        block = {"layers": [{"id": "domain"}],
                 "modules": [{"id": "m", "layer": "domain"}, {"id": "m", "layer": "nope"}]}
        found = codes(arch_layers.check(block))
        self.assertIn("E_ARCH_MODULE_DUPLICATE", found)
        self.assertIn("E_ARCH_LAYER_UNKNOWN", found)

    def test_violation_needs_owner_and_due(self) -> None:
        block = dict(BLOCK)
        block["violations"] = [{"module": "m"}]
        found = codes(arch_layers.check(block))
        self.assertIn("E_ARCH_VIOLATION", found)

    def test_context_has_no_root(self) -> None:
        ctx = check_context.build(events=[{"seq": 1}])
        self.assertEqual(ctx["root"], None)
        self.assertEqual(ctx["events"], [{"seq": 1}])


if __name__ == "__main__":
    unittest.main()
