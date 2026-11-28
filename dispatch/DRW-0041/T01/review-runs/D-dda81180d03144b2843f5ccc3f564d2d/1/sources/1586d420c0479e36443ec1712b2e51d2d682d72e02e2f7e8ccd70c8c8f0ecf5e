"""Offline tests for DRW-0041/T01: authoritative REQ-39 amend budget reader & PRD authorization check."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone
from typing import Any

from codist import ledger_core, supervisor_authority, supervisor_converge
from codist.drawing_schema import drawing_hash

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 21, 10, 0, tzinfo=SHANGHAI)
SUPERVISOR_ACTOR = {"id": "codist.supervisor", "role": "supervisor"}
VALIDATOR_ACTOR = {"id": "codist.validator", "role": "validator"}


def _event(
    seq: int,
    event_type: str,
    actor: dict[str, str],
    obj: dict[str, str],
    payload: dict[str, Any],
    *,
    at: datetime,
) -> dict[str, Any]:
    return {
        "seq": seq,
        "type": event_type,
        "at": at.isoformat(),
        "actor": dict(actor),
        "object": dict(obj),
        "cause_seq": None,
        "payload": dict(payload),
    }


def _mk_drawing(revision: int, *, extra_repair: str | None = None) -> dict[str, Any]:
    tasks: list[dict[str, Any]] = [
        {"task_id": "T01", "title": "task 1", "kind": "build", "depends_on": []},
        {"task_id": "T02", "title": "task 2", "kind": "build", "depends_on": ["T01"]},
    ]
    if extra_repair is not None:
        tasks.append({"task_id": extra_repair, "title": "repair task", "kind": "repair", "depends_on": []})
    return {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0029",
        "revision": revision,
        "milestone": "M9",
        "title": f"DRW-0029 rev{revision}",
        "prd": {"id": "PRD-0001", "rev": 43, "hash": "a" * 64},
        "entry": "T01",
        "scope": {"req_refs": ["REQ-179"], "ac_refs": ["AC-205"]},
        "tasks": tasks,
    }


def _exhausted_repair_events(*, override_events: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    rev1 = _mk_drawing(1)
    rev2 = _mk_drawing(2)
    rev3 = _mk_drawing(3)
    rev4 = _mk_drawing(4)
    rev5 = _mk_drawing(5, extra_repair="T03")
    events: list[dict[str, Any]] = [
        _event(
            1,
            "drawing.validated",
            VALIDATOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "drawing_id": "DRW-0029",
                "revision": 1,
                "drawing_hash": drawing_hash(rev1),
                "json_hash": "b" * 64,
                "task_ids": ["T01", "T02"],
                "milestone": "M9",
            },
            at=NOW - timedelta(minutes=30),
        ),
        _event(
            2,
            "drawing.activated",
            SUPERVISOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {"drawing": {"id": "DRW-0029", "rev": 1}},
            at=NOW - timedelta(minutes=29),
        ),
        _event(
            3,
            "task.activated",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": "DRW-0029/T01"},
            {"drawing_id": "DRW-0029", "task_id": "T01"},
            at=NOW - timedelta(minutes=28),
        ),
        _event(
            4,
            "drawing.validated",
            VALIDATOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "drawing_id": "DRW-0029",
                "revision": 2,
                "reason": "repair",
                "drawing_hash": drawing_hash(rev2),
                "json_hash": "c" * 64,
                "task_ids": ["T01", "T02"],
                "milestone": "M9",
            },
            at=NOW - timedelta(minutes=20),
        ),
        _event(
            5,
            "drawing.validated",
            VALIDATOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "drawing_id": "DRW-0029",
                "revision": 3,
                "reason": "repair",
                "drawing_hash": drawing_hash(rev3),
                "json_hash": "d" * 64,
                "task_ids": ["T01", "T02"],
                "milestone": "M9",
            },
            at=NOW - timedelta(minutes=15),
        ),
        _event(
            6,
            "drawing.validated",
            VALIDATOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "drawing_id": "DRW-0029",
                "revision": 4,
                "reason": "repair",
                "drawing_hash": drawing_hash(rev4),
                "json_hash": "e" * 64,
                "task_ids": ["T01", "T02"],
                "milestone": "M9",
            },
            at=NOW - timedelta(minutes=10),
        ),
        _event(
            7,
            "grant.recorded",
            SUPERVISOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            ledger_core.review_fact_payload(
                object_kind="drawing",
                object_id="DRW-0029",
                revision=4,
                reason="repair_amend: operator authorized rev4->rev5 repair",
                expires_at=(NOW + timedelta(hours=2)).isoformat(),
                authorization="operator@2026-11-28:repair-drw29-r4",
            ),
            at=NOW - timedelta(minutes=5),
        ),
        *override_events,
    ]
    return events, rev4, rev5


class BudgetAuthority(unittest.TestCase):
    """DRW-0041/T01 (EP-01 / W-01): authoritative amend budget reader validates PRD authorization itself."""

    def test_invalid_capability_ref_does_not_raise_budget(self) -> None:
        invalid_overrides = [
            _event(
                8,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "supervisor@fake:raise-budget",
                    "reason": "spoofed non-operator budget raise",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 9},
                },
                at=NOW - timedelta(minutes=2),
            ),
        ]
        events, rev4, rev5 = _exhausted_repair_events(override_events=invalid_overrides)
        ordered = supervisor_authority._ordered_events(events, now=NOW)
        reader = getattr(
            supervisor_authority,
            "effective_amend_budget",
            supervisor_authority._effective_amend_budget,
        )
        authority_budget = reader(ordered, "DRW-0029")
        converge_budget = supervisor_converge.ConvergenceAuthorityGate().amend_budget_state(
            events,
            drawing_id="DRW-0029",
            now=NOW,
        ).effective_budget

        self.assertEqual(converge_budget, supervisor_authority.DEFAULT_AMEND_BUDGET)
        self.assertEqual(
            authority_budget,
            supervisor_authority.DEFAULT_AMEND_BUDGET,
            f"invalid capability_ref must not raise amend budget (got {authority_budget})",
        )
        self.assertEqual(authority_budget, converge_budget)
        self.assertTrue(
            hasattr(supervisor_authority, "effective_amend_budget"),
            "supervisor_authority must expose public effective_amend_budget reader",
        )

        # AuthorityPolicy.evaluate(ACTION_REPAIR_AMEND) must also enforce the same trusted budget directly
        # without requiring callers to sanitize/rewrite events beforehand.
        dec = supervisor_authority.AuthorityPolicy().evaluate(
            supervisor_authority.AuthorityRequest(
                action=supervisor_authority.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="4th repair must still hit BLOCK_AMEND_BUDGET under invalid override",
                authorization="operator@2026-11-28:repair-drw29-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4,
                candidate_drawing=rev5,
            ),
            events=events,
            now=NOW,
        )
        self.assertFalse(dec.allowed)
        self.assertEqual(dec.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(dec.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertIsNotNone(dec.capability_denied)
        self.assertIsNotNone(dec.task_blocked)

    def test_valid_operator_capability_still_raises_budget(self) -> None:
        valid_overrides = [
            _event(
                8,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:raise-amend-budget",
                    "reason": "operator extends repair budget to 5",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 5},
                },
                at=NOW - timedelta(minutes=2),
            ),
        ]
        events, rev4, rev5 = _exhausted_repair_events(override_events=valid_overrides)
        ordered = supervisor_authority._ordered_events(events, now=NOW)

        self.assertIs(
            supervisor_authority._effective_amend_budget,
            supervisor_authority.effective_amend_budget,
        )
        authority_budget = supervisor_authority.effective_amend_budget(ordered, "DRW-0029")
        authority_budget_with_now = supervisor_authority.effective_amend_budget(events, "DRW-0029", now=NOW)
        converge_budget = supervisor_converge.ConvergenceAuthorityGate().amend_budget_state(
            events,
            drawing_id="DRW-0029",
            now=NOW,
        ).effective_budget

        self.assertEqual(authority_budget, 5)
        self.assertEqual(authority_budget_with_now, 5)
        self.assertEqual(converge_budget, 5)

        dec = supervisor_authority.AuthorityPolicy().evaluate(
            supervisor_authority.AuthorityRequest(
                action=supervisor_authority.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="4th repair allowed under valid operator@ override",
                authorization="operator@2026-11-28:repair-drw29-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4,
                candidate_drawing=rev5,
            ),
            events=events,
            now=NOW,
        )
        self.assertTrue(dec.allowed, dec)
        self.assertIsNone(dec.blocked_code)

    def test_invalid_override_variants_and_reverse_spoof_ignored(self) -> None:
        common_bad_refs: list[Any] = [
            "",
            "   ",
            None,
            123,
            "manual-override",
            "supervisor@2026-11-28:self-raise",
            "operator@2026-11-28",
            "operator@2026-11-28: leading-space",
            "operator@2026-11-28:ok\nextra",
        ]
        strict_authority_bad_refs: list[str] = [
            "operator@2026-11-28:ok\rextra",
            "operator@2026-11-28:ok\0extra",
            " operator@2026-11-28:leading-space",
        ]
        gate = supervisor_converge.ConvergenceAuthorityGate()
        for idx, bad_ref in enumerate(common_bad_refs, start=10):
            with self.subTest(bad_ref=bad_ref):
                ev = _event(
                    idx,
                    "operator.override",
                    SUPERVISOR_ACTOR,
                    {"kind": "drawing", "id": "DRW-0029"},
                    {
                        "capability_ref": bad_ref,
                        "reason": "spoofed override",
                        "scope": {"drawing_id": "DRW-0029", "amend_budget": 9},
                    },
                    at=NOW - timedelta(minutes=1),
                )
                self.assertEqual(
                    supervisor_authority.effective_amend_budget([ev], "DRW-0029", now=NOW),
                    supervisor_authority.DEFAULT_AMEND_BUDGET,
                )
                self.assertEqual(
                    gate.amend_budget_state([ev], drawing_id="DRW-0029", now=NOW).effective_budget,
                    supervisor_authority.DEFAULT_AMEND_BUDGET,
                )
        for idx, bad_ref in enumerate(strict_authority_bad_refs, start=30):
            with self.subTest(strict_bad_ref=bad_ref):
                ev = _event(
                    idx,
                    "operator.override",
                    SUPERVISOR_ACTOR,
                    {"kind": "drawing", "id": "DRW-0029"},
                    {
                        "capability_ref": bad_ref,
                        "reason": "control char or padded override",
                        "scope": {"drawing_id": "DRW-0029", "amend_budget": 9},
                    },
                    at=NOW - timedelta(minutes=1),
                )
                self.assertEqual(
                    supervisor_authority.effective_amend_budget([ev], "DRW-0029", now=NOW),
                    supervisor_authority.DEFAULT_AMEND_BUDGET,
                )

        # Earlier valid override (5) is preserved when followed by an invalid override trying to raise (9) or lower (1),
        # an unauthorized worker-role override, a future-dated valid override, a bool/zero budget, or another drawing.
        mixed_events = [
            _event(
                2,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:valid-raise",
                    "reason": "valid raise to 5",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 5},
                },
                at=NOW - timedelta(minutes=5),
            ),
            _event(
                1,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:older-raise",
                    "reason": "older seq=1 raise to 4 passed after seq=2",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 4},
                },
                at=NOW - timedelta(minutes=6),
            ),
            _event(
                3,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "supervisor@fake:lower-budget",
                    "reason": "reverse spoof lowering budget to 1",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 1},
                },
                at=NOW - timedelta(minutes=4),
            ),
            _event(
                4,
                "operator.override",
                {"id": "codist.worker", "role": "worker"},
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:forged-worker-actor",
                    "reason": "unauthorized actor role",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 8},
                },
                at=NOW - timedelta(minutes=3),
            ),
            _event(
                5,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0030"},
                {
                    "capability_ref": "operator@2026-11-28:other-drawing",
                    "reason": "other drawing override",
                    "scope": {"drawing_id": "DRW-0030", "amend_budget": 7},
                },
                at=NOW - timedelta(minutes=2),
            ),
            _event(
                6,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:bool-budget",
                    "reason": "bool must not pass as int",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": True},
                },
                at=NOW - timedelta(minutes=1),
            ),
            _event(
                7,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:future-raise",
                    "reason": "future event invisible at NOW",
                    "scope": {"drawing_id": "DRW-0029", "amend_budget": 11},
                },
                at=NOW + timedelta(minutes=10),
            ),
        ]
        self.assertEqual(supervisor_authority.effective_amend_budget(mixed_events, "DRW-0029", now=NOW), 5)
        self.assertEqual(gate.amend_budget_state(mixed_events, drawing_id="DRW-0029", now=NOW).effective_budget, 5)
        # Wildcard drawing_id="*" applies to any valid drawing_id.
        wildcard = [
            _event(
                1,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "system", "id": "supervisor"},
                {
                    "capability_ref": "operator@2026-11-28:global-budget",
                    "reason": "wildcard budget",
                    "scope": {"drawing_id": "*", "amend_budget": 6},
                },
                at=NOW - timedelta(minutes=1),
            )
        ]
        self.assertEqual(supervisor_authority.effective_amend_budget(wildcard, "DRW-0041", now=NOW), 6)
        self.assertEqual(gate.amend_budget_state(wildcard, drawing_id="DRW-0041", now=NOW).effective_budget, 6)

    def test_invalid_inputs_fail_closed_with_field_out_of_range(self) -> None:
        # W-01 negative: invalid drawing_id, non-sequence events, and naive clock all raise E_FIELD_OUT_OF_RANGE.
        for bad_drawing_id in ("", "   ", "INVALID", "DRW-0029/T01", "DRW-0029\n"):
            with self.subTest(bad_drawing_id=bad_drawing_id):
                with self.assertRaises(supervisor_authority.AuthorityError) as ctx:
                    supervisor_authority.effective_amend_budget([], bad_drawing_id)
                self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(ctx.exception.kind, "input_error")

        for bad_events in ("not-a-seq", {"seq": 1}, 123):
            with self.subTest(bad_events=bad_events):
                with self.assertRaises(supervisor_authority.AuthorityError) as ctx:
                    supervisor_authority.effective_amend_budget(bad_events, "DRW-0029")  # type: ignore[arg-type]
                self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(ctx.exception.kind, "input_error")

        with self.assertRaises(supervisor_authority.AuthorityError) as naive_ctx:
            supervisor_authority.effective_amend_budget([], "DRW-0029", now=datetime(2026, 11, 28, 21, 0, 0))
        self.assertEqual(naive_ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(naive_ctx.exception.kind, "input_error")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
