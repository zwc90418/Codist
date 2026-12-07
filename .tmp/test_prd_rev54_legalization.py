"""Offline regressions for the exact PRD rev54 legalization and F-02."""

from __future__ import annotations

import copy
import json
import os
import sys
import unittest
from contextlib import ExitStack, contextmanager, nullcontext, redirect_stdout
from io import BytesIO, StringIO
from datetime import datetime
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

import append_prd_rev54_legalization_override as op
import build_drw0065_dry_run_prompt as dry_prompt
import read_prd_rev54_material as reader
import register_drw0065 as reg
import run_prd_rev54_baseline_legalization as host
from codist.ledger_store import Ledger
from read_drw0065_material import fragment
from test_drw0065_registration_review import AUTHORS, REVIEWER, Scratch, session_log
from test_agy_review_evidence import fixture, answer_bytes
import run_agy_review_evidence as carbon

REGISTERED = {"type": "prd.registered", "object": op.OBJECT, "seq": 1, "hash": "1" * 64}
OVERRIDE = {
    "type": "operator.override", "object": op.OBJECT, "payload": op.PAYLOAD,
    "actor": {"role": "supervisor"}, "seq": 2, "hash": "2" * 64,
    "at": "2026-12-06T19:36:01-05:00",
}
AT = "2026-12-06T19:43:00-05:00"


def authorization() -> bytes:
    return f"## Authorization\n> {op.QUOTE}\n- `{op.CAPABILITY_REF}`\n".encode("utf-8")


class OverrideTests(unittest.TestCase):
    def test_authorization_reference_and_quote_are_in_the_same_entry(self):
        op.check_authorization(authorization())
        with self.assertRaisesRegex(ValueError, "authorization section"):
            op.check_authorization(f"## A\n{op.QUOTE}\n## B\n{op.CAPABILITY_REF}\n".encode())

    def test_idempotent_lock_and_expected_head(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        root = scratch.path
        auth = root / op.AUTHORIZATION_PATH
        auth.parent.mkdir(parents=True)
        auth.write_bytes(authorization())
        @contextmanager
        def lock():
            nonlocal locked
            locked = True
            try:
                yield
            finally:
                locked = False

        def events_under_lock():
            self.assertTrue(locked)
            return history.copy()

        def append_under_lock(kind, actor, obj, payload, **kwargs):
            self.assertTrue(locked)
            self.assertEqual((kind, actor["role"], obj, payload),
                             ("operator.override", "supervisor", op.OBJECT, op.PAYLOAD))
            self.assertEqual(kwargs, {"locked": True, "expected_head": REGISTERED["hash"]})
            history.append(OVERRIDE)
            return OVERRIDE

        locked = False
        history = [REGISTERED]
        ledger = Mock()
        ledger.locked.side_effect = lock
        ledger.verified_events.side_effect = events_under_lock
        ledger.append.side_effect = append_under_lock
        with patch.object(op, "Ledger", return_value=ledger), patch.object(op, "check_registered_prd"):
            self.assertEqual(op.append_override(root), OVERRIDE)
            self.assertEqual(op.append_override(root), OVERRIDE)
        self.assertEqual(ledger.append.call_count, 1)

    def test_current_registration_and_original_prd_bytes(self):
        root = reg.ROOT
        events = Ledger(root).verified_events()
        materials = {path: (root / path).read_bytes() for path in (
            op.PRD_PATH, op.SNAPSHOT_PATH, op.FORMAL_DELTA_PATH,
        )}
        baseline = op.check_registered_prd(root, events, materials=materials)
        self.assertEqual(tuple(map(len, reg.review_keys(baseline["machine"]).values())), (214, 240))
        materials[op.PRD_PATH] = b"Changed prose\n" + materials[op.PRD_PATH]
        with self.assertRaisesRegex(ValueError, "original registered"):
            op.check_registered_prd(root, events, materials=materials)

    def test_exact_override_and_consumption_in_lock(self):
        bad = {**OVERRIDE, "payload": {**op.PAYLOAD, "scope": {**op.SCOPE, "revision": 53}}}
        with self.assertRaisesRegex(reg.RegistrationError, "conflicting"):
            reg.legalization_override([REGISTERED, bad], require_unused_override=op.require_unused_override)
        with self.assertRaisesRegex(reg.RegistrationError, "duplicate"):
            reg.legalization_override([REGISTERED, OVERRIDE, OVERRIDE], require_unused_override=op.require_unused_override)
        used = {"type": "drawing.validated", "seq": 3, "payload": {"drawing_id": "DRW-0065", "revision": 1}}
        self.assertEqual(reg.legalization_override([REGISTERED, OVERRIDE, used], recovery=used, require_unused_override=op.require_unused_override), OVERRIDE)
        sign = Mock(return_value=b"signed")

        def under_lock(path, *, sign):
            self.assertEqual(sign(b"candidate", {}, None, [REGISTERED, OVERRIDE]), b"signed")
            with self.assertRaisesRegex(reg.RegistrationError, "already consumed"):
                sign(b"candidate", {}, None, [REGISTERED, OVERRIDE, used])
            with self.assertRaisesRegex(reg.RegistrationError, "missing"):
                sign(b"candidate", {}, None, [REGISTERED])

        with patch.object(reg.drawing, "check_file", side_effect=under_lock):
            reg.register_with_legalization(OVERRIDE, Path("candidate"), sign=sign, require_unused_override=op.require_unused_override)
        sign.assert_called_once()


class ReceiptTests(unittest.TestCase):
    def test_prd_helper_output_and_raw_limit(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        path = reader.MATERIAL_PATHS[0]
        source = scratch.path / path
        source.parent.mkdir(parents=True)
        raw = b"x" * 8189 + "中文\r\nsecond line\n".encode()
        source.write_bytes(raw)
        pieces = [reader.read_material(scratch.path, [path], batch=False, offset=offset)
                  for offset in (0, 8192)]
        self.assertTrue(all(piece.startswith(reader.PREFIX) for piece in pieces))
        receipts = [json.loads(piece.partition(b"\n")[0].removeprefix(reader.PREFIX)) for piece in pieces]
        self.assertEqual([(row["start"], row["end"]) for row in receipts], [(0, 8192), (8192, len(raw))])
        self.assertEqual([row["sha256"] for row in receipts], [reg.sha(raw[:8192]), reg.sha(raw[8192:])])
        for names, batch, limit in ((["../bad"], True, 8192), ([path], True, 8192), ([path], False, 8193)):
            with self.subTest(names=names, batch=batch), self.assertRaises(ValueError):
                reader.read_material(scratch.path, names, batch=batch, limit=limit)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = json.loads((reg.ROOT / op.SNAPSHOT_PATH).read_bytes())
        self.materials = {path: (reg.ROOT / path).read_bytes()
                          for path in (op.PRD_PATH, host.COVERAGE_PATH, host.CLAIMS_PATH)}
        self.materials[op.AUTHORIZATION_PATH] = authorization()
        self.authors = dict(zip(reg.AUTHOR_LOGS, AUTHORS, strict=True))
        lines = self.materials[op.PRD_PATH].decode("utf-8").split("\n")
        judgments = {}
        for group, field, definition in (("requirements", "req_id", "statement"), ("acceptance", "ac_id", "criterion")):
            judgments[group] = {}
            for item in self.snapshot["machine"][group]:
                key = item[field]
                index = next(i for i, line in enumerate(lines, 1) if line.strip() == f'"{field}": "{key}",')
                prefix = f'"{definition}": '
                stop = next(i for i in range(index + 1, len(lines) + 1) if lines[i - 1].strip().startswith(prefix))
                self.assertEqual(json.loads(lines[stop - 1].strip().removeprefix(prefix).removesuffix(",")),
                                 item[definition])
                judgments[group][key] = {
                    "verdict": "clear", "reason": item[definition],
                    "evidence": [f"{op.PRD_PATH}:{index}-{stop}"],
                }
        self.answer = {
            "request_hash": "a" * 64, "findings": [], "conclusion": "pass", "brief": "Fixture baseline", "materials_read": list(self.materials),
            "rubric": {"questions": {q.id: {"verdict": "clear", "evidence": ["REQ-01"]} for q in host.QUESTIONS}},
            **judgments,
        }

    def assemble(self, answer=None, reviewer=REVIEWER, sandbox=carbon.SANDBOX):
        return host.assemble_report(host.json_bytes(self.answer if answer is None else answer), self.snapshot,
                                    self.materials, at=AT, session=reviewer, sandbox=sandbox, authors=self.authors)

    def test_report_full_coverage_and_no_findings_at_any_level(self):
        report, _ = self.assemble()
        self.assertEqual((report["type"], report["mode"], report["stage"]), ("prd", "baseline", "已完工"))
        self.assertEqual(report["input"]["artifact"]["sha256"], reg.sha(self.materials[op.PRD_PATH]))
        self.assertEqual((len(report["coverage"]["req_refs"]), len(report["coverage"]["ac_refs"])), (214, 240))
        finding = {"id": "F-01", "severity": "P2", "code": "E_TEST", "path": "/test", "message": "Actual finding",
                   "evidence": ["REQ-01"]}
        with self.assertRaisesRegex(ValueError, "zero findings"):
            self.assemble({**self.answer, "findings": [finding]})
        fail, _ = self.assemble({**self.answer, "findings": [finding], "conclusion": "fail"})
        self.assertEqual(fail["findings"], [finding])
        self.assertEqual(fail["conclusion"], "fail")

    def test_baseline_replay_requires_generated_line_views(self):
        machine = self.snapshot["machine"]
        prompt = host.build_prompt(self.materials, machine)
        parts = carbon.part_keys(machine)
        stdin = carbon.build_input(prompt, self.materials, parts=parts)
        artifacts = fixture(reg.ROOT, stdin, answer_bytes(stdin, self.answer), parts=parts, session=REVIEWER)
        with self.assertRaisesRegex(ValueError, "stdin supplement coverage differs"):
            host.replay_attempt(artifacts, self.snapshot, self.materials, at=AT,
                                authors=self.authors, root=reg.ROOT)

    def test_missing_question_missing_item_bad_evidence_and_nondistinct_reviewer_rejected(self):
        def missing_question(answer):
            answer["rubric"]["questions"].pop("prd-baseline#1")

        def missing_ac(answer):
            answer["acceptance"].pop("AC-240")

        def conflict(answer):
            answer["requirements"]["REQ-01"]["verdict"] = "conflict"

        def blank_reason(answer):
            answer["requirements"]["REQ-01"]["reason"] = " \t"

        for mutation in (missing_question, missing_ac, conflict, blank_reason):
            mutated = copy.deepcopy(self.answer)
            mutation(mutated)
            with self.subTest(mutation=mutation), self.assertRaises((ValueError, reg.RegistrationError)):
                self.assemble(mutated)
        for reviewer, sandbox in ((AUTHORS[-1], "read-only"), (REVIEWER, "workspace-write")):
            with self.assertRaisesRegex(reg.RegistrationError, "distinct"):
                self.assemble(reviewer=reviewer, sandbox=sandbox)

    def test_uniform_placeholder_is_still_rejected(self):
        blank = next(index for index, line in enumerate(self.materials[op.PRD_PATH].splitlines(), 1) if not line.strip())
        answer = copy.deepcopy(self.answer)
        for group in ("requirements", "acceptance"):
            for row in answer[group].values():
                row.update(reason="Confirmed independently.", evidence=[f"{op.PRD_PATH}:{blank}"])
        with self.assertRaisesRegex(ValueError, "placeholder"):
            self.assemble(answer)

    def test_mechanical_prd_citations_are_normalized_without_changing_verdicts(self):
        lines = self.materials[op.PRD_PATH].splitlines()
        reference = next(i for i, line in enumerate(lines, 1) if line.strip() == b'"AC-01",')
        for group, key in (("requirements", "REQ-01"), ("acceptance", "AC-01")):
            exact = self.answer[group][key]["evidence"][0]
            first, last = exact.rsplit(":", 1)[1].split("-")
            neighbor = self.answer[group][key[:-1] + "2"]["evidence"][0].rsplit("-", 1)[1]
            for interval in (first, last, f"{first}-{neighbor}", *([str(reference)] if group == "acceptance" else [])):
                answer = copy.deepcopy(self.answer)
                answer[group][key]["evidence"] = [f"{op.PRD_PATH}:{interval}"]
                normalized = copy.deepcopy(answer)
                changed = host.normalize_definition_evidence(normalized, self.materials, self.snapshot["machine"])
                with self.subTest(key=key, interval=interval):
                    self.assertIn(key, changed)
                    self.assertEqual(normalized[group][key]["evidence"], [exact])
                    self.assertEqual(normalized[group][key]["verdict"], "clear")
                    self.assemble(answer)

    def test_id_and_number_substitution_does_not_make_reasons_independent(self):
        for groups in (("requirements", "acceptance"), ("acceptance",)):
            answer = copy.deepcopy(self.answer)
            for group in groups:
                for index, (key, row) in enumerate(answer[group].items(), 1):
                    row["reason"] = f"Reviewed {key} in section {index}."
            with self.subTest(groups=groups), self.assertRaisesRegex(ValueError, "placeholder"):
                self.assemble(answer)

    def test_definition_text_and_markers_must_match_the_registered_snapshot(self):
        original = self.materials[op.PRD_PATH]
        start = b'      "req_id": "REQ-01",\r\n' if b"\r\n" in original else b'      "req_id": "REQ-01",\n'
        for changed, error in (
            (original.replace(b'"req_id": "REQ-01"', b'"req_id": "REQ-00"', 1), "registered snapshot"),
            (original.replace(b'"statement": "', b'"statement": "changed ', 1), "registered snapshot"),
            (original.replace(start, start + start, 1), "duplicate JSON key"),
        ):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.assertNotEqual(changed, original)
                self.materials[op.PRD_PATH] = changed
                self.assemble()

    def test_six_questions_use_real_snapshot_requirements_and_discussion_anchors(self):
        questions = self.answer["rubric"]["questions"]
        row = questions["prd-baseline#1"]
        real = "codist/2026-12-06-remediation-v3#03"
        row["evidence"] = ["REQ-01", real]
        self.assemble()
        for fake in ("REQ-999", "codist/2026-12-06-remediation-v3#999"):
            row["evidence"] = ["REQ-01", real, fake]
            with self.subTest(fake=fake), self.assertRaisesRegex(ValueError, "unknown registered REQ or discussion"):
                self.assemble()

    def test_published_attempt_and_implementation_are_replayed(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        root = scratch.path
        for path, raw in self.materials.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        report, report_raw = self.assemble()
        run = "a" * 32
        attempt = root / host.RESULT_DIR / f"prd-rev54-legalization-{run}"
        attempt.mkdir(parents=True)
        prompt = host.build_prompt(self.materials, self.snapshot["machine"])
        supplements = carbon.line_views(self.materials, op.PRD_PATH, self.snapshot["machine"])
        parts = carbon.part_keys(self.snapshot["machine"])
        stdin = carbon.build_input(prompt, self.materials, supplements, parts=parts)
        answer = answer_bytes(stdin, self.answer)
        sources = reg.legalization_sources(reg.ROOT)
        artifacts = fixture(root, stdin, answer, parts=parts, session=REVIEWER)
        artifacts["report.json"] = report_raw
        proof = carbon.replay(artifacts, prompt, self.materials, root=root, budget_s=host.BUDGET_S,
                              supplements=supplements, parts=parts, rubric_ids=[q.id for q in host.QUESTIONS])
        for path, session in self.authors.items():
            log = root / path
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_bytes(session_log(session, "workspace-write"))
        author_logs = reg.author_log_manifest(root)

        def publish(files):
            for name, raw in files.items():
                (attempt / name).write_bytes(raw)
            binding = host.binding_document(run, OVERRIDE, report, artifacts=files, sources=sources,
                                            proof=proof, author_logs=author_logs)
            (root / host.BINDING_PATH).write_bytes(host.json_bytes(binding))
            return binding

        binding = publish(artifacts)
        self.assertEqual(binding["schema"], "codist/prd-rev54-legalization-binding@5")
        self.assertEqual(binding["review_part_count"], 5)
        self.assertEqual(len(binding["attempt_files"]), 9)
        self.assertEqual({row["path"] for row in binding["attempt_files"]}, set(host.ATTEMPT_FILES))
        self.assertEqual(binding["implementation"], reg.manifest_for(sources))
        self.assertEqual(binding["supplemental_coverage"], reg.manifest_for(supplements))
        (root / host.REPORT_PATH).parent.mkdir()
        (root / host.REPORT_PATH).write_bytes(report_raw)
        events = [REGISTERED, OVERRIDE]

        def validate(*, expected=reg.sha(report_raw), expected_binding=None, source_bytes=sources):
            if expected_binding is None:
                expected_binding = reg.sha((root / host.BINDING_PATH).read_bytes())
            with ExitStack() as seals:
                return host.validate_published(root, events, OVERRIDE, expected, expected_binding,
                                               seals=seals, sources=source_bytes)

        with (
            patch.object(reader, "MATERIAL_PATHS", tuple(self.materials)),
            patch.object(op, "check_registered_prd", return_value=self.snapshot),
            patch.object(reg, "ROOT", root),
            patch.object(reg, "sealed_path", wraps=reg.sealed_path) as seal,
            patch.object(reg, "candidate_authors", return_value=self.authors),
            patch.object(host.clock, "utc_now", return_value=datetime.fromisoformat(AT)),
        ):
            self.assertEqual(validate()["report_sha256"], reg.sha(report_raw))
            for name in host.ATTEMPT_FILES:
                seal.assert_any_call(attempt / name)
            with self.assertRaisesRegex(reg.RegistrationError, "approved DRW-0065 material"):
                validate(expected="0" * 64)
            approved_binding = reg.sha((root / host.BINDING_PATH).read_bytes())
            (root / host.BINDING_PATH).write_bytes(host.json_bytes({**binding, "run": "b" * 32}))
            with self.assertRaisesRegex(reg.RegistrationError, "binding differs from the approved"):
                validate(expected_binding=approved_binding)
            publish(artifacts)
            with self.assertRaisesRegex(reg.RegistrationError, "does not prove"):
                validate(source_bytes={**sources, reg.LEGALIZATION_SOURCES[0]: b"changed"})
            for name, changed, error in (
                ("answer.json", host.json_bytes({**self.answer, "brief": "Different answer"}), "original stream"),
                ("stream.jsonl", artifacts["stream.jsonl"] + b"invalid", "Expecting value"),
                ("input.ndjson", artifacts["input.ndjson"].replace(b'{"event":', b'{ "event":', 1), "noncanonical"),
                ("terminal.jsonl", artifacts["terminal.jsonl"] + b"extra", "original stream"),
                (carbon.REVIEW_PARTS_FILE, artifacts[carbon.REVIEW_PARTS_FILE] + b"extra", "part originals"),
                ("report.json", report_raw + b"extra", "does not prove"),
            ):
                with self.subTest(name=name, error=error):
                    publish({**artifacts, name: changed})
                    with self.assertRaisesRegex(reg.RegistrationError, error):
                        validate()
            publish(artifacts)
            for path in supplements:
                with self.subTest(supplement=path):
                    replacement = {**supplements, path: supplements[path] + b" "}
                    altered_stdin = carbon.build_input(prompt, self.materials, replacement, parts=parts)
                    altered_answer = answer_bytes(altered_stdin, self.answer)
                    altered = fixture(root, altered_stdin, altered_answer, parts=parts, session=REVIEWER)
                    publish({**altered, "report.json": report_raw})
                    with self.assertRaisesRegex(reg.RegistrationError, "stdin supplement coverage differs"):
                        validate()
            publish(artifacts)
            (attempt / "stderr.log").write_bytes(b"changed diagnostics")
            with self.assertRaisesRegex(reg.RegistrationError, "does not prove"):
                validate()

    def test_registration_loads_checked_source_and_not_cached_live_modules(self):
        sources = reg.legalization_sources(reg.ROOT)
        self.assertEqual(set(sources), {
            ".tmp/register_drw0065.py", ".tmp/append_prd_rev54_legalization_override.py",
            ".tmp/read_prd_rev54_material.py", ".tmp/run_prd_rev54_baseline_legalization.py",
            ".tmp/test_prd_rev54_legalization.py", ".tmp/read_drw0065_material.py",
            reg.CARBON_HOST,
        })
        approved = {path: reg.sha(raw) for path, raw in sources.items()}
        self.assertEqual(reg.legalization_sources(reg.ROOT, approved), sources)
        wrong = {**approved, reg.LEGALIZATION_SOURCES[0]: "0" * 64}
        with self.assertRaisesRegex(reg.RegistrationError, "differs from approved"):
            reg.legalization_sources(reg.ROOT, wrong)
        cached = {name: ModuleType(name) for name in (
            "run_agy_review_evidence", "run_drw0065_review_session", "run_drw0065_bootstrap_with_snapshot",
        )}
        with (
            patch.dict(sys.modules, cached),
            patch.object(op, "require_unused_override", side_effect=AssertionError("live override import used")),
        ):
            loaded = reg.load_legalization(reg.ROOT, sources)
            self.assertIsNot(loaded, host)
            self.assertIsNot(loaded.reader, reader)
            self.assertEqual(loaded.override.require_unused_override([REGISTERED, OVERRIDE]), OVERRIDE)
            self.assertIsNot(loaded.carbon, cached["run_agy_review_evidence"])
            self.assertIs(loaded.carbon.replay.__globals__["reg"], reg)

        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        for path, raw in sources.items():
            target = scratch.path / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        for path in reg.LEGALIZATION_SOURCES:
            with self.subTest(path=path):
                target = scratch.path / path
                target.write_bytes(b'raise AssertionError("replacement was executed")\n')
                try:
                    with self.assertRaisesRegex(reg.RegistrationError, "differs from approved"):
                        reg.legalization_sources(scratch.path, approved)
                finally:
                    target.write_bytes(sources[path])


class ReviewProcessTests(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows sharing semantics")
    def test_complete_runtime_seals_and_failed_attempt_has_no_binding(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        root = scratch.path
        sources = reg.legalization_sources(reg.ROOT)
        materials = {op.AUTHORIZATION_PATH: authorization(), op.PRD_PATH: (reg.ROOT / op.PRD_PATH).read_bytes()}
        machine = json.loads((reg.ROOT / op.SNAPSHOT_PATH).read_bytes())["machine"]
        authors = {path: session_log(session, "workspace-write")
                   for path, session in zip(reg.AUTHOR_LOGS, AUTHORS, strict=True)}
        for path, raw in (sources | materials | authors).items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        (root / host.REPORT_PATH).parent.mkdir()

        def require_runtime_sealed():
            for path in sources:
                with self.subTest(path=path), self.assertRaises(PermissionError), (root / path).open("r+b"):
                    pass

        def load(root_arg, source_bytes):
            self.assertEqual((root_arg, source_bytes), (root, sources))
            require_runtime_sealed()
            return host

        def model(stdin, attempt, *, root, budget_s, deadline_ns, code, parts, rubric_ids=None):
            require_runtime_sealed()
            self.assertEqual(budget_s, host.BUDGET_S)
            self.assertEqual(rubric_ids, [q.id for q in host.QUESTIONS])
            self.assertGreater(deadline_ns, carbon.time.monotonic_ns())
            self.assertEqual(
                carbon.check_input(stdin, carbon.input_messages(stdin), b"fixture prompt\n", materials,
                                   carbon.line_views(materials, op.PRD_PATH, machine), parts=parts)[1],
                reg.manifest_for(carbon.line_views(materials, op.PRD_PATH, machine)),
            )
            self.assertEqual(list(attempt.iterdir()), [])
            return {}

        with (
            patch.object(reg, "ROOT", root),
            patch.object(host, "ROOT", root),
            patch.object(reader, "MATERIAL_PATHS", tuple(materials)),
            patch.object(host, "Ledger") as ledger,
            patch.object(op, "check_registered_prd", return_value={"machine": machine}),
            patch.object(reg, "load_legalization", side_effect=load),
            patch.object(host, "build_prompt", return_value=b"fixture prompt\n"),
            patch.object(carbon, "run_model", side_effect=model) as run_model,
            patch.object(host, "replay_attempt", return_value=({"conclusion": "fail"}, b"fixture report\n", {})),
            redirect_stdout(StringIO()),
        ):
            ledger.return_value.verified_events.return_value = [REGISTERED, OVERRIDE]
            ledger.return_value.locked.return_value = nullcontext()
            self.assertEqual(host._start(), 2)
        run_model.assert_called_once()
        self.assertFalse((root / host.REPORT_PATH).exists())
        self.assertEqual(len(list((root / host.RESULT_DIR).glob("prd-rev54-legalization-*/report.json"))), 1)
        self.assertFalse((root / host.BINDING_PATH).exists())
        self.assertEqual(list((root / host.RESULT_DIR).glob("prd-rev54-legalization-*/binding.json")), [])


class DryRunTests(unittest.TestCase):
    def test_first_pin_has_distinct_materials_including_legalization_binding(self):
        sources = set(reg.FIRST_PIN_SOURCES)
        self.assertFalse({"scripts/review.py", ".tmp/run_drw0065_review_session.py"} & set(reg.MATERIAL_PATHS))
        binding = "dispatch/M10/REMEDIATION-V3/prd-rev54-legalization-binding.json"
        materials = {path: b"fixture approved bytes\n" for path in reg.MATERIAL_PATHS}
        self.assertEqual(len(reg.MATERIAL_PATHS), len(materials))
        self.assertTrue(sources | {binding} <= materials.keys())
        manifest = reg.manifest_for(materials)
        answer = {"materials_read": list(materials)}
        self.assertEqual(reg.checked_path_answer(host.json_bytes(answer), manifest, code=host.ERROR), answer)
        answer["materials_read"].remove(binding)
        with self.assertRaisesRegex(reg.RegistrationError, "prd-rev54-legalization-binding.json"):
            reg.checked_path_answer(host.json_bytes(answer), manifest, code=host.ERROR)
        self.assertEqual(len(host.approved_bytes(reg.ROOT)), 58)

    def test_example_and_acceptance_derive_only_from_candidate_machine(self):
        raw = (reg.ROOT / reg.CANDIDATE_PATH).read_bytes()
        block, findings = reg.drawing.parse_document_bytes(raw)
        self.assertEqual(findings, [])
        block["tasks"][0]["title"] = "Changed fixture title"
        self.assertEqual(reg.MATERIAL_PATHS.count(reg.LEGALIZATION_REPORT_PATH), 1)
        self.assertEqual(len(set(reg.MATERIAL_PATHS)), len(reg.MATERIAL_PATHS))
        manifest = reg.manifest_for({reg.CANDIDATE_PATH: raw})
        prompt = dry_prompt.build_prompt(block, manifest)
        text = prompt.decode().split("不要 Markdown 围栏：\n", 1)[1]
        answer = json.JSONDecoder().raw_decode(text.lstrip())[0]
        expected = reg.dry_run._report('{"gaps":[]}', block)
        self.assertEqual(answer, {**expected, "materials_read": [reg.CANDIDATE_PATH]})
        self.assertIn("禁止写入 T01 边界或判据", prompt.decode())
        answer["criteria_map"][0]["expected"].append("bootstrap 重试")
        original_record = reg.dry_run._format_record(block, AT, answer).encode()
        with self.assertRaisesRegex(reg.RegistrationError, "criteria_map differs"):
            reg.dry_run_binding(raw, block, prompt, manifest, host.json_bytes(answer), original_record,
                                at=AT, read_summary=[])


if __name__ == "__main__":
    unittest.main()
