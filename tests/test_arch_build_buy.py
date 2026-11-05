"""REQ-93 / AC-112：造/买与开源复用一行七键（缺许可证、维护、退出成本、被否方案即拒）。"""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_register, arch_schema

from tests import design_chain_support as support

ROW = {
    "need": "JSON 序列化",
    "options": ["json（标准库）", "orjson"],
    "chosen": "json（标准库）",
    "license": "PSF-2.0",
    "maintenance": "标准库随解释器维护，无外部依赖",
    "exit_cost": "低：只用一个函数名，换实现不影响调用点",
    "rejected_reason": "orjson 是第三方依赖，违反「只用标准库」约束",
}


def codes(findings):
    return support.codes(findings)


def block_with(rows):
    block = support.arch_block()
    block["build_buy"] = rows
    return block


class BuildBuyTest(unittest.TestCase):
    def test_complete_row_passes(self) -> None:
        self.assertEqual(arch_schema.check_build_buy(block_with([ROW])), [])

    def test_every_required_key_is_enforced(self) -> None:
        for key in arch_schema.BUILD_BUY_KEYS:
            with self.subTest(missing=key):
                row = copy.deepcopy(ROW)
                del row[key]
                found = codes(arch_schema.check_build_buy(block_with([row])))
                self.assertIn("E_ARCH_BUILD_BUY_SHAPE", found)

    def test_empty_table_is_rejected(self) -> None:
        self.assertIn("E_ARCH_BUILD_BUY_MISSING",
                      codes(arch_schema.check_build_buy(block_with([]))))
        self.assertIn("E_ARCH_BUILD_BUY_MISSING",
                      codes(arch_schema.check_build_buy(block_with("nope"))))

    def test_options_must_be_nonempty_and_keep_rejected_plans(self) -> None:
        row = copy.deepcopy(ROW)
        row["options"] = []
        self.assertIn("E_ARCH_BUILD_BUY_SHAPE",
                      codes(arch_schema.check_build_buy(block_with([row]))))
        row["options"] = ["", "orjson"]
        self.assertIn("E_ARCH_BUILD_BUY_SHAPE",
                      codes(arch_schema.check_build_buy(block_with([row]))))

    def test_blank_license_is_rejected(self) -> None:
        row = copy.deepcopy(ROW)
        row["license"] = "   "
        self.assertIn("E_ARCH_BUILD_BUY_SHAPE",
                      codes(arch_schema.check_build_buy(block_with([row]))))

    def test_unknown_key_is_rejected(self) -> None:
        row = copy.deepcopy(ROW)
        row["vendor"] = "第三方"
        self.assertIn("E_ARCH_BUILD_BUY_SHAPE",
                      codes(arch_schema.check_build_buy(block_with([row]))))

    def test_registration_rejects_missing_exit_cost(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            row = copy.deepcopy(ROW)
            del row["exit_cost"]
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(block_with([row])), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_BUILD_BUY_SHAPE", codes(result["findings"]))


class BuildBuyMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code(self) -> None:
        block = block_with([])
        self.assertIn("E_ARCH_BUILD_BUY_MISSING", codes(arch_schema.validate(block)))
        with mock.patch.object(arch_schema, "check_build_buy", lambda _block: []):
            self.assertNotIn("E_ARCH_BUILD_BUY_MISSING", codes(arch_schema.validate(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
