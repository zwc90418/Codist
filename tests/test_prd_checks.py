"""校验器行为：每个码至少有一个能触发它的反例，正向样例不误报。"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import codes, prd, prd_checks
from codist.canonical import prd_digest, prd_hash
from codist.ledger_store import LedgerBusy

from tests.support import codes_of, sample_block, sample_markdown

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_FIXTURE = ROOT / "tests" / "fixtures" / "prd" / "glossary-missing.md"
GLOSSARY_TABLE = """| 术语 | 定义 | 来源 |
|---|---|---|
| `TRACE_ID` | 需求追踪号 | codist/2026-10-23-closure#16 |"""


def glossary_entry(**overrides) -> dict:
    entry = {
        "term": "TRACE_ID",
        "definition": "需求追踪号",
        "writer": "operator",
        "when": "需求确认时",
        "fields": "trace_id",
        "empty_state": "无追踪号",
        "source_refs": ["codist/2026-10-23-closure#16"],
    }
    entry.update(overrides)
    return entry


def validate(block: dict, *, stage: str = "full", entries=()) -> list[dict[str, str]]:
    return prd.validate_machine(block, stage=stage, registry_entries=entries)


class StructureTest(unittest.TestCase):
    def test_missing_field(self) -> None:
        block = sample_block()
        del block["title"]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(block)))

    def test_unknown_field(self) -> None:
        block = sample_block()
        block["titel"] = "拼错"
        self.assertIn("E_FIELD_UNKNOWN", codes_of(validate(block)))

    def test_unknown_schema(self) -> None:
        block = sample_block()
        block["schema"] = "codist/prd@1"
        self.assertIn("E_SCHEMA_UNKNOWN", codes_of(validate(block)))

    def test_undecided_required_in_full(self) -> None:
        block = sample_block()
        del block["undecided"]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(block)))

    def test_empty_undecided_is_allowed_but_must_be_written(self) -> None:
        block = sample_block()
        self.assertEqual(block["undecided"], [])
        self.assertEqual(codes_of(validate(block)), [])

    def test_undecided_id_format(self) -> None:
        block = sample_block()
        block["undecided"] = [{"id": "U-1", "item": "x", "owner": "operator", "blocks": []}]
        self.assertIn("E_ID_FORMAT", codes_of(validate(block)))

    def test_undecided_blocks_must_be_strings(self) -> None:
        block = sample_block()
        block["undecided"] = [
            {"id": "U-01", "item": "x", "owner": "operator", "blocks": [1]}
        ]
        self.assertIn("E_TYPE_MISMATCH", codes_of(validate(block)))

    def test_undecided_missing_field(self) -> None:
        block = sample_block()
        block["undecided"] = [{"id": "U-01", "item": "x", "owner": "operator"}]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(block)))

    def test_wrong_type(self) -> None:
        block = sample_block()
        block["revision"] = "1"
        self.assertIn("E_TYPE_MISMATCH", codes_of(validate(block)))

    def test_title_too_long(self) -> None:
        block = sample_block()
        block["title"] = "长" * 81
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(validate(block)))

    def test_block_missing(self) -> None:
        _, findings = prd.parse_document("# 只有正文\n")
        self.assertEqual(codes_of(findings), ["E_BLOCK_MISSING"])

    def test_block_duplicate(self) -> None:
        text = sample_markdown() + "\n" + sample_markdown()
        _, findings = prd.parse_document(text)
        self.assertEqual(codes_of(findings), ["E_BLOCK_DUPLICATE"])

    def test_block_not_json(self) -> None:
        text = "# x\n\n```codist-prd\n{not json}\n```\n"
        _, findings = prd.parse_document(text)
        self.assertEqual(codes_of(findings), ["E_BLOCK_NOT_JSON"])

    def test_bom(self) -> None:
        _, findings = prd.parse_document("\ufeff" + sample_markdown())
        self.assertIn("E_DOC_BOM", codes_of(findings))


class IdentifierTest(unittest.TestCase):
    def test_prd_id_format(self) -> None:
        block = sample_block()
        block["prd_id"] = "PRD-1"
        self.assertIn("E_ID_FORMAT", codes_of(validate(block)))

    def test_req_id_format(self) -> None:
        block = sample_block()
        block["requirements"][0]["req_id"] = "REQ-1"
        self.assertIn("E_ID_FORMAT", codes_of(validate(block)))

    def test_duplicate_req_id(self) -> None:
        block = sample_block()
        block["requirements"][1]["req_id"] = "REQ-01"
        self.assertIn("E_ID_DUPLICATE", codes_of(validate(block)))

    def test_three_digit_acceptance_id_allowed(self) -> None:
        block = sample_block()
        block["acceptance"][0]["ac_id"] = "AC-100"
        findings: list[dict[str, str]] = []
        prd.check_ids(block, findings)
        self.assertNotIn("E_ID_FORMAT", codes_of(findings))

    def test_four_digit_acceptance_id_rejected(self) -> None:
        block = sample_block()
        block["acceptance"][0]["ac_id"] = "AC-1000"
        findings: list[dict[str, str]] = []
        prd.check_ids(block, findings)
        self.assertIn("E_ID_FORMAT", codes_of(findings))

    def test_revision_out_of_range(self) -> None:
        block = sample_block()
        block["revision"] = 0
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(validate(block)))


class SemanticTest(unittest.TestCase):
    def test_empty_requirements(self) -> None:
        block = sample_block()
        block["requirements"] = []
        self.assertIn("E_REQ_EMPTY", codes_of(validate(block)))

    def test_inferred_needs_rationale(self) -> None:
        block = sample_block()
        block["requirements"][2].pop("rationale")  # REQ-03 是 inferred
        self.assertIn("E_REQ_INFERRED_NO_RATIONALE", codes_of(validate(block)))

    def test_req_without_ac(self) -> None:
        block = sample_block()
        block["requirements"][0]["acceptance"] = []
        self.assertIn("E_REQ_NO_AC", codes_of(validate(block)))

    def test_orphan_ac(self) -> None:
        block = sample_block()
        block["acceptance"].append(
            {
                "ac_id": "AC-08",
                "criterion": "没人引用我",
                "verify": {"kind": "manual", "steps": ["看一眼"]},
            }
        )
        self.assertIn("E_AC_ORPHAN", codes_of(validate(block)))

    def test_unknown_ac_ref(self) -> None:
        block = sample_block()
        block["requirements"][0]["acceptance"] = ["AC-99"]
        self.assertIn("E_AC_UNKNOWN_REF", codes_of(validate(block)))

    def test_unverifiable_kind(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {"kind": "vitest"}
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(validate(block)))

    def test_command_missing_expect_exit(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {"kind": "command", "cmd": "{python} -m x"}
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(validate(block)))

    def test_command_bare_python(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": "python -m codist.ledger rotate",
            "expect_exit": 0,
        }
        self.assertIn("E_CMD_NOT_PORTABLE", codes_of(validate(block)))

    def test_command_absolute_path(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": r"C:\Python312\python.exe -m codist.ledger rotate",
            "expect_exit": 0,
        }
        self.assertIn("E_CMD_NOT_PORTABLE", codes_of(validate(block)))

    def test_command_home_path(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": "{python} -m codist.ledger --file ~/x.json",
            "expect_exit": 0,
        }
        self.assertIn("E_CMD_NOT_PORTABLE", codes_of(validate(block)))

    def test_out_of_scope_empty(self) -> None:
        block = sample_block()
        block["out_of_scope"] = []
        self.assertIn("E_OUT_OF_SCOPE_EMPTY", codes_of(validate(block)))

    def test_blocking_question(self) -> None:
        block = sample_block()
        block["open_questions"][0]["blocking"] = True
        self.assertIn("E_OPEN_QUESTION_BLOCKING", codes_of(validate(block)))


class ConsistencyTest(unittest.TestCase):
    def test_missing_confirmation(self) -> None:
        block = sample_block()
        del block["confirmation"]
        self.assertEqual(codes_of(validate(block)), ["E_CONFIRMATION_MISSING"])

    def test_wrong_confirmer(self) -> None:
        block = sample_block()
        block["confirmation"]["by"] = "supervisor"
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(validate(block)))

    def test_stale_digest(self) -> None:
        block = sample_block()
        block["confirmation"]["digest"] = "0" * 64
        self.assertIn("E_CONFIRMATION_STALE", codes_of(validate(block)))

    def test_registry_revision_rewritten(self) -> None:
        block = sample_block()
        entries = [
            {
                "prd_id": "PRD-0001",
                "revision": 1,
                "prd_hash": "deadbeef",
                "digest": "x",
                "at": "2026-10-19T13:52:04.120Z",
            }
        ]
        self.assertIn("E_REVISION_REWRITTEN", codes_of(validate(block, entries=entries)))

    def test_registry_same_hash_is_idempotent(self) -> None:
        block = sample_block()
        entries = [
            {
                "prd_id": "PRD-0001",
                "revision": 1,
                "prd_hash": prd_hash(block),
                "digest": block["confirmation"]["digest"],
                "at": "2026-10-19T13:52:04.120Z",
            }
        ]
        self.assertEqual(validate(block, entries=entries), [])

    def test_registry_revision_gap(self) -> None:
        block = sample_block()
        block["revision"] = 3
        entries = [
            {
                "prd_id": "PRD-0001",
                "revision": 1,
                "prd_hash": "x",
                "digest": "y",
                "at": "2026-10-19T13:52:04.120Z",
            }
        ]
        self.assertIn("E_REVISION_NOT_MONOTONIC", codes_of(validate(block, entries=entries)))

    def test_registry_next_revision_passes(self) -> None:
        block = sample_block()
        block["revision"] = 2
        # 改内容后重新签名，使 digest 自洽
        block["goal"] = "第二版目标"
        block["confirmation"]["digest"] = prd_digest(
            block["requirements"], block["acceptance"]
        )
        entries = [
            {
                "prd_id": "PRD-0001",
                "revision": 1,
                "prd_hash": prd_hash(sample_block()),
                "digest": "y",
                "at": "2026-10-19T13:52:04.120Z",
            }
        ]
        self.assertEqual(validate(block, entries=entries), [])


class StageTest(unittest.TestCase):
    def test_list_stage_allows_missing_tail(self) -> None:
        block = sample_block()
        del block["out_of_scope"]
        del block["confirmation"]
        self.assertEqual(validate(block, stage="list"), [])

    def test_full_stage_requires_tail(self) -> None:
        block = sample_block()
        del block["out_of_scope"]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(block, stage="full")))


class FileTest(unittest.TestCase):
    def test_check_file_and_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "prd" / "PRD-0001.md"
            path.parent.mkdir()
            path.write_text(sample_markdown(), encoding="utf-8")
            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])

            result = prd.register_file(path, root=root, today=date(2026, 11, 19))
            self.assertTrue(result["ok"])
            self.assertEqual(prd.check_file(path, root=root, today=date(2026, 11, 19)), [])

    def test_check_file_rejects_bom(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_bytes(("\ufeff" + sample_markdown()).encode("utf-8"))
            findings = prd.check_file(path, root=tmp, today=date(2026, 11, 19))
            self.assertIn("E_DOC_BOM", codes_of(findings))

    def test_bad_registry_is_internal_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            (root / "prd" / "REGISTRY.json").write_text("{broken", encoding="utf-8")
            (root / "prd" / "PRD-0001.md").write_text(sample_markdown(), encoding="utf-8")
            with self.assertRaises(RuntimeError):
                prd.check_file(root / "prd" / "PRD-0001.md", root=root, today=date(2026, 11, 19))


class CliTest(unittest.TestCase):
    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = prd.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_pass_returns_0_and_empty_array(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_text(sample_markdown(), encoding="utf-8")
            code, out, _ = self._run(["check", str(path), "--root", tmp])
            self.assertEqual(code, 0)
            self.assertEqual([f for f in json.loads(out) if f["severity"] != "warn"], [])

    def test_reject_returns_2_and_findings(self) -> None:
        block = sample_block()
        block["title"] = ""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_text(sample_markdown(block), encoding="utf-8")
            code, out, _ = self._run(["check", str(path), "--root", tmp])
            self.assertEqual(code, 2)
            self.assertIn("E_FIELD_OUT_OF_RANGE", [item["code"] for item in json.loads(out)])

    def test_missing_file_returns_3(self) -> None:
        code, _, err = self._run(["check", "no-such-prd.md"])
        self.assertEqual(code, 3)
        self.assertIn("E_INPUT", err)

    def test_bad_stage_returns_3(self) -> None:
        code, _, err = self._run(["check", "x.md", "--stage", "bogus"])
        self.assertEqual(code, 3)

    def test_busy_ledger_returns_4(self) -> None:
        with mock.patch(
            "codist.prd.register_file", side_effect=LedgerBusy("另一个写者")
        ):
            code, _, err = self._run(["register", "x.md"])
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)


class ProjectionTest(unittest.TestCase):
    def _with_projection(self) -> dict:
        block = sample_block()
        block["confirmation"]["projection"] = {
            "requirements": copy.deepcopy(block["requirements"]),
            "acceptance": copy.deepcopy(block["acceptance"]),
        }
        return block

    def test_valid_projection_passes(self) -> None:
        self.assertEqual(validate(self._with_projection()), [])

    def test_projection_tampered(self) -> None:
        block = self._with_projection()
        block["confirmation"]["projection"]["requirements"][0]["statement"] = "被改过"
        findings = validate(block)
        stale = [item for item in findings if item["code"] == "E_CONFIRMATION_STALE"]
        self.assertEqual(len(stale), 1)
        self.assertEqual(stale[0]["path"], "/confirmation/projection")

    def test_stale_message_names_the_change(self) -> None:
        block = self._with_projection()
        block["acceptance"][0]["criterion"] = "确认后改了验收"
        findings = validate(block)
        stale = [item for item in findings if item["code"] == "E_CONFIRMATION_STALE"]
        self.assertEqual(len(stale), 1)
        self.assertIn("AC-01", stale[0]["message"])
        self.assertIn("修改", stale[0]["message"])

    def test_projection_unknown_field(self) -> None:
        block = self._with_projection()
        block["confirmation"]["projection"]["extra"] = 1
        self.assertIn("E_FIELD_UNKNOWN", codes_of(validate(block)))

    def test_projection_missing_acceptance(self) -> None:
        block = self._with_projection()
        del block["confirmation"]["projection"]["acceptance"]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(block)))

    def test_projection_wrong_type(self) -> None:
        block = sample_block()
        block["confirmation"]["projection"] = []
        self.assertIn("E_TYPE_MISMATCH", codes_of(validate(block)))


class CodeClosureTest(unittest.TestCase):
    def test_every_code_in_table_is_known(self) -> None:
        self.assertGreaterEqual(len(codes.CODES), 22)

    def test_unknown_code_rejected(self) -> None:
        with self.assertRaises(KeyError):
            codes.finding("E_MADE_UP", "/", "x")


class GlossaryTest(unittest.TestCase):
    def _text(self, table: str, block: dict | None = None) -> str:
        body = (
            json.dumps(block, ensure_ascii=False, indent=2)
            if block is not None
            else json.dumps(
                {
                    "requirements": [{"req_id": "REQ-01", "statement": "使用 `TRACE_ID`。"}],
                    "acceptance": [],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return f"# 样例\n\n## 术语表\n\n{table}\n\n```codist-prd\n{body}\n```\n"

    def _findings(self, text: str) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary({}, findings, text)
        return findings

    def test_defined_term_passes(self) -> None:
        self.assertEqual(self._findings(self._text(GLOSSARY_TABLE)), [])

    def test_undefined_used_term_is_reported(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `TRACE_ID` 与 `UNKNOWN_TERM`。"}],
            "acceptance": [],
        }
        findings = self._findings(self._text(GLOSSARY_TABLE, block))
        self.assertEqual([item["code"] for item in findings], ["E_TERM_UNDEFINED"])
        self.assertEqual(findings[0]["path"], "/requirements/0/statement")
        self.assertIn("UNKNOWN_TERM", findings[0]["message"])

    def test_term_row_without_source_is_reported(self) -> None:
        table = """| 术语 | 定义 | 来源 |
|---|---|---|
| `TRACE_ID` | 需求追踪号 |  |"""
        findings = self._findings(self._text(table))
        self.assertEqual([item["code"] for item in findings], ["E_TERM_NO_SOURCE"])
        self.assertIn("TRACE_ID", findings[0]["message"])

    def test_missing_column_is_reported(self) -> None:
        table = """| 术语 | 定义 |
|---|---|
| `TRACE_ID` | 需求追踪号 |"""
        findings = self._findings(self._text(table))
        self.assertEqual([item["code"] for item in findings], ["E_TERM_UNDEFINED"])
        self.assertIn("来源", findings[0]["message"])

    def test_duplicate_term_is_reported(self) -> None:
        table = """| 术语 | 定义 | 来源 |
|---|---|---|
| `TRACE_ID` | 需求追踪号 | codist/2026-10-23-closure#16 |
| `TRACE_ID` | 重复定义 | codist/2026-10-23-closure#17 |"""
        findings = self._findings(self._text(table))
        self.assertEqual([item["code"] for item in findings], ["E_TERM_UNDEFINED"])
        self.assertIn("重复", findings[0]["message"])

    def test_no_glossary_section_produces_nothing(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `UNKNOWN_TERM`。"}],
            "acceptance": [],
        }
        text = sample_markdown(block)
        self.assertEqual(self._findings(text), [])

    def test_fixture_with_missing_glossary_term_is_reported(self) -> None:
        findings = self._findings(GLOSSARY_FIXTURE.read_text(encoding="utf-8"))
        self.assertIn("E_TERM_UNDEFINED", codes_of(findings))
        self.assertTrue(any("UNKNOWN_TERM" in item["message"] for item in findings))

    def test_block_glossary_defined_term_passes(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `TRACE_ID`。"}],
            "acceptance": [],
            "glossary": [glossary_entry()],
        }
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary(block, findings)
        self.assertEqual(findings, [])

    def test_block_glossary_undefined_used_term_is_reported(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `UNKNOWN_TERM`。"}],
            "acceptance": [],
            "glossary": [glossary_entry()],
        }
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary(block, findings)
        self.assertEqual([item["code"] for item in findings], ["E_TERM_UNDEFINED"])
        self.assertIn("UNKNOWN_TERM", findings[0]["message"])
        self.assertEqual(findings[0]["path"], "/requirements/0/statement")

    def test_block_glossary_bad_source_is_reported(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `TRACE_ID`。"}],
            "acceptance": [],
            "glossary": [glossary_entry(source_refs=[])],
        }
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary(block, findings)
        self.assertEqual([item["code"] for item in findings], ["E_TERM_NO_SOURCE"])
        self.assertIn("TRACE_ID", findings[0]["message"])

    def test_block_glossary_duplicate_term_is_reported(self) -> None:
        block = {
            "requirements": [],
            "acceptance": [],
            "glossary": [glossary_entry(), glossary_entry(definition="重复定义")],
        }
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary(block, findings)
        self.assertEqual([item["code"] for item in findings], ["E_TERM_UNDEFINED"])
        self.assertIn("重复", findings[0]["message"])

    def test_block_glossary_takes_precedence_over_text(self) -> None:
        block = {
            "requirements": [{"req_id": "REQ-01", "statement": "使用 `TRACE_ID`。"}],
            "acceptance": [],
            "glossary": [glossary_entry()],
        }
        bad_text = self._text("| 术语 | 定义 | 来源 |\n|---|---|---|")
        findings: list[dict[str, str]] = []
        prd_checks.check_glossary(block, findings, bad_text)
        self.assertEqual(findings, [])

    def test_check_file_wires_glossary(self) -> None:
        block = sample_block()
        block["requirements"][0]["statement"] += " 申报 `UNKNOWN_TERM`。"
        block["confirmation"]["digest"] = prd_digest(block["requirements"], block["acceptance"])
        text = self._text(GLOSSARY_TABLE, block)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_text(text, encoding="utf-8")
            findings = prd.check_file(path, root=tmp, today=date(2026, 11, 19))
        self.assertIn("E_TERM_UNDEFINED", codes_of(findings))
        self.assertTrue(any(item["path"] == "/requirements/0/statement" for item in findings))


class GlossarySchemaTest(unittest.TestCase):
    def _block(self, entries) -> dict:
        block = sample_block()
        block["glossary"] = entries
        return block

    def test_valid_glossary_passes(self) -> None:
        self.assertEqual(validate(self._block([glossary_entry()])), [])

    def test_glossary_must_be_array(self) -> None:
        block = sample_block()
        block["glossary"] = {"term": "TRACE_ID"}
        self.assertIn("E_TYPE_MISMATCH", codes_of(validate(block)))

    def test_missing_field_is_reported(self) -> None:
        entry = glossary_entry()
        del entry["writer"]
        self.assertIn("E_FIELD_MISSING", codes_of(validate(self._block([entry]))))

    def test_wrong_type_is_reported(self) -> None:
        self.assertIn(
            "E_TYPE_MISMATCH",
            codes_of(validate(self._block([glossary_entry(term=123)]))),
        )

    def test_empty_string_is_reported(self) -> None:
        self.assertIn(
            "E_FIELD_OUT_OF_RANGE",
            codes_of(validate(self._block([glossary_entry(definition="  ")]))),
        )

    def test_empty_source_refs_is_reported(self) -> None:
        self.assertIn(
            "E_FIELD_OUT_OF_RANGE",
            codes_of(validate(self._block([glossary_entry(source_refs=[])]))),
        )

    def test_bad_source_ref_element_is_reported(self) -> None:
        self.assertIn(
            "E_TYPE_MISMATCH",
            codes_of(validate(self._block([glossary_entry(source_refs=[1])]))),
        )

    def test_duplicate_term_is_reported(self) -> None:
        entries = [glossary_entry(), glossary_entry(definition="重复定义")]
        self.assertIn("E_FIELD_OUT_OF_RANGE", codes_of(validate(self._block(entries))))


class GlossaryWiringTest(unittest.TestCase):
    def _block(self) -> dict:
        block = sample_block()
        block["glossary"] = [glossary_entry()]
        block["requirements"][0]["statement"] += " 申报 `UNKNOWN_TERM`。"
        block["confirmation"]["digest"] = prd_digest(
            block["requirements"], block["acceptance"]
        )
        return block

    def test_list_stage_runs_block_glossary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_text(sample_markdown(self._block()), encoding="utf-8")
            findings = prd.check_file(path, stage="list", root=tmp, today=date(2026, 11, 19))
        self.assertIn("E_TERM_UNDEFINED", codes_of(findings))

    def test_register_runs_block_glossary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRD-0001.md"
            path.write_text(sample_markdown(self._block()), encoding="utf-8")
            result = prd.register_file(path, root=tmp, today=date(2026, 11, 19))
        self.assertFalse(result["ok"])
        self.assertIn("E_TERM_UNDEFINED", codes_of(result["findings"]))


class ReceiptBehaviorTest(unittest.TestCase):
    """D-02/D-03 的行为级收据：只报 warning，退出码仍是 0。"""

    def _run(self, argv: list[str]) -> tuple[int, list[dict[str, str]]]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = prd.main(argv)
        return code, json.loads(out.getvalue())

    def _write(self, root: Path, block: dict) -> Path:
        path = root / "PRD-0001.md"
        path.write_text(sample_markdown(block), encoding="utf-8")
        return path

    def test_unknown_closed_set_name_is_only_a_warning(self) -> None:
        block = sample_block()
        block["requirements"][0]["statement"] += " 引用 `codist.mystery`。"
        block["confirmation"]["digest"] = prd_digest(block["requirements"], block["acceptance"])
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), block)
            code, findings = self._run(["check", str(path), "--root", tmp])
        self.assertEqual(code, 0)
        self.assertTrue(findings)
        self.assertTrue(all(item["severity"] == "warn" for item in findings))
        self.assertIn("E_REQ_REF_UNKNOWN", codes_of(findings))

    def test_unreachable_module_is_warn_plus_policy_block(self) -> None:
        block = sample_block()
        # 未登记为只读的模块：unreachable 仍是 warning，但 AC-141/c4 的只读能力表
        # 会另报 block（fail-closed）。本测试同时钉住两件事，避免把 block 吞掉。
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": "{python} -m codist.no_such_module",
            "expect_exit": 0,
        }
        block["confirmation"]["digest"] = prd_digest(block["requirements"], block["acceptance"])
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), block)
            code, findings = self._run(["check", str(path), "--root", tmp])
        self.assertEqual(code, 2)
        unreachable = [item for item in findings if item["code"] == "E_AC_UNREACHABLE"]
        self.assertTrue(unreachable)
        self.assertTrue(all(item["severity"] == "warn" for item in unreachable))
        self.assertIn("E_AC_UNVERIFIABLE", codes_of(findings))

    def test_unreachable_test_module_is_only_a_warning(self) -> None:
        block = sample_block()
        block["acceptance"][0]["verify"] = {
            "kind": "command",
            "cmd": "{python} -m unittest tests.no_such_test",
            "expect_exit": 0,
        }
        block["confirmation"]["digest"] = prd_digest(block["requirements"], block["acceptance"])
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), block)
            code, findings = self._run(["check", str(path), "--root", tmp])
        self.assertEqual(code, 0)
        self.assertTrue(all(item["severity"] == "warn" for item in findings))
        self.assertIn("E_AC_UNREACHABLE", codes_of(findings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
