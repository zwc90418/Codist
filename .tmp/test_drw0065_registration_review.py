"""Offline tests for DRW-0065 first-pin review validation and sealed registration."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, contextmanager, nullcontext, redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch
from uuid import uuid4

from drw0065_test_scratch import Scratch
from test_agy_review_evidence import fixture as carbon_fixture, request_hash
import run_agy_review_evidence as carbon
from read_drw0065_material import fragment as read_fragment

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("drw0065_registration", ROOT / ".tmp/register_drw0065.py")
reg = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = reg
SPEC.loader.exec_module(reg)


def fixture(root: Path):
    candidate = root / "drawings" / "DRW-0065.md"
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b"candidate bytes\n")
    block = {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0065",
        "revision": 1,
        "prd": {"id": "PRD-0001", "rev": 54, "hash": "a" * 64},
        "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 76, "hash": "b" * 64}},
        "tasks": [{"task_id": "T01", "traces": {"req_refs": ["REQ-212"], "ac_refs": ["AC-238"]}}],
    }
    prd = {
        "revision": 54,
        "requirements": [{"req_id": "REQ-212"}, {"req_id": "REQ-213"}],
        "acceptance": [{"ac_id": "AC-238"}, {"ac_id": "AC-239"}],
    }
    raw = candidate.read_bytes()
    report = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": "baseline",
        "stage": "已出图未开工",
        "input": {
            "artifact": {
                "kind": "drawing", "id": "DRW-0065", "rev": 1, "label": "DRW-0065.md",
                "path": "drawings/DRW-0065.md", "sha256": hashlib.sha256(raw).hexdigest(), "bytes_len": len(raw),
            },
            "pins": reg.drawing_review_pins(block),
            "rubric": "codist/review-rubric@1",
            "materials": {"AGENTS.md": "c" * 64},
        },
        "coverage": {"anchors": [], "req_refs": ["REQ-212", "REQ-213"], "ac_refs": ["AC-238", "AC-239"], "tasks": ["T01"]},
        "findings": [],
        "rubric": clear_rubric(),
        "exits": [],
        "conclusion": "pass",
        "reviewer": {"by": "independent-test-reviewer", "role": "reviewer", "independence_declared": True},
        "at": "2026-12-06T10:00:00-05:00",
        "brief": "offline fixture",
    }
    return candidate, block, prd, report


def clear_rubric() -> dict:
    questions = {
        question.id: {"verdict": "clear", "evidence": ["AC-238"]}
        for question in reg.review_rubric.DRAWING_QUESTIONS
    }
    questions["drawing-four#2"]["wiring"] = "Check the claims CLI fixture"
    questions["drawing-four#4"]["tasks"] = ["T01"]
    return {"questions": questions, "ac_verdicts": {"AC-238": {"verdict": "strong", "evidence": ["AC-238"]}}}


def fragment(path: str, raw: bytes, start: int, limit: int) -> bytes:
    return read_fragment(path, BytesIO(raw), start, limit)


REVIEWER = "01a00000-0000-7000-8000-000000000001"
AUTHORS = (
    "01a00000-0000-7000-8000-000000000002",
    "01a00000-0000-7000-8000-000000000003",
    "01a00000-0000-7000-8000-000000000004",
    "01a00000-0000-7000-8000-000000000005",
    "01a00000-0000-7000-8000-000000000006",
    "01a00000-0000-7000-8000-000000000007",
    "01a00000-0000-7000-8000-000000000008",
    "01a00000-0000-7000-8000-000000000009",
    "01a00000-0000-7000-8000-000000000010",
    "01a00000-0000-7000-8000-000000000011",
    "01a00000-0000-7000-8000-000000000012",
    "01a00000-0000-7000-8000-000000000013",
    "01a00000-0000-7000-8000-0000000000ab",
    "01a00000-0000-7000-8000-0000000000ac",
    "01a00000-0000-7000-8000-0000000000ad",
)


def session_log(session=REVIEWER, sandbox="read-only") -> bytes:
    return f"OpenAI Codex v0.fixture\n--------\nsandbox: {sandbox}\nsession id: {session}\n--------\n".encode()


def tool_log(*segments: bytes) -> bytes:
    return (
        session_log() + b'user\nfixture prompt\ncodex\nexec\n"pwsh" -Command "python -B -X utf8 '
        b'.tmp/read_drw0065_material.py --path AGENTS.md"\n succeeded in 9ms:\n' + b"".join(segments)
    )


@contextmanager
def agy_scratch_dir(*, prefix, dir):
    # The fixture's inherited ACL lets the sandbox write simulated process output.
    path = Path(dir) / f"{prefix}{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        for entry in path.iterdir():
            entry.unlink()
        path.rmdir()


def assert_preserved_stream(test, stderr, temp_root, raw):
    match = re.search(r"^Preserved agy stream-json log \((\d+) bytes\): (.+)$", stderr.getvalue(), re.MULTILINE)
    test.assertIsNotNone(match, stderr.getvalue())
    size, location = match.groups()
    path = Path(location)
    test.assertEqual(path.resolve().parent, temp_root.resolve())
    test.assertFalse(path.resolve().is_relative_to(ROOT))
    test.assertEqual(int(size), len(raw))
    test.assertEqual(path.read_bytes(), raw)
    return path


class RegistrationReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Scratch()
        self.addCleanup(self.temp.cleanup)
        self.root = self.temp.path
        self.candidate, self.block, self.prd, self.report = fixture(self.root)
        self.old_candidate = reg.CANDIDATE
        reg.CANDIDATE = self.candidate

    def tearDown(self) -> None:
        reg.CANDIDATE = self.old_candidate

    def raw(self, report=None):
        return reg.review_schema.serialize_report(report or self.report)

    def validate(self, raw, report=None):
        return reg.validate_review_snapshot(
            raw,
            self.block,
            self.prd,
            arch_block={},
            expected_materials={"AGENTS.md": "c" * 64},
        )

    def test_valid_full_baseline_passes(self) -> None:
        facts = self.validate(self.raw())
        self.assertEqual(facts["requirements"], 2)
        self.assertEqual(facts["acceptance"], 2)
        self.assertEqual(facts["mode"], "baseline")

    def test_delta_is_rejected(self) -> None:
        report = copy.deepcopy(self.report)
        report["mode"] = "delta"
        with self.assertRaisesRegex(reg.RegistrationError, "mode=baseline"):
            self.validate(self.raw(report))

    def test_missing_full_coverage_is_rejected(self) -> None:
        report = copy.deepcopy(self.report)
        report["coverage"]["req_refs"] = ["REQ-212"]
        with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_COVERAGE"):
            self.validate(self.raw(report))

    def test_official_drawing_four_is_required(self) -> None:
        report = copy.deepcopy(self.report)
        del report["rubric"]["questions"]["drawing-four#2"]
        with self.assertRaisesRegex(reg.RegistrationError, "E_RUBRIC_QUESTION_MISSING"):
            self.validate(self.raw(report))

    def test_nonreviewer_role_is_rejected(self) -> None:
        report = copy.deepcopy(self.report)
        report["reviewer"]["role"] = "worker"
        with self.assertRaisesRegex(reg.RegistrationError, "reviewer role"):
            self.validate(self.raw(report))

    def test_nonindependent_report_is_rejected(self) -> None:
        report = copy.deepcopy(self.report)
        report["reviewer"]["independence_declared"] = False
        with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_BINDING"):
            self.validate(self.raw(report))

    def test_candidate_byte_drift_is_rejected(self) -> None:
        self.candidate.write_bytes(b"drifted\n")
        with self.assertRaisesRegex(reg.RegistrationError, "exact unsigned candidate"):
            self.validate(self.raw())

    def test_registration_rejects_missing_dry_run_binding_before_review(self) -> None:
        with (
            patch.object(reg, "ROOT", self.root),
            patch.object(reg.LeaseStore, "verify"),
            patch.object(reg, "caller_from_env"),
            patch.object(reg.drawing, "parse_document_bytes", return_value=(self.block, [])),
            patch.object(reg, "REVIEW", self.root / "unreadable-review.json"),
        ):
            with self.assertRaisesRegex(reg.RegistrationError, "E_DRY_RUN_BINDING"):
                reg._run()

    def test_material_manifest_is_exact_not_just_nonempty(self) -> None:
        report = copy.deepcopy(self.report)
        report["input"]["materials"] = {}
        with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_BINDING"):
            self.validate(self.raw(report))
        for materials in (
            {"AGENTS.md": "d" * 64},
            {"AGENTS.md": "c" * 64, "extra.md": "e" * 64},
        ):
            report = copy.deepcopy(self.report)
            report["input"]["materials"] = materials
            with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_MATERIALS"):
                self.validate(self.raw(report))

    def test_file_information_uses_official_dword_offsets(self) -> None:
        buffer = bytearray(52)
        struct.pack_into("<I", buffer, 0, 0x80)
        struct.pack_into("<IIII", buffer, 28, 0x11223344, 1, 0x55667788, 0x99AABBCC)
        self.assertEqual(
            reg.file_information(buffer),
            (0x80, 0x11223344, 1, 0x55667788, 0x99AABBCC),
        )
        with self.assertRaisesRegex(reg.RegistrationError, "short BY_HANDLE"):
            reg.file_information(b"short")

    def test_actor_falls_back_to_verified_lease_session(self) -> None:
        caller = type("Caller", (), {"actor_id": None})()
        lease = type("Lease", (), {"session_id": "session-test"})()
        self.assertEqual(reg.actor_from_lease(caller, lease), {"role": "supervisor", "id": "session-test"})
        caller.actor_id = "explicit-actor"
        self.assertEqual(reg.actor_from_lease(caller, lease)["id"], "explicit-actor")

    def test_registered_prd_snapshot_is_authoritative_and_exact(self) -> None:
        machine = {
            "prd_id": "PRD-0001", "revision": 54,
            "requirements": [{"req_id": f"REQ-{index}"} for index in range(1, 215)],
            "acceptance": [{"ac_id": f"AC-{index}"} for index in range(1, 241)],
        }
        document = {"prd_id": "PRD-0001", "revision": 54, "prd_hash": "a" * 64, "machine": machine}
        old_read = reg.review_store.read_registered_bytes
        try:
            reg.review_store.read_registered_bytes = lambda *args, **kwargs: {"raw": json.dumps(document).encode("utf-8"), "content_hash": "a" * 64}
            loaded = reg.load_registered_prd(self.block)
            self.assertEqual(len(loaded["requirements"]), 214)
            self.assertEqual(len(loaded["acceptance"]), 240)
            document["prd_hash"] = "b" * 64
            with self.assertRaisesRegex(reg.RegistrationError, "identity/hash"):
                reg.load_registered_prd(self.block)
            document["prd_hash"] = "a" * 64
            document["machine"]["requirements"].pop()
            with self.assertRaisesRegex(reg.RegistrationError, "exactly 214"):
                reg.load_registered_prd(self.block)
        finally:
            reg.review_store.read_registered_bytes = old_read

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_sealed_path_denies_write_delete_and_placeholder_creation(self) -> None:
        reviews = self.root / "reviews"
        reviews.mkdir()
        path = reviews / "DRW-0065.rev1.review.json"
        path.write_bytes(b"sealed")
        old_root = reg.ROOT
        try:
            reg.ROOT = self.root
            with reg.sealed_path(path, readonly_ancestors={reviews}) as seal:
                with self.assertRaises(PermissionError):
                    path.write_bytes(b"changed")
                with self.assertRaises(PermissionError):
                    path.unlink()
                seal.assert_identity()
            self.assertEqual(path.read_bytes(), b"sealed")
        finally:
            reg.ROOT = old_root

    @unittest.skipUnless(os.name == "nt", "Windows reparse semantics")
    def test_sealed_path_rejects_symlink(self) -> None:
        target = self.root / "target.json"
        target.write_bytes(b"target")
        link = self.root / "link.json"
        try:
            os.symlink(target, link)
        except OSError as exc:
            self.skipTest(f"symlink privilege unavailable: {exc}")
        old_root = reg.ROOT
        try:
            reg.ROOT = self.root
            with self.assertRaisesRegex(reg.RegistrationError, "unsafe path|reparse"):
                with reg.sealed_path(link):
                    pass
        finally:
            reg.ROOT = old_root

    def test_official_gate_call_counter(self) -> None:
        old_gate = reg.review_record_gate.gate
        try:
            exec("def gate(*, kind, artifact_id, revision, **kwargs):\n    return []\n", reg.review_record_gate.__dict__)
            counter = {"count": 0}
            with reg.guard_official_gate(counter):
                reg.review_record_gate.gate(kind="drawing", artifact_id="DRW-0065", revision=1)
            self.assertEqual(counter["count"], 1)
        finally:
            reg.review_record_gate.gate = old_gate

    def test_legacy_fallback_guard_aborts(self) -> None:
        old_legacy = reg.review_record_gate._legacy
        try:
            exec("def _legacy(*, kind, artifact_id, revision, **kwargs):\n    return []\n", reg.review_record_gate.__dict__)
            with self.assertRaisesRegex(reg.RegistrationError, "legacy fallback"):
                with reg.guard_official_gate({"count": 0}):
                    reg.review_record_gate._legacy(kind="drawing", artifact_id="DRW-0065", revision=1)
        finally:
            reg.review_record_gate._legacy = old_legacy

    def test_official_gate_preflight_reads_sealed_actual_paths(self) -> None:
        review = self.root / "reviews" / "DRW-0065.rev1.review.json"
        review.parent.mkdir()
        report_raw = self.raw()
        review.write_bytes(report_raw)
        candidate_raw = self.candidate.read_bytes()
        old_root, old_review, old_gate = reg.ROOT, reg.REVIEW, reg.review_record_gate.gate
        observed = {}

        def fake_gate(root, **kwargs):
            observed["report"] = (root / "reviews" / "DRW-0065.rev1.review.json").read_bytes()
            observed["candidate"] = (root / kwargs["path"]).read_bytes()
            observed["snapshot"] = kwargs["snapshot"]
            return []

        try:
            reg.ROOT, reg.REVIEW = self.root, review
            reg.review_record_gate.gate = fake_gate
            with reg.sealed_path(review, readonly_ancestors={self.root / "reviews"}), reg.sealed_path(self.candidate):
                self.assertEqual(reg.official_gate_preflight(self.block, candidate_raw, "2026-12-06T10:00:00-05:00"), [])
            self.assertEqual(observed["report"], report_raw)
            self.assertEqual(observed["candidate"], candidate_raw)
            self.assertEqual(observed["snapshot"], candidate_raw)
            self.assertFalse(reg.review_placeholder.placeholder_path(self.root, "DRW-0065", 1).exists())
        finally:
            reg.ROOT, reg.REVIEW, reg.review_record_gate.gate = old_root, old_review, old_gate

    def test_prior_receipt_recovery_requires_same_report(self) -> None:
        registration = {"seq": 99, "payload": {"drawing_id": "DRW-0065", "revision": 1}}
        candidate_raw = self.candidate.read_bytes()
        report_raw = self.raw()
        receipt = {
            "schema": "codist/drw0065-registration-receipt@2",
            "ok": True,
            "registration_seq": 99,
            "drawing_hash": reg.drawing.drawing_hash(self.block),
            "reviewed_source_sha256": hashlib.sha256(candidate_raw).hexdigest(),
            "review_report_sha256": hashlib.sha256(report_raw).hexdigest(),
            "dry_run_binding_sha256": "e" * 64,
            "review_binding_receipt_sha256": "a" * 64,
            "review_lock_binding": {"report_sha256": hashlib.sha256(report_raw).hexdigest()},
        }
        receipt_path = self.root / "receipt.json"
        with patch.object(reg, "ROOT", self.root), patch.object(reg, "RECEIPT", receipt_path):
            def recover():
                return reg.matching_prior_receipt(
                    registration, self.block, candidate_raw, report_raw,
                    dry_run_binding_sha256="e" * 64, review_binding_receipt_sha256="a" * 64,
                )
            self.assertIsNone(recover())
            original = json.dumps(receipt).encode("utf-8")
            receipt_path.write_bytes(original)
            replacement = self.root / "replacement.json"
            replacement.write_bytes(b'{"ok":false}')
            read_bytes = Path.read_bytes
            reads = []

            def read_with_replacement(path):
                raw = read_bytes(path)
                reads.append(path)
                with self.assertRaises(PermissionError):
                    os.replace(replacement, path)
                return raw

            with patch.object(Path, "read_bytes", read_with_replacement):
                self.assertEqual(recover(), reg.sha(original))
            self.assertEqual(reads, [receipt_path])
            os.replace(replacement, receipt_path)
            with self.assertRaisesRegex(reg.RegistrationError, "E_REGISTRATION_RECOVERY"):
                recover()
            for field in ("review_report_sha256", "dry_run_binding_sha256", "review_binding_receipt_sha256"):
                with self.subTest(field=field):
                    reg.RECEIPT.write_text(json.dumps({**receipt, field: "f" * 64}), encoding="utf-8")
                    with self.assertRaisesRegex(reg.RegistrationError, "E_REGISTRATION_RECOVERY"):
                        recover()

    def test_exact_registration_lookup_and_binding(self) -> None:
        registration = {
            "type": "drawing.validated",
            "payload": {"drawing_id": "DRW-0065", "revision": 1, "drawing_hash": reg.drawing.drawing_hash(self.block)},
            "actor": {"reviewed_source_sha256": hashlib.sha256(self.candidate.read_bytes()).hexdigest(), "signed_archive_sha256": hashlib.sha256(b"signed").hexdigest()},
        }
        events = [{"type": "drawing.validated", "payload": {"drawing_id": "DRW-0064", "revision": 3}}, registration]
        self.assertIs(reg.find_registration(events), registration)
        signed_block = {"confirmation": {"drawing_hash": registration["payload"]["drawing_hash"]}}
        reg.verify_registration(registration, self.block, self.candidate.read_bytes(), b"signed", signed_block)
        registration["actor"]["reviewed_source_sha256"] = "f" * 64
        with self.assertRaisesRegex(reg.RegistrationError, "E_SIGNED_BINDING"):
            reg.verify_registration(registration, self.block, self.candidate.read_bytes(), b"signed", signed_block)


class DryRunBindingTests(unittest.TestCase):
    AT = "2026-12-06T10:00:00-05:00"

    def setUp(self) -> None:
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        self.root = scratch.path
        self.candidate = self.root / reg.CANDIDATE_PATH
        self.candidate.parent.mkdir()
        self.raw = (ROOT / reg.CANDIDATE_PATH).read_bytes()
        self.candidate.write_bytes(self.raw)
        self.block, findings = reg.drawing.parse_document_bytes(self.raw)
        self.assertEqual(findings, [])
        self.material = self.root / "AGENTS.md"
        self.material.write_bytes(b"approved material\n")
        self.sources = reg.checked_sources(ROOT, reg.FIRST_PIN_SOURCES, None)
        extra = {**self.sources, "prd/PRD-0001.md": (ROOT / "prd/PRD-0001.md").read_bytes(),
                 reg.LEGALIZATION_REPORT_PATH: b"fixture baseline\n",
                 reg.LEGALIZATION_BINDING_PATH: b"fixture baseline binding\n"}
        for name, raw in extra.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        materials = patch.object(reg, "MATERIAL_PATHS", [reg.CANDIDATE_PATH, "AGENTS.md", *extra])
        materials.start()
        self.addCleanup(materials.stop)
        self.manifest = reg.approved_manifest(self.root)
        self.materials = reg.material_bytes(self.root)
        self.prompt = ("Fixture\n" + reg.prompt_manifest(self.manifest)).encode("utf-8")
        self.answer = reg.dry_run._report('{"gaps":[]}', self.block)
        self.answer["materials_read"] = list(self.materials)
        self.record = reg.dry_run.record_path(self.root, reg.DRAWING_ID)
        self.record.parent.mkdir(parents=True)
        (self.root / reg.DRY_RUN_PROMPT).write_bytes(self.prompt)
        raw, record = self.write_answer_record(self.AT)
        self.binding_path = self.root / reg.DRY_RUN_BINDING
        self.log = tool_log(*(fragment(path, raw, 0, len(raw)) for path, raw in self.materials.items()))
        self.summary = reg.checked_read_receipts(self.log, self.materials, code="E_DRY_RUN_BINDING")
        self.binding = reg.dry_run_binding(
            self.raw, self.block, self.prompt, self.manifest, raw, record, at=self.AT, read_summary=self.summary,
        )
        self.binding_path.write_text(json.dumps(self.binding), encoding="utf-8")
        for relative, session in zip(reg.AUTHOR_LOGS, AUTHORS, strict=True):
            location = self.root / relative
            location.parent.mkdir(parents=True, exist_ok=True)
            location.write_bytes(session_log(session, "workspace-write [workdir]"))

    def write_answer_record(self, at):
        answer = json.dumps(self.answer).encode("utf-8")
        report = reg.dry_run._report(answer.decode("utf-8"), self.block)
        record = reg.dry_run._format_record(self.block, at, report).encode("utf-8")
        (self.root / reg.DRY_RUN_ANSWER).write_bytes(answer)
        self.record.write_bytes(record)
        return answer, record

    def verify(self):
        return reg.require_dry_run_binding(self.root, self.candidate.read_bytes(), self.block)

    def test_exact_current_record_and_answer_pass(self) -> None:
        self.assertEqual(self.verify()["materials"], self.manifest)

    def material_answer_mismatches(self):
        paths = list(self.materials)
        extra = "unexpected/material.md"
        return (
            ("missing", paths[1:], paths[0]),
            ("extra", [*paths, extra], extra),
            ("duplicate", [*paths, paths[1]], paths[1]),
        )

    def test_answer_material_mismatches_name_the_paths(self) -> None:
        for kind, paths, path in self.material_answer_mismatches():
            with self.subTest(kind=kind):
                raw = json.dumps({**self.answer, "materials_read": paths}).encode("utf-8")
                with self.assertRaises(reg.RegistrationError) as error:
                    reg.checked_dry_run_answer(raw, self.manifest)
                self.assertEqual(error.exception.code, "E_DRY_RUN_BINDING")
                self.assertIn(f"{kind}=[{path!r}]", error.exception.detail)

    def test_answer_material_diagnostics_are_bounded_and_order_independent(self) -> None:
        paths = list(self.materials)
        raw = json.dumps({**self.answer, "materials_read": paths[::-1]}).encode("utf-8")
        self.assertEqual(reg.checked_dry_run_answer(raw, self.manifest)["materials_read"], paths[::-1])
        extra = "extra/" + "x" * 10000
        raw = json.dumps({
            **self.answer,
            "materials_read": [*paths[1:], paths[1], extra, *(f"extra/{i:02}.md" for i in range(25))],
        }).encode("utf-8")
        with self.assertRaises(reg.RegistrationError) as error:
            reg.checked_dry_run_answer(raw, self.manifest)
        detail = error.exception.detail
        self.assertIn(f"missing=[{paths[0]!r}]", detail)
        self.assertIn(f"duplicate=[{paths[1]!r}]", detail)
        self.assertIn("extra/00.md", detail)
        self.assertIn(" more", detail)
        self.assertLess(len(detail), 3000)
        long_path_raw = json.dumps({**self.answer, "materials_read": [*paths, extra]}).encode("utf-8")
        with self.assertRaises(reg.RegistrationError) as error:
            reg.checked_dry_run_answer(long_path_raw, self.manifest)
        self.assertIn("extra/xxx", error.exception.detail)
        self.assertLess(len(error.exception.detail), 3000)

    def test_body_only_change_is_rejected_with_unchanged_machine_hash(self) -> None:
        self.candidate.write_bytes(self.raw + b"new body\n")
        changed_block, findings = reg.drawing.parse_document_bytes(self.candidate.read_bytes())
        self.assertEqual(findings, [])
        self.assertEqual(reg.drawing.drawing_hash(changed_block), self.binding["drawing_hash"])
        with self.assertRaisesRegex(reg.RegistrationError, "E_DRY_RUN_BINDING"):
            reg.require_dry_run_binding(self.root, self.candidate.read_bytes(), changed_block)

    def test_material_change_is_rejected(self) -> None:
        self.material.write_bytes(b"updated material\n")
        with self.assertRaisesRegex(reg.RegistrationError, "prompt manifest differs"):
            self.verify()

    def test_missing_sidecar_is_rejected(self) -> None:
        self.binding_path.unlink()
        with self.assertRaisesRegex(reg.RegistrationError, "cannot read current dry-run evidence"):
            self.verify()

    def test_nonzero_gap_is_rejected_even_with_refreshed_digests(self) -> None:
        self.answer["gaps"] = ["open gap"]
        answer, record = self.write_answer_record(self.AT)
        self.binding.update(answer_sha256=reg.sha(answer), record_sha256=reg.sha(record))
        self.binding_path.write_text(json.dumps(self.binding), encoding="utf-8")
        with self.assertRaisesRegex(reg.RegistrationError, r"gaps=\[\]"):
            self.verify()

    def test_official_record_cannot_be_swapped(self) -> None:
        self.record.write_bytes(self.record.read_bytes() + b"edited conclusion\n")
        with self.assertRaisesRegex(reg.RegistrationError, "official dry-run record differs"):
            self.verify()

    def test_read_receipt_incomplete_byte_range_or_bad_hash_rejected(self) -> None:
        materials = {"a.md": "甲乙丙".encode("utf-8"), "b.md": b"1234"}
        a, b = materials.values()
        left = fragment("a.md", a, 0, 4)
        right = fragment("a.md", a, 6, 4)
        full_b = fragment("b.md", b, 0, 4)
        cases = {
            "missing file": tool_log(left, fragment("a.md", a, 3, 6)),
            "byte gap": tool_log(left, right, full_b),
            "bad hash": tool_log(fragment("a.md", b"123456789", 0, 9), full_b),
            "truncated text": tool_log(fragment("a.md", a, 0, 9).splitlines(keepends=True)[0], full_b),
            "forged path": tool_log(fragment("forged.md", a, 0, 9), full_b),
            "model commentary": b"user\n" + self.log.split(b"codex\n")[0] + b"codex\n" + left,
        }
        for case, log in cases.items():
            with self.subTest(case=case), self.assertRaisesRegex(reg.RegistrationError, "E_DRY_RUN_BINDING"):
                reg.checked_read_receipts(log, materials, code="E_DRY_RUN_BINDING")
        summary = reg.checked_read_receipts(
            tool_log(right, left, fragment("a.md", a, 3, 6), full_b), materials, code="E_DRY_RUN_BINDING",
        )
        self.assertEqual([row["bytes_covered"] for row in summary], [len(a), len(b)])

    def review_answer_object(self, prd):
        return {
            "request_hash": "a" * 64, "findings": [], "conclusion": "pass", "brief": "offline reviewer fixture",
            "rubric": clear_rubric(), "materials_read": list(self.materials),
            **{
                field: {
                    key: {"verdict": "clear", "reason": f"offline judgment for {key}", "evidence": ["AGENTS.md:1"]}
                    for key in keys
                }
                for field, keys in reg.review_keys(prd).items()
            },
        }

    def review_answer(self, prd, stdin=None):
        answer = self.review_answer_object(prd)
        if stdin is not None:
            answer["request_hash"] = request_hash(stdin)
        return carbon.json_bytes(answer)

    def write_review_prompt(self, dry_facts):
        from run_drw0065_review import build_prompt, read_supplements, supplement_prompt

        prd = reg.load_registered_prd(self.block)
        prompt = supplement_prompt(build_prompt(dry_facts, prd).decode("utf-8"), dry_facts,
                                   read_supplements(self.root))
        (self.root / reg.REVIEW_PROMPT).write_bytes(prompt)
        return prompt

    def review_fixture(self):
        from run_drw0065_review import assemble_report, attempt_document, read_supplements, replay_attempt, review_supplements

        prd = reg.load_registered_prd(self.block)
        dry_facts = self.verify()
        prompt = self.write_review_prompt(dry_facts)
        dry_supplements = read_supplements(self.root)
        parts = carbon.part_keys(prd)
        stdin = carbon.build_input(prompt, self.materials, review_supplements(self.materials, prd, dry_supplements),
                                  parts=parts)
        answer = self.review_answer(prd, stdin)
        (self.root / reg.REVIEW_ANSWER).write_bytes(answer)
        authors = reg.candidate_authors(self.root)
        report_obj, report = assemble_report(
            answer, self.raw, self.block, prd, self.materials, at=self.AT,
            reviewer_session=REVIEWER, sandbox=carbon.SANDBOX, authors=authors,
        )
        run = "a" * 32
        attempt_dir = self.root / reg.REVIEW_ATTEMPT_DIR / f"carbon-review-{run}"
        attempt_dir.mkdir()
        artifacts = carbon_fixture(self.root, stdin, answer, parts=parts, budget=reg.REVIEW_BUDGET_S, session=REVIEWER)
        artifacts["report.json"] = report
        for name, raw in artifacts.items():
            (attempt_dir / name).write_bytes(raw)
        proof = replay_attempt(artifacts, prompt, self.materials, prd, root=self.root, dry_supplements=dry_supplements)
        binding = reg.review_binding_document(
            self.raw, self.block, dry_facts, prompt, answer, report, coverage=report_obj["coverage"],
            authors=authors, reviewer_session=REVIEWER, sandbox=carbon.SANDBOX, started_at=self.AT,
            model_completed_at=self.AT, completed_at=self.AT, review_elapsed_ms=10,
            attempt=attempt_document(run, artifacts, self.sources, proof),
            author_logs=reg.author_log_manifest(self.root),
        )
        (self.root / reg.REVIEW_BINDING).write_text(json.dumps(binding), encoding="utf-8")
        return report, binding

    def verify_review(self, facts, report):
        with ExitStack() as seals:
            return reg.require_review_binding(
                self.root, self.raw, self.block, facts, report, prd_block=reg.load_registered_prd(self.block), seals=seals,
            )

    def test_stale_review_before_latest_dry_run_rejected(self) -> None:
        report, _ = self.review_fixture()
        later = "2026-12-06T10:00:01-05:00"
        answer, record = self.write_answer_record(later)
        newer = reg.dry_run_binding(
            self.raw, self.block, self.prompt, self.manifest, answer, record, at=later, read_summary=self.summary,
        )
        self.binding_path.write_text(json.dumps(newer), encoding="utf-8")
        facts = self.verify()
        self.write_review_prompt(facts)
        with self.assertRaisesRegex(reg.RegistrationError, "Carbon part request_hash chain"):
            self.verify_review(facts, report)

    def test_missing_or_tampered_review_binding_receipt_rejected(self) -> None:
        report, binding = self.review_fixture()
        path = self.root / reg.REVIEW_BINDING
        facts = self.verify()
        self.assertEqual(self.verify_review(facts, report)["sha256"], reg.sha(path.read_bytes()))
        self.assertEqual(binding["candidate_author_sessions"], dict(zip(reg.AUTHOR_LOGS, AUTHORS, strict=True)))
        self.assertEqual(binding["candidate_author_session"], AUTHORS[-1])
        self.assertEqual(binding["candidate_author_logs"], reg.author_log_manifest(self.root))
        without_latest_author = dict(binding["candidate_author_sessions"])
        del without_latest_author[reg.AUTHOR_LOGS[-1]]
        path.unlink()
        with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_BINDING"):
            self.verify_review(facts, report)
        for field, changed in (
            ("dry_run_md_sha256", "a" * 64), ("candidate_bytes_len", -1),
            ("review_answer_sha256", "a" * 64), ("review_prompt_sha256", "a" * 64),
            ("report_bytes_len", -1), ("completed_at", "2026-12-06T09:59:59-05:00"),
            ("candidate_author_session", REVIEWER), ("candidate_author_sessions", without_latest_author),
            ("reviewer_session", AUTHORS[-1]),
            ("reviewer_sandbox", "workspace-write"), ("review_budget_s", 3600), ("review_elapsed_ms", 5400001),
            ("schema", "codist/drw0065-review-binding@4"),
            ("attempt", {**binding["attempt"], "review_parts": binding["attempt"]["review_parts"][::-1]}),
        ):
            with self.subTest(field=field):
                path.write_text(json.dumps({**binding, field: changed}), encoding="utf-8")
                with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_BINDING"):
                    self.verify_review(facts, report)

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_registration_seals_author_chain_through_review_binding(self) -> None:
        report_raw, _ = self.review_fixture()
        prd = reg.load_registered_prd(self.block)
        report = self.root / reg.REVIEW_PATH
        report.parent.mkdir(exist_ok=True)
        report.write_bytes(report_raw)
        seal_path = Mock(wraps=reg.sealed_path)
        require_review_binding = reg.require_review_binding

        def check_binding(*args, **kwargs):
            for path in reg.AUTHOR_LOGS:
                with self.subTest(path=path):
                    log = self.root / path
                    seal_path.assert_any_call(log)
                    with self.assertRaises(PermissionError), log.open("r+b"):
                        pass
            require_review_binding(*args, **kwargs)
            raise reg.RegistrationError("E_FIXTURE_STOP", "review binding verified under the seals")

        with (
            patch.object(reg, "ROOT", self.root),
            patch.object(reg, "CANDIDATE", self.candidate),
            patch.object(reg, "REVIEW", report),
            patch.object(reg.LeaseStore, "verify"),
            patch.object(reg, "caller_from_env"),
            patch.object(reg, "actor_from_lease"),
            patch.object(reg, "load_registered_prd", return_value=prd),
            patch.object(reg, "sealed_path", seal_path),
            patch.object(reg, "require_review_binding", side_effect=check_binding),
        ):
            with self.assertRaisesRegex(reg.RegistrationError, "E_FIXTURE_STOP"):
                reg._run()

    def test_first_pin_registration_replays_original_answer_and_report(self):
        from run_drw0065_review import read_supplements, review_supplements

        report, binding = self.review_fixture()
        facts = self.verify()
        self.verify_review(facts, report)
        self.assertEqual(binding["schema"], "codist/drw0065-review-binding@5")
        self.assertEqual(binding["attempt"]["review_part_count"], 5)
        self.assertEqual(len(binding["attempt"]["files"]), 9)
        dry_supplements = read_supplements(self.root)
        prd = reg.load_registered_prd(self.block)
        supplements = review_supplements(self.materials, prd, dry_supplements)
        self.assertEqual(binding["attempt"]["supplemental_coverage"], reg.manifest_for(supplements))
        self.assertEqual(list(supplements.items())[:3], list(dry_supplements.items()))
        folder = self.root / reg.REVIEW_ATTEMPT_DIR / ("carbon-review-" + binding["attempt"]["run"])
        for name in carbon.ATTEMPT_FILES:
            location = folder / name
            original = location.read_bytes()
            with self.subTest(name=name):
                location.write_bytes(original + b"tampered")
                try:
                    with self.assertRaises(reg.RegistrationError):
                        self.verify_review(facts, report)
                finally:
                    location.write_bytes(original)
        prompt = (self.root / reg.REVIEW_PROMPT).read_bytes()
        # Reframe each replacement with its correct hash and a fresh part request hash chain.
        for path in supplements:
            with self.subTest(supplement=path):
                altered = {**supplements, path: supplements[path] + b" "}
                stdin_path = folder / "input.ndjson"
                original = stdin_path.read_bytes()
                stdin_path.write_bytes(carbon.build_input(prompt, self.materials, altered, parts=carbon.part_keys(prd)))
                try:
                    with self.assertRaisesRegex(reg.RegistrationError, "stdin supplement coverage differs"):
                        self.verify_review(facts, report)
                finally:
                    stdin_path.write_bytes(original)

    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_carbon_first_pin_official_check_and_failure_cleanup_hold_report_seal(self):
        import run_drw0065_review as runner

        prd = reg.load_registered_prd(self.block)
        arch = reg.load_registered_arch(self.block)
        report = self.root / reg.REVIEW_PATH
        binding = self.root / reg.REVIEW_BINDING
        self.write_review_prompt(self.verify())
        for name in runner.PIN_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"fixture pin")

        def model(stdin, attempt, *, root, budget_s, deadline_ns, code, parts):
            self.assertEqual(budget_s, 5400)
            self.assertGreater(deadline_ns, carbon.time.monotonic_ns())
            self.assertEqual(list(attempt.iterdir()), [])
            with self.assertRaises(PermissionError), (root / reg.CARBON_HOST).open("r+b"):
                pass
            data = carbon_fixture(root, stdin, self.review_answer(prd, stdin), parts=parts, budget=budget_s, session=REVIEWER)
            for name, raw in data.items():
                (attempt / name).write_bytes(raw)
            return data

        locked = checked = reject = False

        @contextmanager
        def lock():
            nonlocal locked
            self.assertFalse(locked)
            locked = True
            try:
                yield
            finally:
                locked = False

        run_official = runner.check_official_report

        def official():
            nonlocal checked
            self.assertFalse(locked or binding.exists())
            with self.assertRaises(PermissionError), report.open("r+b"):
                pass
            with self.assertRaises(PermissionError):
                report.unlink()
            if reject:
                raise OSError("fixture official rejection")
            run_official()
            checked = True

        atomic = reg.atomic_write

        def publish(path, raw):
            if path == binding:
                self.assertTrue(checked and locked)
                with self.assertRaises(PermissionError), report.open("r+b"):
                    pass
            atomic(path, raw)

        with (
            patch.object(runner, "reg", reg), patch.object(runner, "ROOT", self.root),
            patch.object(runner, "PROMPT", self.root / reg.REVIEW_PROMPT), patch.object(runner, "REPORT", report),
            patch.object(reg, "ROOT", self.root), patch.object(reg, "load_registered_prd", return_value=prd),
            patch.object(reg, "load_registered_arch", return_value=arch), patch.object(reg, "load_legalization"),
            patch.object(runner, "PreparedLedger") as ledger, patch.object(reg, "Ledger") as clean_ledger,
            patch.object(carbon, "run_model", side_effect=model), patch.object(reg, "atomic_write", side_effect=publish),
            patch.object(runner, "check_official_report", side_effect=official), redirect_stdout(StringIO()),
        ):
            ledger.return_value.prepare.return_value = []
            ledger.return_value.locked.side_effect = lock
            clean_ledger.return_value.locked.side_effect = lock
            self.assertEqual(runner._run(self.sources), 0)
            self.verify_review(self.verify(), report.read_bytes())
            for path in (binding, report, self.root / reg.REVIEW_ANSWER):
                path.unlink()
            reject = True
            with self.assertRaisesRegex(OSError, "fixture official rejection"):
                runner._run(self.sources)
            self.assertFalse(report.exists() or binding.exists() or (self.root / reg.REVIEW_ANSWER).exists())
            self.assertEqual(len(list(self.record.parent.glob("carbon-review-*/report.json"))), 2)

    def test_coverage_requires_every_item_unique_and_grounded(self) -> None:
        import run_drw0065_review as runner

        prd = reg.load_registered_prd(self.block)
        authors = reg.candidate_authors(self.root)
        answer = self.review_answer_object(prd)
        coverage = reg.checked_review_coverage(answer, prd, self.materials)
        self.assertEqual((len(coverage["req_refs"]), len(coverage["ac_refs"])), (214, 240))

        def assemble(raw):
            with patch.object(runner, "reg", reg):
                return runner.assemble_report(
                    raw, self.raw, self.block, prd, self.materials, at=self.AT,
                    reviewer_session=REVIEWER, sandbox=carbon.SANDBOX, authors=authors,
                )

        for field in ("requirements", "acceptance"):
            key = next(iter(answer[field]))
            for case, update in (
                ("missing", None),
                ("extra", {"extra": True}),
                ("verdict", {"verdict": "unknown"}),
                ("conflict", {"verdict": "conflict"}),
                ("reason", {"reason": " \n"}),
                ("evidence", {"evidence": []}),
                ("format", {"evidence": ["AGENTS.md"]}),
                ("out of range", {"evidence": ["AGENTS.md:2"]}),
                ("unapproved", {"evidence": ["other.md:1"]}),
            ):
                with self.subTest(field=field, case=case):
                    invalid = copy.deepcopy(answer)
                    if case == "missing":
                        invalid[field].pop(key)
                    elif case == "extra":
                        invalid[field].update(update)
                    else:
                        invalid[field][key].update(update)
                    with self.assertRaisesRegex(reg.RegistrationError, "E_REVIEW_COVERAGE"):
                        assemble(json.dumps(invalid).encode())
            raw = json.dumps(answer)
            duplicate = raw.replace(f'"{key}":', f'"{key}": null, "{key}":', 1)
            with self.assertRaisesRegex(reg.RegistrationError, "duplicate JSON key"):
                assemble(duplicate.encode())

    def test_author_and_reviewer_must_be_distinct_logged_sessions(self) -> None:
        authors = reg.candidate_authors(self.root)
        self.assertEqual(tuple(authors.values()), AUTHORS)
        self.assertEqual(reg.session_header(self.log), {"session id": REVIEWER, "sandbox": "read-only"})
        self.assertTrue(reg.independent_reviewer(REVIEWER, carbon.SANDBOX, authors)["independence_declared"])
        for path, session in authors.items():
            with self.subTest(path=path), self.assertRaisesRegex(reg.RegistrationError, "distinct from candidate authors"):
                reg.independent_reviewer(session, carbon.SANDBOX, authors)
        for session, sandbox in (("", "read-only"), (REVIEWER, "workspace-write")):
            with self.subTest(sandbox=sandbox), self.assertRaisesRegex(reg.RegistrationError, "distinct from candidate authors"):
                reg.independent_reviewer(session, sandbox, authors)
        with self.assertRaisesRegex(reg.RegistrationError, "exactly one session id"):
            reg.session_header(self.log.replace(f"session id: {REVIEWER}\n".encode(), b"") + session_log())
        report, _ = self.review_fixture()
        facts = self.verify()
        for index, (path, session) in enumerate(authors.items()):
            author_path = self.root / path
            original = author_path.read_bytes()
            for invalid, message in (
                (None, "author log unavailable"),
                (session_log("", "workspace-write"), "invalid Codex session id"),
                (session_log(session, "read-only"), "not a writing session"),
                (session_log(session, "workspace-write-imitation"), "not a writing session"),
                (session_log(AUTHORS[index - 1], "workspace-write"), "distinct"),
                (session_log(REVIEWER, "workspace-write"), "distinct from candidate authors"),
            ):
                with self.subTest(path=path, message=message):
                    if invalid is None:
                        author_path.unlink()
                    else:
                        author_path.write_bytes(invalid)
                    try:
                        with self.assertRaisesRegex(reg.RegistrationError, message):
                            self.verify_review(facts, report)
                    finally:
                        author_path.write_bytes(original)

    def test_runner_only_writes_sidecar_after_official_success(self) -> None:
        import run_drw0065_dry_run as runner

        self.binding_path.unlink()
        (self.root / reg.DRY_RUN_ANSWER).unlink()
        answer = json.dumps(self.answer).encode("utf-8")

        def fake_official(root, spec, *, at, runner):
            self.assertEqual(runner(spec, root).output, answer.decode("utf-8"))
            self.assertFalse(self.binding_path.exists())
            self.assertFalse((self.root / reg.DRY_RUN_ANSWER).exists())
            report = reg.dry_run._report(answer.decode("utf-8"), self.block)
            self.record.write_bytes(reg.dry_run._format_record(self.block, at, report).encode("utf-8"))
            return {"status": "dry_run", "record": self.record.relative_to(self.root).as_posix()}

        with (
            agy_scratch_dir(prefix="codist-drw0065-test-", dir=os.environ["TEMP"]) as temp_root,
            patch.dict(os.environ, {"TEMP": str(temp_root)}),
            patch.object(runner, "ROOT", self.root),
            patch.object(runner, "reg", reg),
            patch.object(runner.drawing, "parse_document_bytes", return_value=(self.block, [])),
            patch.object(runner, "run_model", return_value=(0, answer, self.log)),
            patch.object(reg, "checked_agy_read_receipts", return_value=self.summary),
            patch.object(runner.dry_run, "run", side_effect=fake_official),
            patch.object(runner, "Ledger") as ledger,
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()) as stderr,
        ):
            ledger.return_value.locked.return_value = nullcontext()
            ledger.return_value.verified_events.return_value = []
            self.assertEqual(runner._run(), 0)
            self.assertEqual(list(temp_root.iterdir()), [])
            self.assertNotIn("Preserved agy stream-json log", stderr.getvalue())
        self.assertEqual(self.verify()["materials"], self.manifest)

    def test_runner_preserves_failed_answers_without_publishing(self) -> None:
        import run_drw0065_dry_run as runner

        self.binding_path.unlink()
        answer_path = self.root / reg.DRY_RUN_ANSWER
        answer_path.unlink()
        previous_record = self.record.read_bytes()
        mismatches = [
            (kind, {**self.answer, "materials_read": paths}, f"{kind}=[{path!r}]")
            for kind, paths, path in self.material_answer_mismatches()
        ]
        mismatches.append(("metadata", {**self.answer, "criteria_map": []}, "criteria_map missing coverage for: T01"))

        def fake_official(root, spec, *, at, runner):
            result = runner(spec, root)
            if result.exit_code != 0:
                raise reg.dry_run.DryRunError("E_DRY_RUN_RUNNER_FAILED", "fixture rejected")
            reg.dry_run._report(result.output, self.block)
            self.fail("official report accepted the invalid answer")

        for kind, answer, detail in mismatches:
            with self.subTest(kind=kind):
                response = json.dumps(answer)
                stream = AgyDryRunTests().stream({}, response=response, root=self.root)
                with (
                    agy_scratch_dir(prefix="codist-drw0065-test-", dir=os.environ["TEMP"]) as temp_root,
                    patch.dict(os.environ, {"TEMP": str(temp_root)}),
                    patch.object(runner, "ROOT", self.root),
                    patch.object(runner, "reg", reg),
                    patch.object(runner, "run_model", return_value=(0, response.encode("utf-8"), stream)),
                    patch.object(reg, "checked_agy_read_receipts", return_value=self.summary) as receipts,
                    patch.object(runner.dry_run, "run", side_effect=fake_official),
                    redirect_stderr(StringIO()) as stderr,
                ):
                    with self.assertRaises(reg.dry_run.DryRunError) as error:
                        runner._run()
                    self.assertEqual(self.record.read_bytes(), previous_record)
                    self.assertFalse(answer_path.exists())
                    self.assertFalse(self.binding_path.exists())
                    preserved = assert_preserved_stream(self, stderr, temp_root, stream)
                    self.assertEqual(list(temp_root.iterdir()), [preserved])
                if kind == "metadata":
                    receipts.assert_called_once()
                    self.assertIn(detail, error.exception.detail)
                else:
                    receipts.assert_not_called()
                    self.assertIn(detail, stderr.getvalue())

    def test_model_outputs_and_attempt_logs_use_explicit_os_temp(self) -> None:
        import run_drw0065_dry_run as dry_runner

        os_temp = Path(os.environ["TEMP"]).resolve()
        paths = []
        stream = AgyDryRunTests().stream({}, response="answer")

        def fake_process(argv, **kwargs):
            out, err = kwargs["stdout_path"], kwargs["stderr_path"]
            paths.extend((out, err))
            self.assertTrue(out.is_relative_to(os_temp))
            self.assertTrue(err.is_relative_to(os_temp))
            self.assertFalse(out.is_relative_to(ROOT))
            self.assertEqual(argv[0], "agy")
            self.assertIn("gemini-4-neon-high", argv)
            self.assertIn("plan", argv)
            self.assertIn("--sandbox", argv)
            self.assertNotIn("--effort", argv)
            out.write_bytes(stream)
            err.write_bytes(b"")
            Path(argv[argv.index("--log-file") + 1]).write_bytes(
                b"enabling terminal sandbox for this session\napplying agent mode plan\n"
            )
            return 0

        with (
            patch.object(dry_runner, "run_agy_process", side_effect=fake_process),
            patch.object(dry_runner.tempfile, "TemporaryDirectory", side_effect=agy_scratch_dir),
        ):
            self.assertEqual(dry_runner.run_model(SimpleNamespace(prompt_path=reg.DRY_RUN_PROMPT), self.root),
                             (0, b"answer", stream))
        self.assertEqual(len(set(paths)), 2)
        self.assertTrue(all(not path.exists() for path in paths))

    def test_runner_preserves_truncated_receipts_without_publishing(self) -> None:
        import run_drw0065_dry_run as runner

        self.binding_path.unlink()
        (self.root / reg.DRY_RUN_ANSWER).unlink()
        previous_record = self.record.read_bytes()
        answer = json.dumps(self.answer)
        stream = AgyDryRunTests().stream({"AGENTS.md": self.materials["AGENTS.md"]}, response=answer, root=self.root)
        truncated = stream.replace(b"approved material\\n", b"approved mat")
        self.assertNotEqual(truncated, stream)

        def fake_official(root, spec, *, at, runner):
            self.assertEqual(runner(spec, root).exit_code, 2)
            raise reg.dry_run.DryRunError("E_DRY_RUN", "fixture rejected")

        with (
            agy_scratch_dir(prefix="codist-drw0065-test-", dir=os.environ["TEMP"]) as temp_root,
            patch.dict(os.environ, {"TEMP": str(temp_root)}),
            patch.object(runner, "ROOT", self.root),
            patch.object(runner, "reg", reg),
            patch.object(runner, "run_model", return_value=(0, answer.encode(), truncated)),
            patch.object(runner.dry_run, "run", side_effect=fake_official),
            redirect_stderr(StringIO()) as stderr,
        ):
            with self.assertRaisesRegex(reg.dry_run.DryRunError, "fixture rejected"):
                runner._run()
            self.assertIn("missing or truncated tool output", stderr.getvalue())
            assert_preserved_stream(self, stderr, temp_root, truncated)
        self.assertEqual(self.record.read_bytes(), previous_record)
        self.assertFalse(self.binding_path.exists())
        self.assertFalse((self.root / reg.DRY_RUN_ANSWER).exists())


@unittest.skipUnless(os.name == "nt", "Windows reviewer host")
class ClaimsDrawingTests(unittest.TestCase):
    def test_early_cli_exits_keep_legacy_stdout_for_both_formats(self) -> None:
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        missing = scratch.path / "missing.json"
        invalid = scratch.path / "invalid.json"
        invalid.write_text("{", encoding="utf-8")
        for path, expected in (
            (missing, f"E_CLAIM_SHAPE: {missing} 不存在；先跑 codist.claims init --write"),
            (invalid, "E_CLAIM_SHAPE: claims.json 不可用："),
        ):
            outputs = []
            for flags in ([], ["--json"]):
                with self.subTest(path=path.name, flags=flags):
                    call = subprocess.run(
                        [sys.executable, "-B", "-X", "utf8", "-m", "codist.claims", "check",
                         "--claims", str(path), "--project", str(scratch.path), *flags],
                        cwd=ROOT, capture_output=True, encoding="utf-8", timeout=30, check=False,
                    )
                    self.assertEqual(call.returncode, 2)
                    self.assertTrue(call.stdout.startswith(expected), call)
                    self.assertEqual(len(call.stdout.splitlines()), 1)
                    outputs.append(call.stdout)
            self.assertEqual(outputs[0], outputs[1])

    def test_candidate_binds_early_exits_and_narrow_assertions_to_existing_commands(self) -> None:
        block, findings = reg.drawing.parse_document_bytes((ROOT / reg.CANDIDATE_PATH).read_bytes())
        self.assertEqual(findings, [])
        prd = reg.load_registered_prd(block)
        criterion = next(item for item in prd["acceptance"] if item["ac_id"] == "AC-238")
        task, = block["tasks"]
        steps = {row["run"]["id"]: row for row in task["steps"]}
        for key in ("C-06", "C-10", "C-17"):
            with self.subTest(step=key):
                expect = steps[key]["expect"]
                for fact in ("缺失 claims 文件", "不可解析 claims 文件", "退出 2", "stderr 首行",
                             "init --project", "有效备份恢复", "--json", "stdout"):
                    self.assertIn(fact, expect)
                self.assertIn(key, task["done_when"]["evidence"])
        for key, case in zip(("C-04", "C-05", "C-06", "C-07", "C-10"), criterion["verify"]["cases"], strict=True):
            self.assertEqual(steps[key]["run"]["cmd"], case["cmd"])
            self.assertEqual(steps[key]["run"]["expect_exit"], case["expect_exit"])
        checks = {row["id"]: row for row in task["expected"]}
        for key, command, subject in (("X-07", "C-16", "W-01"), ("X-08", "C-17", "W-02")):
            self.assertEqual(checks[key]["run"], command)
            self.assertTrue(checks[key]["assert"].startswith(subject))
            self.assertNotIn("整模块", checks[key]["assert"])
        self.assertEqual(checks["X-09"]["run"], "C-15")
        self.assertIn("整模块", checks["X-09"]["assert"])


class AgyDryRunTests(unittest.TestCase):
    CONVERSATION = "f4e8092c-cacc-488d-b491-bf42f8090bae"

    def stream(
        self, materials: dict[str, bytes], *, response: str = '{"gaps": []}', root: Path = ROOT,
        printed: dict[str, bytes] | None = None,
    ) -> bytes:
        printed = printed or {}
        events = [{
            "event": "init", "conversation_id": self.CONVERSATION,
            "init": {"model": "gemini-4-neon-high", "cwd": str(root), "permission_mode": "always-proceed",
                     "expanded_commands": [{"name": "plan", "type": "system"}]},
        }]
        for path, raw in materials.items():
            receipt, _, body = read_fragment(path, BytesIO(raw), 0, max(4, len(raw))).partition(b"\n")
            fragment = (receipt + b"\n" + printed.get(path, body)).decode("utf-8")
            events.append({"event": "step_update", "step_update": {
                "conversation_id": self.CONVERSATION, "state": "DONE", "step_type": "tool", "tool_name": "run_command",
                "tool_info": {"name": "run_command",
                              "parameters": {"CommandLine": f"python -B -X utf8 .tmp/read_drw0065_material.py --batch {path}"},
                              "output": "Command exited with code 0.\n\nCommand output:\n" + fragment},
            }})
        events.append({"event": "result", "result": {
            "conversation_id": self.CONVERSATION, "status": "SUCCESS", "response": response,
        }})
        return ("\n".join(json.dumps(event, ensure_ascii=False, sort_keys=True) for event in events) + "\n").encode("utf-8")

    def test_agy_stream_requires_real_successful_tool_receipts(self) -> None:
        materials = {"a.md": b"hello\n", "b.md": "中文\n".encode("utf-8")}
        log = self.stream(materials)
        self.assertEqual(reg.checked_agy_result(log, root=ROOT)["conversation_id"], self.CONVERSATION)
        self.assertEqual(reg.checked_agy_read_receipts(log, materials, root=ROOT), [
            {"path": "a.md", "bytes_covered": 6, "segments": 1},
            {"path": "b.md", "bytes_covered": 7, "segments": 1},
        ])

        events = [json.loads(line) for line in log.decode("utf-8").splitlines()]
        tool = events[1]["step_update"]["tool_info"]
        receipt = tool["output"].split("\n\nCommand output:\n", 1)[1].splitlines()[0]
        events = [events[0], {"event": "step_update", "step_update": {
            "conversation_id": self.CONVERSATION, "state": "DONE", "step_type": "agent_response", "text_delta": receipt,
        }}, events[-1]]
        text_only = ("\n".join(json.dumps(event, ensure_ascii=False) for event in events) + "\n").encode("utf-8")
        with self.assertRaisesRegex(reg.RegistrationError, "no read receipt"):
            reg.checked_agy_read_receipts(text_only, {"a.md": materials["a.md"]}, root=ROOT)

        truncated = log.replace(b"hello\\n", b"hell")
        self.assertNotEqual(truncated, log)
        with self.assertRaisesRegex(reg.RegistrationError, "missing or truncated tool output"):
            reg.checked_agy_read_receipts(truncated, materials, root=ROOT)

        failed = log.replace(b"Command exited with code 0.", b"Command exited with code 1.", 1)
        with self.assertRaisesRegex(reg.RegistrationError, "did not succeed"):
            reg.checked_agy_read_receipts(failed, materials, root=ROOT)

    def test_agy_stream_compares_terminal_visible_body(self) -> None:
        raw = b"fort\x07 high\x0b\x0c\x7f\tend\r\nnext\rline\n"
        printed = b"fort high\x00\tend\nnext\rline\n"
        materials = {"a.md": raw}
        log = self.stream(materials, printed={"a.md": printed})
        self.assertEqual(reg.checked_agy_read_receipts(log, materials, root=ROOT), [
            {"path": "a.md", "bytes_covered": len(raw), "segments": 1},
        ])

    def test_agy_stream_compares_ansi_visible_body(self) -> None:
        for name, (raw, printed) in {
            "two-byte ESC f": (b"\x1bffort high\n", b"fort high\n"),
            "CSI colors on both sides": (b"\x1b[31mred\x1b[0m\n", b"\x1b[32mred\x1b[0m\n"),
            "filtered CSI colors": (b"\x1b[31mred\x1b[0m\n", b"red\n"),
            "OSC terminated by BEL": (b"title\x1b]0;window\x07\n", b"title\n"),
            "OSC terminated by ST": (b"title\x1b]0;window\x1b\\\n", b"title\n"),
            "DCS, PM and APC": (
                b"a\x1bPpayload\x1b\\b\x1b^payload\x1b\\c\x1b_payload\x1b\\d\n",
                b"abcd\n",
            ),
            "ESC with intermediate byte": (b"a\x1b(Bb\n", b"ab\n"),
            "incomplete OSC retains visible bytes and line break": (
                b"\x1b]0;window\ntext\x1b\\\n", b"]0;window\ntext\n",
            ),
        }.items():
            with self.subTest(name=name):
                materials = {"a.md": raw}
                log = self.stream(materials, printed={"a.md": printed})
                self.assertEqual(reg.checked_agy_read_receipts(log, materials, root=ROOT), [
                    {"path": "a.md", "bytes_covered": len(raw), "segments": 1},
                ])

    def test_agy_stream_requires_hash_of_raw_bytes(self) -> None:
        raw = b"\x1bffort high\n"
        printed = b"fort high\n"
        materials = {"a.md": raw}
        log = self.stream(materials, printed={"a.md": printed})
        for digest in ("0" * 64, reg.sha(printed)):
            with self.subTest(digest=digest), self.assertRaisesRegex(reg.RegistrationError, "invalid byte range or hash"):
                tampered = log.replace(reg.sha(raw).encode("ascii"), digest.encode("ascii"), 1)
                reg.checked_agy_read_receipts(tampered, materials, root=ROOT)

    def test_agy_stream_rejects_visible_body_changes_after_filtering(self) -> None:
        materials = {"a.md": b"\x1bffort\x07 high\tend\nnext\rline\n"}
        visible = b"fort high\tend\nnext\rline\n"
        for name, printed in {
            "missing visible character": visible[1:],
            "extra visible character": b"x" + visible,
            "missing tab": visible.replace(b"\t", b""),
            "missing CR": visible.replace(b"\r", b""),
            "missing LF": visible.replace(b"\n", b"", 1),
            "extra line": visible + b"extra\n",
        }.items():
            with self.subTest(name=name), self.assertRaisesRegex(reg.RegistrationError, "tool output"):
                reg.checked_agy_read_receipts(self.stream(materials, printed={"a.md": printed}), materials, root=ROOT)

    def test_agy_stream_rejects_wrong_route_identity_and_terminal_state(self) -> None:
        materials = {"a.md": b"hello\n"}
        original = self.stream(materials)
        for field, value, message in (
            ("model", "gpt-6.2-sol", "approved gemini-4-neon-high"),
            ("cwd", str(ROOT / ".tmp"), "cwd differs"),
            ("permission_mode", "default", "approved gemini-4-neon-high"),
            ("expanded_commands", [], "plan mode"),
        ):
            with self.subTest(field=field):
                events = [json.loads(line) for line in original.decode("utf-8").splitlines()]
                events[0]["init"][field] = value
                raw = ("\n".join(json.dumps(event) for event in events) + "\n").encode("utf-8")
                with self.assertRaisesRegex(reg.RegistrationError, message):
                    reg.checked_agy_result(raw, root=ROOT)
        events = [json.loads(line) for line in original.decode("utf-8").splitlines()]
        events[-1]["result"]["status"] = "FAILURE"
        raw = ("\n".join(json.dumps(event) for event in events) + "\n").encode("utf-8")
        with self.assertRaisesRegex(reg.RegistrationError, "terminal result"):
            reg.checked_agy_result(raw, root=ROOT)
        duplicate = original.replace(b'"event": "init"', b'"event": "init", "event": "init"', 1)
        with self.assertRaisesRegex(reg.RegistrationError, "duplicate JSON key"):
            reg.checked_agy_result(duplicate, root=ROOT)

    def test_agy_adapter_uses_plan_sandbox_and_terminal_response(self) -> None:
        import run_drw0065_dry_run as runner

        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        workspace = scratch.path
        prompt_path = workspace / runner.reg.DRY_RUN_PROMPT
        prompt_path.parent.mkdir(parents=True)
        prompt_path.write_bytes(b"prompt\n")
        active = runner.dispatch.DispatchSpec(
            dispatch_id="D-dry-DRW-0065", kind="worker", target=runner.reg.DRAWING_ID,
            runner=runner.dispatch.Runner(channel="agy", vendor="google", model=runner.MODEL, readonly=True),
            timeout_s=runner.BUDGET_S, prompt_path=runner.reg.DRY_RUN_PROMPT, prompt_sha256=runner.reg.sha(b"prompt\n"),
            worker_type="code", artifact_kind="drawing", stage="drawing",
            drawing_id=runner.reg.DRAWING_ID, drawing_revision=runner.reg.REVISION,
        )
        observed = {}

        def execute(argv, **kwargs):
            observed["argv"] = argv
            observed["env"] = kwargs["env"]
            kwargs["stdout_path"].write_bytes(self.stream({"a.md": b"hello\n"}))
            kwargs["stderr_path"].write_bytes(b"")
            Path(argv[argv.index("--log-file") + 1]).write_bytes(
                b"enabling terminal sandbox for this session\napplying agent mode plan\n"
            )
            return 0

        with (
            agy_scratch_dir(prefix="codist-drw0065-test-", dir=os.environ["TEMP"]) as temp_root,
            patch.dict(os.environ, {"TEMP": str(temp_root)}),
            patch.object(runner.tempfile, "TemporaryDirectory", side_effect=agy_scratch_dir),
            patch.object(runner, "run_agy_process", side_effect=execute),
            redirect_stderr(StringIO()) as stderr,
        ):
            code, answer, log = runner.run_model(active, workspace)
            self.assertEqual(list(temp_root.iterdir()), [])
            self.assertEqual(stderr.getvalue(), "")
        self.assertEqual(code, 0)
        self.assertEqual(answer, b'{"gaps": []}')
        self.assertIn(b'"status": "SUCCESS"', log)
        argv = observed["argv"]
        self.assertEqual(argv[0], "agy")
        self.assertIn("stream-json", argv)
        self.assertIn(runner.MODEL, argv)
        self.assertIn("plan", argv)
        self.assertIn("--sandbox", argv)
        self.assertIn("--dangerously-skip-permissions", argv)
        self.assertNotIn("--effort", argv)
        self.assertEqual(observed["env"]["ALL_PROXY"], "socks5h://127.0.0.1:10808")

    def test_agy_adapter_preserves_unique_raw_logs_for_terminal_and_cli_failures(self) -> None:
        import run_drw0065_dry_run as runner

        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        prompt_path = scratch.path / reg.DRY_RUN_PROMPT
        prompt_path.parent.mkdir(parents=True)
        prompt_path.write_bytes(b"prompt\n")
        active = SimpleNamespace(prompt_path=reg.DRY_RUN_PROMPT)
        success = self.stream({"a.md": "中文\n".encode()})
        failure = success.replace(b'"status": "SUCCESS"', b'"status": "FAILURE"')
        markers = b"enabling terminal sandbox for this session\napplying agent mode plan\n"

        def execute(argv, **kwargs):
            kwargs["stdout_path"].write_bytes(raw)
            kwargs["stderr_path"].write_bytes(b"process diagnostics\n")
            Path(argv[argv.index("--log-file") + 1]).write_bytes(cli_log)
            return exit_code

        with (
            agy_scratch_dir(prefix="codist-drw0065-test-", dir=os.environ["TEMP"]) as temp_root,
            patch.dict(os.environ, {"TEMP": str(temp_root)}),
            patch.object(runner, "reg", reg),
            patch.object(runner.tempfile, "TemporaryDirectory", side_effect=agy_scratch_dir),
            patch.object(runner, "run_agy_process", side_effect=execute),
        ):
            preserved = set()
            for raw, cli_log, exit_code, error in (
                (failure, markers, 0, "terminal result"),
                (success, b"enabling terminal sandbox for this session\n", 0, "required mode"),
                (failure, markers, 17, None),
            ):
                with self.subTest(exit_code=exit_code, error=error), redirect_stderr(StringIO()) as stderr:
                    if error is None:
                        self.assertEqual(runner.run_model(active, scratch.path), (exit_code, b"", raw))
                    else:
                        with self.assertRaisesRegex(reg.RegistrationError, error):
                            runner.run_model(active, scratch.path)
                    preserved.add(assert_preserved_stream(self, stderr, temp_root, raw))
            self.assertEqual(len(preserved), 3)
            self.assertEqual(set(temp_root.iterdir()), preserved)

    def test_material_helper_caps_single_segment_at_8192_raw_bytes(self) -> None:
        path = "dispatch/M10/operator-authorizations.md"
        command = [sys.executable, "-B", "-X", "utf8", ".tmp/read_drw0065_material.py", "--path", path, "--limit"]
        reject = subprocess.run([*command, "8193"], cwd=ROOT, capture_output=True, check=False)
        self.assertEqual(reject.returncode, 2)
        self.assertFalse(reject.stdout)
        self.assertIn(b"--limit 8192", reject.stderr)
        accepted = subprocess.run([*command, "8192"], cwd=ROOT, capture_output=True, check=False)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(accepted.stdout, fragment(path, (ROOT / path).read_bytes(), 0, 8192))

    @unittest.skipUnless(os.name == "nt", "Windows Job Object semantics")
    def test_agy_process_timeout_terminates_tree_with_bounded_cleanup(self) -> None:
        import run_drw0065_dry_run as runner

        child = Mock(returncode=None)
        child.wait.side_effect = [subprocess.TimeoutExpired("agy", runner.BUDGET_S), 0]
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        with (
            patch.object(runner, "reg", reg),
            patch.object(runner, "_ReviewJob") as job,
            patch.object(runner.subprocess, "Popen", return_value=child),
            patch.object(runner.time, "monotonic_ns", return_value=0),
        ):
            with self.assertRaisesRegex(reg.RegistrationError, "exceeded 3600s"):
                runner.run_agy_process(["agy"], env={}, deadline_ns=1, stdout_path=scratch.path / "out", stderr_path=scratch.path / "err")
            job.return_value.attach.assert_called_once_with(child)
            job.return_value.resume.assert_called_once_with(child)
            job.return_value.terminate.assert_called_once_with()
            job.return_value.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
