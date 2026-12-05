"""T02 收据：scope 增删留痕与 ``removed_refs[]``（REQ-35 / AC-52）。

正例：加新 REQ 并挂任务、移出未被派发任务引用的 REQ 且写全四段去向。
反例：缩减缺 ``removed_refs``、缺一段、虚报一条、已受理任务仍认领已移出条目、
普通升版悄悄缩 scope。范围记录落在 ``drawing.validated.payload.scope_change``。
"""

from __future__ import annotations

import copy
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import drawing
from codist.drawing_schema import scope_delta
from codist.ledger_store import Ledger

from tests import change_support as support


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def task_of(block: dict, task_id: str) -> dict:
    return next(task for task in block["tasks"] if task.get("task_id") == task_id)


def scope_events(root: Path) -> list[dict]:
    return [
        event["payload"]
        for event in Ledger(root).verified_events()
        if event["type"] == "drawing.validated"
        and event["payload"].get("reason") == "scope"
    ]


PREVIOUS = {
    "drawing_id": "DRW-9002",
    "revision": 1,
    "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
}


class ScopeDeltaUnitTest(unittest.TestCase):
    def test_pure_addition_records_added_refs(self) -> None:
        block = {"scope": {"req_refs": ["REQ-01", "REQ-02"], "ac_refs": ["AC-01"]}}
        findings: list[dict[str, str]] = []
        record = scope_delta(PREVIOUS, block, [], findings)
        self.assertEqual(findings, [])
        self.assertEqual(record["added_refs"], ["REQ-02"])
        self.assertEqual(record["removed_refs"], [])

    def test_reduction_requires_complete_record(self) -> None:
        block = {"scope": {"req_refs": [], "ac_refs": ["AC-01"]}}
        findings: list[dict[str, str]] = []
        scope_delta(PREVIOUS, block, [], findings)
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))

    def test_reduction_with_record_keeps_four_fields(self) -> None:
        block = {
            "scope": {"req_refs": [], "ac_refs": ["AC-01"]},
            "scope_change": {"removed_refs": [{
                "ref": "REQ-01", "to": "DRW-9003",
                "approved_by": "operator", "at": "2026-11-05T01:00:00.000Z",
            }]},
        }
        findings: list[dict[str, str]] = []
        record = scope_delta(PREVIOUS, block, [], findings)
        self.assertEqual(findings, [])
        self.assertEqual(
            record["removed_refs"],
            [{"ref": "REQ-01", "to": "DRW-9003",
              "approved_by": "operator", "at": "2026-11-05T01:00:00.000Z"}],
        )

    def test_record_for_a_ref_outside_the_delta_is_refused(self) -> None:
        block = {
            "scope": {"req_refs": [], "ac_refs": ["AC-01"]},
            "scope_change": {"removed_refs": [
                {"ref": "REQ-01", "to": "DRW-9003", "approved_by": "operator", "at": "x"},
                {"ref": "AC-09", "to": "DRW-9003", "approved_by": "operator", "at": "x"},
            ]},
        }
        findings: list[dict[str, str]] = []
        scope_delta(PREVIOUS, block, [], findings)
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))
        self.assertTrue(any("AC-09" in item["message"] for item in findings))

    def test_frozen_task_still_claiming_removed_ref(self) -> None:
        block = {
            "scope": {"req_refs": [], "ac_refs": ["AC-01"]},
            "scope_change": {"removed_refs": [{
                "ref": "REQ-01", "to": "DRW-9003", "approved_by": "operator", "at": "x",
            }]},
            "tasks": [{"task_id": "T01", "traces": {"req_refs": ["REQ-01"], "ac_refs": []}}],
        }
        findings: list[dict[str, str]] = []
        scope_delta(PREVIOUS, block, ["T01"], findings)
        self.assertIn("E_SCOPE_FROZEN", codes(findings))


class ScopeAmendTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def amend(self, candidate: dict, reason: str = "scope") -> list[dict[str, str]]:
        path = support.write_candidate(self.root, support.resign(candidate))
        return drawing.amend_file(path, reason=reason, of=1, root=self.root, today=date(2026, 11, 19))

    def test_adding_a_requirement_with_a_task_passes(self) -> None:
        rev1 = support.build_root(self.root)
        findings = self.amend(support.scope_candidate(rev1))
        self.assertEqual(findings, [])
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())
        payloads = scope_events(self.root)
        self.assertEqual(len(payloads), 1)
        self.assertEqual(payloads[0]["scope_change"]["added_refs"], ["AC-02", "REQ-02"])

    def test_removing_an_unclaimed_requirement_with_destination_passes(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        findings = self.amend(support.scope_reduction_candidate(rev1))
        self.assertEqual(findings, [])
        record = scope_events(self.root)[0]["scope_change"]
        self.assertEqual([entry["ref"] for entry in record["removed_refs"]],
                         ["AC-02", "REQ-02"])
        for entry in record["removed_refs"]:
            self.assertEqual(sorted(entry), ["approved_by", "at", "ref", "to"])

    def test_reduction_without_removed_refs_is_refused(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        candidate = support.scope_reduction_candidate(rev1)
        candidate.pop("scope_change")
        findings = self.amend(candidate)
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_reduction_missing_approved_by_is_refused(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        candidate = support.scope_reduction_candidate(rev1)
        for entry in candidate["scope_change"]["removed_refs"]:
            entry.pop("approved_by")
        findings = self.amend(candidate)
        self.assertIn("E_FIELD_MISSING", codes(findings), "四段缺一段必须被结构门拒绝")
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings), "差集门也要点名缺去向")
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_accepted_task_still_claiming_removed_ref_is_refused(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        support.mark_accepted(self.root, "DRW-9002", "T02")
        candidate = support.scope_reduction_candidate(rev1)
        # 保留 T02：它仍 traces REQ-02/AC-02，而这两条已被移出 scope。
        candidate["tasks"].append(copy.deepcopy(task_of(rev1, "T02")))
        candidate["architecture"] = copy.deepcopy(rev1["architecture"])
        findings = self.amend(candidate)
        self.assertIn("E_SCOPE_FROZEN", codes(findings))
        self.assertTrue(
            any("已派发/已受理任务 T02" in item["message"] for item in findings),
            "必须点名是哪个已受理任务仍认领移出条目",
        )

    def test_plain_revision_bump_dropping_scope_is_refused(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        candidate = support.scope_reduction_candidate(rev1)
        candidate.pop("scope_change")
        candidate = support.resign(candidate)
        findings = drawing.check_file(
            support.write_candidate(self.root, candidate), root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_scope_amend_without_any_delta_is_refused(self) -> None:
        rev1 = support.build_root(self.root)
        candidate = support.repair_candidate(rev1)  # 只加 repair 任务，scope 没动
        findings = self.amend(candidate)
        self.assertIn("E_SCOPE_FROZEN", codes(findings))

    def test_scope_amend_cannot_drop_an_accepted_task(self) -> None:
        """两种 amend 理由共用冻结门（AC-44）：scope 缩减不能顺手删已受理任务。"""
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9002")
        support.mark_accepted(self.root, "DRW-9002", "T02")
        candidate = support.scope_reduction_candidate(rev1)
        findings = self.amend(candidate)  # 已连同 T02 一起删除
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_plain_revision_bump_records_the_scope_change(self) -> None:
        """REQ-35“每次变更留一条范围记录”也覆盖普通升版，不只是 amend。"""
        rev1 = support.build_root(self.root)
        candidate = support.scope_candidate(rev1)
        findings = drawing.check_file(
            support.write_candidate(self.root, support.resign(candidate)), root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertEqual(findings, [])
        payload = [
            event["payload"]
            for event in Ledger(self.root).verified_events()
            if event["type"] == "drawing.validated"
            and event["payload"].get("revision") == 2
        ][0]
        self.assertEqual(payload.get("reason"), "scope")
        self.assertEqual(payload["scope_change"]["added_refs"], ["AC-02", "REQ-02"])

    def test_bogus_removed_refs_without_a_delta_is_refused(self) -> None:
        """没有真移出条目时，removed_refs 不许虚报（P2：空差集也要核对）。"""
        delta = scope_delta(
            {"drawing_id": "DRW-9002", "revision": 1,
             "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}},
            {"scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
             "scope_change": {"removed_refs": [{
                 "ref": "REQ-02", "to": "DRW-9003",
                 "approved_by": "operator", "at": "2026-11-05",
             }]}},
            [],
            (findings := []),
        )
        self.assertEqual(delta["removed_refs"], [])
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))


class ScopeRecordTest(unittest.TestCase):
    """C-02：drawing.validated 里同时有 added_refs 与带去向的 removed_refs。"""

    def test_record_lives_in_the_validated_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = support.two_task_rev1(root, drawing_id="DRW-9002")
            path = support.write_candidate(root, support.scope_reduction_candidate(rev1))
            self.assertEqual(
                drawing.amend_file(path, reason="scope", of=1, root=root, today=date(2026, 11, 19)), []
            )
            payload = scope_events(root)[0]
            self.assertEqual(payload["reason"], "scope")
            self.assertEqual(payload["scope_change"]["added_refs"], [])
            self.assertEqual(
                {entry["to"] for entry in payload["scope_change"]["removed_refs"]},
                {"DRW-9003"},
            )
            # 事件里的 scope_change 是审计记录，不是当前 scope：payload 不再有 scope 键。
            self.assertNotIn("scope", payload)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
