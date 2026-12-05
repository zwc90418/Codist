"""REQ-99 / AC-121：规模提示只推导**个数**；X% 不是每个里程碑的硬指标。

``percent`` → ``ceil(100/percent)``；``target_count`` → ``target``；``na`` → 不推导。
推导依据（rationale）非空、``derived_count`` 必须等于实际里程碑个数。
"""

from __future__ import annotations

import unittest
from unittest import mock

from codist import milestones

from tests import design_chain_support as support

PRD = {"hash": "f" * 64}
ARCH = {"id": "ARCH-0001", "rev": 1, "hash": "0" * 64}


def codes(findings):
    return support.codes(findings)


class DeriveCountTest(unittest.TestCase):
    def test_percent_derives_the_number_of_milestones(self) -> None:
        self.assertEqual(milestones.derive_count({"mode": "percent", "percent": 20}), 5)
        self.assertEqual(milestones.derive_count({"mode": "percent", "percent": 17}), 6)
        self.assertEqual(milestones.derive_count({"mode": "percent", "percent": 100}), 1)
        self.assertEqual(milestones.derive_count({"mode": "percent", "percent": 1}), 100)

    def test_target_count_is_used_as_is(self) -> None:
        self.assertEqual(milestones.derive_count({"mode": "target_count", "target": 7}), 7)

    def test_na_does_not_derive(self) -> None:
        self.assertIsNone(milestones.derive_count({"mode": "na"}))

    def test_invalid_inputs_derive_nothing(self) -> None:
        for hint in ({"mode": "percent", "percent": 0}, {"mode": "percent", "percent": 140},
                     {"mode": "target_count", "target": 0}, {"mode": "target_count"},
                     {"mode": "unknown"}):
            with self.subTest(hint=hint):
                self.assertIsNone(milestones.derive_count(hint))


class ScaleCheckTest(unittest.TestCase):
    def block(self, hint, count=2):
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"] = hint
        # count 由里程碑数组长度决定，这里只判 scale 这一段。
        return block, len(block["milestones"])

    def test_percent_hint_that_matches_passes(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"] = {"mode": "percent", "percent": 50, "base": "req_ac_count",
                               "derived_count": 2, "rationale": "两条需求按 50% 均分"}
        self.assertEqual(milestones.check_scale(block, 2), [])

    def test_target_hint_that_matches_passes(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        self.assertEqual(milestones.check_scale(block, 2), [])

    def test_missing_hint_is_rejected(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        del block["scale_hint"]
        self.assertIn("E_MS_SCALE_MISSING", codes(milestones.check_scale(block, 2)))

    def test_missing_rationale_is_rejected(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"]["rationale"] = "  "
        self.assertIn("E_MS_SCALE_SHAPE", codes(milestones.check_scale(block, 2)))

    def test_percent_needs_the_req_ac_base(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"] = {"mode": "percent", "percent": 50, "base": "effort",
                               "derived_count": 2, "rationale": "按工时"}
        self.assertIn("E_MS_SCALE_SHAPE", codes(milestones.check_scale(block, 2)))

    def test_derived_count_must_match_the_actual_count(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"]["derived_count"] = 5
        self.assertIn("E_MS_SCALE_MISMATCH", codes(milestones.check_scale(block, 2)))

    def test_derived_count_must_follow_the_hint(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"] = {"mode": "percent", "percent": 20, "base": "req_ac_count",
                               "derived_count": 2, "rationale": "20% 该推出 5 个"}
        found = codes(milestones.check_scale(block, 2))
        self.assertIn("E_MS_SCALE_MISMATCH", found)

    def test_x_percent_is_not_a_per_milestone_quota(self) -> None:
        """里程碑之间需求条数极不均匀也必须通过：X% 只用于推导个数。"""
        block = support.milestones_block(
            ARCH, PRD, groups=[["REQ-01"], ["REQ-02"]])
        block["scale_hint"] = {"mode": "percent", "percent": 50, "base": "req_ac_count",
                               "derived_count": 2, "rationale": "50% → 2 个"}
        self.assertEqual(milestones.check_scale(block, 2), [])
        self.assertNotIn("E_MS_SCALE", str(codes(milestones.check_scale(block, 2))))

    def test_unknown_scale_field_is_rejected(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"]["owner"] = "supervisor"
        self.assertIn("E_MS_SCALE_SHAPE", codes(milestones.check_scale(block, 2)))


class ScaleMutationTest(unittest.TestCase):
    def test_removing_the_checker_removes_the_code(self) -> None:
        block = support.milestones_block(ARCH, PRD)
        block["scale_hint"]["derived_count"] = 9
        findings = milestones.validate(block, ["REQ-01", "REQ-02"])
        self.assertIn("E_MS_SCALE_MISMATCH", codes(findings))
        with mock.patch.object(milestones, "check_scale", lambda _block, _count: []):
            self.assertNotIn("E_MS_SCALE_MISMATCH",
                             codes(milestones.validate(block, ["REQ-01", "REQ-02"])))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
