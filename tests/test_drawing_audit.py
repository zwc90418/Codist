"""``codist.drawing audit`` 的收据：按 ``@4`` 规则体检、只读、只排除注册态检查。

四组判定：

- 已注册的 ``@4`` 图：audit 与 ``check --stage list`` 都是 ``[]``（同一张干净图，两条路径一致）；
- 老图（``@2``）在体检里按 ``@4`` 跑：同一个块按声明版本检查是空的，按 ``@4``
  才报出严判层的缺口——这正是“升级前体检单”的用途；
- **逐类缺陷对照**（codex round8 P1）：装配层（声明闭集 / 八问 / 裁决 / 关系）
  的缺陷 audit 必须报，否则会出现“audit 0、正式 check 红”的假绿；只排除注册态
  （revision 单调性、里程碑门、属主物化、dry-run）；
- 体检不写盘：账本字节、``REGISTRY.json`` 字节、``drawings/`` 目录清单（含每个
  ``*.rev*.json`` 的字节哈希）一字不动。
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import drawing, drawing_audit, drawing_inputs, drawing_parse, drawing_prd
from codist import drawing_readers, drawing_schema, prd_consistency
from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing import (
    CHECK_MODULES,
    load_referenced_drawings,
    main as drawing_main,
    read_document,
    validate_machine,
)
from codist.drawing_audit import (
    AS_IF_SCHEMA,
    AS_IF_VERSION,
    AUDIT_CHECK_MODULES,
    audit_block,
    audit_drawing,
    audit_exit_code,
)
from codist.drawing_checks import run_checks
from codist.drawing_prd import read_prd_block
from codist.drawing_registry import load_registry
from codist.ledger_store import Ledger
from codist.prd_registry import load_registry as load_prd_registry

from tests.drawing_support import drawing_markdown, minimal_drawing
from tests.support import ROOT, sample_block, sample_markdown


def codes_of(findings: list[dict[str, str]]) -> list[str]:
    return sorted(item["code"] for item in findings)


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot(root: Path) -> tuple[bytes, bytes, tuple[tuple[str, str], ...], int]:
    """账本字节 + REGISTRY 字节 + 每个 drawings 文件的 (名字, 字节哈希) + 事件数。"""
    ledger_bytes = (root / "ledger" / "current.jsonl").read_bytes()
    registry_bytes = (root / "drawings" / "REGISTRY.json").read_bytes()
    files = tuple(
        sorted(
            (path.name, _digest(path.read_bytes()))
            for path in (root / "drawings").iterdir()
            if path.is_file()
        )
    )
    return ledger_bytes, registry_bytes, files, len(Ledger(root).verified_events())


class DrawingInputsTest(unittest.TestCase):
    def test_cli_and_audit_use_the_same_loaders(self):
        for name in (
            "load_milestone_after",
            "load_referenced_drawings", "load_registered_entrypoints",
        ):
            with self.subTest(name=name):
                loader = getattr(drawing_inputs, name)
                self.assertIs(getattr(drawing, name), loader)
                self.assertIs(getattr(drawing_audit, name), loader)
        self.assertIs(drawing.CheckModule, drawing_audit.CheckModule)
        self.assertIs(drawing.load_checker, drawing_audit.load_checker)
        self.assertFalse(hasattr(drawing_inputs, "load_checker"))
        self.assertIs(drawing._unreachable_ac_findings, drawing_prd._unreachable_ac_findings)

    def test_cli_and_audit_reexport_readers(self):
        self.assertIs(drawing.read_document, drawing_readers.read_document)
        self.assertIs(drawing_audit.read_document, drawing_readers.read_document)
        self.assertIs(drawing.test_target_resolver, drawing_readers.test_target_resolver)
        self.assertIs(drawing_audit.test_target_resolver, drawing_readers.test_target_resolver)

    def test_cli_reexports_legacy_symbols(self):
        self.assertIs(drawing.parse_document, drawing_parse.parse_document)
        self.assertIs(drawing.TargetFile, drawing_readers.TargetFile)
        self.assertIs(drawing.TargetResolver, drawing_readers.TargetResolver)
        self.assertIs(drawing.strings, drawing_schema.strings)
        self.assertIs(drawing.unreachable_acs, prd_consistency.unreachable_acs)

    def test_reader_preserves_invalid_utf8_finding(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "drawing.md"
            path.write_bytes(b"\xff")
            block, findings = drawing_readers.read_document(path)
        self.assertIsNone(block)
        self.assertEqual(codes_of(findings), ["E_BLOCK_NOT_JSON"])
        self.assertEqual(findings[0]["path"], "/")


class AuditRegisteredAt4Test(unittest.TestCase):
    def test_registered_at4_drawing_is_clean(self) -> None:
        report = audit_drawing(ROOT, "DRW-0005", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(report["drawing"], "DRW-0005")
        self.assertEqual(report["schema"], "codist/drawing@4")
        self.assertEqual(report["as_if_schema"], AS_IF_SCHEMA)
        self.assertEqual(report["findings"], [])

    def test_audit_matches_the_list_stage_on_a_clean_drawing(self) -> None:
        """干净的 ``@4`` 图：audit 与 ``check --stage list`` 都是 ``[]``。"""
        block, _ = read_document(ROOT / "drawings" / "DRW-0005.md")
        prd_block, _ = read_prd_block(ROOT, block)
        events = Ledger(ROOT).verified_events()
        expected = validate_machine(
            block,
            stage="list",
            prd_block=prd_block,
            registry_entries=load_registry(ROOT),
            ledger_events=events,
            artifact_dir=ROOT / "prd",
            prd_registry_entries=load_prd_registry(ROOT),
            referenced_drawings=load_referenced_drawings(block, ROOT, events),
            root=ROOT,
            strict=True,
            today=date(2026, 11, 19),
        )
        self.assertEqual(expected, [])
        self.assertEqual(audit_drawing(ROOT, "DRW-0005", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)["findings"], [])

    def test_path_form_is_reported_relative_posix(self) -> None:
        report = audit_drawing(ROOT, "drawings/DRW-0005.md", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(report["path"], "drawings/DRW-0005.md")
        self.assertEqual(report["findings"], [])

    def test_excluded_checkers_are_only_the_registration_gates(self) -> None:
        """新增检查器时不许悄悄漏检：差集必须恰好是那两个注册态的。"""
        audited = {(spec.module, spec.attr) for spec in AUDIT_CHECK_MODULES}
        all_specs = {(spec.module, spec.attr) for spec in CHECK_MODULES}
        self.assertEqual(
            all_specs - audited,
            {("prd_revision", "check_milestone"), ("ownership", "check_registration")},
        )


class AuditAt2AsIfAt4Test(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        (self.root / "drawings").mkdir()
        self.prd = sample_block()
        (self.root / "prd" / "PRD-0001.md").write_text(
            sample_markdown(self.prd), encoding="utf-8", newline="\n"
        )
        block = minimal_drawing(self.prd, schema="codist/drawing@2")
        (self.root / "drawings" / "DRW-0001.md").write_text(
            drawing_markdown(block), encoding="utf-8", newline="\n"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_at2_block_passes_the_declared_version_but_fails_as_if_at4(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        declared: list[dict[str, str]] = []
        run_checks(block, self.prd, declared, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(
            [
                code for code in codes_of(declared)
                if code.startswith("E_DELIVERABLE") or code == "E_AC_NOT_EXECUTED"
            ],
            [],
        )
        report = audit_drawing(self.root, "DRW-0001", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        codes = codes_of(report["findings"])
        self.assertIn("E_DELIVERABLE_NO_REQ", codes)
        self.assertIn("E_AC_NOT_EXECUTED", codes)

    def test_report_names_the_declared_and_the_as_if_schema(self) -> None:
        report = audit_drawing(self.root, "DRW-0001", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(report["schema"], "codist/drawing@2")
        self.assertEqual(report["as_if_schema"], AS_IF_SCHEMA)

    def test_audit_does_not_mutate_the_block(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        before = copy.deepcopy(block)
        audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(block, before)

    def test_unknown_declaration_key_is_reported(self) -> None:
        """codex round8 P1 的复现：audit 不能漏掉装配层的 ``E_DECL_UNKNOWN``。"""
        block = minimal_drawing(schema="codist/drawing@2")
        block["tasks"][0]["declarations"]["round8_unknown"] = True
        codes = codes_of(audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        self.assertIn("E_DECL_UNKNOWN", codes)

    def test_unknown_declaration_key_is_reported_for_at1_too(self) -> None:
        """codex round8b P1：``@1`` 的声明闭集原本会被声明版本挡掉。

        ``audit`` 按 ``@4`` 体检，声明闭集的版本门也必须一起按 ``@4`` 判。
        """
        block = minimal_drawing(schema="codist/drawing@1")
        block["tasks"][0]["declarations"]["round8_unknown"] = True
        codes = codes_of(audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        self.assertIn("E_DECL_UNKNOWN", codes)

    def test_missing_checklist_is_reported(self) -> None:
        # 结构合法、只把八问留空：必须真的由 checklist 检查器报出来
        # （删掉整个 declarations 会被结构层短路，测不到 checklist）。
        block = minimal_drawing(schema="codist/drawing@2")
        block["tasks"][0]["declarations"]["checklist"] = []
        codes = codes_of(audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        self.assertIn("E_CHECKLIST_MISSING", codes)

    def test_missing_checker_is_an_error_not_a_clean_report(self) -> None:
        """检查器加载失败不许给一份干净报告（codex round8b P1）。"""
        from codist import drawing_audit

        block = minimal_drawing(schema="codist/drawing@2")
        original = drawing_audit.load_checker

        def missing(spec):
            if spec.module == "checklist":
                return None
            return original(spec)

        drawing_audit.load_checker = missing
        try:
            with self.assertRaises(RuntimeError) as caught:
                audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        finally:
            drawing_audit.load_checker = original
        self.assertIn("checklist", str(caught.exception))

    def test_artifact_fields_are_allowed_by_the_as_if_gate(self) -> None:
        """``@2`` 块里合法的 ``produces`` 不该被旧版本规则误拒（codex round8b P2）。"""
        block = minimal_drawing(schema="codist/drawing@2")
        deliverable = block["tasks"][0]["deliverables"][0]
        deliverable["produces"] = [
            {"kind": "test", "ref": "tests.test_demo", "step": "C-01"}
        ]
        codes = codes_of(audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        self.assertNotIn("E_FIELD_UNKNOWN", codes)
        self.assertNotIn("E_TYPE_MISMATCH", codes)

    def test_prd_versions_from_the_registry_are_accepted(self) -> None:
        """``prd_registered(PRD, 14)`` 里的 14 只要在 PRD registry 里就不算假版本。

        不传 ``prd_versions`` 会把它误报成 ``E_PREREQUISITE_UNKNOWN``（codex round8 P2）。
        """
        block = minimal_drawing(schema="codist/drawing@2")
        block["tasks"][0]["prerequisite"] = ["prd_registered(PRD-0001,14)"]
        without = codes_of(audit_block(block, self.prd, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        with_versions = codes_of(audit_block(block, self.prd, prd_versions={14, 16}, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES))
        self.assertIn("E_PREREQUISITE_UNKNOWN", without)
        self.assertNotIn("E_PREREQUISITE_UNKNOWN", with_versions)

    def test_audit_block_appends_into_the_caller_list(self) -> None:
        collected: list[dict[str, str]] = []
        result = audit_block(
            minimal_drawing(schema="codist/drawing@2"), self.prd, known_codes=KNOWN_REJECT_CODES,
                                                                  findings=collected,
            today=date(2026, 11, 19),
        )
        self.assertEqual(result, collected)
        self.assertTrue(collected)


class AuditIsReadOnlyTest(unittest.TestCase):
    def test_audit_does_not_touch_the_ledger_or_the_registry(self) -> None:
        before = snapshot(ROOT)
        audit_drawing(ROOT, "DRW-0003", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        audit_drawing(ROOT, "DRW-0001", today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        self.assertEqual(snapshot(ROOT), before)

    def test_exit_code_follows_blocking_findings(self) -> None:
        self.assertEqual(audit_exit_code([]), 0)
        self.assertEqual(
            audit_exit_code([{"code": "E_DELIVERABLE_NO_REQ", "severity": "block"}]),
            2,
        )


class AuditCliTest(unittest.TestCase):
    def test_cli_json_output_is_a_report(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = drawing_main(["audit", "DRW-0005", "--json"])
        self.assertEqual(code, 0)
        report = json.loads(buffer.getvalue())
        self.assertEqual(report["drawing"], "DRW-0005")
        self.assertEqual(report["as_if_schema"], AS_IF_SCHEMA)
        self.assertEqual(report["findings"], [])

    def test_cli_unknown_drawing_is_an_input_error(self) -> None:
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors):
            code = drawing_main(["audit", "DRW-9999"])
        self.assertEqual(code, 3)
        self.assertIn("E_INPUT", errors.getvalue())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
