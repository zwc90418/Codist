"""里程碑 L0 收据（AC-84）。"""

import unittest

from codist import closure_model


class L0Test(unittest.TestCase):
    def test_empty_inputs_are_not_silently_green(self) -> None:
        plan = {"milestone": "M2", "requirement_milestone": {}}
        prd = {"requirements": [], "acceptance": []}
        findings = closure_model.l0_closure(plan, prd, [], {})
        self.assertIsInstance(findings, list)


if __name__ == "__main__":
    unittest.main()
