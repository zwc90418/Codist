"""Offline acceptance tests for DRW-0029 T04: AC-205/c1, c2, c5 & W-06."""

from __future__ import annotations

import io
import importlib
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import Any
from unittest.mock import patch

from codist import (
    clock,
    dispatch as dispatch_api,
    drawing_schema,
    ledger_core,
    ledger_store,
    ledger_view,
    supervisor,
    supervisor_adhoc,
    supervisor_authority,
    supervisor_budget,
    supervisor_judge,
    supervisor_lease,
    supervisor_loop,
    supervisor_queue,
    supervisor_wake,
)
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 14, 0, 0, tzinfo=SHANGHAI)
SUPERVISOR_ACTOR = {"id": "codist.supervisor", "role": "supervisor"}
VALIDATOR_ACTOR = {"id": "codist.validator", "role": "validator"}
REVIEWER_ACTOR = {"id": "codist.reviewer", "role": "reviewer"}


def _require_converge(case: unittest.TestCase) -> ModuleType:
    """Import codist.supervisor_converge; fail with AssertionError (never ImportError) in red phase."""
    try:
        return importlib.import_module("codist.supervisor_converge")
    except ModuleNotFoundError as exc:
        case.fail(f"codist.supervisor_converge is not implemented yet: {exc}")


def _require_gate(case: unittest.TestCase, sc: ModuleType) -> Any:
    """Require ConvergenceAuthorityGate; fail with AssertionError (never AttributeError/ImportError) in red phase."""
    gate_cls = getattr(sc, "ConvergenceAuthorityGate", None)
    if gate_cls is None:
        case.fail("codist.supervisor_converge.ConvergenceAuthorityGate is not implemented yet")
    return gate_cls


def _bind_lease_env(root: Path, *, at: datetime, session_id: str = "sup-t05") -> dict[str, str]:
    guard = supervisor.SupervisorLeaseGuard(root, now_fn=lambda: at)
    rec = guard.bind(session_id, supervisor_pid=os.getpid(), now=at)
    return {
        "CODIST_SUPERVISOR_ROLE": "supervisor",
        "CODIST_SUPERVISOR_SESSION_ID": rec.session_id,
        "CODIST_SUPERVISOR_EPOCH": str(rec.epoch),
        "CODIST_SUPERVISOR_LEASE_KEY": rec.lease_key,
    }


def _write_and_register_drawing(
    root: Path,
    store: ledger_store.Ledger,
    *,
    at: datetime,
    drawing_id: str = "DRW-0029",
    revision: int = 1,
    task_ids: tuple[str, ...] = ("T04", "T05"),
    milestone: str = "M9",
    kind: str = "build",
    activate: bool = False,
    active_task: str | None = None,
    reason: str | None = None,
) -> supervisor_queue.DrawingPin:
    prd = {"id": "PRD-0001", "rev": 40, "hash": "c" * 64}
    block: dict[str, Any] = {
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": revision,
        "milestone": milestone,
        "prd": prd,
        "tasks": [{"task_id": tid, "title": tid, "kind": kind, "depends_on": []} for tid in task_ids],
    }
    drw_hash = drawing_schema.drawing_hash(block)
    fence = chr(96) * 3
    archive = root / "drawings" / "archive"
    archive.mkdir(parents=True, exist_ok=True)
    text = f"{fence}codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n{fence}\n"
    (archive / f"{drawing_id}.rev{revision}.md").write_text(text, encoding="utf-8")
    if activate:
        (root / "drawings" / f"{drawing_id}.md").write_text(text, encoding="utf-8")
    payload: dict[str, Any] = {
        "drawing_id": drawing_id,
        "revision": revision,
        "drawing_hash": drw_hash,
        "json_hash": "b" * 64,
        "prd": prd,
        "task_ids": list(task_ids),
        "milestone": milestone,
    }
    if reason is not None:
        payload["reason"] = reason
    fixture_append(store,
        "drawing.validated",
        VALIDATOR_ACTOR,
        {"kind": "drawing", "id": drawing_id, "rev": revision},
        payload,
        at=at.isoformat(),
    )
    if activate:
        store.append(
            "drawing.activated",
            SUPERVISOR_ACTOR,
            {"kind": "drawing", "id": drawing_id, "rev": revision},
            {"drawing": {"id": drawing_id, "rev": revision}},
            at=(at + timedelta(seconds=1)).isoformat(),
        )
    if active_task is not None:
        store.append(
            "task.activated",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": f"{drawing_id}/{active_task}"},
            {"drawing_id": drawing_id, "task_id": active_task},
            at=(at + timedelta(seconds=2)).isoformat(),
        )
    return supervisor_queue.DrawingPin(drawing_id, revision, drw_hash)


def _append_dispatch_pair(
    store: ledger_store.Ledger,
    *,
    dispatch_id: str,
    run_id: str,
    target: str,
    at: datetime,
    group_id: str = "grp-default",
    channel: str = "offline",
    provider: str = "deepseek-account",
    model: str = "deepseek-flash",
    effort: str = "high",
    include_started: bool = True,
    run_id_on_started_only: bool = False,
) -> None:
    req_runner = dispatch_api.Runner(
        channel=channel, vendor=provider, model=model, effort=effort,
        run_id=None if run_id_on_started_only else run_id,
        group_id=None if run_id_on_started_only else group_id,
    ).as_payload()
    if run_id_on_started_only:
        req_runner = dict(req_runner) | {"group_id": group_id}
    started_runner = dispatch_api.Runner(
        channel=channel, vendor=provider, model=model, effort=effort,
        run_id=run_id, group_id=group_id,
    ).as_payload()
    store.append(
        ledger_core.DISPATCH_REQUESTED,
        SUPERVISOR_ACTOR,
        {"kind": "dispatch", "id": dispatch_id},
        {
            "dispatch_id": dispatch_id,
            "kind": "worker",
            "target": target,
            "runner": req_runner,
            "timeout_s": 120,
            "prompt": {"path": f"run/workers/{run_id}/prompt.txt", "sha256": "0" * 64},
            "fingerprint": f"fp-{dispatch_id}",
            "worker_type": "code",
            "artifact_kind": "code",
            "stage": "build",
            "task_id": target.split("/")[-1],
        },
        at=at.isoformat(),
    )
    if include_started:
        store.append(
            ledger_core.DISPATCH_STARTED,
            SUPERVISOR_ACTOR,
            {"kind": "dispatch", "id": dispatch_id},
            {
                "dispatch_id": dispatch_id,
                "prompt_sha256": "0" * 64,
                "group_id": group_id,
                "runner": started_runner,
            },
            at=(at + timedelta(seconds=1)).isoformat(),
        )


def _append_review_received(
    store: ledger_store.Ledger,
    *,
    dispatch_id: str,
    review_id: str,
    verdict: str,
    counts: dict[str, int],
    findings: list[dict[str, Any]],
    at: datetime,
) -> None:
    store.append(
        "review.received",
        REVIEWER_ACTOR,
        {"kind": "review", "id": review_id},
        {
            "review_id": review_id,
            "dispatch_id": dispatch_id,
            "verdict": verdict,
            "counts": counts,
            "findings": findings,
            "report": {"path": f"reviews/{dispatch_id}.json", "sha256": "d" * 64},
        },
        at=at.isoformat(),
    )


def _envelope_bytes(
    *,
    run_id: str,
    terminal_state: str,
    duration_s: float = 10.0,
    dispatch_id: str | None = None,
    suggested_action: str = "inspect",
) -> bytes:
    doc: dict[str, Any] = {
        "run_id": run_id,
        "terminal_state": terminal_state,
        "duration_s": duration_s,
        "receipt_path": None,
        "report_path": None,
        "suggested_action": suggested_action,
    }
    if dispatch_id is not None:
        doc["dispatch_id"] = dispatch_id
    return json.dumps(doc, sort_keys=True).encode("utf-8")


class Ladder(unittest.TestCase):
    """AC-205/c1, c2, c5 & W-06: cumulative non-convergence ladder, amend closed set, repair/deferred, round-key dedup."""

    def test_cumulative_k_with_intervening_convergence_blocks_resend(self) -> None:
        """AC-205/c1 & W-06: fail -> intermediate convergence (unaccepted) -> fail reaches cumulative K=2, blocks unchanged resend and wakes supervisor."""
        sc = _require_converge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = ledger_store.Ledger(root)
        target = "DRW-0029/T04"
        _write_and_register_drawing(root, store, at=NOW, activate=True, active_task="T04")

        # Round 1 (D-1): non-convergent (max_rounds_reached via dispatch.ended) -> cumulative count = 1.
        _append_dispatch_pair(store, dispatch_id="D-1", run_id="r-1", target=target, at=NOW + timedelta(minutes=1))
        store.append(
            ledger_core.DISPATCH_ENDED,
            SUPERVISOR_ACTOR,
            {"kind": "dispatch", "id": "D-1"},
            {
                "dispatch_id": "D-1",
                "outcome": "returned",
                "exit_code": 0,
                "error_class": None,
                "excerpt": {"terminal_state": "max_rounds_reached", "envelope_path": "run/inbox/r-1.done.json"},
                "tier": None,
                "blocked_code": None,
                "task_id": "T04",
            },
            at=(NOW + timedelta(minutes=2)).isoformat(),
        )

        ladder = sc.ConvergenceLadder()
        snap1 = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=2, seconds=5))
        state1 = snap1.tasks[target]
        self.assertEqual(state1.non_convergent_count, 1)
        self.assertEqual(state1.failed_round_keys, ("D-1",))
        self.assertFalse(state1.tripped)
        self.assertTrue(ladder.check_resend(snap1, task_key=target).allowed)

        # Round 2 (D-2): intermediate convergence (ready_to_accept + pass review + task.completed, NOT task.accepted) -> must NOT reset!
        _append_dispatch_pair(store, dispatch_id="D-2", run_id="r-2", target=target, at=NOW + timedelta(minutes=3))
        store.append(
            ledger_core.DISPATCH_ENDED,
            SUPERVISOR_ACTOR,
            {"kind": "dispatch", "id": "D-2"},
            {
                "dispatch_id": "D-2",
                "outcome": "returned",
                "exit_code": 0,
                "error_class": None,
                "excerpt": {"terminal_state": "ready_to_accept", "envelope_path": "run/inbox/r-2.done.json"},
                "tier": None,
                "blocked_code": None,
                "task_id": "T04",
            },
            at=(NOW + timedelta(minutes=4)).isoformat(),
        )
        _append_review_received(
            store,
            dispatch_id="D-2",
            review_id="code:D-2",
            verdict="pass",
            counts={"P0": 0, "P1": 0, "P2": 0, "P3": 0},
            findings=[],
            at=NOW + timedelta(minutes=4, seconds=5),
        )
        store.append(
            "task.completed",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": target},
            {"drawing_id": "DRW-0029", "task_id": "T04"},
            at=(NOW + timedelta(minutes=4, seconds=10)).isoformat(),
        )

        snap2 = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=4, seconds=30))
        state2 = snap2.tasks[target]
        self.assertEqual(state2.non_convergent_count, 1, "unaccepted intermediate convergence must NOT reset count")
        self.assertEqual(state2.intermediate_convergences, 1)
        self.assertEqual(state2.failed_round_keys, ("D-1",))
        self.assertFalse(state2.tripped)

        # Round 3 (D-3): second non-convergent round (review.received with P1) -> cumulative count reaches K=2!
        _append_dispatch_pair(store, dispatch_id="D-3", run_id="r-3", target=target, at=NOW + timedelta(minutes=5))
        _append_review_received(
            store,
            dispatch_id="D-3",
            review_id="code:D-3",
            verdict="fail",
            counts={"P0": 0, "P1": 1, "P2": 0, "P3": 0},
            findings=[{"id": "F-01", "severity": "P1", "status": "open"}],
            at=NOW + timedelta(minutes=6),
        )

        snap3 = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=6, seconds=10))
        state3 = snap3.tasks[target]
        self.assertEqual(state3.threshold_k, 2)
        self.assertEqual(state3.non_convergent_count, 2)
        self.assertEqual(state3.failed_round_keys, ("D-1", "D-3"))
        self.assertTrue(state3.tripped)
        self.assertTrue(state3.resend_blocked)
        self.assertIsNotNone(state3.wake_packet)
        self.assertEqual(state3.wake_packet["schema"], "codist/supervisor-wake@1")
        self.assertEqual(state3.wake_packet["trigger"], "non_convergence")
        self.assertEqual(state3.wake_packet["target"], target)
        self.assertTrue(state3.wake_packet["resend_forbidden"])
        self.assertEqual(tuple(state3.wake_packet["actions"]), sc.AMEND_ACTIONS)
        self.assertEqual(len(sc.AMEND_ACTIONS), 9)
        self.assertNotIn("resend_unchanged", state3.wake_packet["actions"])

        # W-06 negative: unchanged resend is rejected with E_SUPERVISOR_WAKE_INVALID + wake_packet.
        decision = ladder.check_resend(snap3, task_key=target)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.error_code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual(decision.error_kind, "business_reject")
        self.assertEqual(decision.wake_packet, state3.wake_packet)

        with self.assertRaises(sc.ConvergenceError) as refused:
            ladder.guard_resend(snap3, task_key=target)
        self.assertEqual(refused.exception.code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual(refused.exception.kind, "business_reject")
        self.assertEqual(refused.exception.wake_packet, state3.wake_packet)

        # Consuming supervisor_judge#SupervisorJudge: idle/same-group Judge rejected; structured intervention allowed.
        ctx = supervisor_judge.JudgeContext(
            tick=1, at=snap3.at, stage="dispatch", active_drawing="DRW-0029",
            current_task=target, task_state="active", head_seq=snap3.head_seq,
        )
        same_group_judge = supervisor_judge.FakeJudge(
            script=(
                supervisor_judge.JudgeAction(
                    kind="select_channel", target=target, reason="blind retry same group",
                    payload={"channel": "offline", "provider": "deepseek-account", "model": "deepseek-flash", "effort": "high", "group_id": "grp-default"},
                ),
            ),
        )
        with self.assertRaises(sc.ConvergenceError) as judge_refused:
            ladder.evaluate_judge_action(same_group_judge, ctx, snapshot=snap3)
        self.assertEqual(judge_refused.exception.code, "E_SUPERVISOR_WAKE_INVALID")

        idle_judge = supervisor_judge.FakeJudge(script=(None,))
        with self.assertRaises(sc.ConvergenceError) as idle_refused:
            ladder.evaluate_judge_action(idle_judge, ctx, snapshot=snap3)
        self.assertEqual(idle_refused.exception.code, "E_SUPERVISOR_WAKE_INVALID")

        repair_judge = supervisor_judge.FakeJudge(
            script=(
                supervisor_judge.JudgeAction(
                    kind="insert_repair", target=target, reason="insert targeted repair",
                    payload={"drawing_id": "DRW-0029", "task_id": "T04", "findings": ["F-01"]},
                ),
            ),
        )
        j_act, j_dec = ladder.evaluate_judge_action(repair_judge, ctx, snapshot=snap3)
        self.assertEqual(j_act.kind, "insert_repair")
        self.assertTrue(j_dec.allowed)

        # Determinism: identical events + clock produce identical input_hash and snapshot.
        snap3_repeat = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=6, seconds=10))
        self.assertEqual(snap3.input_hash, snap3_repeat.input_hash)
        self.assertEqual(snap3.tasks[target].to_dict(), snap3_repeat.tasks[target].to_dict())

    def test_repair_and_deferred_paths(self) -> None:
        """AC-205/c2: independent repair drawing stack push/pop via supervisor_queue AND task.skipped(deferred, resume_after) via deferred_resume + stage=close debt clearance."""
        sc = _require_converge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        codist_home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(codist_home)}))
        store = ledger_store.Ledger(root)
        ladder = sc.ConvergenceLadder()

        # --- Path 1: Independent repair drawing push & pop-back (reusing supervisor_queue semantics) ---
        main_pin = _write_and_register_drawing(
            root, store, at=NOW, drawing_id="DRW-0029", task_ids=("T04", "T05"), activate=True, active_task="T04",
        )
        next_pin = _write_and_register_drawing(
            root, store, at=NOW + timedelta(seconds=5), drawing_id="DRW-0030", task_ids=("T01",),
        )
        repair_pin = _write_and_register_drawing(
            root, store, at=NOW + timedelta(seconds=10), drawing_id="DRW-0099", task_ids=("T01",), kind="repair",
        )

        # Trip DRW-0029/T04 with K=2 distinct non-convergent dispatches.
        for idx in (1, 2):
            _append_dispatch_pair(
                store, dispatch_id=f"D-m{idx}", run_id=f"r-m{idx}", target="DRW-0029/T04",
                at=NOW + timedelta(minutes=idx),
            )
            _append_review_received(
                store, dispatch_id=f"D-m{idx}", review_id=f"code:D-m{idx}", verdict="fail",
                counts={"P0": 0, "P1": 1}, findings=[{"id": f"F-0{idx}", "severity": "P1"}],
                at=NOW + timedelta(minutes=idx, seconds=30),
            )

        t_push = NOW + timedelta(minutes=3)
        tripped = ladder.fold(store.verified_events(), now=t_push)
        self.assertTrue(tripped.tasks["DRW-0029/T04"].tripped)

        # Plan independent repair drawing push via ConvergenceLadder (pure domain).
        plan_repair = ladder.plan_amend_action(
            "repair_drawing",
            events=store.verified_events(),
            now=t_push,
            drawing_id="DRW-0029",
            task_id="T04",
            reason="preempt with dedicated repair drawing DRW-0099",
            repair_pin=repair_pin,
            pending=(next_pin,),
            dependencies=lambda _pin: frozenset(),
        )
        self.assertEqual(plan_repair.action, "repair_drawing")
        self.assertTrue(plan_repair.resets_counter)
        self.assertEqual(plan_repair.metadata["preempted_drawing"], main_pin.drawing_id)
        self.assertEqual(plan_repair.metadata["repair_drawing"], repair_pin.drawing_id)
        self.assertEqual(len(plan_repair.planned_events), 1)
        self.assertEqual(plan_repair.planned_events[0].event_type, "drawing.activated")

        # Execute push through real supervisor_queue.SupervisorQueue to prove full stack & pop-back compatibility.
        queue = supervisor_queue.SupervisorQueue(root, now_fn=lambda: t_push)
        queue.add(lambda: next_pin, lambda: supervisor_queue.drawing_facts(store.verified_events()), lambda _p: frozenset(), by="supervisor")
        before_queue_bytes = queue.path.read_bytes()

        def _activate_repair(pin: supervisor_queue.DrawingPin, at: datetime) -> None:
            ev = plan_repair.planned_events[0]
            self.assertEqual(ev.payload["drawing"]["id"], pin.drawing_id)
            (root / "drawings" / f"{pin.drawing_id}.md").write_bytes((root / "drawings" / "archive" / f"{pin.drawing_id}.rev1.md").read_bytes())
            store.append(ev.event_type, SUPERVISOR_ACTOR, ev.obj, ev.payload, at=at.isoformat())

        pushed = queue.push_repair(
            lambda: repair_pin,
            lambda: supervisor_queue.drawing_facts(store.verified_events()),
            lambda _p: frozenset(),
            _activate_repair,
        )
        self.assertEqual(pushed, repair_pin)
        self.assertEqual(supervisor_queue.drawing_facts(store.verified_events()).active, repair_pin)
        self.assertEqual(queue.path.read_bytes(), before_queue_bytes)

        # Complete & close DRW-0099 -> stack pops back to DRW-0029 (T04) AND resets T04's convergence counter!
        t_close = t_push + timedelta(minutes=1)
        store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0099/T01"}, {"drawing_id": "DRW-0099", "task_id": "T01"}, at=t_close.isoformat())
        store.append("task.accepted", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0099/T01"}, {"drawing_id": "DRW-0099", "task_id": "T01"}, at=(t_close + timedelta(seconds=1)).isoformat())
        store.append(
            "drawing.closed", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0099", "rev": 1},
            {"drawing_id": "DRW-0099", "revision": 1, "drawing_hash": repair_pin.drawing_hash, "reason": "repair done", "capability_ref": "operator@2026-11-28:close", "scope": [], "handover": []},
            at=(t_close + timedelta(seconds=2)).isoformat(),
        )

        facts_after = supervisor_queue.drawing_facts(store.verified_events())
        self.assertEqual(facts_after.active, main_pin)
        l1_after = json.loads(ledger_view.build_tier(root, 1, now=t_close + timedelta(seconds=5)))
        self.assertEqual((l1_after["active_drawing"]["id"], l1_after["current_task"]["id"]), ("DRW-0029", "T04"))
        post_repair = ladder.fold(store.verified_events(), now=t_close + timedelta(seconds=5))
        self.assertEqual(post_repair.tasks["DRW-0029/T04"].non_convergent_count, 0)
        self.assertEqual(post_repair.tasks["DRW-0029/T04"].last_reset_kind, "repair_drawing")
        self.assertFalse(post_repair.tasks["DRW-0029/T04"].tripped)

        # --- Path 2: task.skipped(kind="deferred", resume_after="T05") + deferred_resume window + stage=close debt prompt ---
        t_defer = t_close + timedelta(minutes=1)
        plan_defer = ladder.plan_amend_action(
            "defer_task",
            events=store.verified_events(),
            now=t_defer,
            drawing_id="DRW-0029",
            task_id="T04",
            resume_after="T05",
            capability_ref="operator@2026-11-28:defer-t04",
            reason="defer T04 until T05 lands integration hook",
        )
        self.assertEqual(plan_defer.action, "defer_task")
        self.assertFalse(plan_defer.resets_counter)
        skip_ev = plan_defer.planned_events[0]
        self.assertEqual(skip_ev.event_type, "task.skipped")
        self.assertEqual((skip_ev.payload["kind"], skip_ev.payload["resume_after"]), ("deferred", "T05"))
        recorded_skip = store.append(skip_ev.event_type, SUPERVISOR_ACTOR, skip_ev.obj, skip_ev.payload, at=skip_ev.at)

        # Before T05 is accepted: NO early resume hint, and plan_deferred_resume rejects.
        win_early = ladder.evaluate_deferred_windows(store.verified_events(), now=t_defer + timedelta(seconds=5))
        self.assertEqual(win_early.resume_hints, ())
        self.assertFalse(win_early.debt_clearance_prompt)
        self.assertEqual(json.loads(ledger_view.build_tier(root, 1, now=t_defer + timedelta(seconds=5))).get("deferred", []), [])
        with self.assertRaises(sc.ConvergenceError) as too_early:
            ladder.plan_deferred_resume(
                store.verified_events(), drawing_id="DRW-0029", task_id="T04",
                capability_ref="operator@2026-11-28:resume-t04", reason="too early", now=t_defer + timedelta(seconds=5),
            )
        self.assertEqual(too_early.exception.code, "E_FIELD_OUT_OF_RANGE")

        # Accept T05 -> window immediately opens in BOTH ConvergenceLadder AND real ledger_view L1/L2!
        t_acc = t_defer + timedelta(minutes=1)
        acc_ev = store.append("task.accepted", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T05"}, {"drawing_id": "DRW-0029", "task_id": "T05"}, at=t_acc.isoformat())
        win_ready = ladder.evaluate_deferred_windows(store.verified_events(), now=t_acc + timedelta(seconds=1))
        self.assertTrue(win_ready.debt_clearance_prompt)
        self.assertEqual(win_ready.reason, "deferred_resume_ready")
        self.assertEqual(len(win_ready.resume_hints), 1)
        expected_hint = {
            "drawing_id": "DRW-0029", "revision": 1, "task_id": "T04",
            "skip_seq": recorded_skip["seq"], "resume_after": "T05",
            "accepted_seq": acc_ev["seq"], "hint": "待恢复原任务",
        }
        self.assertEqual(win_ready.resume_hints[0], expected_hint)
        for tier in (1, 2):
            proj = json.loads(ledger_view.build_tier(root, tier, now=t_acc + timedelta(seconds=1)))
            self.assertEqual(proj["deferred"], [expected_hint])

        # Resume T04 via plan_deferred_resume -> hint retires cleanly.
        t_res = t_acc + timedelta(seconds=10)
        res_ev = ladder.plan_deferred_resume(
            store.verified_events(), drawing_id="DRW-0029", task_id="T04",
            capability_ref="operator@2026-11-28:resume-t04", reason="T05 accepted; resume T04", now=t_res,
        )
        store.append(res_ev.event_type, SUPERVISOR_ACTOR, res_ev.obj, res_ev.payload, at=res_ev.at)
        win_retired = ladder.evaluate_deferred_windows(store.verified_events(), now=t_res + timedelta(seconds=1))
        self.assertEqual(win_retired.resume_hints, ())
        self.assertEqual(json.loads(ledger_view.build_tier(root, 1, now=t_res + timedelta(seconds=1))).get("deferred", []), [])

        # stage=close with recorded debt triggers debt clearance prompt.
        debt_plan = ladder.plan_amend_action(
            "record_debt", events=store.verified_events(), now=t_res + timedelta(seconds=2),
            drawing_id="DRW-0029", task_id="T04", reason="minor polish deferred to close",
            debt_summary="P2: tighten error detail format",
        )
        close_win = ladder.evaluate_deferred_windows(
            store.verified_events(), now=t_res + timedelta(seconds=5), stage="close",
            debt_items=(debt_plan.metadata["debt_entry"],),
        )
        self.assertTrue(close_win.debt_clearance_prompt)
        self.assertEqual(close_win.reason, "stage_close_debt_clearance")
        self.assertEqual(len(close_win.debt_items), 1)

        # Closed set validation: all 9 actions accepted; unknown action rejected.
        for act in sc.AMEND_ACTIONS:
            self.assertIn("cli", ladder.validate_amend_action(act))
        with self.assertRaises(sc.ConvergenceError) as bad_act:
            ladder.validate_amend_action("resend_unchanged")
        self.assertEqual(bad_act.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_round_key_dedup_and_reset(self) -> None:
        """AC-205/c5: same dispatch_id review.received(P1) + max_rounds_reached envelope (via run_id) counts as 1; second dispatch_id makes 2 and trips; intervention between rounds resets count."""
        sc = _require_converge(self)
        ladder = sc.ConvergenceLadder()
        target = "DRW-0029/T04"

        # Case A: same dispatch_id (D-1) has BOTH review.received(P1) AND max_rounds_reached envelope mapped via run_id -> count MUST be 1!
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = ledger_store.Ledger(root)
        _write_and_register_drawing(root, store, at=NOW, activate=True, active_task="T04")

        # Put run_id on dispatch.started to verify both requested & started participate in run_id -> dispatch_id mapping.
        _append_dispatch_pair(
            store, dispatch_id="D-1", run_id="run-alpha", target=target,
            at=NOW + timedelta(minutes=1), run_id_on_started_only=True,
        )
        _append_review_received(
            store, dispatch_id="D-1", review_id="code:D-1", verdict="fail",
            counts={"P0": 0, "P1": 1, "P2": 0, "P3": 0},
            findings=[{"id": "F-01", "severity": "P1", "status": "open"}],
            at=NOW + timedelta(minutes=1, seconds=30),
        )
        # External terminal envelope carries ONLY run_id (no dispatch_id field!) -> must resolve via run_id -> D-1!
        env_d1 = _envelope_bytes(run_id="run-alpha", terminal_state="max_rounds_reached", duration_s=20.0)
        snap_one = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=2), envelopes=(env_d1,))
        self.assertEqual(snap_one.run_to_dispatch["run-alpha"], "D-1")
        st_one = snap_one.tasks[target]
        self.assertEqual(st_one.non_convergent_count, 1, "same dispatch_id review(P1) + envelope(max_rounds_reached) must dedup to 1")
        self.assertEqual(st_one.failed_round_keys, ("D-1",))
        self.assertEqual(st_one.rounds[0].review_ids, ("code:D-1",))
        self.assertEqual(st_one.rounds[0].run_ids, ("run-alpha",))
        self.assertFalse(st_one.tripped)

        # Second distinct dispatch_id (D-2) fails via envelope -> count rises to 2 and trips breaker!
        _append_dispatch_pair(store, dispatch_id="D-2", run_id="run-beta", target=target, at=NOW + timedelta(minutes=3))
        env_d2 = _envelope_bytes(run_id="run-beta", terminal_state="max_rounds_reached", duration_s=15.0)
        snap_two = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=4), envelopes=(env_d1, env_d2))
        st_two = snap_two.tasks[target]
        self.assertEqual(st_two.non_convergent_count, 2)
        self.assertEqual(st_two.failed_round_keys, ("D-1", "D-2"))
        self.assertTrue(st_two.tripped)
        with self.assertRaises(sc.ConvergenceError) as tripped_err:
            ladder.guard_resend(snap_two, task_key=target)
        self.assertEqual(tripped_err.exception.code, "E_SUPERVISOR_WAKE_INVALID")

        # Negative: unmapped bare run_id in envelope MUST be rejected fail-closed (never treated as standalone round key).
        bad_env = _envelope_bytes(run_id="run-orphan", terminal_state="max_rounds_reached")
        with self.assertRaises(sc.ConvergenceError) as orphan_err:
            ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=4), envelopes=(bad_env,))
        self.assertEqual(orphan_err.exception.code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual(orphan_err.exception.kind, "conflict")

        # Negative: envelope dispatch_id disagreeing with run_id -> dispatch_id mapping MUST be rejected.
        mismatch_env = _envelope_bytes(run_id="run-alpha", dispatch_id="D-2", terminal_state="max_rounds_reached")
        with self.assertRaises(sc.ConvergenceError) as mismatch_err:
            ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=4), envelopes=(mismatch_env,))
        self.assertEqual(mismatch_err.exception.code, "E_SUPERVISOR_WAKE_INVALID")

        # Case B: substantial intervention between D-1 and D-2 resets count -> count after D-2 is 1 (NOT tripped)!
        for intervention in ("repair", "amend_drawing", "switch_group"):
            with self.subTest(intervention=intervention):
                r_dir = Path(self.enterContext(TemporaryDirectory())).resolve()
                r_store = ledger_store.Ledger(r_dir)
                _write_and_register_drawing(r_dir, r_store, at=NOW, activate=True, active_task="T04")
                _append_dispatch_pair(r_store, dispatch_id="D-1", run_id="r-i1", target=target, at=NOW + timedelta(minutes=1), group_id="grp-flash")
                _append_review_received(
                    r_store, dispatch_id="D-1", review_id="code:D-1", verdict="fail",
                    counts={"P0": 0, "P1": 1}, findings=[{"id": "F-01", "severity": "P1"}],
                    at=NOW + timedelta(minutes=1, seconds=30),
                )
                e1 = _envelope_bytes(run_id="r-i1", terminal_state="max_rounds_reached", duration_s=20.0)
                mid_snap = ladder.fold(r_store.verified_events(), now=NOW + timedelta(minutes=2), envelopes=(e1,))
                self.assertEqual(mid_snap.tasks[target].non_convergent_count, 1)

                d2_group = "grp-flash"
                if intervention == "repair":
                    r_store.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T04", "reason": "supervisor repair"}, at=(NOW + timedelta(minutes=2, seconds=30)).isoformat())
                    after_int = ladder.fold(r_store.verified_events(), now=NOW + timedelta(minutes=2, seconds=40), envelopes=(e1,))
                    self.assertEqual(after_int.tasks[target].non_convergent_count, 0)
                    self.assertEqual(after_int.tasks[target].last_reset_kind, "repair")
                elif intervention == "amend_drawing":
                    _write_and_register_drawing(r_dir, r_store, at=NOW + timedelta(minutes=2, seconds=30), revision=2, activate=True, reason="repair")
                    after_int = ladder.fold(r_store.verified_events(), now=NOW + timedelta(minutes=2, seconds=40), envelopes=(e1,))
                    self.assertEqual(after_int.tasks[target].non_convergent_count, 0)
                    self.assertEqual(after_int.tasks[target].last_reset_kind, "amend_repair")
                else:
                    d2_group = "grp-pro"

                _append_dispatch_pair(
                    r_store, dispatch_id="D-2", run_id="r-i2", target=target,
                    at=NOW + timedelta(minutes=3), group_id=d2_group,
                    model="gpt-6.2-astra" if d2_group == "grp-pro" else "deepseek-flash",
                )
                e2 = _envelope_bytes(run_id="r-i2", terminal_state="max_rounds_reached", duration_s=15.0)
                final_snap = ladder.fold(r_store.verified_events(), now=NOW + timedelta(minutes=4), envelopes=(e1, e2))
                st = final_snap.tasks[target]
                self.assertEqual(st.non_convergent_count, 1, f"{intervention} between D-1 and D-2 must reset count")
                self.assertEqual(st.failed_round_keys, ("D-2",))
                self.assertEqual(st.intervention_count, 1)
                self.assertFalse(st.tripped)
                self.assertTrue(ladder.check_resend(final_snap, task_key=target).allowed)

        # Case C: task.accepted resets counter and intervention_count completely; naive clock rejected.
        r_acc = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_acc = ledger_store.Ledger(r_acc)
        _write_and_register_drawing(r_acc, s_acc, at=NOW, activate=True, active_task="T04")
        _append_dispatch_pair(s_acc, dispatch_id="D-a1", run_id="r-a1", target=target, at=NOW + timedelta(minutes=1))
        e_a1 = _envelope_bytes(run_id="r-a1", terminal_state="failed", duration_s=5.0)
        s_acc.append("task.accepted", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(NOW + timedelta(minutes=2)).isoformat())
        acc_snap = ladder.fold(s_acc.verified_events(), now=NOW + timedelta(minutes=3), envelopes=(e_a1,))
        self.assertEqual((acc_snap.tasks[target].non_convergent_count, acc_snap.tasks[target].intervention_count, acc_snap.tasks[target].last_reset_kind), (0, 0, "task.accepted"))

        with self.assertRaises(sc.ConvergenceError) as naive_err:
            ladder.fold(s_acc.verified_events(), now=datetime(2026, 11, 28, 14, 0, 0))
        self.assertEqual(naive_err.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_amend_budget_exhausted_blocks(self) -> None:
        """AC-205/c4 & W-07: hitting REQ-39 amend budget triggers BLOCK_AMEND_BUDGET + task.blocked stop, and any BLOCK_* hard-rejects same-round-key or auto-resend bypass with E_AMEND_OUT_OF_SCOPE."""
        sc = _require_converge(self)
        gate_cls = _require_gate(self, sc)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        codist_home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(codist_home)}))
        store = ledger_store.Ledger(root)
        target = "DRW-0029/T05"
        gate = gate_cls()

        # Register rev1, activate drawing & start T05 -> drawing is now started.
        _write_and_register_drawing(root, store, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        _append_dispatch_pair(store, dispatch_id="D-b1", run_id="r-b1", target=target, at=NOW + timedelta(seconds=20))

        # Produce 3 post-work revisions (rev2, rev3, rev4) -> hits REQ-39 default ceiling (3).
        for idx, rev in enumerate((2, 3, 4), start=1):
            _write_and_register_drawing(
                root, store, at=NOW + timedelta(minutes=idx), drawing_id="DRW-0029",
                revision=rev, task_ids=("T04", "T05"), activate=True, reason="repair",
            )
            b_state = gate.amend_budget_state(store.verified_events(), drawing_id="DRW-0029", now=NOW + timedelta(minutes=idx, seconds=10))
            self.assertEqual(b_state.used_amends, idx)
            self.assertEqual(b_state.effective_budget, 3)
            self.assertEqual(b_state.exhausted, idx >= 3)

        t_hit = NOW + timedelta(minutes=5)
        # Bogus non-operator override MUST be ignored (supervisor cannot self-adjust REQ-39 ceiling).
        store.append(
            "operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
            {"capability_ref": "supervisor@fake:raise-budget", "reason": "unauthorized self-raise", "scope": {"drawing_id": "DRW-0029", "amend_budget": 9}},
            at=(NOW + timedelta(minutes=4, seconds=30)).isoformat(),
        )
        self.assertEqual(gate.amend_budget_state(store.verified_events(), drawing_id="DRW-0029", now=t_hit).effective_budget, 3)

        # Direct AuthorityPolicy/AdjudicationRecorder check: supervisor attempting adjust_req39_budget is denied with BLOCK_AMEND_BUDGET.
        adj_req = supervisor_authority.AuthorityRequest(
            action=supervisor_authority.ACTION_ADJUST_REQ39_BUDGET,
            actor_role="supervisor",
            actor_id="codist.supervisor",
            target=target,
            reason="attempt to raise REQ-39 amend budget without operator",
            drawing_id="DRW-0029",
            task_id="T05",
            amend_budget=5,
        )
        adj_rec, adj_gate = gate.evaluate_authority(adj_req, events=store.verified_events(), now=t_hit)
        self.assertFalse(adj_rec.allowed)
        self.assertEqual(adj_rec.decision.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(adj_rec.decision.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertTrue(adj_gate.stop_required)
        self.assertEqual(adj_gate.blocked_code, "BLOCK_AMEND_BUDGET")

        # Domain gate: attempting a 4th amend hits BLOCK_AMEND_BUDGET and plans task.blocked.
        plan4, dec4 = gate.evaluate_amend(
            "amend_drawing", events=store.verified_events(), now=t_hit,
            drawing_id="DRW-0029", task_id="T05", reason="4th amend exceeds REQ-39 budget",
        )
        self.assertIsNone(plan4)
        self.assertFalse(dec4.allowed)
        self.assertTrue(dec4.stop_required)
        self.assertTrue(dec4.auto_blocked)
        self.assertEqual(dec4.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertEqual(dec4.error_code, "E_AMEND_OUT_OF_SCOPE")
        self.assertEqual(dec4.error_kind, "business_reject")
        self.assertEqual(len(dec4.planned_events), 1)
        self.assertEqual(dec4.planned_events[0].event_type, "task.blocked")
        self.assertEqual(dec4.planned_events[0].payload["code"], "BLOCK_AMEND_BUDGET")
        self.assertIsNotNone(dec4.wake_packet)
        self.assertEqual(dec4.wake_packet["schema"], "codist/supervisor-wake@1")
        self.assertEqual(dec4.wake_packet["blocked_code"], "BLOCK_AMEND_BUDGET")

        # CLI wiring: SupervisorDryRunCli.enforce_convergence_gate commits task.blocked, writes ops.jsonl & wake_packet.json.
        lease_env = _bind_lease_env(root, at=t_hit)
        cli = supervisor.SupervisorDryRunCli(now_fn=lambda: t_hit)
        cli_res = cli.enforce_convergence_gate(
            root, target=target, now=t_hit, amend_action="amend_drawing",
            reason="4th amend exceeds REQ-39 budget", env=lease_env,
        )
        self.assertFalse(cli_res["ok"])
        self.assertTrue(cli_res["stop_required"])
        self.assertEqual(cli_res["blocked_code"], "BLOCK_AMEND_BUDGET")
        self.assertEqual(cli_res["error_code"], "E_AMEND_OUT_OF_SCOPE")
        self.assertEqual(len(cli_res["committed_events"]), 1)
        self.assertEqual(cli_res["committed_events"][0]["type"], "task.blocked")
        self.assertEqual(cli_res["committed_events"][0]["payload"]["code"], "BLOCK_AMEND_BUDGET")
        wake_path = root / "run" / "supervisor" / "wake_packet.json"
        self.assertTrue(wake_path.is_file())
        self.assertEqual(json.loads(wake_path.read_text(encoding="utf-8"))["blocked_code"], "BLOCK_AMEND_BUDGET")
        ops_entries = supervisor_loop.read_ops_logs(root)
        self.assertTrue(any(e.get("event") == "supervisor.convergence.blocked" for e in ops_entries))

        # Idempotency: re-running CLI gate while already blocked must NOT append a duplicate task.blocked.
        t_after = t_hit + timedelta(seconds=10)
        cli_dup = cli.enforce_convergence_gate(
            root, target=target, now=t_after, dispatch_id="D-b1", env=lease_env,
        )
        self.assertFalse(cli_dup["ok"])
        self.assertEqual(cli_dup["error_code"], "E_AMEND_OUT_OF_SCOPE")
        self.assertEqual(cli_dup["committed_events"], [])
        self.assertEqual(sum(1 for e in store.verified_events() if e["type"] == "task.blocked"), 1)

        # W-07 negative: once BLOCK_AMEND_BUDGET is active, same round key, new round key, group switch, and Judge bypass ALL fail with E_AMEND_OUT_OF_SCOPE.
        for label, kwargs in (
            ("same_round_key", {"dispatch_id": "D-b1"}),
            ("new_round_key_auto_bypass", {"dispatch_id": "D-b2"}),
            ("group_switch_bypass", {"dispatch_id": "D-b2", "group_signature": "grp-pro", "allow_group_switch": True}),
        ):
            with self.subTest(bypass=label):
                with self.assertRaises(sc.ConvergenceError) as blocked_err:
                    gate.guard_dispatch(store.verified_events(), target=target, now=t_after, **kwargs)
                self.assertEqual(blocked_err.exception.code, "E_AMEND_OUT_OF_SCOPE")
                self.assertEqual(blocked_err.exception.kind, "business_reject")

        ctx = supervisor_judge.JudgeContext(
            tick=1, at=t_after.isoformat(), stage="dispatch", active_drawing="DRW-0029",
            current_task=target, task_state="blocked", head_seq=store.verified_events()[-1]["seq"],
        )
        bypass_judge = supervisor_judge.FakeJudge(
            script=(
                supervisor_judge.JudgeAction(
                    kind="select_channel", target=target, reason="try channel switch during BLOCK_AMEND_BUDGET",
                    payload={"channel": "dsh", "group_id": "grp-pro"},
                ),
            ),
        )
        with self.assertRaises(sc.ConvergenceError) as judge_err:
            gate.evaluate_judge_action(bypass_judge, ctx, events=store.verified_events(), now=t_after, dispatch_id="D-b1")
        self.assertEqual(judge_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # Also prove BLOCK_VERDICT_CONFLICT (second argue) blocks same-round-key and auto-dispatch with E_AMEND_OUT_OF_SCOPE.
        r_vc = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_vc = ledger_store.Ledger(r_vc)
        _write_and_register_drawing(r_vc, s_vc, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T05",), activate=True, active_task="T05")
        _append_dispatch_pair(s_vc, dispatch_id="D-vc1", run_id="r-vc1", target=target, at=NOW + timedelta(seconds=10))
        s_vc.append(
            "task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target},
            {"drawing_id": "DRW-0029", "task_id": "T05", "code": "BLOCK_VERDICT_CONFLICT", "suggested_action": "human verdict", "default_if_ignored": "stay blocked", "reason": "second argue conflict"},
            at=(NOW + timedelta(seconds=20)).isoformat(),
        )
        for did in ("D-vc1", "D-vc2"):
            with self.assertRaises(sc.ConvergenceError) as vc_err:
                gate.guard_dispatch(s_vc.verified_events(), target=target, now=NOW + timedelta(seconds=30), dispatch_id=did)
            self.assertEqual(vc_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # Operator release: operator.override raises amend_budget to 4 + task.unblocked clears active block,
        # allowing a NEW round key and 4th amend, while STILL rejecting replay of old blocked round key D-b1!
        t_rel = t_after + timedelta(minutes=1)
        store.append(
            "operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
            {"capability_ref": "operator@2026-11-28:raise-amend-budget", "reason": "operator raised budget to 4", "scope": {"drawing_id": "DRW-0029", "amend_budget": 4}},
            at=t_rel.isoformat(),
        )
        store.append(
            "task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target},
            {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "capability_ref": "operator@2026-11-28:unblock-t05", "reason": "operator approved continuing"},
            at=(t_rel + timedelta(seconds=1)).isoformat(),
        )
        # Historical replay at t_after (before t_rel) MUST NOT see future operator release (R17).
        with self.assertRaises(sc.ConvergenceError) as hist_err:
            gate.guard_dispatch(store.verified_events(), target=target, now=t_after, dispatch_id="D-b3")
        self.assertEqual(hist_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        t_post = t_rel + timedelta(seconds=10)
        self.assertEqual(gate.amend_budget_state(store.verified_events(), drawing_id="DRW-0029", now=t_post).effective_budget, 4)
        self.assertFalse(gate.amend_budget_state(store.verified_events(), drawing_id="DRW-0029", now=t_post).exhausted)
        plan_ok, dec_ok = gate.evaluate_amend(
            "amend_drawing", events=store.verified_events(), now=t_post,
            drawing_id="DRW-0029", task_id="T05", reason="4th amend now within operator-raised budget",
        )
        self.assertIsNotNone(plan_ok)
        self.assertTrue(dec_ok.allowed)
        self.assertTrue(gate.guard_dispatch(store.verified_events(), target=target, now=t_post, dispatch_id="D-b3").allowed)
        with self.assertRaises(sc.ConvergenceError) as replay_err:
            gate.guard_dispatch(store.verified_events(), target=target, now=t_post, dispatch_id="D-b1")
        self.assertEqual(replay_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # Determinism check (R22).
        d_a = gate.evaluate_task(store.verified_events(), target=target, now=t_post, dispatch_id="D-b3")
        d_b = gate.evaluate_task(store.verified_events(), target=target, now=t_post, dispatch_id="D-b3")
        self.assertEqual(d_a.input_hash, d_b.input_hash)
        self.assertEqual(d_a.to_dict(), d_b.to_dict())

    def test_post_intervention_reset_and_second_nonconvergence_blocks(self) -> None:
        """AC-205/c3: first K trip -> supervisor repair intervention resets count to 0 -> recounting to K again auto-transitions to task.blocked stop and rejects same-round-key / auto-resend bypass."""
        sc = _require_converge(self)
        gate_cls = _require_gate(self, sc)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        codist_home = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(codist_home)}))
        store = ledger_store.Ledger(root)
        target = "DRW-0029/T05"
        ladder = sc.ConvergenceLadder()
        gate = gate_cls(ladder=ladder)

        _write_and_register_drawing(root, store, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")

        # --- Cycle 1: Reach K=2 (first time) -> tripped, wakes supervisor (NOT auto-blocked yet) ---
        for idx in (1, 2):
            _append_dispatch_pair(store, dispatch_id=f"D-c1-{idx}", run_id=f"r-c1-{idx}", target=target, at=NOW + timedelta(minutes=idx))
            _append_review_received(
                store, dispatch_id=f"D-c1-{idx}", review_id=f"code:D-c1-{idx}", verdict="fail",
                counts={"P0": 0, "P1": 1}, findings=[{"id": f"F-c1-{idx}", "severity": "P1"}],
                at=NOW + timedelta(minutes=idx, seconds=20),
            )
        t_trip1 = NOW + timedelta(minutes=3)
        dec_trip1 = gate.evaluate_task(store.verified_events(), target=target, now=t_trip1)
        self.assertFalse(dec_trip1.allowed)
        self.assertTrue(dec_trip1.stop_required)
        self.assertFalse(dec_trip1.auto_blocked)
        self.assertIsNone(dec_trip1.blocked_code)
        self.assertEqual(dec_trip1.error_code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual((dec_trip1.non_convergent_count, dec_trip1.threshold_k, dec_trip1.intervention_count), (2, 2, 0))

        # --- Substantial supervisor repair intervention -> counter resets to 0, intervention_count becomes 1 ---
        t_int = NOW + timedelta(minutes=4)
        plan_rep, dec_rep = gate.evaluate_amend(
            "amend_repair", events=store.verified_events(), now=t_int,
            drawing_id="DRW-0029", task_id="T05", reason="supervisor targeted repair after first K",
        )
        self.assertIsNotNone(plan_rep)
        self.assertTrue(dec_rep.allowed)
        rep_ev = plan_rep.planned_events[0]
        self.assertEqual(rep_ev.event_type, "task.repairing")
        store.append(rep_ev.event_type, SUPERVISOR_ACTOR, rep_ev.obj, rep_ev.payload, at=rep_ev.at)

        snap_reset = ladder.fold(store.verified_events(), now=t_int + timedelta(seconds=5))
        self.assertEqual(snap_reset.tasks[target].non_convergent_count, 0)
        self.assertEqual(snap_reset.tasks[target].intervention_count, 1)
        self.assertFalse(snap_reset.tasks[target].tripped)
        self.assertTrue(gate.guard_dispatch(store.verified_events(), target=target, now=t_int + timedelta(seconds=5), dispatch_id="D-c2-1").allowed)

        # --- Cycle 2: 1st failure (count=1 < K=2) -> allowed; intervening unaccepted convergence keeps count=1; 2nd failure reaches K=2 -> auto task.blocked! ---
        _append_dispatch_pair(store, dispatch_id="D-c2-1", run_id="r-c2-1", target=target, at=NOW + timedelta(minutes=5))
        env_c2_1 = _envelope_bytes(run_id="r-c2-1", terminal_state="max_rounds_reached", duration_s=10.0)
        dec_mid = gate.evaluate_task(store.verified_events(), target=target, now=NOW + timedelta(minutes=6), envelopes=(env_c2_1,))
        self.assertTrue(dec_mid.allowed)
        self.assertEqual((dec_mid.non_convergent_count, dec_mid.intervention_count), (1, 1))

        # Intermediate convergence (ready_to_accept + pass review, NOT task.accepted) must NOT reset count!
        _append_dispatch_pair(store, dispatch_id="D-c2-mid", run_id="r-c2-mid", target=target, at=NOW + timedelta(minutes=7))
        _append_review_received(
            store, dispatch_id="D-c2-mid", review_id="code:D-c2-mid", verdict="pass",
            counts={"P0": 0, "P1": 0}, findings=[], at=NOW + timedelta(minutes=7, seconds=20),
        )
        store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05"}, at=(NOW + timedelta(minutes=7, seconds=30)).isoformat())

        # Second post-intervention non-convergent round (D-c2-2) -> cumulative count reaches K=2 again!
        _append_dispatch_pair(store, dispatch_id="D-c2-2", run_id="r-c2-2", target=target, at=NOW + timedelta(minutes=8))
        _append_review_received(
            store, dispatch_id="D-c2-2", review_id="code:D-c2-2", verdict="fail",
            counts={"P0": 0, "P1": 1}, findings=[{"id": "F-c2-2", "severity": "P1"}],
            at=NOW + timedelta(minutes=8, seconds=20),
        )
        t_trip2 = NOW + timedelta(minutes=9)

        # Domain gate auto-transitions to task.blocked(BLOCK_CONFIRM_REQUIRED); even allow_group_switch cannot bypass!
        dec_trip2 = gate.evaluate_task(
            store.verified_events(), target=target, now=t_trip2, envelopes=(env_c2_1,),
            dispatch_id="D-c2-2", group_signature="grp-pro", allow_group_switch=True,
        )
        self.assertFalse(dec_trip2.allowed)
        self.assertTrue(dec_trip2.stop_required)
        self.assertTrue(dec_trip2.auto_blocked)
        self.assertEqual(dec_trip2.blocked_code, "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(dec_trip2.error_code, "E_AMEND_OUT_OF_SCOPE")
        self.assertEqual((dec_trip2.non_convergent_count, dec_trip2.threshold_k, dec_trip2.intervention_count), (2, 2, 1))
        self.assertEqual(len(dec_trip2.planned_events), 1)
        self.assertEqual(dec_trip2.planned_events[0].event_type, "task.blocked")
        self.assertEqual(dec_trip2.planned_events[0].payload["code"], "BLOCK_CONFIRM_REQUIRED")
        self.assertIsNotNone(dec_trip2.wake_packet)
        self.assertEqual(dec_trip2.wake_packet["blocked_code"], "BLOCK_CONFIRM_REQUIRED")

        # Trying another automated amend (switch_group / amend_repair) on second-K with external envelope also auto-blocks instead of looping forever (F-01).
        plan_loop, dec_loop = gate.evaluate_amend(
            "switch_group", events=store.verified_events(), now=t_trip2,
            drawing_id="DRW-0029", task_id="T05", reason="try looping switch_group", new_group="grp-pro",
            envelopes=(env_c2_1,),
        )
        self.assertIsNone(plan_loop)
        self.assertTrue(dec_loop.auto_blocked)
        self.assertEqual(dec_loop.blocked_code, "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(dec_loop.error_code, "E_AMEND_OUT_OF_SCOPE")
        self.assertEqual((dec_loop.non_convergent_count, dec_loop.threshold_k, dec_loop.intervention_count), (2, 2, 1))
        # Persist D-c2-1 dispatch.ended to ledger before CLI commit test.
        store.append(
            ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-c2-1"},
            {"dispatch_id": "D-c2-1", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "max_rounds_reached", "envelope_path": "run/inbox/r-c2-1.done.json"}, "tier": None, "blocked_code": None, "task_id": "T05"},
            at=(NOW + timedelta(minutes=5, seconds=20)).isoformat(),
        )
        plan_loop2, dec_loop2 = gate.evaluate_amend(
            "switch_group", events=store.verified_events(), now=t_trip2,
            drawing_id="DRW-0029", task_id="T05", reason="try looping switch_group", new_group="grp-pro",
        )
        self.assertIsNone(plan_loop2)
        self.assertTrue(dec_loop2.auto_blocked)
        self.assertEqual(dec_loop2.blocked_code, "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(dec_loop2.error_code, "E_AMEND_OUT_OF_SCOPE")

        # CLI commits task.blocked + ops.jsonl + wake_packet.json.
        lease_env = _bind_lease_env(root, at=t_trip2)
        cli = supervisor.SupervisorDryRunCli(now_fn=lambda: t_trip2)
        cli_blk = cli.enforce_convergence_gate(root, target=target, now=t_trip2, env=lease_env)
        self.assertFalse(cli_blk["ok"])
        self.assertTrue(cli_blk["stop_required"])
        self.assertTrue(cli_blk["auto_blocked"])
        self.assertEqual(cli_blk["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(len(cli_blk["committed_events"]), 1)
        self.assertEqual(cli_blk["committed_events"][0]["type"], "task.blocked")

        # After task.blocked, resending same round key D-c2-2 OR new round key D-c2-3 is hard-rejected (E_AMEND_OUT_OF_SCOPE).
        t_after = t_trip2 + timedelta(seconds=15)
        for did in ("D-c2-2", "D-c2-3"):
            with self.assertRaises(sc.ConvergenceError) as blk_err:
                gate.guard_dispatch(store.verified_events(), target=target, now=t_after, dispatch_id=did)
            self.assertEqual(blk_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # Bare task.unblocked without operator capability_ref CANNOT wipe second-K failure history;
        # forged capability_ref cannot even clear active block; real operator task.unblocked allows NEW round key while still rejecting D-c2-2!
        store.append(
            "task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target},
            {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "capability_ref": "supervisor@fake:bypass", "reason": "forged unblock"},
            at=(t_after + timedelta(seconds=5)).isoformat(),
        )
        with self.assertRaises(sc.ConvergenceError) as forged_err:
            gate.guard_dispatch(store.verified_events(), target=target, now=t_after + timedelta(seconds=6), dispatch_id="D-c2-3")
        self.assertEqual(forged_err.exception.code, "E_AMEND_OUT_OF_SCOPE")

        t_unblock = t_after + timedelta(seconds=20)
        store.append(
            "task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target},
            {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "capability_ref": "operator@2026-11-28:human-unblock", "reason": "human fixed root cause"},
            at=t_unblock.isoformat(),
        )
        self.assertTrue(gate.guard_dispatch(store.verified_events(), target=target, now=t_unblock + timedelta(seconds=5), dispatch_id="D-c3-1").allowed)
        with self.assertRaises(sc.ConvergenceError) as same_key_err:
            gate.guard_dispatch(store.verified_events(), target=target, now=t_unblock + timedelta(seconds=5), dispatch_id="D-c2-2")
        self.assertEqual(same_key_err.exception.code, "E_AMEND_OUT_OF_SCOPE")


class EdgeCases(unittest.TestCase):
    """Hardening regressions: group merging, partial channel judge, scope conflict, REQ-39 K override, R22 order-independence."""

    def test_started_without_runner_does_not_fake_group_switch_and_partial_channel_blocked(self) -> None:
        sc = _require_converge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = ledger_store.Ledger(root)
        target = "DRW-0029/T04"
        _write_and_register_drawing(root, store, at=NOW, activate=True, active_task="T04")

        # D-1 has dispatch.started WITHOUT runner dict (only group_id) — must merge with requested runner, NOT overwrite!
        runner1 = {"channel": "offline", "provider": "deepseek-account", "model": "deepseek-flash", "effort": "high", "group_id": "grp-a", "run_id": "r-m1"}
        store.append(ledger_core.DISPATCH_REQUESTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-1"}, {"dispatch_id": "D-1", "kind": "worker", "target": target, "runner": runner1, "timeout_s": 120, "prompt": {"path": "p1", "sha256": "0" * 64}, "fingerprint": "f1", "task_id": "T04"}, at=(NOW + timedelta(minutes=1)).isoformat())
        store.append(ledger_core.DISPATCH_STARTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-1"}, {"dispatch_id": "D-1", "prompt_sha256": "0" * 64, "group_id": "grp-a"}, at=(NOW + timedelta(minutes=1, seconds=1)).isoformat())
        _append_review_received(store, dispatch_id="D-1", review_id="code:D-1", verdict="fail", counts={"P0": 0, "P1": 1}, findings=[{"id": "F-1", "severity": "P1"}], at=NOW + timedelta(minutes=1, seconds=30))

        # D-2 has same group_id with full runner on started — must NOT falsely trigger switch_group!
        _append_dispatch_pair(store, dispatch_id="D-2", run_id="r-m2", target=target, at=NOW + timedelta(minutes=2), group_id="grp-a")
        _append_review_received(store, dispatch_id="D-2", review_id="code:D-2", verdict="fail", counts={"P0": 0, "P1": 1}, findings=[{"id": "F-2", "severity": "P1"}], at=NOW + timedelta(minutes=2, seconds=30))

        ladder = sc.ConvergenceLadder()
        snap = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=3))
        st = snap.tasks[target]
        self.assertEqual(st.non_convergent_count, 2)
        self.assertTrue(st.tripped)

        # Partial select_channel with same channel="offline" must NOT bypass tripped guard.
        ctx = supervisor_judge.JudgeContext(tick=1, at=snap.at, stage="dispatch", active_drawing="DRW-0029", current_task=target, task_state="active", head_seq=snap.head_seq)
        partial_same = supervisor_judge.FakeJudge(script=(supervisor_judge.JudgeAction(kind="select_channel", target=target, reason="same channel", payload={"channel": "offline"}),))
        with self.assertRaises(sc.ConvergenceError) as err_same:
            ladder.evaluate_judge_action(partial_same, ctx, snapshot=snap)
        self.assertEqual(err_same.exception.code, "E_SUPERVISOR_WAKE_INVALID")

        # Cross-task Judge target (T05) while T04 is tripped must be rejected.
        wrong_target = supervisor_judge.FakeJudge(script=(supervisor_judge.JudgeAction(kind="insert_repair", target="DRW-0029/T05", reason="wrong task", payload={"drawing_id": "DRW-0029", "task_id": "T05"}),))
        with self.assertRaises(sc.ConvergenceError) as err_scope:
            ladder.evaluate_judge_action(wrong_target, ctx, snapshot=snap)
        self.assertEqual(err_scope.exception.code, "E_FIELD_OUT_OF_RANGE")

        # switch_group with same group rejected; different group allowed.
        with self.assertRaises(sc.ConvergenceError) as err_sg:
            ladder.plan_amend_action("switch_group", events=store.verified_events(), now=NOW + timedelta(minutes=3), drawing_id="DRW-0029", task_id="T04", reason="retry same", new_group="grp-a")
        self.assertEqual(err_sg.exception.code, "E_SUPERVISOR_WAKE_INVALID")
        sg_ok = ladder.plan_amend_action("switch_group", events=store.verified_events(), now=NOW + timedelta(minutes=3), drawing_id="DRW-0029", task_id="T04", reason="upgrade model", new_group="grp-pro")
        self.assertTrue(sg_ok.resets_counter)
        self.assertEqual(sg_ok.metadata["new_group"], "grp-pro")

    def test_req39_k_override_and_envelope_order_independent_hash(self) -> None:
        sc = _require_converge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = ledger_store.Ledger(root)
        target = "DRW-0029/T04"
        _write_and_register_drawing(root, store, at=NOW, activate=True, active_task="T04")
        # Operator override raises K from 2 to 3; invalid non-operator override ignored.
        store.append("operator.override", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"capability_ref": "operator@2026-11-28:raise-k", "reason": "allow 3 rounds", "scope": {"drawing_id": "DRW-0029", "task_id": "T04", "repair_rounds": 3}}, at=(NOW + timedelta(seconds=10)).isoformat())
        store.append("operator.override", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"capability_ref": "supervisor@fake:not-operator", "reason": "bogus", "scope": {"drawing_id": "DRW-0029", "task_id": "T04", "repair_rounds": 99}}, at=(NOW + timedelta(seconds=11)).isoformat())

        _append_dispatch_pair(store, dispatch_id="D-1", run_id="r-o1", target=target, at=NOW + timedelta(minutes=1))
        _append_dispatch_pair(store, dispatch_id="D-2", run_id="r-o2", target=target, at=NOW + timedelta(minutes=2))
        e1 = _envelope_bytes(run_id="r-o1", terminal_state="max_rounds_reached", duration_s=5.0)
        e2 = _envelope_bytes(run_id="r-o2", terminal_state="failed", duration_s=5.0)
        ladder = sc.ConvergenceLadder()
        s_ab = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=3), envelopes=(e1, e2))
        s_ba = ladder.fold(store.verified_events(), now=NOW + timedelta(minutes=3), envelopes=(e2, e1))
        self.assertEqual(s_ab.input_hash, s_ba.input_hash)
        self.assertEqual(s_ab.tasks[target].threshold_k, 3)
        self.assertEqual(s_ab.tasks[target].non_convergent_count, 2)
        self.assertFalse(s_ab.tasks[target].tripped)

        # Cover remaining amend actions in closed set.
        for act in ("amend_repair", "amend_drawing", "adjust_milestone", "adjust_arch", "escalate_human"):
            plan = ladder.plan_amend_action(act, events=store.verified_events(), now=NOW + timedelta(minutes=3), drawing_id="DRW-0029", task_id="T04", reason=f"test {act}")
            self.assertEqual(plan.action, act)

    def test_review_round1_regressions_f01_through_f08(self) -> None:
        """Regressions for Round 1 findings F-01..F-08 (biz, R15, R17, R22, OverflowError)."""
        sc = _require_converge(self)
        ladder = sc.ConvergenceLadder()
        t_main = "DRW-0029/T04"
        t_sib = "DRW-0029/T05"

        # F-01: bare operator.override{action: "switch_group"} without actual group change MUST NOT reset tripped task.
        r1 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s1 = ledger_store.Ledger(r1)
        _write_and_register_drawing(r1, s1, at=NOW, activate=True, active_task="T04")
        for idx in (1, 2):
            _append_dispatch_pair(s1, dispatch_id=f"D-f1-{idx}", run_id=f"r-f1-{idx}", target=t_main, at=NOW + timedelta(minutes=idx))
            _append_review_received(s1, dispatch_id=f"D-f1-{idx}", review_id=f"code:D-f1-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=20))
        s1.append("operator.override", SUPERVISOR_ACTOR, {"kind": "task", "id": t_main}, {"capability_ref": "operator@2026-11-28:sg-only", "reason": "declared switch without new group", "scope": {"drawing_id": "DRW-0029", "task_id": "T04", "action": "switch_group"}}, at=(NOW + timedelta(minutes=3)).isoformat())
        snap_f1 = ladder.fold(s1.verified_events(), now=NOW + timedelta(minutes=3, seconds=10))
        self.assertTrue(snap_f1.tasks[t_main].tripped)
        self.assertEqual(snap_f1.tasks[t_main].non_convergent_count, 2)
        self.assertFalse(ladder.check_resend(snap_f1, task_key=t_main).allowed)
        self.assertEqual(ladder.check_resend(snap_f1, task_key=t_main).error_code, "E_SUPERVISOR_WAKE_INVALID")

        # F-02, F-03, F-04: repair drawing targets ONLY preempted active task T04 (never untouched sibling T05),
        # late dispatch.ended with bare task_id="T04" after repair drawing activation maps back to DRW-0029/T04,
        # and plan_amend_action("repair_drawing") rejects non-active target drawing_id.
        r2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s2 = ledger_store.Ledger(r2)
        _write_and_register_drawing(r2, s2, at=NOW, drawing_id="DRW-0029", task_ids=("T04", "T05"), activate=True, active_task="T05")
        _write_and_register_drawing(r2, s2, at=NOW + timedelta(seconds=5), drawing_id="DRW-0030", task_ids=("T01",))
        rep_pin = _write_and_register_drawing(r2, s2, at=NOW + timedelta(seconds=10), drawing_id="DRW-0099", task_ids=("T01",), kind="repair")
        # T05 fails once (count = 1).
        _append_dispatch_pair(s2, dispatch_id="D-t5", run_id="r-t5", target=t_sib, at=NOW + timedelta(minutes=1))
        _append_review_received(s2, dispatch_id="D-t5", review_id="code:D-t5", verdict="fail", counts={"P1": 1}, findings=[{"id": "F-t5", "severity": "P1"}], at=NOW + timedelta(minutes=1, seconds=20))
        # T04 becomes active on DRW-0029 and gets D-t4-1 (plus a late ended after DRW-0099 activates).
        s2.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": t_main}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(NOW + timedelta(minutes=2)).isoformat())
        _append_dispatch_pair(s2, dispatch_id="D-t4-1", run_id="r-t4-1", target=t_main, at=NOW + timedelta(minutes=2, seconds=5))
        # F-04: planning repair_drawing against non-active DRW-0030 must be rejected.
        with self.assertRaises(sc.ConvergenceError) as err_f4:
            ladder.plan_amend_action("repair_drawing", events=s2.verified_events(), now=NOW + timedelta(minutes=2, seconds=10), drawing_id="DRW-0030", task_id="T01", reason="wrong active", repair_pin=rep_pin)
        self.assertEqual(err_f4.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(err_f4.exception.kind, "conflict")
        # Activate DRW-0099 preempting DRW-0029/T04; then late ended for D-t4-1 arrives with bare task_id="T04" (F-03!).
        s2.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0099", "rev": 1}, {"drawing": {"id": "DRW-0099", "rev": 1}}, at=(NOW + timedelta(minutes=2, seconds=15)).isoformat())
        s2.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-t4-1"}, {"dispatch_id": "D-t4-1", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "max_rounds_reached"}, "tier": None, "blocked_code": None, "task_id": "T04"}, at=(NOW + timedelta(minutes=2, seconds=20)).isoformat())
        mid_f3 = ladder.fold(s2.verified_events(), now=NOW + timedelta(minutes=2, seconds=25))
        self.assertEqual(mid_f3.tasks[t_main].non_convergent_count, 1)
        self.assertEqual(mid_f3.tasks[t_sib].non_convergent_count, 1)
        # Close DRW-0099 -> resets ONLY T04, preserving T05's failure (F-02!).
        s2.append("drawing.closed", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0099", "rev": 1}, {"drawing_id": "DRW-0099", "revision": 1, "drawing_hash": rep_pin.drawing_hash, "reason": "repaired T04", "capability_ref": "operator@2026-11-28:close", "scope": [], "handover": []}, at=(NOW + timedelta(minutes=3)).isoformat())
        after_f2 = ladder.fold(s2.verified_events(), now=NOW + timedelta(minutes=3, seconds=5))
        self.assertEqual(after_f2.tasks[t_main].non_convergent_count, 0)
        self.assertEqual(after_f2.tasks[t_main].last_reset_kind, "repair_drawing")
        self.assertEqual(after_f2.tasks[t_sib].non_convergent_count, 1, "closing repair drawing for T04 must NOT reset untouched sibling T05")
        self.assertEqual(after_f2.tasks[t_sib].failed_round_keys, ("D-t5",))

        # F-05 (R15): real dispatch.Runner.as_payload() changing ONLY vendor triggers switch_group reset.
        r5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s5 = ledger_store.Ledger(r5)
        _write_and_register_drawing(r5, s5, at=NOW, activate=True, active_task="T04")
        _append_dispatch_pair(s5, dispatch_id="D-v1", run_id="r-v1", target=t_main, at=NOW + timedelta(minutes=1), channel="dsh", provider="vendor-a", model="m1", effort="high", group_id="grp-same")
        _append_review_received(s5, dispatch_id="D-v1", review_id="code:D-v1", verdict="fail", counts={"P1": 1}, findings=[{"id": "F-v1", "severity": "P1"}], at=NOW + timedelta(minutes=1, seconds=20))
        _append_dispatch_pair(s5, dispatch_id="D-v2", run_id="r-v2", target=t_main, at=NOW + timedelta(minutes=2), channel="dsh", provider="vendor-b", model="m1", effort="high", group_id="grp-same")
        _append_review_received(s5, dispatch_id="D-v2", review_id="code:D-v2", verdict="fail", counts={"P1": 1}, findings=[{"id": "F-v2", "severity": "P1"}], at=NOW + timedelta(minutes=2, seconds=20))
        snap_f5 = ladder.fold(s5.verified_events(), now=NOW + timedelta(minutes=3))
        self.assertNotEqual(snap_f5.tasks[t_main].rounds[0].group_signature, snap_f5.tasks[t_main].rounds[1].group_signature)
        self.assertEqual(snap_f5.tasks[t_main].non_convergent_count, 1)
        self.assertEqual(snap_f5.tasks[t_main].last_reset_kind, "switch_group")

        # F-06 (R17): future envelope (ended_at > now) must NOT change historical input_hash.
        # F-07 (R22): conflicting duplicate envelopes for same run_id rejected; exact duplicates deduped.
        # F-08: finite overflow duration_s=1e20 raises ConvergenceError(E_TYPE_MISMATCH), never raw OverflowError.
        r6 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s6 = ledger_store.Ledger(r6)
        _write_and_register_drawing(r6, s6, at=NOW, activate=True, active_task="T04")
        t_start = NOW + timedelta(minutes=1)
        _append_dispatch_pair(s6, dispatch_id="D-t", run_id="r-t", target=t_main, at=t_start)
        ev_future = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=10.0)
        snap_empty = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=5), envelopes=())
        snap_with_future = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=5), envelopes=(ev_future,))
        self.assertEqual(snap_empty.input_hash, snap_with_future.input_hash)
        self.assertEqual(snap_with_future.tasks[t_main].non_convergent_count, 0)

        ev_dup_a = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=10.0, suggested_action="inspect")
        ev_dup_b = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=10.0, suggested_action="repair")
        with self.assertRaises(sc.ConvergenceError) as err_f7:
            ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=20), envelopes=(ev_dup_a, ev_dup_b))
        self.assertEqual(err_f7.exception.code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual(err_f7.exception.kind, "conflict")
        snap_dedup = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=20), envelopes=(ev_dup_a, ev_dup_a))
        snap_single = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=20), envelopes=(ev_dup_a,))
        self.assertEqual(snap_dedup.input_hash, snap_single.input_hash)

        ev_overflow = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=1e20)
        with self.assertRaises(sc.ConvergenceError) as err_f8:
            ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=20), envelopes=(ev_overflow,))
        self.assertEqual(err_f8.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual(err_f8.exception.kind, "input_error")
        self.assertEqual(err_f8.exception.path, "/envelopes/0/duration_s")

        # F-10 (R17): future conflicting duplicate envelope (duration_s=10 > elapsed=5) must NOT break historical replay of visible envelope (duration_s=2 <= elapsed=5).
        ev_vis = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=2.0)
        ev_fut_dup = _envelope_bytes(run_id="r-t", terminal_state="max_rounds_reached", duration_s=10.0)
        snap_vis_only = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=5), envelopes=(ev_vis,))
        snap_vis_plus_fut = ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=5), envelopes=(ev_vis, ev_fut_dup))
        self.assertEqual(snap_vis_only.input_hash, snap_vis_plus_fut.input_hash)
        self.assertEqual(snap_vis_plus_fut.tasks[t_main].non_convergent_count, 1)
        # Once both are visible at t_start+20s, conflicting duplicates are rejected.
        with self.assertRaises(sc.ConvergenceError) as err_f10:
            ladder.fold(s6.verified_events(), now=t_start + timedelta(seconds=20), envelopes=(ev_vis, ev_fut_dup))
        self.assertEqual(err_f10.exception.code, "E_SUPERVISOR_WAKE_INVALID")
        self.assertEqual(err_f10.exception.kind, "conflict")

    def test_review_round2_regressions_f02_and_f09(self) -> None:
        """Regressions for Round 2 findings F-02 (mismatched repair target task rejected) & F-09 (ledger_view active task parity when sibling is blocked)."""
        sc = _require_converge(self)
        ladder = sc.ConvergenceLadder()
        t4, t5 = "DRW-0029/T04", "DRW-0029/T05"

        # F-02: when T04 and T05 both have failures and T05 is the active task, planning repair_drawing for T04 MUST be rejected.
        r_f2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_f2 = ledger_store.Ledger(r_f2)
        _write_and_register_drawing(r_f2, s_f2, at=NOW, drawing_id="DRW-0029", task_ids=("T04", "T05"), activate=True, active_task="T04")
        rep_pin = _write_and_register_drawing(r_f2, s_f2, at=NOW + timedelta(seconds=5), drawing_id="DRW-0099", task_ids=("T01",), kind="repair")
        _append_dispatch_pair(s_f2, dispatch_id="D-a4", run_id="r-a4", target=t4, at=NOW + timedelta(minutes=1))
        _append_review_received(s_f2, dispatch_id="D-a4", review_id="code:D-a4", verdict="fail", counts={"P1": 1}, findings=[{"id": "F-4", "severity": "P1"}], at=NOW + timedelta(minutes=1, seconds=10))
        s_f2.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": t5}, {"drawing_id": "DRW-0029", "task_id": "T05"}, at=(NOW + timedelta(minutes=2)).isoformat())
        _append_dispatch_pair(s_f2, dispatch_id="D-a5", run_id="r-a5", target=t5, at=NOW + timedelta(minutes=2, seconds=5))
        _append_review_received(s_f2, dispatch_id="D-a5", review_id="code:D-a5", verdict="fail", counts={"P1": 1}, findings=[{"id": "F-5", "severity": "P1"}], at=NOW + timedelta(minutes=2, seconds=15))
        with self.assertRaises(sc.ConvergenceError) as err_f2:
            ladder.plan_amend_action("repair_drawing", events=s_f2.verified_events(), now=NOW + timedelta(minutes=3), drawing_id="DRW-0029", task_id="T04", reason="mismatched target", repair_pin=rep_pin)
        self.assertEqual(err_f2.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(err_f2.exception.kind, "conflict")
        self.assertEqual(err_f2.exception.path, "/amend/task_id")

        # F-09 (R3 parity with ledger_view): active T04 hits K=2; pending sibling T05 gets task.blocked;
        # ledger_view still selects T04, plan_amend_action accepts T04, and closing DRW-0099 with scope=[] resets T04!
        r_f9 = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(r_f9 / "home")}))
        s_f9 = ledger_store.Ledger(r_f9)
        _write_and_register_drawing(r_f9, s_f9, at=NOW, drawing_id="DRW-0029", task_ids=("T04", "T05"), activate=True, active_task="T04")
        rep9 = _write_and_register_drawing(r_f9, s_f9, at=NOW + timedelta(seconds=5), drawing_id="DRW-0099", task_ids=("T01",), kind="repair")
        for idx in (1, 2):
            _append_dispatch_pair(s_f9, dispatch_id=f"D-b{idx}", run_id=f"r-b{idx}", target=t4, at=NOW + timedelta(minutes=idx))
            _append_review_received(s_f9, dispatch_id=f"D-b{idx}", review_id=f"code:D-b{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-b{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=15))
        # Block pending sibling T05 -> must NOT overwrite selected active task T04!
        s_f9.append("task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": t5}, {"drawing_id": "DRW-0029", "task_id": "T05", "code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "confirm T05", "default_if_ignored": "wait", "reason": "sibling blocked"}, at=(NOW + timedelta(minutes=3)).isoformat())
        l1 = json.loads(ledger_view.build_tier(r_f9, 1, now=NOW + timedelta(minutes=3, seconds=5)))
        self.assertEqual(l1["current_task"]["id"], "T04")
        plan9 = ladder.plan_amend_action("repair_drawing", events=s_f9.verified_events(), now=NOW + timedelta(minutes=3, seconds=5), drawing_id="DRW-0029", task_id="T04", reason="repair active T04", repair_pin=rep9)
        ev9 = plan9.planned_events[0]
        s_f9.append(ev9.event_type, SUPERVISOR_ACTOR, ev9.obj, ev9.payload, at=ev9.at)
        s_f9.append("drawing.closed", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0099", "rev": 1}, {"drawing_id": "DRW-0099", "revision": 1, "drawing_hash": rep9.drawing_hash, "reason": "done", "capability_ref": "operator@2026-11-28:close", "scope": [], "handover": []}, at=(NOW + timedelta(minutes=4)).isoformat())
        snap9 = ladder.fold(s_f9.verified_events(), now=NOW + timedelta(minutes=4, seconds=5))
        self.assertEqual(snap9.tasks[t4].non_convergent_count, 0)
        self.assertEqual(snap9.tasks[t4].last_reset_kind, "repair_drawing")
        self.assertFalse(snap9.tasks[t4].tripped)

    def test_t04_p2_fixes_f10_f11_and_prework_budget(self) -> None:
        """T05 hardening: F-10 future conflicting dispatch_id envelope ignored before ended_at, F-11 pre-activation rev parity with ledger_view, and pre-work revisions do not consume REQ-39 amend budget."""
        sc = _require_converge(self)
        ladder = sc.ConvergenceLadder()
        gate = sc.ConvergenceAuthorityGate(ladder=ladder)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = ledger_store.Ledger(root)

        # F-11: unactivated drawing with bare task.activated before first drawing.activated matches ledger_view (no active task yet).
        _write_and_register_drawing(root, store, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=False)
        store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T04"}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(NOW + timedelta(seconds=2)).isoformat())
        self.assertIsNone(sc._active_selected_task(store.verified_events(), "DRW-0029", 1))
        l1_pre = json.loads(ledger_view.build_tier(root, 1, now=NOW + timedelta(seconds=5)))
        self.assertIsNone(l1_pre.get("current_task"))

        # Pre-work revisions (rev2, rev3 before any drawing.activated/task start on another drawing DRW-0031) do NOT consume REQ-39 amend budget.
        for rev in (1, 2, 3, 4):
            _write_and_register_drawing(root, store, at=NOW + timedelta(seconds=10 + rev), drawing_id="DRW-0031", revision=rev, task_ids=("T01",), activate=False)
        pre_budget = gate.amend_budget_state(store.verified_events(), drawing_id="DRW-0031", now=NOW + timedelta(seconds=20))
        self.assertEqual(pre_budget.used_amends, 0)
        self.assertFalse(pre_budget.exhausted)

        # F-10: future envelope (ended_at > now) with disagreeing dispatch_id is invisible at earlier now, and rejected once visible.
        t_act = NOW + timedelta(minutes=1)
        store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 1}, {"drawing": {"id": "DRW-0029", "rev": 1}}, at=t_act.isoformat())
        store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T05"}, {"drawing_id": "DRW-0029", "task_id": "T05"}, at=(t_act + timedelta(seconds=1)).isoformat())
        _append_dispatch_pair(store, dispatch_id="D-f10", run_id="r-f10", target="DRW-0029/T05", at=t_act + timedelta(seconds=5))
        future_mismatch = _envelope_bytes(run_id="r-f10", dispatch_id="D-other", terminal_state="max_rounds_reached", duration_s=30.0)
        snap_before = ladder.fold(store.verified_events(), now=t_act + timedelta(seconds=10), envelopes=(future_mismatch,))
        self.assertEqual(snap_before.tasks["DRW-0029/T05"].non_convergent_count, 0)
        with self.assertRaises(sc.ConvergenceError) as err_after:
            ladder.fold(store.verified_events(), now=t_act + timedelta(seconds=45), envelopes=(future_mismatch,))
        self.assertEqual(err_after.exception.code, "E_SUPERVISOR_WAKE_INVALID")

    def test_t05_review_round1_regressions_f01_through_f09(self) -> None:
        """Regressions for T05 Round 1 findings F-01..F-09 (CLI run/adhoc guard, spoofed override, unblocked cap, wake preservation, lock revalidation, judge intervention, amend input_hash)."""
        sc = _require_converge(self)
        gate_cls = _require_gate(self, sc)
        gate = gate_cls()
        target = "DRW-0029/T05"

        def _seed_agents(home: Path) -> None:
            grp = [{"channel": "fake", "provider": "p1", "model": "m1", "effort": "high", "project": "current", "timeout_s": 120, "priority": 1}]
            home.mkdir(parents=True, exist_ok=True)
            (home / "agents.json").write_text(json.dumps({"defaults": grp, "worker": {"code": grp}}, ensure_ascii=False), encoding="utf-8")

        def _seed_first_k(root: Path, store: ledger_store.Ledger) -> datetime:
            _write_and_register_drawing(root, store, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
            for idx in (1, 2):
                _append_dispatch_pair(store, dispatch_id=f"D-k1-{idx}", run_id=f"r-k1-{idx}", target=target, at=NOW + timedelta(minutes=idx), group_id="grp-a")
                store.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-k1-{idx}"}, {"dispatch_id": f"D-k1-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(NOW + timedelta(minutes=idx, seconds=10)).isoformat())
                _append_review_received(store, dispatch_id=f"D-k1-{idx}", review_id=f"code:D-k1-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-k1-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=15))
            return NOW + timedelta(minutes=3)

        def _seed_second_k(root: Path, store: ledger_store.Ledger) -> datetime:
            t1 = _seed_first_k(root, store)
            store.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "repair intervention"}, at=t1.isoformat())
            for idx in (1, 2):
                _append_dispatch_pair(store, dispatch_id=f"D-k2-{idx}", run_id=f"r-k2-{idx}", target=target, at=t1 + timedelta(minutes=idx), group_id="grp-a")
                store.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-k2-{idx}"}, {"dispatch_id": f"D-k2-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(t1 + timedelta(minutes=idx, seconds=10)).isoformat())
                _append_review_received(store, dispatch_id=f"D-k2-{idx}", review_id=f"code:D-k2-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-k2-{idx}", "severity": "P1"}], at=t1 + timedelta(minutes=idx, seconds=15))
            return t1 + timedelta(minutes=3)

        # F-01: real `supervisor run --max-ticks 1` stops and publishes non_convergence wake on first-time K=2 without calling wake.tick or blocking task.
        r1 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h1 = Path(self.enterContext(TemporaryDirectory())).resolve()
        _seed_agents(h1)
        s1 = ledger_store.Ledger(r1)
        t1 = _seed_first_k(r1, s1)
        with patch.dict(os.environ, {"CODIST_HOME": str(h1)}):
            env1 = _bind_lease_env(r1, at=t1, session_id="sup-f01")
            with patch.dict(os.environ, env1), patch.object(clock, "utc_now", return_value=t1), patch.object(supervisor_wake.WakeService, "tick", side_effect=AssertionError("wake.tick must not run on first-K trip")):
                out1, err1 = io.StringIO(), io.StringIO()
                with redirect_stdout(out1), redirect_stderr(err1):
                    rc1 = supervisor.main(["run", "--max-ticks", "1", "--root", str(r1), "--json"])
            self.assertEqual(rc1, 0, err1.getvalue())
            wake1 = json.loads((r1 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))
            self.assertEqual(wake1["trigger"], "non_convergence")
            self.assertTrue(wake1["resend_forbidden"])
            self.assertFalse(any(e["type"] == "task.blocked" for e in s1.verified_events()))

        # F-02: real `supervisor run --max-ticks 1` when adhoc resume_pending=True (resume_once -> _run_wake) still invokes _converge_guard and auto-blocks second-K without calling wake.tick.
        r2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        _seed_agents(h2)
        s2 = ledger_store.Ledger(r2)
        t2 = _seed_second_k(r2, s2)
        adhoc_dir = r2 / supervisor_adhoc.ADHOC_STATE_PATH.parent
        adhoc_dir.mkdir(parents=True, exist_ok=True)
        adhoc_doc = supervisor_adhoc.AdhocState(status="idle", resume_pending=True, resume_base_seq=int(s2.verified_events()[-1]["seq"]), updated_at=t2.isoformat()).document()
        (r2 / supervisor_adhoc.ADHOC_STATE_PATH).write_text(json.dumps(adhoc_doc, sort_keys=True) + "\n", encoding="utf-8")
        with patch.dict(os.environ, {"CODIST_HOME": str(h2)}):
            env2 = _bind_lease_env(r2, at=t2, session_id="sup-f02")
            with patch.dict(os.environ, env2), patch.object(clock, "utc_now", return_value=t2), patch.object(supervisor_wake.WakeService, "tick", side_effect=AssertionError("wake.tick must not run via adhoc resume_once on second-K")):
                out2, err2 = io.StringIO(), io.StringIO()
                with redirect_stdout(out2), redirect_stderr(err2):
                    rc2 = supervisor.main(["run", "--max-ticks", "1", "--root", str(r2), "--json"])
            self.assertEqual(rc2, 0, err2.getvalue())
            blocked2 = [e for e in s2.verified_events() if e["type"] == "task.blocked"]
            self.assertEqual(len(blocked2), 1)
            self.assertEqual(blocked2[0]["payload"]["code"], "BLOCK_CONFIRM_REQUIRED")
            wake2 = json.loads((r2 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))
            self.assertEqual(wake2["blocked_code"], "BLOCK_CONFIRM_REQUIRED")

        # F-03 & F-07: real `record_adjudication` rejects spoofed non-operator `operator.override` amend_budget raise even with evidence=(), commits capability.denied + task.blocked, writes wake_packet.json, and replays via verify_journal_entry.
        r3 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h3 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s3 = ledger_store.Ledger(r3)
        def _mk_drw_block(drawing_id: str, revision: int, task_ids: tuple[str, ...]) -> dict[str, Any]:
            return {"schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": revision, "milestone": "M9", "prd": {"id": "PRD-0001", "rev": 40, "hash": "c" * 64}, "tasks": [{"task_id": tid, "title": tid, "kind": "build", "depends_on": []} for tid in task_ids]}

        base_rev4 = _mk_drw_block("DRW-0029", 4, ("T04", "T05"))
        cand_rev5 = _mk_drw_block("DRW-0029", 5, ("T04", "T05", "T06"))
        _write_and_register_drawing(r3, s3, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        _append_dispatch_pair(s3, dispatch_id="D-w3", run_id="r-w3", target=target, at=NOW + timedelta(seconds=10))
        for rev in (2, 3, 4):
            _write_and_register_drawing(r3, s3, at=NOW + timedelta(seconds=20 + rev), drawing_id="DRW-0029", revision=rev, task_ids=("T04", "T05"), reason="repair")
        s3.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": "G-f03", "capability_ref": "operator@2026-11-28:repair-rev5", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev5", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 5}}, at=(NOW + timedelta(seconds=30)).isoformat())
        s3.append("operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"capability_ref": "supervisor@fake:raise-budget", "reason": "spoofed override", "scope": {"drawing_id": "DRW-0029", "amend_budget": 9}}, at=(NOW + timedelta(seconds=31)).isoformat())
        t3 = NOW + timedelta(minutes=1)
        req_f03 = supervisor_authority.AuthorityRequest(action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor", target=target, reason="4th repair amend relying on spoofed override", task_id="T05", drawing_id="DRW-0029", authorization="operator@2026-11-28:repair-rev5", edit_paths=("drawings/DRW-0029.md",), base_drawing=base_rev4, candidate_drawing=cand_rev5)
        with patch.dict(os.environ, {"CODIST_HOME": str(h3)}):
            env3 = _bind_lease_env(r3, at=t3, session_id="sup-f03")
            cli3 = supervisor.SupervisorDryRunCli(now_fn=lambda: t3)
            res3 = cli3.record_adjudication(r3, req_f03, now=t3, evidence=(), idempotency_key="idem-f03-spoof", env=env3)
            self.assertFalse(res3["ok"])
            self.assertEqual(res3["error_code"], "E_SCOPE_FROZEN")
            self.assertEqual(res3["blocked_code"], "BLOCK_AMEND_BUDGET")
            self.assertEqual([e["type"] for e in res3["committed_events"]], ["capability.denied", "task.blocked"])
            wake3 = json.loads((r3 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))
            self.assertEqual(wake3["trigger"], "BLOCK_AMEND_BUDGET")
            rep3 = cli3.record_adjudication(r3, req_f03, now=t3, evidence=(), idempotency_key="idem-f03-spoof", env=env3)
            self.assertTrue(rep3["replayed"])
            self.assertEqual(rep3["blocked_code"], "BLOCK_AMEND_BUDGET")

        # F-04: `task.unblocked` WITHOUT valid operator capability_ref MUST NOT clear BLOCK_AMEND_BUDGET; legal operator `task.unblocked` clears active block while keeping old blocked round key forbidden.
        s3.append("task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "reason": "missing capability_ref"}, at=(t3 + timedelta(seconds=5)).isoformat())
        blk_still, bkeys_still = gate.block_state(s3.verified_events(), task_key=target, now=t3 + timedelta(seconds=10))
        self.assertIsNotNone(blk_still)
        self.assertEqual(blk_still.blocked_code, "BLOCK_AMEND_BUDGET")
        with self.assertRaises(sc.ConvergenceError) as err_f04:
            gate.guard_dispatch(s3.verified_events(), target=target, now=t3 + timedelta(seconds=10), dispatch_id="D-fresh-after-bad-unblock")
        self.assertEqual(err_f04.exception.code, "E_AMEND_OUT_OF_SCOPE")
        s3.append("task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "capability_ref": "operator@2026-11-28:legal-unblock", "reason": "operator cleared block"}, at=(t3 + timedelta(seconds=15)).isoformat())
        self.assertTrue(gate.evaluate_task(s3.verified_events(), target=target, now=t3 + timedelta(seconds=20), dispatch_id="D-fresh-after-legal").allowed)
        with self.assertRaises(sc.ConvergenceError) as err_old_key:
            gate.guard_dispatch(s3.verified_events(), target=target, now=t3 + timedelta(seconds=20), dispatch_id="D-w3")
        self.assertEqual(err_old_key.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # F-05 & F-03: occupied wake_packet.json is preserved untouched; enforce_convergence_gate saves the original
        # auto-block wake pending and raises retryable conflict BudgetError, then delivers the exact original wake
        # packet (with full evidence) once the slot is cleared without duplicating task.blocked!
        r5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s5 = ledger_store.Ledger(r5)
        t5 = _seed_second_k(r5, s5)
        wake5_path = r5 / supervisor_wake.WAKE_PATH
        wake5_path.parent.mkdir(parents=True, exist_ok=True)
        existing_bytes = json.dumps({"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-0029/T04", "reason": "keep me"}, sort_keys=True).encode("utf-8") + b"\n"
        wake5_path.write_bytes(existing_bytes)
        expected_orig_wake = gate.evaluate_task(s5.verified_events(), target=target, now=t5).wake_packet
        self.assertIsNotNone(expected_orig_wake)
        with patch.dict(os.environ, {"CODIST_HOME": str(h5)}):
            env5 = _bind_lease_env(r5, at=t5, session_id="sup-f05")
            cli5 = supervisor.SupervisorDryRunCli(now_fn=lambda: t5)
            with self.assertRaises(supervisor_budget.BudgetError) as err5:
                cli5.enforce_convergence_gate(r5, target=target, now=t5, env=env5, commit_block=True)
            self.assertEqual(err5.exception.kind, "conflict")
            self.assertEqual(err5.exception.path, supervisor_budget._WAKE_LOGICAL)
            self.assertEqual(wake5_path.read_bytes(), existing_bytes)
            self.assertEqual(sum(1 for e in s5.verified_events() if e["type"] == "task.blocked"), 1)
            self.assertEqual(supervisor._pending_wake(r5, target), expected_orig_wake)
            # Clear occupying wake and retry -> delivers exact original auto-block wake packet and clears pending!
            wake5_path.unlink()
            res5_retry = cli5.enforce_convergence_gate(r5, target=target, now=t5 + timedelta(seconds=5), env=env5, commit_block=True)
            self.assertEqual(res5_retry["committed_events"], [])
            self.assertEqual(res5_retry["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
            self.assertEqual(json.loads(wake5_path.read_text(encoding="utf-8")), expected_orig_wake)
            self.assertIsNone(supervisor._pending_wake(r5, target))
            self.assertEqual(sum(1 for e in s5.verified_events() if e["type"] == "task.blocked"), 1)

        # F-06: `_converge_guard` re-validates active task inside `store.locked()`; if active task switched before lock acquisition, old task is NOT blocked.
        r6 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h6 = Path(self.enterContext(TemporaryDirectory())).resolve()
        _seed_agents(h6)
        s6 = ledger_store.Ledger(r6)
        t6 = _seed_second_k(r6, s6)
        orig_locked = ledger_store.Ledger.locked
        switched = {"done": False}
        def _race_locked(self_store: ledger_store.Ledger):  # type: ignore[no-untyped-def]
            if not switched["done"] and self_store.dir == r6 / "ledger":
                switched["done"] = True
                s6.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T04"}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(t6 - timedelta(seconds=1)).isoformat())
            return orig_locked(self_store)
        with patch.dict(os.environ, {"CODIST_HOME": str(h6)}):
            env6 = _bind_lease_env(r6, at=t6, session_id="sup-f06")
            with patch.dict(os.environ, env6), patch.object(clock, "utc_now", return_value=t6), patch.object(ledger_store.Ledger, "locked", _race_locked), patch.object(supervisor_wake.WakeService, "tick", return_value=None):
                out6, err6 = io.StringIO(), io.StringIO()
                with redirect_stdout(out6), redirect_stderr(err6):
                    rc6 = supervisor.main(["run", "--max-ticks", "1", "--root", str(r6), "--json"])
            self.assertEqual(rc6, 0, err6.getvalue())
            self.assertTrue(switched["done"])
            self.assertFalse(any(e["type"] == "task.blocked" for e in s6.verified_events()), "T05 must not be blocked after active task switched to T04 before lock acquisition")

        # F-08: `evaluate_judge_action` allows structured non-select_channel intervention (`insert_repair`) on first-K trip, but hard-rejects with E_AMEND_OUT_OF_SCOPE on second-K or active BLOCK_*.
        ctx_t5 = supervisor_judge.JudgeContext(tick=1, at=t1.isoformat(), stage="dispatch", active_drawing="DRW-0029", current_task=target, task_state="active", head_seq=s1.verified_events()[-1]["seq"])
        repair_judge = supervisor_judge.FakeJudge(script=(supervisor_judge.JudgeAction(kind="insert_repair", target=target, reason="insert repair drawing on first K", payload={"drawing_id": "DRW-0029", "task_id": "T05"}),))
        act_ok, dec_ok = gate.evaluate_judge_action(repair_judge, ctx_t5, events=s1.verified_events(), now=t1)
        self.assertIsNotNone(act_ok)
        self.assertTrue(dec_ok.allowed)
        self.assertEqual(dec_ok.reason, "judge_intervention:insert_repair")
        repair_judge_2 = supervisor_judge.FakeJudge(script=(supervisor_judge.JudgeAction(kind="insert_repair", target=target, reason="attempt bypass on second K", payload={"drawing_id": "DRW-0029", "task_id": "T05"}),))
        with self.assertRaises(sc.ConvergenceError) as err_f08:
            gate.evaluate_judge_action(repair_judge_2, ctx_t5, events=s2.verified_events(), now=t2)
        self.assertEqual(err_f08.exception.code, "E_AMEND_OUT_OF_SCOPE")

        # F-09 (R22): `evaluate_amend` input_hash changes when action-specific kwargs (e.g. new_group) change.
        _, d_pro = gate.evaluate_amend("switch_group", events=s1.verified_events(), now=t1, drawing_id="DRW-0029", task_id="T05", reason="upgrade group", new_group="grp-pro")
        _, d_max = gate.evaluate_amend("switch_group", events=s1.verified_events(), now=t1, drawing_id="DRW-0029", task_id="T05", reason="upgrade group", new_group="grp-max")
        self.assertNotEqual(d_pro.input_hash, d_max.input_hash)

    def test_t05_review_round2_regressions_f05_f06_f07_f09_f10_f11_f12(self) -> None:
        """Regressions for T05 Round 2 findings F-05, F-06, F-07 (reverse spoof), F-09 (task_id hash), F-10 (crash-safe wake recovery), F-11 (amend_budget type validation), F-12 (no stale wake.tick after conflict)."""
        sc = _require_converge(self)
        gate = _require_gate(self, sc)()
        target = "DRW-0029/T05"

        def _mk_drw(revision: int, task_ids: tuple[str, ...], *, extra_repair: str | None = None) -> dict[str, Any]:
            tasks = [{"task_id": tid, "title": tid, "kind": "build", "depends_on": []} for tid in task_ids]
            if extra_repair is not None:
                tasks.append({"task_id": extra_repair, "title": extra_repair, "kind": "repair", "depends_on": []})
            return {"schema": "codist/drawing@7", "drawing_id": "DRW-0029", "revision": revision, "milestone": "M9", "prd": {"id": "PRD-0001", "rev": 40, "hash": "c" * 64}, "tasks": tasks}

        # F-05: `_write_wake_safe` serializes under `SupervisorBudget._locked()` (`budget.lock`) so concurrent wake writes cannot overwrite an existing unrelated packet.
        r5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        budget5 = supervisor_budget.SupervisorBudget(r5, supervisor._WAKE_CFG, now_fn=lambda: NOW)
        lock_calls: list[str] = []
        orig_write_wake = supervisor_budget.SupervisorBudget.write_wake
        def _tracked_write_wake(self_b: supervisor_budget.SupervisorBudget, pkt: Any, *, replace_wake: Any = None) -> None:
            lock_calls.append(str(self_b.root))
            return orig_write_wake(self_b, pkt, replace_wake=replace_wake)
        pkt_a = {"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-0029/T04", "reason": "first writer"}
        pkt_b = {"schema": "codist/supervisor-wake@1", "trigger": "BLOCK_AMEND_BUDGET", "target": target, "reason": "second writer"}
        budget5.write_wake(pkt_a)
        with patch.object(supervisor_budget.SupervisorBudget, "write_wake", _tracked_write_wake):
            self.assertIsNone(supervisor._write_wake_safe(r5, pkt_b))
        self.assertEqual(lock_calls, [str(r5)])
        self.assertEqual(json.loads((r5 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8")), pkt_a)

        # F-07 (reverse spoof): default budget=3, used=1, spoofed non-operator override lowering amend_budget to 1 MUST NOT block legitimate 2nd repair_amend!
        r7 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h7 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s7 = ledger_store.Ledger(r7)
        ev_file = r7 / "dispatch" / "DRW-0029" / "T05" / "ev.txt"
        ev_file.parent.mkdir(parents=True, exist_ok=True)
        ev_file.write_text("evidence\n", encoding="utf-8")
        _write_and_register_drawing(r7, s7, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        _append_dispatch_pair(s7, dispatch_id="D-w7", run_id="r-w7", target=target, at=NOW + timedelta(seconds=10))
        _write_and_register_drawing(r7, s7, at=NOW + timedelta(seconds=20), drawing_id="DRW-0029", revision=2, task_ids=("T04", "T05"), reason="repair")
        s7.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": "G-f07", "capability_ref": "operator@2026-11-28:repair-rev3", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev3", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 3}}, at=(NOW + timedelta(seconds=25)).isoformat())
        s7.append("operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"capability_ref": "supervisor@fake:lower-budget", "reason": "spoofed lower budget", "scope": {"drawing_id": "DRW-0029", "amend_budget": 1}}, at=(NOW + timedelta(seconds=26)).isoformat())
        t7 = NOW + timedelta(minutes=1)
        req_f07 = supervisor_authority.AuthorityRequest(action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor", target=target, reason="legitimate 2nd repair amend", task_id="T05", drawing_id="DRW-0029", authorization="operator@2026-11-28:repair-rev3", edit_paths=("drawings/DRW-0029.md",), base_drawing=_mk_drw(2, ("T04", "T05")), candidate_drawing=_mk_drw(3, ("T04", "T05"), extra_repair="T06"))
        with patch.dict(os.environ, {"CODIST_HOME": str(h7)}):
            env7 = _bind_lease_env(r7, at=t7, session_id="sup-f07")
            res7 = supervisor.SupervisorDryRunCli(now_fn=lambda: t7).record_adjudication(r7, req_f07, now=t7, evidence_paths=("dispatch/DRW-0029/T05/ev.txt",), idempotency_key="idem-f07-rev", env=env7)
            self.assertTrue(res7["ok"], res7)
            self.assertIsNone(res7["blocked_code"])

        # F-10 (R7 crash recovery): if wake publication fails with transient lock busy BEFORE journal becomes committed, journal stays pending and same-key retry publishes wake_packet.json without duplicating ledger/ops!
        r10 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h10 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s10 = ledger_store.Ledger(r10)
        _write_and_register_drawing(r10, s10, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        _append_dispatch_pair(s10, dispatch_id="D-w10", run_id="r-w10", target=target, at=NOW + timedelta(seconds=10))
        for rev in (2, 3, 4):
            _write_and_register_drawing(r10, s10, at=NOW + timedelta(seconds=20 + rev), drawing_id="DRW-0029", revision=rev, task_ids=("T04", "T05"), reason="repair")
        s10.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": "G-f10", "capability_ref": "operator@2026-11-28:repair-rev5", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev5", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 5}}, at=(NOW + timedelta(seconds=30)).isoformat())
        t10 = NOW + timedelta(minutes=1)
        req_f10 = supervisor_authority.AuthorityRequest(action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor", target=target, reason="4th amend crash recovery", task_id="T05", drawing_id="DRW-0029", authorization="operator@2026-11-28:repair-rev5", edit_paths=("drawings/DRW-0029.md",), base_drawing=_mk_drw(4, ("T04", "T05")), candidate_drawing=_mk_drw(5, ("T04", "T05", "T06")))
        with patch.dict(os.environ, {"CODIST_HOME": str(h10)}):
            env10 = _bind_lease_env(r10, at=t10, session_id="sup-f10")
            cli10 = supervisor.SupervisorDryRunCli(now_fn=lambda: t10)
            with patch.object(supervisor_budget.SupervisorBudget, "write_wake", side_effect=supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, supervisor_budget._LOCK_LOGICAL, "budget lock unavailable", "conflict")):
                with self.assertRaises(supervisor_budget.BudgetError):
                    cli10.record_adjudication(r10, req_f10, now=t10, evidence=(), idempotency_key="idem-f10-crash", env=env10)
            j_pending = supervisor._read_journal(r10, "idem-f10-crash")
            self.assertIsNotNone(j_pending)
            self.assertEqual(j_pending["state"], "pending")
            self.assertFalse((r10 / supervisor_wake.WAKE_PATH).exists())
            evs_before_retry = len(s10.verified_events())
            ops_before_retry = len(supervisor_loop.read_ops_logs(r10))
            rec10 = cli10.record_adjudication(r10, req_f10, now=t10, evidence=(), idempotency_key="idem-f10-crash", env=env10)
            self.assertTrue(rec10["replayed"])
            self.assertEqual(rec10["blocked_code"], "BLOCK_AMEND_BUDGET")
            self.assertEqual(len(s10.verified_events()), evs_before_retry)
            self.assertEqual(len(supervisor_loop.read_ops_logs(r10)), ops_before_retry)
            self.assertTrue((r10 / supervisor_wake.WAKE_PATH).is_file())
            self.assertEqual(json.loads((r10 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))["trigger"], "BLOCK_AMEND_BUDGET")
            self.assertEqual(supervisor._read_journal(r10, "idem-f10-crash")["state"], "committed")

        # F-11: non-int `amend_budget="4"` through real `supervisor adjudicate --json` returns structured E_FIELD_OUT_OF_RANGE (exit 2), NOT TypeError!
        req_f11_path = r10 / "bad_req.json"
        req_f11_path.write_text(json.dumps({"action": "repair_amend", "actor_role": "supervisor", "actor_id": "codist.supervisor", "target": target, "reason": "bad type", "task_id": "T05", "drawing_id": "DRW-0029", "amend_budget": "4", "authorization": "operator@2026-11-28:repair-rev5", "base_drawing": _mk_drw(4, ("T04", "T05")), "candidate_drawing": _mk_drw(5, ("T04", "T05", "T06"))}, ensure_ascii=False), encoding="utf-8")
        with patch.dict(os.environ, {"CODIST_HOME": str(h10), **env10}):
            out11, err11 = io.StringIO(), io.StringIO()
            with redirect_stdout(out11), redirect_stderr(err11):
                rc11 = supervisor.main(["adjudicate", "--root", str(r10), "--request-file", str(req_f11_path), "--json"])
        self.assertEqual(rc11, 2)
        self.assertEqual(json.loads(err11.getvalue())["code"], "E_FIELD_OUT_OF_RANGE")

        # F-09: omitting `task_id` vs explicit `task_id="T05"` on `amend_repair` produces different plans AND distinct GateDecision.input_hash!
        p_none, d_none = gate.evaluate_amend("amend_repair", events=s7.verified_events(), now=t7, drawing_id="DRW-0029", task_id=None, reason="drawing-level repair")
        p_tid, d_tid = gate.evaluate_amend("amend_repair", events=s7.verified_events(), now=t7, drawing_id="DRW-0029", task_id="T05", reason="drawing-level repair")
        self.assertEqual(len(p_none.planned_events), 0)
        self.assertEqual(len(p_tid.planned_events), 1)
        self.assertNotEqual(d_none.input_hash, d_tid.input_hash)

        # F-06 & F-12: sibling activation committed AFTER tick start `at` (`t6 + 1s`) before lock acquisition is detected on live ledger, prevents blocking T05, AND prevents calling `WakeService.tick` with stale snapshot!
        r12 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h12 = Path(self.enterContext(TemporaryDirectory())).resolve()
        grp12 = [{"channel": "fake", "provider": "p1", "model": "m1", "effort": "high", "project": "current", "timeout_s": 120, "priority": 1}]
        h12.mkdir(parents=True, exist_ok=True)
        (h12 / "agents.json").write_text(json.dumps({"defaults": grp12, "worker": {"code": grp12}}, ensure_ascii=False), encoding="utf-8")
        s12 = ledger_store.Ledger(r12)
        _write_and_register_drawing(r12, s12, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        for idx in (1, 2):
            _append_dispatch_pair(s12, dispatch_id=f"D-r12a-{idx}", run_id=f"r-r12a-{idx}", target=target, at=NOW + timedelta(minutes=idx), group_id="grp-a")
            s12.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-r12a-{idx}"}, {"dispatch_id": f"D-r12a-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(NOW + timedelta(minutes=idx, seconds=10)).isoformat())
            _append_review_received(s12, dispatch_id=f"D-r12a-{idx}", review_id=f"code:D-r12a-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-r12a-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=15))
        s12.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "repair"}, at=(NOW + timedelta(minutes=3)).isoformat())
        for idx in (1, 2):
            _append_dispatch_pair(s12, dispatch_id=f"D-r12b-{idx}", run_id=f"r-r12b-{idx}", target=target, at=NOW + timedelta(minutes=3 + idx), group_id="grp-a")
            s12.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-r12b-{idx}"}, {"dispatch_id": f"D-r12b-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(NOW + timedelta(minutes=3 + idx, seconds=10)).isoformat())
            _append_review_received(s12, dispatch_id=f"D-r12b-{idx}", review_id=f"code:D-r12b-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-r12b-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=3 + idx, seconds=15))
        t12 = NOW + timedelta(minutes=6)
        orig_locked12 = ledger_store.Ledger.locked
        raced12 = {"done": False}
        def _race_after_tick_start(self_store: ledger_store.Ledger):  # type: ignore[no-untyped-def]
            if not raced12["done"] and self_store.dir == r12 / "ledger":
                raced12["done"] = True
                # Timestamp strictly AFTER tick start `t12`!
                s12.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T04"}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(t12 + timedelta(seconds=1)).isoformat())
            return orig_locked12(self_store)
        with patch.dict(os.environ, {"CODIST_HOME": str(h12)}):
            env12 = _bind_lease_env(r12, at=t12, session_id="sup-f12")
            with patch.dict(os.environ, env12), patch.object(clock, "utc_now", return_value=t12), patch.object(ledger_store.Ledger, "locked", _race_after_tick_start), patch.object(supervisor_wake.WakeService, "tick", side_effect=AssertionError("wake.tick must not run on stale snapshot after conflict")):
                out12, err12 = io.StringIO(), io.StringIO()
                with redirect_stdout(out12), redirect_stderr(err12):
                    rc12 = supervisor.main(["run", "--max-ticks", "1", "--root", str(r12), "--json"])
            self.assertEqual(rc12, 0, err12.getvalue())
            self.assertTrue(raced12["done"])
            self.assertFalse(any(e["type"] == "task.blocked" for e in s12.verified_events()))
            ops12 = supervisor_loop.read_ops_logs(r12)
            self.assertTrue(any(e.get("event") == "supervisor.queue.rejected" and (e.get("data") or {}).get("kind") == "conflict" for e in ops12))

    def test_t05_review_round3_regressions_f07_f10_f13_f14(self) -> None:
        """Regressions for continuation findings F-07 (single authoritative amend budget), F-14 (raw event fingerprint), F-10 (occupied wake keeps journal pending), and F-13 (pre-existing future tail event does not false-conflict)."""
        sc = _require_converge(self)
        gate = _require_gate(self, sc)()
        policy = supervisor_authority.AuthorityPolicy()
        target = "DRW-0029/T05"

        def _mk_drw(revision: int, task_ids: tuple[str, ...], *, extra_repair: str | None = None) -> dict[str, Any]:
            tasks = [{"task_id": tid, "title": tid, "kind": "build", "depends_on": []} for tid in task_ids]
            if extra_repair is not None:
                tasks.append({"task_id": extra_repair, "title": extra_repair, "kind": "repair", "depends_on": []})
            return {"schema": "codist/drawing@7", "drawing_id": "DRW-0029", "revision": revision, "milestone": "M9", "prd": {"id": "PRD-0001", "rev": 40, "hash": "c" * 64}, "tasks": tasks}

        # F-07 & F-14: _sanitize_overrides is removed; both AuthorityPolicy and ConvergenceAuthorityGate share
        # supervisor_authority.effective_amend_budget, and distinct invalid capability_refs produce distinct hashes.
        self.assertFalse(hasattr(sc, "_sanitize_overrides"))
        t_eval = NOW + timedelta(minutes=1)
        ev_ref = supervisor_authority.EvidenceRef("dispatch/DRW-0029/T05/ev.txt", "a" * 64)

        def _make_lower_spoof_events(bad_cap: str) -> list[dict[str, Any]]:
            r_tmp = Path(self.enterContext(TemporaryDirectory())).resolve()
            s_tmp = ledger_store.Ledger(r_tmp)
            _write_and_register_drawing(r_tmp, s_tmp, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
            _append_dispatch_pair(s_tmp, dispatch_id="D-w14", run_id="r-w14", target=target, at=NOW + timedelta(seconds=10))
            _write_and_register_drawing(r_tmp, s_tmp, at=NOW + timedelta(seconds=20), drawing_id="DRW-0029", revision=2, task_ids=("T04", "T05"), reason="repair")
            s_tmp.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": "G-f14", "capability_ref": "operator@2026-11-28:repair-rev3", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev3", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 3}}, at=(NOW + timedelta(seconds=25)).isoformat())
            s_tmp.append("operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"capability_ref": bad_cap, "reason": "spoofed lower", "scope": {"drawing_id": "DRW-0029", "amend_budget": 1}}, at=(NOW + timedelta(seconds=26)).isoformat())
            return s_tmp.verified_events()

        evs_a = _make_lower_spoof_events("supervisor@fake:lower-alpha")
        evs_b = _make_lower_spoof_events("supervisor@fake:lower-beta")
        req_2nd = supervisor_authority.AuthorityRequest(
            action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor",
            target=target, reason="2nd repair amend", task_id="T05", drawing_id="DRW-0029",
            authorization="operator@2026-11-28:repair-rev3", edit_paths=("drawings/DRW-0029.md",),
            base_drawing=_mk_drw(2, ("T04", "T05")), candidate_drawing=_mk_drw(3, ("T04", "T05"), extra_repair="T06"),
        )
        direct_a = policy.evaluate(req_2nd, events=evs_a, now=t_eval)
        self.assertTrue(direct_a.allowed)
        self.assertEqual(supervisor_authority.effective_amend_budget(evs_a, "DRW-0029", now=t_eval), 3)
        self.assertEqual(gate.amend_budget_state(evs_a, drawing_id="DRW-0029", now=t_eval).effective_budget, 3)
        rec_a, gdec_a = gate.evaluate_authority(req_2nd, events=evs_a, now=t_eval, evidence=(ev_ref,))
        rec_b, gdec_b = gate.evaluate_authority(req_2nd, events=evs_b, now=t_eval, evidence=(ev_ref,))
        self.assertTrue(rec_a.allowed and rec_b.allowed)
        self.assertEqual(rec_a.decision.input_hash, direct_a.input_hash)
        self.assertNotEqual(rec_a.decision.input_hash, rec_b.decision.input_hash)
        self.assertNotEqual(rec_a.input_hash, rec_b.input_hash)
        self.assertNotEqual(gdec_a.input_hash, gdec_b.input_hash)

        # Upward spoofed override (3 -> 9) also agrees across direct AuthorityPolicy & ConvergenceAuthorityGate.
        r_up = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_up = ledger_store.Ledger(r_up)
        _write_and_register_drawing(r_up, s_up, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        _append_dispatch_pair(s_up, dispatch_id="D-up", run_id="r-up", target=target, at=NOW + timedelta(seconds=10))
        for rev in (2, 3, 4):
            _write_and_register_drawing(r_up, s_up, at=NOW + timedelta(seconds=20 + rev), drawing_id="DRW-0029", revision=rev, task_ids=("T04", "T05"), reason="repair")
        s_up.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": "G-up", "capability_ref": "operator@2026-11-28:repair-rev5", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev5", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 5}}, at=(NOW + timedelta(seconds=30)).isoformat())
        s_up.append("operator.override", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"capability_ref": "supervisor@fake:raise-9", "reason": "spoofed raise", "scope": {"drawing_id": "DRW-0029", "amend_budget": 9}}, at=(NOW + timedelta(seconds=31)).isoformat())
        req_4th = supervisor_authority.AuthorityRequest(
            action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor",
            target=target, reason="4th repair amend", task_id="T05", drawing_id="DRW-0029",
            authorization="operator@2026-11-28:repair-rev5", edit_paths=("drawings/DRW-0029.md",),
            base_drawing=_mk_drw(4, ("T04", "T05")), candidate_drawing=_mk_drw(5, ("T04", "T05"), extra_repair="T06"),
        )
        direct_up = policy.evaluate(req_4th, events=s_up.verified_events(), now=t_eval)
        rec_up, gdec_up = gate.evaluate_authority(req_4th, events=s_up.verified_events(), now=t_eval)
        self.assertFalse(direct_up.allowed)
        self.assertEqual(direct_up.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertEqual(rec_up.decision.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertEqual(gdec_up.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertEqual(rec_up.decision.input_hash, direct_up.input_hash)

        # F-10: when wake_packet.json is occupied by an unrelated pkt_a, record_adjudication MUST NOT overwrite pkt_a
        # and MUST NOT mark journal committed; once pkt_a is consumed, same-key retry publishes BLOCK_AMEND_BUDGET wake
        # and transitions journal to committed with zero duplicate ledger or ops entries.
        h_up = Path(self.enterContext(TemporaryDirectory())).resolve()
        wake_up_path = r_up / supervisor_wake.WAKE_PATH
        pkt_a = {"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-0029/T04", "reason": "occupying wake"}
        supervisor_budget.SupervisorBudget(r_up, supervisor._WAKE_CFG, now_fn=lambda: t_eval).write_wake(pkt_a)
        pkt_a_bytes = wake_up_path.read_bytes()
        with patch.dict(os.environ, {"CODIST_HOME": str(h_up)}):
            env_up = _bind_lease_env(r_up, at=t_eval, session_id="sup-f10-occ")
            cli_up = supervisor.SupervisorDryRunCli(now_fn=lambda: t_eval)
            idem_occ = "idem-f10-wake-occupied"
            with self.assertRaises(supervisor_budget.BudgetError) as occ_err1:
                cli_up.record_adjudication(r_up, req_4th, now=t_eval, evidence=(), idempotency_key=idem_occ, env=env_up)
            self.assertEqual(occ_err1.exception.kind, "conflict")
            self.assertEqual(occ_err1.exception.path, supervisor_budget._WAKE_LOGICAL)
            self.assertEqual(wake_up_path.read_bytes(), pkt_a_bytes)
            j_occ1 = supervisor._read_journal(r_up, idem_occ)
            self.assertIsNotNone(j_occ1)
            self.assertEqual(j_occ1["state"], "pending")
            evs_after_occ1 = len(s_up.verified_events())
            ops_after_occ1 = len(supervisor_loop.read_ops_logs(r_up))

            # Retry while pkt_a still occupies slot: still pending, still preserves pkt_a, zero duplicate ledger/ops.
            with self.assertRaises(supervisor_budget.BudgetError) as occ_err2:
                cli_up.record_adjudication(r_up, req_4th, now=t_eval, evidence=(), idempotency_key=idem_occ, env=env_up)
            self.assertEqual(occ_err2.exception.kind, "conflict")
            self.assertEqual(wake_up_path.read_bytes(), pkt_a_bytes)
            self.assertEqual(supervisor._read_journal(r_up, idem_occ)["state"], "pending")
            self.assertEqual(len(s_up.verified_events()), evs_after_occ1)
            self.assertEqual(len(supervisor_loop.read_ops_logs(r_up)), ops_after_occ1)

            # Defensive check: even if _write_wake_safe returns None directly, journal stays pending.
            with patch.object(supervisor, "_write_wake_safe", return_value=None):
                with self.assertRaises(supervisor_budget.BudgetError) as none_err:
                    cli_up.record_adjudication(r_up, req_4th, now=t_eval, evidence=(), idempotency_key=idem_occ, env=env_up)
            self.assertEqual(none_err.exception.kind, "conflict")
            self.assertEqual(supervisor._read_journal(r_up, idem_occ)["state"], "pending")
            self.assertEqual(len(s_up.verified_events()), evs_after_occ1)
            self.assertEqual(len(supervisor_loop.read_ops_logs(r_up)), ops_after_occ1)

            # Clear pkt_a -> same-key retry publishes BLOCK_AMEND_BUDGET wake and marks journal committed!
            wake_up_path.unlink()
            res_deliv = cli_up.record_adjudication(r_up, req_4th, now=t_eval, evidence=(), idempotency_key=idem_occ, env=env_up)
            self.assertTrue(res_deliv["replayed"])
            self.assertFalse(res_deliv["ok"])
            self.assertEqual(res_deliv["blocked_code"], "BLOCK_AMEND_BUDGET")
            self.assertEqual(len(s_up.verified_events()), evs_after_occ1)
            self.assertEqual(len(supervisor_loop.read_ops_logs(r_up)), ops_after_occ1)
            self.assertTrue(wake_up_path.is_file())
            self.assertEqual(json.loads(wake_up_path.read_text(encoding="utf-8"))["blocked_code"], "BLOCK_AMEND_BUDGET")
            self.assertEqual(supervisor._read_journal(r_up, idem_occ)["state"], "committed")

            # Subsequent replay from committed returns identical payload even after wake is consumed.
            wake_up_path.unlink()
            res_post = cli_up.record_adjudication(r_up, req_4th, now=t_eval, evidence=(), idempotency_key=idem_occ, env=env_up)
            self.assertEqual(res_post, res_deliv)

        # F-13: pre-existing future tail event (at = t13 + 1s) already in ledger BEFORE tick starts MUST NOT trigger
        # false conflict in _converge_guard; visible second-K T05 still auto-blocks and publishes wake on time!
        r13 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h13 = Path(self.enterContext(TemporaryDirectory())).resolve()
        grp13 = [{"channel": "fake", "provider": "p1", "model": "m1", "effort": "high", "project": "current", "timeout_s": 120, "priority": 1}]
        h13.mkdir(parents=True, exist_ok=True)
        (h13 / "agents.json").write_text(json.dumps({"defaults": grp13, "worker": {"code": grp13}}, ensure_ascii=False), encoding="utf-8")
        s13 = ledger_store.Ledger(r13)
        _write_and_register_drawing(r13, s13, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        for idx in (1, 2):
            _append_dispatch_pair(s13, dispatch_id=f"D-r13a-{idx}", run_id=f"r-r13a-{idx}", target=target, at=NOW + timedelta(minutes=idx), group_id="grp-a")
            s13.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-r13a-{idx}"}, {"dispatch_id": f"D-r13a-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(NOW + timedelta(minutes=idx, seconds=10)).isoformat())
            _append_review_received(s13, dispatch_id=f"D-r13a-{idx}", review_id=f"code:D-r13a-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-r13a-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=15))
        s13.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "repair"}, at=(NOW + timedelta(minutes=3)).isoformat())
        for idx in (1, 2):
            _append_dispatch_pair(s13, dispatch_id=f"D-r13b-{idx}", run_id=f"r-r13b-{idx}", target=target, at=NOW + timedelta(minutes=3 + idx), group_id="grp-a")
            s13.append(ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f"D-r13b-{idx}"}, {"dispatch_id": f"D-r13b-{idx}", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None, "task_id": "T05"}, at=(NOW + timedelta(minutes=3 + idx, seconds=10)).isoformat())
            _append_review_received(s13, dispatch_id=f"D-r13b-{idx}", review_id=f"code:D-r13b-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-r13b-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=3 + idx, seconds=15))
        t13 = NOW + timedelta(minutes=6)
        # Append future event strictly AFTER t13 BEFORE supervisor starts (no concurrent write during tick!).
        s13.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T04"}, {"drawing_id": "DRW-0029", "task_id": "T04"}, at=(t13 + timedelta(seconds=1)).isoformat())
        with patch.dict(os.environ, {"CODIST_HOME": str(h13)}):
            env13 = _bind_lease_env(r13, at=t13, session_id="sup-f13")
            with patch.dict(os.environ, env13), patch.object(clock, "utc_now", return_value=t13), patch.object(supervisor_wake.WakeService, "tick", side_effect=AssertionError("wake.tick must not run on second-K auto-block")):
                out13, err13 = io.StringIO(), io.StringIO()
                with redirect_stdout(out13), redirect_stderr(err13):
                    rc13 = supervisor.main(["run", "--max-ticks", "1", "--root", str(r13), "--json"])
            self.assertEqual(rc13, 0, err13.getvalue())
            blocked13 = [e for e in s13.verified_events() if e["type"] == "task.blocked"]
            self.assertEqual(len(blocked13), 1)
            self.assertEqual(blocked13[0]["payload"]["task_id"], "T05")
            self.assertEqual(blocked13[0]["payload"]["code"], "BLOCK_CONFIRM_REQUIRED")
            wake13 = json.loads((r13 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))
            self.assertEqual(wake13["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
            self.assertEqual(wake13["target"], target)
            ops13 = supervisor_loop.read_ops_logs(r13)
            self.assertFalse(any(e.get("event") == "supervisor.queue.rejected" for e in ops13))

    def test_t05_continuation_r1_regressions_f01_through_f05(self) -> None:
        """Regressions for continuation Round 1 findings F-01 (evaluate_amend envelopes), F-02 (adjudicate repair_amend convergence/block guard), F-03 (pending wake retry & unblock cleanup), F-04 (evaluate_judge_action future envelope parity), F-05 (adjudicate --json syntax error JSON)."""
        sc = _require_converge(self)
        gate = _require_gate(self, sc)()
        target = "DRW-0029/T05"

        def _mk_drw(revision: int, task_ids: tuple[str, ...], *, extra_repair: str | None = None) -> dict[str, Any]:
            tasks = [{"task_id": tid, "title": tid, "kind": "build", "depends_on": []} for tid in task_ids]
            if extra_repair is not None:
                tasks.append({"task_id": extra_repair, "title": extra_repair, "kind": "repair", "depends_on": []})
            return {"schema": "codist/drawing@7", "drawing_id": "DRW-0029", "revision": revision, "milestone": "M9", "prd": {"id": "PRD-0001", "rev": 40, "hash": "c" * 64}, "tasks": tasks}

        # F-02 Case A (active BLOCK_CONFIRM_REQUIRED) & Case B (post-intervention second-K):
        # Even with valid repair grant, within REQ-39 budget, and frozen-safe candidate drawing,
        # real record_adjudication MUST reject repair_amend with E_AMEND_OUT_OF_SCOPE + BLOCK_CONFIRM_REQUIRED!
        for scenario in ("active_block", "second_k"):
            with self.subTest(f02=scenario):
                r_f2 = Path(self.enterContext(TemporaryDirectory())).resolve()
                h_f2 = Path(self.enterContext(TemporaryDirectory())).resolve()
                s_f2 = ledger_store.Ledger(r_f2)
                ev_p = r_f2 / "dispatch" / "DRW-0029" / "T05" / "ev.txt"
                ev_p.parent.mkdir(parents=True, exist_ok=True)
                ev_p.write_text("proof\n", encoding="utf-8")
                _write_and_register_drawing(r_f2, s_f2, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
                if scenario == "active_block":
                    _append_dispatch_pair(s_f2, dispatch_id="D-blk", run_id="r-blk", target=target, at=NOW + timedelta(seconds=10))
                    s_f2.append("task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "code": "BLOCK_CONFIRM_REQUIRED", "suggested_action": "human confirm", "default_if_ignored": "stay blocked", "reason": "awaiting human"}, at=(NOW + timedelta(seconds=20)).isoformat())
                    t_f2 = NOW + timedelta(minutes=1)
                else:
                    for idx in (1, 2):
                        _append_dispatch_pair(s_f2, dispatch_id=f"D-a{idx}", run_id=f"r-a{idx}", target=target, at=NOW + timedelta(minutes=idx))
                        _append_review_received(s_f2, dispatch_id=f"D-a{idx}", review_id=f"code:D-a{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-a{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=10))
                    s_f2.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "first repair"}, at=(NOW + timedelta(minutes=3)).isoformat())
                    for idx in (1, 2):
                        _append_dispatch_pair(s_f2, dispatch_id=f"D-b{idx}", run_id=f"r-b{idx}", target=target, at=NOW + timedelta(minutes=3 + idx))
                        _append_review_received(s_f2, dispatch_id=f"D-b{idx}", review_id=f"code:D-b{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-b{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=3 + idx, seconds=10))
                    t_f2 = NOW + timedelta(minutes=6)
                s_f2.append("grant.issued", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"}, {"grant_id": f"G-{scenario}", "capability_ref": "operator@2026-11-28:repair-rev2", "owner": "operator@2026-11-28", "task": target, "expires_at": (NOW + timedelta(hours=2)).isoformat(), "reason": "repair_amend rev2", "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 2}}, at=(t_f2 - timedelta(seconds=5)).isoformat())
                req_rep = supervisor_authority.AuthorityRequest(
                    action=supervisor_authority.ACTION_REPAIR_AMEND, actor_role="supervisor", actor_id="codist.supervisor",
                    target=target, reason=f"repair_amend during {scenario}", task_id="T05", drawing_id="DRW-0029",
                    authorization="operator@2026-11-28:repair-rev2", edit_paths=("drawings/DRW-0029.md",),
                    base_drawing=_mk_drw(1, ("T04", "T05")), candidate_drawing=_mk_drw(2, ("T04", "T05"), extra_repair="T06"),
                )
                with patch.dict(os.environ, {"CODIST_HOME": str(h_f2)}):
                    env_f2 = _bind_lease_env(r_f2, at=t_f2, session_id=f"sup-{scenario}")
                    cli_f2 = supervisor.SupervisorDryRunCli(now_fn=lambda: t_f2)
                    # F-07: evaluate_authority and record_adjudication (both initial and pending-recovery) preserve failed round_keys on second_k!
                    if scenario == "second_k":
                        _, g_auth_f7 = gate.evaluate_authority(req_rep, events=s_f2.verified_events(), now=t_f2, evidence=())
                        self.assertEqual(g_auth_f7.blocked_round_keys, ("D-b1", "D-b2"))
                        self.assertIsNotNone(g_auth_f7.wake_packet)
                        self.assertEqual(g_auth_f7.wake_packet["round_keys"], ["D-b1", "D-b2"])
                        # Force pending recovery via occupied wake slot to verify journal replay preserves round_keys too!
                        w_occ = r_f2 / supervisor_wake.WAKE_PATH
                        supervisor_budget.SupervisorBudget(r_f2, supervisor._WAKE_CFG, now_fn=lambda: t_f2).write_wake({"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-0029/T04", "reason": "occupy"})
                        with self.assertRaises(supervisor_budget.BudgetError):
                            cli_f2.record_adjudication(r_f2, req_rep, now=t_f2, evidence_paths=("dispatch/DRW-0029/T05/ev.txt",), idempotency_key=f"idem-f02-{scenario}", env=env_f2)
                        w_occ.unlink()
                    res_f2 = cli_f2.record_adjudication(r_f2, req_rep, now=t_f2, evidence_paths=("dispatch/DRW-0029/T05/ev.txt",), idempotency_key=f"idem-f02-{scenario}", env=env_f2)
                    self.assertFalse(res_f2["ok"])
                    self.assertEqual(res_f2["error_code"], "E_AMEND_OUT_OF_SCOPE")
                    self.assertEqual(res_f2["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
                    expected_evs = ["capability.denied"] if scenario == "active_block" else ["capability.denied", "task.blocked"]
                    self.assertEqual([e["type"] for e in res_f2["committed_events"]], expected_evs)
                    wake_f2 = json.loads((r_f2 / supervisor_wake.WAKE_PATH).read_text(encoding="utf-8"))
                    self.assertEqual(wake_f2["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
                    if scenario == "second_k":
                        self.assertEqual(wake_f2["round_keys"], ["D-b1", "D-b2"])
                    # Committed replay passes verify_journal_entry cleanly.
                    rep_f2 = cli_f2.record_adjudication(r_f2, req_rep, now=t_f2, evidence_paths=("dispatch/DRW-0029/T05/ev.txt",), idempotency_key=f"idem-f02-{scenario}", env=env_f2)
                    self.assertTrue(rep_f2["replayed"])
                    self.assertEqual(rep_f2["committed_events"], res_f2["committed_events"])

        # F-03 extra: stale pending wake is cleaned up once legal operator task.unblocked clears the block.
        r_f3 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h_f3 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_f3 = ledger_store.Ledger(r_f3)
        _write_and_register_drawing(r_f3, s_f3, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        supervisor._pending_wake(r_f3, target, {"schema": "codist/supervisor-wake@1", "trigger": "BLOCK_CONFIRM_REQUIRED", "target": target, "reason": "stale"})
        self.assertIsNotNone(supervisor._pending_wake(r_f3, target))
        with patch.dict(os.environ, {"CODIST_HOME": str(h_f3)}):
            env_f3 = _bind_lease_env(r_f3, at=NOW + timedelta(seconds=30), session_id="sup-f03-clean")
            res_f3 = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW + timedelta(seconds=30)).enforce_convergence_gate(r_f3, target=target, now=NOW + timedelta(seconds=30), env=env_f3, commit_block=True)
            self.assertTrue(res_f3["ok"])
            self.assertIsNone(supervisor._pending_wake(r_f3, target))

        # F-04 (R17): evaluate_judge_action passes raw events to evaluate_task so an envelope whose dispatch.requested
        # occurs strictly AFTER now is ignored (matching evaluate_task) instead of raising unmapped envelope conflict!
        r_f4 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_f4 = ledger_store.Ledger(r_f4)
        _write_and_register_drawing(r_f4, s_f4, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        t_hist = NOW + timedelta(minutes=1)
        _append_dispatch_pair(s_f4, dispatch_id="D-future", run_id="r-future", target=target, at=t_hist + timedelta(minutes=2))
        env_future = _envelope_bytes(run_id="r-future", terminal_state="max_rounds_reached", duration_s=10.0)
        raw_f4 = s_f4.verified_events()
        dec_task_f4 = gate.evaluate_task(raw_f4, target=target, now=t_hist, envelopes=(env_future,))
        self.assertTrue(dec_task_f4.allowed)
        ctx_f4 = supervisor_judge.JudgeContext(tick=1, at=t_hist.isoformat(), stage="dispatch", active_drawing="DRW-0029", current_task=target, task_state="active", head_seq=1)
        noop_judge = supervisor_judge.FakeJudge(script=(None,))
        act_f4, dec_judge_f4 = gate.evaluate_judge_action(noop_judge, ctx_f4, events=raw_f4, now=t_hist, envelopes=(env_future,))
        self.assertIsNone(act_f4)
        self.assertTrue(dec_judge_f4.allowed)
        self.assertEqual(dec_judge_f4.input_hash, dec_task_f4.input_hash)

        # F-05: `supervisor adjudicate --json` with invalid JSON syntax (`{`) emits structured JSON error to stderr (exit 2).
        r_f5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h_f5 = Path(self.enterContext(TemporaryDirectory())).resolve()
        bad_json_file = r_f5 / "broken.json"
        bad_json_file.write_text("{", encoding="utf-8")
        with patch.dict(os.environ, {"CODIST_HOME": str(h_f5)}):
            env_f5 = _bind_lease_env(r_f5, at=NOW, session_id="sup-f05-json")
            with patch.dict(os.environ, env_f5):
                out_f5, err_f5 = io.StringIO(), io.StringIO()
                with redirect_stdout(out_f5), redirect_stderr(err_f5):
                    rc_f5 = supervisor.main(["adjudicate", "--root", str(r_f5), "--request-file", str(bad_json_file), "--json"])
        self.assertEqual(rc_f5, 2)
        err_doc = json.loads(err_f5.getvalue())
        self.assertFalse(err_doc["ok"])
        self.assertEqual(err_doc["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(err_doc["path"], "/request-file")
        self.assertEqual(err_doc["kind"], "input_error")

        # F-06: cross-block stale pending wake (unblock + new BLOCK_VERDICT_CONFLICT before next gate call) MUST NOT
        # deliver prior BLOCK_CONFIRM_REQUIRED wake; it delivers the new BLOCK_VERDICT_CONFLICT wake and clears stale pending!
        r_f6 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h_f6 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_f6 = ledger_store.Ledger(r_f6)
        _write_and_register_drawing(r_f6, s_f6, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        for idx in (1, 2):
            _append_dispatch_pair(s_f6, dispatch_id=f"D-x1-{idx}", run_id=f"r-x1-{idx}", target=target, at=NOW + timedelta(minutes=idx))
            _append_review_received(s_f6, dispatch_id=f"D-x1-{idx}", review_id=f"code:D-x1-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-x1-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=idx, seconds=10))
        s_f6.append("task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "reason": "repair"}, at=(NOW + timedelta(minutes=3)).isoformat())
        for idx in (1, 2):
            _append_dispatch_pair(s_f6, dispatch_id=f"D-x2-{idx}", run_id=f"r-x2-{idx}", target=target, at=NOW + timedelta(minutes=3 + idx))
            _append_review_received(s_f6, dispatch_id=f"D-x2-{idx}", review_id=f"code:D-x2-{idx}", verdict="fail", counts={"P1": 1}, findings=[{"id": f"F-x2-{idx}", "severity": "P1"}], at=NOW + timedelta(minutes=3 + idx, seconds=10))
        t_f6 = NOW + timedelta(minutes=6)
        w6 = r_f6 / supervisor_wake.WAKE_PATH
        supervisor_budget.SupervisorBudget(r_f6, supervisor._WAKE_CFG, now_fn=lambda: t_f6).write_wake({"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-0029/T04", "reason": "occupy"})
        with patch.dict(os.environ, {"CODIST_HOME": str(h_f6)}):
            env_f6 = _bind_lease_env(r_f6, at=t_f6, session_id="sup-f06-cross")
            cli_f6 = supervisor.SupervisorDryRunCli(now_fn=lambda: t_f6)
            with self.assertRaises(supervisor_budget.BudgetError):
                cli_f6.enforce_convergence_gate(r_f6, target=target, now=t_f6, env=env_f6, commit_block=True)
            self.assertEqual(supervisor._pending_wake(r_f6, target)["blocked_code"], "BLOCK_CONFIRM_REQUIRED")
            # Operator unblocks T05 and later T05 gets blocked for a DIFFERENT reason (BLOCK_VERDICT_CONFLICT).
            s_f6.append("task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "to": "current", "capability_ref": "operator@2026-11-28:unblock-x", "reason": "unblocked"}, at=(t_f6 + timedelta(seconds=10)).isoformat())
            s_f6.append("task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": "DRW-0029", "task_id": "T05", "code": "BLOCK_VERDICT_CONFLICT", "suggested_action": "human verdict", "default_if_ignored": "stay blocked", "reason": "new dispute"}, at=(t_f6 + timedelta(seconds=20)).isoformat())
            w6.unlink()
            res_f6 = cli_f6.enforce_convergence_gate(r_f6, target=target, now=t_f6 + timedelta(seconds=30), env=env_f6, commit_block=True)
            self.assertEqual(res_f6["blocked_code"], "BLOCK_VERDICT_CONFLICT")
            self.assertEqual(res_f6["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
            delivered_f6 = json.loads(w6.read_text(encoding="utf-8"))
            self.assertEqual(delivered_f6["blocked_code"], "BLOCK_VERDICT_CONFLICT")
            self.assertIsNone(supervisor._pending_wake(r_f6, target))

        # F-08: symmetric 65536-byte limit on pending wake both in _pending_wake writer and upfront in enforce_convergence_gate!
        r_f8 = Path(self.enterContext(TemporaryDirectory())).resolve()
        h_f8 = Path(self.enterContext(TemporaryDirectory())).resolve()
        huge_pkt = {"schema": "codist/supervisor-wake@1", "trigger": "BLOCK_CONFIRM_REQUIRED", "target": target, "reason": "huge", "evidence": [f"dispatch/DRW-0029/T05/ev-{i:04d}.txt" for i in range(2500)]}
        with self.assertRaises(supervisor_budget.BudgetError) as w_big_err:
            supervisor._pending_wake(r_f8, target, huge_pkt, block_id=(1, "BLOCK_CONFIRM_REQUIRED"))
        self.assertEqual(w_big_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(w_big_err.exception.path, "/pending_wake")
        self.assertIsNone(supervisor._pending_wake(r_f8, target))

        s_f8 = ledger_store.Ledger(r_f8)
        _write_and_register_drawing(r_f8, s_f8, at=NOW, drawing_id="DRW-0029", revision=1, task_ids=("T04", "T05"), activate=True, active_task="T05")
        seq_before_f8 = s_f8.last()["seq"]
        fake_big_dec = sc.GateDecision(False, True, target, "huge wake", NOW.isoformat(), "a" * 64, sc.AMEND_OUT_OF_SCOPE, "business_reject", sc.BLOCK_CONFIRM_REQUIRED, True, 0, 3, 2, 2, 1, ("D-1",), (sc._blocked_task_event("DRW-0029", "T05", sc.BLOCK_CONFIRM_REQUIRED, "huge", "act", "stay", at=NOW.isoformat()),), huge_pkt, "warn", "supervisor.convergence.blocked")
        with patch.dict(os.environ, {"CODIST_HOME": str(h_f8)}):
            env_f8 = _bind_lease_env(r_f8, at=NOW, session_id="sup-f08-size")
            with patch.object(sc.ConvergenceAuthorityGate, "evaluate_task", return_value=fake_big_dec):
                with self.assertRaises(sc.ConvergenceError) as gate_big_err:
                    supervisor.SupervisorDryRunCli(now_fn=lambda: NOW).enforce_convergence_gate(r_f8, target=target, now=NOW, env=env_f8, commit_block=True)
            self.assertEqual(gate_big_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(gate_big_err.exception.path, "/pending_wake")
            self.assertEqual(s_f8.last()["seq"], seq_before_f8)
            self.assertEqual(supervisor_loop.read_ops_logs(r_f8), [])


if __name__ == "__main__":
    unittest.main()
