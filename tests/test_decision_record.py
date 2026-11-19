"""AC-79 收据：五段裁决记录的校验、引用与不可变（DRW-0002 / T03 D-01…D-03）。

五条必须证明的事：

1. **缺段拒**：五段缺任何一段都报 ``E_DECISION_INCOMPLETE`` 并点名缺的段；
2. **无记录拒**：``decision_refs`` 指不到记录（或 ``proposed`` 的缺口没人指到）报
   ``E_DECISION_MISSING``；
3. **引用放行**：跨任务引用一条真实记录不产生任何 finding；
4. **改写 decision 段拒**：同一 id 的 ``decision`` 段变了，``check_supersession``
   报 ``E_DECISION_REOPENED``；
5. **同一 gap 第二次裁决拒**：新 id 复写同一 gap 报 ``E_DECISION_REOPENED``。

另加两条反向约束：``@1``、0 条记录的 DRW-0001 不因“没有记录”被判红；本图 28 条
记录逐条通过 ``decision#check``（C-02 的单元面）。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import decision, drawing
from codist.drawing_parse import parse_document

from tests.drawing_support import minimal_drawing
from tests.support import ROOT, codes_of, copy_unclosed_root

FIXTURE = ROOT / "tests" / "fixtures" / "declarations" / "decision-incomplete.md"
DRAWING_0002 = ROOT / "drawings" / "DRW-0002.md"
DRAWING_0001 = ROOT / "drawings" / "DRW-0001.md"


def sample_record(**overrides) -> dict:
    record = {
        "id": "DEC-01",
        "gap": "缺口：某条路径的属主在两张图里都声明了",
        "options": "①让 0001 继续拥有 ②按模块 path_prefix 判给 0002",
        "decision": "②：写权只认模块 path_prefix + 本图 modules 声明",
        "owner": "supervisor",
        "revisit": "下一张图注册时核对",
    }
    record.update(overrides)
    return record


def block_with(records=None, refs=None) -> dict:
    block = minimal_drawing(schema="codist/drawing@2")
    declarations = {"authority_of": ["decision#check"]}
    if records is not None:
        declarations["decisions"] = records
    if refs is not None:
        declarations["decision_refs"] = refs
    block["tasks"][0]["declarations"] = declarations
    return block


def second_task(block: dict, task_id: str = "T02") -> dict:
    task = copy.deepcopy(block["tasks"][0])
    task["task_id"] = task_id
    task["depends_on"] = ["T01"]
    block["tasks"].append(task)
    return task


def check(block: dict) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    decision.check(block, findings)
    return findings


def read_block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


class DecisionShapeTest(unittest.TestCase):
    def test_complete_record_passes(self) -> None:
        self.assertEqual(check(block_with([sample_record()], ["DEC-01"])), [])

    def test_every_section_is_required(self) -> None:
        for section in decision.DECISION_SECTIONS:
            with self.subTest(section=section):
                record = sample_record()
                record.pop(section)
                findings = check(block_with([record]))
                self.assertEqual(codes_of(findings), ["E_DECISION_INCOMPLETE"])
                self.assertTrue(findings[0]["path"].endswith(f"/{section}"), findings[0])
                self.assertIn(section, findings[0]["message"])

    def test_blank_section_is_rejected(self) -> None:
        for section in decision.DECISION_SECTIONS:
            with self.subTest(section=section):
                findings = check(block_with([sample_record(**{section: "   "})]))
                self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings))

    def test_owner_must_be_a_known_role(self) -> None:
        """空字符串之外的形状也判：owner 不是 operator/supervisor 即拒。"""
        findings = check(block_with([sample_record(owner="worker")]))
        self.assertEqual(codes_of(findings), ["E_DECISION_INCOMPLETE"])
        self.assertTrue(findings[0]["path"].endswith("/owner"))
        self.assertIn("worker", findings[0]["message"])

    def test_options_must_not_be_a_copy_of_decision(self) -> None:
        record = sample_record(options=sample_record()["decision"])
        findings = check(block_with([record]))
        self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings))
        self.assertTrue(any(item["path"].endswith("/options") for item in findings))

    def test_id_shape_is_checked(self) -> None:
        for identity in ("DEC-1", "DEC-001", "dec-01", "", "DEC-AB"):
            with self.subTest(identity=identity):
                findings = check(block_with([sample_record(id=identity)]))
                self.assertIn("E_DECISION_INCOMPLETE", codes_of(findings))
                self.assertTrue(any(item["path"].endswith("/id") for item in findings))

    def test_status_is_a_closed_set(self) -> None:
        findings = check(block_with([sample_record(status="cancelled")]))
        self.assertEqual(codes_of(findings), ["E_DECISION_INCOMPLETE"])
        self.assertTrue(findings[0]["path"].endswith("/status"))

    def test_decisions_must_be_a_list(self) -> None:
        block = block_with()
        block["tasks"][0]["declarations"]["decisions"] = {"id": "DEC-01"}
        findings = check(block)
        self.assertEqual(codes_of(findings), ["E_DECISION_INCOMPLETE"])
        self.assertTrue(findings[0]["path"].endswith("/declarations/decisions"))


class DecisionReferenceTest(unittest.TestCase):
    def test_reference_to_record_in_another_task_is_accepted(self) -> None:
        """引用放行：记录定义在 T01，T02 只写 decision_refs。"""
        block = block_with([sample_record()], [])
        second_task(block)["declarations"] = {
            "authority_of": ["decision#check"],
            "decision_refs": ["DEC-01"],
        }
        self.assertEqual(check(block), [])

    def test_reference_without_record_is_missing(self) -> None:
        findings = check(block_with(None, ["DEC-99"]))
        self.assertEqual(codes_of(findings), ["E_DECISION_MISSING"])
        self.assertIn("DEC-99", findings[0]["message"])
        self.assertTrue(findings[0]["path"].endswith("/decision_refs/0"))

    def test_proposed_gap_must_be_referenced(self) -> None:
        """未覆盖缺口（proposed）必须被 decision_refs 指到。"""
        record = sample_record(status="proposed")
        self.assertEqual(codes_of(check(block_with([record]))), ["E_DECISION_MISSING"])
        self.assertEqual(check(block_with([record], ["DEC-01"])), [])

    def test_reference_items_must_be_dec_ids(self) -> None:
        findings = check(block_with([sample_record()], ["DEC-01", "ADR-001"]))
        self.assertEqual(codes_of(findings), ["E_DECISION_INCOMPLETE"])
        self.assertTrue(findings[0]["path"].endswith("/decision_refs/1"))


class DecisionImmutabilityTest(unittest.TestCase):
    def supersede(self, before: list[dict], after: list[dict]) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        decision.check_supersession(block_with(before), block_with(after), findings)
        return findings

    def test_duplicate_id_is_reopened(self) -> None:
        records = [sample_record(), sample_record(gap="另一个缺口")]
        findings = check(block_with(records))
        self.assertIn("E_DECISION_REOPENED", codes_of(findings))
        self.assertTrue(any(item["path"].endswith("/id") for item in findings))

    def test_same_gap_twice_is_reopened_in_one_block(self) -> None:
        records = [sample_record(), sample_record(id="DEC-02")]
        findings = check(block_with(records))
        self.assertEqual(codes_of(findings), ["E_DECISION_REOPENED"])
        self.assertTrue(findings[0]["path"].endswith("/gap"))
        self.assertIn("DEC-01", findings[0]["message"])

    def test_same_gap_under_new_id_is_reopened_across_revisions(self) -> None:
        findings = self.supersede(
            [sample_record()], [sample_record(id="DEC-02")]
        )
        self.assertEqual(codes_of(findings), ["E_DECISION_REOPENED"])
        self.assertIn("gap", findings[0]["path"])

    def test_decision_section_cannot_be_rewritten(self) -> None:
        findings = self.supersede(
            [sample_record()], [sample_record(decision="③：改成 operator 裁决")]
        )
        self.assertEqual(codes_of(findings), ["E_DECISION_REOPENED"])
        self.assertTrue(findings[0]["path"].endswith("/decision"))
        self.assertIn("不可改写", findings[0]["message"])

    def test_untouched_record_is_not_reopened(self) -> None:
        self.assertEqual(self.supersede([sample_record()], [sample_record()]), [])

    def test_status_only_moves_forward(self) -> None:
        allowed = [("proposed", "decided"), ("decided", "done"), ("proposed", "done")]
        rejected = [("decided", "proposed"), ("done", "decided"), ("done", "proposed")]
        for before, after in allowed:
            with self.subTest(before=before, after=after, expected="ok"):
                self.assertEqual(
                    self.supersede(
                        [sample_record(status=before)], [sample_record(status=after)]
                    ),
                    [],
                )
        for before, after in rejected:
            with self.subTest(before=before, after=after, expected="reopened"):
                findings = self.supersede(
                    [sample_record(status=before)], [sample_record(status=after)]
                )
                self.assertIn("E_DECISION_REOPENED", codes_of(findings))
                self.assertTrue(findings[0]["path"].endswith("/status"))

    def test_can_transition_helper_matches_the_machine(self) -> None:
        self.assertTrue(decision.can_transition(None, "proposed"))
        self.assertTrue(decision.can_transition("proposed", "decided"))
        self.assertTrue(decision.can_transition("decided", "done"))
        self.assertFalse(decision.can_transition("done", "decided"))
        with self.assertRaises(ValueError):
            decision.status_rank("cancelled")


class DecisionDrawingReceiptTest(unittest.TestCase):
    def test_drawing_0002_has_28_complete_records(self) -> None:
        block = read_block(DRAWING_0002)
        records = decision.records_of(block)
        self.assertEqual(len(records), 28)
        self.assertEqual(len(set(decision.ids_of(block))), 28)
        for record in records:
            for section in decision.DECISION_SECTIONS:
                self.assertTrue(str(record.get(section, "")).strip(), (record["id"], section))
        self.assertEqual(check(block), [])
        self.assertEqual(
            drawing.check_file(DRAWING_0002, stage="list", root=ROOT, today=date(2026, 11, 19)), []
        )

    def test_drawing_0001_without_records_is_not_rejected(self) -> None:
        """@1、0 条记录：没有缺口就不需要记录，旧图必须仍然 pass。"""
        # rev24 起 DRW-0001 是 @2 且有 6 条记录；@1 的存量事实用 rev23 注册态快照证明。
        block = json.loads((ROOT / "drawings" / "DRW-0001.rev23.json").read_text(encoding="utf-8"))
        self.assertEqual(block["revision"], 23)
        self.assertEqual(decision.records_of(block), [])
        self.assertEqual(check(block), [])

    def test_drawing_0001_rev24_has_six_complete_records(self) -> None:
        block = read_block(DRAWING_0001)
        records = decision.records_of(block)
        self.assertEqual(len(records), 6)
        for record in records:
            for section in decision.DECISION_SECTIONS:
                self.assertTrue(str(record.get(section, "")).strip(), (record["id"], section))
        self.assertEqual(check(block), [])
        findings = drawing.check_file(DRAWING_0001, stage="list", root=ROOT, today=date(2026, 11, 19))
        errors = [item for item in findings if item["code"].startswith("E_")]
        self.assertEqual(errors, [], findings)
        warnings = [(item["code"], item["path"]) for item in findings if item["code"].startswith("W_")]
        self.assertCountEqual(warnings, [
            ("W_ORDER_DECLARED_ONLY", "/tasks/3/depends_on/0"),
            ("W_ORDER_DECLARED_ONLY", "/tasks/5/depends_on/0"),
        ], findings)

    def test_incomplete_fixture_is_rejected_by_the_registration_cli(self) -> None:
        body = read_block(FIXTURE)
        record = body["tasks"][0]["declarations"]["decisions"][0]
        self.assertEqual(set(record), {"id", "gap", "options", "decision", "revisit"})
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_unclosed_root(tmp)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = drawing.main(["check", str(FIXTURE), "--root", str(root)])
        output = out.getvalue()
        self.assertEqual(code, 2, output)
        self.assertTrue(output.splitlines()[0].startswith("E_DECISION_INCOMPLETE"), output)
        self.assertIn("owner", output.splitlines()[0])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
