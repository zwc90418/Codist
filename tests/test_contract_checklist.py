"""AC-80 / AC-58 / AC-65 收据：注册前八问、字段认领、谓词闭集与 manual 记录（T04）。

覆盖合同 D-01…D-04 的五组反面：

1. **八问**：缺项报 ``E_CHECKLIST_MISSING``、答案指不到报 ``E_CHECKLIST_DANGLING``；
   顺序参与判定、第九问不许加；没有声明 ``checklist`` 的图（DRW-0001）不判。
2. **字段认领**：必填字段的认领 REQ 不在 scope 时报 ``E_FIELD_NO_REQUIREMENT``；
   门闸是图里声明 ``contracts: codist/checklist``（本图 T04），旧图不套新语义。
3. **谓词**：``intent=yellow`` 与 ``prerequisite=task_blocked(T01)`` 被拒；
   ``package_installed`` 真/假两态可用 ``prerequisite_holds`` 判。
4. **manual**：12 条 ``open`` 记录形状合法；缺文件判未验证；缺字段、过期、
   重复各自被拒。

八问与字段认领的正面收据是两张真图在机器层仍全绿（C-02/C-03 的单元面）。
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

from codist import checklist, drawing
from codist.drawing_codes import DRAWING_CODES
from codist.drawing_parse import parse_document

from tests.drawing_support import minimal_drawing
from tests.support import ROOT, codes_of, copy_unclosed_root

DRAWING_0002 = ROOT / "drawings" / "DRW-0002.md"
DRAWING_0001 = ROOT / "drawings" / "DRW-0001.md"
MISSING_QUESTION = ROOT / "tests" / "fixtures" / "declarations" / "missing-question.md"
DANGLING_DECISION = ROOT / "tests" / "fixtures" / "declarations" / "dangling-decision.md"
MANUAL = ROOT / "dispatch" / "M1" / "manual.jsonl"
TODAY = date(2026, 10, 24)

# F12：测试侧的固定字面量（golden）。实现常量若漂移，这些断言先红。
GOLDEN_QUESTIONS = ("属主", "错误码", "顺序", "幂等", "锁", "配置", "确定性", "证据")
GOLDEN_MANUAL_AC = ("AC-02", "AC-05", "AC-07", "AC-33", "AC-34", "AC-37",
                    "AC-54", "AC-57", "AC-58", "AC-59", "AC-60", "AC-61")
GOLDEN_MANUAL_DUE = "2026-12-31"  # P1-4：12 条 due 的统一续期日（不是 2026-11-06）
GOLDEN_MANUAL_FIELDS = {"ac_id", "owner", "due", "by", "at", "evidence", "status"}


def read_block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def block_0002() -> dict:
    return read_block(DRAWING_0002)


def task_of(block: dict, task_id: str) -> dict:
    return next(task for task in block["tasks"] if task["task_id"] == task_id)


def check(block: dict, root: Path = ROOT) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    checklist.check(block, findings, root)
    return findings


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def cli(*argv: str) -> tuple[int, list[str]]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = drawing.main(list(argv))
    return code, [line for line in out.getvalue().splitlines() if line.strip()]


class EightQuestionsTest(unittest.TestCase):
    def test_real_drawing_answers_all_eight_in_fixed_order(self) -> None:
        block = block_0002()
        checklist_block = task_of(block, "T04")["declarations"]["checklist"]
        self.assertEqual([item["q"] for item in checklist_block], list(GOLDEN_QUESTIONS))
        self.assertEqual(check(block), [])

    def test_contract_constants_match_golden(self) -> None:
        """F12：八问、12 条 manual AC、七个字段以测试里的字面量为准。"""
        self.assertEqual(tuple(GOLDEN_QUESTIONS), checklist.QUESTIONS)
        self.assertEqual(tuple(GOLDEN_MANUAL_AC), checklist.MANUAL_AC_IDS)
        self.assertEqual(GOLDEN_MANUAL_FIELDS, set(checklist.MANUAL_FIELDS))

    def test_drawing_0001_has_no_checklist_and_is_not_judged(self) -> None:
        block = read_block(DRAWING_0001)
        self.assertTrue(all("checklist" not in t["declarations"] for t in block["tasks"]))
        self.assertEqual(check(block), [])
        # 八问与 ARCH pin 无关：本用例只证明“没有 checklist 的图不判八问”。
        # 真图已升 @7，这里降回 @5：@7 才有的步骤/产物字段要一并去掉，
        # 否则结构层报 E_FIELD_UNKNOWN（与 rev28 降回 @5 时去掉 ARCH pin 同一口径）。
        legacy = copy.deepcopy(block)
        legacy["schema"] = "codist/drawing@5"
        legacy["architecture"].pop("arch", None)
        for task in legacy["tasks"]:
            for step in task.get("steps", []):
                for key in ("do", "intent", "expect"):
                    step.pop(key, None)
            for deliverable in task.get("deliverables", []):
                for key in ("produces", "consumes", "not_consumed"):
                    deliverable.pop(key, None)
        self.assertEqual(drawing.validate_machine(legacy, stage="list", today=TODAY), [])

    def test_missing_question_fixture_is_rejected_with_missing_code(self) -> None:
        findings = check(read_block(MISSING_QUESTION))
        self.assertEqual(codes(findings), ["E_CHECKLIST_MISSING"])
        self.assertEqual(findings[0]["path"], "/tasks/0/declarations/checklist/7")
        self.assertIn("证据", findings[0]["message"])

    def test_missing_question_fixture_exits_two_with_missing_first_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_unclosed_root(tmp)
            code, lines = cli("check", str(MISSING_QUESTION), "--root", str(root))
        self.assertEqual(code, 2)
        self.assertTrue(lines[0].startswith("E_CHECKLIST_MISSING"), lines[0])

    def test_dangling_decision_fixture_is_rejected(self) -> None:
        findings = check(read_block(DANGLING_DECISION))
        self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
        self.assertIn("DEC-99", findings[0]["message"])

    def test_dangling_decision_fixture_exits_two_with_dangling_first_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_unclosed_root(tmp)
            code, lines = cli("check", str(DANGLING_DECISION), "--root", str(root))
        self.assertEqual(code, 2)
        self.assertTrue(lines[0].startswith("E_CHECKLIST_DANGLING"), lines[0])

    def test_questions_are_judged_by_position(self) -> None:
        block = copy.deepcopy(block_0002())
        values = task_of(block, "T04")["declarations"]["checklist"]
        values.reverse()
        findings = check(block)
        missing = [item for item in findings if item["code"] == "E_CHECKLIST_MISSING"]
        self.assertEqual(len(missing), 8)
        self.assertIn("属主", missing[0]["message"])
        self.assertEqual(missing[0]["path"], "/tasks/3/declarations/checklist/0/q")

    def test_ninth_question_is_rejected(self) -> None:
        block = copy.deepcopy(block_0002())
        values = task_of(block, "T04")["declarations"]["checklist"]
        values.append({"q": "裁决", "ref": "AC-79"})
        findings = check(block)
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes(findings))

    def test_empty_answer_is_missing(self) -> None:
        block = copy.deepcopy(block_0002())
        task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = "  "
        findings = check(block)
        self.assertEqual(codes(findings), ["E_CHECKLIST_MISSING"])
        self.assertTrue(findings[0]["path"].endswith("/0/ref"))

    def test_answer_without_any_reference_is_dangling(self) -> None:
        block = copy.deepcopy(block_0002())
        task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = "见正文"
        findings = check(block)
        self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
        self.assertIn("见正文", findings[0]["message"])

    def test_answer_outside_scope_is_dangling(self) -> None:
        block = copy.deepcopy(block_0002())
        task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = "REQ-50"
        findings = check(block)
        self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
        self.assertIn("REQ-50", findings[0]["message"])

    def test_answer_to_missing_decision_is_dangling(self) -> None:
        block = copy.deepcopy(block_0002())
        task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = "DEC-99"
        findings = check(block)
        self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
        self.assertIn("DEC-99", findings[0]["message"])

    def test_reference_number_boundary_is_not_prefix_matched(self) -> None:
        """F9：REQ-610 / AC-800 / DEC-010 不是 REQ-61 / AC-80 / DEC-01 的前缀。"""
        for token in ("REQ-610", "AC-800", "DEC-010"):
            with self.subTest(ref=token):
                block = copy.deepcopy(block_0002())
                task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = token
                findings = check(block)
                self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
                self.assertIn(token, findings[0]["message"])

    def test_three_digit_refs_resolve_without_dangling(self) -> None:
        """A2：编号与 prd_schema 同口径；AC-101 / REQ-100 / DEC-16 能解析就不报悬空。"""
        block = copy.deepcopy(block_0002())
        block["scope"]["req_refs"].append("REQ-100")
        block["scope"]["ac_refs"].append("AC-101")
        task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = (
            "AC-101 / REQ-100 / DEC-16"
        )
        self.assertEqual(check(block), [])

    def test_malformed_refs_are_still_rejected(self) -> None:
        """位宽只放到 3 位：即使编号写进 scope，AC-1 / AC-1234 / AC-abc 仍判悬空。

        把非法编号也放进 scope，才能区分“token 形状被拒”和“形状合法但解析不到”：
        若正则退化成 ``AC-\\d+``，AC-1234 会解析成功，本用例立刻红。
        """
        for token in ("AC-1", "AC-1234", "AC-abc"):
            with self.subTest(ref=token):
                block = copy.deepcopy(block_0002())
                block["scope"]["ac_refs"].append(token)
                task_of(block, "T04")["declarations"]["checklist"][0]["ref"] = token
                findings = check(block)
                self.assertEqual(codes(findings), ["E_CHECKLIST_DANGLING"])
                self.assertIn(token, findings[0]["message"])


class FieldClaimTest(unittest.TestCase):
    def test_field_without_requirement_is_rejected(self) -> None:
        block = copy.deepcopy(block_0002())
        scope = block["scope"]["req_refs"]
        block["scope"]["req_refs"] = [item for item in scope if item != "REQ-23"]
        findings = check(block)
        claims = [item for item in findings if item["code"] == "E_FIELD_NO_REQUIREMENT"]
        self.assertEqual(len(claims), 4, findings)
        self.assertEqual(
            {item["path"].split("/")[-1] for item in claims},
            {"deliverables", "expected", "must_not", "done_when"},
        )
        for item in claims:
            self.assertIn("REQ-23", item["message"])

    def test_field_claim_is_gated_by_the_checklist_contract(self) -> None:
        block = copy.deepcopy(block_0002())
        task_of(block, "T04")["declarations"].pop("contracts")
        block["scope"]["req_refs"] = [
            item for item in block["scope"]["req_refs"] if item != "REQ-23"
        ]
        self.assertEqual(check(block), [])

    def test_real_drawing_claims_every_field(self) -> None:
        block = block_0002()
        self.assertTrue(all("REQ-23" in block["scope"]["req_refs"] for _ in [0]))
        self.assertNotIn("E_FIELD_NO_REQUIREMENT", codes(check(block)))


class PredicateTest(unittest.TestCase):
    def test_intent_yellow_is_rejected(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["steps"][0]["intent"] = "yellow"
        findings = check(block)
        self.assertEqual(codes(findings), ["E_TYPE_MISMATCH"])
        self.assertEqual(findings[0]["path"], "/tasks/0/steps/0/intent")
        self.assertIn("yellow", findings[0]["message"])

    def test_intent_closed_set_passes_for_red_and_green(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["steps"][0]["intent"] = "green"
        self.assertNotIn("E_TYPE_MISMATCH", codes(check(block)))

    def test_red_step_still_needs_expect(self) -> None:
        block = minimal_drawing()
        step = block["tasks"][0]["steps"][0]
        step["intent"] = "red"
        step["run"]["expect_exit"] = 1
        findings = drawing.validate_machine(block, stage="list", today=TODAY)
        self.assertIn("E_RED_NO_EXPECT", codes_of(findings))
        step["expect"] = "失败且原因匹配：demo 还没实现"
        self.assertNotIn("E_RED_NO_EXPECT", codes_of(drawing.validate_machine(block, stage="list", today=TODAY)))

    def test_prerequisite_task_blocked_is_rejected(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["task_blocked(T01)"]
        findings = check(block)
        self.assertEqual(codes(findings), ["E_PREREQUISITE_UNKNOWN"])
        self.assertIn("task_blocked", findings[0]["message"])

    def test_prerequisite_unknown_task_id_is_rejected(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["task_accepted(T99)"]
        findings = check(block)
        self.assertEqual(codes(findings), ["E_PREREQUISITE_UNKNOWN"])
        self.assertIn("T99", findings[0]["message"])

    def test_prerequisite_prd_argument_is_checked(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["prd_registered(PRD-9999,11)"]
        self.assertEqual(codes(check(block)), ["E_PREREQUISITE_UNKNOWN"])

    def test_prerequisite_package_installed_two_states(self) -> None:
        self.assertTrue(checklist.prerequisite_holds("package_installed(codist)"))
        self.assertFalse(
            checklist.prerequisite_holds("package_installed(codist_missing_pkg_xyz)")
        )
        self.assertEqual(checklist.package_installed("codist"), True)
        self.assertEqual(checklist.package_installed("codist_missing_pkg_xyz"), False)
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["package_installed(codist)"]
        self.assertEqual(check(block), [])

    def test_prerequisite_milestone_argument_is_checked(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["milestone_confirmed(M1)"]
        self.assertEqual(check(block), [])
        block["tasks"][0]["prerequisite"] = ["milestone_confirmed(M99)"]
        self.assertEqual(codes(check(block)), ["E_PREREQUISITE_UNKNOWN"])

    def test_milestone_table_missing_is_rejected_not_skipped(self) -> None:
        """F10：配置读不到 ≠ 合法；按 E_PREREQUISITE_UNKNOWN 拒绝。"""
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["milestone_confirmed(M99)"]
        with tempfile.TemporaryDirectory() as tmp:
            findings = check(block, Path(tmp))
        self.assertEqual(codes(findings), ["E_PREREQUISITE_UNKNOWN"])
        self.assertIn("读不到", findings[0]["message"])

    def test_milestone_table_corrupt_is_rejected_not_skipped(self) -> None:
        """F10：坏 JSON 同样按无法确证拒绝。"""
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["prerequisite"] = ["milestone_confirmed(M99)"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "plan.milestones.json").write_text("{not json", encoding="utf-8")
            findings = check(block, root)
        self.assertEqual(codes(findings), ["E_PREREQUISITE_UNKNOWN"])
        self.assertIn("读不到", findings[0]["message"])


def write_manual(root: Path, lines: list[str]) -> Path:
    directory = root / "dispatch" / "M1"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "manual.jsonl"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path


def manual_lines() -> list[str]:
    return [line for line in MANUAL.read_text(encoding="utf-8").splitlines() if line.strip()]


class ManualRecordTest(unittest.TestCase):
    def test_real_file_has_twelve_records_with_valid_status(self) -> None:
        """T04 只建形状；判词由 operator 填（2026-10-25 代签）。"""
        lines = manual_lines()
        self.assertEqual(len(lines), 12)
        records = [json.loads(line) for line in lines]
        self.assertEqual([record["ac_id"] for record in records], list(GOLDEN_MANUAL_AC))
        for record in records:
            self.assertEqual(set(record), GOLDEN_MANUAL_FIELDS)
            self.assertIn(record["status"], {"open", "verified"})
            if record["status"] == "verified":
                self.assertTrue(record["by"], "verified 必须写谁签的")
                self.assertTrue(record["at"], "verified 必须写时间")
                self.assertTrue(record["evidence"], "verified 必须写依据")
            else:
                self.assertEqual(record["by"], "")
                self.assertEqual(record["at"], "")
                self.assertEqual(record["evidence"], "")
            self.assertTrue(record["owner"])
            self.assertRegex(record["due"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(checklist.check_manual(ROOT, today=TODAY), [])
        self.assertEqual(checklist.pending_manual(ROOT, today=TODAY), ["AC-02"])

    def test_missing_file_means_unverified_not_passed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(checklist.manual_status(root, "AC-02", today=TODAY), "unverified")
            self.assertEqual(
                checklist.pending_manual(root, today=TODAY), list(GOLDEN_MANUAL_AC)
            )

    def test_missing_field_is_rejected(self) -> None:
        records = [json.loads(line) for line in manual_lines()]
        records[0].pop("owner")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            findings = checklist.check_manual(root, today=TODAY)
            self.assertIn("E_FIELD_MISSING", codes_of(findings))
            self.assertTrue(any(item["path"].endswith("/owner") for item in findings))

    def test_overdue_open_record_is_rejected(self) -> None:
        records = [json.loads(line) for line in manual_lines()]
        records[0]["due"] = "2020-01-01"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            findings = checklist.check_manual(root, today=TODAY)
            self.assertEqual(codes_of(findings), ["E_FIELD_OUT_OF_RANGE"])
            self.assertIn("过期", findings[0]["message"])
            self.assertEqual(checklist.manual_status(root, "AC-02", today=TODAY), "unverified")

    def test_verified_record_needs_who_when_and_evidence(self) -> None:
        records = [json.loads(line) for line in manual_lines()]
        records[0]["status"] = "verified"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            self.assertIn("E_FIELD_MISSING", codes_of(checklist.check_manual(root, today=TODAY)))
            records[0].update(
                {"by": "supervisor", "at": "2026-10-30T12:00:00.000Z", "evidence": "dispatch/x"}
            )
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            self.assertEqual(checklist.check_manual(root, today=TODAY), [])
            self.assertEqual(checklist.manual_status(root, "AC-02", today=TODAY), "verified")
            self.assertNotIn("AC-02", checklist.pending_manual(root, today=TODAY))

    def test_duplicate_ac_id_is_rejected(self) -> None:
        lines = manual_lines()
        lines.append(lines[0])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, lines)
            self.assertIn("E_ID_DUPLICATE", codes_of(checklist.check_manual(root, today=TODAY)))

    def test_three_digit_manual_ac_id_is_valid(self) -> None:
        """A2：manual 的 ac_id 与 prd_schema 同口径，AC-101 合法。"""
        records = [json.loads(line) for line in manual_lines()]
        records[0]["ac_id"] = "AC-101"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            self.assertEqual(checklist.check_manual(root, today=TODAY), [])
            self.assertEqual(checklist.manual_status(root, "AC-101", today=TODAY), "unverified")

    def test_overdue_verified_record_is_still_rejected(self) -> None:
        """F11：due 过期对任何 status 都判；DEC-16 的"过期即拒"没有 verified 例外。"""
        records = [json.loads(line) for line in manual_lines()]
        records[0].update({
            "status": "verified",
            "by": "supervisor",
            "at": "2026-10-30T12:00:00.000Z",
            "evidence": "dispatch/x",
            "due": "2020-01-01",
        })
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, [json.dumps(item, ensure_ascii=False) for item in records])
            findings = checklist.check_manual(root, today=TODAY)
            self.assertEqual(codes_of(findings), ["E_FIELD_OUT_OF_RANGE"])
            self.assertIn("过期", findings[0]["message"])
            self.assertEqual(checklist.manual_status(root, "AC-02", today=TODAY), "unverified")

    def test_real_records_due_date_expires_on_2027_01_01(self) -> None:
        """P1-4 反例：12 条真记录的 due 是 2026-12-31；到今天为止有效，到 2027-01-01 全部拒。"""
        lines = manual_lines()
        records = [json.loads(line) for line in lines]
        self.assertEqual({record["due"] for record in records}, {GOLDEN_MANUAL_DUE})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_manual(root, lines)  # 临时 manual 文件：不动真仓库字节
            self.assertEqual(checklist.check_manual(root, today=date(2026, 12, 31)), [])
            expired = checklist.check_manual(root, today=date(2027, 1, 1))
            self.assertEqual(codes_of(expired), ["E_FIELD_OUT_OF_RANGE"] * len(records))
            self.assertTrue(all(item["path"].endswith("/due") for item in expired), expired)
            self.assertTrue(all("过期" in item["message"] for item in expired), expired)
            self.assertEqual(
                checklist.manual_status(root, "AC-02", today=date(2027, 1, 1)), "unverified"
            )


class CodeAndDeterminismTest(unittest.TestCase):
    def test_every_emitted_code_is_registered(self) -> None:
        block = copy.deepcopy(block_0002())
        block["tasks"][0]["steps"][0]["intent"] = "yellow"
        block["tasks"][0]["prerequisite"] = ["task_blocked(T01)"]
        block["scope"]["req_refs"] = [
            item for item in block["scope"]["req_refs"] if item != "REQ-23"
        ]
        emitted = set(codes(check(block))) | {"E_CHECKLIST_MISSING", "E_CHECKLIST_DANGLING"}
        self.assertTrue(emitted <= set(DRAWING_CODES), emitted - set(DRAWING_CODES))

    def test_findings_are_deterministic(self) -> None:
        block = copy.deepcopy(block_0002())
        block["scope"]["req_refs"] = [
            item for item in block["scope"]["req_refs"] if item not in {"REQ-23", "REQ-22"}
        ]
        first = check(block)
        second = check(copy.deepcopy(block))
        self.assertEqual(first, second)
        self.assertTrue(any(item["code"] == "E_FIELD_NO_REQUIREMENT" for item in first))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
