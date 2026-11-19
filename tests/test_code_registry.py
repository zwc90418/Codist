"""M6 N1：``negative.error_code`` 的允许集合是**全仓错误码**，不再只限图纸码。

背景（``dispatch/RUN7/verdict.md`` N1）：账本码在 ``ledger_codes.py``，不在
``DRAWING_CODES``；只认图纸闭集时，账本类负例只能统一填 ``E_FIELD_MISSING``，
判据从“真实返回码”退化成“闭集允许”。

两向：账本 / PRD / 收口码现在能作为 wiring 负例的 ``error_code`` 通过；编造的码
仍被 ``E_WIRING_NEGATIVE_CODE_UNKNOWN`` 拒；缺码仍被 ``E_WIRING_NO_NEGATIVE_CODE``
拒（放宽的只是“哪个码算已登记”，不是“可以不写码”）。
"""

from __future__ import annotations

import unittest

from codist.closure import InputError
from codist.code_registry import KNOWN_REJECT_CODES, is_known_reject_code
from codist.codes import CODES
from codist.drawing_checks import check_wiring_negative_codes
from codist.drawing_codes import DRAWING_CODES, OTHER_CODES
from codist.ledger_codes import LEDGER_CODES
from codist.milestones import CODES as MILESTONE_CODES
from codist.prd_consistency import LEDGER_CODES as PRD_EVIDENCE_LEDGER_CODES
from codist.scope_drift import SCOPE_CODES
from codist.sources_model import SOURCE_CODES


def _block(error_code: str | None) -> dict:
    negative: dict = {
        "cmd": "{python} -m codist.ledger rotate --bad",
        "expect_exit": 2,
    }
    if error_code is not None:
        negative["error_code"] = error_code
    return {
        "schema": "codist/drawing@7",
        "architecture": {
            "entrypoints": [{"id": "EP-01", "invoke": "{python} -m codist.ledger rotate"}],
            "wiring": [
                {
                    "id": "W-01",
                    "from": "entrypoint:EP-01",
                    "to": "ledger.core#rotate",
                    "negative_case": "坏输入返回 2",
                    "e2e": {"cmd": "{python} -m codist.ledger rotate", "expect_exit": 0},
                    "negative": negative,
                }
            ],
        },
    }


def _codes(error_code: str | None) -> list[str]:
    findings: list[dict[str, str]] = []
    check_wiring_negative_codes(_block(error_code), findings, known_codes=KNOWN_REJECT_CODES)
    return [item["code"] for item in findings]


class WiringNegativeCodeRegistryTest(unittest.TestCase):
    def test_ledger_code_is_accepted(self) -> None:
        """① 账本码 ``E_SEGMENT_TAMPERED`` 作为负例码通过。"""
        self.assertEqual(_codes("E_SEGMENT_TAMPERED"), [])

    def test_more_ledger_codes_are_accepted(self) -> None:
        """② ``E_HEAD_MISMATCH`` / ``E_CAPABILITY`` 同样通过。"""
        for code in ("E_HEAD_MISMATCH", "E_CAPABILITY"):
            with self.subTest(code=code):
                self.assertEqual(_codes(code), [])

    def test_prd_and_closure_codes_are_accepted(self) -> None:
        """全仓码的另外几张表也真的进来了（不只是账本表）。"""
        for code in (
            "E_REQ_EMPTY",          # codes.CODES（PRD）
            "E_LEDGER_MISSING",     # ledger_codes / closure
            "E_SRC_NO_DISPOSITION", # sources_model.SOURCE_CODES
            "E_MS_EMPTY",           # milestones.CODES
            "E_USAGE",              # prd_consistency.LEDGER_CODES
        ):
            with self.subTest(code=code):
                self.assertEqual(_codes(code), [])

    def test_fabricated_code_is_still_rejected(self) -> None:
        """③ 编造的码仍报未知码；message 指向全仓闭集。"""
        findings: list[dict[str, str]] = []
        check_wiring_negative_codes(_block("E_NOT_A_REAL_CODE"), findings, known_codes=KNOWN_REJECT_CODES)
        self.assertEqual([item["code"] for item in findings], ["E_WIRING_NEGATIVE_CODE_UNKNOWN"])
        self.assertIn("E_NOT_A_REAL_CODE", findings[0]["message"])
        self.assertIn("全仓错误码闭集", findings[0]["message"])

    def test_missing_code_is_still_rejected(self) -> None:
        """放宽的是码的集合，不是“可以不写码”。"""
        self.assertEqual(_codes(None), ["E_WIRING_NO_NEGATIVE_CODE"])


class KnownRejectCodesUnionTest(unittest.TestCase):
    def test_union_contains_every_existing_table(self) -> None:
        """防漏表：所有既有拒绝码表都必须整表进 union。"""
        tables = (
            CODES, DRAWING_CODES, OTHER_CODES, LEDGER_CODES, InputError.ALLOWED,
            SOURCE_CODES, MILESTONE_CODES, PRD_EVIDENCE_LEDGER_CODES, SCOPE_CODES,
        )
        for table in tables:
            with self.subTest(table=len(table)):
                self.assertLessEqual(set(table), KNOWN_REJECT_CODES)

    def test_union_size_floor(self) -> None:
        """防“把 union 写回单表”：规模不得低于四张主表的并集。

        ``CODES`` / ``DRAWING_CODES`` / ``LEDGER_CODES`` / ``closure`` 的并集是
        union 的真实下界；任何人把 ``KNOWN_REJECT_CODES`` 改回单表（例如只留
        ``DRAWING_CODES``）都会立刻在这里变红。
        """
        floor = len(set(CODES) | set(DRAWING_CODES) | set(LEDGER_CODES) | set(InputError.ALLOWED))
        self.assertGreaterEqual(len(KNOWN_REJECT_CODES), floor)
        self.assertGreater(len(KNOWN_REJECT_CODES), len(DRAWING_CODES), "不能只剩图纸码表")

    def test_wiring_uses_supplied_registry(self) -> None:
        findings: list[dict[str, str]] = []
        check_wiring_negative_codes(_block("E_LOCAL"), findings, known_codes=frozenset({"E_LOCAL"}))
        self.assertEqual(findings, [])

    def test_lookup_helper(self) -> None:
        self.assertTrue(is_known_reject_code("E_SEGMENT_TAMPERED"))
        self.assertTrue(is_known_reject_code("E_FIELD_MISSING"))
        self.assertTrue(is_known_reject_code("E_CLAIM_SHAPE"))
        self.assertTrue(is_known_reject_code("E_PROGRESS_STALE"))
        self.assertFalse(is_known_reject_code("E_NOT_A_REAL_CODE"))
        self.assertFalse(is_known_reject_code(""))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
