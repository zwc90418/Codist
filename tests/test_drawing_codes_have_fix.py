"""图纸终态码表：闭集常量是唯一事实，文档逐行派生，每个码都有 fix 与归属任务。

AC-35 / REQ-25 / DRW-0002 D-04：文档移出 ``reqdiscuss/**``，规模不写字面量，
计数由闭集常量派生；本图新码（含 ``E_REGISTRY_MISMATCH``）一次登记。

REQ-71 起码表里有 warning 码（``W_*``）：block 码仍必须是 ``E_`` 且 severity=block，
warning 码必须是 ``W_`` 且 severity=warn；两张表都逐行比对，不静默放宽。
"""

from __future__ import annotations

import re
import unittest

from codist.drawing_codes import DRAWING_CODES, drawing_finding, terminal_rows

from tests.support import ROOT

DRAWING_DOC = ROOT / "docs" / "DRAWING-CODES.md"
ROW = re.compile(r"^\| `([EW]_[A-Z0-9_]+)` \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$")


def document_rows() -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    for line in DRAWING_DOC.read_text(encoding="utf-8").splitlines():
        match = ROW.match(line)
        if match:
            code, group, fix, owner = match.groups()
            rows[code] = {"group": group, "fix": fix, "owner": owner}
    return rows


class DrawingCodesHaveFixTest(unittest.TestCase):
    def test_every_code_has_fix(self) -> None:
        for name, spec in DRAWING_CODES.items():
            with self.subTest(code=name):
                self.assertTrue(spec.fix.strip(), f"{name} 缺 fix")
                if name.startswith("E_"):
                    self.assertEqual(spec.severity, "block", f"{name} 是 block 码")
                elif name.startswith("W_"):
                    self.assertEqual(spec.severity, "warn", f"{name} 是 warning 码")
                else:
                    self.fail(f"{name} 必须以 E_ 或 W_ 开头")

    def test_block_and_warn_codes_are_separated(self) -> None:
        block = {name for name in DRAWING_CODES if name.startswith("E_")}
        warn = {name for name in DRAWING_CODES if name.startswith("W_")}
        self.assertEqual(block | warn, set(DRAWING_CODES))
        self.assertEqual(
            {name for name, spec in DRAWING_CODES.items() if spec.severity == "block"},
            block,
        )
        self.assertEqual(
            {name for name, spec in DRAWING_CODES.items() if spec.severity == "warn"},
            warn,
        )

    def test_existing_block_codes_keep_block_severity(self) -> None:
        for name in (
            "E_BLOCK_MISSING",
            "E_DELIVERABLE_NO_REQ",
            "E_REGISTRY_MISMATCH",
            "E_ARTIFACT_UNPRODUCED",
        ):
            with self.subTest(code=name):
                self.assertEqual(DRAWING_CODES[name].severity, "block")

    def test_finding_has_documented_shape(self) -> None:
        item = drawing_finding("E_BLOCK_MISSING", "/", "x")
        self.assertEqual(list(item), ["code", "severity", "path", "message"])
        self.assertEqual(item["severity"], "block")
        self.assertEqual(item["code"], "E_BLOCK_MISSING")

    def test_warning_finding_keeps_warn_severity(self) -> None:
        item = drawing_finding("W_ARTIFACT_UNUSED_EXEMPT", "/", "x")
        self.assertEqual(item["severity"], "warn")

    def test_document_is_a_projection_of_the_constants(self) -> None:
        rows = document_rows()
        self.assertEqual(set(rows), set(terminal_rows()))
        for code, expected in terminal_rows().items():
            with self.subTest(code=code):
                actual = rows[code]
                self.assertEqual(actual["group"], expected["group"])
                self.assertEqual(actual["fix"], expected["fix"])
                self.assertEqual(actual["owner"], expected["owner"])

    def test_every_code_is_in_the_contract_doc(self) -> None:
        rows = document_rows()
        for name in DRAWING_CODES:
            with self.subTest(code=name):
                self.assertIn(name, rows, f"{name} 没写进 docs/DRAWING-CODES.md")

    def test_count_matches_contract(self) -> None:
        text = DRAWING_DOC.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\d+\s*个码", text), "文档不许写死规模")
        rows = document_rows()
        drawing_rows = [code for code in rows if code in DRAWING_CODES]
        self.assertEqual(len(drawing_rows), len(DRAWING_CODES))

    def test_registry_mismatch_is_pre_registered(self) -> None:
        self.assertIn("E_REGISTRY_MISMATCH", DRAWING_CODES)
        self.assertIn("E_REGISTRY_MISMATCH", document_rows())

    def test_expired_portability_exemption_code_has_fix_and_a_row(self) -> None:
        """W2：过期豁免的码与 E_PORT_* 同处登记，且带可执行 fix。"""
        code = "E_PORT_EXEMPTION_EXPIRED"
        self.assertIn(code, terminal_rows())
        self.assertTrue(terminal_rows()[code]["fix"].strip())
        self.assertEqual(document_rows()[code], terminal_rows()[code])
        self.assertEqual(terminal_rows()[code]["owner"], "T06")

    def test_unknown_code_rejected(self) -> None:
        with self.assertRaises(KeyError):
            drawing_finding("E_MADE_UP", "/", "x")

    def test_ratchet_warning_fix_and_retired_receipt(self) -> None:
        self.assertEqual(terminal_rows()["W_ARCH_RATCHET_APPROVED"]["fix"], "复核审批依据与行数上限")
        retired = "E_ARCH_RATCHET_OVERDUE"
        self.assertNotIn(retired, DRAWING_CODES)
        self.assertEqual(terminal_rows()[retired]["group"], "9.6 历史收据")
        self.assertEqual(terminal_rows()[retired], document_rows()[retired])

    def test_arch_req_uncovered_is_a_registered_warning(self) -> None:
        """RV-13：真实 emit 的 ``W_ARCH_REQ_UNCOVERED`` 必须与其它码同口径登记。

        它进 ``DRAWING_CODES``（severity=warn）、码表文档与 ``terminal_rows()``；
        能力基线只收**码名**，不按 severity 分流——warning 码同样登记（本仓既有
        ``W_ARTIFACT_UNUSED_EXEMPT`` / ``W_ORDER_DECLARED_ONLY`` 就是基线条目）。
        """
        from codist.checklist import enumerate_inventory

        code = "W_ARCH_REQ_UNCOVERED"
        self.assertIn(code, DRAWING_CODES)
        self.assertEqual(DRAWING_CODES[code].severity, "warn")
        self.assertTrue(DRAWING_CODES[code].fix.strip())
        self.assertIn(code, terminal_rows())
        self.assertEqual(document_rows()[code], terminal_rows()[code])
        self.assertEqual(terminal_rows()[code]["owner"], "DRW-0017/T01")
        self.assertIn(f"code:{code}", enumerate_inventory())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
