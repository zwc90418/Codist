"""T01 收据：已受理/已派发任务冻结（REQ-34 / AC-44）。

四类冻结字段各一条反例（删任务、换 id、改 traces、改 expected、改
``done_when.evidence``），加两条正例（未派发任务可动、只改描述可升版），
并断言拒绝路径没有新增产物 / REGISTRY 条目 / ``drawing.validated`` 事件。
全部离线：临时根里真注册 rev1，再拿候选 rev2 跑差集门。
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from codist import drawing
from codist.drawing_schema import accepted_freeze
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
        return drawing.check_file(path, root=self.root)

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
                support.write_candidate(root, support.resign(candidate)), root=root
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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
