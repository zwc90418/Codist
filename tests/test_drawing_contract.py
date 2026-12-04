"""图纸契约：最小图纸通过 list、full 幂等落盘、确认/PRD/版本/scope 规则。"""

from __future__ import annotations

import contextlib
import io
import json
import re
import tempfile
import unittest
from datetime import date, datetime
from functools import partial
from pathlib import Path
from unittest import mock

from codist import clock, drawing, prd
from codist.canonical import sha256_hex
from codist.drawing_registry import artifact_bytes, write_registry
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger, LedgerBusy, LedgerError
from codist.ledger_core import verify_events

from tests.drawing_support import (
    drawing_markdown,
    minimal_drawing,
    signed_compliant,
    signed_drawing,
    stub_checker_functions,
    upgrade_to_v7,
)
from tests.support import ROOT, codes_of, sample_block, sample_markdown, signed_sample
from tests import arch_support
from tests.registration_support import fixture_append
from tests.test_run_debt import item as run_debt_item, write_debt


def fake_checkers():
    """首次注册要求六项检查器齐全；T02–T09 尚未交付，用空实现只证明门禁形状。"""
    return stub_checker_functions({
        "checklist": "check",
        "decision": "check",
        "drawing_relations": "check_relations",
        "prd_revision": "check_milestone",
        "ownership": "check_registration",
    })


def at3_signed(prd_block: dict | None = None) -> dict:
    """``@7`` 起首次注册要过严判层、ARCH pin 与三条 @7 规则：用能过全部的最小图纸。"""
    block = signed_compliant(prd_block)
    arch_support.pin(block)
    upgrade_to_v7(block)
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    return block


def full_check(path: Path, root: Path) -> list[dict[str, str]]:
    with fake_checkers():
        return drawing.check_file(path, root=root, today=date(2026, 11, 19))


def validate(block: dict, *, stage: str = "list", entries=None, prd_block=None, **kwargs):
    return drawing.validate_machine(
        block,
        stage=stage,
        prd_block=sample_block() if prd_block is None else prd_block,
        registry_entries=entries,
        **kwargs,
        today=date(2026, 11, 19),
    )


def prepare_root(root: Path) -> Path:
    """注册样例 PRD 与测试 ARCH，再写一份已签名的 ``@7`` 最小图纸。"""
    (root / "prd").mkdir()
    (root / "prd" / "PRD-0001.md").write_text(sample_markdown(signed_sample()), encoding="utf-8")
    assert prd.register_file(root / "prd" / "PRD-0001.md", root=root, today=date(2026, 11, 19))["ok"]
    arch_support.install(root)
    (root / "drawings").mkdir()
    path = root / "drawings" / "DRW-0001.md"
    path.write_text(drawing_markdown(at3_signed()), encoding="utf-8")
    return path


def registry_entry(block: dict, *, revision: int = 1, hash_value: str | None = None) -> dict:
    return {
        "drawing_id": block["drawing_id"],
        "revision": revision,
        "drawing_hash": hash_value if hash_value is not None else drawing_hash(block),
        "prd_hash": block["prd"]["hash"],
        "at": "2026-10-20T00:00:00.000Z",
    }


class ContractValidationTest(unittest.TestCase):
    def test_minimal_list_passes(self) -> None:
        self.assertEqual(validate(minimal_drawing()), [])

    def test_list_check_file_requires_registered_prd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "drawings").mkdir()
            path = root / "drawings" / "DRW-0001.md"
            path.write_text(drawing_markdown(minimal_drawing()), encoding="utf-8")
            findings = drawing.check_file(path, stage="list", root=root, today=date(2026, 11, 19))
            self.assertIn("E_TRACE_UNKNOWN", codes_of(findings))

    def test_full_check_writes_event_artifact_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            self.assertEqual(full_check(path, root), [])

            expected = artifact_bytes(at3_signed())
            artifact = root / "drawings" / "DRW-0001.rev1.json"
            self.assertEqual(artifact.read_bytes(), expected)
            document = json.loads(artifact.read_text(encoding="utf-8"))
            self.assertEqual(document["schema"], "codist/drawing-json@1")
            self.assertEqual(document["verdict"], "pass")
            self.assertEqual(document["validator"], {"name": "codist.drawing", "version": 1})
            self.assertEqual([task["task_id"] for task in document["tasks"]], ["T01"])

            events = Ledger(root).events()
            self.assertEqual(
                [event["type"] for event in events],
                ["prd.registered", "arch.registered", "drawing.validated"],
            )
            event = events[-1]
            self.assertEqual(event["actor"], {
                "role": "validator", "id": "codist.drawing", "document_review_policy": "pre-effective",
            })
            self.assertEqual(event["object"], {"kind": "drawing", "id": "DRW-0001", "rev": 1})
            payload = event["payload"]
            self.assertEqual(
                set(payload),
                {"drawing_id", "revision", "drawing_hash", "json_hash", "prd",
                 "task_ids", "milestone"},
                "REQ-34/35：milestone 是可核验的差集比较面，随事件一起进链",
            )
            self.assertEqual(payload["drawing_hash"], drawing_hash(at3_signed()))
            self.assertEqual(payload["json_hash"], sha256_hex(expected))
            self.assertEqual(payload["task_ids"], ["T01"])
            self.assertEqual(payload["prd"], at3_signed()["prd"])
            self.assertEqual(payload["milestone"], at3_signed()["milestone"])

            registry = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(registry["schema"], "codist/drawing-registry@1")
            self.assertEqual(len(registry["entries"]), 1)
            self.assertEqual(registry["entries"][0]["at"], event["at"])
            self.assertEqual(registry["entries"][0]["prd_hash"], at3_signed()["prd"]["hash"])

    def test_repeated_full_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            self.assertEqual(full_check(path, root), [])
            artifact = root / "drawings" / "DRW-0001.rev1.json"
            first = artifact.read_bytes()
            before = len(Ledger(root).events())

            self.assertEqual(full_check(path, root), [])
            self.assertEqual(artifact.read_bytes(), first)
            self.assertEqual(len(Ledger(root).events()), before)
            registry = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(len(registry["entries"]), 1)

    def test_failure_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            block = at3_signed()
            del block["confirmation"]
            path.write_text(drawing_markdown(block), encoding="utf-8")

            findings = full_check(path, root)
            self.assertIn("E_CONFIRMATION_MISSING", codes_of(findings))
            self.assertFalse((root / "drawings" / "DRW-0001.rev1.json").exists())
            self.assertFalse((root / "drawings" / "REGISTRY.json").exists())
            self.assertEqual(
                [event["type"] for event in Ledger(root).events()],
                ["prd.registered", "arch.registered"],
            )

    def test_first_registration_requires_latest_schema(self) -> None:
        """首次注册必须是最新 schema：降回 ``@3`` 并重算 hash 仍报 ``E_CHECK_MISSING``。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            block = at3_signed()
            block["schema"] = "codist/drawing@3"
            block["architecture"].pop("arch", None)  # 真实的 @3 块没有 @6 的 pin
            for task in block["tasks"]:
                for step in task["steps"]:
                    step.pop("do", None)  # ``do`` 是 @7 才登记的新键
            block["confirmation"]["drawing_hash"] = drawing_hash(block)
            path.write_text(drawing_markdown(block), encoding="utf-8")

            findings = full_check(path, root)
            self.assertEqual(codes_of(findings), ["E_CHECK_MISSING"])
            self.assertFalse((root / "drawings" / "DRW-0001.rev1.json").exists())

    def test_documented_drawing_hash_is_reproducible(self) -> None:
        text = (ROOT / "reqdiscuss" / "codist" / "DRAWING.draft.md").read_text(encoding="utf-8")
        match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
        self.assertIsNotNone(match)
        sample = json.loads(match.group(1))
        actual = drawing_hash(sample)
        self.assertEqual(actual, sample["confirmation"]["drawing_hash"])
        self.assertEqual(actual, "448a1ba3ea1e3917fe9e81d6e01f926eb0dbedd12a17b4978ec57b33a5ea6e5b")


class ConfirmationTest(unittest.TestCase):
    def test_missing_confirmation(self) -> None:
        block = signed_drawing()
        del block["confirmation"]
        self.assertIn("E_CONFIRMATION_MISSING", codes_of(validate(block, stage="full")))

    def test_stale_confirmation(self) -> None:
        block = signed_drawing()
        block["title"] = "签名后改了标题"
        self.assertIn("E_CONFIRMATION_STALE", codes_of(validate(block, stage="full")))

    def test_supervisor_without_capability_ref(self) -> None:
        block = signed_drawing()
        block["confirmation"]["by"] = "supervisor"
        self.assertIn("E_CONFIRMATION_BY_INVALID", codes_of(validate(block, stage="full")))

    def test_supervisor_with_capability_ref_passes(self) -> None:
        block = signed_drawing()
        block["confirmation"]["by"] = "supervisor"
        block["confirmation"]["capability_ref"] = "grant:G-01"
        self.assertEqual(validate(block, stage="full"), [])

    def test_unknown_confirmer(self) -> None:
        block = signed_drawing()
        block["confirmation"]["by"] = "worker"
        self.assertIn("E_CONFIRMATION_BY_INVALID", codes_of(validate(block, stage="full")))


class PrdCrossCheckTest(unittest.TestCase):
    def test_prd_document_hash_mismatch(self) -> None:
        prd_block = sample_block()
        prd_block["goal"] = "正文被改过"
        findings = validate(signed_drawing(), stage="full", prd_block=prd_block)
        self.assertIn("E_PRD_HASH_MISMATCH", codes_of(findings))

    def test_prd_registry_hash_mismatch(self) -> None:
        entries = [registry_entry(minimal_drawing(), hash_value="0" * 64)]
        entries[0]["prd_hash"] = "0" * 64
        findings = validate(
            signed_drawing(), stage="full", prd_registry_entries=entries
        )
        self.assertIn("E_PRD_HASH_MISMATCH", codes_of(findings))

    def test_ledger_event_hash_mismatch(self) -> None:
        events = [
            {
                "type": "prd.registered",
                "payload": {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "0" * 64},
            }
        ]
        findings = validate(signed_drawing(), stage="full", ledger_events=events)
        self.assertIn("E_PRD_HASH_MISMATCH", codes_of(findings))

    def test_prd_artifact_hash_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "PRD-0001.rev1.json").write_text(
                json.dumps({"prd_hash": "0" * 64}), encoding="utf-8"
            )
            findings = validate(
                signed_drawing(), stage="full", artifact_dir=directory
            )
            self.assertIn("E_PRD_HASH_MISMATCH", codes_of(findings))

    def test_check_file_registry_mismatch_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            registry_path = root / "prd" / "REGISTRY.json"
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
            registry["entries"][0]["prd_hash"] = "0" * 64
            registry_path.write_text(json.dumps(registry), encoding="utf-8")

            findings = full_check(path, root)
            self.assertIn("E_PRD_HASH_MISMATCH", codes_of(findings))
            self.assertFalse((root / "drawings" / "DRW-0001.rev1.json").exists())


class RevisionTest(unittest.TestCase):
    def test_first_revision_must_be_one(self) -> None:
        block = minimal_drawing()
        block["revision"] = 2
        self.assertIn("E_REVISION_NOT_MONOTONIC", codes_of(validate(block, entries=[])))

    def test_same_version_same_hash_passes(self) -> None:
        block = minimal_drawing()
        self.assertEqual(validate(block, entries=[registry_entry(block)]), [])

    def test_same_version_different_hash_is_rewritten(self) -> None:
        block = minimal_drawing()
        entries = [registry_entry(block, hash_value="deadbeef")]
        self.assertIn("E_REVISION_REWRITTEN", codes_of(validate(block, entries=entries)))

    def test_next_revision_passes(self) -> None:
        first = minimal_drawing()
        second = minimal_drawing()
        second["revision"] = 2
        self.assertEqual(validate(second, entries=[registry_entry(first)]), [])

    def test_revision_gap_is_rejected(self) -> None:
        first = minimal_drawing()
        third = minimal_drawing()
        third["revision"] = 3
        self.assertIn(
            "E_REVISION_NOT_MONOTONIC",
            codes_of(validate(third, entries=[registry_entry(first)])),
        )

    def test_ledger_same_revision_different_hash_is_rejected(self) -> None:
        block = minimal_drawing()
        events = [
            {
                "type": "drawing.validated",
                "payload": {
                    "drawing_id": block["drawing_id"],
                    "revision": block["revision"],
                    "drawing_hash": "0" * 64,
                },
            }
        ]
        findings = validate(block, entries=[], ledger_events=events)
        self.assertIn("E_REVISION_REWRITTEN", codes_of(findings))


class TaskKindTest(unittest.TestCase):
    """X-07：kind 闭集含 baseline（REQ-45），闭集外的值一律拒。"""

    def test_baseline_kind_is_accepted(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["kind"] = "baseline"
        block["tasks"][0]["must_not"] = ["不得改实现"]
        self.assertEqual(validate(block), [])

    def test_yellow_kind_is_rejected(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["kind"] = "yellow"
        self.assertIn("E_TYPE_MISMATCH", codes_of(validate(block)))

    def test_repair_and_fix_only_kinds_are_accepted(self) -> None:
        """REQ-74：重开后的任务类别必须能在机器块里表达。"""
        for kind in ("repair", "fix-only"):
            with self.subTest(kind=kind):
                block = minimal_drawing()
                block["tasks"][0]["kind"] = kind
                self.assertEqual(validate(block), [])


class ScopeTest(unittest.TestCase):
    def test_missing_scope(self) -> None:
        block = minimal_drawing()
        del block["scope"]
        self.assertIn("E_SCOPE_EMPTY", codes_of(validate(block)))

    def test_empty_scope(self) -> None:
        block = minimal_drawing()
        block["scope"]["ac_refs"] = []
        self.assertIn("E_SCOPE_EMPTY", codes_of(validate(block)))

    def test_duplicate_scope_ref(self) -> None:
        block = minimal_drawing()
        block["scope"]["req_refs"] = ["REQ-01", "REQ-01"]
        self.assertIn("E_SCOPE_EMPTY", codes_of(validate(block)))

    def test_trace_out_of_scope(self) -> None:
        block = minimal_drawing()
        block["tasks"][0]["traces"]["req_refs"] = ["REQ-02"]
        self.assertIn("E_TRACE_OUT_OF_SCOPE", codes_of(validate(block)))

    def test_scope_req_uncovered(self) -> None:
        block = minimal_drawing()
        block["scope"]["req_refs"] = ["REQ-01", "REQ-02"]
        self.assertIn("E_TRACE_REQ_UNCOVERED", codes_of(validate(block)))

    def test_scope_ac_uncovered(self) -> None:
        block = minimal_drawing()
        block["scope"]["ac_refs"] = ["AC-01", "AC-02"]
        self.assertIn("E_TRACE_AC_UNCOVERED", codes_of(validate(block)))


class CliTest(unittest.TestCase):
    def _run(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = drawing.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_pass_returns_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            with fake_checkers():
                code, out, _ = self._run(
                    ["check", str(path), "--root", str(root), "--json"]
                )
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out), [])

    def test_reject_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "drawings").mkdir()
            path = root / "drawings" / "DRW-0001.md"
            path.write_text(drawing_markdown(signed_drawing()), encoding="utf-8")
            code, out, _ = self._run(["check", str(path), "--root", str(root), "--json"])
            self.assertEqual(code, 2)
            self.assertTrue(json.loads(out))

    def test_register_uses_locked_day_for_run_debt(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        caller_at = datetime(2026, 11, 18, 12).astimezone()
        today = caller_at.date()
        with mock.patch.object(clock, "utc_now", return_value=datetime.fromisoformat("2026-11-18T12:00:00+00:00")):
            path = prepare_root(root)
        write_registry(root, [])
        block = at3_signed()
        run = block["tasks"][0]["steps"][0]["run"]
        write_debt(root, [run_debt_item(drawing=block["drawing_id"], rev=block["revision"],
                                       run=run["id"], cmd=run["cmd"])], due="2026-11-19")

        def snapshot() -> dict[Path, bytes]:
            return {p.relative_to(root): p.read_bytes() for p in root.rglob("*")
                    if p.is_file() and p.name != ".lock"}

        before = snapshot()
        event_count = len(Ledger(root).verified_events())
        check_with_today = partial(drawing.check_file, today=today)
        locked_at = datetime.fromisoformat("2026-11-20T12:00:00+00:00")
        with (fake_checkers(), mock.patch.object(clock, "utc_now", return_value=locked_at),
              mock.patch.object(drawing, "check_file", side_effect=check_with_today)):
            args = [str(path), "--root", str(root), "--json", "--now", caller_at.isoformat()]
            code, out, err = self._run(["check", *args])
            self.assertEqual(code, 0, out + err)
            self.assertEqual(json.loads(out), [])
            code, out, err = self._run(["register", *args])

        self.assertEqual(code, 2, out + err)
        self.assertIn(("E_RUN_DEBT_EXPIRED", "block"),
                      [(f["code"], f["severity"]) for f in json.loads(out)])
        self.assertEqual(len(Ledger(root).verified_events()), event_count)
        self.assertEqual(snapshot(), before)

    def test_missing_file_returns_3(self) -> None:
        code, _, err = self._run(["check", "no-such-drawing.md"])
        self.assertEqual(code, 3)
        self.assertIn("E_INPUT", err)

    def test_bad_stage_returns_3(self) -> None:
        code, _, _ = self._run(["check", "x.md", "--stage", "bogus"])
        self.assertEqual(code, 3)

    def test_busy_ledger_returns_4(self) -> None:
        with mock.patch("codist.drawing.check_file", side_effect=LedgerBusy("另一个写者")):
            code, _, err = self._run(["check", "x.md"])
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)


class LedgerPayloadTest(unittest.TestCase):
    def _payload(self) -> dict:
        return {
            "drawing_id": "DRW-0001",
            "revision": 1,
            "drawing_hash": "a" * 64,
            "json_hash": "b" * 64,
            "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64},
            "task_ids": ["T01"],
        }

    def _append(self, root: Path, payload: dict) -> None:
        fixture_append(Ledger(root),
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            payload,
        )

    def test_valid_payload_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._append(Path(tmp), self._payload())
            self.assertEqual(verify_events(Ledger(tmp).events()), 1)

    def test_task_ids_must_be_string_array(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = self._payload()
            payload["task_ids"] = "T01"
            with self.assertRaises(LedgerError):
                self._append(Path(tmp), payload)

    def test_hashes_must_be_hex64(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = self._payload()
            payload["drawing_hash"] = "not-a-hash"
            with self.assertRaises(LedgerError):
                self._append(Path(tmp), payload)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
