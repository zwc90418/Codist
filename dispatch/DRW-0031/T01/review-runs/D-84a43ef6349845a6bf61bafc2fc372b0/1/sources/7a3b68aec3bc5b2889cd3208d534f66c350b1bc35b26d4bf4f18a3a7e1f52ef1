"""Offline unit and integration tests for review_schema release-basis aggregation."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review_inputs, review_lenses, review_report, review_schema
from codist.canonical import prd_hash
from codist.ledger_store import Ledger
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_review_channel import SEED_AT, _TempFixture, _call


class CoverageFromLensesTest(unittest.TestCase):
    def test_aggregates_only_three_lenses_req_ac_and_ignores_untrusted_sections_and_anchors(self) -> None:
        verdict = {
            "answer": {
                "lenses": {
                    "biz": {
                        "coverage": [
                            {"req": "REQ-171", "ac": "AC-197/c2", "anchor": "forged/a#01", "task": "DRW-9999/T99"},
                            {"req": "REQ-170", "ac": "AC-196/c1", "anchors": ["forged/a#02"]},
                            {"req": "REQ-170", "ac": "AC-196/c1"},
                        ],
                    },
                    "break": {
                        "coverage": [
                            {"req": "REQ-170", "ac": "AC-196/c3"},
                            {"req_refs": ["REQ-172"], "ac_refs": ["AC-198"]},
                        ],
                    },
                    "arch": {"evidence": "checked"},
                    "rogue": {"coverage": [{"req": "REQ-999", "ac": "AC-999"}]},
                },
            },
        }
        cov = review_schema.coverage_from_lenses(verdict, task_id="DRW-0027/T01", anchors=())
        self.assertEqual(cov, {
            "anchors": [],
            "req_refs": ["REQ-170", "REQ-171", "REQ-172"],
            "ac_refs": ["AC-196/c1", "AC-196/c3", "AC-197/c2", "AC-198"],
            "tasks": ["DRW-0027/T01"],
        })

    def test_includes_verified_anchors_and_keeps_task_when_lens_coverage_empty(self) -> None:
        lenses = {"biz": {"coverage": []}, "break": {}, "arch": {}}
        cov = review_schema.coverage_from_lenses(
            lenses,
            task_id="DRW-0027/T01",
            anchors=("codist/2026-11-24-m8c-convergence#02", "codist/2026-11-24-m8c-convergence#01"),
        )
        self.assertEqual(cov, {
            "anchors": [
                "codist/2026-11-24-m8c-convergence#01",
                "codist/2026-11-24-m8c-convergence#02",
            ],
            "req_refs": [],
            "ac_refs": [],
            "tasks": ["DRW-0027/T01"],
        })


class IndependenceFromProofTest(unittest.TestCase):
    proof = {"provider": "custom", "model": "gpt-6.2-astra", "group_index": 0, "read_only": "declared"}

    def test_true_when_declared_or_argv_reviewer_and_distinct_worker(self) -> None:
        for ro in ("declared", "argv"):
            with self.subTest(read_only=ro):
                ok, note = review_schema.independence_from_proof(
                    {**self.proof, "read_only": ro},
                    {"vendor": "google", "model": "gemini-4-neon-high"},
                    role="reviewer",
                )
                self.assertTrue(ok, note)
                self.assertIn("独立性已声明", note)
                self.assertIn(f"read_only={ro}", note)

    def test_false_when_same_provider_and_model_case_insensitive(self) -> None:
        ok, note = review_schema.independence_from_proof(
            self.proof, {"provider": "CUSTOM", "model": "GPT-6.2-ASTRA"}, role="reviewer",
        )
        self.assertFalse(ok)
        self.assertIn("与 worker 通道相同", note)

    def test_false_when_missing_any_condition_and_explains_each(self) -> None:
        ok, note = review_schema.independence_from_proof(self.proof, None, role="reviewer")
        self.assertFalse(ok)
        self.assertIn("缺 worker 通道事实", note)

        ok, note = review_schema.independence_from_proof(
            {**self.proof, "read_only": "write"}, {"provider": "google", "model": "gemini-4-neon-high"}, role="reviewer",
        )
        self.assertFalse(ok)
        self.assertIn("通道未证明只读", note)

        ok, note = review_schema.independence_from_proof(
            self.proof, {"provider": "google", "model": "gemini-4-neon-high"}, role="worker",
        )
        self.assertFalse(ok)
        self.assertIn("角色非 reviewer", note)

    def test_worker_channel_uses_started_actual_runner_and_never_borrows_by_task(self) -> None:
        events = [
            {
                "type": "dispatch.requested",
                "payload": {
                    "dispatch_id": "D-switched", "kind": "worker", "target": "DRW-0027/T01",
                    "runner": {"channel": "agy", "vendor": "google", "model": "gemini-4-neon-high"},
                },
            },
            {
                "type": "dispatch.started",
                "payload": {
                    "dispatch_id": "D-switched",
                    "runner": {"channel": "codex", "vendor": "custom", "model": "gpt-6.2-astra", "run_id": "run-abc"},
                },
            },
            {
                "type": "dispatch.requested",
                "payload": {
                    "dispatch_id": "D-no-start", "kind": "worker", "target": "DRW-0027/T01",
                    "runner": {"channel": "agy", "vendor": "google", "model": "gemini-4-neon-high"},
                },
            },
            {
                "type": "dispatch.requested",
                "payload": {
                    "dispatch_id": "D-no-runner", "kind": "worker", "target": "DRW-0027/T01",
                    "runner": {"channel": "agy", "vendor": "google", "model": "gemini-4-neon-high"},
                },
            },
            {"type": "dispatch.started", "payload": {"dispatch_id": "D-no-runner"}},
        ]
        # Probe switched requested(google) -> started(custom/gpt-6.2-astra): MUST use started runner!
        switched = review_schema.worker_channel_from_context(events, dispatch_id="D-switched", task_id="DRW-0027/T01")
        self.assertEqual(switched["model"], "gpt-6.2-astra")
        ok, note = review_schema.independence_from_proof(self.proof, switched)
        self.assertFalse(ok)
        self.assertIn("与 worker 通道相同", note)

        # Missing dispatch.started or missing started.runner must fail closed (None).
        self.assertIsNone(review_schema.worker_channel_from_context(events, dispatch_id="D-no-start", task_id="DRW-0027/T01"))
        self.assertIsNone(review_schema.worker_channel_from_context(events, dispatch_id="D-no-runner", task_id="DRW-0027/T01"))
        # Unknown dispatch_id without run_id in code_facts must NOT borrow another dispatch by task name.
        self.assertIsNone(review_schema.worker_channel_from_context(events, dispatch_id="D-unknown", task_id="DRW-0027/T01"))
        # Probe dispatch_id WITH unique run_id in code_facts binds 1-to-1 to started runner.
        bound = review_schema.worker_channel_from_context(
            events,
            {"arch_check": {"output": "run/workers/run-abc/arch.out"}, "tests": {"gates": [{"output": "run/workers/run-abc/g1.out"}]}},
            dispatch_id="RELEASE-PROBE",
            task_id="DRW-0027/T01",
        )
        self.assertEqual(bound["model"], "gpt-6.2-astra")
        # Ambiguous multiple run_ids in code_facts must fail closed.
        self.assertIsNone(review_schema.worker_channel_from_context(
            events,
            {"arch_check": {"output": "run/workers/run-abc/arch.out"}, "tests": {"gates": [{"output": "run/workers/run-other/g1.out"}]}},
            dispatch_id="RELEASE-PROBE",
            task_id="DRW-0027/T01",
        ))
        # Missing kind on dispatch.requested must NOT be treated as proven worker.
        no_kind = [
            {"type": "dispatch.requested", "payload": {"dispatch_id": "D-nk", "target": "DRW-0027/T01"}},
            {"type": "dispatch.started", "payload": {"dispatch_id": "D-nk", "runner": {"vendor": "google", "model": "m1", "run_id": "run-nk"}}},
        ]
        self.assertIsNone(review_schema.worker_channel_from_context(no_kind, dispatch_id="D-nk", task_id="DRW-0027/T01"))
        self.assertIsNone(review_schema.worker_channel_from_context(
            no_kind, {"arch_check": {"output": "run/workers/run-nk/a.out"}}, dispatch_id="RELEASE-PROBE", task_id="DRW-0027/T01",
        ))
        # Explicit dispatch_id present ONLY in started must NOT fall through to probe branch!
        started_only = events + [
            {"type": "dispatch.started", "payload": {"dispatch_id": "D-started-only", "runner": {"vendor": "google", "model": "m1"}}},
        ]
        self.assertIsNone(review_schema.worker_channel_from_context(
            started_only, {"arch_check": {"output": "run/workers/run-abc/a.out"}}, dispatch_id="D-started-only", task_id="DRW-0027/T01",
        ))
        # Explicit dispatch_id with missing runner.run_id while code_facts names run-abc must fail closed!
        missing_run_id = [
            {"type": "dispatch.requested", "payload": {"dispatch_id": "D-mrid", "kind": "worker", "target": "DRW-0027/T01"}},
            {"type": "dispatch.started", "payload": {"dispatch_id": "D-mrid", "runner": {"vendor": "google", "model": "m1"}}},
        ]
        self.assertIsNone(review_schema.worker_channel_from_context(
            missing_run_id, {"arch_check": {"output": "run/workers/run-abc/a.out"}}, dispatch_id="D-mrid", task_id="DRW-0027/T01",
        ))


class RunBriefAndTraceAnchorsTest(unittest.TestCase):
    def test_conclusion_from_findings_blocks_open_p0_p1_p2_and_allows_p3_or_closed(self) -> None:
        self.assertEqual(review_schema.conclusion_from_findings([]), "pass-with-notes")
        self.assertEqual(review_schema.conclusion_from_findings([{"severity": "P3"}]), "pass-with-notes")
        for status in ("cleared", "closed", "resolved", "fixed"):
            self.assertEqual(review_schema.conclusion_from_findings([{"severity": "P1", "status": status}]), "pass-with-notes")
        for sev in ("P0", "P1"):
            self.assertEqual(review_schema.conclusion_from_findings([{"severity": sev}]), "fail")
        self.assertEqual(review_schema.conclusion_from_findings([{"severity": "P2"}]), "pass-with-notes")

    def test_run_brief_preserves_missing_reasons_even_under_long_coverage_lists(self) -> None:
        cov = {
            "anchors": ["codist/a#01"],
            "req_refs": [f"REQ-LONG-IDENTIFIER-{i:04d}-" + "X" * 60 for i in range(1, 20)],
            "ac_refs": [f"AC-LONG-IDENTIFIER-{i:04d}-" + "Y" * 60 for i in range(1, 20)],
            "tasks": ["DRW-0027/T01"],
        }
        ok, note = review_schema.independence_from_proof({"provider": "a", "model": "b", "read_only": "none"}, None, role="worker")
        self.assertFalse(ok)
        brief = review_schema.run_brief(
            "code", "baseline", "已完工", has_lenses=True, coverage=cov,
            independent=ok, independence_note=note, at="2026-11-26T13:42:30+08:00",
        )
        self.assertLessEqual(len(brief), review_schema.MAX_BRIEF_CHARS)
        self.assertIn("角色非 reviewer", brief)
        self.assertIn("通道未证明只读", brief)
        self.assertIn("缺 worker 通道事实", brief)
        self.assertIn("暂不作为放行依据", brief)

    def test_trace_anchors_verifies_drawing_prd_pin_hash_types_and_reparse_boundary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            machine = {
                "prd_id": "PRD-0001", "revision": 2,
                "requirements": [
                    {"req_id": "REQ-170", "source_refs": ["codist/doc#02", "codist/doc#01"]},
                    {"req_id": "REQ-999", "source_refs": ["codist/other#01"]},
                ],
            }
            valid_hash = prd_hash(machine)
            prd_json = root / "prd" / "PRD-0001.rev2.json"
            prd_json.write_text(
                json.dumps({"prd_id": "PRD-0001", "revision": 2, "prd_hash": valid_hash, "machine": machine}),
                encoding="utf-8",
            )
            drawing = {"prd": {"id": "PRD-0001", "rev": 2, "hash": valid_hash}}
            traces = {"prd": {"id": "PRD-0001", "rev": 2, "hash": valid_hash}, "req_refs": ["REQ-170"], "anchors": ["unverified/a#01"]}
            self.assertEqual(review_inputs.trace_anchors(root, traces, drawing), ("codist/doc#01", "codist/doc#02"))
            # With valid PRD fixture present: mixed req_refs types, explicit traces.prd=None, float rev=2.0, missing drawing, or pin conflict all return ().
            self.assertEqual(review_inputs.trace_anchors(root, {"req_refs": ["REQ-170", 1]}, drawing), ())
            self.assertEqual(review_inputs.trace_anchors(root, {"prd": None, "req_refs": ["REQ-170"]}, drawing), ())
            self.assertEqual(review_inputs.trace_anchors(root, {"prd": {"id": "PRD-0001", "rev": 2.0, "hash": valid_hash}, "req_refs": ["REQ-170"]}, drawing), ())
            self.assertEqual(review_inputs.trace_anchors(root, traces, None), ())
            other_drawing = {"prd": {"id": "PRD-0001", "rev": 1, "hash": "f" * 64}}
            self.assertEqual(review_inputs.trace_anchors(root, traces, other_drawing), ())

            # Tampered machine source_refs with stale self-reported prd_hash -> recomputed hash rejects!
            tampered = deepcopy(machine)
            tampered["requirements"][0]["source_refs"] = ["forged/x#99"]
            prd_json.write_text(
                json.dumps({"prd_id": "PRD-0001", "revision": 2, "prd_hash": valid_hash, "machine": tampered}),
                encoding="utf-8",
            )
            self.assertEqual(review_inputs.trace_anchors(root, traces, drawing), ())

            # Markdown fallback also verifies recomputed prd_hash AND requires valid integer drawing rev.
            prd_json.unlink()
            prd_md = root / "prd" / "PRD-0001.md"
            prd_md.write_text(f"```codist-prd\n{json.dumps(machine)}\n```\n", encoding="utf-8")
            self.assertEqual(review_inputs.trace_anchors(root, traces, drawing), ("codist/doc#01", "codist/doc#02"))
            self.assertEqual(review_inputs.trace_anchors(root, {"req_refs": ["REQ-170"]}, {"prd": {"id": "PRD-0001", "hash": valid_hash}}), ())
            self.assertEqual(review_inputs.trace_anchors(root, {"req_refs": ["REQ-170"]}, {"prd": {"id": "PRD-0001", "rev": 2.0, "hash": valid_hash}}), ())
            prd_md.write_text(f"```codist-prd\n{json.dumps(tampered)}\n```\n", encoding="utf-8")
            self.assertEqual(review_inputs.trace_anchors(root, traces, drawing), ())

            # Malformed structures (requirements: 1, bare string source_refs, mixed req_id types) return ().
            for bad_machine in (
                {"prd_id": "PRD-0001", "revision": 2, "requirements": 1},
                {"prd_id": "PRD-0001", "revision": 2, "requirements": [{"req_id": "REQ-170", "source_refs": "codist/a#01"}]},
                {"prd_id": "PRD-0001", "revision": 2, "requirements": [{"req_id": 123}, {"req_id": "REQ-170", "source_refs": ["codist/a#01"]}]},
            ):
                bad_hash = prd_hash(bad_machine)
                bad_drawing = {"prd": {"id": "PRD-0001", "rev": 2, "hash": bad_hash}}
                prd_json.write_text(json.dumps({"prd_id": "PRD-0001", "revision": 2, "prd_hash": bad_hash, "machine": bad_machine}), encoding="utf-8")
                self.assertEqual(review_inputs.trace_anchors(root, {"req_refs": ["REQ-170"]}, bad_drawing), ())

            # Ancestor reparse point (junction on prd/) rejected cleanly.
            prd_json.write_text(json.dumps({"prd_id": "PRD-0001", "revision": 2, "prd_hash": valid_hash, "machine": machine}), encoding="utf-8")
            with patch.object(review_inputs, "_is_reparse_link", side_effect=lambda p: p.name == "prd"):
                self.assertEqual(review_inputs.trace_anchors(root, traces, drawing), ())


class CodeReviewReleaseBasisIntegrationTest(_TempFixture):
    task = "DRW-9901/T01"
    diff = "--- a/example.py\n+++ b/example.py\n@@ -1,2 +1,2 @@\n-value = 0\n+value = 1\n stable = 2\n"

    def setUp(self) -> None:
        super().setUp()
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(Path(temporary) / "codist-home")}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def _setup_root(self, *, worker_provider: str, worker_model: str, include_prd: bool = True, run_id: str = "run-001") -> Path:
        root = self.copy_fixture("reuse-config")
        confirm_discipline(root)
        configure_readonly(root)
        (root / "example.py").write_bytes(b"value = 1\nstable = 2\n")
        (root / "task.diff").write_bytes(self.diff.encode())
        bundle = code_bundle.build_bundle(
            root, *self.task.split("/"), ("example.py",), ("example.py",),
            {
                "diff_path": "task.diff",
                "arch_check": {"exit": 0, "output": f"run/workers/{run_id}/arch-check.out"},
                "tests": {"exit": 0, "gates": [{"id": "C-01", "output": f"run/workers/{run_id}/gate-C-01.out"}]},
            },
            SEED_AT,
        )
        bundle_path = root / code_bundle.task_path(self.task)
        bundle_path.parent.mkdir(parents=True)
        bundle_path.write_bytes(bundle.to_bytes())
        prd_machine = {
            "prd_id": "PRD-0001", "revision": 1,
            "requirements": [{"req_id": "REQ-12", "source_refs": ["codist/demo#01"]}],
        }
        digest = prd_hash(prd_machine)
        (root / "drawings").mkdir(exist_ok=True)
        (root / "drawings" / "DRW-9901.md").write_text(
            "```codist-drawing\n"
            + json.dumps({
                "prd": {"id": "PRD-0001", "rev": 1, "hash": digest},
                "tasks": [{"task_id": "T01", "traces": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]}}],
            })
            + "\n```\n",
            encoding="utf-8",
        )
        if include_prd:
            (root / "prd").mkdir(exist_ok=True)
            (root / "prd" / "PRD-0001.rev1.json").write_text(
                json.dumps({"prd_id": "PRD-0001", "revision": 1, "prd_hash": digest, "machine": prd_machine}),
                encoding="utf-8",
            )
        ledger = Ledger(root)
        runner = {"channel": "fake", "vendor": worker_provider, "model": worker_model, "run_id": run_id}
        ledger.append(
            "dispatch.requested", {"role": "supervisor", "id": "fixture"}, {"kind": "dispatch", "id": "D-release-basis"},
            {
                "dispatch_id": "D-release-basis", "kind": "worker", "target": self.task,
                "runner": runner, "timeout_s": 60, "prompt": {"path": "p.md", "sha256": "c" * 64}, "fingerprint": "d" * 64,
            },
            at=SEED_AT,
        )
        ledger.append(
            "dispatch.started", {"role": "supervisor", "id": "fixture"}, {"kind": "dispatch", "id": "D-release-basis"},
            {"dispatch_id": "D-release-basis", "prompt_sha256": "c" * 64, "runner": runner},
            at=SEED_AT,
        )
        return root

    def test_code_run_produces_release_bearing_report_and_guards_signoff_copies(self) -> None:
        root = self._setup_root(worker_provider="google", worker_model="gemini-4-neon-high", include_prd=True)
        with patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer())):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(root), "--json",
                "--dispatch-id", "D-release-basis", "--self-review-round", "1", "--at", SEED_AT,
                "--report", "reviews/RV-release.json",
            ])
        self.assertEqual(code, 0, (output, error))
        doc = json.loads((root / "reviews" / "RV-release.json").read_bytes())
        self.assertEqual(doc["coverage"], {
            "anchors": ["codist/demo#01"],
            "req_refs": ["REQ-12"],
            "ac_refs": ["AC-18"],
            "tasks": ["DRW-9901/T01"],
        })
        self.assertTrue(doc["reviewer"]["independence_declared"])
        self.assertEqual(review_schema.check_release_basis(doc), [])
        self.assertIn("可作为放行依据", doc["brief"])
        check_code, check_out, check_err = _call(["check", "reviews/RV-release.json", "--root", str(root)])
        self.assertEqual(check_code, 0, (check_out, check_err))
        self.assertIn("records=ok", check_out)

        # Legitimate sign-off copy (only conclusion/brief/reviewer.by changed) passes latest_completed_round.
        artifact = code_bundle.task_path(self.task)
        signed = deepcopy(doc)
        signed["conclusion"] = "pass"
        signed["reviewer"]["by"] = "independent-signoff"
        signed["brief"] = "signed off copy"
        signoff_path = root / "reviews" / "RV-signoff.json"
        signoff_path.write_bytes(review_schema.serialize_report(signed))
        self.assertEqual(review_report.latest_completed_round(root, artifact, "D-release-basis"), 1)

        # Damaged independent copy (immutable findings altered) must raise E_REVIEW_RECORD_STALE!
        damaged = deepcopy(signed)
        damaged["findings"] = [{"id": "F-1", "lens": "break", "path": "example.py", "line": 1, "severity": "P3",
                                "code": "BREAK_API_CHANGED", "message": "tampered", "evidence": "line 1"}]
        signoff_path.write_bytes(review_schema.serialize_report(damaged))
        with self.assertRaises(review_lenses.LensError) as caught:
            review_report.latest_completed_round(root, artifact, "D-release-basis")
        self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")

    def test_code_run_keeps_independence_false_when_same_channel_as_worker(self) -> None:
        root = self._setup_root(worker_provider="offline", worker_model="fake-1", include_prd=False)
        with patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer())):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(root), "--json",
                "--dispatch-id", "D-release-basis", "--self-review-round", "1", "--at", SEED_AT,
                "--report", "reviews/RV-same.json",
            ])
        self.assertEqual(code, 0, (output, error))
        doc = json.loads((root / "reviews" / "RV-same.json").read_bytes())
        self.assertEqual(doc["coverage"]["anchors"], [])
        self.assertEqual(doc["coverage"]["req_refs"], ["REQ-12"])
        self.assertEqual(doc["coverage"]["ac_refs"], ["AC-18"])
        self.assertEqual(doc["coverage"]["tasks"], ["DRW-9901/T01"])
        self.assertFalse(doc["reviewer"]["independence_declared"])
        self.assertIn("与 worker 通道相同", doc["brief"])
        basis = review_schema.check_release_basis(doc)
        self.assertEqual([item["code"] for item in basis], ["E_CAPABILITY"])

    def test_code_run_sets_conclusion_fail_when_blocking_finding_present(self) -> None:
        root = self._setup_root(worker_provider="google", worker_model="gemini-4-neon-high", include_prd=True)
        answer = baseline_answer()
        answer["findings"] = [{
            "id": "F-BLOCK-1", "lens": "break", "path": "example.py", "line": 1, "severity": "P1",
            "code": "BREAK_API_CHANGED", "message": "breaking change", "evidence": "value = 1",
        }]
        with patch.object(channel_adapter, "_default", FakeAdapter(answer)):
            code, output, error = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(root), "--json",
                "--dispatch-id", "D-release-basis", "--self-review-round", "1", "--at", SEED_AT,
                "--report", "reviews/RV-fail.json",
            ])
        self.assertEqual(code, 0, (output, error))
        doc = json.loads((root / "reviews" / "RV-fail.json").read_bytes())
        self.assertEqual(doc["conclusion"], "fail")
        self.assertTrue(doc["reviewer"]["independence_declared"])
        self.assertIn("存在阻断发现", doc["brief"])
        basis = review_schema.check_release_basis(doc)
        self.assertEqual([(item["code"], item["path"]) for item in basis], [("E_FIELD_OUT_OF_RANGE", "/conclusion")])
        # A sign-off copy cannot wash a fail report into pass!
        washed = deepcopy(doc)
        washed["conclusion"] = "pass"
        washed_path = root / "reviews" / "RV-washed.json"
        washed_path.write_bytes(review_schema.serialize_report(washed))
        problems = review_report.check_document(root, washed, location="reviews/RV-washed.json", raw=washed_path.read_bytes())
        self.assertEqual([item["code"] for item in problems], ["E_REVIEW_RECORD_STALE"])
        with self.assertRaises(review_lenses.LensError) as caught:
            review_report.latest_completed_round(root, code_bundle.task_path(self.task), "D-release-basis")
        self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
