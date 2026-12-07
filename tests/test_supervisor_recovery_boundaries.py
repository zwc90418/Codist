"""Offline regressions for the supervisor's commit and recovery boundaries."""

import io
import json
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from codist import ledger_core, supervisor, supervisor_loop, supervisor_resume, supervisor_wake
from codist.canonical import sha256_hex
from tests import test_supervisor_resume
from tests.test_supervisor_wake import Fixture, TARGET


class RecoveryBoundaries(Fixture):
    def drawing_state(self, activation, kind, drawing_id, stamp):
        role = "validator" if kind == "drawing.closed" else "supervisor"
        return activation | {"type": kind, "at": stamp,
                             "actor": {"role": role, "id": "offline"},
                             "object": {"kind": "drawing", "id": drawing_id},
                             "payload": {"drawing_id": drawing_id}}

    def test_closed_fixture_uses_validator_role(self):
        at = "2026-12-05T12:00:00+00:00"
        activation = {"type": "drawing.activated", "actor": supervisor_wake.ACTOR}
        closed = self.drawing_state(activation, "drawing.closed", "DRW-0001", at)
        reopened = self.drawing_state(activation, "drawing.reopened", "DRW-0001", at)
        self.assertEqual(ledger_core.allowed_roles(closed["type"]), {"validator"})
        self.assertIn(closed["actor"]["role"], ledger_core.allowed_roles(closed["type"]))
        self.assertEqual(reopened["actor"]["role"], "supervisor")
        self.assertIn(reopened["actor"]["role"], ledger_core.allowed_roles(reopened["type"]))

    def test_future_note_close_does_not_hide_current_risk_during_drift_check(self):
        wake = self.service()
        snapshot = self.store.verified_events()
        at = datetime.fromisoformat(snapshot[-1]["at"]) + timedelta(seconds=1)
        done_at = at + timedelta(seconds=3)
        note = {"kind": "note", "id": "commit-risk"}
        risk = self.store.append(
            "note.recorded", {"role": "worker", "id": "offline"}, note,
            {"note_id": note["id"], "kind": "risk", "affects_current": True, "text": "open risk"},
            at=at.isoformat(),
        )
        self.store.append(
            "note.closed", supervisor_wake.ACTOR, note,
            {"note_seq": risk["seq"], "disposition": "resolved", "reason": "risk handled"},
            at=done_at.isoformat(),
        )
        for kind in ("task.completed", "task.accepted"):
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(supervisor_loop.SupervisorLoopError, "relevant ledger drift.*note.recorded"):
                    wake._task_event(kind, TARGET, at, snapshot, **({"review_id": "offline"} if kind == "task.accepted" else {}))
        self.assertFalse(self.events("task.completed", "task.accepted"))

        wake._task_event("task.completed", TARGET, done_at, snapshot)
        completed, = self.events("task.completed", "task.accepted")
        self.assertEqual((completed["type"], completed["at"]), ("task.completed", done_at.isoformat()))

    def _start_custom_inbox(self):
        did, rid = "D-custom-cold", "custom-cold"
        at = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat()
        obj = {"kind": "dispatch", "id": did}
        runner = {"channel": "fake", "provider": "fake", "model": "fake", "effort": "low", "run_id": rid}
        self.store.append(
            "dispatch.requested", supervisor_wake.ACTOR, obj,
            {"dispatch_id": did, "kind": "worker", "target": TARGET, "runner": runner, "timeout_s": 60,
             "worker_type": "code", "artifact_kind": "code", "stage": "build", "fingerprint": "0" * 64,
             "prompt": {"path": "run/p.txt", "sha256": "0" * 64}},
            at=at,
        )
        self.store.append(
            "dispatch.started", supervisor_wake.ACTOR, obj,
            {"dispatch_id": did, "runner": runner, "prompt_sha256": "0" * 64}, at=at,
        )
        inbox = f".codist/runs/{rid}/inbox"
        envelope = {"dispatch_id": did, "run_id": rid, "terminal_state": "propose_pending", "duration_s": 1,
                    "receipt_path": None, "report_path": None, "suggested_action": "review failed"}
        custom = self.fixture.put(f"{inbox}/{rid}.done.json", envelope)
        return did, rid, inbox, custom, envelope

    def _cold_tick(self):
        with redirect_stdout(out := io.StringIO()), redirect_stderr(err := io.StringIO()):
            code = supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1", "--json"])
        return code, json.loads(out.getvalue()) if code == 0 else err.getvalue()

    def test_custom_inbox_cold_start_preserves_persisted_metadata(self):
        did, rid, inbox, custom, envelope = self._start_custom_inbox()
        self.fixture.put(f"run/inbox/{rid}.done.json", envelope)
        self.assertFalse(self.events("dispatch.ended"))

        with self.subTest(metadata="absent"):
            code, first = self._cold_tick()
            self.assertEqual(code, 0, first)
            self.assertEqual(first["action"], "in_flight")
            self.assertFalse(self.events("dispatch.ended", "dispatch.reconciled"))
        for field, value in (("dispatch_id", "D-wrong"), ("run_id", "wrong-run"), ("inbox_dir", "run/../inbox")):
            with self.subTest(metadata=field):
                self.fixture.put(f"run/supervisor/inflight/{did}.json",
                                 {"dispatch_id": did, "run_id": rid, "inbox_dir": inbox} | {field: value})
                code, failure = self._cold_tick()
                self.assertEqual(code, 2, failure)
                self.assertIn(f"/{field}:", failure)
                self.assertFalse(self.events("dispatch.ended", "dispatch.reconciled"))

        meta = supervisor_loop.write_inflight_meta(self.root, did, inbox_dir=inbox)
        original = meta.read_bytes()
        started, = self.events("dispatch.started")
        started_at = datetime.fromisoformat(started["at"])
        before = self.store.path.read_bytes()
        with patch.object(supervisor.clock, "utc_now", return_value=started_at):
            code, early = self._cold_tick()
        self.assertEqual(code, 0, early)
        self.assertEqual(early["action"], "in_flight", early)
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(meta.read_bytes(), original)
        self.assertFalse(self.events("dispatch.ended", "dispatch.reconciled"))
        code, paused = self._cold_tick()
        self.assertEqual((code, paused.get("trigger")), (0, "propose_pending"), paused)
        ended, = self.events("dispatch.ended")
        excerpt = ended["payload"]["excerpt"]
        self.assertEqual(excerpt["envelope_path"], custom.relative_to(self.root).as_posix())
        self.assertEqual(excerpt["envelope_sha256"], sha256_hex(custom.read_bytes()))
        self.assertEqual(meta.read_bytes(), original)
        self.assertEqual(self._cold_tick()[0], 0)
        self.assertEqual(self.events("dispatch.ended"), [ended])
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_consume_uses_persisted_custom_inbox(self):
        did, rid, inbox, custom, _ = self._start_custom_inbox()
        wake = self.service()
        at = datetime.now(timezone.utc)
        events = self.store.verified_events()
        self.assertIsNone(wake._consume(at, events, did, rid))
        supervisor_loop.write_inflight_meta(self.root, did, run_id=rid, inbox_dir=inbox)
        ended = wake._consume(at, events, did, rid)
        self.assertIsNotNone(ended)
        self.assertEqual(ended["payload"]["excerpt"]["envelope_path"], custom.relative_to(self.root).as_posix())
        self.assertEqual(self.events("dispatch.ended"), [ended])

    def test_reactivation_keeps_reopen_required_by_terminal_ruling(self):
        fixture = test_supervisor_resume.Resume()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.start_paused()
        base = fixture.store.verified_events()
        at = max(datetime.fromisoformat(row["at"]) for row in base)
        close_at, reopen_at = at - timedelta(seconds=1), at + timedelta(seconds=3)
        pos = next(i for i, row in enumerate(base) if row["type"] == "drawing.activated")
        drawing = base[pos]["object"]
        states = [self.drawing_state(base[pos], kind, drawing["id"], stamp.isoformat())
                  for kind, stamp in (("drawing.closed", close_at), ("drawing.reopened", reopen_at))]
        history = [row | {"seq": seq} for seq, row in enumerate([*base[:pos], *states, *base[pos:]], 1)]
        self.assertIsNotNone(supervisor_resume.terminal_attempt(history, TARGET))
        self.assertIsNone(supervisor_resume.terminal_attempt(supervisor_resume.aware_events_up_to(history, at), TARGET))

        self.assertEqual(supervisor_resume.aware_events_up_to(history, at), history[:pos + 1])
        self.assertEqual(supervisor_resume.terminal_commit_time(history, at, TARGET), at)
        self.assertEqual(supervisor_resume.terminal_commit_time(history, reopen_at, TARGET), reopen_at)
        self.assertIn(history[pos + 1]["seq"], supervisor_resume.terminal_causal_seqs(history, TARGET, observed_at=reopen_at))
        projected = supervisor_resume.aware_events_up_to(history, reopen_at)
        attempt = supervisor_resume.terminal_attempt(projected, TARGET)
        self.assertIsNotNone(attempt)
        ended = supervisor_resume.matching_end(projected, attempt.request)
        excerpt = ended["payload"]["excerpt"]
        proposal_id = supervisor_resume.terminal_proposal_id(
            fixture.dispatch_id, fixture.run_id, ended["seq"], fixture.drawing_id, fixture.pin.revision, fixture.task_id,
        )
        payload = supervisor_resume.terminal_decision_payload(
            projected, requested=attempt.request, ended=ended, pin=attempt.pin, proposal_id=proposal_id,
            decision="approved", reason="offline ruling", evidence={(excerpt["envelope_path"], excerpt["envelope_sha256"])},
        )
        self.assertEqual(payload["decision"], "approved")

    def test_terminal_commit_time_uses_current_activation_lifecycle(self):
        # Reuse the real paused-attempt fixture. Project additional lifecycle rows into its seq-ordered input.
        fixture = test_supervisor_resume.Resume()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture.start_paused()
        base = fixture.store.verified_events()
        activation = next(row for row in base if row["type"] == "drawing.activated")
        registration = next(row for row in base if row["type"] == "drawing.validated")
        at = max(datetime.fromisoformat(row["at"]) for row in base) + timedelta(seconds=1)
        close_at = at + timedelta(seconds=3)
        later = at + timedelta(seconds=30)
        old_future = later.isoformat()

        def assert_observations(history, first_hidden):
            visible = supervisor_resume.aware_events_up_to(history, at)
            self.assertEqual(visible, history[:first_hidden])
            self.assertIsNone(supervisor_resume.terminal_attempt(visible, TARGET))
            self.assertEqual(supervisor_resume.terminal_commit_time(history, at, TARGET), at)
            self.assertEqual(supervisor_resume.terminal_commit_time(history, later, TARGET), later)
            self.assertEqual(supervisor_resume.aware_events_up_to(history, later), history)
        other_id = "DRW-0900"

        def timeline(rows):
            return [row | {"seq": seq} for seq, row in enumerate(rows, 1)]

        old_states = [self.drawing_state(activation, kind, owner, old_future)
                      for owner in (other_id, fixture.drawing_id)
                      for kind in ("drawing.closed", "drawing.reopened")]
        pos = base.index(activation)
        others = [
            registration | {"object": registration["object"] | {"id": other_id},
                            "payload": registration["payload"] | {"drawing_id": other_id}},
            activation | {"object": activation["object"] | {"id": other_id},
                          "payload": {"drawing": {"id": other_id, "rev": registration["payload"]["revision"]}}},
        ]
        history = [*base[:pos], *others, activation, *old_states, *base[pos:]]
        projected = timeline(history)
        excluded = {row["seq"] for row in projected if row["at"] == old_future}
        self.assertTrue(excluded.isdisjoint(supervisor_resume.terminal_causal_seqs(projected, TARGET, observed_at=at)))
        assert_observations(projected, pos + len(others) + 1)
        self.assertEqual(excluded & supervisor_resume.terminal_causal_seqs(projected, TARGET, observed_at=later),
                         {max(excluded)})

        current_close = self.drawing_state(activation, "drawing.closed", fixture.drawing_id, close_at.isoformat())
        current_reopen = self.drawing_state(activation, "drawing.reopened", fixture.drawing_id, at.isoformat())
        current_pos = pos + len(others) + len(old_states) + 2
        current = timeline([*history[:current_pos], current_close, current_reopen, *history[current_pos:]])
        assert_observations(current, pos + len(others) + 1)
        causal = supervisor_resume.terminal_causal_seqs(current, TARGET, observed_at=later)
        self.assertIn(current[current_pos]["seq"], causal)
        self.assertIn(current[current_pos + 1]["seq"], causal)

        request_pos = next(i for i, row in enumerate(base) if row["type"] == "dispatch.requested")
        old_other = [self.drawing_state(activation, kind, other_id, stamp)
                     for kind, stamp in (("drawing.closed", old_future), ("drawing.reopened", at.isoformat()))]
        old_pos = pos + len(others)
        new_pos = request_pos + len(others) + len(old_other) + 1
        for current_close_at in (at, close_at):
            with self.subTest(other_current_close=current_close_at):
                new_close = self.drawing_state(activation, "drawing.closed", other_id, current_close_at.isoformat())
                reactivated = timeline([*base[:pos], *others, *old_other, *base[pos:request_pos],
                                        others[1], new_close, *base[request_pos:]])
                assert_observations(reactivated, old_pos)
                causal = supervisor_resume.terminal_causal_seqs(reactivated, TARGET, observed_at=later)
                old_seqs = {row["seq"] for row in reactivated[old_pos:old_pos + len(old_other)]}
                self.assertTrue(old_seqs.isdisjoint(causal), (old_seqs, causal))
                self.assertIn(reactivated[new_pos]["seq"], causal)
