"""每个校验码都必须带可执行的 fix，且码集合与契约文档同步。"""

from __future__ import annotations

import unittest

from codist import codes
from codist.codes import CODES, finding

from tests.support import PRD_DOC


class CodesHaveFixTest(unittest.TestCase):
    def test_every_code_has_fix(self) -> None:
        for name, spec in CODES.items():
            with self.subTest(code=name):
                self.assertTrue(name.startswith("E_"), name)
                self.assertTrue(spec.fix.strip(), f"{name} 缺 fix")
                self.assertIn(spec.severity, {"block", "warn"})

    def test_finding_has_documented_shape(self) -> None:
        item = finding("E_REQ_EMPTY", "/requirements", "x")
        self.assertEqual(list(item), ["code", "severity", "path", "message"])
        self.assertEqual(item["severity"], "block")

    def test_every_code_is_in_the_contract_doc(self) -> None:
        text = PRD_DOC.read_text(encoding="utf-8")
        for name in CODES:
            with self.subTest(code=name):
                self.assertIn(name, text, f"{name} 没写进 docs/PRD.draft.md")

    def test_count_matches_contract(self) -> None:
        # 随 99298ed 更新：预检新增 3 个阻断码。
        self.assertEqual(len(CODES), 35)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
