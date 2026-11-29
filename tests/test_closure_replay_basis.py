"""收口重放依据（``codist/replay-basis@1``）的离线夹具。

被测对象是 io 层的 ``plan_inputs.read_replay_basis`` / ``apply_replay_basis`` 与
domain 层的 ``closure_model.l1_closure``。这里只用临时目录与手搓的 inputs/results，
不跑任何真实套件、不读真实账本。

设计要点：依据不新增"放行分支"——它只往任务的 ``done_when.evidence`` 里补一条
``<门>.basis`` 的同命令绿灯，红转绿仍走既有的 ``pair_id`` 通道。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import closure_model, plan_inputs

RED_CMD = "{python} -m unittest tests.test_p2_debt_gate"
CAP = "operator@2026-11-29:gate-consistency#M9"


def _task(drawing: str = "DRW-0031", task: str = "T01", gate: str = "C-01", expect: int = 1) -> dict:
    return {
        "drawing": drawing, "task": task, "duplicate_step_ids": [],
        "evidence": [{"id": gate, "cmd": RED_CMD, "expect_exit": expect, "expect_code": None}],
    }


def _results(drawing: str = "DRW-0031", task: str = "T01", gate: str = "C-01",
             actual: int = 0, pair: bool = True) -> dict:
    key = f"{drawing}/{task}/{gate}"
    tasks = {key: {"actual_exit": actual, "output_sha256": "a" * 64, "actual_code": None, "content_sha256": None}}
    if pair:
        tasks[f"{drawing}/{task}/{gate}.basis"] = {"actual_exit": 0, "output_sha256": "b" * 64,
                                                  "actual_code": None, "content_sha256": None}
    return {"tasks": tasks, "acs": {}}


def _entry(**over: object) -> dict:
    entry = {"kind": "red_reverified", "drawing": "DRW-0031", "task": "T01", "gate": "C-01",
             "cmd": RED_CMD, "exit_code": 0, "output_sha256": "a" * 64,
             "verified_at": "2026-11-29T16:40:00+08:00", "by": "supervisor", "capability_ref": CAP}
    entry.update(over)
    return entry


class BasisFile(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / "docs" / "closure" / "replay-basis").mkdir(parents=True)

    def _write(self, doc: object) -> None:
        (self.root / "docs" / "closure" / "replay-basis" / "M9.json").write_text(
            json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def test_indexes_both_kinds(self) -> None:
        self._write({"schema": "codist/replay-basis@1", "milestone": "M9", "entries": [
            _entry(),
            {"kind": "superseded", "drawing": "DRW-0043", "task": "T01",
             "superseded_by": "DRW-0046/T01", "capability_ref": CAP},
        ]})
        basis = plan_inputs.read_replay_basis(self.root, "M9")
        self.assertEqual(len(basis["red_reverified"]), 1)
        self.assertEqual(len(basis["superseded"]), 1)

    def test_missing_file_is_empty(self) -> None:
        self.assertEqual(plan_inputs.read_replay_basis(self.root, "M9"), {})

    def test_malformed_or_wrong_schema_is_empty(self) -> None:
        (self.root / "docs" / "closure" / "replay-basis" / "M9.json").write_text("{", encoding="utf-8")
        self.assertEqual(plan_inputs.read_replay_basis(self.root, "M9"), {})
        self._write({"schema": "codist/replay-basis@9", "milestone": "M9", "entries": [_entry()]})
        self.assertEqual(plan_inputs.read_replay_basis(self.root, "M9"), {})
        self._write({"schema": "codist/replay-basis@1", "milestone": "M8", "entries": [_entry()]})
        self.assertEqual(plan_inputs.read_replay_basis(self.root, "M9"), {})

    def test_entries_that_do_not_self_certify_are_dropped(self) -> None:
        self._write({"schema": "codist/replay-basis@1", "milestone": "M9", "entries": [
            _entry(exit_code=1),
            _entry(gate="", cmd=""),
            _entry(kind="waived"),
            {"kind": "superseded", "drawing": "DRW-0043", "task": "T01"},
        ]})
        basis = plan_inputs.read_replay_basis(self.root, "M9")
        self.assertEqual(basis["red_reverified"], [])
        self.assertEqual(basis["superseded"], [])


class Injected(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / "docs" / "closure" / "replay-basis").mkdir(parents=True)

    def _write(self, entries: list[dict]) -> None:
        (self.root / "docs" / "closure" / "replay-basis" / "M9.json").write_text(
            json.dumps({"schema": "codist/replay-basis@1", "milestone": "M9", "entries": entries},
                       ensure_ascii=False), encoding="utf-8")

    def _inputs(self, task: dict) -> dict:
        return {"milestone": "M9", "tasks": plan_inputs.apply_replay_basis([task], self.root, "M9"), "acs": []}

    def test_without_basis_the_flip_is_a_gap(self) -> None:
        inputs = self._inputs(_task())
        self.assertEqual(len(inputs["tasks"][0]["evidence"]), 1)
        self.assertTrue(any(item.get("gap") for item in closure_model.l1_closure(inputs, _results(pair=False))))

    def test_matching_basis_adds_green_pair_and_tolerates_the_flip(self) -> None:
        self._write([_entry()])
        inputs = self._inputs(_task())
        self.assertEqual([item["id"] for item in inputs["tasks"][0]["evidence"]], ["C-01", "C-01.basis"])
        findings = closure_model.l1_closure(inputs, _results())
        self.assertFalse(any(item.get("gap") for item in findings))
        flipped = [item for item in findings if item.get("red_control_flipped")]
        self.assertEqual(len(flipped), 1)
        self.assertEqual(flipped[0]["pair_id"], "C-01.basis")

    def test_command_mismatch_injects_nothing(self) -> None:
        self._write([_entry(cmd=RED_CMD + " extra")])
        inputs = self._inputs(_task())
        self.assertEqual(len(inputs["tasks"][0]["evidence"]), 1)
        self.assertTrue(any(item.get("gap") for item in closure_model.l1_closure(inputs, _results(pair=False))))

    def test_real_regression_still_fails(self) -> None:
        self._write([_entry()])
        inputs = self._inputs(_task())
        self.assertTrue(any(item.get("gap") for item in closure_model.l1_closure(inputs, _results(actual=2))))

    def test_expect_code_negative_is_not_tolerated(self) -> None:
        self._write([_entry()])
        task = _task()
        task["evidence"][0]["expect_code"] = "E_FIELD_OUT_OF_RANGE"
        inputs = self._inputs(task)
        self.assertTrue(any(item.get("gap") for item in closure_model.l1_closure(inputs, _results())))

    def test_superseded_task_drops_out(self) -> None:
        self._write([{"kind": "superseded", "drawing": "DRW-0043", "task": "T01",
                      "superseded_by": "DRW-0046/T01", "capability_ref": CAP}])
        inputs = self._inputs(_task(drawing="DRW-0043"))
        self.assertEqual(inputs["tasks"], [])
        self.assertEqual(closure_model.l1_closure(inputs, _results(drawing="DRW-0043")), [])

    def test_superseded_does_not_hide_another_task(self) -> None:
        self._write([{"kind": "superseded", "drawing": "DRW-0043", "task": "T01",
                      "superseded_by": "DRW-0046/T01", "capability_ref": CAP}])
        inputs = self._inputs(_task())
        self.assertEqual(len(inputs["tasks"]), 1)
        self.assertTrue(any(item.get("gap") for item in closure_model.l1_closure(inputs, _results(pair=False))))


if __name__ == "__main__":
    unittest.main()
