"""DRW-0003/T02 D-04 收据：三层判据的拒收面与出口码。

五组拒绝各走一次（摘 REQ 覆盖、改坏 AC 命令、改证据退出码、删 manual 记录、
删一条 ac_deferred），另加幂等一组（同证据重复 confirm；收口后证据再变也按
milestone_id 幂等退 0，事件是历史事实）与两条退出码断言（有缺口 check 退 2 且
逐条列出；判据全绿时 check 退 0，哪怕事件还没写）。
“收口后再升 revision”的冻结面归 T04 的 ``tests/test_milestone_frozen.py``；
closure 只判证据，不判 revision（codex P1-3）。
全部用临时 root 与纯函数夹具，不拿本仓的 M2 当负例。
"""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from codist import closure, ledger_store
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash

PRD = {
    "schema": "codist/prd@2",
    "prd_id": "PRD-0001",
    "revision": 1,
    "title": "夹具 PRD",
    "requirements": [
        {"req_id": "REQ-01", "acceptance": ["AC-01", "AC-02", "AC-04"]},
        {"req_id": "REQ-02", "acceptance": ["AC-03"]},
        {"req_id": "REQ-09", "acceptance": ["AC-09"]},
    ],
    "acceptance": [
        {"ac_id": "AC-01", "verify": {"kind": "command", "cmd": "{python} -c pass",
                                      "expect_exit": 0}},
        {"ac_id": "AC-02", "verify": {"kind": "manual", "steps": ["归 M5"]}},
        {"ac_id": "AC-03", "verify": {"kind": "file", "path": "docs/marker.txt",
                                      "contains": "ok"}},
        {"ac_id": "AC-04", "verify": {"kind": "manual", "steps": ["人工确认"]}},
        {"ac_id": "AC-09", "verify": {"kind": "command", "cmd": "{python} -c pass",
                                      "expect_exit": 0}},
    ],
}

PLAN = {
    "schema": "codist/plan-milestones@1",
    "milestones": [{"id": "M1"}, {"id": "M2"}],
    "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M1", "REQ-09": "M2"},
}

MANUAL = [
    {"ac_id": "AC-02", "owner": "supervisor", "due": "2099-12-31", "by": "", "at": "",
     "evidence": "", "status": "open"},
    {"ac_id": "AC-04", "owner": "supervisor", "due": "2099-12-31", "by": "operator",
     "at": "2026-01-01T00:00:00+08:00", "evidence": "dispatch/M1/manual.jsonl",
     "status": "verified"},
]

CLOSURE = {
    "schema": "codist/closure@1",
    "milestone": "M1",
    "status": "closed",
    "at": "2026-01-01T00:00:00.000Z",
    "by": "supervisor",
    "basis": "夹具的历史收口依据",
    "note": "旧的文档级收口",
    "evidence": {"tests": "旧文档级证据", "ledger_events": 0},
    "ac_deferred": [
        {"ac_id": "AC-02", "owner": "supervisor", "due_milestone": "M5",
         "destination": "M5 的督导 tick 循环"},
    ],
    "deferred": [],
    "exceptions": [{"id": "fixture", "reason": "历史例外", "owner": "supervisor", "due": "none"}],
    "review": {"at": "2026-01-01T00:00:00.000Z", "verdict": "夹具"},
    "manual": {"total": 2},
    "not_an_event": True,
}


def _step(number: int, step_id: str, command: str, expect: int) -> dict:
    return {"n": number, "action": "复跑证据",
            "run": {"id": step_id, "cmd": command, "expect_exit": expect}}


def drawing_block(*, red_control: bool = False) -> dict:
    t02_steps = [_step(1, "C-01", "{python} -c exit(0)", 1), _step(2, "C-02", "{python} -c exit(0)", 0)] if red_control else [_step(1, "C-01", "{python} -c exit(0)", 0)]
    return {
        "schema": "codist/drawing@2",
        "drawing_id": "DRW-0001",
        "revision": 1,
        "title": "夹具图纸",
        "milestone": "M1",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
        "scope": {"req_refs": ["REQ-01", "REQ-02", "REQ-09"],
                  "ac_refs": ["AC-01", "AC-02", "AC-03", "AC-04"]},
        "entry": "T01",
        "architecture": {
            "layers": [{"id": "io", "may_depend_on": [], "must_not_depend_on": []}],
            "modules": [], "forbidden_edges": [], "entrypoints": [], "wiring": [],
            "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
        },
        "tasks": [
            {
                "task_id": "T01", "title": "绿灯任务",
                "steps": [_step(1, "C-01", "{python} -c pass", 0)],
                "done_when": {"evidence": ["C-01"], "fail": ["命令退出 0 但没有断言"]},
                "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01", "AC-03", "AC-04"]},
                "declarations": {},
            },
            {
                "task_id": "T02", "title": "红转绿控制" if red_control else "普通绿灯任务",
                "steps": t02_steps,
                "done_when": {"evidence": ["C-01", "C-02"] if red_control else ["C-01"],
                              "fail": ["红控制没有配对绿灯"] if red_control else ["绿步必须退出 0"]},
                "traces": {"req_refs": ["REQ-02"], "ac_refs": []},
                "declarations": {},
            },
        ],
        "forbidden": [".git/**"],
    }


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_prd(root: Path, block: dict) -> None:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    (root / "prd").mkdir(parents=True, exist_ok=True)
    (root / "prd" / "PRD-0001.md").write_text(
        f"# 夹具\n\n正文不是契约。\n\n```codist-prd\n{body}\n```\n", encoding="utf-8")


def read_prd(root: Path) -> dict:
    return json.loads((root / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
                      .split("```codist-prd\n", 1)[1].split("\n```", 1)[0])


def write_drawing(root: Path, block: dict) -> None:
    body = json.dumps(block, ensure_ascii=False, indent=2)
    (root / "drawings").mkdir(parents=True, exist_ok=True)
    (root / "drawings" / "DRW-0001.md").write_text(
        f"# 夹具\n\n正文不是契约。\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")
    _write_json(root / "drawings" / "REGISTRY.json", {
        "schema": "codist/drawing-registry@1",
        "entries": [{
            "at": "2026-01-01T00:00:00.000Z", "drawing_id": "DRW-0001",
            "revision": block["revision"], "drawing_hash": drawing_hash(block),
            "prd_hash": "0" * 64,
        }],
    })


def read_drawing(root: Path) -> dict:
    block, errors = parse_document(
        (root / "drawings" / "DRW-0001.md").read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    return block


def build_root(parent: str | Path, *, red_control: bool = False) -> Path:
    root = Path(parent) / "repo"
    for name in ("prd", "drawings", "docs", "dispatch/M1"):
        (root / name).mkdir(parents=True, exist_ok=True)
    _write_json(root / "docs" / "plan.milestones.json", PLAN)
    write_prd(root, copy.deepcopy(PRD))
    write_drawing(root, drawing_block(red_control=red_control))
    (root / "dispatch" / "M1" / "manual.jsonl").write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in MANUAL),
        encoding="utf-8")
    _write_json(root / "docs" / "closure" / "M1.json", copy.deepcopy(CLOSURE))
    (root / "docs" / "marker.txt").write_text("ok\n", encoding="utf-8")
    return root


def run(root: Path, *args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = closure.main([*args, "--root", str(root)])
    return code, out.getvalue(), err.getvalue()


def events(root: Path) -> list[dict]:
    return ledger_store.Ledger(root).events()


def projection(root: Path) -> dict:
    return json.loads((root / "docs" / "closure" / "M1.json").read_text(encoding="utf-8"))


class Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = build_root(self._tmp.name)

    def mutate_prd(self, change) -> None:
        block = read_prd(self.root)
        change(block)
        write_prd(self.root, block)

    def mutate_drawing(self, change) -> None:
        block = read_drawing(self.root)
        change(block)
        write_drawing(self.root, block)

    def mutate_closure(self, change) -> None:
        document = copy.deepcopy(CLOSURE)
        change(document)
        _write_json(self.root / "docs" / "closure" / "M1.json", document)

    def check(self) -> tuple[int, str, str]:
        return run(self.root, "check", "--milestone", "M1")

    def confirm(self) -> tuple[int, str, str]:
        return run(self.root, "confirm", "--milestone", "M1")


class MilestoneCloseTest(Fixture):
    def test_green_check_exits_zero_before_any_event(self) -> None:
        code, out, err = self.check()
        self.assertEqual(code, 0, out + err)
        self.assertIn("未收口", out)
        self.assertEqual(events(self.root), [], "check 只判不写")

    def test_reverse_scope_is_not_a_gap(self) -> None:
        # 图 scope 含别的里程碑的 REQ-09 不是本图的负例（反向归属归 REQ-65）。
        code, out, err = self.check()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("REQ-09", out)

    def test_confirm_writes_one_event_and_keeps_the_projection(self) -> None:
        code, out, err = self.confirm()
        self.assertEqual(code, 0, out + err)
        records = events(self.root)
        self.assertEqual(len(records), 1)
        event = records[0]
        self.assertEqual(event["type"], "milestone.closed")
        self.assertEqual(event["actor"], {"role": "validator", "id": "codist.closure"})
        self.assertEqual(set(event["payload"]), {"milestone_id", "evidence_digest"})
        self.assertEqual(event["payload"]["milestone_id"], "M1")
        document = projection(self.root)
        self.assertEqual(document["status"], "closed")
        self.assertFalse(document["not_an_event"])
        self.assertEqual(document["by"], "codist.closure")
        self.assertEqual(document["at"], event["at"])
        self.assertEqual(document["ledger_seq"], event["seq"])
        self.assertEqual(document["evidence_digest"], event["payload"]["evidence_digest"])
        self.assertIn("事件是权威", document["note"])
        self.assertEqual(document["ac_deferred"], CLOSURE["ac_deferred"])
        self.assertEqual(document["deferred"], [])
        self.assertEqual(document["exceptions"], CLOSURE["exceptions"])
        self.assertEqual(document["review"], CLOSURE["review"])
        self.assertEqual(document["manual"], CLOSURE["manual"])
        self.assertEqual(document["basis"], CLOSURE["basis"])
        self.assertEqual(document["document_evidence"], CLOSURE["evidence"])
        kinds = {entry["kind"] for entry in document["evidence"]}
        self.assertTrue({"command", "file", "manual", "deferred"} <= kinds)

    def test_accepted_legacy_red_control_flips_and_records_pair_id(self) -> None:
        """已受理无 basis 的历史 @2 红转绿保留 legacy@1 留痕、pair_id 与 expect/actual 合同。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp, red_control=True)
            ledger_store.Ledger(root).append(
                "task.accepted", {"role": "supervisor", "id": "fixture-sup"},
                {"kind": "task", "id": "DRW-0001/T02"}, {"task_id": "T02", "drawing_id": "DRW-0001"},
                at="2026-01-01T00:00:00+08:00",
            )
            code, out, err = run(root, "check", "--milestone", "M1")
            self.assertEqual(code, 0, out + err)
            self.assertIn("红转绿控制", out, "红转绿控制必须留痕，不能静默跳过")
            c_code, c_out, c_err = run(root, "confirm", "--milestone", "M1")
            self.assertEqual(c_code, 0, c_out + c_err)
            document = projection(root)
            flipped = [entry for entry in document["evidence"] if entry.get("red_control_flipped")]
            self.assertEqual([entry["id"] for entry in flipped], ["C-01"])
            self.assertEqual(flipped[0]["pair_id"], "C-02")
            self.assertEqual((flipped[0]["expect"], flipped[0]["actual"]), (1, 0))

    def test_unaccepted_legacy_red_control_is_rejected(self) -> None:
        """R2-02：从未受理的 @2 红转绿不得借用 legacy@1 放行，confirm 必须退 2 且零追加。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp, red_control=True)
            code, out, err = run(root, "check", "--milestone", "M1", "--json")
            self.assertEqual(code, 2, out + err)
            payload = json.loads(out)
            hist_by = {r["task"]: r for r in payload["policy_columns"]["historical"]["tasks"]}
            self.assertEqual(hist_by["DRW-0001/T02"]["status"], "unaccepted")
            self.assertFalse(payload["policy_columns"]["current"]["ok"])
            self.assertTrue(any(g["subject"] == "DRW-0001/T02/C-01" for g in payload["gaps"]))
            c_code, _c_out, _c_err = run(root, "confirm", "--milestone", "M1")
            self.assertEqual(c_code, 2)
            self.assertEqual(events(root), [])

    def test_repeat_confirm_is_idempotent(self) -> None:
        self.assertEqual(self.confirm()[0], 0)
        code, out, err = self.confirm()
        self.assertEqual(code, 0, out + err)
        self.assertIn("已收口", out)
        self.assertEqual(len(events(self.root)), 1, "同证据重复 confirm 不得追加事件")

    def test_missing_req_coverage_is_rejected(self) -> None:
        self.mutate_drawing(lambda block: block["scope"]["req_refs"].remove("REQ-02"))
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("REQ-02", out)
        self.assertEqual(events(self.root), [])

    def test_broken_ac_command_is_rejected(self) -> None:
        self.mutate_prd(lambda block: block["acceptance"][0]["verify"].__setitem__(
            "cmd", "{python} -c fail"))
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("AC-01", out)

    def test_evidence_exit_mismatch_is_rejected(self) -> None:
        def change(block: dict) -> None:
            block["tasks"][0]["steps"][0]["run"]["expect_exit"] = 1
        self.mutate_drawing(change)
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("DRW-0001/T01/C-01", out)

    def test_missing_manual_record_is_rejected(self) -> None:
        records = [item for item in MANUAL if item["ac_id"] != "AC-04"]
        (self.root / "dispatch" / "M1" / "manual.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records),
            encoding="utf-8")
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("AC-04", out)

    def test_ac_deferred_removal_uncovers_the_ac(self) -> None:
        self.mutate_closure(lambda doc: doc.__setitem__("ac_deferred", []))
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("AC-02", out)

    def test_file_evidence_missing_is_a_gap(self) -> None:
        (self.root / "docs" / "marker.txt").unlink()
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("AC-03", out)

    def test_changed_evidence_after_close_appends_a_new_event(self) -> None:
        """append-only：证据变了追加一条新的 ``milestone.closed``，旧事件原样保留。

        ``check`` 只拿**最新**一条判 ``event_digest_matches``（重收口）。旧语义“按
        milestone_id 永久幂等、永不追加”无法让重收口对齐当日证据；2026-11-04 第 10 轮
        operator 的 P4 明确要求“写新 milestone.closed、旧 seq108 标历史不删”。判据
        （L0/L1）与冻结面不变，旧事件仍不可改写。
        """
        self.assertEqual(self.confirm()[0], 0)
        first = [event for event in events(self.root)
                 if event["type"] == "milestone.closed"]
        self.assertEqual(len(first), 1)
        first_payload = dict(first[0]["payload"])

        def change(block: dict) -> None:
            block["tasks"][0]["steps"].append(_step(2, "C-03", "{python} -c pass", 0))
            block["tasks"][0]["done_when"]["evidence"].append("C-03")

        self.mutate_drawing(change)
        self.assertEqual(self.check()[0], 0, "新证据本身全绿")
        code, out, err = self.confirm()
        self.assertEqual(code, 0, out + err)
        self.assertIn("已写入 milestone.closed", out)
        closed = [event for event in events(self.root)
                  if event["type"] == "milestone.closed"]
        self.assertEqual(len(closed), 2, "证据变了追加新事件；旧事件不删")
        self.assertEqual(closed[0]["payload"], first_payload, "旧事件不得被改写")

    def test_check_lists_every_gap(self) -> None:
        self.mutate_drawing(lambda block: block["scope"]["req_refs"].remove("REQ-02"))
        self.mutate_prd(lambda block: block["acceptance"][0]["verify"].__setitem__(
            "cmd", "{python} -c fail"))
        code, out, err = self.check()
        self.assertEqual(code, 2, out + err)
        self.assertIn("缺口 2", out)
        self.assertIn("REQ-02", out)
        self.assertIn("AC-01", out)

    def test_confirm_refuses_gaps_without_writing(self) -> None:
        records = [item for item in MANUAL if item["ac_id"] != "AC-04"]
        (self.root / "dispatch" / "M1" / "manual.jsonl").write_text(
            "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records),
            encoding="utf-8")
        code, _out, _err = self.confirm()
        self.assertEqual(code, 2)
        self.assertEqual(events(self.root), [], "有缺口 confirm 不得写事件")


if __name__ == "__main__":
    unittest.main()
