"""流程和 note 源码中的拒绝码必须可用于 wiring 负例。"""

from __future__ import annotations

import re
import unittest

from codist.code_registry import KNOWN_REJECT_CODES

from tests.support import ROOT


class FlowNoteCodesTest(unittest.TestCase):
    def test_source_reject_codes_are_registered(self) -> None:
        for module in ("flow", "flow_model", "note"):
            with self.subTest(module=module):
                source = (ROOT / "src" / "codist" / f"{module}.py").read_text(encoding="utf-8")
                codes = set(re.findall(r"\bE_[A-Z][A-Z0-9_]*\b", source))
                self.assertEqual(codes - KNOWN_REJECT_CODES, set())
