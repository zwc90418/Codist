"""``codist.drawing audit`` 的收据：按 ``@4`` 规则体检、只读、不判注册态。

三组判定：

- 已注册的 ``@4`` 图体检结果与 ``check --stage list`` 一致（同一套规则，少掉的
  只有注册门）；
- 老图（``@2``）在体检里按 ``@4`` 跑：同一个块按声明版本检查是空的，按 ``@4``
  才报出严判层的缺口——这正是“升级前体检单”的用途；
- 体检不写盘：账本字节、``REGISTRY.json``、``drawings/`` 目录清单一字不动。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist.drawing import (
    load_referenced_drawings,
    main as drawing_main,
    read_document,
    validate_machine,
)
from codist.drawing_audit import (
    AS_IF_SCHEMA,
    as_if_block,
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


def snapshot(root: Path) -> tuple[bytes, bytes, tuple[str, ...], int]:
    """账本字节 + REGISTRY 字节 + drawings 目录清单 + 事件数。"""
    ledger_bytes = (root / "ledger" / "current.jsonl").read_bytes()
    registry_bytes = (root / "drawings" / "REGISTRY.json").read_bytes()
    names = tuple(sorted(path.name for path in (root / "drawings").iterdir()))
    return ledger_bytes, registry_bytes, names, len(Ledger(root).verified_events())


class AuditRegisteredAt4Test(unittest.TestCase):
    def test_registered_at4_drawing_is_clean(self) -> None:
        report = audit_drawing(ROOT, "DRW-0005")
        self.assertEqual(report["drawing"], "DRW-0005")
        self.assertEqual(report["schema"], "codist/drawing@4")
        self.assertEqual(report["as_if_schema"], AS_IF_SCHEMA)
        self.assertEqual(report["findings"], [])

    def test_audit_matches_the_list_stage_of_the_validator(self) -> None:
        """同一份 ``@4`` 图：audit 的 findings 与 ``check --stage list`` 完全一致。"""
        block, parse = read_document(ROOT / "drawings" / "DRW-0005.md")
        self.assertEqual(parse, [])
        prd_block, prd_findings = read_prd_block(ROOT, block)
        self.assertEqual(prd_findings, [])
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
        )
        report = audit_drawing(ROOT, "DRW-0005")
        self.assertEqual(report["findings"], expected)

    def test_path_form_is_reported_relative_posix(self) -> None:
        report = audit_drawing(ROOT, "drawings/DRW-0005.md")
        self.assertEqual(report["path"], "drawings/DRW-0005.md")
        self.assertEqual(report["findings"], [])


class AuditAt2AsIfAt4Test(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        (self.root / "drawings").mkdir()
        prd = sample_block()
        (self.root / "prd" / "PRD-0001.md").write_text(sample_markdown(prd), encoding="utf-8")
        block = minimal_drawing(prd, schema="codist/drawing@2")
        (self.root / "drawings" / "DRW-0001.md").write_text(
            drawing_markdown(block), encoding="utf-8"
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_as_if_block_only_changes_the_schema_gate(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        upgraded = as_if_block(block)
        self.assertEqual(upgraded["schema"], AS_IF_SCHEMA)
        self.assertEqual(block["schema"], "codist/drawing@2")  # 原块一字不动
        upgraded["schema"] = block["schema"]
        self.assertEqual(upgraded, block)

    def test_at2_block_passes_the_declared_version_but_fails_as_if_at4(self) -> None:
        block = minimal_drawing(schema="codist/drawing@2")
        prd_block = sample_block()
        declared: list[dict[str, str]] = []
        run_checks(block, prd_block, declared)
        self.assertEqual(
            [
                code for code in codes_of(declared)
                if code.startswith("E_DELIVERABLE") or code == "E_AC_NOT_EXECUTED"
            ],
            [],
        )
        report = audit_drawing(self.root, "DRW-0001")
        codes = codes_of(report["findings"])
        self.assertIn("E_DELIVERABLE_NO_REQ", codes)
        self.assertIn("E_AC_NOT_EXECUTED", codes)

    def test_report_names_the_declared_and_the_as_if_schema(self) -> None:
        report = audit_drawing(self.root, "DRW-0001")
        self.assertEqual(report["schema"], "codist/drawing@2")
        self.assertEqual(report["as_if_schema"], AS_IF_SCHEMA)

    def test_audit_block_appends_into_the_caller_list(self) -> None:
        collected: list[dict[str, str]] = []
        result = audit_block(
            minimal_drawing(schema="codist/drawing@2"), sample_block(), findings=collected
        )
        self.assertEqual(result, collected)
        self.assertTrue(collected)


class AuditIsReadOnlyTest(unittest.TestCase):
    def test_audit_does_not_touch_the_ledger_or_the_registry(self) -> None:
        before = snapshot(ROOT)
        audit_drawing(ROOT, "DRW-0003")
        audit_drawing(ROOT, "DRW-0001")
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
