"""REQ-95 / AC-114：ARCH 签字与代签（未签、签字人非法、代签无来源一律拒）。

签字**不进** ``arch_hash``：改签字不改变已注册内容。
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


def block_with(confirmation, **overrides):
    block = support.arch_block(**overrides)
    if confirmation is None:
        block.pop("confirmation", None)
    else:
        block["confirmation"] = confirmation
    return block


class ConfirmationTest(unittest.TestCase):
    def test_operator_signature_passes(self) -> None:
        self.assertEqual(arch_schema.check_confirmation(
            block_with({"by": "operator", "at": support.FIXED_AT})), [])

    def test_supervisor_signature_needs_source_and_reason(self) -> None:
        self.assertEqual(arch_schema.check_confirmation(block_with(
            {"by": "supervisor", "at": support.FIXED_AT,
             "capability_ref": "operator@2026-11-05:authorize", "reason": "operator 授权"}
        )), [])
        for missing in ("capability_ref", "reason"):
            with self.subTest(missing=missing):
                confirmation = {"by": "supervisor", "at": support.FIXED_AT,
                                "capability_ref": "x", "reason": "y"}
                del confirmation[missing]
                self.assertIn("E_ARCH_CONFIRMATION_SOURCE",
                              codes(arch_schema.check_confirmation(block_with(confirmation))))

    def test_missing_signature_is_rejected(self) -> None:
        self.assertIn("E_ARCH_CONFIRMATION_MISSING",
                      codes(arch_schema.check_confirmation(block_with(None))))

    def test_bad_signer_is_rejected(self) -> None:
        found = codes(arch_schema.check_confirmation(
            block_with({"by": "worker", "at": support.FIXED_AT})))
        self.assertIn("E_ARCH_CONFIRMATION_BY_INVALID", found)

    def test_time_must_be_iso_with_timezone(self) -> None:
        found = codes(arch_schema.check_confirmation(
            block_with({"by": "operator", "at": "2026-11-05"})))
        self.assertIn("E_ARCH_CONFIRMATION_MISSING", found)

    def test_unknown_confirmation_key_is_rejected(self) -> None:
        found = codes(arch_schema.check_confirmation(
            block_with({"by": "operator", "at": support.FIXED_AT, "signed": True})))
        self.assertIn("E_ARCH_CONFIRMATION_MISSING", found)

    def test_signature_is_not_part_of_the_content_hash(self) -> None:
        first = block_with({"by": "operator", "at": support.FIXED_AT})
        second = block_with({"by": "supervisor", "at": support.FIXED_AT,
                             "capability_ref": "operator@x", "reason": "代签"})
        self.assertEqual(arch_schema.content_digest(first), arch_schema.content_digest(second))
        self.assertNotEqual(arch_schema.content_digest(first),
                            arch_schema.content_digest(support.arch_block(title="改过标题")))

    def test_registration_requires_a_valid_signature(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = block_with({"by": "supervisor", "at": support.FIXED_AT})
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(block), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_CONFIRMATION_SOURCE", codes(result["findings"]))
            self.assertEqual(support.events(root), [])

    def test_registration_carries_the_signature_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.write_prd_registry(root)
            support.write_clock_sources(root)
            path = root / "ARCH-0001.md"
            path.write_text(support.arch_markdown(support.arch_block()), encoding="utf-8")
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(result["ok"], result)
            payload = support.events(root)[-1]["payload"]
            self.assertEqual(payload["confirmation"],
                             {"by": "operator", "at": support.FIXED_AT})


class ConfirmationMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code(self) -> None:
        block = block_with(None)
        self.assertIn("E_ARCH_CONFIRMATION_MISSING", codes(arch_schema.validate(block)))
        with mock.patch.object(arch_schema, "check_confirmation", lambda _block: []):
            self.assertNotIn("E_ARCH_CONFIRMATION_MISSING", codes(arch_schema.validate(block)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
