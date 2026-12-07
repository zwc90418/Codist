"""Offline tests for the causal time projection and resume compatibility API."""

import unittest
from datetime import datetime, timedelta, timezone

from codist import supervisor_recovery_projection as projection, supervisor_resume as resume
from codist.canonical import content_hash
from codist.supervisor_queue import DrawingPin


AT = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)
DRAWING, OTHER, TASK = "DRW-0001", "DRW-0900", "T01"
TARGET = f"{DRAWING}/{TASK}"
DISPATCH, RUN = "D-paused", "offline-run"


class RecoveryProjection(unittest.TestCase):
    def setUp(self):
        self.events = []

    def add(self, kind, payload, *, role="supervisor", at=AT, obj=None):
        row = {"type": kind, "payload": payload, "actor": {"role": role, "id": "offline"},
               "object": obj or {}, "seq": len(self.events) + 1, "at": at.isoformat()}
        self.events.append(row)
        return row

    def register(self, drawing=DRAWING, *, revision=1, at=AT):
        return self.add("drawing.validated", {"drawing_id": drawing, "revision": revision, "drawing_hash": "0" * 64},
                        role="validator", at=at)

    def activate(self, drawing=DRAWING, *, revision=1, at=AT):
        return self.add("drawing.activated", {"drawing": {"id": drawing, "rev": revision}}, at=at)

    def state(self, kind, at=AT, drawing=DRAWING):
        role = "validator" if kind == "closed" else "supervisor"
        return self.add(f"drawing.{kind}", {"drawing_id": drawing}, at=at, role=role)

    def pause(self, *, ended_at=AT):
        self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TARGET})
        return self.dispatch(ended_at=ended_at)

    def dispatch(self, *, ended_at=AT):
        runner = {"run_id": RUN, "channel": "fake"}
        request = self.add("dispatch.requested", {"dispatch_id": DISPATCH, "kind": "worker", "target": TARGET,
                                                 "runner": runner})
        self.add("dispatch.started", {"dispatch_id": DISPATCH, "runner": runner})
        ended = self.add("dispatch.ended", {"dispatch_id": DISPATCH, "outcome": "returned", "exit_code": 0,
                                          "excerpt": {"terminal_state": "propose_pending",
                                                      "envelope_path": f"run/inbox/{RUN}.done.json",
                                                      "envelope_sha256": "0" * 64}}, at=ended_at)
        return request, ended

    def causal(self, at=AT):
        return projection.terminal_causal_seqs(self.events, TARGET, observed_at=at)

    def observe_after_barrier(self, later):
        first_future = next(i for i, row in enumerate(self.events) if datetime.fromisoformat(row["at"]) > AT)
        early = projection.aware_events_up_to(self.events, AT)
        self.assertEqual(early, self.events[:first_future])
        self.assertIsNone(projection.terminal_attempt(early, TARGET))
        self.assertEqual(self.causal(), set())
        self.assertEqual(projection.commit_time(self.events, AT, TARGET), AT)
        self.assertEqual(projection.commit_time(self.events, later, TARGET), later)
        visible = projection.aware_events_up_to(self.events, later)
        self.assertEqual(visible, self.events)
        return visible

    def test_bare_task_activation_keeps_original_drawing_activation(self):
        self.register()
        first_at = AT + timedelta(seconds=3)
        first = self.activate(at=first_at)
        task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        latest = self.activate()
        request, ended = self.dispatch()
        original = projection.terminal_attempt(self.events, TARGET)
        self.assertIsNotNone(original)
        self.assertEqual(original.request, request)
        self.assertIsNone(projection.terminal_attempt(projection.aware_events_up_to(self.events, AT), TARGET))

        later = first_at
        projected = self.observe_after_barrier(later)
        self.assertTrue({first["seq"], task["seq"], latest["seq"]} <= self.causal(later))
        self.assertEqual(projection.terminal_attempt(projected, TARGET), original)
        self.assertEqual(projection.matching_end(projected, request), ended)

    def test_foreign_bare_task_activation_remains_negative_evidence(self):
        self.register()
        foreign_registration = self.register(OTHER)
        self.activate()
        binding_at = AT + timedelta(seconds=3)
        foreign_activation = self.activate(OTHER, at=binding_at)
        task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        self.activate()
        self.dispatch()

        self.assertIsNone(projection.terminal_attempt(self.events, TARGET))
        later = binding_at
        projected = self.observe_after_barrier(later)
        self.assertIsNone(projection.terminal_attempt(projected, TARGET))
        self.assertTrue({foreign_registration["seq"], foreign_activation["seq"], task["seq"]} <= self.causal(later))

    def test_pre_request_other_task_activation_remains_selection_evidence(self):
        self.register()
        self.activate()
        self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TARGET, "rev": 1})
        selected_at = AT + timedelta(seconds=3)
        selection = self.add("task.activated", {"task_id": "T02"},
                             obj={"kind": "task", "id": f"{DRAWING}/T02", "rev": 1}, at=selected_at)
        request, ended = self.dispatch()
        arguments = {"requested": request, "ended": ended, "pin": DrawingPin(DRAWING, 1, "0" * 64)}

        original = resume.fold_terminal_disposition(self.events, **arguments)
        self.assertIsNone(original.proposal_id)
        later = selected_at
        projected = self.observe_after_barrier(later)
        self.assertEqual(resume.fold_terminal_disposition(projected, **arguments), original)
        self.assertIn(selection["seq"], self.causal(later))

    def test_bare_activation_pinned_to_other_revision_does_not_delay_commit(self):
        for task_id, revision_field in ((TASK, "revision"), ("T02", "rev")):
            with self.subTest(task_id=task_id):
                self.events.clear()
                self.register()
                self.register(revision=2)
                self.activate()
                self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TARGET, "rev": 1})
                other_revision = self.add("task.activated", {"task_id": task_id}, at=AT + timedelta(seconds=3),
                                          obj={"kind": "task", "id": task_id, revision_field: 2})
                request, ended = self.dispatch()
                arguments = {"requested": request, "ended": ended, "pin": DrawingPin(DRAWING, 1, "0" * 64)}

                original = resume.fold_terminal_disposition(self.events, **arguments)
                self.assertIsNotNone(original.proposal_id)
                later = AT + timedelta(seconds=3)
                visible = self.observe_after_barrier(later)
                self.assertEqual(resume.fold_terminal_disposition(visible, **arguments), original)
                self.assertNotIn(other_revision["seq"], self.causal(later))

    def test_post_request_legacy_skip_and_resume_without_owner_do_not_delay_commit(self):
        self.register()
        self.activate()
        self.pause()
        original = projection.terminal_attempt(self.events, TARGET)
        self.assertIsNotNone(original)
        authorization = {"task_id": TASK, "reason": "offline", "capability_ref": "offline"}
        for kind, payload in (("task.skipped", authorization | {"kind": "deferred"}),
                              ("task.resumed", authorization)):
            with self.subTest(kind=kind):
                row = self.add(kind, payload, at=AT + timedelta(seconds=3), obj={"kind": "task", "id": TASK})
                self.assertEqual(projection.terminal_attempt(self.events, TARGET), original)
                self.assertEqual(projection.commit_time(self.events, AT, TARGET), AT)
                self.assertNotIn(row["seq"], self.causal())

    def test_bare_unblocked_keeps_contextual_activation_binding(self):
        self.register()
        self.register(OTHER)
        self.activate()
        qualified = {"kind": "task", "id": TARGET, "rev": 1}
        self.add("task.activated", {"task_id": TASK}, obj=qualified)
        self.add("task.blocked", {"task_id": TASK, "reason": "offline repair"}, obj=qualified)
        self.activate(OTHER)
        binding_at = AT + timedelta(seconds=3)
        activation = self.activate(at=binding_at)
        unblocked = self.add("task.unblocked", {"task_id": TASK, "to": "current"},
                             obj={"kind": "task", "id": TASK})
        self.activate()
        request, ended = self.dispatch()

        original = projection.terminal_attempt(self.events, TARGET)
        self.assertIsNotNone(original)
        self.assertEqual(original.request, request)
        later = binding_at
        projected = self.observe_after_barrier(later)
        self.assertEqual(projection.terminal_attempt(projected, TARGET), original)
        self.assertTrue({activation["seq"], unblocked["seq"]} <= self.causal(later))
        arguments = {"requested": request, "ended": ended, "pin": original.pin}
        self.assertEqual(resume.fold_terminal_disposition(projected, **arguments),
                         resume.fold_terminal_disposition(self.events, **arguments))

    def test_fully_qualified_task_activation_ignores_later_drawing_activation(self):
        self.register()
        first = self.activate(at=AT + timedelta(seconds=3))
        task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TARGET, "rev": 1})
        latest = self.activate()
        request, _ = self.dispatch()

        later = AT + timedelta(seconds=3)
        projected = self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertTrue({task["seq"], latest["seq"]} <= causal)
        self.assertNotIn(first["seq"], causal)
        attempt = projection.terminal_attempt(projected, TARGET)
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt.request, request)
        self.assertEqual(attempt, projection.terminal_attempt(self.events, TARGET))

    def test_bare_task_binding_retains_close_of_preempting_drawing(self):
        self.register()
        self.register(OTHER)
        self.activate()
        self.activate(OTHER)
        close_at = AT + timedelta(seconds=3)
        close = self.state("closed", close_at, OTHER)
        self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        self.activate()
        request, _ = self.dispatch()
        original = projection.terminal_attempt(self.events, TARGET)
        self.assertIsNotNone(original)
        self.assertEqual(original.request, request)
        self.assertIsNone(projection.terminal_attempt(projection.aware_events_up_to(self.events, AT), TARGET))

        later = close_at
        projected = self.observe_after_barrier(later)
        self.assertIn(close["seq"], self.causal(later))
        self.assertEqual(projection.terminal_attempt(projected, TARGET), original)

    def test_bare_task_binding_excludes_close_of_invisible_preemptor(self):
        self.register()
        self.register(OTHER)
        self.activate()
        self.activate(OTHER, at=AT + timedelta(seconds=2))
        close = self.state("closed", AT + timedelta(seconds=5), OTHER)
        self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        self.activate()
        request, _ = self.dispatch()

        self.assertNotIn(close["seq"], self.causal())
        later = AT + timedelta(seconds=5)
        projected = self.observe_after_barrier(later)
        self.assertIn(close["seq"], self.causal(later))
        self.assertEqual(projection.terminal_attempt(projected, TARGET).request, request)

    def test_bare_task_binding_keeps_registration_of_original_activation_revision(self):
        original_registration_at = AT + timedelta(seconds=3)
        original_registration = self.register(at=original_registration_at)
        requested_registration = self.register(revision=2)
        original_activation = self.activate()
        self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK, "rev": 2})
        requested_activation = self.activate(revision=2)
        request, _ = self.dispatch()
        original = projection.terminal_attempt(self.events, TARGET)
        self.assertIsNotNone(original)
        self.assertEqual((original.request, original.pin.revision), (request, 2))
        self.assertIsNone(projection.terminal_attempt(projection.aware_events_up_to(self.events, AT), TARGET))

        later = original_registration_at
        projected = self.observe_after_barrier(later)
        self.assertTrue({original_registration["seq"], requested_registration["seq"],
                         original_activation["seq"], requested_activation["seq"]} <= self.causal(later))
        self.assertEqual(projection.terminal_attempt(projected, TARGET), original)

    def test_bare_task_activation_without_active_drawing_is_not_causal(self):
        self.register()
        task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        latest = self.activate()
        self.dispatch()

        causal = self.causal()
        self.assertNotIn(task["seq"], causal)
        self.assertIn(latest["seq"], causal)
        self.assertEqual(projection.commit_time(self.events, AT, TARGET), AT)
        self.assertIsNone(projection.terminal_attempt(self.events, TARGET))

    def test_second_task_activation_replaces_old_binding(self):
        self.register()
        self.register(OTHER)
        first = self.activate(at=AT + timedelta(seconds=30))
        old_task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        foreign = self.activate(OTHER, at=AT + timedelta(seconds=20))
        foreign_task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        second_at = AT + timedelta(seconds=3)
        second = self.activate(at=second_at)
        new_task = self.add("task.activated", {"task_id": TASK}, obj={"kind": "task", "id": TASK})
        latest = self.activate()
        request, _ = self.dispatch()

        later = AT + timedelta(seconds=30)
        projected = self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertTrue({first["seq"], old_task["seq"], foreign["seq"], foreign_task["seq"]}.isdisjoint(causal))
        self.assertTrue({second["seq"], new_task["seq"], latest["seq"]} <= causal)
        attempt = projection.terminal_attempt(projected, TARGET)
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt.request, request)

    def test_older_other_lifecycle_is_excluded(self):
        self.register(OTHER)
        self.activate(OTHER)
        old_close = self.state("closed", AT + timedelta(seconds=30), OTHER)
        self.register()
        self.activate()
        self.pause()
        self.assertNotIn(old_close["seq"], self.causal())
        self.assertEqual(projection.commit_time(self.events, AT, TARGET), AT)

    def test_observed_close_preserves_last_reopen_across_activations(self):
        self.register()
        self.activate()
        close = self.state("closed", AT - timedelta(seconds=1))
        reopen_at = AT + timedelta(seconds=3)
        reopen = self.state("reopened", reopen_at)
        self.activate()
        self.activate()
        request, _ = self.pause()
        later = reopen_at
        projected = self.observe_after_barrier(later)
        self.assertIn(reopen["seq"], self.causal(later))
        self.assertNotIn(close["seq"], self.causal(later))
        attempt = projection.terminal_attempt(projected, TARGET)
        self.assertIsNotNone(attempt)
        self.assertEqual(attempt.request, request)

    def test_all_future_old_states_are_excluded_when_observed_at_is_given(self):
        self.register()
        self.activate()
        later = AT + timedelta(seconds=30)
        close, reopen = self.state("closed", later), self.state("reopened", later)
        self.activate()
        self.pause()
        self.assertTrue({close["seq"], reopen["seq"]}.isdisjoint(self.causal()))
        self.assertEqual(projection.commit_time(self.events, AT, TARGET), AT)
        self.assertIn(reopen["seq"], resume.terminal_causal_seqs(self.events, TARGET))

    def test_old_lifecycle_states_do_not_delay_current_commit(self):
        self.register()
        self.state("closed", AT - timedelta(seconds=3))
        visible_reopen = self.state("reopened", AT - timedelta(seconds=2))
        later_close = self.state("closed", AT + timedelta(seconds=20))
        later_reopen = self.state("reopened", AT + timedelta(seconds=30))
        self.activate()
        request, _ = self.pause()
        later = AT + timedelta(seconds=30)
        self.assertTrue({later_close["seq"], later_reopen["seq"]}.isdisjoint(self.causal()))
        projected = self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertNotIn(visible_reopen["seq"], causal)
        self.assertIn(later_reopen["seq"], causal)
        self.assertEqual(projection.terminal_attempt(projected, TARGET).request, request)

    def test_commit_retains_reopen_when_dispatch_end_exposes_old_close(self):
        self.register()
        self.state("closed", AT + timedelta(seconds=1))
        reopen_at = AT + timedelta(seconds=3)
        self.state("reopened", reopen_at)
        self.activate()
        request, _ = self.pause(ended_at=AT + timedelta(seconds=2))
        later = reopen_at
        projected = self.observe_after_barrier(later)
        self.assertEqual(projection.terminal_attempt(projected, TARGET).request, request)

    def test_all_future_lifecycle_does_not_erase_earlier_reopen_anchor(self):
        self.register()
        self.state("closed", AT - timedelta(seconds=1))
        reopen_at = AT + timedelta(seconds=3)
        needed_reopen = self.state("reopened", reopen_at)
        self.activate()
        later_close = self.state("closed", AT + timedelta(seconds=20))
        later_reopen = self.state("reopened", AT + timedelta(seconds=30))
        self.activate()
        request, _ = self.pause()
        later = AT + timedelta(seconds=30)
        self.assertTrue({later_close["seq"], later_reopen["seq"]}.isdisjoint(self.causal()))
        projected = self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertNotIn(needed_reopen["seq"], causal)
        self.assertIn(later_reopen["seq"], causal)
        self.assertEqual(projection.terminal_attempt(projected, TARGET).request, request)

    def test_later_activation_keeps_future_close_needed_to_bind_target(self):
        self.register(OTHER)
        self.activate(OTHER)
        close_at = AT + timedelta(seconds=3)
        close = self.state("closed", close_at, OTHER)
        self.register()
        self.activate()
        self.activate(OTHER)
        request, _ = self.pause()
        self.assertEqual(projection.terminal_attempt(self.events, TARGET).request, request)
        self.assertIsNone(projection.terminal_attempt(projection.aware_events_up_to(self.events, AT), TARGET))
        later = close_at
        projected = self.observe_after_barrier(later)
        self.assertIn(close["seq"], self.causal(later))
        self.assertEqual(projection.terminal_attempt(projected, TARGET).request, request)

    def test_restoring_anchor_accounts_for_all_states_at_the_same_time(self):
        self.register()
        self.state("closed")
        intermediate_at = AT + timedelta(seconds=1)
        intermediate_reopen = self.state("reopened", intermediate_at)
        self.state("closed", intermediate_at)
        reopen_at = AT + timedelta(seconds=2)
        reopen = self.state("reopened", reopen_at)
        self.activate()
        self.pause()
        later = reopen_at
        self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertIn(reopen["seq"], causal)
        self.assertNotIn(intermediate_reopen["seq"], causal)

    def test_current_close_and_reopen_replace_old_anchor(self):
        self.register()
        self.activate()
        self.state("closed", AT - timedelta(seconds=1))
        old_reopen = self.state("reopened", AT + timedelta(seconds=30))
        self.activate()
        close_at = AT + timedelta(seconds=3)
        close, reopen = self.state("closed", close_at), self.state("reopened")
        self.pause()
        later = AT + timedelta(seconds=30)
        self.observe_after_barrier(later)
        causal = self.causal(later)
        self.assertTrue({close["seq"], reopen["seq"]} <= causal)
        self.assertNotIn(old_reopen["seq"], causal)

    def test_resume_exports_projection_with_the_same_results(self):
        self.register()
        self.activate()
        request, ended = self.pause()
        self.add("dispatch.ended", ended["payload"], role="worker")
        coordinates = (DISPATCH, RUN, ended["seq"], DRAWING, 1, TASK)
        self.assertEqual(resume.terminal_proposal_id(*coordinates), "terminal:" + content_hash(list(coordinates)))
        self.assertEqual(resume.terminal_proposal_id(*coordinates), projection.terminal_proposal_id(*coordinates))
        self.assertIs(resume.dispatch_event(self.events, "dispatch.ended", DISPATCH), ended)
        self.assertIs(resume.matching_end(self.events, request), ended)
        self.assertEqual(resume.terminal_attempt(self.events, TARGET).request, request)
        self.assertEqual(resume.terminal_causal_seqs(self.events, TARGET, observed_at=AT), self.causal())
        self.assertEqual(resume.terminal_commit_time(self.events, AT, TARGET), projection.commit_time(self.events, AT, TARGET))
        self.assertEqual(resume.aware_events_up_to(self.events, AT), self.events)

    def test_resume_preserves_error_type_code_and_message(self):
        naive = AT.replace(tzinfo=None)
        invalid_event = {"seq": 1, "at": naive.isoformat()}
        for operation, args, message in (
            (resume.terminal_proposal_id, ("../dispatch", RUN, 1, DRAWING, 1, TASK), "invalid dispatch_id"),
            (resume.terminal_commit_time, ([], naive), "observed timestamp must include timezone"),
            (resume.terminal_causal_seqs, ([], TARGET, naive), "observed timestamp must include timezone"),
            (resume.aware_events_up_to, ([], naive), "cutoff timestamp must include timezone"),
            (resume.terminal_commit_time, ([invalid_event], AT, TARGET), "ledger event timestamp must include timezone"),
            (resume.aware_events_up_to, ([invalid_event], AT), "ledger event timestamp must include timezone"),
            (resume.aware_events_up_to, ([invalid_event], None), "ledger event timestamp must include timezone"),
        ):
            with self.subTest(operation=operation.__name__, message=message):
                with self.assertRaises(resume.TerminalDecisionError) as error:
                    operation(*args)
                self.assertEqual((error.exception.code, str(error.exception)), ("E_FIELD_OUT_OF_RANGE", message))
                self.assertIsInstance(error.exception.__cause__, projection.ProjectionError)
