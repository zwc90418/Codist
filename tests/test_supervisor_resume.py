"""AC-230 offline supervisor runs with a real ledger and a fake worker channel."""

import errno
import io
import json
import os
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from threading import Event
from unittest.mock import patch

from codist import channel_adapter, ledger_core, ledger_store, supervisor, supervisor_authority, supervisor_judge
from codist import supervisor_converge, supervisor_loop, supervisor_queue, supervisor_reconcile, supervisor_resume, supervisor_wake
from codist.canonical import canonical_bytes
from tests.registration_support import fixture_append
from tests.test_supervisor_authority import _bind_supervisor_lease
from tests.test_supervisor_wake import Fixture, TARGET


class Resume(Fixture):
    def start_paused(self, *extra_proposals, include_default_proposal=True):
        self.extra_proposals = extra_proposals
        self.include_default_proposal = include_default_proposal
        self.wake_path = self.root / supervisor_wake.WAKE_PATH
        self.enterContext(patch.object(channel_adapter, "execute", side_effect=self.worker_pause))
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        stopped = self.cold_tick()
        self.assertEqual(stopped.get("trigger"), "propose_pending", stopped)
        self.requested, = self.events("dispatch.requested")
        self.ended, = self.events("dispatch.ended")
        self.dispatch_id = self.requested["payload"]["dispatch_id"]
        self.run_id = self.requested["payload"]["runner"]["run_id"]
        self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
        self.drawing_id, self.task_id = TARGET.split("/")
        self.proposal_id = self.proposal_key()
        self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], self.proposal_id)
        self.assertIn(canonical_bytes(self.ended), self.ledger_lines())
        self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))

    def worker_pause(self, group, call):
        request = self.events("dispatch.requested")[-1]
        dispatch_id = request["payload"]["dispatch_id"]
        self.assertEqual(group["channel"], "fake")
        self.assertEqual(call.request_id, request["payload"]["runner"]["run_id"])
        if len(self.events("dispatch.requested")) == 1:
            drawing_id, task_id = TARGET.split("/")
            original = ({"proposal_id": "worker-proposal", "kind": "continue", "reason": "review failed",
                         "drawing_id": drawing_id, "task_id": task_id},) if self.include_default_proposal else ()
            for proposal in (*original, *self.extra_proposals):
                self.fixture.add("proposal.raised", proposal, "proposal", proposal["proposal_id"], role="worker")
        (call.log_dir / "terminal.json").write_text(json.dumps({
            "dispatch_id": dispatch_id, "run_id": call.request_id, "terminal_state": "propose_pending",
        }), encoding="utf-8")
        return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

    def cold_tick(self):
        with patch.dict(os.environ, getattr(self, "lease_env", {})), redirect_stdout(out := io.StringIO()), redirect_stderr(err := io.StringIO()):
            code = supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1", "--json"])
        self.assertEqual(code, 0, err.getvalue())
        return json.loads(out.getvalue())

    def ledger_lines(self):
        return self.store.path.read_bytes().splitlines()

    def coordinates(self):
        return self.dispatch_id, self.run_id, self.ended["seq"], self.drawing_id, self.pin.revision, self.task_id

    def block_and_unblock_old_round(self):
        now = datetime.now(timezone.utc).isoformat()
        actor = {"role": "supervisor", "id": "codist.supervisor"}
        obj = {"kind": "task", "id": TARGET}
        self.store.append("task.blocked", actor, obj, {"code": supervisor_converge.BLOCK_CONFIRM_REQUIRED,
                          "reason": "block failed round for resume-guard test", "suggested_action": "operator unblock",
                          "default_if_ignored": "keep blocked", "task_id": self.task_id, "drawing_id": self.drawing_id}, at=now)
        self.store.append("task.unblocked", actor, obj, {"to": "current", "capability_ref": "operator@2026-11-28:resume-guard-unblock",
                          "reason": "operator unblock after block", "task_id": self.task_id, "drawing_id": self.drawing_id}, at=now)

    def proposal_key(self):
        return supervisor_resume.terminal_proposal_id(*self.coordinates())

    def adjudicate(self, decision, *, proposal_id=None, leased=True, key=None, expect=0, evidence_paths=None):
        path = self.fixture.put("resume-request.json", {
            "request": {"action": "terminal_resume", "target": TARGET, "reason": "offline ruling"},
            "evidence_paths": ([self.ended["payload"]["excerpt"]["envelope_path"]]
                               if evidence_paths is None else evidence_paths),
            "proposal_id": self.proposal_id if proposal_id is None else proposal_id,
            "proposal_decision": decision,
        })
        args = ["adjudicate", "--root", str(self.root), "--request-file", str(path), "--json"]
        if key:
            args.extend(["--idempotency-key", key])
        env = self.lease_env if leased else {}
        with patch.dict(os.environ, env), redirect_stdout(out := io.StringIO()), redirect_stderr(err := io.StringIO()):
            code = supervisor.main(args)
        self.assertEqual(code, expect, (out.getvalue(), err.getvalue()))
        return json.loads((out if out.getvalue().strip() else err).getvalue())

    def assert_early_ruling_rejected(self, at, key, **kwargs):
        raw = self.store.verified_events()
        first_future = next(i for i, row in enumerate(raw) if datetime.fromisoformat(row["at"]) > at)
        visible = supervisor_resume.aware_events_up_to(raw, at)
        self.assertEqual(visible, raw[:first_future])
        if self.ended in visible:
            self.assertEqual(self.fold(visible).state, "paused")
        else:
            self.assertIsNone(supervisor_resume.terminal_attempt(visible, TARGET))
        self.assertEqual(supervisor_resume.terminal_commit_time(raw, at, TARGET), at)
        original = self.store.path.read_bytes()
        journal = supervisor._read_journal(self.root, key)
        with patch.object(supervisor.clock, "utc_now", return_value=at):
            rejected = self.adjudicate("approved", key=key, expect=2, **kwargs)
        self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.path.read_bytes(), original)
        self.assertEqual(supervisor._read_journal(self.root, key), journal)
        return rejected

    def fold(self, events=None):
        events = self.store.verified_events() if events is None else events
        by_seq = {row["seq"]: row for row in events}
        return supervisor_resume.fold_terminal_disposition(
            events, requested=by_seq[self.requested["seq"]], ended=by_seq[self.ended["seq"]], pin=self.pin,
        )

    def unrelated_decision(self):
        coords = (*self.coordinates()[:-1], "T02")
        pid = supervisor_resume.terminal_proposal_id(*coords)
        self.fixture.add("proposal.decided", {"proposal_id": pid, "decision": "approved", "reason": "other task"},
                         "proposal", pid)

    def unchanged_old_round(self, requests):
        self.assertEqual(len(self.events("dispatch.requested")), requests)
        self.assertEqual([row for row in self.events("dispatch.ended")
                          if row["payload"]["dispatch_id"] == self.dispatch_id], [self.ended])
        self.assertIn(canonical_bytes(self.ended), self.ledger_lines())
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_no_decision_keeps_paused(self):
        self.start_paused()
        self.wake_path.unlink()
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.unrelated_decision()
        wrong_rev = supervisor_resume.terminal_proposal_id(*self.coordinates()[:4], self.pin.revision + 1, self.task_id)
        self.fixture.add("proposal.decided", {"proposal_id": wrong_rev, "decision": "approved", "reason": "other revision"},
                         "proposal", wrong_rev)
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.assertEqual(self.fold().state, "paused")
        self.unchanged_old_round(1)

    def test_failed_terminal_can_be_adjudicated_and_resumed(self):
        self.start_custom_inbox_failed("D-failedresume1", "failedrun01")
        stopped = self.cold_tick()
        self.assertEqual(stopped.get("trigger"), "failed", stopped)
        wake = json.loads(self.wake_path.read_bytes())
        self.assertEqual((wake["dispatch_id"], wake["proposal_id"]), (self.dispatch_id, self.proposal_id))
        self.assertEqual(self.fold().state, "paused")
        self.adjudicate("continue")
        self.assertEqual(self.fold().state, "granted")
        self.wake_path.unlink()
        self.enterContext(patch.object(channel_adapter, "execute", side_effect=self.worker_pause))
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def test_failed_terminal_resume_respects_convergence_threshold(self):
        drw, tid = TARGET.split("/")
        self.fixture.add("operator.override", {"capability_ref": "operator@2026-11-28:k1",
                         "reason": "one-round convergence test", "scope": {"drawing_id": drw, "task_id": tid, "k": 1}},
                         "task", TARGET)
        self.start_custom_inbox_failed("D-failedk1", "failedk1run")
        self.wake_path.parent.mkdir(parents=True, exist_ok=True)
        self.wake_path.write_text('{"unrelated":true}\n', encoding="utf-8")
        first = self.adjudicate("continue", key="failed-k1-retry", expect=2)
        self.assertEqual(first["code"], "E_SUPERVISOR_BUDGET_ACTION")
        self.wake_path.unlink()
        result = self.adjudicate("continue", key="failed-k1-retry", expect=2)
        self.assertFalse(result["allowed"])
        self.assertEqual(result["error_code"], supervisor_converge.WAKE_INVALID)
        self.assertEqual(json.loads(self.wake_path.read_bytes())["trigger"], "non_convergence")
        self.assertFalse(self.events("proposal.decided"))

    def test_failed_terminal_denial_commits_auto_block_event(self):
        drw, tid = TARGET.split("/")
        self.fixture.add("operator.override", {"capability_ref": "operator@2026-11-28:k1-auto",
                         "reason": "auto-block convergence test", "scope": {"drawing_id": drw, "task_id": tid, "k": 1}},
                         "task", TARGET)
        self.start_custom_inbox_failed("D-failedautoblock", "failedautoblockrun")
        gate = supervisor_converge.ConvergenceAuthorityGate()
        cdec = gate.evaluate_task(self.store.verified_events(), target=TARGET, now=datetime.now(timezone.utc), k=1)
        blocked = replace(cdec, auto_blocked=True, blocked_code=supervisor_converge.BLOCK_CONFIRM_REQUIRED)
        with patch.object(supervisor_converge.ConvergenceAuthorityGate, "evaluate_task", return_value=blocked):
            result = self.adjudicate("continue", expect=2)
        types = [event["type"] for event in result["committed_events"]]
        self.assertIn("capability.denied", types)
        self.assertIn("task.blocked", types)

    def test_failed_terminal_approval_after_block_unblock_is_rejected(self):
        self.start_custom_inbox_failed("D-failedblocked", "failedblockedrun")
        self.block_and_unblock_old_round()
        result = self.adjudicate("continue", expect=2)
        self.assertFalse(result["allowed"])
        self.assertEqual(result["error_code"], supervisor_converge.AMEND_OUT_OF_SCOPE)
        self.assertEqual(json.loads(self.wake_path.read_bytes())["trigger"], "block_resend_rejected")
        self.assertFalse(self.events("proposal.decided"))

    def test_failed_terminal_granted_before_block_unblock_cannot_launch(self):
        self.start_custom_inbox_failed("D-failedprethenblock", "failedprethenblockrun")
        self.adjudicate("continue")
        self.block_and_unblock_old_round()
        self.wake_path.unlink(missing_ok=True)
        stopped = self.cold_tick()
        self.assertEqual(stopped.get("trigger"), "block_resend_rejected", stopped)
        wake = json.loads(self.wake_path.read_bytes())
        self.assertTrue(wake["resend_forbidden"])
        self.assertIn(self.dispatch_id, wake["round_keys"])
        self.assertEqual(wake["actions"], ["escalate_human"])
        self.assertEqual(len(self.events("dispatch.requested")), 1)

    def test_failed_terminal_validation_rejects_malformed_and_mismatched_states(self):
        envelope_path, envelope_raw = self.start_custom_inbox_failed("D-failedvalidate", "failedvalidaterun")
        events = self.store.verified_events()
        for bad_state in ([], {}):
            with self.subTest(malformed=bad_state):
                ended = self.ended | {"payload": self.ended["payload"] | {"excerpt": self.ended["payload"]["excerpt"] | {"terminal_state": bad_state}}}
                self.assertIsNone(supervisor_resume.paused_disposition(events, self.requested, ended, self.pin))
                self.assertEqual(supervisor_resume.fold_terminal_disposition(events, requested=self.requested, ended=ended, pin=self.pin).state, "paused")
        rel = envelope_path.relative_to(self.root).as_posix()
        stat = envelope_path.stat()
        meta = supervisor_reconcile.InflightMeta(self.dispatch_id, self.run_id, inbox_dir=None)
        for ledger_state, envelope_state in (("failed", "propose_pending"), ("propose_pending", "failed")):
            with self.subTest(ledger_state=ledger_state, envelope_state=envelope_state):
                body = json.loads(envelope_raw)
                body["terminal_state"] = envelope_state
                bad_raw = canonical_bytes(body)
                snap = supervisor_reconcile.EnvelopeSnapshot(self.run_id, rel, bad_raw, (stat.st_dev, stat.st_ino))
                ended = self.ended | {"payload": self.ended["payload"] | {"excerpt": self.ended["payload"]["excerpt"] | {
                    "terminal_state": ledger_state, "envelope_sha256": sha256(bad_raw).hexdigest(),
                }}}
                with self.assertRaises(supervisor_resume.TerminalDecisionError):
                    supervisor_resume.validate_terminal_envelope(meta, ended, snap)

    def test_denied_does_not_dispatch(self):
        self.start_paused()
        coords = self.coordinates()
        changes = ("D-other", "other-run", coords[2] + 1, "DRW-0900", coords[4] + 1, "T02")
        for index, wrong in enumerate(changes):
            with self.subTest(coordinate=index):
                pid = supervisor_resume.terminal_proposal_id(*coords[:index], wrong, *coords[index + 1:])
                result = self.adjudicate("approved", proposal_id=pid, expect=2)
                self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.adjudicate("retry-anyway", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.adjudicate("approved", leased=False, expect=2)
        self.assertFalse(self.events("proposal.decided"))
        self.adjudicate("denied")
        self.assertEqual(self.adjudicate("approved", key="different-request", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.wake_path.unlink()
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.assertEqual(self.fold().state, "denied")
        self.unchanged_old_round(1)

    def test_granted_resumes_once_and_is_idempotent(self):
        self.start_paused()
        self.unrelated_decision()
        first = self.adjudicate("approved")
        replay = self.adjudicate("approved")
        self.assertTrue(replay["replayed"])
        self.assertEqual(first["committed_events"], replay["committed_events"])
        self.assertEqual(sum(row["payload"]["proposal_id"] == self.proposal_id
                             for row in self.events("proposal.decided")), 1)
        self.assertEqual(self.fold().state, "granted")
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        successor = self.events("dispatch.requested")[-1]
        self.assertNotEqual(successor["payload"]["dispatch_id"], self.dispatch_id)
        self.assertNotEqual(successor["payload"]["runner"]["run_id"], self.run_id)
        # A reconciled successor has no envelope to settle after restart, but already spent the ruling.
        run_id = successor["payload"]["runner"]["run_id"]
        (self.root / "run" / "inbox" / f"{run_id}.done.json").unlink()
        successor_id = successor["payload"]["dispatch_id"]
        self.store.append("dispatch.reconciled", {"role": "supervisor", "id": "offline"}, successor["object"],
                          {"dispatch_id": successor_id, "reason": "supervisor_interrupted"})
        restarted = self.cold_tick()
        self.assertEqual(restarted.get("trigger"), "repair", restarted)
        self.assertEqual(self.fold().state, "already_resumed")
        self.unchanged_old_round(2)

    def test_conflicting_terminal_sources_cannot_resume(self):
        self.start_paused()
        self.adjudicate("approved")
        events = self.store.verified_events()
        started, = self.events("dispatch.started")
        excerpt = self.ended["payload"]["excerpt"]
        variants = (
            (self.requested, {"task_id": "T02"}),
            (self.requested, {"drawing_id": "DRW-0900"}),
            (started, {"runner": started["payload"]["runner"] | {"run_id": "another-run"}}),
            (started, {"runner": {}}),
            (self.ended, {"excerpt": excerpt | {"envelope_path": "run/inbox/another-run.done.json"}}),
            (self.ended, {"excerpt": {k: v for k, v in excerpt.items() if k != "envelope_sha256"}}),
        )
        self.wake_path.unlink()
        wake = self.service()
        with patch.object(wake, "_launch", return_value={"action": "dispatch"}) as launch:
            for original, fields in variants:
                with self.subTest(event=original["type"], fields=fields):
                    altered = [row | {"payload": row["payload"] | fields} if row == original else row for row in events]
                    with self.subTest(check="fold"):
                        self.assertEqual(self.fold(altered), supervisor_resume.TerminalDisposition("paused"))
                    with self.subTest(check="tick"):
                        result = wake.tick(datetime.now(timezone.utc), altered, drawing_active=self.pin)
                        self.wake_path.unlink(missing_ok=True)
                        self.assertEqual(result.get("trigger"), "propose_pending", result)
                        launch.assert_not_called()
                    launch.reset_mock()
                    self.unchanged_old_round(1)

    def test_terminal_evidence_must_match_ended_excerpt(self):
        self.start_paused()
        path = self.ended["payload"]["excerpt"]["envelope_path"]
        envelope = self.root / path
        original = envelope.read_bytes()
        wrong_path = "run/inbox/another-run.done.json"
        (self.root / wrong_path).write_bytes(original)
        self.addCleanup((self.root / wrong_path).unlink, missing_ok=True)
        authority = supervisor_authority
        req = authority.AuthorityRequest("terminal_resume", "supervisor", "offline", TARGET, "confirm")
        recorder = authority.AdjudicationRecorder()
        digest = self.ended["payload"]["excerpt"]["envelope_sha256"]
        with self.subTest(evidence_paths=[wrong_path]):
            with self.assertRaisesRegex(authority.AuthorityError, "E_FIELD_OUT_OF_RANGE"):
                recorder.plan(req, events=self.store.verified_events(), now=datetime.now(timezone.utc),
                              evidence=[authority.EvidenceRef(wrong_path, digest)], proposal_id=self.proposal_id,
                              proposal_decision="approved")
        for supplied in ([], [path]):
            if supplied == [path]:
                envelope.write_bytes(original + b"\n")
            with self.subTest(evidence_paths=supplied):
                self.assertEqual(self.adjudicate("approved", evidence_paths=supplied, expect=2)["code"],
                                 "E_FIELD_OUT_OF_RANGE")
        envelope.write_bytes(original)
        (self.root / wrong_path).unlink(missing_ok=True)
        with self.subTest(check="no decision"):
            self.assertFalse(self.events("proposal.decided"))
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.unchanged_old_round(1)

    def test_envelope_dispatch_id_is_checked_with_matching_digest(self):
        self.assert_mismatched_envelope_rejected("dispatch_id")

    def test_envelope_run_id_is_checked_with_matching_digest(self):
        self.assert_mismatched_envelope_rejected("run_id")

    def test_malformed_envelope_file_ids_are_rejected_without_a_decision(self):
        self.start_paused()
        excerpt = self.ended["payload"]["excerpt"]
        meta, _ = supervisor_resume.terminal_envelope_coordinates(self.store.verified_events(), TARGET)

        for file_id in (42, "12", [1], [1, 2, 3], [1, "2"], [True, 2], b"12", bytearray(b"12")):
            with self.subTest(file_id=file_id):
                malformed = self.ended | {"payload": self.ended["payload"] | {
                    "excerpt": excerpt | {"envelope_file_id": file_id},
                }}
                with patch.object(supervisor_resume, "terminal_envelope_coordinates", return_value=(meta, malformed)):
                    result = self.adjudicate("approved", expect=2)
                self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(result["path"], "/evidence")
                self.assertIn("file identity must contain two integers", result["message"])
                self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def assert_mismatched_envelope_rejected(self, field):
        append = type(self.store).append

        def alter_terminal(store, kind, actor, obj, payload, **kwargs):
            if kind == "dispatch.ended":
                excerpt = payload["excerpt"]
                envelope = self.root / excerpt["envelope_path"]
                raw = canonical_bytes(json.loads(envelope.read_bytes()) | {field: "other-worker"})
                envelope.write_bytes(raw)
                payload = payload | {"excerpt": excerpt | {"envelope_sha256": sha256(raw).hexdigest()}}
            return append(store, kind, actor, obj, payload, **kwargs)

        with patch.object(type(self.store), "append", alter_terminal):
            self.start_paused()
        self.assertEqual(self.adjudicate("approved", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def before_adjudication_lock(self, callback):
        ledger_type = type(self.store)
        locked = ledger_type.locked

        @contextmanager
        def interleave(store):
            with patch.object(ledger_type, "locked", locked):
                callback()
            with locked(store):
                yield

        return patch.object(ledger_type, "locked", interleave)

    def test_first_ruling_rejects_replaced_envelope_after_evidence_read(self):
        self.start_paused()
        path = self.root / self.ended["payload"]["excerpt"]["envelope_path"]
        replacement = path.with_suffix(".replacement")
        replacement.write_bytes(path.read_bytes())
        with self.before_adjudication_lock(lambda: replacement.replace(path)):
            self.assertEqual(self.adjudicate("approved", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def test_pending_ruling_rejects_removed_envelope_after_evidence_read(self):
        self.start_paused()
        self.leave_pending_approval()
        path = self.root / self.ended["payload"]["excerpt"]["envelope_path"]
        with self.before_adjudication_lock(path.unlink):
            self.assertEqual(self.adjudicate("approved", key="pending", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def test_terminal_approval_preserves_other_proposals(self):
        self.start_paused({"proposal_id": "separate-repair", "kind": "repair", "reason": "other failure",
                           "drawing_id": TARGET.split("/")[0], "task_id": TARGET})
        self.adjudicate("approved")
        self.wake_path.unlink()
        with self.subTest(check="fold"):
            self.assertEqual(self.fold().state, "paused")
        with self.subTest(check="tick"):
            self.assertEqual(self.cold_tick().get("trigger"), "propose_pending")
        self.unchanged_old_round(1)
        self.fixture.add("proposal.decided", {"proposal_id": "separate-repair", "decision": "approved",
                                              "reason": "repair handled"}, "proposal", "separate-repair")
        self.wake_path.unlink()
        self.assertEqual(self.fold().state, "granted")
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def test_standalone_repair_and_fix_only_proposals_survive_terminal_approval(self):
        drawing_id, task_id = TARGET.split("/")
        cases = (
            ("repair-split", {"proposal_id": "standalone-repair-1", "kind": "repair", "reason": "need repair",
                              "drawing_id": drawing_id, "task_id": task_id}),
            ("repair-qualified", {"proposal_id": "standalone-repair-2", "kind": "repair", "reason": "need repair",
                                  "drawing_id": drawing_id, "task_id": TARGET}),
            ("fix-only", {"proposal_id": "standalone-fix-only", "kind": "fix-only", "reason": "need fix-only",
                          "drawing_id": drawing_id, "task_id": task_id}),
        )
        for label, proposal in cases:
            with self.subTest(case=label):
                self.tearDown()
                self.setUp()
                self.lease_env = {}
                self.start_paused(proposal, include_default_proposal=False)
                self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], self.proposal_id)
                self.adjudicate("approved")
                self.wake_path.unlink()
                self.assertEqual(self.fold().state, "paused")
                self.assertEqual(self.cold_tick().get("trigger"), "propose_pending")
                self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], proposal["proposal_id"])
                self.unchanged_old_round(1)
                self.fixture.add("proposal.decided", {"proposal_id": proposal["proposal_id"], "decision": "approved",
                                                      "reason": "resolved independently"}, "proposal",
                                 proposal["proposal_id"])
                self.wake_path.unlink()
                self.assertEqual(self.fold().state, "granted")
                self.assertEqual(self.cold_tick()["action"], "dispatch")
                self.unchanged_old_round(2)

    def test_pre_start_and_mismatched_object_continue_proposals_are_not_consumed(self):
        self.start_paused(include_default_proposal=False)
        self.adjudicate("approved")
        events = self.store.verified_events()
        started, = self.events("dispatch.started")
        pre_start = {
            "seq": started["seq"], "type": "proposal.raised", "at": started["at"],
            "actor": {"role": "worker", "id": "offline"},
            "object": {"kind": "proposal", "id": "pre-start-continue"},
            "payload": {"proposal_id": "pre-start-continue", "kind": "continue", "reason": "before start",
                        "drawing_id": self.drawing_id, "task_id": self.task_id},
        }
        resequenced = []
        for row in events:
            if row["seq"] < started["seq"]:
                resequenced.append(row)
            else:
                if row["seq"] == started["seq"]:
                    resequenced.append(pre_start)
                resequenced.append(row | {"seq": row["seq"] + 1})
        req = next(row for row in resequenced if row["type"] == "dispatch.requested")
        end = next(row for row in resequenced if row["type"] == "dispatch.ended")
        with self.subTest(case="pre-start"):
            self.assertEqual(supervisor_resume.terminal_signal_history(resequenced, requested=req, ended=end),
                             resequenced)
        bad_obj = pre_start | {"seq": self.ended["seq"], "object": {"kind": "task", "id": TARGET},
                               "payload": pre_start["payload"] | {"proposal_id": "bad-obj-continue"}}
        resequenced2 = []
        for row in events:
            if row["seq"] < self.ended["seq"]:
                resequenced2.append(row)
            else:
                if row["seq"] == self.ended["seq"]:
                    resequenced2.append(bad_obj)
                resequenced2.append(row | {"seq": row["seq"] + 1})
        req2 = next(row for row in resequenced2 if row["type"] == "dispatch.requested")
        end2 = next(row for row in resequenced2 if row["type"] == "dispatch.ended")
        with self.subTest(case="mismatched-object"):
            self.assertEqual(supervisor_resume.terminal_signal_history(resequenced2, requested=req2, ended=end2),
                             resequenced2)

    def start_custom_inbox_paused(self, dispatch_id, run_id, *, now=None):
        self.wake_path = self.root / supervisor_wake.WAKE_PATH
        self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
        self.drawing_id, self.task_id = TARGET.split("/")
        self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
        self.dispatch_id, self.run_id = dispatch_id, run_id
        custom_inbox = f".codist/runs/{self.run_id}/inbox"
        envelope_rel = f"{custom_inbox}/{self.run_id}.done.json"
        envelope_path = self.root / envelope_rel
        envelope_path.parent.mkdir(parents=True, exist_ok=True)
        envelope_raw = canonical_bytes({
            "dispatch_id": self.dispatch_id, "run_id": self.run_id,
            "terminal_state": "propose_pending", "duration_s": 1.0, "receipt_path": None,
            "report_path": None, "suggested_action": "review failed",
        })
        envelope_path.write_bytes(envelope_raw)
        stat = envelope_path.stat()
        snap = supervisor_reconcile.EnvelopeSnapshot(self.run_id, envelope_rel, envelope_raw, (stat.st_dev, stat.st_ino))
        meta = supervisor_reconcile.InflightMeta(self.dispatch_id, self.run_id, inbox_dir=custom_inbox)
        runner = {"channel": "fake", "provider": "fake", "model": "fake", "effort": "low", "run_id": self.run_id}
        sup_actor = {"role": "supervisor", "id": "codist.supervisor"}
        disp_obj = {"kind": "dispatch", "id": self.dispatch_id}
        now = now if now is not None else datetime.now(timezone.utc)
        started_at = (now - timedelta(seconds=10)).isoformat()
        self.requested = self.store.append(
            "dispatch.requested", sup_actor, disp_obj,
            {"dispatch_id": self.dispatch_id, "kind": "worker", "target": TARGET, "runner": runner, "timeout_s": 60,
             "worker_type": "code", "artifact_kind": "code", "stage": "build", "fingerprint": "0" * 64,
             "prompt": {"path": "run/p.txt", "sha256": "0" * 64}},
            at=started_at,
        )
        self.store.append("dispatch.started", sup_actor, disp_obj,
                          {"dispatch_id": self.dispatch_id, "runner": runner, "prompt_sha256": "0" * 64},
                          at=started_at)
        self.fixture.add("proposal.raised", {"proposal_id": "worker-proposal", "kind": "continue",
                                             "reason": "review failed", "drawing_id": self.drawing_id,
                                             "task_id": self.task_id}, "proposal", "worker-proposal", role="worker")
        actions = supervisor_reconcile.SupervisorReconcile().plan(
            self.store.verified_events(), envelopes={self.dispatch_id: snap}, inflight={self.dispatch_id: meta},
            reconcile_at=now.isoformat(), defer_early=False,
        )
        action = next(row for row in actions if row.kind == "record_ended")
        self.ended = self.store.append(action.event_type, sup_actor, action.obj, action.payload, at=action.event_at)
        self.proposal_id = self.proposal_key()
        self.assertEqual(self.ended["payload"]["excerpt"]["envelope_path"], envelope_rel)
        return envelope_path, envelope_raw

    def start_custom_inbox_failed(self, dispatch_id, run_id):
        self.wake_path = self.root / supervisor_wake.WAKE_PATH
        self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
        self.drawing_id, self.task_id = TARGET.split("/")
        self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
        self.dispatch_id, self.run_id = dispatch_id, run_id
        custom_inbox = f".codist/runs/{self.run_id}/inbox"
        envelope_rel = f"{custom_inbox}/{self.run_id}.done.json"
        envelope_path = self.root / envelope_rel
        envelope_path.parent.mkdir(parents=True, exist_ok=True)
        envelope_raw = canonical_bytes({
            "dispatch_id": self.dispatch_id, "run_id": self.run_id,
            "terminal_state": "failed", "duration_s": 1.0, "receipt_path": None,
            "report_path": None, "suggested_action": "E_FIELD_OUT_OF_RANGE",
        })
        envelope_path.write_bytes(envelope_raw)
        stat = envelope_path.stat()
        snap = supervisor_reconcile.EnvelopeSnapshot(self.run_id, envelope_rel, envelope_raw, (stat.st_dev, stat.st_ino))
        meta = supervisor_reconcile.InflightMeta(self.dispatch_id, self.run_id, inbox_dir=custom_inbox)
        runner = {"channel": "fake", "provider": "fake", "model": "fake", "effort": "low", "run_id": self.run_id}
        sup_actor = {"role": "supervisor", "id": "codist.supervisor"}
        disp_obj = {"kind": "dispatch", "id": self.dispatch_id}
        now = datetime.now(timezone.utc)
        started_at = (now - timedelta(seconds=10)).isoformat()
        self.requested = self.store.append(
            "dispatch.requested", sup_actor, disp_obj,
            {"dispatch_id": self.dispatch_id, "kind": "worker", "target": TARGET, "runner": runner, "timeout_s": 60,
             "worker_type": "code", "artifact_kind": "code", "stage": "build", "fingerprint": "0" * 64,
             "prompt": {"path": "run/p.txt", "sha256": "0" * 64}},
            at=started_at,
        )
        self.store.append("dispatch.started", sup_actor, disp_obj,
                          {"dispatch_id": self.dispatch_id, "runner": runner, "prompt_sha256": "0" * 64},
                          at=started_at)
        actions = supervisor_reconcile.SupervisorReconcile().plan(
            self.store.verified_events(), envelopes={self.dispatch_id: snap}, inflight={self.dispatch_id: meta},
            reconcile_at=now.isoformat(), defer_early=False,
        )
        action = next(row for row in actions if row.kind == "record_ended")
        self.ended = self.store.append(action.event_type, sup_actor, action.obj, action.payload, at=action.event_at)
        self.proposal_id = self.proposal_key()
        self.assertEqual(self.ended["payload"]["excerpt"]["envelope_path"], envelope_rel)
        return envelope_path, envelope_raw

    def test_custom_inbox_dir_paused_terminal_resumes_and_validates_envelope(self):
        envelope_path, envelope_raw = self.start_custom_inbox_paused("D-custominbox01", "customrun01")
        self.assertEqual(self.cold_tick().get("trigger"), "propose_pending")
        self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], self.proposal_id)

        for unsafe in (f"../escape/{self.run_id}.done.json", f"run/../inbox/{self.run_id}.done.json",
                       f"/abs/inbox/{self.run_id}.done.json", f"~/inbox/{self.run_id}.done.json",
                       "run/inbox/wrong-run.done.json", f"{self.run_id}.done.json"):
            with self.subTest(unsafe_path=unsafe):
                bad_ended = self.ended | {"payload": self.ended["payload"] | {
                    "excerpt": self.ended["payload"]["excerpt"] | {"envelope_path": unsafe},
                }}
                altered = [bad_ended if row == self.ended else row for row in self.store.verified_events()]
                self.assertEqual(self.fold(altered), supervisor_resume.TerminalDisposition("paused"))
                with self.assertRaises(supervisor_resume.TerminalDecisionError):
                    supervisor_resume.terminal_envelope_coordinates(altered, TARGET)

        replacement = envelope_path.with_suffix(".replacement")
        replacement.write_bytes(envelope_raw)
        with self.before_adjudication_lock(lambda: replacement.replace(envelope_path)):
            rejected = self.adjudicate("approved", expect=2)
        self.assertEqual((rejected["code"], rejected["path"]), ("E_FIELD_OUT_OF_RANGE", "/evidence"))
        self.assertFalse(self.events("proposal.decided"))

        envelope_path.unlink()
        self.assertEqual(self.adjudicate("approved", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))

    def test_custom_inbox_dir_granted_resumes_once(self):
        self.start_custom_inbox_paused("D-custominbox02", "customrun02")
        self.assertEqual(self.cold_tick().get("trigger"), "propose_pending")
        self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], self.proposal_id)
        first = self.adjudicate("approved")
        replay = self.adjudicate("approved")
        self.assertTrue(replay["replayed"])
        self.assertEqual(first["committed_events"], replay["committed_events"])
        self.wake_path.unlink()
        self.extra_proposals = ()
        self.include_default_proposal = False
        self.enterContext(patch.object(channel_adapter, "execute", side_effect=self.worker_pause))
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def test_terminal_approval_preserves_a_later_proposal_and_open_risk_note(self):
        self.start_paused()
        self.adjudicate("approved")
        note = self.fixture.add("note.recorded", {"note_id": "open-risk", "kind": "risk", "affects_current": True,
                                                 "text": "operator input required"}, "note", "open-risk", role="worker")
        self.fixture.add("proposal.raised", {"proposal_id": "late-repair", "kind": "repair", "reason": "other issue",
                                             "drawing_id": self.drawing_id, "task_id": self.task_id},
                         "proposal", "late-repair", role="worker")
        self.assertEqual(self.fold().state, "paused")
        self.assertEqual(self.cold_tick()["trigger"], "risk_note")
        self.fixture.add("note.closed", {"note_seq": note["seq"], "disposition": "resolved", "reason": "risk handled"},
                         "note", "open-risk")
        self.assertEqual(self.fold().state, "paused")
        self.assertEqual(self.cold_tick()["trigger"], "propose_pending")
        self.unchanged_old_round(1)

    def test_wrapper_preserves_the_base_signal_order_and_decisions(self):
        self.start_paused()
        events = [self.requested]
        for seq, kind, body in (
            (1, "proposal.raised", {"proposal_id": "explicit", "drawing_id": self.drawing_id, "task_id": self.task_id}),
            (2, "note.recorded", {"kind": "risk", "affects_current": True}),
            (3, "proposal.decided", {"proposal_id": "explicit"}),
            (4, "note.closed", {"note_seq": self.requested["seq"] + 2}),
        ):
            events.append({"seq": self.requested["seq"] + seq, "type": kind, "payload": body,
                           "actor": {"role": "worker" if seq <= 2 else "supervisor"}})
        for length, expected in enumerate(("propose_pending", "propose_pending", "risk_note", None), 2):
            with self.subTest(length=length):
                prefix = events[:length]
                self.assertEqual(supervisor_judge.open_dispatch_signal(prefix, self.requested["seq"], TARGET), expected)
                self.assertEqual(supervisor_resume.open_dispatch_signal(prefix, self.requested), expected)
        qualified = {"proposal_id": "explicit", "task_id": TARGET}
        events[1] = events[1] | {"payload": qualified}
        for length, expected in enumerate(("propose_pending", "propose_pending", "risk_note", None), 2):
            with self.subTest(qualified_length=length):
                self.assertEqual(supervisor_resume.open_dispatch_signal(events[:length], self.requested), expected)
        self.assertEqual(qualified, {"proposal_id": "explicit", "task_id": TARGET})

    def test_later_fully_qualified_repair_blocks_until_decided(self):
        self.start_paused()
        self.adjudicate("approved")
        late = "late-qualified-repair"
        self.fixture.add("proposal.raised", {"proposal_id": late, "kind": "repair", "reason": "other issue",
                                             "task_id": TARGET}, "proposal", late, role="worker")
        self.wake_path.unlink()
        with self.subTest(check="fold"):
            self.assertEqual(self.fold().state, "paused")
        with self.subTest(check="before dispatch"):
            self.assertEqual(self.cold_tick().get("trigger"), "propose_pending")
            self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], late)
        self.unchanged_old_round(1)
        self.fixture.add("proposal.decided", {"proposal_id": late, "decision": "denied", "reason": "handled"},
                         "proposal", late)
        self.wake_path.unlink()
        self.assertEqual(self.fold().state, "granted")
        self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.cold_tick()
        self.unchanged_old_round(2)

    def test_terminal_approval_survives_preemption_but_not_new_activation(self):
        self.start_paused()
        self.adjudicate("approved")
        events = self.store.verified_events()
        decision, = self.events("proposal.decided")
        registered, = self.events("drawing.validated")
        active, = self.events("drawing.activated")
        task, = self.events("task.activated")
        other = "DRW-0900"

        def drawing_registered(drawing, rev):
            return registered | {"object": {"kind": "drawing", "id": drawing, "rev": rev},
                                 "payload": registered["payload"] | {"drawing_id": drawing, "revision": rev}}

        def drawing_event(kind, drawing, rev):
            payload = ({"drawing": {"id": drawing, "rev": rev}} if kind == "drawing.activated"
                       else {"drawing_id": drawing})
            return active | {"type": kind, "actor": registered["actor"] if kind == "drawing.closed" else active["actor"],
                             "object": {"kind": "drawing", "id": drawing, "rev": rev}, "payload": payload}

        other_task = task | {"object": {"kind": "task", "id": f"{other}/{self.task_id}", "rev": 1},
                             "payload": task["payload"] | {"drawing_id": other}}
        preemption = [drawing_registered(other, 1), drawing_event("drawing.activated", other, 1), other_task,
                      drawing_event("drawing.closed", other, 1)]
        reopened = [*preemption, drawing_event("drawing.reopened", other, 1)]
        cases = {
            "ordinary": ([], "granted"),
            "returned": ([*preemption, active], "granted"),
            "still preempted": (preemption[:-1], "paused"),
            "preemptor still open": ([*preemption[:-1], active], "paused"),
            "preemptor reopened": ([*reopened, active], "paused"),
            "reopened preemptor returned": ([*reopened, preemption[-1], active], "granted"),
            "new revision": ([drawing_registered(self.drawing_id, 2), drawing_event("drawing.activated", self.drawing_id, 2), active], "paused"),
            "reopened": ([drawing_event("drawing.closed", self.drawing_id, 1), drawing_event("drawing.reopened", self.drawing_id, 1), active], "paused"),
            "reactivated task": ([task], "paused"),
        }
        for case, (inserted, state) in cases.items():
            with self.subTest(case=case):
                start = decision["seq"]
                extended = [row for row in events if row["seq"] < start] + [
                    row | {"seq": seq} for seq, row in enumerate([*inserted, decision], start)
                ]
                self.assertEqual(self.fold(extended), supervisor_resume.TerminalDisposition(
                    state, self.proposal_id if state == "granted" else None,
                    "dispatch" if state == "granted" else None))

    def leave_pending_approval(self):
        append = type(self.store).append

        def interrupt(store, kind, actor, obj, payload, **kwargs):
            if kind == "proposal.decided":
                raise OSError("simulated interruption after pending write")
            return append(store, kind, actor, obj, payload, **kwargs)

        with patch.object(type(self.store), "append", interrupt):
            self.assertIn("simulated interruption", self.adjudicate("approved", key="pending", expect=3)["message"])
        self.assertFalse(self.events("proposal.decided"))

    def test_pending_approval_cannot_overwrite_a_concurrent_denial(self):
        self.start_paused()
        self.leave_pending_approval()
        self.adjudicate("denied", key="denial")
        with self.subTest(check="recovery"):
            self.assertEqual(self.adjudicate("approved", key="pending", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual([row["payload"]["decision"] for row in self.events("proposal.decided")], ["denied"])
        self.unchanged_old_round(1)

    def prepare_pending_at(self):
        self.start_paused()
        planned_at = max(datetime.fromisoformat(row["at"]) for row in self.store.verified_events())
        with patch.object(supervisor.clock, "utc_now", return_value=planned_at):
            self.leave_pending_approval()
        return planned_at

    def decide_worker_proposal_at(self, at):
        return self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"},
                                 {"kind": "proposal", "id": "worker-proposal"},
                                 {"proposal_id": "worker-proposal", "decision": "approved", "reason": "standalone ruling"},
                                 at=at.isoformat())

    def assert_pending_replanned(self, *, fact_delay):
        planned_at = self.prepare_pending_at()
        fact_at = planned_at + timedelta(seconds=fact_delay)
        fact = self.decide_worker_proposal_at(fact_at)
        if fact_delay:
            self.assert_early_ruling_rejected(planned_at, "pending")
        with patch.object(supervisor.clock, "utc_now", return_value=fact_at):
            result = self.adjudicate("approved", key="pending")
            replay = self.adjudicate("approved", key="pending")
        committed, = result["committed_events"]
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["committed_events"], [committed])
        self.assertEqual(self.events("proposal.decided"), [fact, committed])
        self.assertEqual(datetime.fromisoformat(committed["at"]), fact_at)
        self.assertEqual(result["ops_entry"]["at"], supervisor_loop._format_iso(fact_at))
        self.assertEqual(result["ops_entry"]["data"]["snapshot"]["ledger_seq"], fact["seq"])
        self.assertEqual(result["record"]["snapshot"]["ledger_seq"], fact["seq"])
        if fact_delay:
            visible = supervisor_resume.aware_events_up_to(self.store.verified_events(), planned_at)
            self.assertNotIn(committed, visible)
            self.assertEqual(self.fold(visible).state, "paused")
        self.unchanged_old_round(1)

    def test_pending_terminal_ruling_replans_after_newer_causal_fact(self):
        self.assert_pending_replanned(fact_delay=3)

    def test_pending_terminal_ruling_replans_for_causal_fact_at_planned_time(self):
        self.assert_pending_replanned(fact_delay=0)

    def test_pending_terminal_ruling_with_only_unrelated_fact_keeps_planned_time(self):
        planned_at = self.prepare_pending_at()
        later = planned_at + timedelta(seconds=3)
        prior = supervisor._read_journal(self.root, "pending")
        with patch.object(supervisor.clock, "utc_now", return_value=later):
            self.unrelated_decision()
            result = self.adjudicate("approved", key="pending")
        committed, = result["committed_events"]
        self.assertTrue(result["replayed"])
        self.assertEqual(committed["at"], prior["planned"][0]["at"])
        self.assertEqual(result["ops_entry"]["at"], supervisor_loop._format_iso(planned_at))
        self.assertEqual(result["record"]["snapshot"], prior["result_base"]["record"]["snapshot"])

    def test_pending_terminal_replan_denial_leaves_pending_and_ledger_unchanged(self):
        planned_at = self.prepare_pending_at()
        fact = self.decide_worker_proposal_at(planned_at + timedelta(seconds=3))
        journal_path = self.root / "run" / "supervisor" / supervisor._adj_name("pending")
        pending_bytes, ledger_bytes = journal_path.read_bytes(), self.store.path.read_bytes()
        evaluate = supervisor_authority.AuthorityPolicy.evaluate

        def deny_on_new_fact(policy, request, *, events, now):
            self.assertIn(fact, events)
            self.assertGreaterEqual(now, datetime.fromisoformat(fact["at"]))
            decision = evaluate(policy, request, events=events, now=now)
            return replace(decision, allowed=False, error_code=supervisor_authority.SCOPE_FROZEN)

        self.assert_early_ruling_rejected(planned_at, "pending")
        with patch.object(supervisor.clock, "utc_now", return_value=datetime.fromisoformat(fact["at"])), patch.object(
                supervisor_authority.AuthorityPolicy, "evaluate", deny_on_new_fact):
            rejected = self.adjudicate("approved", key="pending", expect=2)
        self.assertEqual((rejected["code"], rejected["kind"], rejected["path"]),
                         ("E_FIELD_OUT_OF_RANGE", "conflict", "/journal"))
        self.assertEqual(journal_path.read_bytes(), pending_bytes)
        self.assertEqual(self.store.path.read_bytes(), ledger_bytes)
        self.unchanged_old_round(1)

    def test_pending_terminal_ruling_replans_and_rejects_task_switch(self):
        planned_at = self.prepare_pending_at()
        switch_at = planned_at + timedelta(seconds=3)
        self.activate_other_task_at(switch_at)
        journal_path = self.root / "run" / "supervisor" / supervisor._adj_name("pending")
        pending_before, ledger_before = journal_path.read_bytes(), self.store.path.read_bytes()
        recorder = supervisor_authority.AdjudicationRecorder
        with patch.object(supervisor.clock, "utc_now", return_value=planned_at), patch.object(
                recorder, "plan", autospec=True, side_effect=recorder.plan) as plan:
            rejected = self.adjudicate("approved", key="pending", expect=2)
        plan.assert_called_once()
        self.assertEqual(plan.call_args.kwargs["now"], planned_at)
        self.assertIn("ledger_segment", plan.call_args.kwargs)
        self.assertEqual(journal_path.read_bytes(), pending_before)
        self.assertEqual(self.store.path.read_bytes(), ledger_before)
        with patch.object(supervisor.clock, "utc_now", return_value=switch_at), patch.object(
                recorder, "plan", autospec=True, side_effect=recorder.plan) as plan:
            late = self.adjudicate("approved", key="pending", expect=2)
        plan.assert_called_once()
        self.assertEqual(plan.call_args.kwargs["now"], switch_at)
        self.assertEqual(late["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(journal_path.read_bytes(), pending_before)
        self.assertEqual(self.store.path.read_bytes(), ledger_before)
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def test_initial_approval_sees_denial_committed_after_its_clock_read(self):
        self.start_paused()
        self.assert_later_denial_blocks_approval("first-approval")

    def test_initial_approval_cannot_overwrite_a_legacy_denial(self):
        self.start_paused()
        self.assert_legacy_denial_blocks_approval("first-approval")

    def test_pending_approval_cannot_overwrite_a_legacy_denial(self):
        self.start_paused()
        self.leave_pending_approval()
        self.assert_legacy_denial_blocks_approval("pending")

    def assert_legacy_denial_blocks_approval(self, key):
        with patch.object(ledger_store, "validate_append_at"):
            denial = self.store.append(
                "proposal.decided", {"role": "supervisor", "id": "offline"},
                {"kind": "proposal", "id": self.proposal_id},
                {"proposal_id": self.proposal_id, "decision": "denied", "reason": "legacy ruling"},
                at="2000-01-01T12:00:00",
            )
        self.assertEqual(self.fold(self.store.verified_events()).state, "denied")
        with self.subTest(check="adjudication"):
            self.assertEqual(self.adjudicate("approved", key=key, expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.events("proposal.decided"), [denial])
        self.unchanged_old_round(1)

    def test_terminal_commit_time_requires_timezone_and_covers_full_prefix(self):
        observed = datetime.fromisoformat("2026-12-04T16:00:00+00:00")
        for bad in ("2099-01-01T00:00:00", "2099-01-01", "invalid", 123, None):
            with self.subTest(bad_at=bad):
                with self.assertRaises(supervisor_resume.TerminalDecisionError):
                    supervisor_resume.terminal_commit_time([{"at": bad}], observed)
                for cutoff in (observed, None):
                    with self.assertRaises(supervisor_resume.TerminalDecisionError):
                        supervisor_resume.aware_events_up_to([{"at": bad}], cutoff)
        with self.assertRaises(supervisor_resume.TerminalDecisionError):
            supervisor_resume.terminal_commit_time([], datetime(2026, 12, 4, 16, 0, 0))
        with self.assertRaises(supervisor_resume.TerminalDecisionError):
            supervisor_resume.aware_events_up_to([], datetime(2026, 12, 4, 16, 0, 0))
        events = [{"at": "2026-12-04T19:00:00+02:00"}, {"at": "2026-12-04T16:30:00Z"}]
        self.assertEqual(supervisor_resume.terminal_commit_time([], observed), observed)
        self.assertEqual(supervisor_resume.aware_events_up_to([], observed), [])
        self.assertEqual(supervisor_resume.terminal_commit_time(events, observed), observed)
        self.assertEqual(supervisor_resume.aware_events_up_to(events, observed + timedelta(minutes=30)), [])
        self.assertEqual(supervisor_resume.aware_events_up_to(events, observed + timedelta(hours=1)), events)

    def test_pending_approval_sees_denial_committed_after_its_clock_read(self):
        self.start_paused()
        self.leave_pending_approval()
        self.assert_later_denial_blocks_approval("pending")

    def add_legacy_note(self):
        with patch.object(ledger_store, "validate_append_at"):
            self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                              {"kind": "note", "id": "legacy-risk"},
                              {"note_id": "legacy-risk", "kind": "risk", "affects_current": False,
                               "text": "unrelated legacy note"}, at="2000-01-01T12:00:00")

    def run_cli(self, args):
        with patch.dict(os.environ, getattr(self, "lease_env", {})), redirect_stdout(out := io.StringIO()), redirect_stderr(err := io.StringIO()):
            code = supervisor.main(args)
        return code, out.getvalue(), err.getvalue()

    def test_naive_event_timestamp_rejected_consistently_across_entrypoints(self):
        self.start_paused()
        self.add_legacy_note()
        rejected = self.adjudicate("approved", key="initial-with-naive", expect=2)
        self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))
        self.wake_path.unlink()
        code, _, err = self.run_cli(["run", "--root", str(self.root), "--max-ticks", "1", "--json"])
        self.assertEqual(code, 2, err)
        self.assertIn("E_FIELD_OUT_OF_RANGE", err)
        code, _, err = self.run_cli(["dry-run", "--root", str(self.root), "--ticks", "1", "--json"])
        self.assertEqual(code, 2, err)
        self.assertIn("E_FIELD_OUT_OF_RANGE", err)
        self.unchanged_old_round(1)

    def test_pending_approval_rejects_naive_event_timestamp(self):
        self.start_paused()
        self.leave_pending_approval()
        self.add_legacy_note()
        events = self.store.verified_events()
        entry = supervisor._read_journal(self.root, "pending")
        with self.assertRaises(supervisor_authority.AuthorityError) as journal_err:
            supervisor_authority.verify_journal_entry(entry, events=events, head_seq=events[-1]["seq"],
                                                      idempotency_key="pending")
        self.assertEqual((journal_err.exception.code, journal_err.exception.path), ("E_FIELD_OUT_OF_RANGE", "/journal"))
        rejected = self.adjudicate("approved", key="pending", expect=2)
        self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def test_clock_lagged_aware_prefix_recovers_and_dispatches(self):
        self.start_paused()
        t0 = datetime.now(timezone.utc)
        ahead_iso = (t0 + timedelta(minutes=30)).astimezone(timezone(timedelta(hours=2))).isoformat()
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "ahead-aware-note"},
                          {"note_id": "ahead-aware-note", "kind": "risk", "affects_current": False,
                           "text": "aware timestamp ahead of request clock"}, at=ahead_iso)
        self.assertEqual(supervisor_resume.terminal_commit_time(self.store.verified_events(), t0, TARGET), t0)
        with patch.object(supervisor.clock, "utc_now", return_value=t0):
            result = self.adjudicate("approved", key="clock-lagged-aware")
            replay = self.adjudicate("approved", key="clock-lagged-aware")
        self.assertTrue(replay["replayed"])
        self.assertEqual(self.events("proposal.decided"), result["committed_events"])
        self.assertEqual(datetime.fromisoformat(result["committed_events"][0]["at"]), t0)
        visible_t0 = supervisor_resume.aware_events_up_to(self.store.verified_events(), t0)
        self.assertNotIn(result["committed_events"][0], visible_t0)
        self.assertEqual(self.fold(visible_t0).state, "paused")
        self.assertEqual(self.fold(supervisor_resume.aware_events_up_to(
            self.store.verified_events(), datetime.fromisoformat(ahead_iso))).state, "granted")
        self.wake_path.unlink()
        with patch.object(supervisor.clock, "utc_now", return_value=t0 + timedelta(hours=1)):
            self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def assert_later_denial_blocks_approval(self, key):
        t0 = datetime.now(timezone.utc)
        t1 = t0 + timedelta(seconds=1)

        def commit_denial():
            with patch.object(supervisor.clock, "utc_now", return_value=t1):
                self.adjudicate("denied", key="denial")

        with patch.object(supervisor.clock, "utc_now", return_value=t0), self.before_adjudication_lock(commit_denial):
            self.assertEqual(self.adjudicate("approved", key=key, expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        denial, = self.events("proposal.decided")
        self.assertEqual(denial["payload"]["decision"], "denied")
        self.assertEqual(datetime.fromisoformat(denial["at"]), t1)
        self.unchanged_old_round(1)

    def test_pending_with_a_landed_decision_replays_the_same_event(self):
        self.start_paused()
        write_journal = supervisor._write_journal

        def interrupt(root, key, entry):
            if entry["state"] == "committed":
                raise OSError("simulated interruption after ledger append")
            return write_journal(root, key, entry)

        with patch.object(supervisor, "_write_journal", interrupt):
            self.assertIn("simulated interruption", self.adjudicate("approved", key="landed", expect=3)["message"])
        original, = self.events("proposal.decided")
        recovered = self.adjudicate("approved", key="landed")
        self.assertTrue(recovered["replayed"])
        self.assertEqual(recovered["committed_events"], [original])
        self.assertEqual(self.events("proposal.decided"), [original])
        self.unchanged_old_round(1)

    def test_ordinary_proposal_id_may_start_with_terminal(self):
        self.start_paused()
        authority = supervisor_authority
        request = authority.AuthorityRequest("prd_sign", "operator", "offline", "PRD-0001", "confirm")
        excerpt = self.ended["payload"]["excerpt"]
        recorder = authority.AdjudicationRecorder()
        kwargs = {"events": self.store.verified_events(), "now": datetime.now(timezone.utc),
                  "evidence": [authority.EvidenceRef(excerpt["envelope_path"], excerpt["envelope_sha256"])]}
        record = recorder.plan(request, proposal_id="terminal:manual", **kwargs)
        self.assertEqual([event.payload["proposal_id"] for event in record.ledger_events], ["terminal:manual"])
        with self.assertRaisesRegex(authority.AuthorityError, "terminal_resume"):
            recorder.plan(request, proposal_id=self.proposal_id, **kwargs)

    def test_unrelated_future_events_do_not_delay_next_tick_dispatch(self):
        self.start_paused()
        t0 = datetime.now(timezone.utc)
        ahead_iso = (t0 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "ahead-4s-note"},
                          {"note_id": "ahead-4s-note", "kind": "risk", "affects_current": False,
                           "text": "unrelated future note within doctor tolerance"}, at=ahead_iso)
        other_pid = supervisor_resume.terminal_proposal_id(*self.coordinates()[:-1], "T02")
        self.store.append("proposal.raised", {"role": "worker", "id": "offline"},
                          {"kind": "proposal", "id": "t02-future-prop"},
                          {"proposal_id": "t02-future-prop", "kind": "continue", "reason": "other task",
                           "drawing_id": self.drawing_id, "task_id": "T02"}, at=ahead_iso)
        self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"},
                          {"kind": "proposal", "id": other_pid},
                          {"proposal_id": other_pid, "decision": "approved", "reason": "other task"}, at=ahead_iso)
        with patch.object(supervisor.clock, "utc_now", return_value=t0):
            result = self.adjudicate("approved", key="unrelated-future-4s")
            self.assertEqual(datetime.fromisoformat(result["committed_events"][0]["at"]), t0)
            self.assertEqual(self.fold(supervisor_resume.aware_events_up_to(self.store.verified_events(), t0)).state, "paused")
            self.wake_path.unlink()
            self.assertNotEqual(self.cold_tick()["action"], "dispatch")
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        with patch.object(supervisor.clock, "utc_now", return_value=datetime.fromisoformat(ahead_iso)):
            self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def test_clock_lagged_terminal_chain_clamps_to_chain_and_dispatches(self):
        t0 = datetime.now(timezone.utc)
        t_chain = (t0 + timedelta(seconds=3)).astimezone(timezone(timedelta(hours=2)))
        t_unrelated = (t0 + timedelta(seconds=7)).astimezone(timezone(timedelta(hours=2)))
        with patch.object(supervisor.clock, "utc_now", return_value=t_chain), \
                patch.object(ledger_store.clock, "utc_now", return_value=t_chain):
            self.start_paused()
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "ahead-7s-note"},
                          {"note_id": "ahead-7s-note", "kind": "risk", "affects_current": False,
                           "text": "unrelated note ahead of terminal chain"}, at=t_unrelated.isoformat())
        self.assert_early_ruling_rejected(t0, "lagged-terminal-chain")
        with patch.object(supervisor.clock, "utc_now", return_value=t_chain):
            result = self.adjudicate("approved", key="lagged-terminal-chain")
            replay = self.adjudicate("approved", key="lagged-terminal-chain")
        self.assertTrue(replay["replayed"])
        self.assertEqual(replay["committed_events"], result["committed_events"])
        self.assertEqual(datetime.fromisoformat(result["committed_events"][0]["at"]), t_chain)
        self.assertEqual(result["record"]["snapshot"]["ledger_seq"], self.ended["seq"])
        self.wake_path.unlink()
        self.assertEqual(self.fold(supervisor_resume.aware_events_up_to(self.store.verified_events(), t_chain)).state, "paused")
        with patch.object(supervisor.clock, "utc_now", return_value=t_unrelated):
            self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def test_ordinary_adjudication_replays_across_naive_event_positions(self):
        auth = "operator@2026-12-05T00:00+08:00:prd-sign-ok"
        for position in ("mid_naive", "tail_naive", "mid_future", "tail_future", "post_commit_naive"):
            with self.subTest(position=position):
                self.tearDown()
                self.setUp()
                self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
                self.fixture.add("grant.recorded", {"authorization": auth, "reason": "prd sign grant",
                                                    "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                                                    "expires_at": "2099-12-31T23:59:59+00:00"},
                                 "prd", "PRD-0001")
                ev_rel = "dispatch/prd-evidence.txt"
                (self.root / ev_rel).parent.mkdir(parents=True, exist_ok=True)
                (self.root / ev_rel).write_text("prd sign evidence\n", encoding="utf-8")
                if position in {"mid_naive", "tail_naive"}:
                    self.add_legacy_note()
                if position in {"mid_future", "tail_future"}:
                    ahead = datetime.now(timezone.utc) + timedelta(minutes=1)
                    self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                                      {"kind": "note", "id": "future-risk"},
                                      {"note_id": "future-risk", "kind": "risk", "affects_current": False, "text": "future"},
                                      at=ahead.isoformat())
                if position in {"mid_naive", "mid_future"}:
                    self.fixture.add("note.recorded", {"note_id": "aware-after-barrier", "kind": "risk",
                                                       "affects_current": False, "text": "aware"},
                                     "note", "aware-after-barrier", role="worker")
                req_path = self.fixture.put(f"ordinary-{position}.json", {
                    "request": {"action": "prd_sign", "target": "PRD-0001", "reason": "ordinary ruling",
                                "authorization": auth},
                    "evidence_paths": [ev_rel],
                })
                key = f"ordinary-{position}"
                args = ["adjudicate", "--root", str(self.root), "--request-file", str(req_path),
                        "--idempotency-key", key, "--json"]
                before = self.store.path.read_bytes()
                code1, out1, err1 = self.run_cli(args)
                if position in {"mid_naive", "tail_naive"}:
                    self.assertEqual(code1, 2, (out1, err1))
                    error = json.loads(err1)
                    self.assertEqual((error["code"], error["path"], error["message"]),
                                     ("E_FIELD_OUT_OF_RANGE", "/ledger/at", "ledger event timestamp must include timezone"))
                    self.assertEqual(self.store.path.read_bytes(), before)
                    self.assertIsNone(supervisor._read_journal(self.root, key))
                    continue
                self.assertEqual(code1, 0, (out1, err1))
                first = json.loads(out1)
                self.assertFalse(first["replayed"])
                if position in {"mid_future", "tail_future"}:
                    journal = supervisor._read_journal(self.root, key)
                    self.assertLess(first["record"]["snapshot"]["ledger_seq"], journal["base_seq"])
                elif position == "post_commit_naive":
                    self.add_legacy_note()
                code2, out2, err2 = self.run_cli(args)
                self.assertEqual(code2, 0, (out2, err2))
                replay = json.loads(out2)
                self.assertTrue(replay["replayed"])
                self.assertEqual(replay["committed_events"], first["committed_events"])

        with self.subTest(position="terminal_committed_post_naive"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            self.start_paused()
            first = self.adjudicate("approved", key="term-post-naive")
            self.add_legacy_note()
            replay = self.adjudicate("approved", key="term-post-naive")
            self.assertTrue(replay["replayed"])
            self.assertEqual(replay["committed_events"], first["committed_events"])

    def test_wake_packet_evidence_adjudicates_directly_on_cold_and_continuous_ticks(self):
        with self.subTest(mode="cold_start"):
            self.start_paused()
            wake = json.loads(self.wake_path.read_bytes())
            self.assertEqual(wake["proposal_id"], self.proposal_id)
            self.assertEqual(wake["evidence"], [self.ended["payload"]["excerpt"]["envelope_path"]])
            res = self.adjudicate("approved", proposal_id=wake["proposal_id"], evidence_paths=wake["evidence"])
            self.assertEqual(len(res["committed_events"]), 1)
            self.assertEqual(self.fold().state, "granted")

        with self.subTest(mode="continuous_multi_tick"):
            self.tearDown()
            self.setUp()
            self.now = datetime.now(timezone.utc)
            self.extra_proposals = ()
            self.include_default_proposal = True
            self.wake_path = self.root / supervisor_wake.WAKE_PATH
            self.enterContext(patch.object(channel_adapter, "execute", side_effect=self.worker_pause))
            self.service()
            self.assertEqual(self.tick()["action"], "dispatch")
            self.wake.active.future.result()
            self.assertTrue(self.wake.active.future.done())
            stopped = self.tick()
            self.assertEqual(stopped.get("trigger"), "propose_pending", stopped)
            self.requested, = self.events("dispatch.requested")
            self.ended, = self.events("dispatch.ended")
            self.dispatch_id = self.requested["payload"]["dispatch_id"]
            self.run_id = self.requested["payload"]["runner"]["run_id"]
            self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
            self.drawing_id, self.task_id = TARGET.split("/")
            self.proposal_id = self.proposal_key()
            wake = json.loads(self.wake_path.read_bytes())
            self.assertEqual(wake["proposal_id"], self.proposal_id)
            self.assertEqual(wake["evidence"], [self.ended["payload"]["excerpt"]["envelope_path"]])
            self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
            self.assert_early_ruling_rejected(datetime.fromisoformat(self.ended["at"]) - timedelta(microseconds=1), "before-terminal",
                                              proposal_id=wake["proposal_id"], evidence_paths=wake["evidence"])
            with patch.object(supervisor.clock, "utc_now", return_value=self.now):
                res = self.adjudicate("approved", proposal_id=wake["proposal_id"], evidence_paths=wake["evidence"])
            self.assertEqual(len(res["committed_events"]), 1)
            self.assertEqual(self.fold().state, "granted")

    def test_direct_plan_rejects_premature_clock_before_terminal_chain(self):
        self.start_custom_inbox_paused("D-premature01", "prematurerun01")
        authority = supervisor_authority
        recorder = authority.AdjudicationRecorder()
        req = authority.AuthorityRequest("terminal_resume", "supervisor", "offline", TARGET, "direct plan")
        excerpt = self.ended["payload"]["excerpt"]
        evidence = [authority.EvidenceRef(excerpt["envelope_path"], excerpt["envelope_sha256"])]
        req_at = datetime.fromisoformat(self.requested["at"])
        ended_at = datetime.fromisoformat(self.ended["at"])
        mid_now = req_at + (ended_at - req_at) / 2
        self.assertLess(req_at, mid_now)
        self.assertLess(mid_now, ended_at)
        with self.subTest(case="before_ended"):
            with self.assertRaises(authority.AuthorityError) as caught:
                recorder.plan(req, events=self.store.verified_events(), now=mid_now, evidence=evidence,
                              proposal_id=self.proposal_id, proposal_decision="approved")
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")

        ahead_note_at = (ended_at + timedelta(minutes=30)).isoformat()
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "direct-plan-future-note"},
                          {"note_id": "direct-plan-future-note", "kind": "risk", "affects_current": False,
                           "text": "unrelated future note"}, at=ahead_note_at)
        with self.subTest(case="at_ended_with_unrelated_future_note"):
            rec = recorder.plan(req, events=self.store.verified_events(), now=ended_at, evidence=evidence,
                                proposal_id=self.proposal_id, proposal_decision="approved")
            self.assertTrue(rec.allowed)
            self.assertEqual(rec.snapshot.ledger_seq, self.ended["seq"])

        later_denial_at = (ended_at + timedelta(seconds=20)).isoformat()
        self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"},
                          {"kind": "proposal", "id": self.proposal_id},
                          {"proposal_id": self.proposal_id, "decision": "denied", "reason": "later denial"},
                          at=later_denial_at)
        with self.subTest(case="before_later_denial"):
            with self.assertRaises(authority.AuthorityError) as caught:
                recorder.plan(req, events=self.store.verified_events(), now=ended_at + timedelta(seconds=10),
                              evidence=evidence, proposal_id=self.proposal_id, proposal_decision="approved")
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_terminal_commit_time_scopes_to_target_causal_chain(self):
        self.start_paused()
        base = self.store.verified_events()
        t0 = max(datetime.fromisoformat(row["at"]) for row in base) + timedelta(seconds=5)
        t_plus = t0 + timedelta(seconds=10)
        t_plus_iso = t_plus.astimezone(timezone(timedelta(hours=2))).isoformat()
        next_seq = base[-1]["seq"] + 1
        task_switch = {"seq": next_seq + 1, "type": "task.activated", "at": t_plus_iso,
                       "actor": {"role": "supervisor", "id": "s"},
                       "object": {"kind": "task", "id": f"{self.drawing_id}/T02", "rev": self.pin.revision},
                       "payload": {"drawing_id": self.drawing_id, "task_id": "T02"}}
        unrelated = [
            {"seq": next_seq, "type": "note.recorded", "at": t_plus_iso, "actor": {"role": "worker", "id": "w"},
             "object": {"kind": "note", "id": "n1"}, "payload": {"note_id": "n1", "kind": "risk", "affects_current": False}},
            task_switch | {"object": task_switch["object"] | {"rev": self.pin.revision + 1}},
            {"seq": next_seq + 2, "type": "task.activated", "at": t_plus_iso, "actor": {"role": "supervisor", "id": "s"},
             "object": {"kind": "task", "id": "DRW-0900/T01"}, "payload": {"task_id": "T01"}},
            {"seq": next_seq + 3, "type": "dispatch.requested", "at": t_plus_iso, "actor": {"role": "supervisor", "id": "s"},
             "object": {"kind": "dispatch", "id": "D-other-task"},
             "payload": {"dispatch_id": "D-other-task", "kind": "worker", "target": f"{self.drawing_id}/T02",
                         "runner": {"run_id": "other-run"}}},
            {"seq": next_seq + 4, "type": "proposal.decided", "at": t_plus_iso, "actor": {"role": "supervisor", "id": "s"},
             "object": {"kind": "proposal", "id": "other-prop"}, "payload": {"proposal_id": "other-prop", "decision": "approved"}},
            {"seq": next_seq + 5, "type": "drawing.validated", "at": t_plus_iso, "actor": {"role": "validator", "id": "v"},
             "object": {"kind": "drawing", "id": "DRW-0900", "rev": 1},
             "payload": {"drawing_id": "DRW-0900", "revision": 1, "drawing_hash": "0" * 64}},
        ]
        unrelated_history = [*base, *unrelated]
        projection = supervisor_resume.projection
        self.assertEqual(supervisor_resume.aware_events_up_to(unrelated_history, t0), base)
        self.assertFalse(projection.terminal_suffix_conflicts(unrelated_history, base, TARGET))
        self.assertEqual(supervisor_resume.terminal_commit_time(unrelated_history, t0, TARGET), t0)

        causal_variants = {
            "drawing": [row | {"at": t_plus_iso} if row["type"] == "drawing.activated" else row for row in base],
            "preemptor_validated": [*base,
                                    {"seq": next_seq, "type": "drawing.validated", "at": t_plus_iso,
                                     "actor": {"role": "validator", "id": "v"},
                                     "object": {"kind": "drawing", "id": "DRW-0900", "rev": 1},
                                     "payload": {"drawing_id": "DRW-0900", "revision": 1, "drawing_hash": "0" * 64}},
                                    {"seq": next_seq + 1, "type": "drawing.activated", "at": t0.isoformat(),
                                     "actor": {"role": "supervisor", "id": "s"},
                                     "object": {"kind": "drawing", "id": "DRW-0900", "rev": 1},
                                     "payload": {"drawing": {"id": "DRW-0900", "rev": 1}}}],
            "task": [row | {"at": t_plus_iso} if row["type"] == "task.activated" else row for row in base],
            "task_switch": [*base, task_switch],
            "dispatch": [row | {"at": t_plus_iso} if row["seq"] == self.ended["seq"] else row for row in base],
            "successor_request": [*base, self.requested | {"seq": next_seq, "at": t_plus_iso,
                                  "payload": self.requested["payload"] | {"dispatch_id": "D-successor"}}],
            "interval_proposal": [row | {"at": t_plus_iso} if row["type"] == "proposal.raised" else row for row in base],
            "matched_decision": [*base, {"seq": next_seq, "type": "proposal.decided", "at": t_plus_iso,
                                         "actor": {"role": "supervisor", "id": "s"},
                                         "object": {"kind": "proposal", "id": self.proposal_id},
                                         "payload": {"proposal_id": self.proposal_id, "decision": "denied"}}],
        }
        for label, events in causal_variants.items():
            with self.subTest(causal=label):
                first_future = next(i for i, row in enumerate(events) if row["at"] == t_plus_iso)
                early = supervisor_resume.aware_events_up_to(events, t0)
                self.assertEqual(early, events[:first_future])
                self.assertTrue(projection.terminal_suffix_conflicts(events, early, TARGET))
                self.assertEqual(supervisor_resume.terminal_commit_time(events, t0, TARGET), t0)
                later = supervisor_resume.aware_events_up_to(events, t_plus)
                self.assertEqual(later, events)
                self.assertFalse(projection.terminal_suffix_conflicts(events, later, TARGET))
                self.assertEqual(supervisor_resume.terminal_commit_time(events, t_plus, TARGET), t_plus)

    def activate_other_task_at(self, at):
        return self.store.append("task.activated", {"role": "supervisor", "id": "offline"},
                                 {"kind": "task", "id": f"{self.drawing_id}/T02", "rev": self.pin.revision},
                                 {"drawing_id": self.drawing_id, "task_id": "T02"}, at=at.isoformat())

    def test_same_drawing_task_switch_rejects_stale_terminal_approval(self):
        self.start_paused()
        base = max(datetime.fromisoformat(row["at"]) for row in self.store.verified_events())
        switch_at = base + timedelta(seconds=3)
        with patch.object(supervisor.clock, "utc_now", return_value=base), patch.object(
                ledger_store.clock, "utc_now", return_value=base):
            switch = self.activate_other_task_at(switch_at)
            before = self.store.path.read_bytes()
            rejected = self.adjudicate("approved", key="stale-task", expect=2)
        self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
        events = self.store.verified_events()
        self.assertIn(switch["seq"], supervisor_resume.terminal_causal_seqs(events, TARGET))
        self.assertNotIn(switch, supervisor_resume.aware_events_up_to(events, base))
        self.assertEqual(supervisor_resume.terminal_commit_time(events, base, TARGET), base)
        self.assertEqual(supervisor_resume.terminal_commit_time(events, switch_at, TARGET), switch_at)
        with patch.object(supervisor.clock, "utc_now", return_value=switch_at):
            self.assertEqual(self.adjudicate("approved", key="stale-task", expect=2)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)

    def test_prior_same_name_round_does_not_delay_terminal_approval(self):
        base = datetime.now(timezone.utc)
        later = base + timedelta(seconds=4)
        actor = {"role": "supervisor", "id": "offline"}
        old_id = "D-old-round"
        obj = {"kind": "dispatch", "id": old_id}
        runner = {"channel": "fake", "provider": "fake", "model": "fake", "effort": "low", "run_id": "oldrun01"}
        with patch.object(supervisor.clock, "utc_now", return_value=base), patch.object(
                ledger_store.clock, "utc_now", return_value=base):
            self.store.append("dispatch.requested", actor, obj,
                              {"dispatch_id": old_id, "kind": "worker", "target": TARGET, "runner": runner,
                               "timeout_s": 60, "worker_type": "code", "artifact_kind": "code", "stage": "build",
                               "fingerprint": "0" * 64, "prompt": {"path": "run/p.txt", "sha256": "0" * 64}},
                              at=later.isoformat())
            self.store.append("dispatch.started", actor, obj, {"dispatch_id": old_id, "runner": runner,
                              "prompt_sha256": "0" * 64}, at=later.isoformat())
            self.store.append("dispatch.reconciled", actor, obj,
                              {"dispatch_id": old_id, "reason": "supervisor_interrupted"}, at=later.isoformat())
            self.start_custom_inbox_paused("D-current-round", "currentrun01", now=base)
        self.assert_early_ruling_rejected(base, "ignore-prior-round")
        causal = supervisor_resume.terminal_causal_seqs(self.store.verified_events(), TARGET, observed_at=later)
        self.assertTrue(causal.isdisjoint(row["seq"] for row in self.events(
            "dispatch.requested", "dispatch.started", "dispatch.reconciled") if row["object"] == obj))
        with patch.object(supervisor.clock, "utc_now", return_value=later):
            ruling = self.adjudicate("approved", key="ignore-prior-round")
            self.assertEqual(datetime.fromisoformat(ruling["committed_events"][0]["at"]), later)
            with patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(
                    True, "succeeded", exit_code=0)):
                self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(3)

    def test_pre_activation_same_name_history_is_outside_terminal_chain(self):
        self.start_paused()
        events = self.store.verified_events()
        base = max(datetime.fromisoformat(row["at"]) for row in events)
        later = (base + timedelta(seconds=4)).isoformat()
        activation, = self.events("task.activated")
        registration, = self.events("drawing.validated")
        other_rev = self.pin.revision + 1
        other_registration = registration | {"object": registration["object"] | {"rev": other_rev},
                                              "payload": registration["payload"] | {"revision": other_rev}}
        old_request = self.requested | {"at": later, "object": {"kind": "dispatch", "id": "D-old-request"},
                                       "payload": self.requested["payload"] | {"dispatch_id": "D-old-request"}}
        old_task_fact = activation | {"type": "task.accepted", "at": later}
        other_revision_fact = old_task_fact | {"object": activation["object"] | {"rev": other_rev}}
        index = next(i for i, row in enumerate(events) if row == activation)
        for label, facts, after_activation in (
                ("old dispatch", [old_request], False), ("old task", [old_task_fact], False),
                ("other revision", [other_registration, other_revision_fact], True)):
            with self.subTest(label=label):
                split = index + int(after_activation)
                history = [*events[:split], *facts, *events[split:]]
                history = [row | {"seq": seq} for seq, row in enumerate(history, 1)]
                causal = supervisor_resume.terminal_causal_seqs(history, TARGET)
                self.assertNotIn(split + len(facts), causal)
                self.assertEqual(supervisor_resume.terminal_commit_time(history, base, TARGET), base)

    def test_settled_pre_request_proposal_does_not_delay_terminal_approval(self):
        base = datetime.now(timezone.utc)
        later = (base + timedelta(seconds=4)).isoformat()
        drawing, task = TARGET.split("/")
        obj = {"kind": "proposal", "id": "old-continue"}
        self.store.append("proposal.raised", {"role": "worker", "id": "offline"}, obj,
                          {"proposal_id": obj["id"], "kind": "continue", "reason": "old round",
                           "drawing_id": drawing, "task_id": task}, at=later)
        self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"}, obj,
                          {"proposal_id": obj["id"], "decision": "approved", "reason": "old ruling"}, at=later)
        with patch.object(supervisor.clock, "utc_now", return_value=base), patch.object(
                ledger_store.clock, "utc_now", return_value=base):
            self.start_custom_inbox_paused("D-settled", "settled-run", now=base)
            self.enterContext(patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(
                True, "succeeded", exit_code=0)))
            at = max(datetime.fromisoformat(row["at"]) for row in self.store.verified_events()
                     if row["object"] != obj)
            self.assertLessEqual(at, base)
            self.assertLess(base, datetime.fromisoformat(later))
        self.assert_early_ruling_rejected(base, "ignore-settled-proposal")
        later_at = datetime.fromisoformat(later)
        causal = supervisor_resume.terminal_causal_seqs(self.store.verified_events(), TARGET, observed_at=later_at)
        self.assertTrue(causal.isdisjoint(row["seq"] for row in self.store.verified_events() if row["object"] == obj))
        with patch.object(supervisor.clock, "utc_now", return_value=later_at):
            ruling = self.adjudicate("approved", key="ignore-settled-proposal")
            self.assertEqual(datetime.fromisoformat(ruling["committed_events"][0]["at"]), later_at)
            self.wake_path.unlink(missing_ok=True)
            self.assertEqual(self.cold_tick()["action"], "dispatch")
        self.unchanged_old_round(2)

    def tick_visible(self, at):
        self.now = at
        events = supervisor_resume.aware_events_up_to(self.store.verified_events(), at)
        return self.wake.tick(at, events, drawing_active=supervisor_queue.drawing_facts(events).active)

    def start_ready_worker(self):
        self.now = datetime.now(timezone.utc)
        self.enterContext(patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(
            True, "succeeded", exit_code=0)))
        self.service()
        self.assertEqual(self.tick()["action"], "dispatch")
        self.wake.active.future.result(timeout=5)
        self.assertTrue(self.wake.active.future.done())

    def completed_ready_worker_with_risk_closure(self, *, close_delay):
        self.start_ready_worker()
        at = self.now + timedelta(seconds=1)
        actor = {"role": "worker", "id": "offline"}
        obj = {"kind": "note", "id": "ready-risk"}
        risk = self.store.append("note.recorded", actor, obj, {"note_id": obj["id"], "kind": "risk",
                                                             "affects_current": True, "text": "open risk"},
                                 at=self.now.isoformat())
        def close_risk():
            return self.store.append(
                "note.closed", {"role": "supervisor", "id": "offline"}, obj,
                {"note_seq": risk["seq"], "disposition": "resolved", "reason": "risk handled"},
                at=(at + timedelta(seconds=close_delay)).isoformat(),
            )

        close = close_risk() if close_delay == 0 else None
        consume = self.wake._consume

        def consume_then_record_future(*args):
            nonlocal close, future
            ended = consume(*args)
            self.assertIsNotNone(ended)
            if close is None:
                close = close_risk()
            future = self.store.append(
                "note.recorded", actor, {"kind": "note", "id": "future-observation"},
                {"note_id": "future-observation", "kind": "risk", "affects_current": False,
                 "text": "outside the tick"}, at=(at + timedelta(seconds=1)).isoformat(),
            )
            self.assertLess(ended["seq"], future["seq"])
            return ended

        future = None
        with (patch.object(self.wake, "_consume", side_effect=consume_then_record_future),
              patch.object(self.wake, "_advance", return_value={"action": "advanced"}) as advance):
            result = self.tick_visible(at)
        return result, advance, close, future

    def test_completed_ready_worker_cannot_use_future_risk_closure(self):
        result, advance, _, _ = self.completed_ready_worker_with_risk_closure(close_delay=3)
        self.assertEqual(result.get("trigger"), "risk_note", result)
        advance.assert_not_called()

    def test_completed_ready_worker_passes_only_visible_risk_closure_to_advance(self):
        result, advance, close, future = self.completed_ready_worker_with_risk_closure(close_delay=0)
        self.assertEqual(result, {"action": "advanced"})
        advance.assert_called_once()
        visible = advance.call_args.args[1]
        self.assertEqual(visible, supervisor_resume.aware_events_up_to(self.store.verified_events(), self.now))
        self.assertIn(close, visible)
        self.assertNotIn(future, visible)

    def test_ready_worker_finding_dispute_closes_only_after_ruling_is_visible(self):
        for delay, trigger in ((3, "argue_pending"), (0, "repair")):
            with self.subTest(ruling_delay=delay):
                if delay == 0:
                    self.tearDown()
                    self.setUp()
                self.start_ready_worker()
                at = self.now + timedelta(seconds=1)
                did = self.events("dispatch.requested")[0]["payload"]["dispatch_id"]
                report_path, digest = f"reviews/{did}.json", "a" * 64
                obj = {"kind": "review", "id": f"code:{did}"}
                payload = {"fid": "F-01", "review_id": obj["id"], "reason": "offline ruling"}
                self.store.append("finding.disputed", {"role": "worker", "id": "offline"}, obj, payload,
                                  at=self.now.isoformat())
                finding = {"id": "F-01", "severity": "P1", "status": "open", "message": "review finding"}
                receipt = {"propose": [], "artifact": {"hash": "b" * 64}}
                consume = self.wake._consume

                def adjudicate_after_ending(at, *args):
                    ended = consume(at, *args)
                    self.store.append("finding.adjudicated", {"role": "reviewer", "id": "offline"}, obj,
                                      payload | {"verdict": "resolved", "report_sha256": digest},
                                      at=(at + timedelta(seconds=delay)).isoformat())
                    return ended

                with (
                    patch.object(self.wake, "_consume", side_effect=adjudicate_after_ending),
                    patch.object(supervisor_wake.worker_receipt, "terminal_evidence",
                                 return_value=("envelope", "run", report_path, receipt, digest)),
                    patch.object(supervisor_wake.submit, "_artifact"),
                    patch.object(supervisor_wake.submit, "_report",
                                 return_value=({"findings": [finding], "conclusion": "fail"}, digest, None)),
                    patch.object(supervisor_wake.submit, "_check_receipt_report"),
                ):
                    result = self.tick_visible(at)
                self.assertEqual(result.get("trigger"), trigger, result)
                self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_completed_ready_worker_cannot_use_future_proposal_decision(self):
        self.start_ready_worker()
        obj = {"kind": "proposal", "id": "ready-proposal"}
        drawing, task = TARGET.split("/")
        self.store.append("proposal.raised", {"role": "worker", "id": "offline"}, obj,
                          {"proposal_id": obj["id"], "kind": "continue", "reason": "requires ruling",
                           "drawing_id": drawing, "task_id": task}, at=self.now.isoformat())
        consume = self.wake._consume

        def append_decision_after_ending(at, *args):
            ended = consume(at, *args)
            self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"}, obj,
                              {"proposal_id": obj["id"], "decision": "approved", "reason": "later ruling"},
                              at=(at + timedelta(seconds=3)).isoformat())
            return ended

        with patch.object(self.wake, "_consume", side_effect=append_decision_after_ending), patch.object(
                self.wake, "_advance", return_value={"action": "advanced"}) as advance:
            result = self.tick_visible(self.now + timedelta(seconds=1))
        self.assertEqual(result.get("trigger"), "propose_pending", result)
        advance.assert_not_called()

    def test_completed_ready_worker_still_pauses_on_open_risk_note(self):
        self.now = datetime.now(timezone.utc)
        self.wake_path = self.root / supervisor_wake.WAKE_PATH

        def ready_with_risk(_group, call):
            self.fixture.add("note.recorded", {"note_id": "late-risk", "kind": "risk", "affects_current": True,
                                               "text": "blocking risk before completion"}, "note", "late-risk",
                             role="worker")
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        self.enterContext(patch.object(channel_adapter, "execute", side_effect=ready_with_risk))
        self.service()
        with patch.object(self.wake, "_advance", side_effect=AssertionError("must not advance with open risk_note")) as adv:
            self.assertEqual(self.tick()["action"], "dispatch")
            self.wake.active.future.result(timeout=5)
            self.assertTrue(self.wake.active.future.done())
            stopped = self.tick()
            self.assertEqual(stopped.get("trigger"), "risk_note", stopped)
            adv.assert_not_called()
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_resident_and_cold_paths_report_the_same_first_open_signal(self):
        for risk_first, expected in ((True, "risk_note"), (False, "propose_pending")):
            with self.subTest(first=expected):
                if not risk_first:
                    self.tearDown()
                    self.setUp()
                self.now = datetime.now(timezone.utc)
                self.extra_proposals = ()
                self.include_default_proposal = True
                wake_path = self.root / supervisor_wake.WAKE_PATH

                def worker_with_risk(group, call):
                    def record_risk():
                        self.fixture.add("note.recorded", {"note_id": "terminal-risk", "kind": "risk",
                                         "affects_current": True, "text": "blocking risk before completion"},
                                         "note", "terminal-risk", role="worker")

                    if risk_first:
                        record_risk()
                    result = self.worker_pause(group, call)
                    if not risk_first:
                        record_risk()
                    return result

                with patch.object(channel_adapter, "execute", side_effect=worker_with_risk):
                    self.service()
                    self.assertEqual(self.tick()["action"], "dispatch")
                    self.wake.active.future.result(timeout=5)
                    self.assertTrue(self.wake.active.future.done())
                    resident = self.tick()
                resident_packet = json.loads(wake_path.read_bytes())
                self.wake.loop.lock.release()
                wake_path.unlink()
                with patch.object(supervisor.clock, "utc_now", return_value=self.now):
                    cold = self.cold_tick()
                cold_packet = json.loads(wake_path.read_bytes())
                self.assertEqual(cold.get("trigger"), expected, cold)
                self.assertEqual(resident.get("trigger"), expected, resident)
                self.assertEqual(resident_packet, cold_packet)
                self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_resident_approval_consumes_only_the_terminal_continue(self):
        for kind in (None, "repair", "fix-only"):
            with self.subTest(independent_proposal=kind):
                if kind is not None:
                    self.tearDown()
                    self.setUp()
                self.now = datetime.now(timezone.utc)
                self.drawing_id, self.task_id = TARGET.split("/")
                self.include_default_proposal = True
                self.extra_proposals = () if kind is None else ({
                    "proposal_id": "independent", "kind": kind, "reason": "separate issue",
                    "drawing_id": self.drawing_id, "task_id": self.task_id,
                },)
                self.enterContext(patch.object(channel_adapter, "execute", side_effect=self.worker_pause))
                self.service()
                self.assertEqual(self.tick()["action"], "dispatch")
                self.wake.active.future.result(timeout=5)
                self.requested, = self.events("dispatch.requested")
                self.dispatch_id = self.requested["payload"]["dispatch_id"]
                self.run_id = self.requested["payload"]["runner"]["run_id"]
                self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
                self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
                consume = self.wake._consume

                def approve_after_ending(at, *args):
                    self.ended = consume(at, *args)
                    self.proposal_id = self.proposal_key()
                    with patch.object(supervisor.clock, "utc_now", return_value=at):
                        self.adjudicate("approved")
                    return self.ended

                with patch.object(self.wake, "_consume", side_effect=approve_after_ending):
                    result = self.tick()
                wake_path = self.root / supervisor_wake.WAKE_PATH
                if kind is None:
                    self.assertIsNone(result)
                    self.assertFalse(wake_path.exists())
                else:
                    self.assertEqual(result.get("trigger"), "propose_pending", result)
                    self.assertEqual(json.loads(wake_path.read_bytes())["proposal_id"], "independent")
                self.unchanged_old_round(1)

    def test_pre_terminal_propose_wake_upgrades_to_bound_terminal_wake(self):
        self.now = datetime.now(timezone.utc)
        self.wake_path = self.root / supervisor_wake.WAKE_PATH
        raised, release = Event(), Event()

        def staggered_pause(_group, call):
            request = self.events("dispatch.requested")[-1]
            dispatch_id = request["payload"]["dispatch_id"]
            drawing_id, task_id = TARGET.split("/")
            self.fixture.add("proposal.raised", {"proposal_id": "worker-proposal", "kind": "continue",
                                                 "reason": "review failed", "drawing_id": drawing_id,
                                                 "task_id": task_id}, "proposal", "worker-proposal", role="worker")
            raised.set()
            self.assertTrue(release.wait(5))
            (call.log_dir / "terminal.json").write_text(json.dumps({
                "dispatch_id": dispatch_id, "run_id": call.request_id, "terminal_state": "propose_pending",
            }), encoding="utf-8")
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        self.enterContext(patch.object(channel_adapter, "execute", side_effect=staggered_pause))
        self.service()
        self.assertEqual(self.tick()["action"], "dispatch")
        self.assertTrue(raised.wait(5))
        self.assertFalse(self.wake.active.future.done())
        early = self.tick()
        self.assertEqual(early.get("trigger"), "propose_pending", early)
        early_wake = json.loads(self.wake_path.read_bytes())
        self.assertNotIn("proposal_id", early_wake)
        release.set()
        self.wake.active.future.result(timeout=5)
        self.assertTrue(self.wake.active.future.done())
        upgraded = self.tick()
        self.assertEqual(upgraded.get("trigger"), "propose_pending", upgraded)
        self.requested, = self.events("dispatch.requested")
        self.ended, = self.events("dispatch.ended")
        self.dispatch_id = self.requested["payload"]["dispatch_id"]
        self.run_id = self.requested["payload"]["runner"]["run_id"]
        self.pin = supervisor_queue.drawing_facts(self.store.verified_events()).active
        self.drawing_id, self.task_id = TARGET.split("/")
        self.proposal_id = self.proposal_key()
        wake = json.loads(self.wake_path.read_bytes())
        self.assertEqual(wake["proposal_id"], self.proposal_id)
        self.assertEqual(wake["evidence"], [self.ended["payload"]["excerpt"]["envelope_path"]])
        self.lease_env = _bind_supervisor_lease(self.root, str(self.fixture.home))
        self.assert_early_ruling_rejected(datetime.fromisoformat(self.ended["at"]) - timedelta(microseconds=1), "before-terminal",
                                          proposal_id=wake["proposal_id"], evidence_paths=wake["evidence"])
        with patch.object(supervisor.clock, "utc_now", return_value=self.now):
            res = self.adjudicate("approved", proposal_id=wake["proposal_id"], evidence_paths=wake["evidence"])
        self.assertEqual(len(res["committed_events"]), 1)
        self.assertEqual(self.fold().state, "granted")

    def test_post_approval_unrelated_future_events_still_dispatch(self):
        self.start_paused()
        t0 = datetime.now(timezone.utc)
        ahead_iso = (t0 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
        with patch.object(supervisor.clock, "utc_now", return_value=t0):
            res = self.adjudicate("approved", key="f01-post-approval-unrelated")
            self.assertEqual(datetime.fromisoformat(res["committed_events"][0]["at"]), t0)
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "post-approval-4s-note"},
                          {"note_id": "post-approval-4s-note", "kind": "risk", "affects_current": False,
                           "text": "unrelated future note appended after approval"}, at=ahead_iso)
        other_pid = supervisor_resume.terminal_proposal_id(*self.coordinates()[:-1], "T02")
        self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"},
                          {"kind": "proposal", "id": other_pid},
                          {"proposal_id": other_pid, "decision": "approved", "reason": "other task"}, at=ahead_iso)
        raw = self.store.verified_events()
        visible = supervisor_resume.aware_events_up_to(raw, t0)
        self.assertNotEqual(visible[-1]["hash"], raw[-1]["hash"])
        self.assertEqual(supervisor_resume.resumed_ledger_head(raw, visible, at=t0, target=TARGET, pin=self.pin),
                         raw[-1]["hash"])
        self.wake_path.unlink()
        with patch.object(supervisor.clock, "utc_now", return_value=t0):
            dispatched = self.cold_tick()
        self.assertEqual(dispatched["action"], "dispatch", dispatched)
        self.unchanged_old_round(2)

    def test_post_approval_relevant_future_events_block_dispatch(self):
        for variant in ("risk_note", "conflicting_denial", "new_proposal", "already_resumed"):
            with self.subTest(variant=variant):
                self.tearDown()
                self.setUp()
                self.lease_env = {}
                self.start_paused()
                t0 = datetime.now(timezone.utc)
                ahead_iso = (t0 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
                with patch.object(supervisor.clock, "utc_now", return_value=t0):
                    self.adjudicate("approved", key=f"f01-neg-{variant}")
                expected_requests = 1
                if variant == "risk_note":
                    self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                                      {"kind": "note", "id": "future-blocking-risk"},
                                      {"note_id": "future-blocking-risk", "kind": "risk", "affects_current": True,
                                       "text": "blocking future risk"}, at=ahead_iso)
                elif variant == "conflicting_denial":
                    self.store.append("proposal.decided", {"role": "supervisor", "id": "offline"},
                                      {"kind": "proposal", "id": self.proposal_id},
                                      {"proposal_id": self.proposal_id, "decision": "denied",
                                       "reason": "conflicting future denial"}, at=ahead_iso)
                elif variant == "new_proposal":
                    self.store.append("proposal.raised", {"role": "worker", "id": "offline"},
                                      {"kind": "proposal", "id": "future-repair"},
                                      {"proposal_id": "future-repair", "kind": "repair", "reason": "future repair",
                                       "drawing_id": self.drawing_id, "task_id": self.task_id}, at=ahead_iso)
                else:
                    expected_requests = 2
                    sup_actor = {"role": "supervisor", "id": "codist.supervisor"}
                    succ_id, succ_run = "D-future-succ01", "futurerun01"
                    runner = {"channel": "fake", "provider": "fake", "model": "fake", "effort": "low", "run_id": succ_run}
                    disp_obj = {"kind": "dispatch", "id": succ_id}
                    self.store.append("dispatch.requested", sup_actor, disp_obj,
                                      {"dispatch_id": succ_id, "kind": "worker", "target": TARGET, "runner": runner,
                                       "timeout_s": 60, "worker_type": "code", "artifact_kind": "code", "stage": "build",
                                       "fingerprint": "0" * 64, "prompt": {"path": "run/p.txt", "sha256": "0" * 64}},
                                      at=ahead_iso)
                    self.store.append("dispatch.started", sup_actor, disp_obj,
                                      {"dispatch_id": succ_id, "runner": runner, "prompt_sha256": "0" * 64},
                                      at=ahead_iso)
                    self.store.append("dispatch.reconciled", sup_actor, disp_obj,
                                      {"dispatch_id": succ_id, "reason": "supervisor_interrupted"}, at=ahead_iso)
                raw = self.store.verified_events()
                visible = supervisor_resume.aware_events_up_to(raw, t0)
                self.assertIsNone(supervisor_resume.resumed_ledger_head(raw, visible, at=t0, target=TARGET, pin=self.pin))
                self.wake_path.unlink()
                with patch.object(supervisor.clock, "utc_now", return_value=t0):
                    stopped = self.cold_tick()
                self.assertNotEqual(stopped.get("action"), "dispatch", stopped)
                self.assertEqual(stopped.get("trigger"), "E_SUPERVISOR_WAKE_INVALID", stopped)
                self.unchanged_old_round(expected_requests)

    def test_dual_continue_proposals_freeze_attribution_across_post_ended_rulings(self):
        drawing_id, task_id = TARGET.split("/")
        second = {"proposal_id": "worker-proposal-B", "kind": "continue", "reason": "second review failure",
                  "drawing_id": drawing_id, "task_id": task_id}
        for mode, decision_a in (("approve_terminal_then_approve_A", "approved"),
                                 ("approve_terminal_then_deny_A", "denied"),
                                 ("decide_A_then_approve_terminal", "approved")):
            with self.subTest(mode=mode):
                self.tearDown()
                self.setUp()
                self.lease_env = {}
                self.start_paused(second)
                if mode == "decide_A_then_approve_terminal":
                    self.fixture.add("proposal.decided", {"proposal_id": "worker-proposal", "decision": decision_a,
                                                          "reason": "decided A before terminal ruling"},
                                     "proposal", "worker-proposal")
                    self.adjudicate("approved", key=f"f02-{mode}")
                else:
                    self.adjudicate("approved", key=f"f02-{mode}")
                    self.assertEqual(self.fold().state, "paused")
                    self.fixture.add("proposal.decided", {"proposal_id": "worker-proposal", "decision": decision_a,
                                                          "reason": "decided A only"},
                                     "proposal", "worker-proposal")
                self.wake_path.unlink()
                self.assertEqual(self.fold().state, "paused")
                stopped = self.cold_tick()
                self.assertEqual(stopped.get("trigger"), "propose_pending", stopped)
                self.assertEqual(json.loads(self.wake_path.read_bytes())["proposal_id"], "worker-proposal-B")
                self.unchanged_old_round(1)
                self.fixture.add("proposal.decided", {"proposal_id": "worker-proposal-B", "decision": "approved",
                                                      "reason": "decided B independently"},
                                 "proposal", "worker-proposal-B")
                self.wake_path.unlink()
                self.assertEqual(self.fold().state, "granted")
                self.assertEqual(self.cold_tick()["action"], "dispatch")
                self.unchanged_old_round(2)

    def test_conflicting_verdict_and_proposal_decision_rejected_and_single_authority(self):
        self.start_paused()
        env_rel = self.ended["payload"]["excerpt"]["envelope_path"]
        for label, extra in (("terminal_conflict", {"verdict": "approved", "proposal_decision": "denied"}),
                             ("terminal_verdict_only", {"verdict": "approved"})):
            with self.subTest(case=label):
                req_path = self.fixture.put(f"f03-{label}.json", {
                    "request": {"action": "terminal_resume", "target": TARGET, "reason": "offline ruling"},
                    "evidence_paths": [env_rel], "proposal_id": self.proposal_id, **extra,
                })
                code, _, err = self.run_cli(["adjudicate", "--root", str(self.root), "--request-file", str(req_path),
                                             "--idempotency-key", f"f03-{label}", "--json"])
                self.assertEqual(code, 2, err)
                self.assertEqual(json.loads(err)["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertFalse(self.events("proposal.decided"))

        with self.subTest(case="terminal_matching_denied"):
            req_path = self.fixture.put("f03-terminal-match.json", {
                "request": {"action": "terminal_resume", "target": TARGET, "reason": "offline ruling"},
                "evidence_paths": [env_rel], "proposal_id": self.proposal_id,
                "verdict": "denied", "proposal_decision": "denied",
            })
            code, out, err = self.run_cli(["adjudicate", "--root", str(self.root), "--request-file", str(req_path),
                                           "--idempotency-key", "f03-terminal-match", "--json"])
            self.assertEqual(code, 0, (out, err))
            res = json.loads(out)
            ev = res["committed_events"][0]
            self.assertEqual(ev["payload"]["decision"], "denied")
            self.assertIn("terminal_resume(denied):", ev["payload"]["reason"])
            self.assertIn("terminal_resume(denied):", res["record"]["summary"])
            self.assertIn("terminal_resume(denied):", res["ops_entry"]["data"]["summary"])

        auth = "operator@2026-12-05T00:00+08:00:f03-prd-sign"
        self.fixture.add("grant.recorded", {"authorization": auth, "reason": "prd grant",
                                            "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                                            "expires_at": "2099-12-31T23:59:59+00:00"}, "prd", "PRD-0001")
        with self.subTest(case="ordinary_prd_sign_conflict_and_single_source"):
            bad_prd = self.fixture.put("f03-prd-conflict.json", {
                "request": {"action": "prd_sign", "target": "PRD-0001", "reason": "ordinary ruling",
                            "authorization": auth},
                "evidence_paths": [env_rel], "verdict": "approved", "proposal_decision": "denied",
            })
            code, _, err = self.run_cli(["adjudicate", "--root", str(self.root), "--request-file", str(bad_prd),
                                         "--idempotency-key", "f03-prd-conflict", "--json"])
            self.assertEqual(code, 2, err)
            self.assertEqual(json.loads(err)["code"], "E_FIELD_OUT_OF_RANGE")
            ok_prd = self.fixture.put("f03-prd-denied.json", {
                "request": {"action": "prd_sign", "target": "PRD-0001", "reason": "ordinary ruling",
                            "authorization": auth},
                "evidence_paths": [env_rel], "verdict": "denied",
            })
            code, out, err = self.run_cli(["adjudicate", "--root", str(self.root), "--request-file", str(ok_prd),
                                           "--idempotency-key", "f03-prd-denied", "--json"])
            self.assertEqual(code, 0, (out, err))
            res = json.loads(out)
            ev = res["committed_events"][0]
            self.assertEqual(ev["payload"]["decision"], "denied")
            self.assertIn("prd_sign(denied):", ev["payload"]["reason"])
            self.assertIn("prd_sign(denied):", res["record"]["summary"])
            self.assertIn("prd_sign(denied):", res["ops_entry"]["data"]["summary"])

        with self.subTest(case="accept_review_rejects_negative_and_conflict"):
            authority = supervisor_authority
            recorder = authority.AdjudicationRecorder()
            drw_bytes = b"# DRW-0001\n"
            drw_sha = sha256(drw_bytes).hexdigest()
            now = datetime.now(timezone.utc)
            rep_rel = "reviews/D-f03-drw.json"
            rep_doc = {
                "schema": "codist/review@2", "type": "drawing", "mode": "baseline", "stage": "已完工",
                "input": {"artifact": {"kind": "drawing", "id": "DRW-0001", "rev": 1,
                                       "label": "drawings/DRW-0001.md", "path": "drawings/DRW-0001.md",
                                       "sha256": drw_sha, "bytes_len": len(drw_bytes)},
                          "pins": [], "rubric": "codist/review-rubric@1", "materials": {"drawing": drw_sha}},
                "coverage": {"anchors": ["codist/2026-11-30-supervisor-dispatch#03"],
                             "req_refs": ["REQ-204"], "ac_refs": ["AC-230/c1"], "tasks": []},
                "findings": [], "exits": [], "conclusion": "pass",
                "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True},
                "at": now.isoformat(), "brief": "independent drawing review passed",
            }
            rep_sha = sha256(canonical_bytes(rep_doc)).hexdigest()
            acc_req = authority.AuthorityRequest(authority.ACTION_ACCEPT_REVIEW, "supervisor", "codist.supervisor",
                                                 "DRW-0001", "accept drawing", review_report_path=rep_rel,
                                                 review_report=rep_doc)
            ev_refs = [authority.EvidenceRef(rep_rel, rep_sha)]
            for bad_kwargs in ({"verdict": "denied"}, {"proposal_decision": "denied"},
                               {"verdict": "approved", "proposal_decision": "accepted"}):
                with self.assertRaises(authority.AuthorityError) as caught:
                    recorder.plan(acc_req, events=(), now=now, evidence=ev_refs, **bad_kwargs)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
            rec = recorder.plan(acc_req, events=(), now=now, evidence=ev_refs,
                                verdict="approved", proposal_decision="approved")
            self.assertTrue(rec.allowed)
            self.assertIn("accept_review(approved):", rec.summary)
            self.assertEqual(rec.ledger_events[0].payload["decision"], "approved")

    def test_no_drift_check_allows_filtered_non_contiguous_subsequence_and_rejects_gap_drift(self):
        self.start_paused()
        t0 = datetime.now(timezone.utc)
        ahead_iso = (t0 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "gap-ahead-note"},
                          {"note_id": "gap-ahead-note", "kind": "risk", "affects_current": False,
                           "text": "early ahead unrelated note"}, at=ahead_iso)
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "mid-t0-note"},
                          {"note_id": "mid-t0-note", "kind": "risk", "affects_current": False,
                           "text": "visible note at t0"}, at=t0.isoformat())
        self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                          {"kind": "note", "id": "tail-ahead-note"},
                          {"note_id": "tail-ahead-note", "kind": "risk", "affects_current": False,
                           "text": "tail ahead unrelated note"}, at=ahead_iso)
        cutoff = t0 + timedelta(seconds=1)
        raw = self.store.verified_events()
        visible = supervisor_resume.aware_events_up_to(raw, cutoff)
        self.assertEqual(visible, raw[:-3])
        self.assertEqual(len(visible), visible[-1]["seq"])
        self.assertEqual(supervisor_resume.aware_events_up_to(raw, datetime.fromisoformat(ahead_iso)), raw)
        wake = self.service()
        wake._task_event("task.completed", TARGET, cutoff, visible, dispatch_id=self.dispatch_id)
        self.assertEqual(len(self.events("task.completed")), 1)

        with self.subTest(case="gap_relevant_drift_rejected_even_when_tail_matches"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            self.start_paused()
            t1 = datetime.now(timezone.utc)
            ahead_iso = (t1 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
            self.store.append("proposal.raised", {"role": "worker", "id": "offline"},
                              {"kind": "proposal", "id": "gap-drift-repair"},
                              {"proposal_id": "gap-drift-repair", "kind": "repair", "reason": "relevant gap drift",
                               "drawing_id": self.drawing_id, "task_id": self.task_id}, at=ahead_iso)
            self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                              {"kind": "note", "id": "tail-visible-note"},
                              {"note_id": "tail-visible-note", "kind": "risk", "affects_current": False,
                               "text": "tail matches visible"}, at=t1.isoformat())
            raw = self.store.verified_events()
            visible = supervisor_resume.aware_events_up_to(raw, t1 + timedelta(seconds=1))
            self.assertEqual(visible, raw[:-2])
            self.assertEqual(len(visible), visible[-1]["seq"])
            wake = self.service()
            with self.assertRaisesRegex(Exception, "relevant ledger drift"):
                wake._task_event("task.completed", TARGET, t1 + timedelta(seconds=1), visible,
                                 dispatch_id=self.dispatch_id)
            self.assertFalse(self.events("task.completed"))

        with self.subTest(case="gap_open_risk_note_rejected_and_closed_risk_note_allowed"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            self.start_paused()
            t2 = datetime.now(timezone.utc)
            ahead_iso = (t2 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2))).isoformat()
            risk = self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                                     {"kind": "note", "id": "gap-open-risk"},
                                     {"note_id": "gap-open-risk", "kind": "risk", "affects_current": True,
                                      "text": "open risk in filtered gap"}, at=ahead_iso)
            self.store.append("note.recorded", {"role": "worker", "id": "offline"},
                              {"kind": "note", "id": "tail-visible-note-2"},
                              {"note_id": "tail-visible-note-2", "kind": "risk", "affects_current": False,
                               "text": "tail matches visible"}, at=t2.isoformat())
            raw = self.store.verified_events()
            visible = supervisor_resume.aware_events_up_to(raw, t2 + timedelta(seconds=1))
            self.assertEqual(visible, raw[:-2])
            self.assertEqual(len(visible), visible[-1]["seq"])
            wake = self.service()
            with self.assertRaisesRegex(Exception, "relevant ledger drift"):
                wake._task_event("task.completed", TARGET, t2 + timedelta(seconds=1), visible,
                                 dispatch_id=self.dispatch_id)
            self.assertFalse(self.events("task.completed"))
            closed = self.store.append("note.closed", {"role": "supervisor", "id": "offline"},
                                       {"kind": "note", "id": "gap-open-risk"},
                                       {"note_seq": risk["seq"], "disposition": "resolved", "reason": "closed"}, at=ahead_iso)
            raw = self.store.verified_events()
            cutoff = t2 + timedelta(seconds=1)
            self.assertEqual(supervisor_resume.aware_events_up_to(raw, cutoff), visible)
            self.assertNotIn(risk, visible)
            self.assertNotIn(closed, visible)
            before = self.store.path.read_bytes(), self.store.head_path.read_bytes()
            with self.assertRaisesRegex(Exception, "relevant ledger drift"):
                wake._task_event("task.completed", TARGET, cutoff, visible, dispatch_id=self.dispatch_id)
            self.assertEqual((self.store.path.read_bytes(), self.store.head_path.read_bytes()), before)
            self.assertFalse(self.events("task.completed"))

            later = datetime.fromisoformat(ahead_iso)
            later_visible = supervisor_resume.aware_events_up_to(raw, later)
            self.assertEqual(later_visible, raw)
            self.assertIn(closed, later_visible)
            wake._task_event("task.completed", TARGET, later, later_visible, dispatch_id=self.dispatch_id)
            self.assertEqual(len(self.events("task.completed")), 1)
            self.assertEqual(self.store.last()["seq"], raw[-1]["seq"] + 1)

    def _rebuild_with_closed_historical_drawing(self, other="DRW-0900"):
        initial = self.store.verified_events()
        reg_a = next(row for row in initial if row["type"] == "drawing.validated")
        self.store.path.unlink()
        head_file = self.store.dir / "HEAD.json"
        if head_file.exists():
            head_file.unlink()
        self.store = ledger_store.Ledger(self.root)
        self.fixture.ledger = self.store
        b_hash = "b" * 64
        b_val_payload = reg_a["payload"] | {"drawing_id": other, "revision": 1, "drawing_hash": b_hash,
                                            "json_hash": "c" * 64, "task_ids": ["T01"]}
        b_close_payload = {"drawing_id": other, "revision": 1, "drawing_hash": b_hash,
                           "capability_ref": "operator@2026-12-05T00:00+08:00:close-b",
                           "handover": ["closed before A"], "reason": "historical drawing completed", "scope": [other]}
        def append_any(kind, actor, obj, payload, at):
            if kind in ledger_core.REGISTRATION_EVENTS:
                return fixture_append(self.store, kind, actor, obj, payload, at=at)
            return self.store.append(kind, actor, obj, payload, at=at)

        inserted = False
        for row in initial:
            if not inserted and row["type"] == "drawing.validated":
                append_any("drawing.validated", {"role": "validator", "id": "v"},
                           {"kind": "drawing", "id": other, "rev": 1}, b_val_payload, at=row["at"])
                append_any("drawing.activated", {"role": "supervisor", "id": "s"},
                           {"kind": "drawing", "id": other, "rev": 1},
                           {"drawing": {"id": other, "rev": 1}}, at=row["at"])
                append_any("drawing.closed", {"role": "validator", "id": "v"},
                           {"kind": "drawing", "id": other, "rev": 1}, b_close_payload, at=row["at"])
                inserted = True
            append_any(row["type"], row["actor"], row["object"], row["payload"], at=row["at"])
        return b_val_payload

    def test_terminal_commit_time_includes_only_newer_closed_drawing_before_request(self):
        self.start_paused()
        base = self.store.verified_events()
        at = max(datetime.fromisoformat(row["at"]) for row in base)
        later = at + timedelta(seconds=3)
        other = "DRW-0900"
        obj = {"kind": "drawing", "id": other, "rev": 1}
        other_events = [
            {"type": "drawing.validated", "at": at.isoformat(), "object": obj,
             "actor": {"role": "validator", "id": "v"},
             "payload": {"drawing_id": other, "revision": 1, "drawing_hash": "b" * 64}},
            {"type": "drawing.activated", "at": at.isoformat(), "object": obj,
             "actor": {"role": "supervisor", "id": "s"},
             "payload": {"drawing": {"id": other, "rev": 1}}},
            {"type": "drawing.closed", "at": later.isoformat(), "object": obj,
             "actor": {"role": "validator", "id": "v"}, "payload": {"drawing_id": other}},
        ]
        activation = next(i for i, row in enumerate(base) if row["type"] == "drawing.activated")
        request = base.index(self.requested)
        for insertion in (activation, request):
            with self.subTest(other_is_newer=insertion == request):
                history = [row | {"seq": seq} for seq, row in enumerate(
                    [*base[:insertion], *other_events, *base[insertion:]], 1)]
                causal = supervisor_resume.terminal_causal_seqs(history, TARGET)
                other_seqs = {row["seq"] for row in history if row["object"]["id"] == other}
                self.assertEqual(causal & other_seqs, other_seqs if insertion == request else set())
                early = supervisor_resume.aware_events_up_to(history, at)
                self.assertEqual(early, history[:insertion + 2])
                self.assertIsNone(supervisor_resume.terminal_attempt(early, TARGET))
                self.assertEqual(supervisor_resume.terminal_commit_time(history, at, TARGET), at)
                self.assertEqual(supervisor_resume.terminal_commit_time(history, later, TARGET), later)
                self.assertIsNotNone(supervisor_resume.terminal_attempt(
                    supervisor_resume.aware_events_up_to(history, later), TARGET))

    def test_closed_historical_drawing_registration_does_not_delay_terminal_resume(self):
        other = "DRW-0900"
        b_val_payload = self._rebuild_with_closed_historical_drawing(other)
        self.start_paused()
        t0 = datetime.now(timezone.utc)
        t_plus = (t0 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2)))
        b_rev2_payload = b_val_payload | {"revision": 2, "drawing_hash": "d" * 64, "json_hash": "e" * 64}
        fixture_append(self.store, "drawing.validated", {"role": "validator", "id": "v"},
                       {"kind": "drawing", "id": other, "rev": 2}, b_rev2_payload, at=t_plus.isoformat())
        raw = self.store.verified_events()
        self.assertEqual(supervisor_resume.terminal_commit_time(raw, t0, TARGET), t0)
        with patch.object(supervisor.clock, "utc_now", return_value=t0):
            res = self.adjudicate("approved", key="f01-closed-history-b-rev2")
            self.assertEqual(datetime.fromisoformat(res["committed_events"][0]["at"]), t0)
            self.assertEqual(self.fold(supervisor_resume.aware_events_up_to(self.store.verified_events(), t0)).state, "paused")
            self.wake_path.unlink()
            self.assertNotEqual(self.cold_tick()["action"], "dispatch")
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        with patch.object(supervisor.clock, "utc_now", return_value=t_plus):
            dispatched = self.cold_tick()
        self.assertEqual(dispatched["action"], "dispatch", dispatched)
        self.unchanged_old_round(2)

        with self.subTest(case="historical_drawing_reopened_and_rev2_activated_blocks_approval"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            b_val = self._rebuild_with_closed_historical_drawing(other)
            self.start_paused()
            t1 = datetime.now(timezone.utc)
            t1_plus = (t1 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2)))
            self.store.append("drawing.reopened", {"role": "supervisor", "id": "s"},
                              {"kind": "drawing", "id": other, "rev": 1},
                              {"approved_by": "operator", "capability_ref": "operator@2026-12-05T00:00+08:00:reopen-b",
                               "drawing_id": other, "reason": "reopen for preemption", "revision": 1, "scope": [other]},
                              at=t1.isoformat())
            fixture_append(self.store, "drawing.validated", {"role": "validator", "id": "v"},
                           {"kind": "drawing", "id": other, "rev": 2},
                           b_val | {"revision": 2, "drawing_hash": "d" * 64, "json_hash": "e" * 64},
                           at=t1_plus.isoformat())
            self.store.append("drawing.activated", {"role": "supervisor", "id": "s"},
                              {"kind": "drawing", "id": other, "rev": 2},
                              {"drawing": {"id": other, "rev": 2}}, at=t1.isoformat())
            self.assert_early_ruling_rejected(t1, "f01-real-preempt-b-rev2")
            self.assertEqual(supervisor_resume.terminal_commit_time(self.store.verified_events(), t1_plus, TARGET), t1_plus)
            with patch.object(supervisor.clock, "utc_now", return_value=t1_plus):
                rejected = self.adjudicate("approved", key="f01-real-preempt-b-rev2", expect=2)
            self.assertEqual(rejected["code"], "E_FIELD_OUT_OF_RANGE")
            self.assertFalse(self.events("proposal.decided"))
            self.unchanged_old_round(1)

        with self.subTest(case="causal_vs_unactivated_drawing_projections"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            self.start_paused()
            base = self.store.verified_events()
            t2 = max(datetime.fromisoformat(row["at"]) for row in base) + timedelta(seconds=5)
            t2_plus = t2 + timedelta(seconds=4)
            t2_plus_iso = t2_plus.astimezone(timezone(timedelta(hours=2))).isoformat()
            nxt = base[-1]["seq"] + 1
            unactivated_a2 = [*base, {"seq": nxt, "type": "drawing.validated", "at": t2_plus_iso,
                                      "actor": {"role": "validator", "id": "v"},
                                      "object": {"kind": "drawing", "id": self.drawing_id, "rev": 2},
                                      "payload": {"drawing_id": self.drawing_id, "revision": 2, "drawing_hash": "1" * 64}}]
            self.assertEqual(supervisor_resume.terminal_commit_time(unactivated_a2, t2, TARGET), t2)
            activated_a2 = [*unactivated_a2, {"seq": nxt + 1, "type": "drawing.activated", "at": t2.isoformat(),
                                              "actor": {"role": "supervisor", "id": "s"},
                                              "object": {"kind": "drawing", "id": self.drawing_id, "rev": 2},
                                              "payload": {"drawing": {"id": self.drawing_id, "rev": 2}}}]
            self.assertEqual(supervisor_resume.terminal_commit_time(activated_a2, t2, TARGET), t2)
            self.assertTrue(supervisor_resume.projection.terminal_suffix_conflicts(
                activated_a2, supervisor_resume.aware_events_up_to(activated_a2, t2), TARGET))
            self.assertEqual(supervisor_resume.terminal_commit_time(activated_a2, t2_plus, TARGET), t2_plus)
            preempt_then_return = [
                *base,
                {"seq": nxt, "type": "drawing.validated", "at": t2.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": other, "rev": 1},
                 "payload": {"drawing_id": other, "revision": 1, "drawing_hash": "2" * 64}},
                {"seq": nxt + 1, "type": "drawing.activated", "at": t2.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": other, "rev": 1}, "payload": {"drawing": {"id": other, "rev": 1}}},
                {"seq": nxt + 2, "type": "drawing.closed", "at": t2.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": other, "rev": 1}, "payload": {"drawing_id": other, "revision": 1}},
                {"seq": nxt + 3, "type": "drawing.activated", "at": t2.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                 "payload": {"drawing": {"id": self.drawing_id, "rev": 1}}},
            ]
            preemptor_unactivated_rev2 = [*preempt_then_return,
                                          {"seq": nxt + 4, "type": "drawing.validated", "at": t2_plus_iso,
                                           "actor": {"role": "validator", "id": "v"},
                                           "object": {"kind": "drawing", "id": other, "rev": 2},
                                           "payload": {"drawing_id": other, "revision": 2, "drawing_hash": "3" * 64}}]
            self.assertEqual(supervisor_resume.terminal_commit_time(preemptor_unactivated_rev2, t2, TARGET), t2)
            preemptor_reopened = [*preempt_then_return,
                                  {"seq": nxt + 4, "type": "drawing.reopened", "at": t2_plus_iso,
                                   "actor": {"role": "supervisor", "id": "s"},
                                   "object": {"kind": "drawing", "id": other, "rev": 1},
                                   "payload": {"drawing_id": other, "revision": 1}}]
            self.assertEqual(supervisor_resume.terminal_commit_time(preemptor_reopened, t2, TARGET), t2)
            self.assertTrue(supervisor_resume.projection.terminal_suffix_conflicts(
                preemptor_reopened, supervisor_resume.aware_events_up_to(preemptor_reopened, t2), TARGET))
            self.assertEqual(supervisor_resume.terminal_commit_time(preemptor_reopened, t2_plus, TARGET), t2_plus)

        with self.subTest(case="cross_revision_closed_other_drawing_between_revs_does_not_delay"):
            self.tearDown()
            self.setUp()
            self.lease_env = {}
            initial = self.store.verified_events()
            reg_a = next(row for row in initial if row["type"] == "drawing.validated")
            t3 = datetime.now(timezone.utc)
            t3_plus = (t3 + timedelta(seconds=4)).astimezone(timezone(timedelta(hours=2)))
            b_val = reg_a["payload"] | {"drawing_id": other, "revision": 1, "drawing_hash": "b" * 64,
                                        "json_hash": "c" * 64, "task_ids": ["T01"]}
            b_close = {"drawing_id": other, "revision": 1, "drawing_hash": "b" * 64,
                       "capability_ref": "operator@2026-12-05T00:00+08:00:close-b-mid",
                       "handover": ["closed between activations"], "reason": "done before current round", "scope": [other]}
            fixture_append(self.store, "drawing.validated", {"role": "validator", "id": "v"},
                           {"kind": "drawing", "id": other, "rev": 1}, b_val, at=t3_plus.isoformat())
            self.store.append("drawing.activated", {"role": "supervisor", "id": "s"},
                              {"kind": "drawing", "id": other, "rev": 1},
                              {"drawing": {"id": other, "rev": 1}}, at=t3.isoformat())
            self.store.append("drawing.closed", {"role": "validator", "id": "v"},
                              {"kind": "drawing", "id": other, "rev": 1}, b_close, at=t3.isoformat())
            self.store.append("drawing.activated", {"role": "supervisor", "id": "s"},
                              {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                              {"drawing": {"id": self.drawing_id, "rev": 1}}, at=t3.isoformat())
            self.store.append("task.activated", {"role": "supervisor", "id": "s"},
                              {"kind": "task", "id": TARGET, "rev": 1},
                              {"drawing_id": self.drawing_id, "task_id": "T01"}, at=t3.isoformat())
            with patch.object(supervisor.clock, "utc_now", return_value=t3), \
                    patch.object(ledger_store.clock, "utc_now", return_value=t3):
                self.start_custom_inbox_paused("D-closed-between", "closed-between-run", now=t3)
                self.enterContext(patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(
                    True, "succeeded", exit_code=0)))
            self.assert_early_ruling_rejected(t3, "f01-r2-closed-between-revs")
            with patch.object(supervisor.clock, "utc_now", return_value=t3_plus):
                res = self.adjudicate("approved", key="f01-r2-closed-between-revs")
                self.assertEqual(datetime.fromisoformat(res["committed_events"][0]["at"]), t3_plus)
                self.wake_path.unlink(missing_ok=True)
                dispatched = self.cold_tick()
            self.assertEqual(dispatched["action"], "dispatch", dispatched)
            self.unchanged_old_round(2)

            # B/r1's registration blocks the early prefix. At t3_plus the new A/r2 request
            # is visible, and a later reopen of B/r1 remains causal to the original A/r1.
            evs_r2 = [
                {"seq": 1, "type": "drawing.validated", "at": t3.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                 "payload": {"drawing_id": self.drawing_id, "revision": 1, "drawing_hash": "a" * 64}},
                {"seq": 2, "type": "drawing.activated", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                 "payload": {"drawing": {"id": self.drawing_id, "rev": 1}}},
                {"seq": 3, "type": "drawing.validated", "at": t3_plus.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": other, "rev": 1},
                 "payload": {"drawing_id": other, "revision": 1, "drawing_hash": "b" * 64}},
                {"seq": 4, "type": "drawing.activated", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": other, "rev": 1},
                 "payload": {"drawing": {"id": other, "rev": 1}}},
                {"seq": 5, "type": "drawing.closed", "at": t3.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": other, "rev": 1},
                 "payload": {"drawing_id": other, "revision": 1, "drawing_hash": "b" * 64}},
                {"seq": 6, "type": "drawing.validated", "at": t3.isoformat(), "actor": {"role": "validator", "id": "v"},
                 "object": {"kind": "drawing", "id": self.drawing_id, "rev": 2},
                 "payload": {"drawing_id": self.drawing_id, "revision": 2, "drawing_hash": "f" * 64}},
                {"seq": 7, "type": "drawing.activated", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": self.drawing_id, "rev": 2},
                 "payload": {"drawing": {"id": self.drawing_id, "rev": 2}}},
                {"seq": 8, "type": "task.activated", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "task", "id": TARGET, "rev": 2},
                 "payload": {"drawing_id": self.drawing_id, "task_id": "T01"}},
                {"seq": 9, "type": "dispatch.requested", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "dispatch", "id": "D-r2"},
                 "payload": {"dispatch_id": "D-r2", "kind": "worker", "target": TARGET, "runner": {"run_id": "run-r2"}}},
                {"seq": 10, "type": "dispatch.ended", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "dispatch", "id": "D-r2"},
                 "payload": {"dispatch_id": "D-r2", "outcome": "returned", "exit_code": 0,
                             "excerpt": {"terminal_state": "propose_pending", "envelope_path": "run/inbox/run-r2.done.json",
                                         "envelope_sha256": "0" * 64}}},
            ]
            self.assertEqual(supervisor_resume.terminal_commit_time(evs_r2, t3, TARGET), t3)
            # Negative: B/r1 closed above A/r1 (without A/r2 re-activating) then B reopened after req_seq
            evs_reopen = [
                *evs_r2[:5],
                evs_r2[7] | {"seq": 6, "object": {"kind": "task", "id": TARGET, "rev": 1}},
                evs_r2[8] | {"seq": 7},
                evs_r2[9] | {"seq": 8},
                {"seq": 9, "type": "drawing.reopened", "at": t3.isoformat(), "actor": {"role": "supervisor", "id": "s"},
                 "object": {"kind": "drawing", "id": other, "rev": 1},
                 "payload": {"drawing_id": other, "revision": 1}},
            ]
            for timeline in (evs_r2, evs_reopen):
                early = supervisor_resume.aware_events_up_to(timeline, t3)
                self.assertEqual(early, timeline[:2])
                self.assertIsNone(supervisor_resume.terminal_attempt(early, TARGET))
                self.assertEqual(supervisor_resume.terminal_commit_time(timeline, t3, TARGET), t3)
                self.assertEqual(supervisor_resume.terminal_commit_time(timeline, t3_plus, TARGET), t3_plus)
            self.assertIn(evs_reopen[-1]["seq"],
                          supervisor_resume.terminal_causal_seqs(evs_reopen, TARGET, observed_at=t3_plus))

    def test_terminal_envelope_io_fault_classified_as_system_error_not_input_error(self):
        self.start_paused()
        for label, exc in (("eio", OSError(errno.EIO, "disk read failed")),
                           ("permission", PermissionError("cannot read envelope"))):
            with self.subTest(case=label):
                with patch.object(supervisor_loop, "_find_envelope", side_effect=exc):
                    err = self.adjudicate("approved", key=f"f04-{label}", expect=3)
                self.assertEqual((err["code"], err["kind"]), ("E_INTERNAL", "system_error"))
                self.assertFalse(self.events("proposal.decided"))

        with self.subTest(case="missing_envelope_remains_input_error"):
            with patch.object(supervisor_loop, "_find_envelope", side_effect=FileNotFoundError("envelope vanished")):
                err = self.adjudicate("approved", key="f04-enoent", expect=2)
            self.assertEqual((err["code"], err["kind"], err["path"]), ("E_FIELD_OUT_OF_RANGE", "input_error", "/evidence"))
            self.assertFalse(self.events("proposal.decided"))

        with self.subTest(case="pending_recovery_eio_classified_as_system_error"):
            self.leave_pending_approval()
            with patch.object(supervisor_loop, "_find_envelope", side_effect=OSError(errno.EIO, "disk read failed")):
                err = self.adjudicate("approved", key="pending", expect=3)
            self.assertEqual((err["code"], err["kind"]), ("E_INTERNAL", "system_error"))
            self.assertFalse(self.events("proposal.decided"))
        self.unchanged_old_round(1)
