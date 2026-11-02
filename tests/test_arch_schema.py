"""ARCH schema/模型的最小收据（DRW-0008/T01）。"""

from __future__ import annotations

import json
import unittest

from codist import arch_model, arch_schema

SAMPLE = {
    "schema": "codist/arch@1",
    "arch_id": "ARCH-0001",
    "revision": 1,
    "title": "样例",
    "components": [{"id": "core"}, {"id": "entry"}],
    "layers": [{"id": "domain"}, {"id": "io"}, {"id": "cli"}],
    "modules": [
        {"id": "arch_schema", "component": "core", "layer": "domain"},
        {"id": "arch", "component": "entry", "layer": "cli"},
    ],
    "drivers": [{"id": "D1"}],
    "adrs": [{"id": "ADR-001"}],
}


def codes(findings):
    return [item["code"] for item in findings]


class SchemaTest(unittest.TestCase):
    def test_parse_and_validate(self) -> None:
        text = "# x\n\n```codist-arch\n" + json.dumps(SAMPLE) + "\n```\n"
        block, findings = arch_schema.parse(text)
        self.assertEqual(findings, [])
        self.assertEqual(arch_schema.validate(block), [])

    def test_missing_block(self) -> None:
        block, findings = arch_schema.parse("# 没有机器块\n")
        self.assertIsNone(block)
        self.assertEqual(codes(findings), ["E_ARCH_BLOCK_MISSING"])

    def test_missing_field_and_bad_id(self) -> None:
        block = dict(SAMPLE)
        del block["drivers"]
        block["arch_id"] = "ARCH-1"
        found = codes(arch_schema.validate(block))
        self.assertIn("E_ARCH_FIELD_MISSING", found)
        self.assertIn("E_ARCH_ID", found)

    def test_mapping_ok_and_violations(self) -> None:
        self.assertEqual(arch_model.check(SAMPLE), [])
        bad = dict(SAMPLE)
        bad["modules"] = [
            {"id": "a", "component": "missing", "layer": "domain"},
            {"id": "a", "component": "core", "layer": "domain"},
            {"id": "b", "component": "core", "layer": "nope"},
        ]
        found = codes(arch_model.check(bad))
        self.assertIn("E_ARCH_COMPONENT_UNKNOWN", found)
        self.assertIn("E_ARCH_MODULE_DUPLICATE", found)
        self.assertIn("E_ARCH_LAYER_UNKNOWN", found)


if __name__ == "__main__":
    unittest.main()
