"""里程碑划分：结构、归属唯一、先后环，以及确认落盘与落账。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.milestones import main, next_rev, parse_document, validate
from tests.registration_support import fixture_append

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


def block2(**overrides) -> dict:
    """``codist-milestones@2``：在 @1 之上加 arch 与 scale_hint（M4.2）。"""
    base = block(**overrides)
    base["schema"] = "codist/milestones@2"
    base["arch"] = {"id": "ARCH-0001", "rev": 1, "hash": "0" * 64}
    base["scale_hint"] = {
        "mode": "target_count",
        "target": 2,
        "derived_count": 2,
        "rationale": "样例按目标个数给两个里程碑；X% 只用于推导个数，不是每个里程碑的硬指标",
    }
    base.update(overrides)
    return base


def arch_block(prd_digest: str) -> dict:
    from codist.arch_schema import TECH_POINT_IDS

    return {
        "schema": "codist/arch@3",
        "arch_id": "ARCH-0001",
        "revision": 1,
        "title": "样例架构",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_digest},
        "components": [{"id": "core"}],
        "layers": [{"id": "domain", "role": "domain", "definition": "领域规则",
                    "depends_on": [], "rejects": ["含 I/O 的模块"]},
                   {"id": "cli", "role": "delivery", "definition": "交付入口",
                    "depends_on": ["domain"], "rejects": ["领域规则"]}],
        "modules": [{"id": "core", "component": "core", "layer": "domain"},
                    {"id": "entry", "component": "core", "layer": "cli"}],
        "drivers": [],
        "adrs": [],
        "technology": [{"point": point, "na": True, "reason": "样例不涉及"}
                       for point in TECH_POINT_IDS],
        "build_buy": [{"need": "样例", "options": ["自造"], "chosen": "自造",
                       "license": "n/a", "maintenance": "n/a", "exit_cost": "n/a",
                       "rejected_reason": "没有可复用项"}],
        "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
    }


def install_arch(root: Path, prd_digest: str) -> dict:
    """写 ``arch/ARCH-0001.md`` + 快照 + ``arch.registered``（@3，已签字）。"""
    from codist.arch_schema import content_digest
    from codist.arch_snapshot import write_snapshot
    from codist.ledger_store import Ledger

    block = arch_block(prd_digest)
    digest = content_digest(block)
    text = "# ARCH\n\n" + FENCE + "codist-arch\n" + json.dumps(block, ensure_ascii=False) + "\n" + FENCE + "\n"
    (root / "arch").mkdir(parents=True, exist_ok=True)
    (root / "arch" / "ARCH-0001.md").write_text(text, encoding="utf-8", newline="\n")
    snapshot = write_snapshot(root, "ARCH-0001", 1, text)
    fixture_append(Ledger(root),
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": "ARCH-0001", "rev": 1},
        {
            "schema": "codist/arch@3",
            "arch_id": "ARCH-0001",
            "revision": 1,
            "arch_hash": digest,
            "prd": block["prd"],
            "confirmation": {"by": "operator", "at": "2026-11-05T00:00:00+08:00"},
            "snapshot": snapshot,
        },
    )
    return {"id": "ARCH-0001", "rev": 1, "hash": digest}


def write_impact(root: Path, *, level: str = "none", affected: dict | None = None) -> Path:
    """写一条 ``impact@1``（默认 none）：确认门要求该对已有判定，缺记录按 major。"""
    from codist import arch_impact

    diff = {
        "base": {"arch_id": "ARCH-0001", "revision": 0, "hash": "0" * 64},
        "head": {"arch_id": "ARCH-0001", "revision": 1, "hash": "0" * 64},
        "components": {"added": [], "removed": []},
        "modules": {"added": [], "removed": [], "relayered": []},
        "drawings": {"affected": []},
        "flags": [],
    }
    record = arch_impact.make_record(
        value=arch_impact.pair("PRD-0001", 1, "ARCH-0001", 1),
        level=level,
        affected=affected or {},
        diff=diff,
        summary="样例：首版架构，无下游制品",
        rationale="样例判定",
        decided_by="operator",
        at="2026-11-05T00:00:00+08:00",
    )
    return arch_impact.write_record(root, record)


def write_placeholder(root: Path, revision: int, digest: str) -> None:
    from codist.review_placeholder import make_placeholder, write_placeholder as write

    write(root, make_placeholder(
        "milestones", "MILESTONES", revision, digest,
        reason="样例：里程碑计划尚未评审", target_milestone="M1",
        created_by="supervisor", at="2026-11-05T00:00:00+08:00",
    ))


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
        from codist.canonical import prd_hash as ph
        from codist.ledger_store import Ledger

        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "prd").mkdir(parents=True)
        (self.root / "docs").mkdir(parents=True)
        (self.root / "prd" / "PRD-0001.md").write_text(
            "# 样例\n\n" + FENCE + "codist-prd\n" + json.dumps(PRD_BLOCK, ensure_ascii=False) + "\n" + FENCE + "\n",
            encoding="utf-8",
        )
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(block()), encoding="utf-8")
        # REQ-114：上游 pin 只认账本里已注册的那一版，所以夹具根必须真有一份注册事件。
        fixture_append(Ledger(self.root),
            "prd.registered",
            {"role": "validator", "id": "codist.prd"},
            {"kind": "prd", "id": "PRD-0001", "rev": 1},
            {"prd_id": "PRD-0001", "revision": 1, "prd_hash": ph(PRD_BLOCK),
             "digest": ph(PRD_BLOCK), "title": "样例", "req_count": 3, "ac_count": 3,
             "confirmed_by": "agent", "confirmed_at": "2026-11-05T00:00:00+08:00"},
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_check_passes_on_valid_proposal(self) -> None:
        data = block()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": __import__("codist.canonical", fromlist=["prd_hash"]).prd_hash(PRD_BLOCK)}
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        self.assertEqual(main(["check", "--root", str(self.root)]), 0)

    def prepare_confirmable(self) -> dict:
        """写一份可确认的 @2 草案：已注册 ARCH + 两版占位。"""
        from codist.canonical import content_hash, prd_hash as ph
        from codist.milestones import plan_document

        data = block2()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": ph(PRD_BLOCK)}
        data["arch"] = install_arch(self.root, ph(PRD_BLOCK))
        write_impact(self.root)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        digest = content_hash(plan_document(data))
        write_placeholder(self.root, 1, digest)
        write_placeholder(self.root, 2, digest)
        return data

    def test_confirm_writes_plan_and_event(self) -> None:
        self.prepare_confirmable()
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        plan = json.loads((self.root / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["requirement_milestone"]["REQ-03"], "M2")
        self.assertEqual(len(plan["milestones"]), 2)
        self.assertEqual(plan["schema"], "codist/plan-milestones@2")
        self.assertEqual(plan["arch"]["id"], "ARCH-0001")
        self.assertEqual(plan["scale_hint"]["derived_count"], 2)
        events = (self.root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(events[-1])["type"], "milestones.confirmed")
        payload = json.loads(events[-1])["payload"]
        self.assertEqual(payload["arch"]["rev"], 1)
        self.assertEqual(payload["scale_hint"], {"mode": "target_count", "derived_count": 2})

    def test_consecutive_confirms_increment_rev(self) -> None:
        self.prepare_confirmable()
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 0)
        lines = (self.root / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines()
        confirmed = [
            event for event in map(json.loads, lines) if event["type"] == "milestones.confirmed"
        ]
        # 现有语义不是幂等的：每次 confirm 都追加一条事件，rev 由账本最大值 +1 推导。
        self.assertEqual([event["object"]["rev"] for event in confirmed], [1, 2])
        # seq 连续递增即可（夹具在 setUp 里已经写过一条 prd.registered）。
        sequences = [event["seq"] for event in confirmed]
        self.assertEqual(sequences, [sequences[0], sequences[0] + 1])

    def test_confirm_without_placeholder_is_refused(self) -> None:
        from codist.canonical import prd_hash as ph

        data = block2()
        data["prd"] = {"id": "PRD-0001", "rev": 1, "hash": ph(PRD_BLOCK)}
        data["arch"] = install_arch(self.root, ph(PRD_BLOCK))
        (self.root / "docs" / "MILESTONES.draft.md").write_text(proposal(data), encoding="utf-8")
        self.assertEqual(main(["confirm", "--root", str(self.root)]), 2)
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
