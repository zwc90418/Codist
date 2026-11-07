"""REQ-63 补充：子命令认领必须绑定完整命令短语，不能被通用词洗白。"""

from __future__ import annotations

import unittest
from unittest import mock

from codist import checklist
from tests.support import ROOT


class SubcommandClaimBindingTest(unittest.TestCase):
    def test_generic_subcommand_word_does_not_claim_a_new_capability(self) -> None:
        inventory = checklist.enumerate_inventory(ROOT)
        probe = "cli:codist.next#check"
        with mock.patch.object(
            checklist, "enumerate_inventory", return_value=inventory + [probe]
        ):
            claims = checklist.repo_capability_claims(ROOT)
        self.assertNotIn(probe, claims)

    def test_real_subcommands_are_claimed_by_their_command_phrase(self) -> None:
        claims = checklist.repo_capability_claims(ROOT)
        for capability, ref in (
            ("cli:codist.prd#confirm", "AC-129"),
            ("cli:codist.impact#prd-candidates", "AC-131"),
            ("cli:codist.__main__#init", "AC-127"),
        ):
            with self.subTest(capability=capability):
                self.assertIn(ref, claims[capability]["refs"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
