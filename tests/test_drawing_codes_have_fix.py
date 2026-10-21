"""图纸码表：恰好 46 个，每个都有可执行 fix、block 严重度，且写进契约文档。"""

from __future__ import annotations

import unittest

from codist.drawing_codes import DRAWING_CODES, drawing_finding

from tests.support import ROOT

DRAWING_DOC = ROOT / "reqdiscuss" / "codist" / "DRAWING.draft.md"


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

    def test_every_code_is_in_the_contract_doc(self) -> None:
        text = DRAWING_DOC.read_text(encoding="utf-8")
        for name in DRAWING_CODES:
            with self.subTest(code=name):
                self.assertIn(name, text, f"{name} 没写进 reqdiscuss/codist/DRAWING.draft.md")

    def test_count_matches_contract(self) -> None:
        self.assertEqual(len(DRAWING_CODES), 46)

    def test_unknown_code_rejected(self) -> None:
        with self.assertRaises(KeyError):
            drawing_finding("E_MADE_UP", "/", "x")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
