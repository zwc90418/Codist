"""层闭包与检查器上下文收据（DRW-0008/T05）。"""

from __future__ import annotations

import unittest

from codist import arch_layers, check_context

BLOCK = {
    "layers": [{"id": "domain"}, {"id": "io"}],
    "modules": [{"id": "m", "layer": "domain"}],
    "violations": [],
}


def codes(findings):
    return [item["code"] for item in findings]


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
        self.assertIn("E_ARCH_VIOLATION", codes(arch_layers.check(block)))

    def test_context_has_no_root(self) -> None:
        ctx = check_context.build(events=[{"seq": 1}])
        self.assertEqual(ctx["root"], None)
        self.assertEqual(ctx["events"], [{"seq": 1}])


if __name__ == "__main__":
    unittest.main()
