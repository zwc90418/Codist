"""T01 收据：已受理/已派发任务冻结（REQ-34 / AC-44）+ B6.5 派工接缝。

四类冻结字段各一条反例（删任务、换 id、改 traces、改 expected、改
``done_when.evidence``），加两条正例（未派发任务可动、只改描述可升版），
并断言拒绝路径没有新增产物 / REGISTRY 条目 / ``drawing.validated`` 事件。
全部离线：临时根里真注册 rev1，再拿候选 rev2 跑差集门。

B6.5 接缝：``DispatchProducerSeamTest`` 不手搓事件，用 B3 的真实 producer
（``dispatch.parse_spec`` + ``dispatch.request`` / ``dispatch.end``）在临时根写
派工事件，再走 ``drawing.amend_file`` / ``drawing.check_file``；真实
``payload.target`` 必须冻住任务。旧 ``payload.task_id`` 口径只在只读解析层兼容
（M4.5 的 payload 形状表已禁止把它写进新账本）。
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import dispatch, drawing
from codist.drawing_schema import accepted_freeze
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger

from tests import change_support as support


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def snapshot(root: Path) -> dict[str, object]:
    """一次提交会碰到的三个持久化点：事件条数、产物字节、REGISTRY 字节。"""
    ledger = Ledger(root)
    registry = root / "drawings" / "REGISTRY.json"
    artifacts = sorted(
        (path.name, path.read_bytes()) for path in (root / "drawings").glob("*.rev*.json")
    )
    return {
        "events": len(ledger.verified_events()),
        "registry": registry.read_bytes() if registry.exists() else b"",
        "artifacts": artifacts,
    }


def task_of(block: dict, task_id: str) -> dict:
    return next(task for task in block["tasks"] if task.get("task_id") == task_id)


class AcceptedFreezeUnitTest(unittest.TestCase):
    """纯差集：每类冻结改动都点名 E_REVISION_DROPS_ACCEPTED。"""

    def setUp(self) -> None:
        self.previous = {
            "drawing_id": "DRW-9002",
            "revision": 1,
            "tasks": [
                {
                    "task_id": "T01",
                    "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                    "expected": [{"id": "X-01", "assert": "x"}],
                    "done_when": {"evidence": ["C-01"], "fail": ["y"]},
                }
            ],
        }

    def test_dropped_task(self) -> None:
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, {"tasks": []}, ["T01"], findings)
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_renamed_task_is_a_drop(self) -> None:
        block = {"tasks": [dict(self.previous["tasks"][0], task_id="T03")]}
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, block, ["T01"], findings)
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_traces_changed(self) -> None:
        task = copy.deepcopy(self.previous["tasks"][0])
        task["traces"]["ac_refs"] = ["AC-02"]
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, {"tasks": [task]}, ["T01"], findings)
        self.assertTrue(any("traces" in item["path"] for item in findings))

    def test_expected_changed(self) -> None:
        task = copy.deepcopy(self.previous["tasks"][0])
        task["expected"][0]["assert"] = "改了断言"
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, {"tasks": [task]}, ["T01"], findings)
        self.assertTrue(any("expected" in item["path"] for item in findings))

    def test_evidence_changed(self) -> None:
        task = copy.deepcopy(self.previous["tasks"][0])
        task["done_when"]["evidence"] = ["C-99"]
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, {"tasks": [task]}, ["T01"], findings)
        self.assertTrue(any("done_when/evidence" in item["path"] for item in findings))

    def test_undispatched_task_may_change(self) -> None:
        task = {"task_id": "T02", "traces": {"req_refs": ["REQ-01"]}}
        findings: list[dict[str, str]] = []
        accepted_freeze(self.previous, {"tasks": [self.previous["tasks"][0], task]},
                        ["T01"], findings)
        self.assertEqual(findings, [], "未派发任务不在冻结集合里，改了也不报")


class FreezeOnRegistrationTest(unittest.TestCase):
    """真注册 rev1 后，用普通升版路径验证冻结差集与“拒绝不留痕”。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.rev1 = support.build_root(self.root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def register_rev2(self, block: dict) -> list[dict[str, str]]:
        path = support.write_candidate(self.root, block)
        return drawing.check_file(path, root=self.root, today=date(2026, 11, 19))

    def test_dropping_accepted_task_is_refused_without_side_effects(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        before = snapshot(self.root)
        candidate = support.repair_candidate(self.rev1)
        candidate["tasks"] = [
            task for task in candidate["tasks"] if task["task_id"] != "T01"
        ]
        candidate["entry"] = "T02"
        findings = self.register_rev2(support.resign(candidate))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertEqual(snapshot(self.root), before, "拒绝后事件/产物/REGISTRY 都不许变")

    def test_renaming_accepted_task_is_refused(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        candidate["tasks"][0]["task_id"] = "T09"
        candidate["entry"] = "T09"
        findings = self.register_rev2(support.resign(candidate))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_changing_accepted_traces_is_refused(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["traces"]["ac_refs"] = ["AC-02"]
        findings = self.register_rev2(support.resign(candidate))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_changing_accepted_expected_is_refused(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["expected"][0]["assert"] = "换一条断言"
        findings = self.register_rev2(support.resign(candidate))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_changing_accepted_evidence_is_refused(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["done_when"]["evidence"] = ["C-99"]
        findings = self.register_rev2(support.resign(candidate))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_description_only_change_is_allowed(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["title"] = "只改描述，不改 id/traces/断言/证据"
        findings = self.register_rev2(support.resign(candidate))
        self.assertEqual(findings, [], "只改描述可以升版")
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())
        self.assertTrue(
            (self.root / "drawings" / "DRW-9002.rev1.json").is_file(),
            "旧 revision 的产物必须还在",
        )

    def test_undispatched_task_may_be_edited(self) -> None:
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T02")["title"] = "未派发任务可以随便改"
        findings = self.register_rev2(support.resign(candidate))
        self.assertEqual(findings, [])

    def test_missing_prior_fails_closed(self) -> None:
        """读不到上一版产物时不猜：报冻结码并拒绝，不拿工作树冒充上一版。"""
        support.mark_accepted(self.root, "DRW-9002", "T01")
        (self.root / "drawings" / "DRW-9002.rev1.json").unlink()
        findings = self.register_rev2(support.repair_candidate(self.rev1))
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertIn("读不到", findings[0]["message"])


class NoArtifactOnRejectTest(unittest.TestCase):
    """C-02：拒绝路径逐个持久化点复核。"""

    def test_reject_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = support.build_root(root)
            support.mark_accepted(root, "DRW-9002", "T01")
            before = snapshot(root)
            candidate = support.repair_candidate(rev1)
            candidate["tasks"] = [task for task in candidate["tasks"] if task["task_id"] != "T01"]
            candidate["entry"] = "T02"
            findings = drawing.check_file(
                support.write_candidate(root, support.resign(candidate)), root=root,
                today=date(2026, 11, 19),
            )
            self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
            self.assertEqual(snapshot(root), before)
            self.assertFalse((root / "drawings" / "DRW-9002.rev2.json").exists())
            entries = json.loads(
                (root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8")
            )["entries"]
            self.assertEqual([entry["revision"] for entry in entries], [1])
            validated = [
                event
                for event in Ledger(root).verified_events()
                if event["type"] == "drawing.validated"
            ]
            self.assertEqual([event["payload"]["revision"] for event in validated], [1])


def dispatch_spec(
    root: Path, target: str, *, dispatch_id: str = "D-SEAM-0001"
) -> dispatch.DispatchSpec:
    """B3 的 dispatch spec：prompt 真落盘，字段走真实 ``parse_spec`` 校验。"""
    (root / "prompt.md").write_text("seam prompt\n", encoding="utf-8")
    return dispatch.parse_spec(
        {
            "schema": dispatch.SCHEMA,
            "dispatch_id": dispatch_id,
            "kind": "worker",
            "target": target,
            "runner": {"channel": "local", "vendor": "offline", "model": "seam-worker"},
            "timeout_s": 30,
            "prompt": {"path": "prompt.md"},
        },
        root,
    )


def record_dispatch(
    root: Path,
    target: str,
    *,
    ended: bool = True,
    dispatch_id: str = "D-SEAM-0001",
) -> None:
    """用真实 producer 写派工事件：``dispatch.request`` 与（可选）``dispatch.end``。"""
    spec = dispatch_spec(root, target, dispatch_id=dispatch_id)
    ledger = Ledger(root)
    dispatch.request(ledger, spec, "2026-11-05T00:00:00.000Z")
    ledger.append(
        dispatch.STARTED,
        {"role": "supervisor", "id": "codist.dispatch"},
        {"kind": "dispatch", "id": spec.dispatch_id},
        {"dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256},
        at="2026-11-05T00:00:00.500Z",
    )
    if ended:
        dispatch.end(
            ledger,
            spec,
            dispatch.Outcome("returned", 0, None, None, None),
            {"path": f"dispatch-runs/{dispatch_id}/excerpt.txt", "sha256": "0" * 64},
            "2026-11-05T00:00:01.000Z",
        )


def revised(block: dict, *, revision: int = 2) -> dict:
    """上一版机器块 → 下一版候选（只升 revision，改动由调用方做）。"""
    candidate = copy.deepcopy(block)
    candidate["revision"] = revision
    return candidate


def edit_expected(block: dict, task_id: str, text: str) -> None:
    task_of(block, task_id)["expected"][0]["assert"] = text


class DispatchFreezeContractTest(unittest.TestCase):
    """任务号解析单点：真实 target、ended 配对、``object.id`` 不是任务号。"""

    def test_real_requested_target_freezes(self) -> None:
        events = [
            {
                "type": "dispatch.requested",
                "object": {"kind": "dispatch", "id": "D-1"},
                "payload": {"dispatch_id": "D-1", "target": "T01"},
            }
        ]
        self.assertEqual(drawing._frozen_tasks(events, "DRW-9002"), {"T01"})

    def test_ended_half_pairs_with_requested(self) -> None:
        """ended 的 payload 没有 target：按 dispatch_id 回查 requested 半对。"""
        events = [
            {
                "type": "dispatch.requested",
                "object": {"kind": "dispatch", "id": "D-1"},
                "payload": {"dispatch_id": "D-1", "target": "T01"},
            },
            {
                "type": "dispatch.ended",
                "object": {"kind": "dispatch", "id": "D-1"},
                "payload": {"dispatch_id": "D-1", "outcome": "returned"},
            },
        ]
        self.assertEqual(drawing._frozen_tasks(events, "DRW-9002"), {"T01"})

    def test_ended_pairing_is_exercised_without_requested_in_the_freeze_loop(self) -> None:
        """直接打解析单点：有配对表时 ended → T01；没有配对表时 ended → None。

        上面的集合断言会被 requested 自己的冻结结果掩盖（禁用 ended 解析也照样
        ``{"T01"}``），所以这里绕开 ``_frozen_tasks`` 的并集，单独证明配对分支。
        """
        requested = {
            "type": "dispatch.requested",
            "object": {"kind": "dispatch", "id": "D-1"},
            "payload": {"dispatch_id": "D-1", "target": "T01"},
        }
        ended = {
            "type": "dispatch.ended",
            "object": {"kind": "dispatch", "id": "D-1"},
            "payload": {"dispatch_id": "D-1", "outcome": "returned"},
        }
        targets = drawing._dispatch_targets([requested, ended])
        self.assertEqual(targets, {"D-1": "T01"})
        self.assertEqual(drawing._frozen_task_id(ended, targets), "T01")
        self.assertIsNone(drawing._frozen_task_id(ended, {}))

    def test_ended_only_does_not_use_dispatch_id_as_task(self) -> None:
        events = [
            {
                "type": "dispatch.ended",
                "object": {"kind": "dispatch", "id": "D-1"},
                "payload": {"dispatch_id": "D-1", "outcome": "returned"},
            }
        ]
        self.assertEqual(
            drawing._frozen_tasks(events, "DRW-9002"),
            set(),
            "ended 单独出现时不知道 target；dispatch_id 不能冒充任务号",
        )

    def test_object_id_fallback_requires_task_kind(self) -> None:
        events = [
            {"type": "task.accepted", "object": {"kind": "task", "id": "T05"}, "payload": {}},
            {
                "type": "dispatch.requested",
                "object": {"kind": "dispatch", "id": "T06"},
                "payload": {"dispatch_id": "D-2"},
            },
        ]
        self.assertEqual(drawing._frozen_tasks(events, "DRW-9002"), {"T05"})


class DispatchProducerSeamTest(unittest.TestCase):
    """B6.5 接缝：真实 producer 写的派工事件必须被冻结门消费。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def amend_repair(self, rev1: dict, mutate, *, of: int = 1) -> list[dict[str, str]]:
        candidate = revised(rev1, revision=of + 1)
        mutate(candidate)
        path = support.write_candidate(self.root, support.resign(candidate))
        return drawing.amend_file(path, reason="repair", of=of, root=self.root, today=date(2026, 11, 19))

    def test_dispatched_expected_change_is_refused(self) -> None:
        rev1 = support.build_root(self.root, drawing_id="DRW-9020")
        record_dispatch(self.root, "T01")
        before = snapshot(self.root)
        findings = self.amend_repair(
            rev1, lambda block: edit_expected(block, "T01", "接缝：已派工任务改断言")
        )
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertEqual(snapshot(self.root), before, "拒绝后事件/产物/REGISTRY 都不许变")
        self.assertFalse((self.root / "drawings" / "DRW-9020.rev2.json").exists())

    def test_dispatched_traces_change_is_refused_by_upgrade_check(self) -> None:
        rev1 = support.build_root(self.root, drawing_id="DRW-9021")
        record_dispatch(self.root, "T01")
        candidate = revised(rev1)
        task_of(candidate, "T01")["traces"]["ac_refs"] = ["AC-02"]
        findings = drawing.check_file(
            support.write_candidate(self.root, support.resign(candidate)), root=self.root,
            today=date(2026, 11, 19),
        )
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertFalse((self.root / "drawings" / "DRW-9021.rev2.json").exists())

    def test_undispatched_task_in_same_drawing_stays_editable(self) -> None:
        rev1 = support.two_task_rev1(self.root, drawing_id="DRW-9004")
        record_dispatch(self.root, "T02")
        # T01 没派工：改断言放行，rev2 真落盘。
        first = revised(rev1)
        edit_expected(first, "T01", "接缝：未派工任务可改")
        path = support.write_candidate(self.root, support.resign(first))
        self.assertEqual(drawing.amend_file(path, reason="repair", of=1, root=self.root, today=date(2026, 11, 19)), [])
        # T02 已派工：同一张图里改它的断言必须被冻住。
        findings = self.amend_repair(
            first, lambda block: edit_expected(block, "T02", "接缝：已派工任务不可改"), of=2
        )
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_requested_half_without_ended_still_freezes(self) -> None:
        rev1 = support.build_root(self.root, drawing_id="DRW-9022")
        record_dispatch(self.root, "T01", ended=False)
        findings = self.amend_repair(
            rev1, lambda block: edit_expected(block, "T01", "半对也要冻")
        )
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def test_unknown_dispatch_target_freezes_no_task(self) -> None:
        rev1 = support.build_root(self.root, drawing_id="DRW-9023")
        record_dispatch(self.root, "T99")
        findings = self.amend_repair(
            rev1, lambda block: edit_expected(block, "T01", "未知 target 不误伤 T01")
        )
        self.assertEqual(findings, [], "target 不在上一版任务表里：不冻任何任务，也不崩")
        self.assertTrue((self.root / "drawings" / "DRW-9023.rev2.json").is_file())

    def test_legacy_task_id_payload_still_freezes(self) -> None:
        """旧口径：dispatch payload 里写 ``task_id`` 而不是 ``target``。

        M4.5 起 ``payload`` 形状表只收真实 producer 的键，这种旧形状**不能再写进
        新账本**；但只读解析层（``drawing._frozen_task_id``）仍认它，历史/夹具事件
        不会因为收紧写入面而读不出来。
        """
        rev1 = support.build_root(self.root, drawing_id="DRW-9024")
        legacy = {
            "type": "dispatch.requested",
            "object": {"kind": "dispatch", "id": "D-LEGACY-0001"},
            "payload": {"task_id": "T01", "drawing_id": "DRW-9024"},
        }
        self.assertEqual(drawing._frozen_task_id(legacy, {}), "T01")
        self.assertEqual(drawing._frozen_tasks([legacy], "DRW-9024"), {"T01"})
        # 收紧写入面：旧 payload 缺 producer 的必填键，append 必须拒绝。
        with self.assertRaises(LedgerError):
            Ledger(self.root).append(
                "dispatch.requested",
                {"role": "supervisor", "id": "tests.legacy"},
                {"kind": "dispatch", "id": "D-LEGACY-0001"},
                {"task_id": "T01", "drawing_id": "DRW-9024"},
            )
        self.assertTrue((self.root / "drawings" / "DRW-9024.rev1.json").is_file())
        self.assertEqual(rev1["drawing_id"], "DRW-9024")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
