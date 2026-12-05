"""Exercise the resident redispatch seam with a verified offline ledger."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import Future
from contextlib import nullcontext
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from threading import Event
from unittest.mock import Mock, patch

from codist import channel_adapter, next_model, review_channel, review_lenses, submit, supervisor_budget, supervisor_converge, supervisor_judge, supervisor_loop, supervisor_preview, supervisor_reconcile, supervisor_wake, worker, worker_status
from codist.canonical import content_hash
from codist.declarations import drawing_hash
from tests import test_m10_preflight as preflight_tests, test_supervisor_wake as wake_tests
from tests.review_fakes import baseline_answer
from tests.test_worker_entry import TARGET

MANIFEST = supervisor_judge.REDISPATCH_PATH.lstrip("/")
ERROR = "E_FIELD_OUT_OF_RANGE"


class DispatchWiring(unittest.TestCase):
    def resident(self, successor=False, fixture_type=wake_tests.Fixture):
        harness = fixture_type()
        self.addCleanup(harness.doCleanups)
        harness.setUp()
        repo = harness.fixture
        repo.add("milestone.closed", {"milestone_id": "M8", "evidence_digest": "c" * 64}, "milestone", "M8", role="validator")
        if successor:
            plan = json.loads((repo.root / "docs/plan.milestones.json").read_bytes())
            plan["milestones"].append({"id": "M9"})
            repo.put("docs/plan.milestones.json", plan)
            repo.add("milestones.confirmed", {**harness.events("milestones.confirmed")[0]["payload"],
                     "plan_digest": content_hash(plan), "milestone_count": 2}, "milestone", "PLAN", role="validator")
            drawing = {**repo.drawing, "drawing_id": "DRW-0002", "milestone": "M9"}
            repo.document("drawings/DRW-0002.md", "codist-drawing", drawing)
            repo.add("drawing.validated", {**harness.events("drawing.validated")[0]["payload"], "drawing_id": "DRW-0002",
                     "milestone": "M9", "drawing_hash": drawing_hash(drawing)}, "drawing", "DRW-0002", role="validator")
        service = harness.service()
        facts = service.collect_facts(repo.root, events=harness.store.verified_events())
        self.assertEqual((next_model.select_stage(facts), facts["drawing"]["id"]),
                         ("dispatch", "DRW-0002") if successor else ("done", "DRW-0001"))
        row = supervisor_judge.redispatch_brief(repo.drawing["drawing_id"], 1, repo.drawing["tasks"][0])
        self.worker_prepare = Mock(wraps=worker.prepare)
        service.prepare = self.prepare = Mock(wraps=supervisor_preview.validated_prepare(self.worker_prepare))
        return harness, service, row

    def rejection_rows(self, harness, offset):
        path = harness.wake.loop.ops_log.path
        rows = (json.loads(line) for line in (path.read_bytes()[offset:] if path.exists() else b"").splitlines())
        return [row["data"] for row in rows if row["event"] == "supervisor.wake.rejected"]

    def assert_no_dispatch(self, harness, probe, reason=None, *, offset=0, path=None):
        probe.assert_not_called()
        self.assertEqual(harness.events("dispatch.requested", "dispatch.started"), [])
        if reason:
            records = self.rejection_rows(harness, offset)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["code"], ERROR)
            self.assertIn(reason, records[0]["reason"])
            if path is not None:
                self.assertEqual(records[0]["path"], path)

    def test_resident_redispatch_forwards_target(self):
        for successor in (False, True):
            with self.subTest(successor=successor):
                harness, service, row = self.resident(successor)
                harness.fixture.put(MANIFEST, [row])
                guard = supervisor_converge.ConvergenceAuthorityGate.guard_dispatch
                select, route_fields = supervisor_judge.select_redispatch_candidate, next_model.route_fields
                selected = []

                def record_selection(*args, **kwargs):
                    result = select(*args, **kwargs)
                    selected.append(result)
                    return result

                def route_only_inside_prepare(*args, **kwargs):
                    self.prepare.assert_called_once()
                    return route_fields(*args, **kwargs)

                with (patch.object(service.pool, "submit", return_value=Future()) as launch,
                      patch.object(supervisor_loop, "_read_safe_bytes", wraps=supervisor_loop._read_safe_bytes) as read,
                      patch.object(supervisor_judge, "select_redispatch_candidate", side_effect=record_selection),
                      patch.object(next_model, "route_fields", side_effect=route_only_inside_prepare),
                      patch.object(supervisor_judge, "judge_redispatch", wraps=supervisor_judge.judge_redispatch) as judge,
                      patch.object(supervisor_converge.ConvergenceAuthorityGate, "guard_dispatch", autospec=True, side_effect=guard) as converge):
                    self.assertEqual(harness.tick()["target"], TARGET)
                    self.assertEqual(sum(call.args[1] == supervisor_judge.REDISPATCH_LIST for call in read.call_args_list), 1)
                    self.assertEqual(harness.tick()["action"], "in_flight")
                launch.assert_called_once()
                judge.assert_called_once()
                converge.assert_called_once()
                self.assertEqual(len(selected), 1)
                selected_target, selected_row = selected[0]
                self.assertEqual(selected_target, TARGET)
                self.assertIs(judge.call_args.args[0], selected_row)
                for prepare in (self.prepare, self.worker_prepare):
                    prepare.assert_called_once()
                    self.assertEqual(prepare.call_args.kwargs["dispatch_target"], TARGET)
                    self.assertIs(prepare.call_args.kwargs["redispatch_candidate"], judge.call_args.args[0])
                    self.assertIs(prepare.call_args.kwargs["redispatch_candidate"], selected_row)
                self.assertEqual(judge.call_args.args[0], row)
                self.assertEqual(converge.call_args.kwargs["target"], TARGET)
                self.assertEqual([event["payload"]["target"] for event in harness.events("dispatch.requested")], [TARGET])
                self.assertEqual(len(harness.events("dispatch.started")), 1)

    def test_resident_redispatch_denial_does_not_launch(self):
        for successor, drift in ((False, False), (True, False), (True, True)):
            with self.subTest(successor=successor, drift=drift), patch.object(channel_adapter, "probe") as probe:
                harness, service, row = self.resident(successor)
                if successor:
                    harness.fixture.put(MANIFEST, [row | ({"revision": 2} if drift else {"task_id": "T99"})])
                log = service.loop.ops_log.path
                offset = log.stat().st_size if log.exists() else 0
                before = harness.events("dispatch.requested", "dispatch.started")
                with patch.object(service, "start", wraps=service.start) as start:
                    outcome = harness.tick()
                    self.assertEqual(harness.events("dispatch.requested", "dispatch.started"), before)
                    rejected = self.rejection_rows(harness, offset)
                    again = harness.tick()
                start.assert_not_called()
                self.assertEqual(harness.events("dispatch.requested", "dispatch.started"), before)
                self.assertEqual(self.rejection_rows(harness, offset), rejected)
                if successor:
                    self.assertIsNotNone(outcome)
                    self.assertEqual(outcome["action"], "wake")
                    self.assertEqual(outcome["trigger"], supervisor_wake.WAKE_INVALID)
                    self.assertEqual(again["action"], "paused")
                    if not drift:
                        self.assertIn("active drawing does not match the verified next route", harness.pull()["reason"])
                        self.assertEqual(self.rejection_rows(harness, offset), [])
                else:
                    self.assertIsNone(outcome)
                    self.assertIsNone(again)
                    self.assertFalse((harness.root / supervisor_wake.WAKE_PATH).exists())
                    self.assertEqual(self.rejection_rows(harness, offset), [])
                self.assertEqual(self.worker_prepare.call_count, int(drift))
                self.assert_no_dispatch(harness, probe, "revision mismatch" if drift else None, offset=offset)

    def test_resident_redispatch_rejects_invalid_list(self):
        for mode in ("malformed", "duplicate", "reversed", "oversized", "unreadable", "link", "out_of_root"):
            with self.subTest(mode=mode), patch.object(channel_adapter, "probe") as probe:
                harness, service, row = self.resident(True)
                log = service.loop.ops_log.path
                offset = log.stat().st_size if log.exists() else 0
                before = harness.events("dispatch.requested", "dispatch.started")
                start = self.enterContext(patch.object(service, "start", wraps=service.start))
                if mode == "link":
                    external = harness.fixture.put("isolated-home/redispatch-list.json", [row]).parent
                    parent = (harness.root / MANIFEST).parent
                    parent.parent.mkdir()
                    if os.name == "nt":
                        subprocess.run(["cmd", "/c", "mklink", "/J", str(parent), str(external)], check=True, capture_output=True)
                    else:
                        parent.symlink_to(external, target_is_directory=True)
                    harness.tick()
                else:
                    path = harness.fixture.put(MANIFEST, {"malformed": "[", "duplicate": [row, row],
                        "reversed": [row | {"task_id": "T02"}, row], "oversized": " " * 65537}.get(mode, [row]))
                    real_open, real_resolve = Path.open, Path.resolve
                    with (patch.object(Path, "open", lambda file, *args, **kwargs: (_ for _ in ()).throw(PermissionError("unreadable list")) if file == path and mode == "unreadable" else real_open(file, *args, **kwargs)),
                          patch.object(Path, "resolve", lambda file, *args, **kwargs: harness.root.parent / file.name if file == path and mode == "out_of_root" else real_resolve(file, *args, **kwargs))):
                        harness.tick()
                self.prepare.assert_not_called()
                start.assert_not_called()
                self.assertEqual(harness.events("dispatch.requested", "dispatch.started"), before)
                self.assert_no_dispatch(harness, probe, MANIFEST, offset=offset, path=supervisor_judge.REDISPATCH_PATH)

    def test_resident_redispatch_settles_after_manifest_removed(self):
        for remove in (False, True):
            with self.subTest(remove=remove):
                harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
                manifest = harness.fixture.put(MANIFEST, [row])
                before = harness.events("drawing.activated", "task.activated", "grant.issued")
                with patch.object(service, "start", wraps=service.start) as start:
                    harness.launch_review()
                    manifest.unlink()
                    self.assertEqual((harness.tick() or {}).get("action"), "complete")
                    self.assertEqual(len(harness.events("dispatch.ended", "task.completed")), 2)
                    facts = service.collect_facts(harness.root, events=harness.store.verified_events())
                    self.assertEqual(next_model.select_stage(facts), "done")
                    self.assertIsNone(facts.get("current_task"))
                    manifest = harness.fixture.put(MANIFEST, [])
                    if remove:
                        manifest.unlink()
                    self.assertEqual((harness.tick() or {}).get("action"), "reviewing")
                    self.assertEqual((harness.tick() or {}).get("action"), "accept")
                    self.assertIsNone(harness.tick())
                start.assert_called_once()
                request, = harness.events("dispatch.requested")
                self.assertEqual(request["payload"]["target"], TARGET)
                self.assertEqual(len(harness.events("dispatch.started")), 1)
                self.assertEqual([event["type"] for event in harness.events("task.completed", "review.requested", "task.accepted")
                                  if event["type"] != "review.requested" or event["payload"]["review_id"] == f"code:{request['payload']['dispatch_id']}"],
                                 ["task.completed", "review.requested", "task.accepted"])
                self.assertEqual(harness.events("drawing.activated", "task.activated", "grant.issued"), before)

    def test_resident_redispatch_rechecks_guidance_before_probe(self):
        harness, service, row = self.resident()
        harness.fixture.put(MANIFEST, [row])
        guidance = f"dispatch/{TARGET}/task_guidance.md"
        harness.fixture.put(guidance, "Use the offline fixture.")
        config = worker._config

        def drift(root):
            harness.fixture.put(guidance, "Use the updated offline fixture.")
            return config(root)

        with (patch.object(worker, "_config", side_effect=drift) as change,
              patch.object(channel_adapter, "probe", side_effect=wake_tests.available) as probe,
              patch.object(service, "start", wraps=service.start) as start):
            outcome = harness.tick()
        change.assert_called_once()
        start.assert_not_called()
        self.assertEqual(outcome["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertIn("task_guidance changed", harness.pull()["reason"])
        self.assert_no_dispatch(harness, probe)

    def test_advance_rejects_stale_drawing_before_reading_evidence(self):
        for boundary, reason in (("revision", "active drawing pin"), ("reopen", "closed or reopened")):
            with self.subTest(boundary=boundary):
                harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
                harness.fixture.put(MANIFEST, [row])
                harness.launch_review()
                request, = harness.events("dispatch.requested")
                payload = request["payload"]
                ended = service._consume(harness.now, harness.store.verified_events(), payload["dispatch_id"], payload["runner"]["run_id"])
                self.assertIsNotNone(ended)
                registered, = harness.events("drawing.validated")
                drawing_id = registered["payload"]["drawing_id"]
                repo = harness.fixture
                if boundary == "revision":
                    revised = repo.drawing | {"revision": 2}
                    repo.document(f"drawings/archive/{drawing_id}.rev1.md", "codist-drawing", repo.drawing)
                    repo.document(f"drawings/{drawing_id}.md", "codist-drawing", revised)
                    repo.add("drawing.validated", registered["payload"] | {"revision": 2, "drawing_hash": drawing_hash(revised)},
                             "drawing", drawing_id, role="validator", rev=2)
                    repo.add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 2}}, "drawing", drawing_id, rev=2)
                else:
                    fields = {"drawing_id": drawing_id, "revision": 1, "reason": "offline boundary",
                              "capability_ref": "operator@offline:boundary", "scope": []}
                    repo.add("drawing.closed", fields | {"drawing_hash": registered["payload"]["drawing_hash"], "handover": []},
                             "drawing", drawing_id, role="validator")
                    repo.add("drawing.reopened", fields | {"approved_by": "operator"}, "drawing", drawing_id)
                events = harness.store.verified_events()
                with (patch.object(supervisor_wake.worker_receipt, "terminal_evidence",
                                   side_effect=lambda *args: self.fail("stale attempt reached evidence validation")) as evidence,
                      patch.object(supervisor_wake.process_tree, "run_registered_gate") as gate,
                      self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, reason) as refusal):
                    service._advance(harness.now, events, request, ended)
                self.assertEqual(refusal.exception.code, supervisor_wake.WAKE_INVALID)
                evidence.assert_not_called()
                gate.assert_not_called()
                self.assertEqual(harness.store.verified_events(), events)
                self.assertEqual(harness.events("task.completed", "task.accepted"), [])

    def test_drawing_binding_is_rechecked_under_each_progress_write_lock(self):
        from contextlib import contextmanager

        for expected in ("complete", "reviewing", "accept"):
            with self.subTest(action=expected):
                harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
                harness.fixture.put(MANIFEST, [row])
                harness.launch_review()
                request, = harness.events("dispatch.requested")
                if expected != "complete":
                    self.assertEqual(harness.tick()["action"], "complete")
                if expected == "accept":
                    self.assertEqual(harness.tick()["action"], "reviewing")
                if expected == "complete":
                    payload = request["payload"]
                    service._consume(harness.now, harness.store.verified_events(), payload["dispatch_id"], payload["runner"]["run_id"])
                ended, = harness.events("dispatch.ended")
                events = harness.store.verified_events()
                lock = harness.store.locked
                registered, = harness.events("drawing.validated")
                drawing_id = registered["payload"]["drawing_id"]
                fields = {"drawing_id": drawing_id, "revision": 1, "reason": "offline boundary",
                          "capability_ref": "operator@offline:boundary", "scope": []}

                @contextmanager
                def drift_at_lock_entry():
                    with patch.object(harness.store, "locked", lock):
                        harness.fixture.add("drawing.closed", fields | {"drawing_hash": registered["payload"]["drawing_hash"], "handover": []},
                                            "drawing", drawing_id, role="validator")
                        harness.fixture.add("drawing.reopened", fields | {"approved_by": "operator"}, "drawing", drawing_id)
                    with lock():
                        yield

                with (patch.object(harness.store, "locked", drift_at_lock_entry),
                      self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "closed or reopened")):
                    service._advance(harness.now, events, request, ended)
                self.assertEqual([event["type"] for event in harness.store.verified_events()[len(events):]],
                                 ["drawing.closed", "drawing.reopened"])

    def test_blocked_later_dispatch_does_not_hide_completed_task(self):
        harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
        manifest = harness.fixture.put(MANIFEST, [row])
        harness.launch_review()
        manifest.unlink()
        self.assertEqual(harness.tick()["action"], "complete")
        request, = harness.events("dispatch.requested")
        started, = harness.events("dispatch.started")
        drawing_id = TARGET.split("/")[0]
        task = {"drawing_id": drawing_id, "task_id": "T02"}
        target, dispatch_id = f"{drawing_id}/T02", "D-later"
        runner = request["payload"]["runner"] | {"run_id": "c" * 32}
        harness.fixture.add("task.activated", task, "task", target)
        harness.store.append("dispatch.requested", supervisor_wake.ACTOR, {"kind": "dispatch", "id": dispatch_id},
                             request["payload"] | {"task_id": "T02", "target": target, "dispatch_id": dispatch_id, "runner": runner}, at=harness.now.isoformat())
        harness.store.append("dispatch.started", supervisor_wake.ACTOR, {"kind": "dispatch", "id": dispatch_id},
                             started["payload"] | {"dispatch_id": dispatch_id, "runner": runner}, at=harness.now.isoformat())
        harness.fixture.add("task.blocked", task | {"code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "inspect",
                            "default_if_ignored": "remain blocked"}, "task", target)
        with (patch.object(service, "_consume", wraps=service._consume) as consume,
              patch.object(service, "start", wraps=service.start) as start):
            self.assertEqual(harness.tick(), {"action": "reviewing", "target": TARGET})
            self.assertEqual(harness.tick()["action"], "accept")
        consume.assert_not_called()
        start.assert_not_called()
        accepted, = harness.events("task.accepted")
        self.assertEqual(accepted["object"], {"kind": "task", "id": TARGET, "rev": 1})

    def test_unblocked_to_repairing_does_not_replay_dispatch(self):
        harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
        manifest = harness.fixture.put(MANIFEST, [row])
        harness.launch_review()
        manifest.unlink()
        self.assertEqual(harness.tick()["action"], "complete")
        before = harness.events("task.completed", "review.requested", "task.accepted")
        drawing_id, task_id = TARGET.split("/")
        task = {"drawing_id": drawing_id, "task_id": task_id}
        harness.fixture.add("task.blocked", task | {"code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "inspect",
                            "default_if_ignored": "remain blocked"}, "task", TARGET)
        harness.fixture.add("task.unblocked", task | {"to": "repairing"}, "task", TARGET)
        states, attempts = supervisor_judge.resident_attempts(harness.store.verified_events())
        self.assertEqual(states[TARGET], "repairing")
        self.assertEqual(attempts[TARGET].refusal, "cannot settle task in repairing")
        with (patch.object(service, "_settle", wraps=service._settle) as settle,
              patch.object(service, "start", wraps=service.start) as start):
            self.assertIsNone(harness.tick())
        settle.assert_not_called()
        start.assert_not_called()
        self.assertEqual(harness.events("task.completed", "review.requested", "task.accepted"), before)

    def test_external_actor_uses_same_binding_before_and_after_dispatch_ended(self):
        from codist import ledger_core

        external = {"role": "operator", "id": "codist.flow"}
        dispatch_roles = {kind: frozenset({"operator", "supervisor"})
                          for kind in ("dispatch.requested", "dispatch.started", "dispatch.ended")}
        for already_ended in (False, True):
            for reactivate in (False, True):
                with self.subTest(already_ended=already_ended, reactivate=reactivate):
                    harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
                    harness.fixture.put(MANIFEST, [row])
                    with (patch.object(supervisor_wake, "ACTOR", external),
                          patch.dict(ledger_core._CAPABILITIES, dispatch_roles)):
                        harness.launch_review()
                        request, started = harness.events("dispatch.requested", "dispatch.started")
                        self.assertEqual((request["actor"], started["actor"]), (external, external))
                        if already_ended:
                            payload = request["payload"]
                            ended = service._consume(harness.now, harness.store.verified_events(), payload["dispatch_id"], payload["runner"]["run_id"])
                            self.assertEqual(ended["actor"], external)
                    service.active = None
                    if reactivate:
                        drawing_id, task_id = TARGET.split("/")
                        harness.fixture.add("task.activated", {"drawing_id": drawing_id, "task_id": task_id}, "task", TARGET)
                        (harness.root / MANIFEST).unlink()
                    events = harness.store.verified_events()
                    projection = supervisor_judge.resident_attempts
                    with (patch.object(supervisor_judge, "resident_attempts", wraps=projection) as binding,
                          patch.dict(ledger_core._CAPABILITIES, dispatch_roles),
                          patch.object(service, "_consume", wraps=service._consume) as consume,
                          patch.object(service, "_settle", wraps=service._settle) as settle):
                        attempt = projection(events)[1][TARGET]
                        self.assertEqual(attempt.request, request)
                        self.assertEqual(attempt.refusal, "dispatch is outside the current task activation" if reactivate else None)
                        outcome = harness.tick()
                    self.assertTrue(any(call.args[0] == events for call in binding.call_args_list))
                    self.assertEqual(consume.call_count, int(not already_ended and not reactivate))
                    self.assertEqual(settle.call_count, int(already_ended and not reactivate))
                    self.assertEqual((outcome or {}).get("action"), (None if already_ended else "wake") if reactivate else "complete")
                    self.assertEqual(len(harness.events("task.completed")), int(not reactivate))

    def test_request_after_latest_completion_cannot_borrow_review(self):
        harness, service = self.twice_completed_resident()
        (harness.root / MANIFEST).unlink()
        older = harness.events("dispatch.requested")[-1]
        dispatch_id = "D-after-completion"
        latest = harness.store.append("dispatch.requested", supervisor_wake.ACTOR, {"kind": "dispatch", "id": dispatch_id},
                                      older["payload"] | {"dispatch_id": dispatch_id}, at=harness.now.isoformat())
        attempt = supervisor_judge.resident_attempts(harness.store.verified_events())[1][TARGET]
        self.assertEqual(attempt.request, latest)
        self.assertGreater(latest["seq"], harness.events("task.completed")[-1]["seq"])
        self.assertEqual((attempt.state, attempt.refusal),
                         ("completed", "dispatch does not precede task completion in this activation"))
        with patch.object(service, "_settle", wraps=service._settle) as settle:
            self.assertIsNone(harness.tick())
        settle.assert_not_called()
        self.assertEqual(harness.events("task.accepted"), [])

    def test_validated_prepare_leaves_positional_only_pre_probe_unset(self):
        harness, service, row = self.resident()
        harness.fixture.put(MANIFEST, [row])
        seen = []

        def prepare(root, now, pre_probe=None, /, *, dispatch_id, run_id, guidance, dispatch_target, redispatch_candidate):
            seen.append(pre_probe)
            return worker.prepare(root, now, dispatch_id=dispatch_id, run_id=run_id, guidance=guidance,
                                  dispatch_target=dispatch_target, redispatch_candidate=redispatch_candidate)

        service.prepare = supervisor_preview.validated_prepare(prepare)
        with (patch.object(service.pool, "submit", return_value=Future()),
              patch.object(channel_adapter, "probe", side_effect=wake_tests.available)):
            self.assertEqual(harness.tick()["action"], "dispatch")
        self.assertEqual(seen, [None])

    def block_current(self, harness):
        drawing_id, task_id = TARGET.split("/")
        task = {"drawing_id": drawing_id, "task_id": task_id}
        harness.fixture.add("task.blocked", task | {"code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "inspect",
                            "default_if_ignored": "remain blocked"}, "task", TARGET)
        return task

    def completed_resident(self):
        harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
        harness.fixture.put(MANIFEST, [row])
        harness.launch_review()
        self.assertEqual(harness.tick()["action"], "complete")
        return harness, service

    def twice_completed_resident(self):
        """Replay a legacy second request without authorizing it through today's dispatch gates."""
        harness, service = self.completed_resident()
        task = self.block_current(harness)
        harness.fixture.add("task.unblocked", task | {"to": "current"}, "task", TARGET)
        harness.now += timedelta(seconds=1)
        drawing = harness.fixture.drawing
        candidate = supervisor_judge.redispatch_brief(drawing["drawing_id"], 1, drawing["tasks"][0])
        with (patch.object(channel_adapter, "execute", side_effect=harness.publish_fake_review),
              patch.object(supervisor_judge, "judge_redispatch"),
              patch.object(supervisor_converge.ConvergenceAuthorityGate, "guard_dispatch")):
            self.assertEqual(service._launch(harness.now, TARGET, dispatch_target=TARGET, redispatch_candidate=candidate)["action"], "dispatch")
            service.active.future.result(timeout=10)
        self.assertEqual(harness.tick()["action"], "complete")
        first_request, second_request = harness.events("dispatch.requested")
        first_completion, second_completion = harness.events("task.completed")
        self.assertLess(first_request["seq"], first_completion["seq"])
        self.assertLess(first_completion["seq"], second_request["seq"])
        self.assertLess(second_request["seq"], second_completion["seq"])
        return harness, service

    def test_latest_completed_request_can_review_and_accept(self):
        harness, _ = self.twice_completed_resident()
        latest = harness.events("dispatch.requested")[-1]["payload"]["dispatch_id"]
        self.assertEqual((harness.tick() or {}).get("action"), "reviewing")
        self.assertEqual((harness.tick() or {}).get("action"), "accept")
        accepted, = harness.events("task.accepted")
        self.assertEqual(accepted["payload"]["review_id"], f"code:{latest}")
        self.assertEqual(len(harness.events("task.completed")), 2)

    def replay_dispatch_fact(self, harness, kind, did):
        payload = harness.events(kind)[0]["payload"] | {"dispatch_id": did}
        return harness.store.append(kind, supervisor_wake.ACTOR, {"kind": "dispatch", "id": did},
                                    payload, at=harness.now.isoformat())

    def test_request_before_completion_but_start_after_cannot_borrow_review(self):
        harness, service = self.twice_completed_resident()
        did = "D-late-start"
        request = self.replay_dispatch_fact(harness, "dispatch.requested", did)
        completion = harness.events("task.completed")[-1]
        completed = harness.fixture.add("task.completed", completion["payload"], "task", TARGET)
        started = self.replay_dispatch_fact(harness, "dispatch.started", did)
        ended = self.replay_dispatch_fact(harness, "dispatch.ended", did)
        self.assertTrue(request["seq"] < completed["seq"] < started["seq"] < ended["seq"])
        with patch.object(supervisor_wake.worker_receipt, "terminal_evidence",
                          side_effect=AssertionError("unbound dispatch reached terminal evidence")) as evidence:
            with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "not attributable"):
                service._advance(harness.now, harness.store.verified_events(), request, ended)
        evidence.assert_not_called()
        self.assertNotIn(f"code:{did}", [row["payload"]["review_id"] for row in harness.events("review.requested")])

    def test_legacy_completion_requires_unique_owner_but_explicit_id_disambiguates(self):
        harness, _ = self.completed_resident()
        for did in ("D-candidate-one", "D-candidate-two"):
            for kind in ("dispatch.requested", "dispatch.started", "dispatch.ended"):
                self.replay_dispatch_fact(harness, kind, did)
        completion = harness.events("task.completed")[0]
        harness.fixture.add("task.completed", completion["payload"], "task", TARGET)
        history = harness.store.verified_events()
        for explicit in (None, "D-candidate-one", "D-candidate-two"):
            with self.subTest(explicit=explicit):
                payload = history[-1]["payload"] | ({"dispatch_id": explicit} if explicit else {})
                attempt = supervisor_judge.resident_attempts(history[:-1] + [history[-1] | {"payload": payload}])[1][TARGET]
                self.assertEqual(attempt.can_settle, explicit == "D-candidate-two")

    def test_legacy_completion_excludes_nonzero_return_from_success_candidates(self):
        for exit_code in (1, 0):
            with self.subTest(exit_code=exit_code):
                harness, _ = self.completed_resident()
                for did in ("D-legacy", "D-ready"):
                    for kind in ("dispatch.requested", "dispatch.started"):
                        self.replay_dispatch_fact(harness, kind, did)
                    payload = harness.events("dispatch.ended")[0]["payload"] | {"dispatch_id": did}
                    if did == "D-legacy":
                        payload.update(exit_code=exit_code, excerpt={})
                    harness.store.append("dispatch.ended", supervisor_wake.ACTOR, {"kind": "dispatch", "id": did},
                                         payload, at=harness.now.isoformat())
                completion = harness.events("task.completed")[0]
                harness.fixture.add("task.completed", completion["payload"], "task", TARGET)
                attempt = supervisor_judge.resident_attempts(harness.store.verified_events())[1][TARGET]
                self.assertEqual(attempt.request["payload"]["dispatch_id"], "D-ready")
                self.assertIs(attempt.can_settle, exit_code == 1)

    def test_unblock_without_open_block_cannot_reopen_review(self):
        cases = [(state, False) for state in ("repairing", "skipped", "pending", "accepted")]
        for state, insert_block in cases + [("accepted", True), ("skipped", True)]:
            with self.subTest(state=state, insert_block=insert_block):
                harness, service = self.completed_resident()
                request, = harness.events("dispatch.requested")
                ended, = harness.events("dispatch.ended")
                task = harness.events("task.completed")[0]["payload"]
                if state == "repairing":
                    harness.fixture.add("task.repairing", task, "task", TARGET)
                elif state in ("skipped", "pending"):
                    authorization = task | {"capability_ref": "operator@test:offline", "reason": "defer in fixture"}
                    harness.fixture.add("task.skipped", authorization | {"kind": "deferred"}, "task", TARGET)
                    if state == "pending":
                        harness.fixture.add("task.resumed", authorization, "task", TARGET)
                else:
                    self.assertEqual(harness.tick()["action"], "reviewing")
                    self.assertEqual(harness.tick()["action"], "accept")
                before = harness.events("task.accepted")
                if insert_block:
                    self.block_current(harness)
                harness.fixture.add("task.unblocked", task | {"to": "reviewing"}, "task", TARGET)
                history = harness.store.verified_events()
                with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, f"cannot settle task in {state}"):
                    service._advance(harness.now, history, request, ended)
                self.assertEqual(supervisor_judge.resident_attempts(history)[0][TARGET], state)
                self.assertEqual(harness.events("task.accepted"), before)
                if state == "accepted":
                    review_id = f"code:{request['payload']['dispatch_id']}"
                    self.assertEqual([row["payload"]["review_id"] for row in harness.events("task.accepted")].count(review_id), 1)

    def test_accepted_attempt_cannot_accept_again_through_intermediate_events(self):
        for intermediates in ((), ("blocked",), ("repairing", "blocked")):
            with self.subTest(intermediates=intermediates):
                harness, _ = self.completed_resident()
                self.assertEqual(harness.tick()["action"], "reviewing")
                self.assertEqual(harness.tick()["action"], "accept")
                accepted, = harness.events("task.accepted")
                request, = harness.events("dispatch.requested")
                review_id = f"code:{request['payload']['dispatch_id']}"
                self.assertEqual(accepted["payload"]["review_id"], review_id)
                drawing_id, task_id = TARGET.split("/")
                task = {"drawing_id": drawing_id, "task_id": task_id}
                for state in intermediates:
                    if state == "blocked":
                        self.block_current(harness)
                    else:
                        harness.fixture.add("task.repairing", task, "task", TARGET)
                harness.fixture.add("task.unblocked", task | {"to": "reviewing"}, "task", TARGET)
                result = harness.tick()
                self.assertEqual([row["payload"]["review_id"] for row in harness.events("task.accepted")].count(review_id), 1)
                self.assertNotEqual((result or {}).get("action"), "accept")
                self.assertEqual(supervisor_judge.resident_attempts(harness.store.verified_events())[0][TARGET], "accepted")
                harness.fixture.add("task.activated", task, "task", TARGET)
                self.assertEqual(supervisor_judge.resident_attempts(harness.store.verified_events())[0][TARGET], "active")

    def test_completed_attempt_cannot_complete_or_launch_after_unblock_current(self):
        harness, service = self.completed_resident()
        self.assert_completed_attempt_cannot_replay(harness, service)

    def test_latest_completion_cannot_repeat_after_unblock_current(self):
        harness, service = self.twice_completed_resident()
        self.assert_completed_attempt_cannot_replay(harness, service)

    def assert_completed_attempt_cannot_replay(self, harness, service):
        task = self.block_current(harness)
        harness.fixture.add("task.unblocked", task | {"to": "current"}, "task", TARGET)
        before = harness.events("task.completed", "dispatch.requested")
        with (patch.object(supervisor_wake.worker_receipt, "terminal_evidence", wraps=supervisor_wake.worker_receipt.terminal_evidence) as evidence,
              patch.object(supervisor_wake, "_read", wraps=supervisor_wake._read) as read,
              patch.object(supervisor_wake.process_tree, "run_registered_gate", wraps=supervisor_wake.process_tree.run_registered_gate) as gate,
              patch.object(service, "_launch", return_value={"action": "unexpected_dispatch"}) as launch):
            outcome = harness.tick()
        self.assertEqual(harness.events("task.completed", "dispatch.requested"), before)
        evidence.assert_not_called()
        read.assert_not_called()
        gate.assert_not_called()
        launch.assert_not_called()
        self.assertEqual(outcome["action"], "wake")

    def test_invalid_unblock_active_does_not_change_blocked_state(self):
        harness, _ = self.completed_resident()
        task = self.block_current(harness)
        harness.fixture.add("task.unblocked", task | {"to": "active"}, "task", TARGET)
        states, attempts = supervisor_judge.resident_attempts(harness.store.verified_events())
        self.assertEqual(states[TARGET], "blocked")
        self.assertEqual(attempts[TARGET].refusal, "cannot settle task in blocked")

    def test_unblock_to_completed_or_reviewing_can_still_accept(self):
        for destination in ("completed", "reviewing"):
            with self.subTest(destination=destination):
                harness, _ = self.completed_resident()
                if destination == "reviewing":
                    self.assertEqual(harness.tick()["action"], "reviewing")
                    task = self.block_current(harness)
                    harness.fixture.add("task.unblocked", task | {"to": "reviewing"}, "task", TARGET)
                    self.assertEqual(supervisor_judge.resident_attempts(harness.store.verified_events())[0][TARGET], "reviewing")
                task = self.block_current(harness)
                self.assertEqual(supervisor_judge.resident_attempts(harness.store.verified_events())[0][TARGET], "blocked")
                harness.fixture.add("task.unblocked", task | {"to": destination}, "task", TARGET)
                if destination == "completed":
                    self.assertEqual(harness.tick()["action"], "reviewing")
                self.assertEqual(harness.tick()["action"], "accept")
                self.assertEqual(len(harness.events("task.completed")), 1)

    def test_refused_orphan_still_surfaces_pending_signals_once(self):
        for trigger in ("propose_pending", "risk_note", supervisor_wake.WAKE_INVALID, None):
            with self.subTest(trigger=trigger):
                harness, service, row = self.resident()
                harness.fixture.put(MANIFEST, [row])
                with (patch.object(service.pool, "submit", return_value=Future()),
                      patch.object(channel_adapter, "probe", side_effect=wake_tests.available)):
                    self.assertEqual(harness.tick()["action"], "dispatch")
                service.active = None
                task = self.block_current(harness)
                if trigger == "propose_pending":
                    harness.fixture.add("proposal.raised", task | {"proposal_id": "P-open", "kind": "continue",
                                        "reason": "operator decision needed"}, "proposal", "P-open", role="worker")
                elif trigger == "risk_note":
                    harness.fixture.add("note.recorded", {"note_id": "N-open", "kind": "risk", "text": "fake note",
                                        "affects_current": True}, "note", "N-open", role="worker")
                elif trigger is not None:
                    harness.fixture.put("run/inbox/stray.done.json", {})
                before = harness.store.verified_events()
                with (patch.object(service, "_consume", wraps=service._consume) as consume,
                      patch.object(service.loop.ops_log, "append", wraps=service.loop.ops_log.append) as log):
                    packet_path = harness.root / supervisor_wake.WAKE_PATH
                    first = harness.tick()
                    consume.assert_not_called()
                    self.assertEqual(first["action"], "wake" if trigger else "in_flight")
                    packet = packet_path.read_bytes() if packet_path.exists() else None
                    self.assertEqual(json.loads(packet)["trigger"] if packet else None, trigger)
                    logged = tuple(log.call_args_list)
                    self.assertEqual(harness.tick()["action"], "paused" if trigger else "in_flight")
                    self.assertEqual(packet_path.read_bytes() if packet_path.exists() else None, packet)
                    self.assertEqual(tuple(log.call_args_list), logged)
                consume.assert_not_called()
                self.assertEqual(harness.store.verified_events(), before)
                self.assertEqual(harness.events("task.completed", "task.accepted"), [])

    def test_local_inflight_without_resident_owner_pauses_once_without_consuming(self):
        for cause, reason in (("reactivated", "dispatch is outside the current task activation"),
                              ("superseded", "no matching resident request"),
                              ("live_sibling", "dispatch is outside the current task activation")):
            with self.subTest(cause=cause):
                harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
                harness.fixture.put(MANIFEST, [row])
                harness.launch_review()
                request, = harness.events("dispatch.requested")
                payload = request["payload"]
                did, run_id = payload["dispatch_id"], payload["runner"]["run_id"]
                envelope = harness.root / "run" / "inbox" / f"{run_id}.done.json"
                raw = envelope.read_bytes()
                drawing_id, task_id = TARGET.split("/")
                task = {"drawing_id": drawing_id, "task_id": task_id}
                if cause == "live_sibling":
                    sibling = self.start_sibling(harness)
                    started = harness.events("dispatch.started")[-1]
                    active = service.active
                    sibling_run_id = started["payload"]["runner"]["run_id"]
                    run = replace(active.run, dispatch_id=sibling, run_id=sibling_run_id, run_dir=active.run.run_dir.with_name(sibling_run_id),
                                  route=active.run.route | {"target": f"{drawing_id}/T02"})
                    service.active = supervisor_wake.ActiveRun(run, started, supervisor_wake.process_tree.TreeControl(), Future())
                    self.assertEqual(harness.tick()["action"], "in_flight")
                else:
                    service.active = None
                if cause != "superseded":
                    harness.fixture.add("task.activated", task, "task", TARGET)
                harness.fixture.add("proposal.raised", task | {"proposal_id": "P-ownerless", "kind": "continue",
                                    "reason": "operator decision needed"}, "proposal", "P-ownerless", role="worker")
                if cause == "superseded":
                    harness.store.append("dispatch.requested", supervisor_wake.ACTOR, {"kind": "dispatch", "id": "D-pending"},
                                         payload | {"dispatch_id": "D-pending", "runner": payload["runner"] | {"run_id": "d" * 32}},
                                         at=harness.now.isoformat())
                history = harness.store.verified_events()
                packet_path, log_path = harness.root / supervisor_wake.WAKE_PATH, service.loop.ops_log.path
                offset = log_path.stat().st_size if log_path.exists() else 0
                with (patch.object(service, "publish", wraps=service.publish) as publish,
                      patch.object(service, "_consume", wraps=service._consume) as consume):
                    self.assertEqual(harness.tick()["action"], "wake")
                    packet = packet_path.read_bytes()
                    ops = log_path.read_bytes()
                    record = {"code": supervisor_wake.WAKE_INVALID, "dispatch_id": did, "target": TARGET, "reason": reason}
                    self.assertEqual(json.loads(packet)["trigger"], record["code"])
                    self.assertEqual({key: json.loads(packet)[key] for key in ("dispatch_id", "target", "reason")},
                                     {key: record[key] for key in ("dispatch_id", "target", "reason")})
                    self.assertEqual(self.rejection_rows(harness, offset), [record])
                    self.assertEqual(harness.tick()["action"], "paused")
                    self.assertEqual(packet_path.read_bytes(), packet)
                    self.assertEqual(log_path.read_bytes(), ops)
                    publish.assert_called_once()
                    consume.assert_not_called()
                self.assertEqual(envelope.read_bytes(), raw)
                self.assertEqual(harness.store.verified_events(), history)

    def start_sibling(self, harness, *, revision=1, channel=None):
        request, = harness.events("dispatch.requested")
        started, = harness.events("dispatch.started")
        drawing_id = TARGET.split("/")[0]
        target, dispatch_id = f"{drawing_id}/T02", "D-later"
        runner = request["payload"]["runner"] | {"run_id": "c" * 32}
        if channel is not None:
            runner["channel"] = channel
        harness.fixture.add("task.activated", {"drawing_id": drawing_id, "task_id": "T02"}, "task", target, rev=revision)
        dispatch_obj = {"kind": "dispatch", "id": dispatch_id}
        harness.store.append("dispatch.requested", supervisor_wake.ACTOR, dispatch_obj,
                             request["payload"] | {"task_id": "T02", "target": target, "dispatch_id": dispatch_id, "runner": runner}, at=harness.now.isoformat())
        harness.store.append("dispatch.started", supervisor_wake.ACTOR, dispatch_obj,
                             started["payload"] | {"dispatch_id": dispatch_id, "runner": runner}, at=harness.now.isoformat())
        return dispatch_id

    def test_retired_dispatch_proposal_does_not_wake_new_revision(self):
        harness, service = self.completed_resident()
        for action in ("reviewing", "accept"):
            self.assertEqual(harness.tick()["action"], action)
        repo = harness.fixture
        drawing_id, task_id = TARGET.split("/")
        repo.add("proposal.raised", {"drawing_id": drawing_id, "task_id": task_id, "proposal_id": "P-retired",
                 "kind": "continue", "reason": "retired task"}, "proposal", "P-retired", role="worker")
        registered, = harness.events("drawing.validated")
        revised = repo.drawing | {"revision": 2}
        repo.document(f"drawings/archive/{drawing_id}.rev1.md", "codist-drawing", repo.drawing)
        repo.document(f"drawings/{drawing_id}.md", "codist-drawing", revised)
        repo.add("drawing.validated", registered["payload"] | {"revision": 2, "drawing_hash": drawing_hash(revised)},
                 "drawing", drawing_id, role="validator", rev=2)
        repo.add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 2}}, "drawing", drawing_id, rev=2)
        sibling = self.start_sibling(harness, revision=2)
        with patch.object(service, "_dispatch_signal", wraps=service._dispatch_signal) as signal:
            self.assertEqual(harness.tick()["action"], "in_flight")
        checked, = signal.call_args_list
        self.assertEqual(checked.args[2]["payload"]["dispatch_id"], sibling)
        self.assertEqual(service.budget.read().active.dispatch_id, sibling)
        self.assertFalse((harness.root / supervisor_wake.WAKE_PATH).exists())

    def test_only_unsettled_ended_attempt_wakes_for_open_proposal(self):
        for retired in (False, True):
            with self.subTest(retired=retired):
                harness, service, first_id, sibling, _, _ = self.two_orphans()
                drawing_id = TARGET.split("/")[0]
                task, target = {"drawing_id": drawing_id, "task_id": "T02"}, f"{drawing_id}/T02"
                self.end_sibling(harness, sibling)
                harness.fixture.add("task.blocked", task | {"code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "inspect",
                                    "default_if_ignored": "remain blocked"}, "task", target)
                harness.fixture.add("proposal.raised", task | {"proposal_id": "P-ended", "kind": "continue",
                                    "reason": "await operator"}, "proposal", "P-ended", role="worker")
                if retired:
                    harness.fixture.add("task.accepted", task | {"review_id": f"code:{sibling}"}, "task", target)
                history = harness.store.verified_events()
                attempt = supervisor_judge.resident_attempts(history)[1][target]
                phase = supervisor_judge.AttemptPhase
                self.assertEqual(attempt.phase, phase.RETIRED if retired else phase.ENDED)
                with (patch.object(service, "publish", wraps=service.publish) as publish,
                      patch.object(service, "_consume", wraps=service._consume) as consume):
                    if retired:
                        for _ in range(2):
                            self.assertEqual(harness.tick()["action"], "in_flight")
                        publish.assert_not_called()
                        self.assertEqual([call.args[2] for call in consume.call_args_list], [first_id, first_id])
                    else:
                        self.assertEqual(harness.tick()["action"], "wake")
                        packet = json.loads((harness.root / supervisor_wake.WAKE_PATH).read_bytes())
                        self.assertEqual(packet["trigger"], "propose_pending")
                        self.assertEqual(harness.tick()["action"], "paused")
                        publish.assert_called_once()
                        consume.assert_not_called()
                self.assertEqual(harness.store.verified_events(), history)

    def two_orphans(self, *, limit=3, charged=True, sibling_channel=None):
        harness, service, row = self.resident(fixture_type=wake_tests.DirectDispatch)
        harness.fixture.put(MANIFEST, [row])
        harness.launch_review()
        service.active = None
        request, = harness.events("dispatch.requested")
        dispatch_id = self.start_sibling(harness, channel=sibling_channel)
        envelope = harness.root / "run" / "inbox" / f"{request['payload']['runner']['run_id']}.done.json"
        raw = envelope.read_bytes()
        envelope.unlink()
        memory = {}
        service.budget.config = replace(service.budget.config, max_duty_dispatches=limit, on_breaker="pause")
        disk_read, disk_write = supervisor_budget._read_pinned, supervisor_budget._write_pinned

        def read(pinned, name, logical):
            return memory.get(name) if name == "budget.json" else disk_read(pinned, name, logical)

        def write(pinned, name, data, logical):
            if name == "budget.json":
                memory[name] = data if isinstance(data, bytes) else json.dumps(data).encode()
            else:
                disk_write(pinned, name, data, logical)

        harness.enterContext(patch.object(supervisor_budget, "_read_pinned", side_effect=read))
        harness.enterContext(patch.object(supervisor_budget, "_write_pinned", side_effect=write))
        if charged:
            sibling_request = harness.events("dispatch.requested")[-1]["payload"]
            service.budget.start_run(dispatch_id=dispatch_id, run_id=sibling_request["runner"]["run_id"],
                                     target=sibling_request["target"], worker_type=sibling_request["worker_type"],
                                     started_at=harness.events("dispatch.started")[-1]["at"],
                                     timeout_s=sibling_request["timeout_s"], now=harness.now)
        return harness, service, request["payload"]["dispatch_id"], dispatch_id, envelope, raw

    def end_sibling(self, harness, dispatch_id):
        harness.store.append("dispatch.ended", supervisor_wake.ACTOR, {"kind": "dispatch", "id": dispatch_id},
                             {"dispatch_id": dispatch_id, "outcome": "timeout", "exit_code": None,
                              "error_class": None, "excerpt": {"reason": supervisor_wake.STALE},
                              "tier": 1, "blocked_code": None}, at=harness.now.isoformat())

    def sibling_envelope(self, harness, did, raw):
        run_id = harness.events("dispatch.requested")[-1]["payload"]["runner"]["run_id"]
        harness.fixture.put(f"run/inbox/{run_id}.done.json", json.loads(raw) | {
            "run_id": run_id, "dispatch_id": did, "duration_s": 0,
        })
        return supervisor_reconcile.InflightMeta(did, run_id)

    def fake_sibling_acceptance(self, service, sibling):
        advance = service._advance

        def accept(at, events, requested, ended):
            if requested["payload"]["dispatch_id"] != sibling:
                return advance(at, events, requested, ended)
            target = requested["payload"]["target"]
            service._task_event("task.accepted", target, at, events, dispatch_id=sibling, revision=1, review_id=f"code:{sibling}")
            return {"action": "accept", "target": target}

        return patch.object(service, "_advance", side_effect=accept)

    def test_owner_envelope_finishes_budget_then_existing_orphan_drains(self):
        harness, service, first_id, sibling, envelope, raw = self.two_orphans(limit=1)
        self.sibling_envelope(harness, sibling, raw)
        with (self.fake_sibling_acceptance(service, sibling),
              patch.object(service, "_consume", wraps=service._consume) as consume,
              patch.object(service, "_launch", wraps=service._launch) as launch):
            self.assertEqual(harness.tick()["action"], "accept")
            owner = service.budget.read()
            self.assertEqual((owner.active.dispatch_id, owner.active.status), (sibling, "completed"))
            self.assertEqual((owner.duty.status, owner.duty.dispatches), ("draining_to_pause", 1))
            self.assertFalse(service.budget.can_dispatch())
            with self.assertRaisesRegex(supervisor_budget.BudgetError, "new dispatch rejected"):
                service.budget.start_run(dispatch_id="D-new", run_id="new-run", target=TARGET, worker_type="code",
                                         started_at=harness.now.isoformat(), timeout_s=60, now=harness.now)
            self.assertEqual(service.budget.read(), owner)
            envelope.write_bytes(raw)
            self.assertEqual(harness.tick()["action"], "complete")
            settled = service.budget.read()
            self.assertEqual((settled.active.dispatch_id, settled.active.status), (first_id, "completed"))
            self.assertEqual((settled.duty.status, settled.duty.dispatches), ("paused", 1))
            for action in ("reviewing", "accept"):
                self.assertEqual(harness.tick()["action"], action)
            launch.assert_not_called()
        self.assertEqual([call.args[2] for call in consume.call_args_list], [sibling, first_id])
        self.assertEqual({row["payload"]["review_id"] for row in harness.events("task.accepted")},
                         {f"code:{sibling}", f"code:{first_id}"})

    def test_persisted_owner_end_releases_slot_on_tick_without_recharging(self):
        harness, service, first_id, sibling, _, raw = self.two_orphans()
        meta = self.sibling_envelope(harness, sibling, raw)
        snapshot = supervisor_loop._find_envelope(harness.root, sibling, meta)
        actions = supervisor_reconcile.SupervisorReconcile().plan(harness.store.verified_events(),
                      envelopes={sibling: snapshot}, inflight={sibling: meta}, reconcile_at=harness.now.isoformat())
        ended, = (action for action in actions if action.dispatch_id == sibling)
        self.assertEqual(ended.kind, "record_ended")
        harness.store.append(ended.event_type, supervisor_wake.ACTOR, ended.obj, ended.payload, at=ended.event_at)
        self.assertEqual(service.budget.read().active.status, "running")
        with (self.fake_sibling_acceptance(service, sibling),
              patch.object(service.budget, "begin_run", wraps=service.budget.begin_run) as adopt,
              patch.object(service.budget, "complete_run", wraps=service.budget.complete_run) as finish):
            self.assertEqual(harness.tick()["action"], "accept")
            self.assertEqual(service.budget.read().active.status, "completed")
            self.assertEqual(harness.tick()["action"], "in_flight")
            recovered = service.budget.read()
            self.assertEqual((recovered.active.dispatch_id, recovered.active.status), (first_id, "running"))
            self.assertEqual((recovered.duty.dispatches, recovered.duty.last_dispatch_id), (1, sibling))
            self.assertEqual(harness.tick()["action"], "in_flight")
            self.assertEqual(service.budget.read(), recovered)
        adopt.assert_called_once()
        self.assertEqual(finish.call_args.kwargs["dispatch_id"], sibling)
        finish.assert_called_once()

    def test_recovered_local_kill_keeps_killed_and_finishes_duty_drain(self):
        self.assert_kill_recovery(already_killed=False)

    def test_already_killed_budget_drains_without_changing_run_terminal_state(self):
        self.assert_kill_recovery(already_killed=True)

    def assert_kill_recovery(self, *, already_killed):
        harness, service, first_id, sibling, _, _ = self.two_orphans(limit=1)
        self.end_sibling(harness, first_id)
        obj = {"kind": "dispatch", "id": sibling}
        if already_killed:
            service.budget.confirm_killed(sibling, now=harness.now)
            harness.store.append("dispatch.reconciled", supervisor_wake.ACTOR, obj,
                                 supervisor_reconcile.reconciled_payload(sibling), at=harness.now.isoformat())
        else:
            harness.store.append("dispatch.ended", supervisor_wake.ACTOR, obj, {
                "dispatch_id": sibling, "outcome": "timeout", "exit_code": None, "error_class": None,
                "excerpt": {"reason": "killed", "terminal_state": "killed"}, "tier": 1, "blocked_code": None,
            }, at=harness.now.isoformat())
        before = service.budget.read()
        self.assertEqual(before.active.status, "killed" if already_killed else "running")
        self.assertEqual(before.duty.status, "draining_to_pause")
        self.assertFalse((harness.root / supervisor_wake.WAKE_PATH).exists())
        with (patch.object(service.budget, "complete_run", wraps=service.budget.complete_run) as finish,
              patch.object(service.budget, "confirm_killed", wraps=service.budget.confirm_killed) as kill,
              patch.object(service.budget, "on_inflight_settled", wraps=service.budget.on_inflight_settled) as drain):
            outcome = harness.tick()
            if already_killed:
                self.assertIsNone(outcome)
            else:
                self.assertEqual((outcome["action"], outcome["trigger"]), ("wake", "killed"))
            after = service.budget.read()
            self.assertEqual((after.active.dispatch_id, after.active.status), (sibling, "killed"))
            self.assertEqual(after.duty.status, "paused")
            again = harness.tick()
            self.assertEqual(again, None if already_killed else {"action": "paused", "wake_packet": supervisor_wake.WAKE_PATH.as_posix()})
            self.assertEqual(service.budget.read(), after)
            finish.assert_not_called()
            self.assertEqual(kill.call_count, 0 if already_killed else 1)
            drain.assert_called_once_with(now=harness.now - timedelta(seconds=1), summary={"dispatch_id": sibling})

    def test_pending_local_kill_without_ended_is_not_confirmation(self):
        harness, service, _, sibling, _, _ = self.two_orphans(limit=1)
        harness.now += timedelta(seconds=service.budget.read().active.effective_budget_s + 1)
        wake = service.budget.evaluate(now=harness.now, write_wake=True).wake_packet
        service.budget.intervene(action="kill", dispatch_id=sibling, wake_id=wake["wake_id"],
                                 idempotency_key="pending-kill", confirm_kill=False, now=harness.now)
        (harness.root / supervisor_wake.WAKE_PATH).unlink()
        before = service.budget.read()
        self.assertEqual((before.active.status, before.active.pending_action), ("awaiting_intervention", "kill"))
        self.assertEqual(harness.tick()["action"], "in_flight")
        self.assertEqual(service.budget.read(), before)

    def test_remote_timeout_without_envelope_does_not_complete_budget(self):
        harness, service, _, sibling, _, _ = self.two_orphans(sibling_channel="dsh")
        self.end_sibling(harness, sibling)
        before = service.budget.read()
        with patch.object(service.budget, "complete_run", wraps=service.budget.complete_run) as finish:
            self.assertEqual(harness.tick()["action"], "wake")
        finish.assert_not_called()
        packet = json.loads((harness.root / supervisor_wake.WAKE_PATH).read_bytes())
        self.assertEqual(packet["trigger"], supervisor_wake.REMOTE_UNCONFIRMED)
        self.assertEqual(service.budget.read(), before)

    def test_two_orphans_keep_one_budget_slot_without_blocking_settlement(self):
        harness, service, _, dispatch_id, envelope, raw = self.two_orphans(charged=False)
        with patch.object(service.budget, "begin_run", wraps=service.budget.begin_run) as adopt:
            first_result = harness.tick()
            first = service.budget.read()
            second_result = harness.tick()
            second = service.budget.read()
            self.assertEqual((second.duty.dispatches, second.duty.last_dispatch_id),
                             (first.duty.dispatches, first.duty.last_dispatch_id))
            self.assertEqual((second.duty.dispatches, second.duty.last_dispatch_id, second.duty.breaker_trips), (0, None, 0))
            self.assertEqual((first_result["action"], second_result["action"]), ("in_flight", "in_flight"))
            self.assertEqual(second.active.dispatch_id, dispatch_id)
            adopt.assert_called_once()
            envelope.write_bytes(raw)
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(harness.tick()["action"], action)
            self.assertEqual(service.budget.read().active.dispatch_id, dispatch_id)
            adopt.assert_called_once()

    def test_killed_budget_owner_releases_slot_to_remaining_orphan(self):
        harness, service, first_id, sibling, _, _ = self.two_orphans()
        self.assertEqual(harness.tick()["action"], "in_flight")
        self.assertEqual(service.budget.read().active.dispatch_id, sibling)
        self.end_sibling(harness, sibling)
        service.budget.confirm_killed(sibling, now=harness.now)
        self.assertEqual(service.budget.read().active.status, "killed")
        with (patch.object(service.budget, "begin_run", wraps=service.budget.begin_run) as adopt,
              patch.object(service.budget, "complete_run", wraps=service.budget.complete_run) as finish):
            for _ in range(2):
                self.assertEqual(harness.tick()["action"], "in_flight")
                state = service.budget.read()
                self.assertEqual((state.active.dispatch_id, state.active.status), (first_id, "running"))
                self.assertEqual((state.duty.dispatches, state.duty.breaker_trips), (1, 0))
        finish.assert_not_called()
        adopt.assert_called_once()

    def test_nonowner_settlement_does_not_end_duty_draining(self):
        harness, service, first_id, sibling, envelope, raw = self.two_orphans(limit=1)
        self.assertEqual(harness.tick()["action"], "in_flight")
        envelope.write_bytes(raw)
        self.assertEqual(harness.tick()["action"], "complete")
        ended, = harness.events("dispatch.ended")
        self.assertEqual(ended["payload"]["dispatch_id"], first_id)
        state = service.budget.read()
        self.assertEqual((state.active.dispatch_id, state.active.status), (sibling, "running"))
        self.assertEqual(state.duty.status, "draining_to_pause")
        self.assertIs(state.duty.last_brief["in_flight_draining"], True)
        self.end_sibling(harness, sibling)
        self.assertEqual(harness.tick()["action"], "reviewing")
        state = service.budget.read()
        self.assertEqual((state.active.dispatch_id, state.active.status), (sibling, "completed"))
        self.assertEqual(state.duty.status, "paused")
        self.assertIs(state.duty.last_brief["in_flight_draining"], False)
        self.assertEqual(state.duty.last_brief["summary"], {"dispatch_id": sibling})

    def test_both_review_entries_register_same_payload_with_tick_timestamp(self):
        harness, service = self.completed_resident()
        request, = harness.events("dispatch.requested")
        started, = harness.events("dispatch.started")
        ended, = harness.events("dispatch.ended")
        payload = request["payload"]
        _, _, _, receipt, _ = supervisor_wake.worker_receipt.terminal_evidence(
            lambda rel, limit=65536: supervisor_wake._read(harness.root, rel, limit), request, started, ended)
        artifact = supervisor_wake.code_bundle.task_path(TARGET)
        review_id = f"code:{payload['dispatch_id']}"
        submission = {key: payload[key] for key in ("dispatch_id", "worker_type", "artifact_kind", "stage")} | {
            "status": "completed", "receipt": receipt, "artifact": {"path": artifact, "sha256": receipt["artifact"]["hash"]}}
        at = (harness.now + timedelta(seconds=1)).isoformat()
        with (patch.object(submit, "register_code_review", wraps=submit.register_code_review) as register,
              patch.object(submit, "Ledger", return_value=service.store)):
            with patch.object(service.store, "append", return_value={"payload": {"review_id": review_id}}) as manual:
                result = submit.begin_code_review(harness.root, submission, actor=supervisor_wake.ACTOR, at=at)
            self.assertEqual(result, {"status": "reviewing", "review_id": review_id})
            manual.assert_called_once()
            self.assertEqual(harness.tick()["action"], "reviewing")
            self.assertEqual(register.call_count, 2)
        registered, = [event for event in harness.events("review.requested") if event["payload"]["review_id"] == review_id]
        self.assertEqual(registered["at"], harness.now.isoformat())
        self.assertEqual(registered["at"][:10], "2026-01-02")
        self.assertEqual((registered["type"], registered["actor"], registered["object"], registered["payload"]), manual.call_args.args)
        self.assertEqual(registered["at"], manual.call_args.kwargs["at"])

    def spool_fixture(self):
        fixture = preflight_tests.Preflight()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        group = {"channel": "custom-cli", "provider": "offline", "model": "spool", "effort": "high", "priority": 1,
                 "timeout_s": 3, "argv": [sys.executable, "{prompt_file}", "{output_file}"], "read_only": True}
        fixture.fixture.put(fixture.project, fixture.config | {"worker": {"code": [group]}})
        return fixture, group | {"project": str(fixture.root)}

    def test_dispatch_spool_is_external_and_logs_remain_readable(self):
        fixture, group = self.spool_fixture()
        root = fixture.root
        legacy = fixture.fixture.put("dispatch/fixture/channel-legacy/stdout.log", "legacy")
        parent = {key: os.environ.get(key) for key in channel_adapter.TEMP_ENV}
        seen = []
        initial, final, error = b"live-stdout\n", b"final-stdout\n", b"final-stderr\n"
        append = worker_status.WorkerRunStatus.append

        def record(status, chunk):
            append(status, chunk)
            observed.set()

        def run_channel(argv, *, cwd, prompt_file, stdout, stderr, timeout, env):
            self.assertEqual(cwd, root)
            output = Path(argv[2])
            self.assertEqual(Path(argv[1]), prompt_file)
            self.assertEqual((prompt_file.name, output.name), ("prompt.txt", "output.json"))
            self.assertTrue(prompt_file.read_bytes())
            spool = prompt_file.parent.resolve(strict=True)
            temps = {Path(env[key]).resolve(strict=True) for key in channel_adapter.TEMP_ENV}
            self.assertFalse(spool.is_relative_to(root))
            self.assertEqual(output.parent, spool)
            self.assertEqual({key: os.environ.get(key) for key in parent}, parent)
            self.assertEqual(stdout.parent.parent, run_dir)
            stderr.write_bytes(b"")
            stdout.write_bytes(initial)
            self.assertEqual({path.name for path in stdout.parent.iterdir()}, {"stdout.log", "stderr.log"})
            output.write_bytes(b"dispatch output")
            seen.append((spool, stdout, stderr, temps))
            self.assertTrue(observed.wait(2), "live drain did not reach stream.log before runner finished")
            self.assertEqual((run_dir / "stream.log").read_bytes(), initial)
            with stdout.open("ab") as stream:
                stream.write(final)
            stderr.write_bytes(error)
            if exit_code is None:
                raise OSError("offline runner launch/IO error")
            return channel_adapter.ProcessResult(exit_code)

        adapter = channel_adapter.ChannelAdapter(runner=run_channel)
        for index, exit_code in enumerate((0, 8, None)):
            with self.subTest(exit_code=exit_code):
                run_dir, observed = root / "run" / f"spool-test-{index}", Event()
                with (patch.object(channel_adapter, "execute", wraps=adapter.execute) as execute,
                      patch.object(tempfile, "mkdtemp", wraps=tempfile.mkdtemp) as make_private,
                      patch.object(worker_status.WorkerRunStatus, "append", new=record)):
                    status, out, err = fixture.worker_cli("--run-dir", str(run_dir))
                self.assertEqual(status, 0 if exit_code == 0 else 2, (out, err))
                self.assertEqual(json.loads(out)["reason"], {0: "", 8: "process_failed", None: "process_launch_failed"}[exit_code])
                execute.assert_called_once()
                self.assertTrue(make_private.call_args_list)
                private_parents = [call.kwargs.get("dir") or (call.args[2] if len(call.args) > 2 else None)
                                   for call in make_private.call_args_list]
                self.assertTrue(all(not Path(path or tempfile.gettempdir()).is_relative_to(root) for path in private_parents))
                spool, stdout, stderr, temps = seen[-1]
                self.assertEqual(temps, {spool})
                self.assertFalse(spool.exists())
                self.assertTrue(stdout.parent.name.startswith("channel-"))
                self.assertEqual(sorted(stdout.parent.iterdir()), sorted((stdout, stderr)))
                self.assertTrue(all(path.is_file() and not path.is_symlink() for path in (stdout, stderr)))
                self.assertEqual((stdout.read_bytes(), stderr.read_bytes()), (initial + final, error))
                self.assertEqual((run_dir / "stream.log").read_bytes(), initial + final + error)
        self.assertEqual(len({spool for spool, *_ in seen}), 3)
        self.assertEqual(legacy.read_bytes(), b"legacy")
        self.assertEqual({key: os.environ.get(key) for key in parent}, parent)

        answer = baseline_answer()
        raw = json.dumps(answer).encode()
        limit = 1_048_576
        exact = raw.ljust(limit)
        backup = json.dumps(answer, indent=2).encode()
        probe = {"actual_group_index": 0, "actual_group": group | {"kind": "custom-cli"}}
        shared = self.enterContext(tempfile.TemporaryDirectory(dir=channel_adapter.external_temp(root)))
        cases = ((raw, None, raw), (exact, None, exact), (exact + b" ", None, None), (exact + b" ", backup, backup), (b"", None, None))
        for payload, alternative, expected in cases:
            with self.subTest(size=len(payload), backup=alternative is not None):
                def review_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env):
                    spool = prompt_file.parent
                    output = Path(argv[2])
                    self.assertEqual(output.parent, spool)
                    temp_paths = {Path(env[key]) for key in channel_adapter.TEMP_ENV}
                    self.assertEqual(len(temp_paths), 1)
                    child_temp = temp_paths.pop() / "runner.tmp"
                    child_temp.write_bytes(b"temporary")
                    self.assertFalse(spool.is_relative_to(root))
                    self.assertTrue(spool.is_dir())
                    seen.append((spool, stdout, stderr, child_temp))
                    if not payload:
                        raise OSError("offline review runner failure")
                    output.write_bytes(payload)
                    stdout.write_bytes(raw if len(payload) > limit else b"no answer in stdout")
                    stderr.write_bytes(error)
                    answer_path = stdout.parent.parent / review_lenses.ANSWER_FILE
                    if alternative is not None:
                        answer_path.write_bytes(alternative)
                    self.assertEqual(answer_path.exists(), alternative is not None)
                    return channel_adapter.ProcessResult(0)

                review_adapter = channel_adapter.ChannelAdapter(runner=review_runner)

                def execute(group, request):
                    self.assertIsNone(request.env)
                    with patch.object(channel_adapter, "external_temp", return_value=Path(shared)):
                        result = review_adapter.execute(group, request)
                    spool, stdout, stderr, child_temp = seen[-1]
                    self.assertFalse(spool.exists())
                    self.assertFalse(child_temp.exists())
                    self.assertEqual(child_temp.parent, spool)
                    self.assertEqual({key: os.environ.get(key) for key in parent}, parent)
                    if not payload:
                        self.assertEqual((result.ok, result.error), (False, "process_launch_failed"))
                        return result
                    self.assertEqual((result.ok, result.terminal, result.exit_code, result.error), (True, "succeeded", 0, ""))
                    self.assertEqual((result.stdout, result.stderr), (stdout, stderr))
                    self.assertEqual(stdout.read_bytes(), raw if len(payload) > limit else b"no answer in stdout")
                    self.assertEqual(stderr.read_bytes(), error)
                    if len(payload) > limit:
                        self.assertIsNone(result.output_bytes)
                        self.assertEqual(result.output_error, "output_file_too_large")
                    else:
                        self.assertEqual(result.output_bytes, payload)
                    return result

                def review():
                    return review_channel.review_once([group], probe, lambda path: f"Review answer path: {path}",
                                                      execute, channel_adapter.ExecRequest)

                if expected is None:
                    with self.assertRaisesRegex(review_lenses.LensError, "output_file_too_large" if payload else "process_launch_failed"):
                        review()
                else:
                    delivered, proof = review()
                    self.assertEqual(delivered, expected)
                    self.assertEqual(json.loads(delivered), answer)
                    self.assertEqual(proof["group_index"], 0)

    def test_dispatch_scan_denies_unreadable_non_runtime(self):
        fixture, _ = self.spool_fixture()
        harness = wake_tests.Fixture()
        self.addCleanup(harness.doCleanups)
        harness.root, harness.store, harness.now = fixture.root, fixture.ledger, wake_tests.NOW
        service = harness.service()
        service.prepare = supervisor_preview.validated_prepare(worker.prepare)
        guarded = fixture.fixture.put("dispatch/fixture/channel-legacy/stdout.log", "legacy").parent
        runtime = harness.root / "run"
        before, budget = fixture.ledger.verified_events(), service.budget.read()
        ops = service.loop.ops_log.path
        offset = ops.stat().st_size if ops.exists() else 0
        scandir = os.scandir
        denied = runtime

        def scandir_with_denial(path):
            if not isinstance(path, int) and Path(path) == denied:
                raise PermissionError(13, "denied by offline fixture", str(path))
            return scandir(path)

        with (patch.object(os, "scandir", side_effect=scandir_with_denial),
              patch.object(channel_adapter, "probe", return_value=channel_adapter.ProbeResult((), (), 0)) as probe,
              patch.object(channel_adapter, "execute") as execute, patch.object(subprocess, "Popen") as spawn,
              patch.object(service, "start", wraps=service.start) as start):
            prepared = worker.prepare(harness.root, lambda: harness.now, dispatch_id="D-offline", run_id="offline")
            self.assertEqual((prepared.route["target"], prepared.group["channel"]), (TARGET, "custom-cli"))
            probe.assert_called_once()
            denied = guarded
            for entry in ("cli", "resident"):
                with self.subTest(entry=entry):
                    for spy in (probe, execute, spawn, start):
                        spy.reset_mock()
                    if entry == "cli":
                        status, output, error = fixture.worker_cli()
                        self.assertEqual((status, output), (2, ""))
                        self.assertTrue(error.startswith("BLOCK_WORKER_DENYLIST:"), error)
                    else:
                        self.assertEqual(harness.tick()["action"], "wake")
                        rejection, = self.rejection_rows(harness, offset)
                        self.assertEqual(rejection["code"], "BLOCK_WORKER_DENYLIST")
                        error = rejection["reason"]
                    self.assertIn(guarded.relative_to(harness.root).as_posix(), error)
                    for spy in (probe, execute, spawn, start):
                        spy.assert_not_called()
                    self.assertEqual(fixture.ledger.verified_events(), before)
                    self.assertEqual((service.budget.read().active, service.budget.read().duty.dispatches), (budget.active, budget.duty.dispatches))
        self.assertEqual((guarded / "stdout.log").read_bytes(), b"legacy")

    def test_dispatch_rejects_unsafe_spool_parent(self):
        fixture, _ = self.spool_fixture()
        root = fixture.root
        run_dir = root / "run" / "unsafe-spool"
        runner = Mock(side_effect=AssertionError("runner should not be invoked"))
        adapter = channel_adapter.ChannelAdapter(runner=runner)
        parent = {key: os.environ.get(key) for key in channel_adapter.TEMP_ENV}
        env = os.environ.copy() | dict.fromkeys(channel_adapter.TEMP_ENV, str(root))
        with (patch.object(channel_adapter, "round_temp_env", return_value=nullcontext(env)) as temp_env,
              patch.object(channel_adapter, "execute", wraps=adapter.execute) as execute,
              patch.object(tempfile, "mkdtemp", wraps=tempfile.mkdtemp) as make_private):
            status, out, err = fixture.worker_cli("--run-dir", str(run_dir))
        self.assertEqual(status, 2, (out, err))
        self.assertEqual(json.loads(out)["reason"], "E_FIELD_OUT_OF_RANGE")
        temp_env.assert_called_once()
        execute.assert_called_once()
        runner.assert_not_called()
        self.assertEqual(list(root.rglob("channel-*")), [])
        self.assertEqual(list(root.rglob("codist-spool-*")), [])
        self.assertEqual({key: os.environ.get(key) for key in parent}, parent)
        make_private.assert_not_called()
