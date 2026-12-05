"""REQ-92 / AC-111：ARCH 的 11 个技术设计点（缺项、na 无理由、形状）。

变异测试：把 ``arch_schema.check_technology`` 抽掉后 ``E_ARCH_TECH_*`` 必须消失
（``#39`` 的本轮部分：每个新门至少一条"抽掉判据函数后该码消失"的用例）。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_register, arch_schema

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


class SelectionShapeTest(unittest.TestCase):
    def test_all_eleven_points_pass(self) -> None:
        block = support.arch_block()
        self.assertEqual(arch_schema.check_technology(block), [])
        self.assertEqual(arch_schema.validate(block), [])

    def test_missing_point_is_rejected(self) -> None:
        block = support.arch_block()
        block["technology"] = block["technology"][:-1]
        found = arch_schema.check_technology(block)
        self.assertIn("E_ARCH_TECH_MISSING", codes(found))
        self.assertIn(arch_schema.TECH_POINT_IDS[-1], found[0]["message"])

    def test_na_without_reason_is_rejected(self) -> None:
        block = support.arch_block()
        block["technology"][0] = {"point": arch_schema.TECH_POINT_IDS[0], "na": True}
        self.assertIn("E_ARCH_TECH_SHAPE", codes(arch_schema.check_technology(block)))

    def test_na_false_is_neither_decision_nor_na(self) -> None:
        block = support.arch_block()
        block["technology"][0] = {"point": arch_schema.TECH_POINT_IDS[0], "na": False,
                                  "reason": "写了 false"}
        self.assertIn("E_ARCH_TECH_SHAPE", codes(arch_schema.check_technology(block)))

    def test_decision_requires_reason(self) -> None:
        block = support.arch_block()
        block["technology"][0] = {"point": arch_schema.TECH_POINT_IDS[0], "decision": "用 A"}
        self.assertIn("E_ARCH_TECH_SHAPE", codes(arch_schema.check_technology(block)))

    def test_decision_with_reason_passes(self) -> None:
        block = support.arch_block()
        block["technology"][0] = {"point": arch_schema.TECH_POINT_IDS[0],
                                  "decision": "Python 3.12", "reason": "只依赖标准库"}
        self.assertEqual(arch_schema.check_technology(block), [])

    def test_unknown_and_duplicate_point_are_rejected(self) -> None:
        block = support.arch_block()
        block["technology"][0] = {"point": "typed_dsl", "na": True, "reason": "自造点"}
        self.assertIn("E_ARCH_TECH_SHAPE", codes(arch_schema.check_technology(block)))

        block = support.arch_block()
        block["technology"].append(dict(block["technology"][0]))
        self.assertIn("E_ARCH_TECH_SHAPE", codes(arch_schema.check_technology(block)))

    def test_technology_must_be_an_array(self) -> None:
        block = support.arch_block()
        block["technology"] = {}
        self.assertIn("E_ARCH_TECH_MISSING", codes(arch_schema.check_technology(block)))

    def test_registration_rejects_incomplete_selection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = support.arch_block()
            block["technology"] = [item for item in block["technology"]
                                   if item["point"] != "security_boundary"]
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(block), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_TECH_MISSING", codes(result["findings"]))
            self.assertEqual(support.events(root), [])


class SelectionMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code(self) -> None:
        block = support.arch_block()
        block["technology"] = block["technology"][:-1]
        self.assertIn("E_ARCH_TECH_MISSING", codes(arch_schema.validate(block)))
        with mock.patch.object(arch_schema, "check_technology", lambda _block: []):
            self.assertNotIn("E_ARCH_TECH_MISSING", codes(arch_schema.validate(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
