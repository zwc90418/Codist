"""Offline tests for DRW-0031/T01: conclusion grading, supervisor P2 acceptance, and debt landing."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch

from codist import (
    channel_adapter, code_bundle, review, review_debt, review_schema, submit,
    supervisor_loop, supervisor_queue, supervisor_wake, worker_notifier, worker_receipt,
)
from codist.canonical import sha256_hex
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_code_bundle import _BundleFixture
from tests.test_supervisor_wake import Fixture, GATE
from tests.test_worker_contract import REUSE_CONFIG, _call
from tests.test_worker_entry import TARGET

DIFF_V1 = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 0\n+value = 1\n"
DIFF_V2 = "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 1\n+value = 2\n"


def _sample_report(findings: list[dict]) -> dict:
    return {
        "schema": review_schema.SCHEMA, "type": "code", "mode": "baseline", "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "code", "id": TARGET, "rev": 1, "label": TARGET,
                "sha256": "a" * 64, "bytes_len": 128, "path": code_bundle.task_path(TARGET),
            },
            "pins": [], "rubric": review_schema.RUBRIC, "materials": {"diff": "b" * 64},
        },
        "coverage": {"anchors": [], "req_refs": ["REQ-01"], "ac_refs": ["AC-01"], "tasks": [TARGET]},
        "findings": findings, "exits": [],
        "conclusion": review_schema.conclusion_from_findings(findings),
        "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True},
        "at": "2026-01-02T00:00:00+08:00", "brief": "offline conclusion grading fixture",
    }


def _finding(fid: str, severity: str, *, status: str | None = "open", **extra) -> dict:
    item = {
        "id": fid, "lens": "break", "path": "example.py", "line": 1, "severity": severity,
        "code": "BREAK_API_CHANGED", "message": f"{severity} finding {fid}", "evidence": "value = 1 on line 1",
    }
    if status is not None:
        item["status"] = status
    return item | extra


class ConclusionGrading(unittest.TestCase):
    def test_open_p1_is_fail(self) -> None:
        cases = (
            [_finding("F-01", "P1", status="open")],
            [_finding("F-01", "P1", status=None)],
            [_finding("F-00", "P0", status="open")],
            [_finding("F-00", "P0", status=None)],
            [_finding("F-02", "P2", status="open"), _finding("F-01", "P1", status="open")],
        )
        for findings in cases:
            with self.subTest(findings=findings):
                self.assertEqual(review_schema.conclusion_from_findings(findings), "fail")
                problems = review_schema.check_release_basis(_sample_report(findings))
                self.assertEqual([(p["code"], p["path"]) for p in problems], [("E_FIELD_OUT_OF_RANGE", "/conclusion")])

    def test_only_open_p2_p3_is_pass_with_notes(self) -> None:
        cases = (
            [],
            [_finding("F-01", "P2", status="open")],
            [_finding("F-01", "P2", status=None)],
            [_finding("F-02", "P3", status="open")],
            [_finding("F-01", "P2", status="open"), _finding("F-02", "P3", status=None)],
            [
                _finding("F-00", "P0", status="cleared"), _finding("F-01", "P1", status="closed"),
                _finding("F-02", "P1", status="resolved"), _finding("F-03", "P1", status="fixed"),
                _finding("F-04", "P2", status="open"),
            ],
        )
        for findings in cases:
            with self.subTest(findings=findings):
                self.assertEqual(review_schema.conclusion_from_findings(findings), "pass-with-notes")
                self.assertEqual(review_schema.check_release_basis(_sample_report(findings)), [])

    def test_argued_p2_still_fails(self) -> None:
        for severity in ("P0", "P1", "P2", "P3"):
            findings = [_finding(f"F-{severity}", severity, status="argued")]
            with self.subTest(severity=severity):
                self.assertEqual(review_schema.conclusion_from_findings(findings), "fail")
                problems = review_schema.check_release_basis(_sample_report(findings))
                self.assertEqual([(p["code"], p["path"]) for p in problems], [("E_FIELD_OUT_OF_RANGE", "/conclusion")])
        mixed = [_finding("F-01", "P1", status="resolved"), _finding("F-02", "P2", status="argued")]
        self.assertEqual(review_schema.conclusion_from_findings(mixed), "fail")


class P2Debt(Fixture):
    def _launch_review(self, execute) -> str:
        confirm_discipline(self.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(REUSE_CONFIG / name, self.root / name)
        configure_readonly(self.root)
        self.service()
        with patch.object(channel_adapter, "execute", side_effect=execute):
            self.assertEqual(self.tick()["action"], "dispatch")
            self.wake.active.future.result(timeout=10)
        return self.events("dispatch.requested")[0]["payload"]["dispatch_id"]

    def _write_bundle(self, content: str, diff_text: str) -> None:
        diff_path = f"dispatch/{TARGET}/task.diff"
        self.fixture.put("example.py", content)
        self.fixture.put(diff_path, diff_text)
        artifact = code_bundle.build_bundle(
            self.root, *TARGET.split("/"), ["example.py"], ["example.py"],
            {"diff_path": diff_path, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
            self.now.isoformat(),
        )
        (self.root / code_bundle.task_path(TARGET)).write_bytes(artifact.to_bytes())

    def _run_code_review(
        self, dispatch_id: str, findings: list[dict], *, round_number: int = 1,
        report_rel: str, prior_rel: str | None = None,
    ) -> dict:
        answer = baseline_answer()
        answer["lenses"]["biz"]["coverage"][0].update(req="REQ-01", ac="AC-01")
        answer["findings"] = deepcopy(findings)
        transport = FakeAdapter(answer)
        argv = [
            "run", "--type", "code", "--task", TARGET, "--root", str(self.root), "--json",
            "--dispatch-id", dispatch_id, "--self-review-round", str(round_number),
            "--at", self.now.isoformat(), "--report", report_rel,
        ] + (["--prior-review", prior_rel] if prior_rel is not None else [])
        with (
            patch.object(review, "_invoke_channel", return_value=(_BundleFixture.fake, [], 0)),
            patch.object(channel_adapter, "execute", side_effect=transport.execute),
        ):
            code, output, error = _call(argv)
        self.assertEqual(code, 0, (output, error))
        self.assertEqual(len(transport.calls), 1)
        return json.loads((self.root / report_rel).read_bytes())

    def _write_gate_result(self, request) -> None:
        gate = subprocess.run((sys.executable, "-c", "print(42)"), cwd=self.root, capture_output=True, timeout=5, check=True)
        (request.log_dir / "gate.out").write_bytes(gate.stdout)
        (request.log_dir / "gate-results.json").write_text(
            json.dumps([{"cmd": GATE["cmd"], "exit_code": gate.returncode, "output": "gate.out"}]), encoding="utf-8",
        )

    def _dispatch_id_from(self, request) -> str:
        return next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines() if line.startswith("Dispatch ID: "))

    def _single_round_exec(self, findings_fn, published: list[dict] | None = None):
        def execute(_group, request):
            did = self._dispatch_id_from(request)
            self._write_bundle("value = 1\n", DIFF_V1)
            self._write_gate_result(request)
            report = self._run_code_review(did, findings_fn(did), report_rel=worker_notifier.report_destination(did))
            if published is not None:
                published.append(report)
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)
        return execute

    def test_p2_only_round_reaches_accepted_and_lands_debt(self) -> None:
        prior_rows = [
            {
                "id": "D-prior:F-00", "severity": "p2", "status": "open", "owner": "supervisor",
                "due": "2026-02-01", "artifact": f"{TARGET}:example.py:1", "summary": "[BREAK_API_CHANGED] concurrent close target",
            },
            {
                "id": "D-prior:F-01", "severity": "p2", "status": "closed", "owner": "supervisor",
                "due": "2026-02-01", "artifact": f"{TARGET}:example.py:1", "summary": "[BREAK_API_CHANGED] prior closed debt",
            },
            {
                "id": "D-prior:F-02", "severity": "p2", "status": "waived", "owner": "supervisor",
                "due": "2026-02-01", "artifact": f"{TARGET}:example.py:1", "summary": "[BREAK_API_CHANGED] prior waived debt",
                "waiver": {"authorization": "operator@2026-01-01:accepted-risk", "expires_at": "2026-06-01T00:00:00+08:00"},
            },
        ]
        review_debt.add_rows(self.root, prior_rows)
        published: list[dict] = []
        dispatch_id = self._launch_review(self._single_round_exec(
            lambda did: [
                _finding("F-01", "P2", status="open", message="track open p2 debt"),
                _finding(f"{did}:F-01", "P2", status="open", message="distinct prefixed p2 debt", line=2),
                _finding("F-03", "P3", status="open", message="optional p3 note"),
            ],
            published,
        ))
        report_sha = sha256_hex((self.root / worker_notifier.report_destination(dispatch_id)).read_bytes())

        with patch.object(channel_adapter, "probe") as probe, patch.object(review, "_invoke_channel") as invoke:
            for action, kind in (("complete", "task.completed"), ("reviewing", "review.requested")):
                before = len(self.store.verified_events())
                result = self.tick()
                self.assertEqual(result["action"], action, result)
                self.assertEqual([r["type"] for r in self.store.verified_events()[before:] if r["type"] != "dispatch.ended"], [kind])
            # Fault-inject append failure after write-ahead debt landing + concurrent close_p2:
            # unrelated close_p2 must NOT be clobbered, and retry accepts idempotently without duplicating rows.
            real_append = self.store.append
            def fail_accept(kind, *args, **kwargs):
                if kind == "task.accepted":
                    review_debt.close_p2(self.root, "D-prior:F-00")
                    raise OSError("disk full before task.accepted")
                return real_append(kind, *args, **kwargs)
            with patch.object(self.store, "append", side_effect=fail_accept):
                failed = self.tick()
            self.assertEqual(failed["trigger"], supervisor_wake.WAKE_INVALID)
            self.assertFalse(self.events("task.accepted"))
            self.assertEqual({r["id"]: r["status"] for r in review_debt.p2_rows(self.root)}["D-prior:F-00"], "closed")
            (self.root / supervisor_wake.WAKE_PATH).unlink()
            expected_due = (self.now.astimezone(supervisor_queue.QUEUE_TZ).date() + timedelta(days=30)).isoformat()
            before = len(self.store.verified_events())
            result = self.tick()
            self.assertEqual(result["action"], "accept", result)
            self.assertEqual([r["type"] for r in self.store.verified_events()[before:] if r["type"] != "dispatch.ended"], ["task.accepted"])
            self.assertEqual(result["report_sha256"], report_sha)
            probe.assert_not_called()
            invoke.assert_not_called()

        self.assertEqual(published[0]["conclusion"], "pass-with-notes")
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
        debt_doc = review_debt.p2_document(self.root)
        self.assertEqual(review_debt.validate_p2(debt_doc), [])
        by_id = {row["id"]: row for row in debt_doc["items"]}
        self.assertEqual((by_id["D-prior:F-00"]["status"], by_id["D-prior:F-01"]["status"], by_id["D-prior:F-02"]["status"]), ("closed", "closed", "waived"))
        landed_id, prefixed_id = f"{dispatch_id}:F-01", f"{dispatch_id}:{dispatch_id}:F-01"
        self.assertIn(landed_id, by_id)
        self.assertIn(prefixed_id, by_id)
        self.assertNotIn(f"{dispatch_id}:F-03", by_id)
        self.assertRegex(expected_due, r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(by_id[landed_id], {
            "id": landed_id, "severity": "p2", "status": "open", "owner": "supervisor",
            "due": expected_due, "artifact": f"{TARGET}:example.py:1", "summary": "[BREAK_API_CHANGED] track open p2 debt",
        })
        self.assertEqual(by_id[prefixed_id]["artifact"], f"{TARGET}:example.py:2")
        # Idempotency and non-reopening of closed rows.
        review_debt.add_rows(self.root, [by_id[landed_id]])
        self.assertEqual(len(review_debt.p2_rows(self.root)), 5)
        review_debt.close_p2(self.root, landed_id)
        review_debt.add_rows(self.root, [by_id[landed_id]])
        self.assertEqual({r["id"]: r for r in review_debt.p2_rows(self.root)}[landed_id]["status"], "closed")

    def test_delta_resolved_p1_with_open_p2_reaches_accepted(self) -> None:
        published: list[dict] = []

        def execute(_group, request):
            did = self._dispatch_id_from(request)
            self._write_bundle("value = 1\n", DIFF_V1)
            r1_path = f"reviews/R1-{did}.json"
            r1 = self._run_code_review(did, [
                _finding("F-01", "P1", status="open", message="fix blocking p1"),
                _finding("F-02", "P2", status="open", message="defer p2 to debt"),
            ], round_number=1, report_rel=r1_path)
            self.assertEqual((r1["mode"], r1["conclusion"]), ("baseline", "fail"))
            self._write_bundle("value = 2\n", DIFF_V2)
            self._write_gate_result(request)
            published.append(self._run_code_review(did, [
                _finding("F-01", "P1", status="resolved", message="fix blocking p1", recheck="fixed on line 1"),
                _finding("F-02", "P2", status="open", message="defer p2 to debt", recheck="still open p2"),
            ], round_number=2, report_rel=worker_notifier.report_destination(did), prior_rel=r1_path))
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        dispatch_id = self._launch_review(execute)
        for action in ("complete", "reviewing", "accept"):
            result = self.tick()
            self.assertEqual(result["action"], action, result)
        self.assertEqual((published[0]["mode"], published[0]["conclusion"]), ("delta", "pass-with-notes"))
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
        self.assertEqual(len(self.events("task.accepted")), 1)
        by_id = {row["id"]: row for row in review_debt.p2_rows(self.root)}
        self.assertEqual(list(by_id), [f"{dispatch_id}:F-02"])
        self.assertEqual((by_id[f"{dispatch_id}:F-02"]["status"], by_id[f"{dispatch_id}:F-02"]["owner"]), ("open", "supervisor"))
        self.assertRegex(by_id[f"{dispatch_id}:F-02"]["due"], r"^\d{4}-\d{2}-\d{2}$")

    def test_unresolved_p1_still_pauses_repair(self) -> None:
        published: list[dict] = []
        self._launch_review(self._single_round_exec(lambda _did: [
            _finding("F-01", "P1", status="open", message="must fix p1 first"),
            _finding("F-02", "P2", status="open", message="secondary p2"),
        ], published))
        self.assertEqual(published[0]["conclusion"], "fail")
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["trigger"], "repair", wake)
        self.assertIn("F-01: must fix p1 first", wake["reason"])
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.assertFalse(review_debt.p2_path(self.root).exists())

        # Unadjudicated argue on a P2 finding pauses with argue_pending; exact-id adjudication clears it.
        self.setUp()
        dispatch_id = self._launch_review(self._single_round_exec(
            lambda _did: [_finding("F-02", "P2", status="open", message="disputed p2")],
        ))
        report_rel = worker_notifier.report_destination(dispatch_id)
        report_sha = sha256_hex((self.root / report_rel).read_bytes())
        self.fixture.add("finding.disputed", {"fid": "F-02", "reason": "disputing", "review_id": report_rel}, "review", report_rel, role="worker")
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["trigger"], "argue_pending", wake)
        self.assertIn("F-02", wake["reason"])
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.assertFalse(review_debt.p2_path(self.root).exists())
        # Adjudicating with exact fid F-02 resolves the dispute.
        self.fixture.add("finding.adjudicated", {"fid": "F-02", "verdict": "resolved", "reason": "confirmed", "report_sha256": report_sha, "review_id": report_rel}, "review", report_rel, role="reviewer")
        (self.root / supervisor_wake.WAKE_PATH).unlink()
        for action in ("complete", "reviewing", "accept"):
            self.assertEqual(self.tick()["action"], action)
        self.assertEqual(len(self.events("task.accepted")), 1)

        # Distinct F-01 and <did>:F-01 disputes: adjudicating F-01 must NOT clear <did>:F-01.
        self.setUp()
        did2 = self._launch_review(self._single_round_exec(lambda d: [
            _finding("F-01", "P2", status="open", message="bare disputed p2"),
            _finding(f"{d}:F-01", "P2", status="open", message="prefixed disputed p2", line=2),
        ]))
        rel2 = worker_notifier.report_destination(did2)
        sha2 = sha256_hex((self.root / rel2).read_bytes())
        self.fixture.add("finding.disputed", {"fid": "F-01", "reason": "d1", "review_id": rel2}, "review", rel2, role="worker")
        self.fixture.add("finding.disputed", {"fid": f"{did2}:F-01", "reason": "d2", "review_id": rel2}, "review", rel2, role="worker")
        self.fixture.add("finding.adjudicated", {"fid": "F-01", "verdict": "resolved", "reason": "ok1", "report_sha256": sha2, "review_id": rel2}, "review", rel2, role="reviewer")
        res2 = self.tick()
        wake2 = self.pull()
        self.assertEqual(res2["trigger"], "argue_pending", wake2)
        self.assertIn(f"{did2}:F-01", wake2["reason"])
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.fixture.add("finding.adjudicated", {"fid": f"{did2}:F-01", "verdict": "resolved", "reason": "ok2", "report_sha256": sha2, "review_id": rel2}, "review", rel2, role="reviewer")
        (self.root / supervisor_wake.WAKE_PATH).unlink()
        for action in ("complete", "reviewing", "accept"):
            self.assertEqual(self.tick()["action"], action)

    def test_missing_p2_handoff_rejected(self) -> None:
        real_code_receipt = worker_receipt.code_receipt

        def truncated_receipt(keep_fn):
            def build(report, report_sha256, gates, proposals, *, requested, started, ended_at):
                raw = real_code_receipt(report, report_sha256, gates, proposals, requested=requested, started=started, ended_at=ended_at)
                doc = json.loads(raw)
                doc["review"]["handoff"] = keep_fn(requested["payload"]["dispatch_id"])
                worker_receipt.check_receipt(doc, requested, started)
                return json.dumps(doc, sort_keys=True, separators=(",", ":")).encode("utf-8")
            return build

        with patch.object(worker_receipt, "code_receipt", side_effect=truncated_receipt(lambda _did: ["F-01"])):
            self._launch_review(self._single_round_exec(lambda _did: [
                _finding("F-01", "P2", status="open", message="first open p2"),
                _finding("F-02", "P2", status="open", message="second open p2 omitted from handoff"),
            ]))
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["trigger"], supervisor_wake.WAKE_INVALID, wake)
        self.assertIn("E_FIELD_OUT_OF_RANGE", wake["reason"])
        self.assertIn("F-02", wake["reason"])
        rejected = [r["data"] for r in supervisor_loop.read_ops_logs(self.root) if r["event"] == "supervisor.wake.rejected"]
        self.assertTrue(rejected and rejected[-1]["code"] == "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.assertFalse(review_debt.p2_path(self.root).exists())

        events = self.store.verified_events()
        current = self.wake.collect_facts(self.root, events=events)["current_task"]
        with self.assertRaises(submit.SubmitError) as caught:
            self.wake._advance(self.now, events, self.events("dispatch.requested")[0], self.events("dispatch.ended")[0], current)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")

        # Prefixed handoff item <did>:F-01 cannot also satisfy bare finding F-01.
        self.setUp()
        with patch.object(worker_receipt, "code_receipt", side_effect=truncated_receipt(lambda did: [f"{did}:F-01"])):
            self._launch_review(self._single_round_exec(lambda did: [
                _finding("F-01", "P2", status="open", message="bare open p2"),
                _finding(f"{did}:F-01", "P2", status="open", message="prefixed open p2", line=2),
            ]))
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["trigger"], supervisor_wake.WAKE_INVALID, wake)
        self.assertIn("E_FIELD_OUT_OF_RANGE", wake["reason"])
        self.assertIn("F-01", wake["reason"])
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.assertFalse(review_debt.p2_path(self.root).exists())

    def test_case_distinct_finding_disputes_stay_separate(self) -> None:
        did = self._launch_review(self._single_round_exec(lambda _d: [_finding("F-01", "P2", message="upper p2"), _finding("f-01", "P2", message="lower p2", line=2)]))
        rel = worker_notifier.report_destination(did); sha = sha256_hex((self.root / rel).read_bytes())
        for payload, kind in (({"fid": "F-01", "reason": "dispute", "review_id": rel}, "review"), ({"fid": "f-01", "reason": "dispute"}, "review"), ({"fid": f"{did}:F-01", "reason": "dispute", "review_id": rel}, "review")):
            self.fixture.add("finding.disputed", payload, kind, rel, role="worker")
        self.fixture.add("finding.adjudicated", {"fid": "F-01", "verdict": "resolved", "reason": "ok", "report_sha256": sha, "review_id": rel}, "review", rel, role="reviewer")
        self.fixture.add("finding.disputed", {"fid": "F-01", "reason": "other", "review_id": "reviews/other.json"}, "review", rel, role="worker"); self.fixture.add("finding.disputed", {"fid": "F-01", "reason": "wrong-kind"}, "task", rel, role="worker")
        res = self.tick(); self.assertEqual(res.get("trigger"), "argue_pending", res); wake = self.pull()
        self.assertIn("f-01", wake["reason"]); self.assertNotIn("F-01", wake["reason"])
        self.assertFalse(self.events("task.completed", "task.accepted"))
        self.fixture.add("finding.adjudicated", {"fid": "f-01", "verdict": "resolved", "reason": "ok2", "report_sha256": sha}, "review", rel, role="reviewer")
        (self.root / supervisor_wake.WAKE_PATH).unlink()
        self.assertEqual([self.tick()["action"] for _ in range(3)], ["complete", "reviewing", "accept"])
        self.assertEqual({r["id"] for r in review_debt.p2_rows(self.root)}, {f"{did}:F-01", f"{did}:f-01"})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
