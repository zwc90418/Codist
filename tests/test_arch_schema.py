"""ARCH schema/模型的最小收据（DRW-0008/T01；A4 升 ``@2``；M4.2 升 ``@3``）。

``@3`` 在 ``@2`` 的 prd pin 之上加 technology / build_buy / confirmation /
rollback_of 与对象数组的 layers；这里只锁结构与映射，语义细节（11 点齐全、造买七键、
签字与代签、层声明、回滚）各自有专项测试模块。
"""

from __future__ import annotations

import json
import unittest

from codist import arch_model, arch_schema
from tests.design_chain_support import arch_block

PRD_HASH = "f" * 64
PRD = {"id": "PRD-0001", "rev": 17, "hash": PRD_HASH}


def technology() -> list[dict]:
    return [{"point": point, "na": True, "reason": "样例不涉及"}
            for point in arch_schema.TECH_POINT_IDS]


SAMPLE = arch_block(**{
    "schema": arch_schema.SCHEMA,
    "arch_id": "ARCH-0001",
    "revision": 1,
    "title": "样例",
    "components": [{"id": "core", "rejects": ["直接读盘"]}, {"id": "entry", "rejects": ["领域规则"]}],
    "layers": [
        {"id": "domain", "role": "domain", "definition": "领域规则", "depends_on": [],
         "rejects": ["含 I/O 的模块"]},
        {"id": "io", "role": "io", "definition": "外部读写", "depends_on": ["domain"],
         "rejects": ["领域规则"]},
        {"id": "cli", "role": "delivery", "definition": "交付入口", "depends_on": ["domain"],
         "rejects": ["领域规则"]},
    ],
    "modules": [
        {"id": "arch_schema", "component": "core", "layer": "domain", "status": "existing"},
        {"id": "arch", "component": "entry", "layer": "cli", "status": "existing"},
    ],
    "drivers": [{"id": "D1", "priority": 1, "scenario": "读取", "budget": "10ms", "calibrated": True}],
    "conflict_rule": "正确优先",
    "adrs": [{"id": "ADR-001"}],
    "technology": technology(),
    "build_buy": [{"need": "样例", "options": ["自造"], "chosen": "自造", "license": "n/a",
                   "maintenance": "n/a", "exit_cost": "n/a", "rejected_reason": "没有可复用项"}],
    "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
    "prd": PRD,
})

LEGACY2 = {key: value for key, value in SAMPLE.items()
           if key not in ("technology", "build_buy", "confirmation")}
LEGACY2["schema"] = "codist/arch@2"
LEGACY2["layers"] = [{"id": "domain"}, {"id": "io"}, {"id": "cli"}]
LEGACY1 = dict(LEGACY2)
LEGACY1["schema"] = "codist/arch@1"
LEGACY1 = {key: value for key, value in LEGACY1.items() if key != "prd"}


def codes(findings):
    return [item["code"] for item in findings]


def entries(*pairs):
    return [{"prd_id": prd_id, "revision": rev, "prd_hash": digest} for prd_id, rev, digest in pairs]


class SchemaTest(unittest.TestCase):
    def test_parse_and_validate_at4(self) -> None:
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

    def test_arch1_and_arch2_are_read_only_compatible(self) -> None:
        # 新注册/检查拒绝历史版本（必须升 @3）……
        self.assertIn("E_ARCH_SCHEMA", codes(arch_schema.validate(LEGACY1)))
        self.assertIn("E_ARCH_SCHEMA", codes(arch_schema.validate(LEGACY2)))
        # ……但只读入口不把历史 schema 当错，也不按 @3 追加必填。
        self.assertEqual(arch_schema.validate_read(LEGACY1), [])
        self.assertEqual(arch_schema.validate_read(LEGACY2), [])

    def test_unknown_schema_is_rejected(self) -> None:
        for schema in ("codist/arch@5", "codist/arch@0", ""):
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
