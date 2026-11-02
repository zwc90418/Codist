"""骨架生成器收据（DRW-0009/T01）。"""

import unittest

from codist import scaffold_model

PRD = {"requirements": [{"req_id": "REQ-1", "statement": "甲", "acceptance": ["AC-1"]},
                        {"req_id": "REQ-2", "statement": "乙", "acceptance": ["AC-2"]}]}
PLAN = {"requirement_milestone": {"REQ-1": "M2", "REQ-2": "M3"}}


class ScaffoldTest(unittest.TestCase):
    def test_propose_from_plan(self) -> None:
        draft = scaffold_model.propose(PRD, PLAN, "M2")
        self.assertEqual([t["task_id"] for t in draft["tasks"]], ["T01"])
        self.assertEqual(draft["tasks"][0]["req_refs"], ["REQ-1"])
        self.assertEqual(draft["tasks"][0]["ac_refs"], ["AC-1"])

    def test_empty_milestone_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            scaffold_model.propose(PRD, PLAN, "M9")


if __name__ == "__main__":
    unittest.main()
