"""T04 收据：``drawing amend --reason repair`` 差集门与新 revision（REQ-38 / AC-50 / AC-51）。

正例：已派过工的图加一个 ``repair`` 任务 → rev n+1、REGISTRY 多一条、
``drawing.validated{reason:repair}``，rev n 与已受理任务原样保留。
反例：``--of`` 不对、动 scope / milestone、借 amend 加 build 任务、repair traces 越界、
已受理任务被改。提交原子性：三个持久化点逐点故障注入，三处均不变且不留 ``.tmp``。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, drawing_archive, registration_transaction
from codist.ledger_store import Ledger

from tests import change_support as support
from tests import test_alignment_flow as align_fx
from tests.registration_support import fixture_append


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def task_of(block: dict, task_id: str) -> dict:
    return next(task for task in block["tasks"] if task.get("task_id") == task_id)


def state(root: Path) -> dict[str, object]:
    registry = root / "drawings" / "REGISTRY.json"
    return {
        "events": len(Ledger(root).verified_events()),
        "registry": registry.read_bytes() if registry.exists() else b"",
        "artifacts": sorted(
            (path.name, path.read_bytes())
            for path in (root / "drawings").glob("*.rev*.json")
        ),
        "temps": sorted(path.name for path in (root / "drawings").glob("*.tmp")),
    }


class AmendRepairTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.rev1 = support.build_root(self.root)
        self.rev1_bytes = (self.root / "drawings" / "DRW-9002.rev1.json").read_bytes()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def amend(self, candidate: dict, *, of: int = 1, reason: str = "repair",
              root: Path | None = None) -> list[dict[str, str]]:
        path = support.write_candidate(root or self.root, support.resign(candidate))
        return drawing.amend_file(path, reason=reason, of=of, root=root or self.root)

    def test_repair_produces_a_new_revision(self) -> None:
        findings = self.amend(support.repair_candidate(self.rev1))
        self.assertEqual(findings, [])
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())
        self.assertEqual(
            (self.root / "drawings" / "DRW-9002.rev1.json").read_bytes(),
            self.rev1_bytes,
            "旧 revision 的产物必须逐字保留",
        )
        entries = json.loads(
            (self.root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8")
        )["entries"]
        self.assertEqual([entry["revision"] for entry in entries], [1, 2])
        validated = [
            event["payload"]
            for event in Ledger(self.root).verified_events()
            if event["type"] == "drawing.validated"
        ]
        self.assertEqual([item["revision"] for item in validated], [1, 2])
        self.assertEqual(validated[1]["reason"], "repair")
        self.assertNotIn("scope_change", validated[1], "repair 不写范围记录")

    def test_accepted_task_id_and_traces_survive(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        self.assertEqual(self.amend(support.repair_candidate(self.rev1)), [])
        document = json.loads(
            (self.root / "drawings" / "DRW-9002.rev2.json").read_text(encoding="utf-8")
        )
        task = next(item for item in document["tasks"] if item["task_id"] == "T01")
        self.assertEqual(task["traces"], task_of(self.rev1, "T01")["traces"])
        self.assertEqual(task["task_id"], "T01")

    def test_amend_is_idempotent(self) -> None:
        candidate = support.repair_candidate(self.rev1)
        self.assertEqual(self.amend(candidate), [])
        before = state(self.root)
        self.assertEqual(self.amend(candidate), [])
        self.assertEqual(state(self.root), before, "同一条 amend 不重复落事件、不改字节")

    def test_wrong_of_is_refused(self) -> None:
        candidate = support.repair_candidate(self.rev1)
        for wrong in (0, 2, 9):
            with self.subTest(of=wrong):
                findings = self.amend(candidate, of=wrong)
                self.assertIn("E_REVISION_NOT_MONOTONIC", codes(findings))
                self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_scope_change_under_repair_is_refused(self) -> None:
        findings = self.amend(support.scope_candidate(self.rev1))
        self.assertIn("E_SCOPE_FROZEN", codes(findings))
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_milestone_change_under_repair_is_refused(self) -> None:
        candidate = support.repair_candidate(self.rev1)
        candidate["milestone"] = "M8"
        findings = self.amend(candidate)
        self.assertIn("E_SCOPE_FROZEN", codes(findings))

    def test_build_task_under_repair_is_refused(self) -> None:
        candidate = support.scope_candidate(self.rev1)
        candidate.pop("scope_change", None)
        candidate["scope"] = dict(self.rev1["scope"])
        task_of(candidate, "T02")["traces"] = {
            "prd": dict(candidate["prd"]),
            "req_refs": ["REQ-01"],
            "ac_refs": ["AC-01"],
        }
        findings = self.amend(candidate)
        self.assertIn("E_SCOPE_FROZEN", codes(findings))
        self.assertTrue(any("只允许 repair / fix-only" in item["message"] for item in findings))

    def test_repair_traces_outside_scope_is_refused(self) -> None:
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T02")["traces"]["ac_refs"] = ["AC-02"]
        findings = self.amend(candidate)
        self.assertIn("E_AMEND_OUT_OF_SCOPE", codes(findings))
        self.assertTrue(any("AC-02" in item["message"] for item in findings))
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_changed_accepted_task_is_refused(self) -> None:
        support.mark_accepted(self.root, "DRW-9002", "T01")
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["expected"][0]["assert"] = "改了断言"
        findings = self.amend(candidate)
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))

    def accepted_deliverable_change(self) -> dict:
        Ledger(self.root).append(
            "task.accepted", {"role": "supervisor", "id": "sup"},
            {"kind": "task", "id": "DRW-9002/T01", "rev": 1},
            {"drawing_id": "DRW-9002", "task_id": "T01"},
        )
        return self.deliverable_change()

    def deliverable_change(self) -> dict:
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["deliverables"][0]["shape"] += "；明确返回值约束"
        return candidate

    def test_amend_reports_dropped_acceptances(self) -> None:
        candidate = self.accepted_deliverable_change()
        before = state(self.root)
        findings = self.amend(candidate)
        self.assertIn("E_AMEND_DROPS_ACCEPTED", codes(findings), findings)
        [drop] = [item for item in findings if item["code"] == "E_AMEND_DROPS_ACCEPTED"]
        self.assertEqual(drop["severity"], "block")
        self.assertIn("T01", drop["message"])
        self.assertIn("块变了", drop["message"])
        self.assertEqual(state(self.root), before)

    def test_amend_ack_lets_dropped_acceptances_through(self) -> None:
        path = support.write_candidate(self.root, support.resign(self.accepted_deliverable_change()))
        dropped: list[str] = []
        findings = drawing.amend_file(
            path, reason="repair", of=1, root=self.root,
            ack_drop_accepted=True, dropped=dropped,
        )
        self.assertEqual(findings, [])
        self.assertEqual(dropped, ["T01"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exit_code = drawing.main([
                "amend", str(path), "--reason", "repair", "--of", "1", "--root", str(self.root),
                "--ack-drop-accepted", "--json", "--now", "2026-11-19T00:00:00+08:00",
            ])
        self.assertEqual((exit_code, out.getvalue()), (0, "dropped=T01\n"))

    def test_amend_does_not_write_task_events(self) -> None:
        path = support.write_candidate(self.root, support.resign(self.accepted_deliverable_change()))
        before = Ledger(self.root).verified_events()
        findings = drawing.amend_file(
            path, reason="repair", of=1, root=self.root,
            ack_drop_accepted=True,
        )
        self.assertEqual(findings, [])
        after = Ledger(self.root).verified_events()
        self.assertEqual(after[:len(before)], before)
        self.assertEqual([event["type"] for event in after[len(before):]], ["drawing.validated"])

    def test_ack_does_not_override_task_removal_freeze(self) -> None:
        candidate = self.accepted_deliverable_change()
        candidate["tasks"].pop(0)
        findings = self.amend(candidate)
        [drop] = [item for item in findings if item["code"] == "E_AMEND_DROPS_ACCEPTED"]
        self.assertIn("T01（被删）", drop["message"])
        path = support.write_candidate(self.root, support.resign(candidate))
        dropped: list[str] = []
        findings = drawing.amend_file(
            path, reason="repair", of=1, root=self.root,
            ack_drop_accepted=True, dropped=dropped,
        )
        self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
        self.assertNotIn("E_AMEND_DROPS_ACCEPTED", codes(findings))
        self.assertEqual(dropped, [])
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())

    def test_cosmetic_change_does_not_require_ack(self) -> None:
        self.accepted_deliverable_change()
        candidate = support.repair_candidate(self.rev1)
        task_of(candidate, "T01")["title"] += "（排版）"
        self.assertEqual(self.amend(candidate), [])

    def test_other_revisions_and_unaccepted_tasks_do_not_require_ack(self) -> None:
        ledger = Ledger(self.root)
        payload = {"drawing_id": "DRW-9002", "task_id": "T01"}
        task = {"kind": "task", "id": "DRW-9002/T01"}
        ledger.append("task.accepted", {"role": "supervisor", "id": "sup"}, dict(task, rev=2), payload)
        ledger.append("task.activated", {"role": "supervisor", "id": "sup"}, dict(task, rev=1), payload)
        self.assertEqual(self.amend(self.deliverable_change()), [])

    def activate_drawing(self, drawing_id: str) -> None:
        Ledger(self.root).append(
            "drawing.activated", {"role": "supervisor", "id": "sup"},
            {"kind": "drawing", "id": drawing_id, "rev": 1},
            {"drawing": {"id": drawing_id, "rev": 1}},
        )

    def assert_contextual_acceptance_is_reported(self, task: dict) -> None:
        self.activate_drawing("DRW-9002")
        Ledger(self.root).append("task.accepted", {"role": "supervisor", "id": "sup"},
                                 {"kind": "task", **task}, {"task_id": "T01"})
        findings = self.amend(self.deliverable_change())
        self.assertIn("E_AMEND_DROPS_ACCEPTED", codes(findings), findings)

    def test_amend_reports_legacy_acceptance_without_revision(self) -> None:
        self.assert_contextual_acceptance_is_reported({"id": "DRW-9002/T01"})

    def test_amend_reports_bare_acceptance_in_active_drawing(self) -> None:
        self.assert_contextual_acceptance_is_reported({"id": "T01", "rev": 1})

    def test_amend_ignores_other_active_drawing_and_conflicting_task_id(self) -> None:
        support.register(self.root, support.foreign_block(support.tiny_prd(), "DRW-9003"))
        self.activate_drawing("DRW-9002")
        self.activate_drawing("DRW-9003")
        ledger = Ledger(self.root)
        ledger.append("task.accepted", {"role": "supervisor", "id": "sup"},
                      {"kind": "task", "id": "T01", "rev": 1}, {"task_id": "T01"})
        self.activate_drawing("DRW-9002")
        self.assertEqual(self.amend(self.deliverable_change()), [])
        ledger.append("task.accepted", {"role": "supervisor", "id": "sup"},
                      {"kind": "task", "id": "DRW-9002/T02", "rev": 1},
                      {"drawing_id": "DRW-9002", "task_id": "T01"})
        self.assertEqual(self.amend(self.deliverable_change()), [])

    def test_unknown_previous_revision_is_refused(self) -> None:
        (self.root / "drawings" / "DRW-9002.rev1.json").unlink()
        findings = self.amend(support.repair_candidate(self.rev1))
        self.assertIn("E_REVISION_NOT_MONOTONIC", codes(findings))


class AmendImpactContextTest(unittest.TestCase):
    def test_list_stage_wraps_impact_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = align_fx._seed_two_pair_repo(root)
            align_fx._write_v2_record(root, env["base_pair"], env["head_pair"], env["a4"], env["a5"])
            candidate = align_fx._compliant_v7_drawing(
                env["p2"], "DRW-0002", 2, "M2", env["pin_a5"], module="beta",
                req_refs=["REQ-02"], ac_refs=["AC-02"],
                ac_cmd=env["p2"]["acceptance"][2]["verify"]["cmd"], test_file="tests/test_beta.py",
            )
            path = align_fx._write_candidate(root, candidate)
            findings = drawing.check_file(path, root=root, stage="list", now=align_fx.NOW)
            self.assertFalse({"E_IMPACT_HOLD", "E_ALIGNMENT_REQUIRED"}.intersection(codes(findings)), findings)


class PriorRevisionTest(unittest.TestCase):
    """P1 复核：上一版的 scope / milestone 只从账本核过的内容取，不信 registry 附加字段。"""

    def test_registry_tampering_does_not_move_the_milestone(self) -> None:
        from codist.drawing_registry import prior_revision

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.build_root(root, drawing_id="DRW-9002")
            path = root / "drawings" / "REGISTRY.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["entries"][0]["milestone"] = "M8"
            data["entries"][0]["scope"] = {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]}
            path.write_text(json.dumps(data), encoding="utf-8")
            prior = prior_revision(
                root, "DRW-9002", 1, events=Ledger(root).verified_events()
            )
            self.assertIsNotNone(prior)
            self.assertEqual(prior["milestone"], "M9", "milestone 只认事件 payload")
            self.assertEqual(prior["scope"]["req_refs"], ["REQ-01"], "scope 由 traces 反推")

    def test_tampered_absence_of_milestone_fails_closed(self) -> None:
        from codist.drawing_registry import prior_revision

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.build_root(root, drawing_id="DRW-9002")
            path = root / "drawings" / "REGISTRY.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["entries"][0]["milestone"] = "M8"
            path.write_text(json.dumps(data), encoding="utf-8")
            # 事件里没有 milestone 时返回 None：调用方（amend）必须 fail-closed。
            prior = prior_revision(root, "DRW-9002", 1, events=[])
            self.assertIsNone(prior, "没有可核验事件就不拿索引冒充上一版")

    def test_legacy_event_reads_milestone_from_the_registered_markdown(self) -> None:
        """旧事件没有 milestone 时，退回 hash 对得上的已注册正文（不是 registry）。"""
        from codist.canonical import sha256_hex
        from codist.declarations import drawing_hash
        from codist.drawing_registry import (
            append_registry,
            artifact_bytes,
            prior_revision,
            write_artifact,
        )

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prd = support.seed_project(root)
            block = support.base_block(prd, drawing_id="DRW-9002", revision=1)
            support.write_block(root, block)  # 当前 md 仍是 rev1（未升版）
            write_artifact(root, block)
            data = artifact_bytes(block)
            fixture_append(Ledger(root),
                "drawing.validated",
                {"role": "validator", "id": "codist.drawing"},
                {"kind": "drawing", "id": "DRW-9002", "rev": 1},
                {
                    "drawing_id": "DRW-9002",
                    "revision": 1,
                    "drawing_hash": drawing_hash(block),
                    "json_hash": sha256_hex(data),
                    "prd": block["prd"],
                    "task_ids": ["T01"],
                },  # 旧格式：刻意不写 milestone
            )
            append_registry(root, {
                "drawing_id": "DRW-9002",
                "revision": 1,
                "drawing_hash": drawing_hash(block),
            })
            prior = prior_revision(
                root, "DRW-9002", 1, events=Ledger(root).verified_events()
            )
            self.assertIsNotNone(prior)
            self.assertEqual(prior["milestone"], "M9")


class CommitAtomicityTest(unittest.TestCase):
    """C-03：事件 / 产物 / REGISTRY 三个写点逐点故障注入，都不留半写。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.rev1 = support.build_root(self.root)
        self.candidate = support.repair_candidate(self.rev1)
        self.path = support.write_candidate(self.root, self.candidate)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def assert_untouched(self, before: dict[str, object]) -> None:
        self.assertEqual(state(self.root), before)
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev1.json").is_file())

    def test_artifact_failure_leaves_nothing(self) -> None:
        before = state(self.root)
        with mock.patch.object(drawing, "artifact_bytes", side_effect=RuntimeError("注入：产物")):
            with self.assertRaises(RuntimeError):
                drawing.amend_file(self.path, reason="repair", of=1, root=self.root)
        self.assert_untouched(before)

    def test_registry_failure_leaves_nothing(self) -> None:
        before = state(self.root)
        with mock.patch.object(drawing_archive, "publish_drawing_projections", side_effect=RuntimeError("注入：registry")):
            with self.assertRaises(RuntimeError):
                drawing.amend_file(self.path, reason="repair", of=1, root=self.root)
        after = state(self.root)
        self.assertEqual(after["events"], before["events"] + 1)
        self.assertEqual(after["registry"], before["registry"])
        self.assertEqual(drawing.amend_file(self.path, reason="repair", of=1, root=self.root), [])
        self.assertEqual(state(self.root)["events"], after["events"])

    def test_event_failure_leaves_nothing(self) -> None:
        before = state(self.root)
        with mock.patch.object(
            registration_transaction._Transaction, "commit", side_effect=RuntimeError("注入：事件")
        ):
            with self.assertRaises(RuntimeError):
                drawing.amend_file(self.path, reason="repair", of=1, root=self.root)
        after = state(self.root)
        self.assertEqual(after["events"], before["events"])
        self.assertEqual(after["registry"], before["registry"])
        self.assertEqual(after["temps"], [])

    def test_artifact_replace_failure_is_recoverable_by_rerun(self) -> None:
        """事件前快照替换失败：零事件追加、零临时文件残留；同一条 amend 重跑成功落事件与投影。"""
        before = state(self.root)
        real = os.replace

        def flaky(source, destination):
            if Path(destination).suffix == ".json" and Path(destination).name.startswith("DRW-"):
                raise OSError("注入：产物替换")
            return real(source, destination)

        with mock.patch.object(drawing_archive.os, "replace", side_effect=flaky):
            with self.assertRaises(OSError):
                drawing.amend_file(self.path, reason="repair", of=1, root=self.root)
        after_failure = state(self.root)
        self.assertEqual(after_failure["events"], before["events"],
                         "事件前快照替换失败时不得追加事件")
        self.assertEqual(after_failure["temps"], [], "临时文件必须清理")
        self.assertFalse((self.root / "drawings" / "DRW-9002.rev2.json").exists())
        # 重跑：正常追加事件，补齐快照与 REGISTRY。
        self.assertEqual(
            drawing.amend_file(self.path, reason="repair", of=1, root=self.root), []
        )
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())
        self.assertEqual(state(self.root)["events"], before["events"] + 1)

    def test_registry_replace_failure_is_recoverable_by_rerun(self) -> None:
        before = state(self.root)
        real = os.replace

        def flaky(source, destination):
            if Path(destination).name == "REGISTRY.json":
                raise OSError("注入：registry 替换")
            return real(source, destination)

        with mock.patch.object(drawing.os, "replace", side_effect=flaky):
            with self.assertRaises(OSError):
                drawing.amend_file(self.path, reason="repair", of=1, root=self.root)
        after_failure = state(self.root)
        self.assertEqual(after_failure["events"], before["events"] + 1)
        self.assertEqual(after_failure["temps"], [])
        self.assertEqual(after_failure["registry"], before["registry"], "索引还没换")
        self.assertEqual(
            drawing.amend_file(self.path, reason="repair", of=1, root=self.root), []
        )
        self.assertTrue((self.root / "drawings" / "DRW-9002.rev2.json").is_file())
        self.assertEqual(state(self.root)["events"], after_failure["events"])


class AmendCliTest(unittest.TestCase):
    def test_cli_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = support.build_root(root)
            path = support.write_candidate(root, support.repair_candidate(rev1))
            self.assertEqual(
                drawing.main(["amend", str(path), "--reason", "repair", "--of", "1",
                              "--root", str(root)]),
                0,
            )
            self.assertEqual(
                drawing.main(["amend", str(path), "--reason", "repair", "--of", "9",
                              "--root", str(root)]),
                2,
            )

    def test_bad_reason_is_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rev1 = support.build_root(root)
            path = support.write_candidate(root, support.repair_candidate(rev1))
            self.assertEqual(
                drawing.main(["amend", str(path), "--reason", "build", "--of", "1",
                              "--root", str(root)]),
                3,
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
