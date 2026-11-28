"""Offline regressions for DRW-0042/T01."""

import json
import os
import unittest
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import ledger_store, supervisor, supervisor_authority, supervisor_budget, supervisor_converge, supervisor_wake
from tests.test_supervisor_amend_budget import _event
from tests.test_supervisor_converge import (
    NOW, SUPERVISOR_ACTOR, _append_dispatch_pair, _append_review_received,
    _bind_lease_env, _write_and_register_drawing,
)


DRAWING = "DRW-0029"
TARGET = f"{DRAWING}/T01"
AT = NOW + timedelta(minutes=12)


def _override(seq, ref, budget, role="supervisor"):
    return _event(seq, "operator.override", {"id": "operator", "role": role},
                  {"kind": "drawing", "id": DRAWING},
                  {"capability_ref": ref, "reason": "REQ-39 override",
                   "scope": {"drawing_id": DRAWING, **budget}}, at=NOW)


class SupervisorP2(unittest.TestCase):
    def _workspace(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        home = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": home}))
        self.store = ledger_store.Ledger(self.root)
        self.env = _bind_lease_env(self.root, at=AT)
        self.cli = supervisor.SupervisorDryRunCli(now_fn=lambda: AT)
        self.wake = self.root / supervisor_wake.WAKE_PATH
        self._register(1, NOW, active_task="T01")

    def _register(self, revision, at, *, active_task=None):
        _write_and_register_drawing(self.root, self.store, at=at, revision=revision,
                                    task_ids=("T01", "T02"), activate=True,
                                    active_task=active_task, reason="repair" if revision > 1 else None)

    def _failure(self, round_key, minute):
        at = NOW + timedelta(minutes=minute)
        _append_dispatch_pair(self.store, dispatch_id=round_key, run_id=f"run-{round_key}", target=TARGET, at=at)
        _append_review_received(self.store, dispatch_id=round_key, review_id=f"code:{round_key}",
                                verdict="fail", counts={"P1": 1}, findings=[{"id": "F-01", "severity": "P1"}],
                                at=at + timedelta(seconds=10))

    def _task_event(self, event_type, minute, **data):
        return self.store.append(event_type, SUPERVISOR_ACTOR, {"kind": "task", "id": TARGET},
                                 {"drawing_id": DRAWING, "task_id": "T01", **data},
                                 at=(NOW + timedelta(minutes=minute)).isoformat())

    def _block(self, minute):
        return self._task_event("task.blocked", minute, code="BLOCK_VERDICT_CONFLICT",
                                suggested_action="resolve verdict", default_if_ignored="remain blocked",
                                reason="conflicting verdicts")

    def _exhaust_budget(self):
        _append_dispatch_pair(self.store, dispatch_id="D-work", run_id="run-work", target=TARGET,
                              at=NOW + timedelta(seconds=20))
        for revision in (2, 3, 4):
            self._register(revision, NOW + timedelta(minutes=revision))

    def _occupy_wake(self):
        supervisor_budget.SupervisorBudget(self.root, supervisor._WAKE_CFG, now_fn=lambda: AT).write_wake(
            {"schema": "codist/supervisor-wake@1", "trigger": "propose_pending",
             "target": f"{DRAWING}/T02", "reason": "occupied wake slot"})

    def _gate(self, target=TARGET, **kwargs):
        return self.cli.enforce_convergence_gate(self.root, target=target, env=self.env, **kwargs)

    def _packet(self):
        return json.loads(self.wake.read_text(encoding="utf-8"))

    def test_leading_space_override_reads_same_budget_both_entries(self):
        self._workspace()
        self._failure("D-first", 1)
        events = self.store.verified_events()
        first_seq = events[-1]["seq"] + 1
        events += [_override(first_seq, "operator@2026-11-28:three-rounds", {"repair_rounds": 3}),
                   _override(first_seq + 1, " operator@2026-11-28:raise", {"amend_budget": 9, "repair_rounds": 9})]
        authority = supervisor_authority.effective_amend_budget(events, DRAWING, now=AT)
        gate = supervisor_converge.ConvergenceAuthorityGate()
        self.assertEqual(authority, 3)
        self.assertEqual(gate.amend_budget_state(events, drawing_id=DRAWING, now=AT).effective_budget, authority)
        self.assertEqual(gate.evaluate_task(events, target=TARGET, now=AT).threshold_k, 3)

    def test_public_budget_reader_ignores_unhashable_role(self):
        for role in ([], {}):
            events = [_override(1, "operator@2026-11-28:raise", {"amend_budget": 9}, role=role)]
            for kwargs in ({}, {"now": AT}):
                with self.subTest(role=role, kwargs=kwargs):
                    self.assertEqual(supervisor_authority.effective_amend_budget(events, DRAWING, **kwargs), 3)

    def test_figure_level_amend_budget_blocks_without_task(self):
        self._workspace()
        self._exhaust_budget()
        result = self._gate(DRAWING, amend_action="amend_drawing")
        self.assertTrue(result["stop_required"])
        self.assertEqual((self._packet()["target"], self._packet()["blocked_code"]),
                         (DRAWING, "BLOCK_AMEND_BUDGET"))

    def test_stop_decision_identity_distinguishes_reason_and_rounds(self):
        self._workspace()
        self._failure("D-first", 1)
        self._failure("D-second", 2)
        self._occupy_wake()
        with self.assertRaises(supervisor_budget.BudgetError):
            self._gate()
        self._failure("D-third", 3)
        self.wake.unlink()
        self._gate()
        self.assertEqual(self._packet()["round_keys"], ["D-first", "D-second", "D-third"])

        self.wake.unlink()
        self._occupy_wake()
        with self.assertRaises(supervisor_budget.BudgetError):
            self._gate()
        self._block(4)
        self._task_event("task.unblocked", 5, to="current", reason="operator cleared block",
                         capability_ref="operator@2026-11-28:unblock")
        self.wake.unlink()
        self.assertTrue(self._gate(dispatch_id="D-third")["stop_required"])
        self.assertEqual(self._packet()["trigger"], "block_resend_rejected")
        self.assertIn("D-third", self._packet()["round_keys"])

    def test_pending_packet_code_mismatch_is_not_redelivered(self):
        self._workspace()
        self._exhaust_budget()
        blk = self._block(5)
        self._occupy_wake()
        with self.assertRaises(supervisor_budget.BudgetError):
            self._gate(amend_action="amend_drawing")
        self.wake.unlink()
        self.assertEqual(self._gate()["blocked_code"], "BLOCK_VERDICT_CONFLICT")
        self.assertEqual(self._packet()["blocked_code"], "BLOCK_VERDICT_CONFLICT")

        block_id = (blk["seq"], "BLOCK_VERDICT_CONFLICT")
        base_pkt = {**self._packet(), "reason": "stale pending body"}
        for field, value in (("target", f"{DRAWING}/T02"), ("blocked_code", "BLOCK_AMEND_BUDGET")):
            with self.subTest(field=field):
                self.wake.unlink(missing_ok=True)
                supervisor._pending_wake(self.root, TARGET, {**base_pkt, field: value}, block_id=block_id)
                res = self._gate()
                delivered = self._packet()
                self.assertEqual((res["blocked_code"], delivered["target"], delivered["blocked_code"]),
                                 ("BLOCK_VERDICT_CONFLICT", TARGET, "BLOCK_VERDICT_CONFLICT"))
                self.assertNotEqual(delivered["reason"], "stale pending body")

    def test_reblocked_same_code_rejects_stale_wake_packet(self):
        self._workspace()
        self._failure("D-first", 1)
        self._block(2)
        first = self._gate(now=NOW + timedelta(minutes=2, seconds=5))
        self.assertEqual(first["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
        self.assertEqual(self._packet()["round_keys"], ["D-first"])

        self._task_event("task.unblocked", 3, to="current", reason="operator cleared block",
                         capability_ref="operator@2026-11-28:unblock")
        self._failure("D-second", 4)
        self._block(5)
        with self.assertRaises(supervisor_budget.BudgetError) as conflict:
            self._gate(now=NOW + timedelta(minutes=5, seconds=5))
        self.assertEqual(conflict.exception.kind, "conflict")
        self.assertEqual(self._packet()["round_keys"], ["D-first"])

        self.wake.unlink()
        second = self._gate(now=NOW + timedelta(minutes=5, seconds=10))
        self.assertEqual(second["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
        self.assertEqual(self._packet()["blocked_code"], "BLOCK_VERDICT_CONFLICT")
        self.assertEqual(self._packet()["round_keys"], ["D-first", "D-second"])

    def test_reblocked_same_code_same_timestamp_and_rounds_rejects_stale_wake(self):
        self._workspace()
        self._failure("D-first", 1)
        self._block(2)
        t_same = NOW + timedelta(minutes=2)
        first = self._gate(now=t_same)
        self.assertEqual(first["wake_path"], supervisor_wake.WAKE_PATH.as_posix())

        self._task_event("task.unblocked", 2, to="current", reason="operator cleared block",
                         capability_ref="operator@2026-11-28:unblock-same-ts")
        second_blk = self._block(2)
        with self.assertRaises(supervisor_budget.BudgetError) as conflict:
            self._gate(now=t_same)
        self.assertEqual(conflict.exception.kind, "conflict")
        self.assertIsNotNone(supervisor._pending_wake(self.root, TARGET, block_id=(second_blk["seq"], "BLOCK_VERDICT_CONFLICT")))

        self.wake.unlink()
        delivered = self._gate(now=t_same)
        self.assertEqual(delivered["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
        self.assertIsNone(supervisor._pending_wake(self.root, TARGET))

    def test_corrupt_disk_wake_missing_actions_not_treated_as_delivered(self):
        self._workspace()
        self._failure("D-first", 1)
        blk = self._block(2)
        self._gate(now=NOW + timedelta(minutes=2, seconds=5))
        broken = self._packet()
        broken.pop("actions")
        self.wake.write_text(json.dumps(broken, sort_keys=True), encoding="utf-8")
        with self.assertRaises(ValueError):
            supervisor_wake.wait(self.root, timeout_s=0.01)
        with self.assertRaises(supervisor_budget.BudgetError) as conflict:
            self._gate(now=NOW + timedelta(minutes=2, seconds=10))
        self.assertEqual(conflict.exception.kind, "conflict")
        self.assertIsNotNone(supervisor._pending_wake(self.root, TARGET, block_id=(blk["seq"], "BLOCK_VERDICT_CONFLICT")))

        self.wake.unlink()
        self._gate(now=NOW + timedelta(minutes=2, seconds=15))
        accepted = supervisor_wake.wait(self.root, timeout_s=0.01)
        self.assertIsNotNone(accepted)
        self.assertEqual(accepted["blocked_code"], "BLOCK_VERDICT_CONFLICT")

    def test_adjudication_delivered_wake_recognized_by_task_gate(self):
        request, _, _ = self._seed_pending_journal()
        with self.assertRaises(supervisor_budget.BudgetError):
            self._gate(now=AT)
        self.assertIsNotNone(supervisor._pending_wake(self.root, TARGET))
        self.wake.unlink()
        recovered = self.cli.record_adjudication(self.root, request, env=self.env)
        self.assertTrue(recovered["replayed"])
        adj_packet = self._packet()
        res = self._gate(now=AT + timedelta(seconds=5))
        self.assertEqual(res["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
        self.assertEqual(res["committed_events"], [])
        self.assertEqual(res["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(self._packet(), adj_packet)
        self.assertIsNone(supervisor._pending_wake(self.root, TARGET))

    def test_adjudication_recovery_binds_receipt_to_base_seq_not_later_reblock(self):
        self._workspace()
        self._failure("D-first", 1)
        self._task_event("task.blocked", 2, code="BLOCK_CONFIRM_REQUIRED",
                         suggested_action="resolve", default_if_ignored="stay blocked", reason="first block")
        ref = "operator@2026-11-28:repair-rev2"
        self.store.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": DRAWING},
                          {"grant_id": "G-reblock", "capability_ref": ref, "owner": "operator@2026-11-28",
                           "task": TARGET, "expires_at": (AT + timedelta(hours=1)).isoformat(),
                           "reason": "repair grant", "scope": {"kind": "repair_amend", "drawing_id": DRAWING,
                                                                 "revision": 2}}, at=AT.isoformat())
        drawing_text = (self.root / "drawings" / f"{DRAWING}.md").read_text(encoding="utf-8")
        base = json.loads("\n".join(drawing_text.splitlines()[1:-1]))
        repair = {"task_id": "T03", "title": "repair", "kind": "repair", "depends_on": []}
        request = supervisor_authority.AuthorityRequest(
            action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor",
            target=TARGET, reason="repair while blocked", task_id="T01", drawing_id=DRAWING, authorization=ref,
            edit_paths=(f"drawings/{DRAWING}.md",), base_drawing=base,
            candidate_drawing={**base, "revision": 2, "tasks": [*base["tasks"], repair]},
        )
        self._occupy_wake()
        with self.assertRaises(supervisor_budget.BudgetError):
            self.cli.record_adjudication(self.root, request, now=AT, env=self.env)
        self.store.append("task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": TARGET},
                          {"drawing_id": DRAWING, "task_id": "T01", "to": "current",
                           "capability_ref": "operator@2026-11-28:unblock-r2", "reason": "unblock"},
                          at=AT.isoformat())
        second_blk = self.store.append("task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": TARGET},
                                       {"drawing_id": DRAWING, "task_id": "T01", "code": "BLOCK_CONFIRM_REQUIRED",
                                        "suggested_action": "resolve", "default_if_ignored": "stay blocked",
                                        "reason": "second block"}, at=AT.isoformat())
        self.wake.unlink()
        self.cli.record_adjudication(self.root, request, now=AT, env=self.env)
        with self.assertRaises(supervisor_budget.BudgetError) as conflict:
            self._gate(now=AT)
        self.assertEqual(conflict.exception.kind, "conflict")
        self.assertIsNotNone(supervisor._pending_wake(self.root, TARGET, block_id=(second_blk["seq"], "BLOCK_CONFIRM_REQUIRED")))

    def test_write_ahead_receipt_recovers_if_interrupted_around_wake_write(self):
        self._workspace()
        self._failure("D-first", 1)
        blk = self._block(2)
        t_call = NOW + timedelta(minutes=2, seconds=5)
        orig_write = supervisor._write_wake_safe
        orig_pending = supervisor._pending_wake

        def crash_before_wake(*args, **kwargs):
            raise RuntimeError("simulated crash before wake write")

        with patch.object(supervisor, "_write_wake_safe", side_effect=crash_before_wake):
            with self.assertRaises(RuntimeError):
                self._gate(now=t_call)
        self.assertFalse(self.wake.exists())
        self.assertIsNotNone(supervisor._wake_receipt(self.root))

        def crash_after_wake(root, target, packet=None, *, block_id=None, clear=False):
            if clear:
                raise RuntimeError("simulated crash after wake write before clear")
            return orig_pending(root, target, packet, block_id=block_id, clear=clear)

        with patch.object(supervisor, "_write_wake_safe", side_effect=orig_write), \
             patch.object(supervisor, "_pending_wake", side_effect=crash_after_wake):
            with self.assertRaises(RuntimeError):
                self._gate(now=t_call)
        self.assertTrue(self.wake.is_file())
        self.assertIsNotNone(supervisor._wake_receipt(self.root))

        res = self._gate(now=t_call)
        self.assertEqual(res["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
        self.assertEqual(res["blocked_code"], "BLOCK_VERDICT_CONFLICT")
        self.assertIsNone(supervisor._pending_wake(self.root, TARGET))
        self.assertEqual(supervisor._wake_receipt(self.root)["block_id"], [blk["seq"], "BLOCK_VERDICT_CONFLICT"])

    def _seed_pending_journal(self):
        self._workspace()
        self._failure("D-first", 1)
        self._failure("D-second", 2)
        self._task_event("task.repairing", 3, reason="intervention")
        self._failure("D-third", 4)
        self._failure("D-fourth", 5)
        ref = "operator@2026-11-28:repair-rev2"
        self.store.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": DRAWING},
                          {"grant_id": "G-journal", "capability_ref": ref, "owner": "operator@2026-11-28",
                           "task": TARGET, "expires_at": (AT + timedelta(hours=1)).isoformat(),
                           "reason": "repair grant", "scope": {"kind": "repair_amend", "drawing_id": DRAWING,
                                                                 "revision": 2}}, at=AT.isoformat())
        drawing_text = (self.root / "drawings" / f"{DRAWING}.md").read_text(encoding="utf-8")
        base = json.loads("\n".join(drawing_text.splitlines()[1:-1]))
        repair = {"task_id": "T03", "title": "repair", "kind": "repair", "depends_on": []}
        request = supervisor_authority.AuthorityRequest(
            action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor",
            target=TARGET, reason="repair after second K", task_id="T01", drawing_id=DRAWING, authorization=ref,
            edit_paths=(f"drawings/{DRAWING}.md",), base_drawing=base,
            candidate_drawing={**base, "revision": 2, "tasks": [*base["tasks"], repair]},
        )
        self._occupy_wake()
        with self.assertRaises(supervisor_budget.BudgetError):
            self.cli.record_adjudication(self.root, request, env=self.env)
        (journal,) = self.wake.parent.glob("adj-*.json")
        pending = json.loads(journal.read_text(encoding="utf-8"))
        return request, journal, pending

    def test_journal_wake_packet_must_match_decision(self):
        request, journal, pending = self._seed_pending_journal()
        self.assertEqual(pending["state"], "pending")
        self.assertEqual(pending["wake_packet"]["round_keys"], ["D-fourth", "D-third"])
        for field, value in (("target", f"{DRAWING}/T02"), ("blocked_code", "BLOCK_VERDICT_CONFLICT"),
                             ("round_keys", ["D-first"])):
            with self.subTest(field=field):
                self.wake.unlink(missing_ok=True)
                modified = {**pending, "wake_packet": {**pending["wake_packet"], field: value}}
                journal.write_text(json.dumps(modified), encoding="utf-8")
                with self.assertRaises(supervisor_authority.AuthorityError) as rejected:
                    self.cli.record_adjudication(self.root, request, env=self.env)
                self.assertEqual((rejected.exception.path, rejected.exception.kind), ("/journal", "conflict"))
                self.assertFalse(self.wake.exists())
                self.assertEqual(json.loads(journal.read_text(encoding="utf-8")), modified)

    def test_journal_unencodable_wake_packet_raises_conflict(self):
        request, journal, pending = self._seed_pending_journal()
        self.wake.unlink(missing_ok=True)
        modified = {**pending, "wake_packet": {**pending["wake_packet"], "round_keys": ["\ud800"]}}
        raw_text = json.dumps(modified, ensure_ascii=True)
        journal.write_text(raw_text, encoding="utf-8")
        with self.assertRaises(supervisor_authority.AuthorityError) as rejected:
            self.cli.record_adjudication(self.root, request, env=self.env)
        self.assertEqual((rejected.exception.path, rejected.exception.kind), ("/journal", "conflict"))
        self.assertFalse(self.wake.exists())
        self.assertEqual(journal.read_text(encoding="utf-8"), raw_text)
