"""ARCH schema/模型的最小收据（DRW-0008/T01；A4 升 ``@2``）。"""

from __future__ import annotations

import json
import unittest

from codist import arch_model, arch_schema

PRD_HASH = "f" * 64
PRD = {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH}

SAMPLE = {
    "schema": "codist/arch@2",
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
    "prd": PRD,
}

LEGACY = {key: value for key, value in SAMPLE.items() if key != "prd"}
LEGACY["schema"] = "codist/arch@1"


def codes(findings):
    return [item["code"] for item in findings]


def entries(*pairs):
    return [{"prd_id": prd_id, "revision": rev, "prd_hash": digest} for prd_id, rev, digest in pairs]


class SchemaTest(unittest.TestCase):
    def test_parse_and_validate_at2(self) -> None:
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

    def test_missing_prd_is_rejected(self) -> None:
        block = {key: value for key, value in SAMPLE.items() if key != "prd"}
        found = arch_schema.validate(block)
        self.assertIn("E_ARCH_FIELD_MISSING", [item["code"] for item in found
                                               if item["path"] == "/prd"])

    def test_bad_prd_shape_is_rejected(self) -> None:
        for prd in (
            {"id": "PRD-1", "rev": 17, "hash": PRD_HASH},
            {"id": "PRD-0001", "rev": 0, "hash": PRD_HASH},
            {"id": "PRD-0001", "rev": 17, "hash": "abc"},
            {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH, "extra": 1},
        ):
            block = dict(SAMPLE)
            block["prd"] = prd
            self.assertIn("E_ARCH_PRD_SHAPE", codes(arch_schema.validate(block)), prd)

    def test_arch1_is_read_only_compatible(self) -> None:
        # 新注册/检查拒绝 @1（必须升 @2）……
        self.assertIn("E_ARCH_SCHEMA", codes(arch_schema.validate(LEGACY)))
        # ……但只读入口不把历史 schema 当错，且不按 @2 要求 prd。
        self.assertEqual(arch_schema.validate_read(LEGACY), [])

    def test_unknown_schema_is_rejected(self) -> None:
        for schema in ("codist/arch@3", "codist/arch@0", ""):
            block = dict(SAMPLE)
            block["schema"] = schema
            self.assertIn("E_ARCH_SCHEMA", codes(arch_schema.validate(block)), schema)
            self.assertIn("E_ARCH_SCHEMA", codes(arch_schema.validate_read(block)), schema)

    def test_prd_pin_matches_registry(self) -> None:
        self.assertEqual(arch_schema.check_prd(SAMPLE, entries(("PRD-0001", 17, PRD_HASH))), [])
        self.assertIn("E_ARCH_PRD_HASH", codes(arch_schema.check_prd(
            SAMPLE, entries(("PRD-0001", 17, "e" * 64)))))
        self.assertIn("E_ARCH_PRD_UNKNOWN", codes(arch_schema.check_prd(
            SAMPLE, entries(("PRD-0001", 16, PRD_HASH)))))
        self.assertIn("E_ARCH_PRD_NOT_LATEST", codes(arch_schema.check_prd(
            SAMPLE, entries(("PRD-0001", 17, PRD_HASH), ("PRD-0001", 18, "d" * 64)))))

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
