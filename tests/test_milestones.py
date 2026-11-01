"""里程碑划分：结构、归属唯一、先后环，以及确认落盘与落账。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.milestones import main, next_rev, parse_document, validate

REQS = ["REQ-01", "REQ-02", "REQ-03"]


def block(**overrides) -> dict:
    base = {
        "schema": "codist/milestones@1",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "x"},
        "milestones": [
            {
                "id": "M1",
                "title": "地基",
                "after": [],
                "from_state": "空仓库",
                "to_state": "能注册 PRD",
                "req_refs": ["REQ-01", "REQ-02"],
            },
            {
                "id": "M2",
                "title": "图纸",
                "after": ["M1"],
                "from_state": "能注册 PRD",
                "to_state": "能出图",
                "req_refs": ["REQ-03"],
            },
        ],
    }
    base.update(overrides)
    return base


def codes(findings) -> list[str]:
    return sorted({item["code"] for item in findings})


PRD_BLOCK = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-0001",
    "revision": 1,
    "title": "样例",
    "requirements": [
        {"req_id": "REQ-01", "statement": "一", "origin": "user", "acceptance": ["AC-01"]},
        {"req_id": "REQ-02", "statement": "二", "origin": "user", "acceptance": ["AC-02"]},
        {"req_id": "REQ-03", "statement": "三", "origin": "user", "acceptance": ["AC-03"]},
    ],
    "acceptance": [
        {"ac_id": "AC-01", "criterion": "甲", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
        {"ac_id": "AC-02", "criterion": "乙", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
        {"ac_id": "AC-03", "criterion": "丙", "verify": {"kind": "command", "cmd": "x", "expect_exit": 0}},
    ],
}

FENCE = "`" * 3


def proposal(data: dict) -> str:
    return "# 划分\n\n" + FENCE + "codist-milestones\n" + json.dumps(data, ensure_ascii=False) + "\n" + FENCE + "\n"


class ValidateTest(unittest.TestCase):
    def test_valid_block_passes(self) -> None:
        self.assertEqual(validate(block(), REQS), [])

    def test_orphan_requirement_is_reported(self) -> None:
        data = block()
        data["milestones"][0]["req_refs"] = ["REQ-01"]
        self.assertIn("E_MS_REQ_ORPHAN", codes(validate(data, REQS)))

    def test_same_requirement_in_two_milestones(self) -> None:
        data = block()
        data["milestones"][1]["req_refs"] = ["REQ-03", "REQ-01"]
        self.assertIn("E_MS_REQ_DUP", codes(validate(data, REQS)))

    def test_after_cycle_is_rejected(self) -> None:
        data = block()
        data["milestones"][0]["after"] = ["M2"]
        self.assertIn("E_MS_AFTER_CYCLE", codes(validate(data, REQS)))

    def test_after_unknown_is_rejected(self) -> None:
        data = block()
        data["milestones"][1]["after"] = ["M9"]
        self.assertIn("E_MS_AFTER_UNKNOWN", codes(validate(data, REQS)))

    def test_missing_state_is_rejected(self) -> None:
        data = block()
        data["milestones"][0]["from_state"] = " "
        self.assertIn("E_MS_STATE_MISSING", codes(validate(data, REQS)))

    def test_unknown_requirement_is_rejected(self) -> None:
        data = block()
        data["milestones"][1]["req_refs"] = ["REQ-99"]
        self.assertIn("E_MS_REQ_UNKNOWN", codes(validate(data, REQS)))


class ParseTest(unittest.TestCase):
    def test_missing_block(self) -> None:
        parsed, findings = parse_document("# 没有块\n")
        self.assertIsNone(parsed)
        self.assertEqual(codes(findings), ["E_MS_BLOCK_MISSING"])

    def test_bad_json(self) -> None:
        parsed, findings = parse_document(FENCE + "codist-milestones\n{oops}\n" + FENCE)
        self.assertIsNone(parsed)
        self.assertEqual(codes(findings), ["E_MS_NOT_JSON"])


class DeriveRevTest(unittest.TestCase):
    def test_empty_ledger_starts_at_one(self) -> None:
        self.assertEqual(next_rev([]), 1)

    def test_rev_is_max_confirmed_plus_one(self) -> None:
        events = [
            {"type": "prd.registered", "object": {"kind": "prd", "id": "PRD-0001", "rev": 12}},
            {"type": "milestones.confirmed", "object": {"kind": "milestone", "id": "PLAN", "rev": 3}},
            {"type": "milestones.confirmed", "object": {"kind": "milestone", "id": "PLAN", "rev": 7}},
            {"type": "note.recorded", "object": {"kind": "note", "id": "n1"}},
        ]
        self.assertEqual(next_rev(events), 8)


class CommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "prd").mkdir(parents=True)
        (self.root / "docs").mkdir(parents=True)
        (self.root / "prd" / "PRD-0001.md").write_text(
            "# 样例\n\n" + FENCE + "codist-prd\n" + json.dumps(PRD_BLOCK, ensure_ascii=False) + "\n" + FENCE + "\n",
            encoding="utf-8",
        )
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(block()), encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_check_passes_on_valid_proposal(self) -> None:
        data = block()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": __import__("codist.canonical", fromlist=["prd_hash"]).prd_hash(PRD_BLOCK)}
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        self.assertEqual(main(["check", "--root", str(self.root)]), 0)

    def test_confirm_writes_plan_and_event(self) -> None:
        from codist.canonical import prd_hash as ph

        data = block()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": ph(PRD_BLOCK)}
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        plan = json.loads((self.root / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["requirement_milestone"]["REQ-03"], "M2")
        self.assertEqual(len(plan["milestones"]), 2)
        events = (self.root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(events[-1])["type"], "milestones.confirmed")

    def test_consecutive_confirms_increment_rev(self) -> None:
        from codist.canonical import prd_hash as ph

        data = block()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": ph(PRD_BLOCK)}
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        lines = (self.root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines()
        confirmed = [
            event for event in map(json.loads, lines) if event["type"] == "milestones.confirmed"
        ]
        # 现有语义不是幂等的：每次 confirm 都追加一条事件，rev 由账本最大值 +1 推导。
        self.assertEqual([event["seq"] for event in confirmed], [1, 2])
        self.assertEqual([event["object"]["rev"] for event in confirmed], [1, 2])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
