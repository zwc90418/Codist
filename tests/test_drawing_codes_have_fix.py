"""图纸终态码表：闭集常量是唯一事实，文档逐行派生，每个码都有 fix 与归属任务。

AC-35 / REQ-25 / DRW-0002 D-04：文档移出 ``reqdiscuss/**``，规模不写字面量，
计数由闭集常量派生；本图新码（含 ``E_REGISTRY_MISMATCH``）一次登记。
"""

from __future__ import annotations

import re
import unittest

from codist.drawing_codes import DRAWING_CODES, drawing_finding, terminal_rows

from tests.support import ROOT

DRAWING_DOC = ROOT / "docs" / "DRAWING-CODES.md"
ROW = re.compile(r"^\| `(E_[A-Z0-9_]+)` \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$")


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
                self.assertTrue(name.startswith("E_"), name)
                self.assertTrue(spec.fix.strip(), f"{name} 缺 fix")
                self.assertEqual(spec.severity, "block")

    def test_finding_has_documented_shape(self) -> None:
        item = drawing_finding("E_BLOCK_MISSING", "/", "x")
        self.assertEqual(list(item), ["code", "severity", "path", "message"])
        self.assertEqual(item["severity"], "block")
        self.assertEqual(item["code"], "E_BLOCK_MISSING")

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

    def test_unknown_code_rejected(self) -> None:
        with self.assertRaises(KeyError):
            drawing_finding("E_MADE_UP", "/", "x")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
