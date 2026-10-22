"""需求侧一致性检查的离线测试（REQ-52 / REQ-53）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist.prd_consistency import check_requirement_refs


def _body(statement: str = "", criterion: str = "", cmd: str = "") -> dict:
    return {
        "requirements": [{"req_id": "REQ-99", "statement": statement}],
        "acceptance": [{"ac_id": "AC-99", "criterion": criterion, "verify": {"cmd": cmd}}],
    }


class RequirementRefsTest(unittest.TestCase):
    def _run(self, body: dict, root: str = ".") -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        check_requirement_refs(body, root, findings)
        return findings

    def test_unknown_event_name_is_reported(self) -> None:
        findings = self._run(_body(statement="派工前写 `supervisor.handover`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_known_event_name_passes(self) -> None:
        findings = self._run(_body(statement="写一条 `prd.registered`。"))
        self.assertEqual([f["code"] for f in findings if "E_REQ_REF" in f["code"]], [])

    def test_unknown_predicate_is_reported(self) -> None:
        findings = self._run(_body(statement="前置写 `env(PYTHONPATH=src)`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_unknown_error_code_is_reported(self) -> None:
        findings = self._run(_body(statement="报 `E_NOT_A_REAL_CODE`。"))
        self.assertIn("E_REQ_REF_UNKNOWN", [f["code"] for f in findings])

    def test_ledger_code_is_accepted(self) -> None:
        findings = self._run(_body(statement="报 `E_SEGMENT_TAMPERED`。"))
        self.assertEqual([f["code"] for f in findings if "E_REQ_REF" in f["code"]], [])

    def test_missing_test_target_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_definitely_missing"), tmp
            )
        self.assertIn("E_AC_UNREACHABLE", [f["code"] for f in findings])

    def test_every_test_target_is_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            findings = self._run(
                _body(cmd="{python} -m unittest tests.test_a tests.test_missing_xyz"), tmp
            )
        self.assertTrue(
            any("test_missing_xyz" in f["message"] for f in findings),
            "多目标 unittest 的后一个也必须被检查",
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
