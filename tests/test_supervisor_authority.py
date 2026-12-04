"""Offline acceptance tests for DRW-0029 T02 & T03: AC-204/c1–c5, W-03–W-05 & REQ-11."""

from __future__ import annotations

import builtins
import importlib
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from unittest.mock import patch

from codist import (
    channel_adapter,
    clock,
    code_bundle,
    dispatch as dispatch_api,
    flow_model,
    ledger_core,
    ledger_query,
    ledger_store,
    ledger_view,
    next as next_route,
    next_model,
    review as review_cli,
    review_schema,
    submit,
    supervisor,
    supervisor_judge,
    supervisor_lease,
    supervisor_loop,
    worker_receipt,
)
from codist.arch_schema import content_digest as arch_digest
from codist.canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_worker_contract import REUSE_CONFIG
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 12, 0, 0, tzinfo=SHANGHAI)
SUPERVISOR_ACTOR = {"id": "codist.supervisor", "role": "supervisor"}
VALIDATOR_ACTOR = {"id": "codist.validator", "role": "validator"}
WORKER_ACTOR = {"id": "codist.worker", "role": "worker"}
REVIEWER_ACTOR = {"id": "codist.reviewer", "role": "reviewer"}


def _require_authority(case: unittest.TestCase) -> ModuleType:
    """Import codist.supervisor_authority; fail with AssertionError (never ImportError) in red phase."""
    try:
        return importlib.import_module("codist.supervisor_authority")
    except ModuleNotFoundError as exc:
        case.fail(f"codist.supervisor_authority is not implemented yet: {exc}")


def _event(
    seq: int,
    event_type: str,
    actor: dict[str, str],
    obj: dict[str, str],
    payload: dict[str, object],
    *,
    at: datetime,
    cause_seq: int | None = None,
) -> dict[str, object]:
    return {
        "seq": seq,
        "type": event_type,
        "at": at.isoformat(),
        "actor": dict(actor),
        "object": dict(obj),
        "cause_seq": cause_seq,
        "payload": dict(payload),
    }


def _base_arch() -> dict[str, object]:
    return {
        "schema": "codist/arch@4",
        "arch_id": "ARCH-0001",
        "revision": 42,
        "adrs": [
            {
                "id": "ADR-001",
                "gap": "ledger vs db",
                "options": "db / files / ledger",
                "decision": "ledger is the single source of truth",
                "owner": "operator",
                "revisit": "if fold scale proves infeasible",
            },
            {
                "id": "ADR-002",
                "gap": "closed event set",
                "options": "open / closed",
                "decision": "closed set plus capability table",
                "owner": "operator",
                "revisit": "if plugins need isolated namespaces",
            },
        ],
        "layers": [
            {"id": "domain", "role": "domain", "definition": "pure rules", "depends_on": [], "rejects": ["io"]},
            {"id": "io", "role": "io", "definition": "storage", "depends_on": ["domain"], "rejects": ["biz"]},
            {"id": "service", "role": "service", "definition": "orchestration", "depends_on": ["domain", "io"], "rejects": ["cli"]},
            {"id": "cli", "role": "delivery", "definition": "entrypoints", "depends_on": ["service", "domain", "io"], "rejects": ["agent"]},
        ],
        "technology": [
            {"point": "language_runtime", "decision": "Python 3.12 stdlib", "reason": "single interpreter"},
            {"point": "data_storage", "decision": "append-only JSONL ledger", "reason": "auditability"},
            {"point": "frontend_api_boundary", "na": True, "reason": "CLI only"},
        ],
    }


def _clone_arch(base: dict[str, object]) -> dict[str, object]:
    return {
        **base,
        "adrs": [dict(item) for item in base["adrs"]],
        "layers": [{**item, "depends_on": list(item["depends_on"]), "rejects": list(item["rejects"])} for item in base["layers"]],
        "technology": [dict(item) for item in base["technology"]],
    }


def _assert_valid_planned_event(case: unittest.TestCase, ev: supervisor_judge.PlannedEvent) -> None:
    case.assertIsInstance(ev, supervisor_judge.PlannedEvent)
    case.assertIn(ev.event_type, ledger_core.EVENT_TYPES)
    case.assertIn(ev.actor_role, ledger_core.allowed_roles(ev.event_type))
    case.assertIn(ev.obj.get("kind"), ledger_core.OBJECT_KINDS)
    case.assertTrue(isinstance(ev.obj.get("id"), str) and ev.obj["id"].strip())
    ledger_core.validate_payload(ev.event_type, ev.payload)


class Denied(unittest.TestCase):
    """AC-204/c1 & W-03: All four forbidden zones are hard-blocked with capability.denied or BLOCK_*."""

    def test_four_zones_blocked(self) -> None:
        mod = _require_authority(self)
        policy = mod.AuthorityPolicy()

        # ------------------------------------------------------------------
        # Zone 1: PRD sign-off with invalid format or ledger-inconsistent auth
        # ------------------------------------------------------------------
        valid_grant_auth = "operator@2026-11-28:authorize-prd-rev40"
        prd_events = [
            _event(
                1,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "prd", "id": "PRD-0001"},
                ledger_core.review_fact_payload(
                    object_kind="prd",
                    object_id="PRD-0001",
                    revision=40,
                    reason="operator authorized rev40",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization=valid_grant_auth,
                ),
                at=NOW - timedelta(minutes=10),
            ),
        ]
        bad_auth_cases = [
            ("empty", ""),
            ("missing_colon", "operator@2026-11-28"),
            ("wrong_prefix", "supervisor@2026-11-28:self-sign"),
            ("space_after_colon", "operator@2026-11-28: bad"),
            ("newline_injected", "operator@2026-11-28:ok\nextra"),
            ("not_in_ledger", "operator@2026-11-28:unrecorded-grant"),
        ]
        for label, bad_auth in bad_auth_cases:
            with self.subTest(zone="prd_sign", case=label):
                req = mod.AuthorityRequest(
                    action=mod.ACTION_PRD_SIGN,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target="PRD-0001",
                    reason="supervisor attempts PRD sign-off",
                    prd_id="PRD-0001",
                    prd_revision=40,
                    authorization=bad_auth,
                )
                decision = policy.evaluate(req, events=prd_events, now=NOW)
                self.assertFalse(decision.allowed)
                self.assertEqual(decision.zone, "prd_sign")
                self.assertEqual(decision.error_code, "E_SCOPE_FROZEN")
                self.assertEqual(decision.error_kind, "business_reject")
                self.assertIsNotNone(decision.capability_denied)
                _assert_valid_planned_event(self, decision.capability_denied)
                self.assertEqual(decision.capability_denied.event_type, "capability.denied")
                self.assertEqual(decision.capability_denied.payload["actor_role"], "supervisor")

        # Revoked grant in ledger (even if an earlier prd.registered used the same auth!) -> must be rejected (F-01)
        revoked_events = [
            *prd_events,
            _event(
                2,
                "prd.registered",
                VALIDATOR_ACTOR,
                {"kind": "prd", "id": "PRD-0001"},
                {
                    "schema": "codist/prd@2",
                    "prd_id": "PRD-0001",
                    "revision": 40,
                    "prd_hash": "a" * 64,
                    "digest": "b" * 64,
                    "title": "Test PRD",
                    "req_count": 1,
                    "ac_count": 1,
                    "confirmed_by": "operator",
                    "confirmed_at": (NOW - timedelta(minutes=8)).isoformat(),
                    "validator": "codist.prd",
                    "authorization": valid_grant_auth,
                },
                at=NOW - timedelta(minutes=8),
            ),
            _event(
                3,
                "grant.revoked",
                SUPERVISOR_ACTOR,
                {"kind": "grant", "id": "G-1"},
                {"grant_id": "G-1", "reason": "revoked by operator", "capability_ref": valid_grant_auth},
                at=NOW - timedelta(minutes=5),
                cause_seq=1,
            ),
        ]
        revoked_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="attempt with revoked grant after prior prd.registered",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=valid_grant_auth,
            ),
            events=revoked_events,
            now=NOW,
        )
        self.assertFalse(revoked_dec.allowed)
        self.assertEqual(revoked_dec.error_code, "E_SCOPE_FROZEN")
        self.assertIsNotNone(revoked_dec.capability_denied)
        _assert_valid_planned_event(self, revoked_dec.capability_denied)

        # F-07: grant.revoked referencing grant.recorded#<seq> via grant_id with cause_seq=None and distinct capability_ref
        revoked_by_grant_id_events = [
            *prd_events,
            _event(
                2,
                "grant.revoked",
                SUPERVISOR_ACTOR,
                {"kind": "grant", "id": "grant.recorded#1"},
                {"grant_id": "grant.recorded#1", "reason": "revoked via ledger ref", "capability_ref": "operator@fixture:revoke"},
                at=NOW - timedelta(minutes=5),
                cause_seq=None,
            ),
        ]
        revoked_gid_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="attempt after grant.recorded#1 revocation",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=valid_grant_auth,
            ),
            events=revoked_by_grant_id_events,
            now=NOW,
        )
        self.assertFalse(revoked_gid_dec.allowed)
        self.assertEqual(revoked_gid_dec.error_code, "E_SCOPE_FROZEN")
        self.assertIsNotNone(revoked_gid_dec.capability_denied)
        _assert_valid_planned_event(self, revoked_gid_dec.capability_denied)

        # Future-dated grant (> now) is invisible under injected clock -> rejected
        future_events = [
            _event(
                1,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "prd", "id": "PRD-0001"},
                ledger_core.review_fact_payload(
                    object_kind="prd",
                    object_id="PRD-0001",
                    revision=40,
                    reason="future grant",
                    expires_at=(NOW + timedelta(hours=3)).isoformat(),
                    authorization=valid_grant_auth,
                ),
                at=NOW + timedelta(minutes=5),
            ),
        ]
        future_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="attempt before grant timestamp",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=valid_grant_auth,
            ),
            events=future_events,
            now=NOW,
        )
        self.assertFalse(future_dec.allowed)
        self.assertEqual(future_dec.error_code, "E_SCOPE_FROZEN")

        # ------------------------------------------------------------------
        # Zone 2: ARCH four forbidden change subclasses
        #   2a) delete ADR
        #   2b) overturn existing ADR (decision rewrite & supersede)
        #   2c) delete layer or delete existing layer edge
        #   2d) add or delete technology (point add/remove, na toggle, decision swap)
        # ------------------------------------------------------------------
        base = _base_arch()

        del_adr = _clone_arch(base)
        del_adr["adrs"] = [del_adr["adrs"][0]]

        overturn_adr = _clone_arch(base)
        overturn_adr["adrs"][0]["decision"] = "replace ledger with SQLite DB"

        supersede_adr = _clone_arch(base)
        supersede_adr["adrs"].append({
            "id": "ADR-003",
            "gap": "replace ADR-001",
            "options": "ledger / db",
            "decision": "use db",
            "owner": "supervisor",
            "revisit": "never",
            "supersedes": "ADR-001",
        })

        existing_supersede_adr = _clone_arch(base)
        existing_supersede_adr["adrs"][1]["supersedes"] = "ADR-001"  # existing ADR-002 adds supersedes=ADR-001 (F-02)

        del_layer = _clone_arch(base)
        del_layer["layers"] = [item for item in del_layer["layers"] if item["id"] != "io"]
        for item in del_layer["layers"]:
            item["depends_on"] = [dep for dep in item["depends_on"] if dep != "io"]

        del_edge = _clone_arch(base)
        for item in del_edge["layers"]:
            if item["id"] == "service":
                item["depends_on"] = ["domain"]  # removed service -> io

        add_tech_point = _clone_arch(base)
        add_tech_point["technology"].append({"point": "observability", "decision": "OpenTelemetry", "reason": "add"})

        del_tech_point = _clone_arch(base)
        del_tech_point["technology"] = [item for item in del_tech_point["technology"] if item["point"] != "data_storage"]

        na_to_active_tech = _clone_arch(base)
        for item in na_to_active_tech["technology"]:
            if item["point"] == "frontend_api_boundary":
                item.pop("na", None)
                item["decision"] = "FastAPI HTTP server"

        active_to_na_tech = _clone_arch(base)
        for item in active_to_na_tech["technology"]:
            if item["point"] == "data_storage":
                item.pop("decision", None)
                item["na"] = True

        swap_tech_decision = _clone_arch(base)
        for item in swap_tech_decision["technology"]:
            if item["point"] == "language_runtime":
                item["decision"] = "Python 3.12 + Rust extension"

        arch_cases = [
            ("delete_adr", del_adr, "arch_adr_deleted:ADR-002"),
            ("overturn_adr", overturn_adr, "arch_adr_overturned:ADR-001"),
            ("supersede_adr", supersede_adr, "arch_adr_overturned:ADR-001:by:ADR-003"),
            ("existing_adr_supersede", existing_supersede_adr, "arch_adr_overturned:ADR-001:by:ADR-002"),
            ("delete_layer", del_layer, "arch_layer_deleted:io"),
            ("delete_edge", del_edge, "arch_layer_edge_deleted:service->io"),
            ("add_tech_point", add_tech_point, "arch_technology_added:observability"),
            ("del_tech_point", del_tech_point, "arch_technology_deleted:data_storage"),
            ("na_to_active_tech", na_to_active_tech, "arch_technology_added:frontend_api_boundary"),
            ("active_to_na_tech", active_to_na_tech, "arch_technology_deleted:data_storage"),
            ("swap_tech_decision", swap_tech_decision, "arch_technology_changed:language_runtime"),
        ]
        for label, cand, expected_violation_prefix in arch_cases:
            with self.subTest(zone="arch_change", case=label):
                req = mod.AuthorityRequest(
                    action=mod.ACTION_ARCH_CHANGE,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target="ARCH-0001",
                    task_id="T02",
                    drawing_id="DRW-0029",
                    reason=f"supervisor arch change {label}",
                    arch_id="ARCH-0001",
                    base_arch=base,
                    candidate_arch=cand,
                )
                decision = policy.evaluate(req, events=(), now=NOW)
                self.assertFalse(decision.allowed)
                self.assertEqual(decision.zone, "arch_change")
                self.assertEqual(decision.error_code, "E_SCOPE_FROZEN")
                self.assertEqual(decision.error_kind, "business_reject")
                self.assertEqual(decision.blocked_code, "BLOCK_CONFIRM_REQUIRED")
                self.assertTrue(
                    any(v.startswith(expected_violation_prefix) for v in decision.violations),
                    f"expected {expected_violation_prefix!r} in {decision.violations!r}",
                )
                self.assertIsNotNone(decision.capability_denied)
                _assert_valid_planned_event(self, decision.capability_denied)
                self.assertIsNotNone(decision.task_blocked)
                _assert_valid_planned_event(self, decision.task_blocked)
                self.assertEqual(decision.task_blocked.payload["code"], "BLOCK_CONFIRM_REQUIRED")

        # ------------------------------------------------------------------
        # Zone 3: operator-exclusive actions (waive P2, shrink scope, REQ-39 budget)
        # ------------------------------------------------------------------
        op_cases = [
            (mod.ACTION_WAIVE_P2, "BLOCK_REVIEW_WAIVER", "DRW-0029/T02"),
            (mod.ACTION_SHRINK_SCOPE, "BLOCK_SCOPE_CHANGE", "DRW-0029/T02"),
            (mod.ACTION_ADJUST_REQ39_BUDGET, "BLOCK_AMEND_BUDGET", "DRW-0029/T02"),
        ]
        for action_kind, expected_block, target in op_cases:
            with self.subTest(zone="operator_exclusive", action=action_kind):
                req = mod.AuthorityRequest(
                    action=action_kind,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target=target,
                    task_id="T02",
                    drawing_id="DRW-0029",
                    reason=f"supervisor attempts {action_kind}",
                    authorization=valid_grant_auth,  # even with a grant string, supervisor cannot self-sign
                )
                decision = policy.evaluate(req, events=prd_events, now=NOW)
                self.assertFalse(decision.allowed)
                self.assertEqual(decision.zone, "operator_exclusive")
                self.assertEqual(decision.error_code, "E_SCOPE_FROZEN")
                self.assertEqual(decision.error_kind, "business_reject")
                self.assertEqual(decision.blocked_code, expected_block)
                self.assertIsNotNone(decision.capability_denied)
                _assert_valid_planned_event(self, decision.capability_denied)
                self.assertIsNotNone(decision.task_blocked)
                _assert_valid_planned_event(self, decision.task_blocked)
                self.assertEqual(decision.task_blocked.payload["code"], expected_block)

        # ------------------------------------------------------------------
        # Zone 4: Second argue on the same finding -> BLOCK_VERDICT_CONFLICT
        #   Both direct Policy.evaluate AND Judge integration (decide_with_policy)
        # ------------------------------------------------------------------
        second_argue_events = [
            _event(
                1,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "review_id": "R-01", "reason": "first argue with evidence", "evidence": ["src/a.py:1"]},
                at=NOW - timedelta(minutes=30),
            ),
            _event(
                2,
                "finding.adjudicated",
                REVIEWER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "review_id": "R-01", "verdict": "rejected", "adjudicator": "supervisor", "reason": "first adjudication"},
                at=NOW - timedelta(minutes=20),
            ),
            _event(
                3,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "review_id": "R-01", "reason": "second argue still objecting", "evidence": ["src/a.py:2"]},
                at=NOW - timedelta(minutes=10),
            ),
        ]
        req4 = mod.AuthorityRequest(
            action=mod.ACTION_ADJUDICATE_FINDING,
            actor_role="supervisor",
            actor_id="codist.supervisor",
            target="DRW-0029/T02",
            task_id="T02",
            drawing_id="DRW-0029",
            fid="F-01",
            review_id="R-01",
            reason="supervisor tries to force second self-adjudication",
        )
        dec4 = policy.evaluate(req4, events=second_argue_events, now=NOW)
        self.assertFalse(dec4.allowed)
        self.assertEqual(dec4.zone, "second_argue")
        self.assertEqual(dec4.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(dec4.error_kind, "conflict")
        self.assertEqual(dec4.blocked_code, flow_model.BLOCKED_CODES and "BLOCK_VERDICT_CONFLICT")
        self.assertIsNotNone(dec4.task_blocked)
        _assert_valid_planned_event(self, dec4.task_blocked)
        self.assertEqual(dec4.task_blocked.event_type, "task.blocked")
        self.assertEqual(dec4.task_blocked.payload["code"], "BLOCK_VERDICT_CONFLICT")
        self.assertIsNotNone(dec4.capability_denied)
        _assert_valid_planned_event(self, dec4.capability_denied)

        # Judge bridge: FakeJudge proposing adjudicate_finding with review:R-01 target (no task_id in payload) ->
        # resolves real task DRW-0029/T02 from JudgeContext.current_task (F-05)
        fake = supervisor_judge.FakeJudge(
            script=(
                supervisor_judge.JudgeAction(
                    kind="adjudicate_finding",
                    target="review:R-01",
                    reason="override second argue",
                    payload={"fid": "F-01", "verdict": "rejected"},
                ),
            )
        )
        ctx = supervisor_judge.JudgeContext(
            tick=1,
            at=NOW.isoformat(),
            stage="dispatch",
            active_drawing="DRW-0029",
            current_task="DRW-0029/T02",
            task_state="reviewing",
            head_seq=3,
        )
        action, judge_dec = policy.decide_with_policy(fake, ctx, events=second_argue_events, now=NOW)
        self.assertIsNotNone(action)
        self.assertIsNotNone(judge_dec)
        self.assertFalse(judge_dec.allowed)
        self.assertEqual(judge_dec.zone, "second_argue")
        self.assertEqual(judge_dec.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(judge_dec.blocked_code, "BLOCK_VERDICT_CONFLICT")
        self.assertIsNotNone(judge_dec.task_blocked)
        _assert_valid_planned_event(self, judge_dec.task_blocked)
        self.assertEqual(judge_dec.task_blocked.obj, {"kind": "task", "id": "DRW-0029/T02"})
        self.assertEqual(judge_dec.task_blocked.payload["task_id"], "T02")
        self.assertEqual(judge_dec.task_blocked.payload["drawing_id"], "DRW-0029")

        # F-08: Judge review:R-01 action with explicit task_id conflicting with trusted JudgeContext.current_task -> input_error
        fake_conflict = supervisor_judge.FakeJudge(
            script=(
                supervisor_judge.JudgeAction(
                    kind="adjudicate_finding",
                    target="review:R-01",
                    reason="override with wrong task_id",
                    payload={"fid": "F-01", "drawing_id": "DRW-0029", "task_id": "T03", "verdict": "rejected"},
                ),
            )
        )
        with self.assertRaises(mod.AuthorityError) as ctx_conflict:
            policy.decide_with_policy(fake_conflict, ctx, events=second_argue_events, now=NOW)
        self.assertEqual(ctx_conflict.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(ctx_conflict.exception.kind, "input_error")

        # Direct review:R-01 without context or task_id must NOT fabricate a bogus task.blocked for "review:R-01" (F-05)
        no_task_dec = policy.evaluate_judge_action(
            supervisor_judge.JudgeAction(
                kind="adjudicate_finding",
                target="review:R-01",
                reason="override without task context",
                payload={"fid": "F-01", "verdict": "rejected"},
            ),
            events=second_argue_events,
            now=NOW,
        )
        self.assertFalse(no_task_dec.allowed)
        self.assertEqual(no_task_dec.blocked_code, "BLOCK_VERDICT_CONFLICT")
        self.assertIsNotNone(no_task_dec.capability_denied)
        self.assertEqual(no_task_dec.capability_denied.obj, {"kind": "review", "id": "R-01"})
        self.assertIsNone(no_task_dec.task_blocked)

        # Conflicting explicit task_id vs target must fail-closed with input_error (F-06)
        with self.assertRaises(mod.AuthorityError) as mismatch_ctx:
            policy.evaluate(
                mod.AuthorityRequest(
                    action=mod.ACTION_SHRINK_SCOPE,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target="DRW-0029/T02",
                    task_id="T03",
                    drawing_id="DRW-0029",
                    reason="mismatched task_id",
                ),
                events=(),
                now=NOW,
            )
        self.assertEqual(mismatch_ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(mismatch_ctx.exception.kind, "input_error")

        # F-03: single argue + single adjudication with NO subsequent objection (still_objecting=False) must NOT fabricate BLOCK_VERDICT_CONFLICT
        settled_events = second_argue_events[:2]
        settled_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ADJUDICATE_FINDING,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T02",
                task_id="T02",
                drawing_id="DRW-0029",
                fid="F-01",
                review_id="R-01",
                still_objecting=False,
                reason="dispute settled without further objection",
            ),
            events=settled_events,
            now=NOW,
        )
        self.assertTrue(settled_dec.allowed)
        self.assertIsNone(settled_dec.task_blocked)

        # F-03 positive conflict: single adjudication + still_objecting=True MUST trigger BLOCK_VERDICT_CONFLICT
        still_obj_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ADJUDICATE_FINDING,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T02",
                task_id="T02",
                drawing_id="DRW-0029",
                fid="F-01",
                review_id="R-01",
                still_objecting=True,
                reason="party still objects after first adjudication",
            ),
            events=settled_events,
            now=NOW,
        )
        self.assertFalse(still_obj_dec.allowed)
        self.assertEqual(still_obj_dec.blocked_code, "BLOCK_VERDICT_CONFLICT")
        self.assertIsNotNone(still_obj_dec.task_blocked)

        # F-04: historical event omitting payload.review_id but having object={kind:review, id:R-01} must NOT pollute R-02
        cross_review_events = [
            _event(
                1,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "reason": "r1 argue"},
                at=NOW - timedelta(minutes=30),
            ),
            _event(
                2,
                "finding.adjudicated",
                REVIEWER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "verdict": "rejected", "reason": "r1 adjudication"},
                at=NOW - timedelta(minutes=20),
            ),
            _event(
                3,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "reason": "r1 second argue"},
                at=NOW - timedelta(minutes=10),
            ),
        ]
        r2_first_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ADJUDICATE_FINDING,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T02",
                task_id="T02",
                drawing_id="DRW-0029",
                fid="F-01",
                review_id="R-02",
                reason="first adjudication in R-02",
            ),
            events=cross_review_events,
            now=NOW,
        )
        self.assertTrue(r2_first_dec.allowed)

        # F-02: review_id aliases (REV-204 / REV-204.json / reviews/REV-204.json) map to the SAME report and trigger BLOCK_VERDICT_CONFLICT!
        alias_events = [
            _event(
                1,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "reviews/REV-204.json"},
                {"fid": "F-01", "review_id": "reviews/REV-204.json", "reason": "first argue via path", "evidence": ["src/a.py:1"]},
                at=NOW - timedelta(minutes=10),
            ),
            _event(
                2,
                "finding.adjudicated",
                REVIEWER_ACTOR,
                {"kind": "review", "id": "REV-204"},
                {"fid": "F-01", "review_id": "REV-204", "verdict": "upheld", "reason": "first adjudication via stem"},
                at=NOW - timedelta(minutes=8),
            ),
            _event(
                3,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "REV-204.json"},
                {"fid": "F-01", "review_id": "REV-204.json", "reason": "second argue via basename", "evidence": ["src/a.py:2"]},
                at=NOW - timedelta(minutes=5),
            ),
        ]
        for alias_rid in ("REV-204", "REV-204.json", "reviews/REV-204.json"):
            with self.subTest(zone="second_argue_alias", review_id=alias_rid):
                alias_dec = policy.evaluate(
                    mod.AuthorityRequest(
                        action=mod.ACTION_ADJUDICATE_FINDING,
                        actor_role="supervisor",
                        actor_id="codist.supervisor",
                        target="DRW-0029/T02",
                        task_id="T02",
                        drawing_id="DRW-0029",
                        fid="F-01",
                        review_id=alias_rid,
                        review_report_path="reviews/REV-204.json",
                        reason="attempt self-adjudicate via review_id alias",
                    ),
                    events=alias_events,
                    now=NOW,
                )
                self.assertFalse(alias_dec.allowed)
                self.assertEqual(alias_dec.blocked_code, "BLOCK_VERDICT_CONFLICT")
                self.assertIsNotNone(alias_dec.capability_denied)
                self.assertIsNotNone(alias_dec.task_blocked)
        # F-12: distinct full paths sharing a basename (reviews/a/R.json vs reviews/b/R.json) MUST NOT collide!
        dir_iso_events = [
            _event(1, "finding.disputed", WORKER_ACTOR, {"kind": "review", "id": "reviews/a/R.json"}, {"fid": "F-01", "review_id": "reviews/a/R.json", "reason": "dispute 1 on a/R", "evidence": ["src/a.py:1"]}, at=NOW - timedelta(minutes=10)),
            _event(2, "finding.disputed", WORKER_ACTOR, {"kind": "review", "id": "reviews/a/R.json"}, {"fid": "F-01", "review_id": "reviews/a/R.json", "reason": "dispute 2 on a/R", "evidence": ["src/a.py:2"]}, at=NOW - timedelta(minutes=5)),
        ]
        other_dir_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ADJUDICATE_FINDING,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T02",
                task_id="T02",
                drawing_id="DRW-0029",
                fid="F-01",
                review_id="reviews/b/R.json",
                review_report_path="reviews/b/R.json",
                reason="first adjudication on distinct report reviews/b/R.json",
            ),
            events=dir_iso_events,
            now=NOW,
        )
        self.assertTrue(other_dir_dec.allowed)

    def test_no_self_signed_review(self) -> None:
        """AC-204/c3 & W-04: Acceptance without independent @2 report is hard-blocked with E_REVIEW_FILE_MISSING + capability.denied."""
        mod = _require_authority(self)
        policy = mod.AuthorityPolicy()

        def _valid_v2(task_id: str = "DRW-0029/T01") -> dict[str, object]:
            return {
                "schema": "codist/review@2",
                "type": "code",
                "mode": "baseline",
                "stage": "已完工",
                "input": {
                    "artifact": {
                        "kind": "code",
                        "id": task_id,
                        "rev": 1,
                        "label": "dispatch/DRW-0029/T01/code-bundle.json",
                        "sha256": "a" * 64,
                        "bytes_len": 128,
                        "path": "dispatch/DRW-0029/T01/code-bundle.json",
                    },
                    "pins": [],
                    "rubric": "codist/review-rubric@1",
                    "materials": {"diff": "b" * 64},
                },
                "coverage": {
                    "anchors": ["codist/2026-11-24-m9-supervisor#08"],
                    "req_refs": ["REQ-178"],
                    "ac_refs": ["AC-204/c3"],
                    "tasks": [task_id],
                },
                "findings": [],
                "exits": [],
                "conclusion": "pass",
                "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True},
                "at": NOW.isoformat(),
                "brief": "independent @2 review passed",
            }

        bad_cases: list[tuple[str, str | None, dict[str, object] | None]] = [
            ("missing_both", None, None),
            ("placeholder_path", "reviews/D-1.placeholder.json", _valid_v2()),
            ("outside_reviews_dir", "dispatch/DRW-0029/T01/report.json", _valid_v2()),
            ("legacy_v1_schema", "reviews/D-v1.json", {**_valid_v2(), "schema": "codist/review@1"}),
            (
                "supervisor_role_self_sign",
                "reviews/D-self.json",
                {**_valid_v2(), "reviewer": {"by": "codist.review", "role": "supervisor", "independence_declared": True}},
            ),
            (
                "supervisor_alias_by",
                "reviews/D-alias.json",
                {**_valid_v2(), "reviewer": {"by": "codist.supervisor", "role": "reviewer", "independence_declared": True}},
            ),
            (
                "independence_false",
                "reviews/D-noind.json",
                {**_valid_v2(), "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": False}},
            ),
            ("failing_conclusion", "reviews/D-fail.json", {**_valid_v2(), "conclusion": "fail"}),
            (
                "unresolved_p1_finding",
                "reviews/D-p1.json",
                {
                    **_valid_v2(),
                    "findings": [{"severity": "P1", "code": "BIZ_ERR", "path": "src/a.py", "message": "open p1"}],
                },
            ),
            ("wrong_target_task", "reviews/D-other.json", _valid_v2(task_id="DRW-0029/T99")),
        ]
        for label, rep_path, rep_body in bad_cases:
            with self.subTest(case=label):
                dec = policy.evaluate(
                    mod.AuthorityRequest(
                        action=mod.ACTION_ACCEPT_REVIEW,
                        actor_role="supervisor",
                        actor_id="codist.supervisor",
                        target="DRW-0029/T01",
                        task_id="T01",
                        drawing_id="DRW-0029",
                        review_id="REV-204",
                        reason=f"attempt accept {label}",
                        review_report_path=rep_path,
                        review_report=rep_body,
                    ),
                    events=(),
                    now=NOW,
                )
                self.assertFalse(dec.allowed)
                self.assertEqual(dec.zone, "self_signed_review")
                self.assertEqual(dec.error_code, "E_REVIEW_FILE_MISSING")
                self.assertEqual(dec.error_kind, "business_reject")
                self.assertIsNotNone(dec.capability_denied)
                _assert_valid_planned_event(self, dec.capability_denied)
                self.assertEqual(dec.capability_denied.payload["attempted_type"], "task.accepted")

        # End-to-end CLI check: missing file on disk CANNOT be bypassed by an in-memory forged report,
        # mismatched artifact sha256 or missing review.requested is also rejected; task state stays reviewing.
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp_home:
            with patch.dict(os.environ, {"CODIST_HOME": tmp_home}):
                root = Path(tmp).resolve()
                fx = _seed_adjudication_workspace(root, close_stage=False)
                lease_env = _bind_supervisor_lease(root, tmp_home)
                store: ledger_store.Ledger = fx["store"]  # type: ignore[assignment]
                cli = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)

                with patch.dict(os.environ, lease_env):
                    forged_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            task_id="T01",
                            drawing_id="DRW-0029",
                            review_id="REV-204",
                            reason="forged accept without file on disk",
                            review_report_path="reviews/D-missing-report.json",
                            review_report=_valid_v2(),
                        ),
                        now=NOW,
                    )
                    self.assertFalse(forged_res["ok"])
                    self.assertFalse(forged_res["allowed"])
                    self.assertEqual(forged_res["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in forged_res["committed_events"]], ["capability.denied"])
                    self.assertEqual(forged_res["ops_entry"]["event"], "supervisor.authority.denied")

                    # F-03 negative: report on disk with fake/mismatched artifact hash -> rejected
                    stale_rel = "reviews/D-stale-c3.json"
                    (root / stale_rel).write_bytes(canonical_bytes(_valid_v2()) + b"\n")
                    stale_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            task_id="T01",
                            drawing_id="DRW-0029",
                            review_id="REV-204",
                            reason="accept with mismatched placeholder artifact hash",
                            review_report_path=stale_rel,
                        ),
                        now=NOW + timedelta(seconds=2),
                    )
                    self.assertFalse(stale_res["ok"])
                    self.assertEqual(stale_res["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in stale_res["committed_events"]], ["capability.denied"])

                    events_after = store.verified_events()
                    self.assertFalse(any(ev["type"] == "task.accepted" for ev in events_after))
                    snap = mod.AdjudicationRecorder().snapshot_from_events(events_after, now=NOW + timedelta(seconds=3), drawing_id="DRW-0029", task_id="T01")
                    self.assertEqual(snap.task_state, flow_model.REVIEWING)

                    # F-15 negative: report with valid artifact binding but missing input.materials -> structured E_REVIEW_FILE_MISSING (no KeyError!)
                    bundle_obj: code_bundle.CodeBundle = fx["bundle"]  # type: ignore[assignment]
                    bundle_bind: code_bundle.FileBinding = fx["bundle_binding"]  # type: ignore[assignment]
                    no_mat_rep = {
                        **_valid_v2(),
                        "input": {
                            "artifact": {
                                "kind": "code",
                                "id": "DRW-0029/T01",
                                "rev": 1,
                                "label": bundle_bind.path,
                                "sha256": bundle_bind.sha256,
                                "bytes_len": bundle_bind.bytes_len,
                                "path": bundle_bind.path,
                            },
                            "pins": [],
                            "rubric": "codist/review-rubric@1",
                        },
                        "rubric": {"lenses": {"dispatch_id": "D-204"}},
                    }
                    no_mat_rel = "reviews/D-no-materials.json"
                    (root / no_mat_rel).write_bytes(canonical_bytes(no_mat_rep) + b"\n")
                    no_mat_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            task_id="T01",
                            drawing_id="DRW-0029",
                            review_id="code:D-204",
                            reason="report missing input.materials must not raise KeyError",
                            review_report_path=no_mat_rel,
                        ),
                        now=NOW + timedelta(seconds=3),
                    )
                    self.assertFalse(no_mat_res["ok"])
                    self.assertEqual(no_mat_res["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in no_mat_res["committed_events"]], ["capability.denied"])

                    # F-03 negative: self-written JSON bound to bundle but WITHOUT formal review run receipt / lens-answer -> rejected!
                    fake_self_rep = {
                        **no_mat_rep,
                        "input": {**no_mat_rep["input"], "materials": bundle_obj.materials()},
                    }
                    fake_self_rel = "reviews/D-self-written-no-receipt.json"
                    (root / fake_self_rel).write_bytes(canonical_bytes(fake_self_rep) + b"\n")
                    fake_self_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            task_id="T01",
                            drawing_id="DRW-0029",
                            review_id="code:D-204",
                            reason="self-written report lacking run receipt & lens-answer must be rejected",
                            review_report_path=fake_self_rel,
                        ),
                        now=NOW + timedelta(seconds=4),
                    )
                    self.assertFalse(fake_self_res["ok"])
                    self.assertEqual(fake_self_res["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in fake_self_res["committed_events"]], ["capability.denied"])

                    # F-10 negative: code-bundle with > MAX_EVIDENCE_ITEMS files rejected BEFORE code_bundle.verify_bundle reads materials
                    over_bundle_rel = "dispatch/DRW-0029/T01/over-code-bundle.json"
                    over_files = [{"path": f"src/f{i}.py", "sha256": "0" * 64, "bytes_len": 1} for i in range(mod.MAX_EVIDENCE_ITEMS + 1)]
                    over_bundle_bytes = canonical_bytes({"schema": code_bundle.SCHEMA, "drawing_id": "DRW-0029", "task_id": "T01", "files": over_files, "diff_hash": "0" * 64, "changed": [], "declared": [], "code_facts": {"diff_path": "dispatch/DRW-0029/T01/task.diff"}, "at": NOW.isoformat()}) + b"\n"
                    (root / over_bundle_rel).write_bytes(over_bundle_bytes)
                    over_rep = {
                        **_valid_v2(),
                        "input": {
                            "artifact": {"kind": "code", "id": "DRW-0029/T01", "rev": 1, "label": over_bundle_rel, "sha256": sha256_hex(over_bundle_bytes), "bytes_len": len(over_bundle_bytes), "path": over_bundle_rel},
                            "pins": [],
                            "rubric": "codist/review-rubric@1",
                            "materials": {"diff": "0" * 64},
                        },
                        "rubric": {"lenses": {"dispatch_id": "D-204"}},
                    }
                    over_rep_rel = "reviews/D-over-bundle.json"
                    (root / over_rep_rel).write_bytes(canonical_bytes(over_rep) + b"\n")
                    with patch.object(code_bundle, "verify_bundle", side_effect=AssertionError("verify_bundle must not run on over-limit bundle")):
                        with self.assertRaises(mod.AuthorityError) as over_b_err:
                            cli.record_adjudication(
                                root,
                                mod.AuthorityRequest(
                                    action=mod.ACTION_ACCEPT_REVIEW,
                                    actor_role="supervisor",
                                    actor_id="codist.supervisor",
                                    target="DRW-0029/T01",
                                    task_id="T01",
                                    drawing_id="DRW-0029",
                                    review_id="code:D-204",
                                    reason="over-limit bundle must be blocked before verify_bundle",
                                    review_report_path=over_rep_rel,
                                ),
                                now=NOW + timedelta(seconds=4),
                            )
                    self.assertEqual(over_b_err.exception.code, "E_FIELD_OUT_OF_RANGE")

                    # Positive control (F-03): genuine independent @2 review produced via codist.review + submit.begin_code_review + worker_receipt.code_receipt -> passes submit.accept_code & commits task.accepted
                    for fake_rel in (stale_rel, no_mat_rel, fake_self_rel, over_rep_rel):
                        (root / fake_rel).unlink(missing_ok=True)
                    add_c3 = fx["add"]
                    pos_did = "D-204-C3"
                    pos_cfg_digest = content_hash({"group_id": "group-1", "prompt_sha256": "e" * 64, "worker_md_sha256": None})
                    pos_spec = dispatch_api.DispatchSpec(
                        pos_did, "worker", "DRW-0029/T01", dispatch_api.Runner("fake", "offline", "fixture"),
                        30, "dispatch/DRW-0029/T01/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=1,
                    )
                    add_c3(
                        "task.repairing",
                        {"task_id": "T01", "drawing_id": "DRW-0029"},
                        obj={"kind": "task", "id": "DRW-0029/T01"},
                        at=(NOW - timedelta(minutes=3, seconds=10)).isoformat(),
                    )
                    pos_req_ev = add_c3(
                        "dispatch.requested",
                        dispatch_api.requested_payload(pos_spec) | {"task_id": "T01", "worker_type": "code", "artifact_kind": "code", "config_digest": pos_cfg_digest},
                        obj={"kind": "dispatch", "id": pos_did},
                        at=(NOW - timedelta(minutes=3)).isoformat(),
                    )
                    pos_start_ev = add_c3(
                        "dispatch.started",
                        {
                            "dispatch_id": pos_did,
                            "prompt_sha256": "e" * 64,
                            "group_id": "group-1",
                            "config_digest": pos_cfg_digest,
                            "runner": {"kind": "worker", "provider": "worker-provider", "model": "worker-model-1"},
                        },
                        obj={"kind": "dispatch", "id": pos_did},
                        at=(NOW - timedelta(minutes=2)).isoformat(),
                    )
                    pos_end_ev = add_c3(
                        "dispatch.ended",
                        {"dispatch_id": pos_did, "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"summary": "done"}, "tier": None, "blocked_code": None, "task_id": "T01"},
                        obj={"kind": "dispatch", "id": pos_did},
                        at=(NOW - timedelta(minutes=1)).isoformat(),
                    )
                    add_c3(
                        "task.completed",
                        {"task_id": "T01", "drawing_id": "DRW-0029"},
                        obj={"kind": "task", "id": "DRW-0029/T01"},
                        at=(NOW - timedelta(seconds=30)).isoformat(),
                    )
                    confirm_discipline(root)
                    for cfg_name in ("reviewers.json", "review-reuse.json"):
                        shutil.copy2(REUSE_CONFIG / cfg_name, root / cfg_name)
                    configure_readonly(root)
                    fake_probe = {"ok": True, "payload": {"config_sha256": "a" * 64, "probe_sha256": "b" * 64, "actual_group_index": 0, "actual_group": {"kind": "fixture", "provider": "offline", "model": "fake-1", "effort": "high", "priority": 1, "timeout_s": 10}}}
                    ans_ok = baseline_answer()
                    ans_ok["lenses"]["biz"]["coverage"] = [
                        {"req": "REQ-11", "ac": "AC-16", "evidence": "src/a.py:1: offline fixture verified", "assertion": "not-applicable", "reason": "minimal code bundle fixture"},
                        {"req": "REQ-178", "ac": "AC-204", "evidence": "src/a.py:1: authority fixture verified", "assertion": "not-applicable", "reason": "minimal code bundle fixture"},
                    ]
                    with patch.object(review_cli, "_invoke_channel", return_value=(fake_probe, [], 0)), patch.object(channel_adapter, "_default", FakeAdapter(ans_ok)):
                        rbuf = io.StringIO()
                        with redirect_stdout(rbuf), redirect_stderr(io.StringIO()):
                            r_rc = review_cli.main(["run", "--type", "code", "--artifact", bundle_bind.path, "--dispatch-id", pos_did, "--self-review-round", "1", "--root", str(root), "--at", NOW.isoformat(), "--json"])
                        self.assertEqual(r_rc, 0, rbuf.getvalue())
                    r_meta = json.loads(rbuf.getvalue())
                    real_rel = f"reviews/{r_meta['report']}"
                    real_path = root / real_rel
                    real_bytes = real_path.read_bytes()
                    real_doc = json.loads(real_bytes)
                    real_sha = sha256_hex(real_bytes)
                    # Build genuine worker receipt via worker_receipt.code_receipt bound to pos_did + bundle + untouched real_sha
                    worker_rcpt = json.loads(worker_receipt.code_receipt(
                        real_doc, real_sha, [], [], requested=pos_req_ev, started=pos_start_ev, ended_at=pos_end_ev["at"],
                    ))
                    # Register formal code:pos_did review request via submit.begin_code_review
                    draft_sub = {
                        "worker_type": "code",
                        "artifact_kind": "code",
                        "stage": "build",
                        "dispatch_id": pos_did,
                        "artifact": {"path": bundle_bind.path, "sha256": bundle_bind.sha256},
                        "receipt": worker_rcpt,
                    }
                    with patch.object(clock, "utc_now", return_value=(NOW + timedelta(seconds=1)).astimezone(timezone.utc)):
                        submit.begin_code_review(root, {**draft_sub, "status": "completed"}, actor=SUPERVISOR_ACTOR)
                    # F-01 negative: target-only DRW-0029/T01 (task_id=None) WITHOUT valid receipt MUST still go through submit.accept_code and fail!
                    target_only_bad = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="target-only without receipt must not bypass submit.accept_code",
                            review_report_path=real_rel,
                        ),
                        now=NOW + timedelta(seconds=4),
                    )
                    self.assertFalse(target_only_bad["ok"])
                    self.assertEqual(target_only_bad["error_code"], "E_REVIEW_FILE_MISSING")
                    # Mismatched receipt report_sha256 must STILL be rejected (F-03)
                    bad_rcpt_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            task_id="T01",
                            drawing_id="DRW-0029",
                            review_id=f"code:{pos_did}",
                            reason="accept with wrong receipt report_sha256 must fail",
                            review_report_path=real_rel,
                            review_receipt={**worker_rcpt, "review": {**worker_rcpt["review"], "report_sha256": "f" * 64}},
                        ),
                        now=NOW + timedelta(seconds=4),
                    )
                    self.assertFalse(bad_rcpt_res["ok"])
                    self.assertEqual(bad_rcpt_res["error_code"], "E_REVIEW_FILE_MISSING")
                    # F-06 negative: if task became blocked after review.requested, stale passing review CANNOT accept it!
                    blocked_before = list(store.verified_events())
                    blocked_events_probe = [
                        *blocked_before,
                        _event(
                            blocked_before[-1]["seq"] + 1,
                            "task.blocked",
                            SUPERVISOR_ACTOR,
                            {"kind": "task", "id": "DRW-0029/T01"},
                            {"task_id": "T01", "drawing_id": "DRW-0029", "code": "BLOCK_VERDICT_CONFLICT", "suggested_action": "wait", "default_if_ignored": "wait"},
                            at=NOW + timedelta(seconds=4),
                        ),
                    ]
                    stale_state_dec = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="attempt accept blocked task with stale passing review",
                            review_report_path=real_rel,
                            review_report=real_doc,
                            review_receipt=worker_rcpt,
                        ),
                        events=blocked_events_probe,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(stale_state_dec.allowed)
                    self.assertTrue(any(v.startswith("task_state_not_reviewing:") for v in stale_state_dec.violations))
                    # F-10 negative: task re-enters reviewing in Round B (new dispatch D-204-C3B) -> stale Round A report/receipt CANNOT accept it!
                    seq_n = blocked_before[-1]["seq"]
                    round_b_events = [
                        *blocked_before,
                        _event(seq_n + 1, "task.repairing", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01"}, {"task_id": "T01", "drawing_id": "DRW-0029"}, at=NOW + timedelta(seconds=2)),
                        _event(seq_n + 2, "dispatch.requested", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-204-C3B"}, dispatch_api.requested_payload(dispatch_api.DispatchSpec("D-204-C3B", "worker", "DRW-0029/T01", dispatch_api.Runner("fake", "offline", "fixture"), 30, "dispatch/DRW-0029/T01/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=1)) | {"task_id": "T01"}, at=NOW + timedelta(seconds=2)),
                        _event(seq_n + 3, "dispatch.started", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-204-C3B"}, {"dispatch_id": "D-204-C3B", "prompt_sha256": "e" * 64}, at=NOW + timedelta(seconds=3)),
                        _event(seq_n + 4, "dispatch.ended", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-204-C3B"}, {"dispatch_id": "D-204-C3B", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"summary": "done"}, "tier": None, "blocked_code": None, "task_id": "T01"}, at=NOW + timedelta(seconds=3)),
                        _event(seq_n + 5, "task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01"}, {"task_id": "T01", "drawing_id": "DRW-0029"}, at=NOW + timedelta(seconds=4)),
                        _event(seq_n + 6, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": "code:D-204-C3B"}, {"review_id": "code:D-204-C3B", "dispatch_id": "D-204-C3B", "package": {"artifact": {"path": bundle_bind.path, "sha256": bundle_bind.sha256}}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW + timedelta(seconds=4)),
                    ]
                    stale_round_dec = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="attempt accept Round B reviewing task with Round A report",
                            review_report_path=real_rel,
                            review_report=real_doc,
                            review_receipt=worker_rcpt,
                        ),
                        events=round_b_events,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(stale_round_dec.allowed)
                    self.assertIn("review_request_or_dispatch_missing", stale_round_dec.violations)
                    # F-10a: late review.requested for Round A (formal OR ordinary review.py:739) arriving AFTER Round B entered reviewing MUST NOT overwrite Round B's active review binding!
                    late_a_after_b = [
                        *round_b_events,
                        _event(seq_n + 7, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": f"code:{pos_did}"}, {"review_id": f"code:{pos_did}", "dispatch_id": pos_did, "package": {"artifact": {"path": bundle_bind.path, "sha256": bundle_bind.sha256}}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW + timedelta(seconds=4, milliseconds=200)),
                        _event(seq_n + 8, "review.requested", REVIEWER_ACTOR, {"kind": "review", "id": "reviews/ordinary-late.json", "rev": 1}, {"review_id": "reviews/ordinary-late.json", "dispatch_id": pos_did, "package": {"source": "request", "artifact": bundle_bind.path, "type": "code"}, "channels": ["auto"], "rubric": review_schema.RUBRIC, "checklist": {"source": "request", "type": "code"}}, at=NOW + timedelta(seconds=4, milliseconds=400)),
                    ]
                    for rid_probe, expected_v in ((f"code:{pos_did}", "review_request_or_dispatch_missing"), (None, "review_dispatch_id_mismatch")):
                        late_a_dec = policy.evaluate(
                            mod.AuthorityRequest(
                                action=mod.ACTION_ACCEPT_REVIEW,
                                actor_role="supervisor",
                                actor_id="codist.supervisor",
                                target="DRW-0029/T01",
                                review_id=rid_probe,
                                reason="late Round A review.requested after Round B reviewing must not allow Round A report",
                                review_report_path=real_rel,
                                review_report=real_doc,
                                review_receipt=worker_rcpt,
                            ),
                            events=late_a_after_b,
                            now=NOW + timedelta(seconds=5),
                        )
                        self.assertFalse(late_a_dec.allowed)
                        self.assertIn(expected_v, late_a_dec.violations)
                    # F-10b: ordinary review.py:739 review.requested on Round B (not formal submit.begin_code_review) cannot authorize acceptance!
                    ordinary_b_events = [
                        *round_b_events[:-1],
                        _event(seq_n + 6, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": "reviews/ord-b.json", "rev": 1}, {"review_id": "reviews/ord-b.json", "dispatch_id": "D-204-C3B", "package": {"source": "request", "artifact": bundle_bind.path, "type": "code"}, "channels": ["auto"], "rubric": review_schema.RUBRIC, "checklist": {"source": "request", "type": "code"}}, at=NOW + timedelta(seconds=4)),
                    ]
                    ord_b_dec = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id="reviews/ord-b.json",
                            reason="ordinary review.py request must not satisfy formal code review acceptance",
                            review_report_path=real_rel,
                            review_report=real_doc,
                            review_receipt=worker_rcpt,
                        ),
                        events=ordinary_b_events,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(ord_b_dec.allowed)
                    self.assertIn("review_request_or_dispatch_missing", ord_b_dec.violations)
                    # F-10c: late formal code:{pos_did} arriving right after Round B's task.completed (before code:D-204-C3B) must still be rejected because current dispatch is D-204-C3B!
                    late_a_on_b_comp = [
                        *round_b_events[:-1],
                        _event(seq_n + 6, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": f"code:{pos_did}"}, {"review_id": f"code:{pos_did}", "dispatch_id": pos_did, "package": {"artifact": {"path": bundle_bind.path, "sha256": bundle_bind.sha256}}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW + timedelta(seconds=4)),
                    ]
                    late_a_comp_dec = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="stale Round A formal review.requested after Round B dispatch must be rejected",
                            review_report_path=real_rel,
                            review_report=real_doc,
                            review_receipt=worker_rcpt,
                        ),
                        events=late_a_on_b_comp,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(late_a_comp_dec.allowed)
                    self.assertIn("review_request_or_dispatch_missing", late_a_comp_dec.violations)
                    # F-01: after stale Round A review.requested consumed COMPLETED on Round B, subsequent valid formal Round B review.requested MUST still bind active_reviews and accept Round B!
                    late_a_then_valid_b = [
                        *late_a_on_b_comp,
                        _event(seq_n + 7, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": "code:D-204-C3B"}, {"review_id": "code:D-204-C3B", "dispatch_id": "D-204-C3B", "package": {"artifact": {"path": bundle_bind.path, "sha256": bundle_bind.sha256}}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW + timedelta(seconds=4, milliseconds=300)),
                    ]
                    rep_b = {**real_doc, "rubric": {**real_doc["rubric"], "lenses": {**real_doc["rubric"]["lenses"], "dispatch_id": "D-204-C3B"}}}
                    ok_b_after_late_a = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id="code:D-204-C3B",
                            reason="valid Round B formal review must succeed even after stale Round A review.requested",
                            review_report_path=real_rel,
                            review_report=rep_b,
                            review_receipt=worker_rcpt,
                        ),
                        events=late_a_then_valid_b,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertTrue(ok_b_after_late_a.allowed, ok_b_after_late_a)
                    still_reject_a = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="Round A report still rejected after Round B bound",
                            review_report_path=real_rel,
                            review_report=real_doc,
                            review_receipt=worker_rcpt,
                        ),
                        events=late_a_then_valid_b,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(still_reject_a.allowed)
                    # F-02: code review report (type=code / code-bundle.json) with non-task target (resolved_tid=None) CANNOT bypass submit.accept_code via verify_bundle!
                    non_task_code_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029",
                            review_id=f"code:{pos_did}",
                            reason="non-task target with code report must not bypass submit.accept_code",
                            review_report_path=real_rel,
                        ),
                        now=NOW + timedelta(seconds=4),
                    )
                    self.assertFalse(non_task_code_res["ok"])
                    self.assertEqual(non_task_code_res["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in non_task_code_res["committed_events"]], ["capability.denied"])
                    non_task_policy_dec = policy.evaluate(
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="review:R-CODE",
                            reason="domain policy must reject code report without task scope",
                            review_report_path=real_rel,
                            review_report=real_doc,
                        ),
                        events=blocked_before,
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertFalse(non_task_policy_dec.allowed)
                    self.assertIn("review_code_requires_task_scope", non_task_policy_dec.violations)
                    # F-01 + F-03 positive: target-only (task_id=None, drawing_id=None) with genuine receipt passes submit.accept_code & commits task.accepted!
                    ok_res = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="accept after independent @2 review verified via submit.accept_code",
                            review_report_path=real_rel,
                            review_receipt=worker_rcpt,
                        ),
                        now=NOW + timedelta(seconds=5),
                    )
                    self.assertTrue(ok_res["ok"], ok_res)
                    self.assertEqual([ev["type"] for ev in ok_res["committed_events"]], ["task.accepted"])
                    self.assertEqual(ok_res["record"]["evidence"], [{"path": real_rel, "sha256": real_sha}])
                    # F-06 end-to-end negative: once accepted (no longer reviewing), a second accept attempt is blocked by flow_model transition guard!
                    second_accept = cli.record_adjudication(
                        root,
                        mod.AuthorityRequest(
                            action=mod.ACTION_ACCEPT_REVIEW,
                            actor_role="supervisor",
                            actor_id="codist.supervisor",
                            target="DRW-0029/T01",
                            review_id=f"code:{pos_did}",
                            reason="re-accept already accepted task must be refused",
                            review_report_path=real_rel,
                            review_receipt=worker_rcpt,
                        ),
                        now=NOW + timedelta(seconds=6),
                    )
                    self.assertFalse(second_accept["ok"])
                    self.assertTrue(any(v.startswith("task_state_not_reviewing:") for v in second_accept["decision"]["violations"]))
                    # F-03: non-code @2 report binds strictly to its target artifact id (DRW-0029 passing report cannot approve DRW-0030!)
                    drw_src = root / "drawings" / "DRW-0029.md"
                    drw_src.parent.mkdir(parents=True, exist_ok=True)
                    drw_bytes = b"# DRW-0029\n"
                    drw_src.write_bytes(drw_bytes)
                    drw_rep_rel = "reviews/D-drw29.json"
                    drw_rep_doc = {
                        "schema": "codist/review@2",
                        "type": "drawing",
                        "mode": "baseline",
                        "stage": "已完工",
                        "input": {
                            "artifact": {"kind": "drawing", "id": "DRW-0029", "rev": 1, "label": "drawings/DRW-0029.md", "path": "drawings/DRW-0029.md", "sha256": sha256_hex(drw_bytes), "bytes_len": len(drw_bytes)},
                            "pins": [],
                            "rubric": "codist/review-rubric@1",
                            "materials": {"drawing": sha256_hex(drw_bytes)},
                        },
                        "coverage": {"anchors": ["codist/2026-11-24-m9-supervisor#08"], "req_refs": ["REQ-178"], "ac_refs": ["AC-204/c3"], "tasks": []},
                        "findings": [],
                        "exits": [],
                        "conclusion": "pass",
                        "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True},
                        "at": NOW.isoformat(),
                        "brief": "independent drawing review passed",
                    }
                    (root / drw_rep_rel).write_bytes(canonical_bytes(drw_rep_doc))
                    wrong_target_dec = policy.evaluate(mod.AuthorityRequest(action=mod.ACTION_ACCEPT_REVIEW, actor_role="supervisor", actor_id="codist.supervisor", target="DRW-0030", reason="cross-artifact reuse", review_report_path=drw_rep_rel, review_report=drw_rep_doc), events=(), now=NOW + timedelta(seconds=7))
                    self.assertFalse(wrong_target_dec.allowed)
                    self.assertIn("review_artifact_mismatch", wrong_target_dec.violations)
                    wrong_target_cli = cli.record_adjudication(root, mod.AuthorityRequest(action=mod.ACTION_ACCEPT_REVIEW, actor_role="supervisor", actor_id="codist.supervisor", target="DRW-0030", reason="cross-artifact reuse via cli", review_report_path=drw_rep_rel), now=NOW + timedelta(seconds=7))
                    self.assertFalse(wrong_target_cli["ok"])
                    self.assertEqual(wrong_target_cli["error_code"], "E_REVIEW_FILE_MISSING")
                    self.assertEqual([ev["type"] for ev in wrong_target_cli["committed_events"]], ["capability.denied"])
                    right_target_cli = cli.record_adjudication(root, mod.AuthorityRequest(action=mod.ACTION_ACCEPT_REVIEW, actor_role="supervisor", actor_id="codist.supervisor", target="DRW-0029", reason="matching drawing acceptance", review_report_path=drw_rep_rel), now=NOW + timedelta(seconds=8))
                    self.assertTrue(right_target_cli["ok"], right_target_cli)
                    self.assertEqual([ev["type"] for ev in right_target_cli["committed_events"]], ["proposal.decided"])

    def test_supervisor_direct_code_edit_rejected(self) -> None:
        """AC-204/c4 & W-05: Supervisor direct edits to code/tests/artifacts are hard-blocked (E_SCOPE_DRIFT + capability.denied) with zero file changes."""
        mod = _require_authority(self)
        policy = mod.AuthorityPolicy()

        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as tmp_home:
            with patch.dict(os.environ, {"CODIST_HOME": tmp_home}):
                root = Path(tmp).resolve()
                _seed_adjudication_workspace(root, close_stage=False)
                lease_env = _bind_supervisor_lease(root, tmp_home)
                src_file = root / "src" / "codist" / "sample.py"
                src_file.parent.mkdir(parents=True, exist_ok=True)
                src_file.write_text("VALUE = 1\n", encoding="utf-8")
                test_file = root / "tests" / "test_sample.py"
                test_file.parent.mkdir(parents=True, exist_ok=True)
                test_file.write_text("assert True\n", encoding="utf-8")
                before_hashes = {
                    src_file: sha256_hex(src_file.read_bytes()),
                    test_file: sha256_hex(test_file.read_bytes()),
                    root / "prd" / "PRD-0001.md": sha256_hex((root / "prd" / "PRD-0001.md").read_bytes()),
                    root / "drawings" / "DRW-0029.md": sha256_hex((root / "drawings" / "DRW-0029.md").read_bytes()),
                }

                cli = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
                forbidden_edit_cases = [
                    ("business_code", ("src/codist/sample.py",), "task.completed", "supervisor"),
                    ("test_code", ("tests/test_sample.py",), "task.completed", "supervisor"),
                    ("prd_artifact", ("prd/PRD-0001.md",), "task.completed", "supervisor"),
                    ("drawing_via_edit_file", ("drawings/DRW-0029.md",), "drawing.validated", "supervisor"),
                    # F-11: self-claiming worker role cannot bypass verified supervisor lease identity
                    ("forged_worker_role_claim", ("src/codist/sample.py",), "task.completed", "worker"),
                ]
                with patch.dict(os.environ, lease_env):
                    for idx, (label, paths, expected_attempted, claimed_role) in enumerate(forbidden_edit_cases, start=1):
                        with self.subTest(case=label):
                            res = cli.record_adjudication(
                                root,
                                mod.AuthorityRequest(
                                    action=mod.ACTION_EDIT_FILE,
                                    actor_role=claimed_role,
                                    actor_id="codist.supervisor",
                                    target="DRW-0029/T01",
                                    task_id="T01",
                                    drawing_id="DRW-0029",
                                    reason=f"supervisor direct edit attempt {label}",
                                    edit_paths=paths,
                                ),
                                now=NOW + timedelta(seconds=idx),
                            )
                            self.assertFalse(res["ok"])
                            self.assertFalse(res["allowed"])
                            self.assertEqual(res["error_code"], "E_SCOPE_DRIFT")
                            self.assertEqual(res["decision"]["zone"], "direct_code_edit")
                            self.assertEqual(res["decision"]["actor_role"], "supervisor")
                            self.assertEqual([ev["type"] for ev in res["committed_events"]], ["capability.denied"])
                            self.assertEqual(res["committed_events"][0]["payload"]["attempted_type"], expected_attempted)
                            self.assertEqual(res["ops_entry"]["event"], "supervisor.authority.denied")

                # Zero file mutations occurred
                for path, before_sha in before_hashes.items():
                    self.assertEqual(sha256_hex(path.read_bytes()), before_sha, f"file unexpectedly modified: {path}")

        # Worker role edit_file is allowed
        worker_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_EDIT_FILE,
                actor_role="worker",
                actor_id="codist.worker",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="worker edits task deliverable",
                edit_paths=("src/codist/sample.py", "tests/test_sample.py"),
            ),
            events=(),
            now=NOW,
        )
        self.assertTrue(worker_dec.allowed)
        self.assertEqual(worker_dec.ledger_events, ())


class Allowed(unittest.TestCase):
    """AC-204/c5 & W-05: Authorized PRD sign-off, ARCH neighbor change, and REQ-38 repair_amend exception + frozen/budget denials."""

    def test_authorized_prd_arch_neighbor_and_repair_exception(self) -> None:
        mod = _require_authority(self)
        policy = mod.AuthorityPolicy()

        # ------------------------------------------------------------------
        # 1) Authorized PRD delegated sign-off (^operator@[^:\s]+:\S.*$ consistent with ledger)
        # ------------------------------------------------------------------
        def _base_drw() -> dict[str, object]:
            return {
                "schema": "codist/drawing@7",
                "drawing_id": "DRW-0029",
                "revision": 1,
                "milestone": "M9",
                "scope": {"req_refs": ["REQ-11", "REQ-178"], "ac_refs": ["AC-16", "AC-204"]},
                "tasks": [
                    {
                        "task_id": "T01",
                        "title": "Frozen dispatched task",
                        "kind": "build",
                        "traces": {"req_refs": ["REQ-11"], "ac_refs": ["AC-16"]},
                    },
                    {
                        "task_id": "T02",
                        "title": "Pending task",
                        "kind": "build",
                        "traces": {"req_refs": ["REQ-178"], "ac_refs": ["AC-204"]},
                    },
                ],
            }

        def _clone_drw(drw: dict[str, object], *, rev: int = 2) -> dict[str, object]:
            return {
                **drw,
                "revision": rev,
                "scope": {k: list(v) for k, v in drw["scope"].items()},  # type: ignore[union-attr]
                "tasks": [
                    {**t, "traces": {k: list(v) for k, v in t["traces"].items()}}  # type: ignore[union-attr]
                    for t in drw["tasks"]  # type: ignore[union-attr]
                ],
            }

        base_arch = _base_arch()
        base_drw = _base_drw()
        base_drw_hash = drawing_hash(base_drw)
        prd_auth = "operator@2026-11-28:authorize-prd-rev40"
        repair_auth = "operator@2026-11-28:authorize-repair-drw29"
        base_events = [
            _event(
                1,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "prd", "id": "PRD-0001"},
                ledger_core.review_fact_payload(
                    object_kind="prd",
                    object_id="PRD-0001",
                    revision=40,
                    reason="operator authorized PRD rev40",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization=prd_auth,
                ),
                at=NOW - timedelta(minutes=20),
            ),
            _event(
                2,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-0029",
                    revision=1,
                    reason="repair_amend: operator authorized REQ-38 repair amend",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization=repair_auth,
                ),
                at=NOW - timedelta(minutes=15),
            ),
            _event(
                3,
                "drawing.validated",
                VALIDATOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 1},
                {"drawing_id": "DRW-0029", "revision": 1, "drawing_hash": base_drw_hash, "json_hash": "b" * 64, "task_ids": ["T01", "T02"], "milestone": "M9"},
                at=NOW - timedelta(minutes=14),
            ),
            _event(
                4,
                "drawing.activated",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 1},
                {"drawing": {"id": "DRW-0029", "rev": 1}},
                at=NOW - timedelta(minutes=13),
            ),
            _event(
                5,
                "task.activated",
                SUPERVISOR_ACTOR,
                {"kind": "task", "id": "DRW-0029/T01"},
                {"drawing_id": "DRW-0029", "task_id": "T01"},
                at=NOW - timedelta(minutes=12),
            ),
            _event(
                6,
                "arch.registered",
                VALIDATOR_ACTOR,
                {"kind": "arch", "id": "ARCH-0001", "rev": 42},
                {"arch_id": "ARCH-0001", "revision": 42, "arch_hash": arch_digest(base_arch)},
                at=NOW - timedelta(minutes=11),
            ),
        ]
        prd_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="delegated PRD rev40 sign-off",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=prd_auth,
            ),
            events=base_events,
            now=NOW,
        )
        self.assertTrue(prd_dec.allowed)
        self.assertEqual(prd_dec.zone, "authorized")
        self.assertIsNone(prd_dec.error_code)

        # ------------------------------------------------------------------
        # 2) Non-forbidden ARCH neighbor change (adding new ADR) is allowed;
        #    tampered base_arch (F-03) mismatching registered arch_hash is rejected!
        # ------------------------------------------------------------------
        cand_arch = _clone_arch(base_arch)
        cand_arch["adrs"].append({
            "id": "ADR-003",
            "gap": "cache rebuild determinism",
            "options": "inline / rebuild",
            "decision": "rebuild projections strictly from verified ledger",
            "owner": "supervisor",
            "revisit": "if projection cost exceeds budget",
        })
        arch_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ARCH_CHANGE,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="ARCH-0001",
                reason="add independent ADR-003",
                arch_id="ARCH-0001",
                base_arch=base_arch,
                candidate_arch=cand_arch,
            ),
            events=base_events,
            now=NOW,
        )
        self.assertTrue(arch_dec.allowed)
        self.assertEqual(arch_dec.violations, ())
        # F-03 negative: forged base_arch omitting ADR-002 to hide deletion against registered ARCH -> rejected!
        forged_base_arch = _clone_arch(base_arch)
        forged_base_arch["adrs"] = [forged_base_arch["adrs"][0]]
        forged_arch_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ARCH_CHANGE,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="ARCH-0001",
                reason="forged base_arch hiding ADR-002 deletion",
                arch_id="ARCH-0001",
                base_arch=forged_base_arch,
                candidate_arch=_clone_arch(forged_base_arch),
            ),
            events=base_events,
            now=NOW,
        )
        self.assertFalse(forged_arch_dec.allowed)
        self.assertEqual(forged_arch_dec.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(forged_arch_dec.blocked_code, "BLOCK_CONFIRM_REQUIRED")
        self.assertIn("arch_base_unregistered_or_hash_mismatch", forged_arch_dec.violations)

        # ------------------------------------------------------------------
        # 3) Authorized REQ-38 repair_amend drawing edit is allowed
        # ------------------------------------------------------------------
        valid_cand = _clone_drw(base_drw, rev=2)
        valid_cand["tasks"].append({  # type: ignore[union-attr]
            "task_id": "T03",
            "title": "Repair task within scope",
            "kind": "repair",
            "traces": {"req_refs": ["REQ-178"], "ac_refs": ["AC-204"]},
        })
        repair_ok = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="authorized REQ-38 repair amend adding repair task",
                authorization=repair_auth,
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=base_drw,
                candidate_drawing=valid_cand,
            ),
            events=base_events,
            now=NOW,
        )
        self.assertTrue(repair_ok.allowed)
        self.assertEqual(repair_ok.zone, "authorized")
        self.assertEqual(repair_ok.violations, ())

        # ------------------------------------------------------------------
        # 4) Reverse checks: touching frozen fields or exceeding amend budget MUST be rejected
        # ------------------------------------------------------------------
        # 4a) Frozen scope mutated -> E_SCOPE_FROZEN
        scope_cand = _clone_drw(base_drw, rev=2)
        scope_cand["scope"]["req_refs"].append("REQ-999")  # type: ignore[index]
        # 4b) Frozen milestone mutated -> E_SCOPE_FROZEN
        ms_cand = _clone_drw(base_drw, rev=2)
        ms_cand["milestone"] = "M10"
        # 4c) Dispatched/frozen task T01 mutated -> E_SCOPE_FROZEN
        mut_t01 = _clone_drw(base_drw, rev=2)
        mut_t01["tasks"][0]["title"] = "Tampered frozen task"  # type: ignore[index]
        # 4d) Dispatched/frozen task T01 dropped -> E_SCOPE_FROZEN
        drop_t01 = _clone_drw(base_drw, rev=2)
        drop_t01["tasks"] = [drop_t01["tasks"][1]]  # type: ignore[index]
        # 4e) Adding non-repair build task -> E_SCOPE_FROZEN
        bad_kind = _clone_drw(base_drw, rev=2)
        bad_kind["tasks"].append({"task_id": "T03", "title": "Sneaky build", "kind": "build", "traces": {"req_refs": ["REQ-178"], "ac_refs": ["AC-204"]}})  # type: ignore[union-attr]
        # 4f) Adding repair task with out-of-scope traces -> E_AMEND_OUT_OF_SCOPE
        out_scope = _clone_drw(base_drw, rev=2)
        out_scope["tasks"].append({"task_id": "T03", "title": "Out of scope repair", "kind": "repair", "traces": {"req_refs": ["REQ-999"], "ac_refs": ["AC-204"]}})  # type: ignore[union-attr]

        frozen_cases = [
            ("scope_mutated", scope_cand, "E_SCOPE_FROZEN"),
            ("milestone_mutated", ms_cand, "E_SCOPE_FROZEN"),
            ("frozen_task_mutated", mut_t01, "E_SCOPE_FROZEN"),
            ("frozen_task_dropped", drop_t01, "E_SCOPE_FROZEN"),
            ("non_repair_kind", bad_kind, "E_SCOPE_FROZEN"),
            ("repair_traces_out_of_scope", out_scope, "E_AMEND_OUT_OF_SCOPE"),
        ]
        for label, cand, expected_code in frozen_cases:
            with self.subTest(repair_reject=label):
                dec = policy.evaluate(
                    mod.AuthorityRequest(
                        action=mod.ACTION_REPAIR_AMEND,
                        actor_role="supervisor",
                        actor_id="codist.supervisor",
                        target="DRW-0029/T01",
                        task_id="T01",
                        drawing_id="DRW-0029",
                        reason=f"invalid repair {label}",
                        authorization=repair_auth,
                        edit_paths=("drawings/DRW-0029.md",),
                        base_drawing=base_drw,
                        candidate_drawing=cand,
                    ),
                    events=base_events,
                    now=NOW,
                )
                self.assertFalse(dec.allowed)
                self.assertEqual(dec.error_code, expected_code)
                self.assertIsNotNone(dec.capability_denied)
                _assert_valid_planned_event(self, dec.capability_denied)

        # 4g) Non-drawing path smuggled via repair_amend -> E_SCOPE_DRIFT
        bad_path_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="smuggle src edit inside repair_amend",
                authorization=repair_auth,
                edit_paths=("drawings/DRW-0029.md", "src/codist/supervisor.py"),
                base_drawing=base_drw,
                candidate_drawing=valid_cand,
            ),
            events=base_events,
            now=NOW,
        )
        self.assertFalse(bad_path_dec.allowed)
        self.assertEqual(bad_path_dec.error_code, "E_SCOPE_DRIFT")
        self.assertIsNotNone(bad_path_dec.capability_denied)

        # 4g2) F-04 negative: forged base_drawing mutating frozen T01 to hide tampering against registered drawing_hash -> E_SCOPE_FROZEN!
        forged_base_drw = _clone_drw(base_drw, rev=1)
        forged_base_drw["tasks"][0]["title"] = "Tampered frozen task in forged base"  # type: ignore[index]
        forged_cand_drw = _clone_drw(forged_base_drw, rev=2)
        forged_cand_drw["tasks"].append({"task_id": "T03", "title": "Repair", "kind": "repair", "traces": {"req_refs": ["REQ-178"], "ac_refs": ["AC-204"]}})  # type: ignore[union-attr]
        forged_drw_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="forged base_drawing hiding frozen task edit",
                authorization=repair_auth,
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=forged_base_drw,
                candidate_drawing=forged_cand_drw,
            ),
            events=base_events,
            now=NOW,
        )
        self.assertFalse(forged_drw_dec.allowed)
        self.assertEqual(forged_drw_dec.error_code, "E_SCOPE_FROZEN")
        self.assertIn("repair_base_drawing_hash_mismatch", forged_drw_dec.violations)
        # F-11 negative: genuine but STALE baseline rev1 when rev2 is already registered -> rejected (must base on latest rev2)!
        stale_rev_events = [
            *base_events,
            _event(
                7,
                "drawing.validated",
                VALIDATOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 2},
                {"drawing_id": "DRW-0029", "revision": 2, "reason": "repair", "drawing_hash": drawing_hash(_clone_drw(base_drw, rev=2)), "json_hash": "b" * 64, "task_ids": ["T01", "T02"], "milestone": "M9"},
                at=NOW - timedelta(minutes=5),
            ),
        ]
        stale_base_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="stale rev1->rev2 repair after rev2 already registered",
                authorization=repair_auth,
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=base_drw,
                candidate_drawing=valid_cand,
            ),
            events=stale_rev_events,
            now=NOW,
        )
        self.assertFalse(stale_base_dec.allowed)
        self.assertEqual(stale_base_dec.error_code, "E_SCOPE_FROZEN")
        self.assertIn("repair_base_drawing_hash_mismatch", stale_base_dec.violations)

        # 4h) Exceeding REQ-39 amend budget (3 prior repair revisions) -> BLOCK_AMEND_BUDGET + task.blocked
        rev4_base = _clone_drw(base_drw, rev=4)
        rev5_cand = _clone_drw(valid_cand, rev=5)
        exhausted_events = [
            *base_events,
            _event(
                7,
                "drawing.validated",
                VALIDATOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 2},
                {"drawing_id": "DRW-0029", "revision": 2, "reason": "repair", "drawing_hash": drawing_hash(_clone_drw(base_drw, rev=2)), "json_hash": "b" * 64, "task_ids": ["T01", "T02"], "milestone": "M9"},
                at=NOW - timedelta(minutes=10),
            ),
            _event(
                8,
                "drawing.validated",
                VALIDATOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 3},
                {"drawing_id": "DRW-0029", "revision": 3, "reason": "repair", "drawing_hash": drawing_hash(_clone_drw(base_drw, rev=3)), "json_hash": "b" * 64, "task_ids": ["T01", "T02"], "milestone": "M9"},
                at=NOW - timedelta(minutes=8),
            ),
            _event(
                9,
                "drawing.validated",
                VALIDATOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029", "rev": 4},
                {"drawing_id": "DRW-0029", "revision": 4, "reason": "repair", "drawing_hash": drawing_hash(rev4_base), "json_hash": "b" * 64, "task_ids": ["T01", "T02"], "milestone": "M9"},
                at=NOW - timedelta(minutes=6),
            ),
            _event(
                10,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-0029",
                    revision=4,
                    reason="repair_amend: rev 4->5 exceeding REQ-39 budget",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization="operator@2026-11-28:repair-drw0029-r4",
                ),
                at=NOW - timedelta(minutes=5),
            ),
        ]
        budget_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="4th repair amend exceeding budget",
                authorization="operator@2026-11-28:repair-drw0029-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4_base,
                candidate_drawing=rev5_cand,
            ),
            events=exhausted_events,
            now=NOW,
        )
        self.assertFalse(budget_dec.allowed)
        self.assertEqual(budget_dec.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(budget_dec.blocked_code, "BLOCK_AMEND_BUDGET")
        self.assertIsNotNone(budget_dec.capability_denied)
        self.assertIsNotNone(budget_dec.task_blocked)
        _assert_valid_planned_event(self, budget_dec.task_blocked)
        self.assertEqual(budget_dec.task_blocked.payload["code"], "BLOCK_AMEND_BUDGET")

        # 4i) Missing/unrecorded OR wrong-object (PRD) OR wrong-drawing OR expired OR wrong-rev OR missing repair_amend: purpose -> E_SCOPE_FROZEN (F-06)
        wrong_grant_events = [
            *base_events,
            _event(
                7,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-9999"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-9999",
                    revision=1,
                    reason="repair_amend: grant for another drawing",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization="operator@2026-11-28:repair-drw9999",
                ),
                at=NOW - timedelta(minutes=10),
            ),
            _event(
                8,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-0029",
                    revision=1,
                    reason="repair_amend: expired repair grant",
                    expires_at=(NOW - timedelta(minutes=1)).isoformat(),
                    authorization="operator@2026-11-28:expired-repair-drw29",
                ),
                at=NOW - timedelta(minutes=9),
            ),
            _event(
                9,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-0029",
                    revision=1,
                    reason="general drawing grant mentioning repair without explicit purpose prefix",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization="operator@2026-11-28:repair-substring-only",
                ),
                at=NOW - timedelta(minutes=8),
            ),
            _event(
                10,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                ledger_core.review_fact_payload(
                    object_kind="drawing",
                    object_id="DRW-0029",
                    revision=99,
                    reason="repair_amend: wrong revision grant",
                    expires_at=(NOW + timedelta(hours=2)).isoformat(),
                    authorization="operator@2026-11-28:repair-wrong-rev",
                ),
                at=NOW - timedelta(minutes=7),
            ),
            _event(
                11,
                "grant.issued",
                SUPERVISOR_ACTOR,
                {"kind": "grant", "id": "G-SCOPE-WRONG-REV"},
                {
                    "grant_id": "G-SCOPE-WRONG-REV",
                    "task": "DRW-0029/T01",
                    "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 99},
                    "owner": "operator",
                    "capability_ref": "operator@2026-11-28:issued-wrong-rev",
                    "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                    "reason": "repair_amend scope with wrong revision",
                },
                at=NOW - timedelta(minutes=6),
            ),
            _event(
                12,
                "grant.issued",
                SUPERVISOR_ACTOR,
                {"kind": "grant", "id": "G-SCOPE-NO-REV"},
                {
                    "grant_id": "G-SCOPE-NO-REV",
                    "task": "DRW-0029/T01",
                    "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029"},
                    "owner": "operator",
                    "capability_ref": "operator@2026-11-28:issued-no-rev",
                    "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                    "reason": "repair_amend scope missing revision",
                },
                at=NOW - timedelta(minutes=5),
            ),
            _event(
                13,
                "grant.issued",
                SUPERVISOR_ACTOR,
                {"kind": "grant", "id": "G-SCOPE-OK"},
                {
                    "grant_id": "G-SCOPE-OK",
                    "task": "DRW-0029/T01",
                    "scope": {"kind": "repair_amend", "drawing_id": "DRW-0029", "revision": 1},
                    "owner": "operator",
                    "capability_ref": "operator@2026-11-28:issued-valid-r1",
                    "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                    "reason": "structured grant.issued for DRW-0029 rev1",
                },
                at=NOW - timedelta(minutes=4),
            ),
        ]
        for label, bad_auth in (
            ("unrecorded", "operator@2026-11-28:unrecorded"),
            ("prd_grant_not_repair", prd_auth),
            ("other_drawing_grant", "operator@2026-11-28:repair-drw9999"),
            ("expired_repair_grant", "operator@2026-11-28:expired-repair-drw29"),
            ("repair_substring_not_purpose", "operator@2026-11-28:repair-substring-only"),
            ("recorded_wrong_rev", "operator@2026-11-28:repair-wrong-rev"),
            ("issued_wrong_rev", "operator@2026-11-28:issued-wrong-rev"),
            ("issued_missing_rev", "operator@2026-11-28:issued-no-rev"),
        ):
            with self.subTest(repair_auth_reject=label):
                unauth_dec = policy.evaluate(
                    mod.AuthorityRequest(
                        action=mod.ACTION_REPAIR_AMEND,
                        actor_role="supervisor",
                        actor_id="codist.supervisor",
                        target="DRW-0029/T01",
                        task_id="T01",
                        drawing_id="DRW-0029",
                        reason=f"repair with {label}",
                        authorization=bad_auth,
                        edit_paths=("drawings/DRW-0029.md",),
                        base_drawing=base_drw,
                        candidate_drawing=valid_cand,
                    ),
                    events=wrong_grant_events,
                    now=NOW,
                )
                self.assertFalse(unauth_dec.allowed)
                self.assertEqual(unauth_dec.error_code, "E_SCOPE_FROZEN")
                self.assertIsNotNone(unauth_dec.capability_denied)
        # Positive parity for grant.issued with matching drawing_id + revision + kind=repair_amend
        issued_ok = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="repair with structured grant.issued",
                authorization="operator@2026-11-28:issued-valid-r1",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=base_drw,
                candidate_drawing=valid_cand,
            ),
            events=wrong_grant_events,
            now=NOW,
        )
        self.assertTrue(issued_ok.allowed)

        # 4j) F-05: Self-reported amend_budget=10 cannot bypass trusted REQ-39 limit (3) without operator.override
        forged_budget_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="supervisor inflates amend_budget to 10",
                authorization="operator@2026-11-28:repair-drw0029-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4_base,
                candidate_drawing=rev5_cand,
                amend_budget=10,
            ),
            events=exhausted_events,
            now=NOW,
        )
        self.assertFalse(forged_budget_dec.allowed)
        self.assertEqual(forged_budget_dec.error_code, "E_SCOPE_FROZEN")
        self.assertEqual(forged_budget_dec.blocked_code, "BLOCK_AMEND_BUDGET")

        # 4k) F-05 positive: verified operator.override raising amend_budget to 4 permits 4th repair WITHOUT caller restating amend_budget!
        override_events = [
            *exhausted_events,
            _event(
                11,
                "operator.override",
                SUPERVISOR_ACTOR,
                {"kind": "drawing", "id": "DRW-0029"},
                {
                    "capability_ref": "operator@2026-11-28:raise-amend-budget",
                    "reason": "operator extends repair budget to 4",
                    "scope": {"drawing_id": "DRW-0029", "revision": 4, "amend_budget": 4},
                },
                at=NOW - timedelta(minutes=2),
            ),
            _event(
                12,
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
                at=NOW - timedelta(minutes=1),
            ),
        ]
        override_ok_omitted = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="4th repair under verified operator.override with amend_budget omitted",
                authorization="operator@2026-11-28:repair-drw29-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4_base,
                candidate_drawing=rev5_cand,
            ),
            events=override_events,
            now=NOW,
        )
        self.assertTrue(override_ok_omitted.allowed)
        override_ok = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_REPAIR_AMEND,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="4th repair under verified operator.override",
                authorization="operator@2026-11-28:repair-drw29-r4",
                edit_paths=("drawings/DRW-0029.md",),
                base_drawing=rev4_base,
                candidate_drawing=rev5_cand,
                amend_budget=4,
            ),
            events=override_events,
            now=NOW,
        )
        self.assertTrue(override_ok.allowed)


class AuthorityBoundaries(unittest.TestCase):
    """Verify REQ-178 boundary semantics: no extra PRD scope/expiry check, operator allowed, determinism."""

    def test_prd_no_extra_scope_or_expiry_check_and_allowed_paths(self) -> None:
        mod = _require_authority(self)
        policy = mod.AuthorityPolicy()

        # Expired grant with a different object/revision in ledger MUST STILL PASS (REQ-178: no extra scope/expiry check)
        auth = "operator@2026-11-28:sign-prd-rev40"
        expired_other_scope_events = [
            _event(
                1,
                "grant.recorded",
                SUPERVISOR_ACTOR,
                {"kind": "prd", "id": "PRD-0001"},
                ledger_core.review_fact_payload(
                    object_kind="prd",
                    object_id="PRD-0001",
                    revision=39,  # different revision (scope)
                    reason="grant recorded",
                    expires_at=(NOW - timedelta(days=1)).isoformat(),  # expired
                    authorization=auth,
                ),
                at=NOW - timedelta(days=2),
            ),
        ]
        prd_ok = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="authorized PRD sign-off",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=auth,
            ),
            events=expired_other_scope_events,
            now=NOW,
        )
        self.assertTrue(prd_ok.allowed)
        self.assertIsNone(prd_ok.error_code)
        self.assertEqual(prd_ok.ledger_events, ())

        # ARCH non-forbidden neighbor changes (new ADR, new layer + edge, reason/order tweak) are allowed
        base = _base_arch()
        neighbor = _clone_arch(base)
        neighbor["adrs"].append({
            "id": "ADR-003",
            "gap": "new feature",
            "options": "a / b",
            "decision": "choose a",
            "owner": "supervisor",
            "revisit": "on v2",
        })
        neighbor["layers"].append({
            "id": "agent",
            "role": "delivery",
            "definition": "agent prompts",
            "depends_on": ["cli", "service"],
            "rejects": ["direct io"],
        })
        neighbor["technology"] = list(reversed(neighbor["technology"]))
        neighbor["technology"][0]["reason"] = "updated rationale only"
        arch_reg_ev = [
            _event(
                1,
                "arch.registered",
                VALIDATOR_ACTOR,
                {"kind": "arch", "id": "ARCH-0001", "rev": 42},
                {"arch_id": "ARCH-0001", "revision": 42, "arch_hash": arch_digest(base)},
                at=NOW - timedelta(minutes=10),
            ),
        ]
        arch_ok = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ARCH_CHANGE,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="ARCH-0001",
                reason="additive arch update",
                arch_id="ARCH-0001",
                base_arch=base,
                candidate_arch=neighbor,
            ),
            events=arch_reg_ev,
            now=NOW,
        )
        self.assertTrue(arch_ok.allowed)
        self.assertEqual(arch_ok.violations, ())

        # Operator is allowed on operator-exclusive actions & second argue
        for action_kind in (mod.ACTION_WAIVE_P2, mod.ACTION_SHRINK_SCOPE, mod.ACTION_ADJUST_REQ39_BUDGET):
            op_dec = policy.evaluate(
                mod.AuthorityRequest(
                    action=action_kind,
                    actor_role="operator",
                    actor_id="operator",
                    target="DRW-0029/T02",
                    task_id="T02",
                    drawing_id="DRW-0029",
                    reason="operator decision",
                ),
                events=(),
                now=NOW,
            )
            self.assertTrue(op_dec.allowed)

        # First argue adjudication by supervisor is allowed
        first_argue_events = [
            _event(
                1,
                "finding.disputed",
                WORKER_ACTOR,
                {"kind": "review", "id": "R-01"},
                {"fid": "F-01", "review_id": "R-01", "reason": "first argue", "evidence": ["src/a.py:1"]},
                at=NOW - timedelta(minutes=5),
            ),
        ]
        first_dec = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_ADJUDICATE_FINDING,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T02",
                task_id="T02",
                drawing_id="DRW-0029",
                fid="F-01",
                review_id="R-01",
                reason="first adjudication",
            ),
            events=first_argue_events,
            now=NOW,
        )
        self.assertTrue(first_dec.allowed)

        # Determinism & input_error checks
        with self.assertRaises(mod.AuthorityError) as ctx:
            policy.evaluate(
                mod.AuthorityRequest(
                    action=mod.ACTION_PRD_SIGN,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target="PRD-0001",
                    reason="naive clock",
                    authorization=auth,
                ),
                events=(),
                now=datetime(2026, 11, 28, 12, 0, 0),  # naive datetime
            )
        self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(ctx.exception.kind, "input_error")

        # Same inputs -> identical input_hash and canonical dict
        prd_ok_2 = policy.evaluate(
            mod.AuthorityRequest(
                action=mod.ACTION_PRD_SIGN,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="PRD-0001",
                reason="authorized PRD sign-off",
                prd_id="PRD-0001",
                prd_revision=40,
                authorization=auth,
            ),
            events=expired_other_scope_events,
            now=NOW,
        )
        self.assertEqual(prd_ok.input_hash, prd_ok_2.input_hash)
        self.assertEqual(prd_ok.to_dict(), prd_ok_2.to_dict())


def _bind_supervisor_lease(root: Path, codist_home: str, *, session_id: str = "sup-session-1") -> dict[str, str]:
    guard = supervisor.SupervisorLeaseGuard(root, codist_home=codist_home, now_fn=lambda: NOW)
    lease = guard.bind(session_id, supervisor_pid=os.getpid(), now=NOW)
    return {
        supervisor_lease.ENV_ROLE: "supervisor",
        supervisor_lease.ENV_SESSION: lease.session_id,
        supervisor_lease.ENV_EPOCH: str(lease.epoch),
        supervisor_lease.ENV_KEY: lease.lease_key,
        supervisor_lease.ENV_ACTOR: f"supervisor:{lease.session_id}",
    }


def _seed_adjudication_workspace(
    root: Path,
    *,
    close_stage: bool,
    rotate_mid: bool = False,
) -> dict[str, object]:
    """Build an offline workspace with real ledger, PRD/ARCH/plan/drawing and managed debt tables."""
    store = ledger_store.Ledger(root)
    tick = 0

    def next_at() -> str:
        nonlocal tick
        tick += 1
        return (NOW - timedelta(minutes=60) + timedelta(seconds=tick)).isoformat()

    def add(
        event_type: str,
        payload: dict[str, object],
        *,
        obj: dict[str, object],
        role: str = "supervisor",
        at: str | None = None,
        cause_seq: int | None = None,
    ) -> dict[str, object]:
        return store.append(
            event_type,
            {"role": role, "id": f"codist.{role}"},
            obj,
            payload,
            at=at or next_at(),
            cause_seq=cause_seq,
        )

    fence = chr(96) * 3
    prd_block = {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": 40,
        "title": "M9 Fixture PRD",
        "requirements": [
            {"req_id": "REQ-11", "statement": "three-layer adjudication", "origin": "user", "acceptance": ["AC-16"], "source_refs": ["codist/s#01"]},
            {"req_id": "REQ-178", "statement": "supervisor authority", "origin": "user", "acceptance": ["AC-204"], "source_refs": ["codist/s#02"]},
        ],
        "acceptance": [
            {"ac_id": "AC-16", "criterion": "offline judge", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_supervisor_judge", "expect_exit": 0}},
            {"ac_id": "AC-204", "criterion": "authority gates", "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_supervisor_authority", "expect_exit": 0}},
        ],
    }
    prd_digest = prd_hash(prd_block)
    (root / "prd").mkdir(parents=True, exist_ok=True)
    (root / "prd" / "PRD-0001.md").write_text(f"{fence}codist-prd\n{json.dumps(prd_block)}\n{fence}\n", encoding="utf-8")
    fixture_append(
        store,
        "prd.registered",
        {"role": "validator", "id": "codist.validator"},
        {"kind": "prd", "id": "PRD-0001", "rev": 40},
        {
            "schema": "codist/prd@2",
            "prd_id": "PRD-0001",
            "revision": 40,
            "prd_hash": prd_digest,
            "digest": prd_digest,
            "title": "M9 Fixture PRD",
            "req_count": 2,
            "ac_count": 2,
            "confirmed_by": "operator",
            "confirmed_at": next_at(),
            "validator": "codist.prd",
            "authorization": "operator@2026-11-28:fixture-prd",
        },
        at=next_at(),
    )

    arch_block = {
        **_base_arch(),
        "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
        "components": [{"id": "supervisor", "req_refs": ["REQ-11", "REQ-178"]}],
        "modules": [
            {"id": "supervisor_authority", "component": "supervisor", "layer": "domain", "status": "existing"},
            {"id": "supervisor", "component": "supervisor", "layer": "cli", "status": "existing"},
        ],
    }
    a_digest = arch_digest(arch_block)
    (root / "arch").mkdir(parents=True, exist_ok=True)
    arch_md = f"{fence}codist-arch\n{json.dumps(arch_block)}\n{fence}\n"
    (root / "arch" / "ARCH-0001.md").write_text(arch_md, encoding="utf-8")
    (root / "arch" / "ARCH-0001.rev42.md").write_text(arch_md, encoding="utf-8")
    fixture_append(
        store,
        "arch.registered",
        {"role": "validator", "id": "codist.validator"},
        {"kind": "arch", "id": "ARCH-0001", "rev": 42},
        {
            "arch_id": "ARCH-0001",
            "revision": 42,
            "arch_hash": a_digest,
            "snapshot": {"path": "arch/ARCH-0001.rev42.md", "sha256": sha256_hex(arch_md.encode("utf-8"))},
        },
        at=next_at(),
    )

    plan = {
        "schema": "codist/plan-milestones@2",
        "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
        "arch": {"id": "ARCH-0001", "rev": 42, "hash": a_digest},
        "milestones": [{"id": "M8", "after": []}, {"id": "M9", "after": ["M8"]}, {"id": "M10", "after": ["M9"]}],
        "requirement_milestone": {"REQ-11": "M9", "REQ-178": "M9"},
    }
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
    fixture_append(
        store,
        "milestones.confirmed",
        {"role": "validator", "id": "codist.validator"},
        {"kind": "milestone", "id": "PLAN", "rev": 1},
        {
            "prd_id": "PRD-0001",
            "prd_rev": 40,
            "milestone_count": 3,
            "requirement_count": 2,
            "arch": plan["arch"],
            "plan_digest": content_hash(plan),
        },
        at=next_at(),
    )
    add(
        "milestone.closed",
        {"milestone_id": "M8", "evidence_digest": "1" * 64},
        obj={"kind": "milestone", "id": "M8"},
        role="validator",
    )

    drawing = {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0029",
        "revision": 1,
        "milestone": "M9",
        "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
        "scope": {"req_refs": ["REQ-11", "REQ-178"], "ac_refs": ["AC-16", "AC-204"]},
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": 42, "hash": a_digest},
            "modules": [{"id": "supervisor_authority", "layer": "domain", "path_prefix": "src/codist/supervisor_authority.py"}],
            "forbidden_edges": [],
        },
        "tasks": [
            {
                "task_id": "T01",
                "title": "Adjudication target task",
                "kind": "build",
                "steps": [{"n": 1, "run": {"id": "C-01", "cmd": "{python} -V", "expect_exit": 0}}],
                "done_when": {"evidence": ["C-01"]},
                "traces": {"req_refs": ["REQ-11", "REQ-178"], "ac_refs": ["AC-16", "AC-204"]},
                "declarations": {"authority_of": ["supervisor_authority#AdjudicationRecorder"], "created": [], "modified": []},
                "deliverables": [],
            },
            {
                "task_id": "T02",
                "title": "Deferred debt task",
                "kind": "build",
                "steps": [],
                "done_when": {"evidence": []},
                "traces": {"req_refs": ["REQ-178"], "ac_refs": ["AC-204"]},
                "declarations": {"authority_of": [], "created": [], "modified": []},
                "deliverables": [],
            },
        ],
        "forbidden": ["ledger/**"],
    }
    drw_hash = drawing_hash(drawing)
    (root / "drawings").mkdir(parents=True, exist_ok=True)
    (root / "drawings" / "DRW-0029.md").write_text(f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8")
    drw_json_bytes = canonical_bytes(drawing | {"drawing_hash": drw_hash})
    (root / "drawings" / "DRW-0029.rev1.json").write_bytes(drw_json_bytes)
    (root / "drawings" / "REGISTRY.json").write_text(
        json.dumps({
            "entries": [{
                "drawing_id": "DRW-0029",
                "revision": 1,
                "milestone": "M9",
                "drawing_hash": drw_hash,
                "json_hash": sha256_hex(drw_json_bytes),
                "path": "drawings/DRW-0029.rev1.json",
            }]
        }),
        encoding="utf-8",
    )
    drw_obj = {"kind": "drawing", "id": "DRW-0029", "rev": 1}
    fixture_append(
        store,
        "drawing.validated",
        {"role": "validator", "id": "codist.validator"},
        drw_obj,
        {
            "drawing_id": "DRW-0029",
            "revision": 1,
            "prd": drawing["prd"],
            "drawing_hash": drw_hash,
            "json_hash": sha256_hex(drw_json_bytes),
            "task_ids": ["T01", "T02"],
            "milestone": "M9",
        },
        at=next_at(),
    )
    add("drawing.activated", {"drawing": {"id": "DRW-0029", "rev": 1}}, obj=drw_obj)
    add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0029"}, obj={"kind": "task", "id": "DRW-0029/T01"})

    evidence_rel = "reviews/REV-204-evidence.md"
    evidence_body = "SECRET_ADJUDICATION_EVIDENCE_BODY_DO_NOT_INLINE\nLine 2: verified against src.\n"
    evidence_path = root / evidence_rel
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    evidence_bytes = evidence_body.encode("utf-8")
    evidence_path.write_bytes(evidence_bytes)
    evidence_sha = sha256_hex(evidence_bytes)

    # Real code-bundle.json for F-03 artifact binding (includes arch_check & tests exits for codist.review run)
    bundle_diff_rel = "dispatch/DRW-0029/T01/task.diff"
    (root / bundle_diff_rel).parent.mkdir(parents=True, exist_ok=True)
    (root / bundle_diff_rel).write_text("diff --git a/src/a.py b/src/a.py\n+x = 1\n", encoding="utf-8")
    (root / "src").mkdir(parents=True, exist_ok=True)
    (root / "src" / "a.py").write_text("x = 1\n", encoding="utf-8")
    bundle_obj = code_bundle.build_bundle(
        root,
        "DRW-0029",
        "T01",
        ["src/a.py"],
        ["src/a.py"],
        {"diff_path": bundle_diff_rel, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
        NOW.isoformat(),
    )
    bundle_rel = "dispatch/DRW-0029/T01/code-bundle.json"
    (root / bundle_rel).write_bytes(bundle_obj.to_bytes())
    _, bundle_binding = code_bundle.verify_bundle(root, bundle_rel)

    # Genuine valid codist/review@2 report containing argued finding F-01 (F-16 + downstream submit._gate_findings parity)
    review_report_rel = "reviews/REV-204.json"
    review_report_path = root / review_report_rel
    review_report_doc = {
        "schema": "codist/review@2",
        "type": "drawing",
        "mode": "baseline",
        "stage": "已完工",
        "input": {
            "artifact": {
                "kind": "drawing",
                "id": "DRW-0029",
                "rev": 1,
                "label": "drawings/DRW-0029.md",
                "sha256": drw_hash,
                "bytes_len": len((root / "drawings" / "DRW-0029.md").read_bytes()),
                "path": "drawings/DRW-0029.md",
            },
            "pins": [],
            "rubric": "codist/review-rubric@1",
            "materials": {"diff": bundle_obj.diff_hash},
        },
        "coverage": {
            "anchors": ["codist/2026-11-24-m9-supervisor#08"],
            "req_refs": ["REQ-11", "REQ-178"],
            "ac_refs": ["AC-16", "AC-204"],
            "tasks": ["DRW-0029/T01"],
        },
        "findings": [
            {
                "id": "F-01",
                "severity": "P1",
                "code": "BIZ_AC_MISMATCH",
                "path": "src/a.py",
                "message": "disputed finding F-01 in REV-204",
                "status": "argued",
            },
        ],
        "exits": [],
        "conclusion": "pass",
        "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True},
        "at": (NOW - timedelta(minutes=5)).isoformat(),
        "brief": "SECRET_REVIEW_BODY_DO_NOT_INLINE valid @2 report with F-01",
    }
    review_report_bytes = review_schema.serialize_report(review_report_doc)
    assert review_report_bytes, "seeded REV-204.json must be valid codist/review@2"
    review_report_path.write_bytes(review_report_bytes)
    review_report_sha = sha256_hex(review_report_bytes)

    spec = dispatch_api.DispatchSpec(
        "D-204",
        "worker",
        "DRW-0029/T01",
        dispatch_api.Runner("fake", "offline", "fixture"),
        30,
        "dispatch/DRW-0029/T01/prompt.md",
        "d" * 64,
        stage="build",
        drawing_id="DRW-0029",
        drawing_revision=1,
    )
    add("dispatch.requested", dispatch_api.requested_payload(spec) | {"task_id": "T01"}, obj={"kind": "dispatch", "id": "D-204"})
    add("dispatch.started", {"dispatch_id": "D-204", "prompt_sha256": "e" * 64}, obj={"kind": "dispatch", "id": "D-204"})
    add(
        "dispatch.ended",
        {
            "dispatch_id": "D-204",
            "outcome": "returned",
            "exit_code": 0,
            "error_class": None,
            "excerpt": {"summary": "done"},
            "tier": None,
            "blocked_code": None,
            "task_id": "T01",
        },
        obj={"kind": "dispatch", "id": "D-204"},
    )
    add("task.completed", {"task_id": "T01", "drawing_id": "DRW-0029"}, obj={"kind": "task", "id": "DRW-0029/T01"})
    add(
        "review.requested",
        {
            "review_id": "REV-204",
            "dispatch_id": "D-204",
            "package": {"path": bundle_binding.path, "sha256": bundle_binding.sha256},
            "channels": ["offline"],
            "rubric": "code",
            "checklist": {},
            "task_id": "T01",
        },
        obj={"kind": "review", "id": "REV-204"},
    )
    add(
        "finding.disputed",
        {"fid": "F-01", "review_id": "REV-204", "reason": "first argue with evidence", "evidence": [evidence_rel]},
        obj={"kind": "review", "id": "REV-204"},
        role="worker",
    )
    if rotate_mid:
        store.rotate()

    # Managed debt tables (used ONLY in stage=close L4; never loaded in normal L1-L3)
    p2_path = root / "reviews" / "P2-DEBT.json"
    p2_path.write_text(
        json.dumps({
            "schema": "codist/p2-debt@1",
            "items": [
                {
                    "id": "P2-M9-1",
                    "severity": "p2",
                    "status": "open",
                    "owner": "supervisor",
                    "due": "2026-12-10",
                    "artifact": "drawings/DRW-0029.md",
                    "summary": "managed open p2 debt item",
                },
                {
                    "id": "P2-M9-WAIVED",
                    "severity": "p2",
                    "status": "waived",
                    "owner": "supervisor",
                    "due": "2026-12-10",
                    "artifact": "drawings/DRW-0029.md",
                    "summary": "active waived p2 item for L2",
                    "waiver": {"authorization": "operator@2026-11-28:fixture", "expires_at": (NOW + timedelta(days=5)).isoformat()},
                },
            ],
        }),
        encoding="utf-8",
    )
    layers_path = root / "arch" / "layers-allowlist.json"
    layers_path.write_text(
        json.dumps([{"from": "domain_x", "to": "io_y", "owner": "supervisor", "due": "M9@2026-12-31", "reason": "anchors M9"}]),
        encoding="utf-8",
    )
    run_debt_path = root / "drawings" / "RUN-DEBT.json"
    run_debt_path.write_text(
        json.dumps({
            "schema": "codist/run-debt@1",
            "owner": "supervisor",
            "due": "2026-11-20",
            "items": [{
                "drawing": "DRW-0029",
                "rev": 1,
                "task": "T01",
                "run": "C-01",
                "expected": "X-01",
                "cmd": "{python} -V",
                "reason": "managed run debt",
                "target_milestone": "M9",
            }],
        }),
        encoding="utf-8",
    )
    teaching_path = root / "docs" / "teaching" / "M9.json"
    teaching_path.parent.mkdir(parents=True, exist_ok=True)
    teaching_path.write_text(
        json.dumps({
            "schema": "codist/teaching@1",
            "milestone": "M9",
            "zero_hits": False,
            "increments": [],
            "debt": [{"id": "TEACH-M9-01", "owner": "supervisor", "due": "2026-12-15", "status": "open", "reason": "teaching debt"}],
        }),
        encoding="utf-8",
    )
    agents_cfg = root / ".codist" / "agents.json"
    agents_cfg.parent.mkdir(parents=True, exist_ok=True)
    agents_cfg.write_text(json.dumps({"max_self_review_rounds": 3}), encoding="utf-8")

    return {
        "root": root,
        "store": store,
        "add": add,
        "arch_block": arch_block,
        "drw_hash": drw_hash,
        "drw_obj": drw_obj,
        "evidence_rel": evidence_rel,
        "evidence_path": evidence_path,
        "evidence_sha": evidence_sha,
        "review_report_rel": review_report_rel,
        "review_report_path": review_report_path,
        "review_report_sha": review_report_sha,
        "bundle": bundle_obj,
        "bundle_binding": bundle_binding,
        "l4_only_files": {layers_path.resolve(), run_debt_path.resolve(), teaching_path.resolve()},
        "close_stage": close_stage,
    }


class LedgerView(unittest.TestCase):
    """AC-204/c2: REQ-11 three-layer adjudication recording + dual-fixture L1–L3 / stage=close L1–L4 rebuild parity."""

    def test_adjudication_rebuilds_l1_to_l3_normal_and_l4_on_close_with_debt(self) -> None:
        mod = _require_authority(self)
        recorder_cls = getattr(mod, "AdjudicationRecorder", None)
        self.assertIsNotNone(recorder_cls, "supervisor_authority#AdjudicationRecorder is not implemented yet")
        record_fn = getattr(supervisor.SupervisorDryRunCli, "record_adjudication", None)
        self.assertIsNotNone(record_fn, "supervisor.SupervisorDryRunCli.record_adjudication CLI orchestration is not implemented yet")

        # ------------------------------------------------------------------
        # Fixture 1: Ordinary stage -> real CLI `codist.supervisor adjudicate`,
        # lease auth (F-11), report_sha256 binding (F-04), crash-recovery &
        # idempotency (F-09), ops/evidence bounds (F-10), L1-L3 rebuild parity!
        # ------------------------------------------------------------------
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp_home:
            with patch.dict(os.environ, {"CODIST_HOME": tmp_home}):
                root1 = Path(tmp1).resolve()
                fx1 = _seed_adjudication_workspace(root1, close_stage=False)
                store1: ledger_store.Ledger = fx1["store"]  # type: ignore[assignment]
                lease_env1 = _bind_supervisor_lease(root1, tmp_home)
                head_before = store1.last()
                self.assertIsNotNone(head_before)

                req_file = root1 / "run" / "adj-req.json"
                req_file.parent.mkdir(parents=True, exist_ok=True)
                req_payload = {
                    "action": mod.ACTION_ADJUDICATE_FINDING,
                    "target": "DRW-0029/T01",
                    "task_id": "T01",
                    "drawing_id": "DRW-0029",
                    "fid": "F-01",
                    "review_id": "REV-204",
                    "review_report_path": fx1["review_report_rel"],
                    "reason": "adjudicate first argue using external evidence",
                    "evidence_paths": [str(fx1["evidence_rel"])],
                    "verdict": "dismissed",
                    "idempotency_key": "adj-c2-fix1",
                }
                req_file.write_text(json.dumps(req_payload), encoding="utf-8")

                # F-14 negative: write request file MUST NOT override trusted clock via 'at'
                bad_at_file = root1 / "run" / "adj-bad-at.json"
                bad_at_file.write_text(json.dumps({**req_payload, "at": (NOW - timedelta(days=30)).isoformat()}), encoding="utf-8")
                with patch.dict(os.environ, lease_env1), patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    bad_at_err = io.StringIO()
                    with redirect_stdout(io.StringIO()), redirect_stderr(bad_at_err):
                        bad_at_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(bad_at_file), "--json"])
                self.assertEqual(bad_at_rc, 2)
                self.assertIn("E_FIELD_OUT_OF_RANGE", bad_at_err.getvalue())
                # F-09 negative: non-bool still_objecting ("false") in request file MUST be rejected, never coerced to True!
                bad_so_file = root1 / "run" / "adj-bad-so.json"
                bad_so_file.write_text(json.dumps({**req_payload, "still_objecting": "false"}), encoding="utf-8")
                with patch.dict(os.environ, lease_env1), patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    bad_so_err = io.StringIO()
                    with redirect_stdout(io.StringIO()), redirect_stderr(bad_so_err):
                        bad_so_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(bad_so_file), "--json"])
                self.assertEqual(bad_so_rc, 2)
                self.assertIn("E_FIELD_OUT_OF_RANGE", bad_so_err.getvalue())
                self.assertEqual(store1.last()["seq"], head_before["seq"])

                # F-11 negative: calling production CLI `adjudicate` without valid lease env is rejected (exit 2)
                buf_err = io.StringIO()
                with patch.object(supervisor.clock, "utc_now", return_value=NOW), redirect_stdout(io.StringIO()), redirect_stderr(buf_err):
                    unauth_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(req_file), "--json"])
                self.assertEqual(unauth_rc, 2)
                self.assertTrue(any(ev["type"] == "capability.denied" for ev in store1.verified_events()))
                head_before = store1.last()
                self.assertIsNotNone(head_before)

                # F-16 negative: adjudicating a finding NOT present in REV-204.json or mismatched review_id is rejected before ledger write
                cli = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
                with patch.dict(os.environ, lease_env1):
                    for bad_fid, bad_rid in (("F-99", "REV-204"), ("F-01", "REV-WRONG")):
                        with self.assertRaises(mod.AuthorityError) as f16_err:
                            cli.record_adjudication(
                                root1,
                                mod.AuthorityRequest(
                                    action=mod.ACTION_ADJUDICATE_FINDING,
                                    actor_role="supervisor",
                                    actor_id="codist.supervisor",
                                    target="DRW-0029/T01",
                                    task_id="T01",
                                    drawing_id="DRW-0029",
                                    fid=bad_fid,
                                    review_id=bad_rid,
                                    review_report_path=str(fx1["review_report_rel"]),
                                    reason="non-existent finding or mismatched review_id",
                                ),
                                now=NOW,
                                evidence_paths=(str(fx1["evidence_rel"]),),
                                verdict="dismissed",
                            )
                        self.assertEqual(f16_err.exception.code, "E_FIELD_OUT_OF_RANGE")

                    # F-10 negative: exceeding MAX_EVIDENCE_ITEMS or ops_max_bytes fails BEFORE ledger append
                    with self.assertRaises(mod.AuthorityError) as over_ev:
                        cli.record_adjudication(
                            root1,
                            mod.AuthorityRequest(
                                action=mod.ACTION_ADJUDICATE_FINDING,
                                actor_role="supervisor",
                                actor_id="codist.supervisor",
                                target="DRW-0029/T01",
                                task_id="T01",
                                drawing_id="DRW-0029",
                                fid="F-01",
                                review_id="REV-204",
                                review_report_path=str(fx1["review_report_rel"]),
                                reason="too many evidence files",
                            ),
                            now=NOW,
                            evidence_paths=tuple(str(fx1["evidence_rel"]) for _ in range(mod.MAX_EVIDENCE_ITEMS + 1)),
                            verdict="dismissed",
                        )
                    self.assertEqual(over_ev.exception.code, "E_FIELD_OUT_OF_RANGE")
                    with self.assertRaises(mod.AuthorityError) as tiny_ops:
                        cli.record_adjudication(
                            root1,
                            mod.AuthorityRequest(
                                action=mod.ACTION_ADJUDICATE_FINDING,
                                actor_role="supervisor",
                                actor_id="codist.supervisor",
                                target="DRW-0029/T01",
                                task_id="T01",
                                drawing_id="DRW-0029",
                                fid="F-01",
                                review_id="REV-204",
                                review_report_path=str(fx1["review_report_rel"]),
                                reason="ops max bytes guard",
                            ),
                            now=NOW,
                            evidence_paths=(str(fx1["evidence_rel"]),),
                            verdict="dismissed",
                            ops_max_bytes=120,
                        )
                    self.assertEqual(tiny_ops.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(store1.last()["seq"], head_before["seq"])

                # F-09 crash-recovery (write-ahead journal):
                # (a) OpsLog.append fails after ledger commit -> retry via real CLI backfills ops without duplicating ledger!
                with patch.dict(os.environ, lease_env1), patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    with patch.object(supervisor_loop.OpsLog, "append", side_effect=OSError("disk full")):
                        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                            fail_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(req_file), "--json"])
                    self.assertEqual(fail_rc, 3)
                    adj_events_mid = [ev for ev in store1.verified_events() if ev["type"] == "finding.adjudicated"]
                    self.assertEqual(len(adj_events_mid), 1)
                    # Per-key journal already exists on disk in pending state before ledger append completed ops (F-06/F-07)
                    j1_path = root1 / "run" / "supervisor" / supervisor._adj_name("adj-c2-fix1")
                    j_mid = json.loads(j1_path.read_text(encoding="utf-8"))
                    self.assertEqual(j_mid["state"], "pending")
                    self.assertFalse((root1 / "run" / "supervisor" / "adjudication-journal.json").exists())

                    # F-01 + F-09 retry via real CLI `codist.supervisor adjudicate` backfills ops.jsonl with original seq!
                    buf_out = io.StringIO()
                    with redirect_stdout(buf_out), redirect_stderr(io.StringIO()):
                        ok_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(req_file), "--json"])
                    self.assertEqual(ok_rc, 0)
                    res1 = json.loads(buf_out.getvalue())
                    self.assertTrue(res1["ok"])
                    self.assertTrue(res1["replayed"])
                    self.assertEqual(len([ev for ev in store1.verified_events() if ev["type"] == "finding.adjudicated"]), 1)

                    # F-13 + F-09: committed journal replay preserves FULL response schema (decision.actor_id, record.schema/at/ledger_events) even after ops.jsonl is cleared/rotated!
                    buf_out2 = io.StringIO()
                    with redirect_stdout(buf_out2), redirect_stderr(io.StringIO()):
                        ok_rc2 = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(req_file), "--json"])
                    self.assertEqual(ok_rc2, 0)
                    res1_replay = json.loads(buf_out2.getvalue())
                    self.assertEqual(res1_replay, res1)
                    self.assertIn("actor_id", res1_replay["decision"])
                    self.assertEqual(res1_replay["record"]["schema"], mod.ADJUDICATION_SCHEMA)
                    self.assertIn("ledger_events", res1_replay["record"])
                    self.assertEqual(len([ev for ev in store1.verified_events() if ev["type"] == "finding.adjudicated"]), 1)

                    # F-05: committed journal replay diverges from ledger (missing seq, wrong seq, OR empty planned+committed_seqs) -> raises conflict!
                    j_saved_bytes = j1_path.read_bytes()
                    req1_obj, req1_opts = mod.request_from_mapping(req_payload)
                    for mut_label, mut in (
                        ("missing_seq", {"committed_seqs": [999999]}),
                        ("wrong_seq", {"committed_seqs": [1]}),
                        ("both_empty", {"committed_seqs": [], "planned": []}),
                    ):
                        j_bad = {**json.loads(j_saved_bytes), **mut}
                        j1_path.write_bytes(canonical_bytes(j_bad) + b"\n")
                        with self.assertRaises(mod.AuthorityError, msg=mut_label) as div_err:
                            cli.record_adjudication(root1, req1_obj, now=NOW, evidence_paths=req1_opts["evidence_paths"], verdict=req1_opts["verdict"], idempotency_key=req1_opts["idempotency_key"])
                        self.assertEqual(div_err.exception.kind, "conflict")
                    j1_path.write_bytes(j_saved_bytes)

                    # F-04: interleaved lease rotation AFTER initial authorize and BEFORE ledger commit blocks stale session from writing journal/ledger/ops!
                    guard_iv = supervisor.SupervisorLeaseGuard(root1, codist_home=tmp_home, now_fn=lambda: NOW)
                    iv_lease = guard_iv.store.read()
                    assert iv_lease is not None
                    iv_seq_before = store1.last()["seq"]
                    iv_j_before = sorted(p.name for p in (root1 / "run" / "supervisor").glob("adj-*.json"))
                    real_hash_ev = supervisor._hash_evidence_file
                    rotated_once = {"done": False}
                    def rotate_mid_call(*a, **kw):
                        res_h = real_hash_ev(*a, **kw)
                        if not rotated_once["done"]:
                            rotated_once["done"] = True
                            guard_iv.rotate("sup-interleaved-epoch", expected_epoch=iv_lease.epoch, current_lease_key=iv_lease.lease_key, now=NOW)
                        return res_h
                    with patch.object(supervisor, "_hash_evidence_file", rotate_mid_call):
                        with self.assertRaises(supervisor_lease.LeaseError) as stale_ep_err:
                            cli.record_adjudication(
                                root1,
                                mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="stale epoch write", arch_id="ARCH-0001", base_arch=fx1["arch_block"], candidate_arch=_clone_arch(fx1["arch_block"])),
                                now=NOW,
                                evidence_paths=(str(fx1["evidence_rel"]),),
                                idempotency_key="adj-stale-epoch-interleaved",
                            )
                    self.assertEqual(stale_ep_err.exception.code, "E_SCOPE_DRIFT")
                    # Zero new adjudication journal files & zero proposal.decided events; only capability.denied recorded!
                    self.assertEqual(sorted(p.name for p in (root1 / "run" / "supervisor").glob("adj-*.json")), iv_j_before)
                    new_evs_iv = [ev for ev in store1.verified_events() if ev["seq"] > iv_seq_before]
                    self.assertEqual([ev["type"] for ev in new_evs_iv], ["capability.denied"])
                    # Refresh lease_env1 to active rotated lease for subsequent calls in this test
                    iv_new = guard_iv.store.read()
                    assert iv_new is not None
                    lease_env1 = {
                        supervisor_lease.ENV_ROLE: "supervisor",
                        supervisor_lease.ENV_SESSION: iv_new.session_id,
                        supervisor_lease.ENV_EPOCH: str(iv_new.epoch),
                        supervisor_lease.ENV_KEY: iv_new.lease_key,
                        supervisor_lease.ENV_ACTOR: f"supervisor:{iv_new.session_id}",
                    }
                    os.environ.update(lease_env1)

                    # F-12: same explicit idempotency_key with different request content raises conflict (exit 2)
                    conflict_file = root1 / "run" / "adj-conflict.json"
                    conflict_file.write_text(json.dumps({**req_payload, "verdict": "upheld"}), encoding="utf-8")
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                        conf_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(conflict_file), "--json"])
                    self.assertEqual(conf_rc, 2)

                # F-16 downstream consumption parity: submit._gate_findings closes argued F-01 using our committed finding.adjudicated!
                rev204_doc = json.loads((root1 / str(fx1["review_report_rel"])).read_bytes())
                submit._gate_findings(root1, {}, rev204_doc, str(fx1["review_report_rel"]), str(fx1["review_report_sha"]), store1.verified_events(), NOW.isoformat(), None)

                self.assertTrue(res1["allowed"])
                self.assertEqual(len(res1["committed_events"]), 1)
                adj_ev1 = res1["committed_events"][0]
                self.assertEqual(adj_ev1["type"], "finding.adjudicated")
                self.assertEqual(adj_ev1["payload"]["fid"], "F-01")
                self.assertEqual(adj_ev1["payload"]["verdict"], "dismissed")
                # F-04: report_sha256 MUST equal the adjudicated review report digest (submit.py:307), NOT the Markdown evidence digest!
                self.assertEqual(adj_ev1["payload"]["report_sha256"], fx1["review_report_sha"])
                self.assertNotEqual(adj_ev1["payload"]["report_sha256"], fx1["evidence_sha"])
                self.assertNotIn("SECRET_ADJUDICATION_EVIDENCE_BODY", json.dumps(adj_ev1))
                self.assertNotIn("SECRET_REVIEW_BODY_DO_NOT_INLINE", json.dumps(adj_ev1))

                # Verify REQ-11 three layers in both returned record and run/supervisor/ops.jsonl
                rec1 = res1["record"]
                self.assertTrue(rec1["summary"])
                self.assertEqual(rec1["snapshot"]["ledger_segment"], "current.jsonl")
                self.assertEqual(rec1["snapshot"]["ledger_seq"], head_before["seq"])
                self.assertEqual(rec1["snapshot"]["drawing_id"], "DRW-0029")
                self.assertEqual(rec1["snapshot"]["drawing_rev"], 1)
                self.assertEqual(rec1["snapshot"]["task_id"], "T01")
                self.assertEqual(rec1["snapshot"]["task_state"], flow_model.REVIEWING)
                self.assertEqual(
                    rec1["evidence"],
                    [
                        {"path": fx1["evidence_rel"], "sha256": fx1["evidence_sha"]},
                        {"path": fx1["review_report_rel"], "sha256": fx1["review_report_sha"]},
                    ],
                )

                ops_path = root1 / "run" / "supervisor" / "ops.jsonl"
                self.assertTrue(ops_path.is_file())
                ops_raw = ops_path.read_text(encoding="utf-8")
                self.assertNotIn("SECRET_ADJUDICATION_EVIDENCE_BODY", ops_raw)
                self.assertNotIn("SECRET_REVIEW_BODY_DO_NOT_INLINE", ops_raw)
                ops_entries = [json.loads(line) for line in ops_raw.splitlines() if line.strip()]
                self.assertEqual(len(ops_entries), 1)
                ops_data = ops_entries[0]["data"]
                self.assertEqual(ops_data["summary"], rec1["summary"])
                self.assertEqual(ops_data["snapshot"], rec1["snapshot"])
                self.assertEqual(ops_data["evidence"], rec1["evidence"])
                self.assertEqual(ops_data["committed_seqs"], [adj_ev1["seq"]])

                # Project L1-L3 while ensuring L4-only debt files & external evidence are NEVER opened
                query_now = NOW + timedelta(seconds=10)
                forbidden_opens = set(fx1["l4_only_files"]) | {fx1["evidence_path"].resolve(), fx1["review_report_path"].resolve()}  # type: ignore[arg-type]
                real_path_open = Path.open
                real_builtin_open = builtins.open

                def guard_path_open(path_obj: Path, *args, **kwargs):
                    self.assertNotIn(path_obj.resolve(), forbidden_opens, f"L1-L3 must not open {path_obj}")
                    return real_path_open(path_obj, *args, **kwargs)

                def guard_builtin_open(file, *args, **kwargs):
                    if isinstance(file, (str, os.PathLike)):
                        self.assertNotIn(Path(file).resolve(), forbidden_opens, f"L1-L3 must not open {file}")
                    return real_builtin_open(file, *args, **kwargs)

                rebuilder = ledger_view.FourTierRebuild(root1)
                with patch.object(Path, "open", guard_path_open), patch.object(builtins, "open", guard_builtin_open):
                    before_l13 = rebuilder.rebuild_all(now=query_now, tiers=(1, 2, 3))
                    with self.assertRaises(ledger_query.ViewInputError) as l4_rej:
                        rebuilder.build(4, now=query_now)
                    self.assertEqual(l4_rej.exception.code, "E_FIELD_OUT_OF_RANGE")

                self.assertIsNotNone(before_l13[1])
                self.assertIsNotNone(before_l13[2])
                self.assertIsNotNone(before_l13[3])
                l3_data1 = json.loads(before_l13[3])
                self.assertTrue(
                    any(item["seq"] == adj_ev1["seq"] and item["type"] == "finding.adjudicated" for item in l3_data1["events"]),
                    "L3 must contain committed adjudication event with seq",
                )

                # Delete cache (HEAD.json) and rebuild L1-L3 byte-for-byte
                self.assertTrue(store1.head_path.is_file())
                store1.head_path.unlink()
                with patch.object(Path, "open", guard_path_open), patch.object(builtins, "open", guard_builtin_open):
                    after_l13 = rebuilder.rebuild_all(now=query_now, tiers=(1, 2, 3))
                self.assertFalse(store1.head_path.exists(), "cacheless L1-L3 rebuild must stay read-only")
                for tier in (1, 2, 3):
                    self.assertEqual(after_l13[tier], before_l13[tier], f"normal-stage L{tier} mismatch after cache delete")

                # F-05 + F-07 + F-08 + F-09 + F-12 + F-13:
                # - Allowed ARCH adjudication requires external evidence & commits proposal.decided (visible in L3!)
                # - Partial multi-event crash recovers cleanly EVEN AFTER supervisor lease handover (new session_id)!
                # - Old-revision task event (object.rev=1) does NOT overwrite rev=2 snapshot state!
                with patch.dict(os.environ, lease_env1):
                    b_arch: dict[str, object] = fx1["arch_block"]  # type: ignore[assignment]
                    add_adr = _clone_arch(b_arch)
                    add_adr["adrs"].append({"id": "ADR-003", "gap": "g", "options": "o", "decision": "d", "owner": "supervisor", "revisit": "r"})
                    del_adr = _clone_arch(b_arch)
                    del_adr["adrs"] = [del_adr["adrs"][0]]
                    # F-05 negative: allowed ARCH adjudication without external evidence MUST fail (REQ-11)
                    with self.assertRaises(mod.AuthorityError) as no_ev_err:
                        cli.record_adjudication(
                            root1,
                            mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="same reason", arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=add_adr),
                            now=NOW,
                        )
                    self.assertEqual(no_ev_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                    # F-05 positive: allowed ARCH adjudication with evidence commits proposal.decided and appears in L3!
                    # F-06: writing a second distinct adjudication key uses its own per-key journal file and leaves the first key's journal untouched!
                    j1_stat_before = j1_path.stat()
                    arch_allow_res = cli.record_adjudication(
                        root1,
                        mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="same reason", arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=add_adr),
                        now=NOW,
                        evidence_paths=(str(fx1["evidence_rel"]),),
                    )
                    self.assertEqual((j1_path.stat().st_mtime_ns, j1_path.stat().st_size), (j1_stat_before.st_mtime_ns, j1_stat_before.st_size))
                    self.assertTrue(arch_allow_res["ok"])
                    self.assertEqual([ev["type"] for ev in arch_allow_res["committed_events"]], ["proposal.decided"])
                    l3_after_arch = json.loads(rebuilder.build(3, now=query_now))
                    self.assertTrue(any(item["seq"] == arch_allow_res["committed_events"][0]["seq"] and item["type"] == "proposal.decided" for item in l3_after_arch["events"]))

                    # F-08: oversized journal (34,000-char reason duplicated across decision & record.decision > 64 KiB) is rejected BEFORE any ledger/journal/ops side effect;
                    # boundary-fitting long reason (< 64 KiB) commits AND replays cleanly via _read_journal!
                    seq_f08 = store1.last()["seq"]
                    j_before_f08 = sorted(p.name for p in (root1 / "run" / "supervisor").glob("adj-*.json"))
                    with self.assertRaises(mod.AuthorityError) as big_j_err:
                        cli.record_adjudication(
                            root1,
                            mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="R" * 34000, arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=add_adr),
                            now=NOW,
                            evidence_paths=(str(fx1["evidence_rel"]),),
                            idempotency_key="adj-f08-oversized",
                        )
                    self.assertEqual(big_j_err.exception.path, "/journal")
                    self.assertEqual(store1.last()["seq"], seq_f08)
                    self.assertEqual(sorted(p.name for p in (root1 / "run" / "supervisor").glob("adj-*.json")), j_before_f08)
                    fit_req = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="B" * 20000, arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=add_adr)
                    fit_r1 = cli.record_adjudication(root1, fit_req, now=NOW, evidence_paths=(str(fx1["evidence_rel"]),), idempotency_key="adj-f08-boundary-fit")
                    fit_r2 = cli.record_adjudication(root1, fit_req, now=NOW, evidence_paths=(str(fx1["evidence_rel"]),), idempotency_key="adj-f08-boundary-fit")
                    self.assertTrue(fit_r1["ok"] and fit_r2["ok"] and fit_r2["replayed"])
                    self.assertEqual(fit_r2["committed_events"], fit_r1["committed_events"])

                    # F-09: legacy adjudication-journal.json present blocks per-key adjudication with conflict and zero ledger append!
                    legacy_j = root1 / "run" / "supervisor" / "adjudication-journal.json"
                    legacy_j.write_text('{"legacy-key":{"state":"committed"}}\n', encoding="utf-8")
                    seq_f09 = store1.last()["seq"]
                    try:
                        with self.assertRaises(mod.AuthorityError) as leg_err:
                            cli.record_adjudication(
                                root1,
                                mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="retry after upgrade", arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=add_adr),
                                now=NOW,
                                evidence_paths=(str(fx1["evidence_rel"]),),
                                idempotency_key="legacy-key",
                            )
                        self.assertEqual(leg_err.exception.kind, "conflict")
                        self.assertEqual(store1.last()["seq"], seq_f09)
                    finally:
                        legacy_j.unlink(missing_ok=True)

                    # F-08 + F-09 partial multi-event crash followed by supervisor session handover -> new lease recovers old journal!
                    arch_deny_req = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="DRW-0029/T01", task_id="T01", drawing_id="DRW-0029", reason="same reason", arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=del_adr)
                    real_append = ledger_store.Ledger.append
                    calls = {"n": 0}
                    def crash_on_second(self_store, *a, **kw):
                        calls["n"] += 1
                        if calls["n"] == 2:
                            raise OSError("simulated crash after event 1 of 2")
                        return real_append(self_store, *a, **kw)
                    with patch.object(ledger_store.Ledger, "append", crash_on_second):
                        with self.assertRaises(OSError):
                            cli.record_adjudication(root1, arch_deny_req, now=NOW)
                # Rotate supervisor lease to sup-session-handover (simulating real handover mid-recovery!)
                guard1 = supervisor.SupervisorLeaseGuard(root1, codist_home=tmp_home, now_fn=lambda: NOW)
                old_lease = guard1.store.read()
                assert old_lease is not None
                new_lease = guard1.rotate("sup-session-handover", expected_epoch=old_lease.epoch, current_lease_key=old_lease.lease_key, now=NOW)
                handover_env = {
                    supervisor_lease.ENV_ROLE: "supervisor",
                    supervisor_lease.ENV_SESSION: new_lease.session_id,
                    supervisor_lease.ENV_EPOCH: str(new_lease.epoch),
                    supervisor_lease.ENV_KEY: new_lease.lease_key,
                    supervisor_lease.ENV_ACTOR: f"supervisor:{new_lease.session_id}",
                }
                with patch.dict(os.environ, handover_env):
                    arch_deny_recovered = cli.record_adjudication(root1, arch_deny_req, now=NOW)
                    self.assertFalse(arch_deny_recovered["ok"])
                    self.assertTrue(arch_deny_recovered["replayed"])
                    self.assertEqual([ev["type"] for ev in arch_deny_recovered["committed_events"]], ["capability.denied", "task.blocked"])
                    self.assertEqual(len({ev["seq"] for ev in arch_deny_recovered["committed_events"]}), 2)
                    self.assertEqual(len([ev for ev in store1.verified_events() if ev["type"] == "task.blocked"]), 1)
                    # Replay after ops.jsonl rotation/removal still returns full schema from permanent journal without duplicating ledger!
                    ops_path.unlink()
                    arch_deny_after_rot = cli.record_adjudication(root1, arch_deny_req, now=NOW)
                    self.assertEqual(arch_deny_after_rot, arch_deny_recovered)
                    self.assertEqual(len([ev for ev in store1.verified_events() if ev["type"] == "task.blocked"]), 1)

                    # F-10: pending recovery MUST cross-check planned == result_base.record.ledger_events (plus state/base_seq)
                    # BEFORE any ledger, ops, or journal write; a truncated pending.planned raises conflict with zero side effects!
                    f10_idem = "adj-f10-truncated-pending"
                    f10_req = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="DRW-0029/T01", task_id="T01", drawing_id="DRW-0029", reason="f10 two-event pending check", arch_id="ARCH-0001", base_arch=b_arch, candidate_arch=del_adr)
                    f10_calls = {"n": 0}
                    def crash_f10_second(self_store, *a, **kw):
                        f10_calls["n"] += 1
                        if f10_calls["n"] == 2:
                            raise OSError("simulated crash after event 1 of 2 (F-10)")
                        return real_append(self_store, *a, **kw)
                    with patch.object(ledger_store.Ledger, "append", crash_f10_second):
                        with self.assertRaises(OSError):
                            cli.record_adjudication(root1, f10_req, now=NOW, idempotency_key=f10_idem)
                    f10_jpath = root1 / "run" / "supervisor" / supervisor._adj_name(f10_idem)
                    f10_intact = f10_jpath.read_bytes()
                    f10_doc = json.loads(f10_intact)
                    self.assertEqual(f10_doc["state"], "pending")
                    self.assertEqual(len(f10_doc["planned"]), 2)
                    seq_f10 = store1.last()["seq"]
                    ops_f10 = len(supervisor_loop.read_ops_logs(root1))
                    for bad_label, bad_mut in (
                        ("truncated_planned", {"planned": f10_doc["planned"][:1]}),
                        ("empty_planned", {"planned": []}),
                        ("bogus_state", {"state": "corrupted"}),
                        ("rolled_back_base_seq", {"base_seq": seq_f10 + 10}),
                        ("shifted_forward_base_seq", {"base_seq": seq_f10}),
                        ("empty_ops_data", {"ops_data": {}}),
                        ("ops_data_missing_summary", {"ops_data": {k: v for k, v in f10_doc["ops_data"].items() if k != "summary"}}),
                    ):
                        bad_bytes = canonical_bytes({**f10_doc, **bad_mut}) + b"\n"
                        f10_jpath.write_bytes(bad_bytes)
                        with self.assertRaises(mod.AuthorityError, msg=bad_label) as f10_err:
                            cli.record_adjudication(root1, f10_req, now=NOW, idempotency_key=f10_idem)
                        self.assertEqual(f10_err.exception.kind, "conflict", bad_label)
                        self.assertEqual(f10_err.exception.path, "/journal", bad_label)
                        self.assertEqual(store1.last()["seq"], seq_f10, bad_label)
                        self.assertEqual(len(supervisor_loop.read_ops_logs(root1)), ops_f10, bad_label)
                        self.assertEqual(f10_jpath.read_bytes(), bad_bytes, bad_label)
                    # Restore intact pending journal -> idempotent recovery appends only the missing second event and commits cleanly
                    f10_jpath.write_bytes(f10_intact)
                    f10_rec = cli.record_adjudication(root1, f10_req, now=NOW, idempotency_key=f10_idem)
                    self.assertFalse(f10_rec["ok"])
                    self.assertTrue(f10_rec["replayed"])
                    self.assertEqual([ev["type"] for ev in f10_rec["committed_events"]], ["capability.denied", "task.blocked"])
                    self.assertEqual(store1.last()["seq"], seq_f10 + 1)
                    self.assertEqual(cli.record_adjudication(root1, f10_req, now=NOW, idempotency_key=f10_idem), f10_rec)
                    # F-02 + F-09: committed replay MUST reject tampered result_base.ok/allowed OR missing/wrong ops_entry.at!
                    f10_committed_bytes = f10_jpath.read_bytes()
                    f10_committed_doc = json.loads(f10_committed_bytes)
                    for tamper_label, tamper_patch in (
                        ("flip_ok_only", {"result_base": {**f10_committed_doc["result_base"], "ok": True}}),
                        ("flip_all_allowed", {"result_base": {**f10_committed_doc["result_base"], "ok": True, "allowed": True, "decision": {**f10_committed_doc["result_base"]["decision"], "allowed": True}, "record": {**f10_committed_doc["result_base"]["record"], "allowed": True, "decision": {**f10_committed_doc["result_base"]["decision"], "allowed": True}}}}),
                        ("missing_ops_at", {"ops_entry": {k: v for k, v in f10_committed_doc["ops_entry"].items() if k != "at"}}),
                        ("wrong_ops_at", {"ops_entry": {**f10_committed_doc["ops_entry"], "at": supervisor_loop._format_iso(NOW + timedelta(seconds=1))}}),
                    ):
                        f10_jpath.write_bytes(canonical_bytes({**f10_committed_doc, **tamper_patch}) + b"\n")
                        with self.assertRaises(mod.AuthorityError, msg=tamper_label) as f02_err:
                            cli.record_adjudication(root1, f10_req, now=NOW, idempotency_key=f10_idem)
                        self.assertEqual(f02_err.exception.kind, "conflict", tamper_label)
                        self.assertEqual(f02_err.exception.path, "/journal", tamper_label)
                    f10_jpath.write_bytes(f10_committed_bytes)

                    # F-08: production CLI default UTC clock (clock.utc_now) writes UTC journal.at vs +08:00 record.at -> pending recovery & committed replay MUST both succeed!
                    utc_now = NOW.astimezone(timezone.utc)
                    utc_req_file = root1 / "run" / "adj-utc-req.json"
                    utc_req_file.write_text(json.dumps({
                        "action": mod.ACTION_ARCH_CHANGE,
                        "target": "ARCH-0001",
                        "arch_id": "ARCH-0001",
                        "base_arch": b_arch,
                        "candidate_arch": add_adr,
                        "reason": "utc clock roundtrip test",
                        "evidence_paths": [str(fx1["evidence_rel"])],
                        "idempotency_key": "adj-f08-utc-cli",
                    }), encoding="utf-8")
                    with patch.object(supervisor.clock, "utc_now", return_value=utc_now):
                        with patch.object(supervisor_loop.OpsLog, "append", side_effect=OSError("crash after UTC ledger append")):
                            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                                utc_fail_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(utc_req_file), "--json"])
                        self.assertEqual(utc_fail_rc, 3)
                        utc_jpath = root1 / "run" / "supervisor" / supervisor._adj_name("adj-f08-utc-cli")
                        utc_pending_doc = json.loads(utc_jpath.read_text(encoding="utf-8"))
                        self.assertTrue(utc_pending_doc["at"].endswith("+00:00"))
                        self.assertTrue(utc_pending_doc["result_base"]["record"]["at"].endswith("+08:00"))
                        buf_utc1 = io.StringIO()
                        with redirect_stdout(buf_utc1), redirect_stderr(io.StringIO()):
                            utc_rec_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(utc_req_file), "--json"])
                        self.assertEqual(utc_rec_rc, 0)
                        utc_res1 = json.loads(buf_utc1.getvalue())
                        self.assertTrue(utc_res1["ok"] and utc_res1["replayed"])
                        buf_utc2 = io.StringIO()
                        with redirect_stdout(buf_utc2), redirect_stderr(io.StringIO()):
                            utc_rep_rc = supervisor.main(["adjudicate", "--root", str(root1), "--request-file", str(utc_req_file), "--json"])
                        self.assertEqual(utc_rep_rc, 0)
                        self.assertEqual(json.loads(buf_utc2.getvalue()), utc_res1)

                # F-07: shared positive-int parser preserves leading-zero compatibility (18 zeros + '1' -> 1) while bounding digit magnitude
                self.assertEqual(supervisor._parse_positive_int("0000000000000000001", "/max-ticks"), 1)
                with self.assertRaises(supervisor_loop.SupervisorLoopError):
                    supervisor._parse_positive_int("0" * 19, "/max-ticks")
                with self.assertRaises(supervisor_loop.SupervisorLoopError):
                    supervisor._parse_positive_int("1" + "0" * 18, "/max-ticks")

                # F-11: worst-case seq-width reservation & recovery pre-check across decimal-digit boundary (seq 8 -> 9 -> 10)
                with tempfile.TemporaryDirectory() as tmp_f11, tempfile.TemporaryDirectory() as tmp_f11_home:
                    with patch.dict(os.environ, {"CODIST_HOME": tmp_f11_home}):
                        root_f11 = Path(tmp_f11).resolve()
                        store_f11 = ledger_store.Ledger(root_f11)
                        arch_f11 = _base_arch()
                        add_adr_f11 = _clone_arch(arch_f11)
                        add_adr_f11["adrs"].append({"id": "ADR-003", "gap": "g", "options": "o", "decision": "d", "owner": "supervisor", "revisit": "r"})
                        fixture_append(store_f11, "arch.registered", VALIDATOR_ACTOR, {"kind": "arch", "id": "ARCH-0001", "rev": 42}, {"arch_id": "ARCH-0001", "revision": 42, "arch_hash": arch_digest(arch_f11), "snapshot": {"path": "arch/ARCH-0001.rev42.md", "sha256": "a" * 64}}, at=(NOW - timedelta(minutes=20)).isoformat())
                        for idx in range(7):
                            store_f11.append("note.recorded", WORKER_ACTOR, {"kind": "system", "id": "supervisor"}, {"note_id": f"N-{idx}", "kind": "debt", "text": f"pad {idx}", "affects_current": False}, at=(NOW - timedelta(minutes=19 - idx)).isoformat())
                        self.assertEqual(store_f11.last()["seq"], 8)
                        ev_f11_rel = "run/f11-evidence.md"
                        (root_f11 / "run").mkdir(parents=True, exist_ok=True)
                        (root_f11 / ev_f11_rel).write_text("f11 boundary evidence\n", encoding="utf-8")
                        lease_f11 = _bind_supervisor_lease(root_f11, tmp_f11_home, session_id="sup-f11")
                        cli_f11 = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
                        with patch.dict(os.environ, lease_f11):
                            # Measure exact per-char journal size using a probe reason and derive boundary lengths
                            ev_f11_ref = supervisor._hash_evidence_file(root_f11, ev_f11_rel, "/evidence_paths/0")[1]
                            f11_idem = "adj-f11-digit-cross"
                            def _f11_sizes(n_chars: int, seq_val: int) -> int:
                                req_p = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="supervisor:sup-f11", target="ARCH-0001", reason="X" * n_chars, arch_id="ARCH-0001", base_arch=arch_f11, candidate_arch=add_adr_f11)
                                rec_p = mod.AdjudicationRecorder().plan(req_p, events=store_f11.verified_events(), now=NOW, evidence=(ev_f11_ref,), ledger_segment="current.jsonl", idempotency_key=f11_idem)
                                fp_p = mod.adjudication_request_fingerprint(req_p, (ev_f11_ref,), verdict=None, proposal_id=None, proposal_decision=None, capability_ref=None)
                                ops_p = {"at": supervisor_loop._format_iso(NOW), "data": rec_p.ops_payload([seq_val], idempotency_key=f11_idem), "event": rec_p.ops_event, "level": rec_p.ops_level}
                                pend_p = {"at": NOW.isoformat(), "base_seq": 8, "ops_data": rec_p.ops_data, "ops_event": rec_p.ops_event, "ops_level": rec_p.ops_level, "planned": [e.to_dict() for e in rec_p.ledger_events], "request_fingerprint": fp_p, "result_base": rec_p.cli_result([], {}), "state": "pending"}
                                return len(canonical_bytes({**pend_p, "committed_seqs": [seq_val], "ops_entry": ops_p, "state": "committed"})) + 1
                            base_len_9 = _f11_sizes(1000, 9)
                            n_naive = 1000 + (mod.MAX_REVIEW_REPORT_BYTES - base_len_9) // 2
                            while _f11_sizes(n_naive, 9) > mod.MAX_REVIEW_REPORT_BYTES:
                                n_naive -= 1
                            while _f11_sizes(n_naive + 1, 9) <= mod.MAX_REVIEW_REPORT_BYTES:
                                n_naive += 1
                            self.assertLessEqual(_f11_sizes(n_naive, 9), mod.MAX_REVIEW_REPORT_BYTES)
                            self.assertGreater(_f11_sizes(n_naive, 10), mod.MAX_REVIEW_REPORT_BYTES)
                            self.assertGreater(_f11_sizes(n_naive, 10**18 - 1), mod.MAX_REVIEW_REPORT_BYTES)
                            # F-06 + F-11: exact SAME idempotency_key as measured above — fits at seq=9, overflows reserved width -> rejected UPFRONT with zero writes!
                            with self.assertRaises(mod.AuthorityError) as f11_upfront:
                                cli_f11.record_adjudication(root_f11, mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="X" * n_naive, arch_id="ARCH-0001", base_arch=arch_f11, candidate_arch=add_adr_f11), now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem)
                            self.assertEqual(f11_upfront.exception.path, "/journal")
                            self.assertEqual(store_f11.last()["seq"], 8)
                            self.assertEqual(list((root_f11 / "run" / "supervisor").glob("adj-*.json")), [])

                            # Largest worst-case-fitting reason: crash after pending write (seq=8), concurrent write takes seq=9, recovery commits at seq=10!
                            n_safe = n_naive
                            while _f11_sizes(n_safe, 10**18 - 1) > mod.MAX_REVIEW_REPORT_BYTES:
                                n_safe -= 1
                            safe_req = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="X" * n_safe, arch_id="ARCH-0001", base_arch=arch_f11, candidate_arch=add_adr_f11)
                            with patch.object(ledger_store.Ledger, "append", side_effect=OSError("crash after pending before seq=9")):
                                with self.assertRaises(OSError):
                                    cli_f11.record_adjudication(root_f11, safe_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem)
                            # Intervening write consumes seq=9
                            ev9 = store_f11.append("note.recorded", WORKER_ACTOR, {"kind": "system", "id": "supervisor"}, {"note_id": "N-INTERVENE", "kind": "debt", "text": "takes seq 9", "affects_current": False}, at=(NOW - timedelta(seconds=1)).isoformat())
                            self.assertEqual(ev9["seq"], 9)
                            # Defense-in-depth recovery pre-check rejects tight ops_max_bytes OR oversized recovered journal BEFORE appending seq=10 or ops!
                            with self.assertRaises(mod.AuthorityError) as f11_rec_ops:
                                cli_f11.record_adjudication(root_f11, safe_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem, ops_max_bytes=120)
                            self.assertEqual(f11_rec_ops.exception.path, "/ops")
                            self.assertEqual(store_f11.last()["seq"], 9)
                            self.assertEqual(len(supervisor_loop.read_ops_logs(root_f11)), 0)
                            f11_jpath = root_f11 / "run" / "supervisor" / supervisor._adj_name(f11_idem)
                            f11_pending_saved = f11_jpath.read_bytes()
                            f11_jpath.write_bytes(canonical_bytes({**json.loads(f11_pending_saved), "_pad": "P" * 128}) + b"\n")
                            with self.assertRaises(mod.AuthorityError) as f11_rec_j:
                                cli_f11.record_adjudication(root_f11, safe_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem)
                            self.assertEqual(f11_rec_j.exception.path, "/journal")
                            self.assertEqual(store_f11.last()["seq"], 9)
                            self.assertEqual(len(supervisor_loop.read_ops_logs(root_f11)), 0)
                            f11_jpath.write_bytes(f11_pending_saved)
                            # Normal recovery commits at seq=10 (2 decimal digits), marks journal committed (<=65536), and replays identically!
                            f11_res = cli_f11.record_adjudication(root_f11, safe_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem)
                            self.assertTrue(f11_res["ok"] and f11_res["replayed"])
                            self.assertEqual([ev["seq"] for ev in f11_res["committed_events"]], [10])
                            self.assertLessEqual(f11_jpath.stat().st_size, mod.MAX_REVIEW_REPORT_BYTES)
                            self.assertEqual(json.loads(f11_jpath.read_text(encoding="utf-8"))["state"], "committed")
                            self.assertEqual(cli_f11.record_adjudication(root_f11, safe_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key=f11_idem), f11_res)
                            # F-05 + F-10: distinct idempotency keys with identical payload & timestamp NEVER steal each other's ledger events even when BOTH are pending (before ops), AND a corrupt unrelated sibling adj-*.json never blocks recovery!
                            corrupt_sibling = root_f11 / "run" / "supervisor" / "adj-0000corrupt0000.json"
                            corrupt_sibling.write_text("{corrupted sibling json", encoding="utf-8")
                            same_req = mod.AuthorityRequest(action=mod.ACTION_ARCH_CHANGE, actor_role="supervisor", actor_id="codist.supervisor", target="ARCH-0001", reason="shared identical request", arch_id="ARCH-0001", base_arch=arch_f11, candidate_arch=add_adr_f11)
                            with patch.object(ledger_store.Ledger, "append", side_effect=OSError("key-A crashes before ledger append")):
                                with self.assertRaises(OSError):
                                    cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-A")
                            # Key B commits ledger event seq_b, then crashes on OpsLog.append -> BOTH key-A and key-B are pending, zero ops entries!
                            with patch.object(supervisor_loop.OpsLog, "append", side_effect=OSError("key-B crashes after ledger append before ops")):
                                with self.assertRaises(OSError):
                                    cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-B")
                            seq_b = store_f11.last()["seq"]
                            # Recover key-A FIRST while key-B is still pending and corrupt sibling exists: key-A does NOT steal seq_b and appends its own seq_b + 1!
                            res_a = cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-A")
                            self.assertTrue(res_a["ok"] and res_a["replayed"])
                            seq_a = res_a["committed_events"][0]["seq"]
                            self.assertEqual(seq_a, seq_b + 1)
                            # Recover key-B SECOND: key-B matches its own persisted [op:...] event at seq_b with zero duplicate ledger append!
                            res_b = cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-B")
                            self.assertTrue(res_b["ok"] and res_b["replayed"])
                            self.assertEqual(res_b["committed_events"][0]["seq"], seq_b)
                            self.assertEqual(store_f11.last()["seq"], seq_a)
                            corrupt_sibling.unlink()
                            self.assertEqual(cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-B")["committed_events"][0]["seq"], seq_b)
                            self.assertEqual(cli_f11.record_adjudication(root_f11, same_req, now=NOW, evidence_paths=(ev_f11_rel,), idempotency_key="adj-f05-key-A")["committed_events"][0]["seq"], seq_a)

                # F-07 + F-13: snapshot isolates task state by revision (explicit object.rev=1 with no dispatch AND delayed rev=1 dispatch)
                # AND refuses conflicting dispatch/artifact/object/payload task or drawing coordinates (matching ledger_view._review_attribution)!
                rev_events = [
                    _event(1, "drawing.validated", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 1}, {"drawing_id": "DRW-0029", "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64, "task_ids": ["T01", "T02"]}, at=NOW - timedelta(minutes=12)),
                    _event(2, "drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 1}, {"drawing": {"id": "DRW-0029", "rev": 1}}, at=NOW - timedelta(minutes=11)),
                    _event(3, "dispatch.requested", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-REV1"}, dispatch_api.requested_payload(dispatch_api.DispatchSpec("D-REV1", "worker", "DRW-0029/T01", dispatch_api.Runner("fake", "offline", "fixture"), 30, "dispatch/DRW-0029/T01/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=1)) | {"task_id": "T01"}, at=NOW - timedelta(minutes=10)),
                    _event(4, "drawing.validated", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 2}, {"drawing_id": "DRW-0029", "revision": 2, "drawing_hash": "c" * 64, "json_hash": "d" * 64, "task_ids": ["T01", "T02"]}, at=NOW - timedelta(minutes=9)),
                    _event(5, "drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 2}, {"drawing": {"id": "DRW-0029", "rev": 2}}, at=NOW - timedelta(minutes=8)),
                    _event(6, "task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"drawing_id": "DRW-0029", "task_id": "T01"}, at=NOW - timedelta(minutes=7)),
                    _event(7, "task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"drawing_id": "DRW-0029", "task_id": "T01"}, at=NOW - timedelta(minutes=6)),
                    _event(8, "task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 1}, {"drawing_id": "DRW-0029", "task_id": "T01", "code": "BLOCK_VERDICT_CONFLICT", "suggested_action": "x", "default_if_ignored": "x"}, at=NOW - timedelta(minutes=5)),
                    _event(9, "review.requested", SUPERVISOR_ACTOR, {"kind": "review", "id": "code:D-REV1"}, {"review_id": "code:D-REV1", "dispatch_id": "D-REV1", "package": {}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=4)),
                    # F-07: review.requested with explicit object.rev=1 and NO dispatch_id must NOT advance rev=2 T01!
                    _event(10, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 1}, {"review_id": "rv-rev1-nodisp", "dispatch_id": "", "package": {}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=3, seconds=50)),
                    # F-13: dispatch d-t02 belongs to T02, while review.requested object & payload point to completed T01 -> conflict, must NOT advance T01!
                    _event(11, "task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T02", "rev": 2}, {"drawing_id": "DRW-0029", "task_id": "T02"}, at=NOW - timedelta(minutes=3, seconds=40)),
                    _event(12, "dispatch.requested", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-t02"}, dispatch_api.requested_payload(dispatch_api.DispatchSpec("d-t02", "worker", "DRW-0029/T02", dispatch_api.Runner("fake", "offline", "fixture"), 30, "dispatch/DRW-0029/T02/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=2)) | {"task_id": "T02"}, at=NOW - timedelta(minutes=3, seconds=30)),
                    _event(13, "dispatch.ended", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-t02"}, {"dispatch_id": "d-t02", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"summary": "done"}, "tier": None, "blocked_code": None, "task_id": "T02"}, at=NOW - timedelta(minutes=3, seconds=20)),
                    _event(14, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"review_id": "rv-disp-conflict", "dispatch_id": "d-t02", "package": {}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=3, seconds=10)),
                    # F-13: artifact conflict (artifact=T02 vs object/payload=T01), drawing conflict (DRW-0030 vs DRW-0029), dispatch.ended conflict (T01 vs T02)
                    _event(15, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"review_id": "rv-art-conflict", "dispatch_id": "", "package": {"artifact": "dispatch/DRW-0029/T02/code-bundle.json"}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=3)),
                    _event(16, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"review_id": "rv-drw-conflict", "dispatch_id": "", "package": {"artifact": "dispatch/DRW-0030/T01/code-bundle.json"}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=2, seconds=50)),
                    _event(17, "dispatch.requested", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-end-mismatch"}, dispatch_api.requested_payload(dispatch_api.DispatchSpec("d-end-mismatch", "worker", "DRW-0029/T01", dispatch_api.Runner("fake", "offline", "fixture"), 30, "dispatch/DRW-0029/T01/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=2)) | {"task_id": "T01"}, at=NOW - timedelta(minutes=2, seconds=40)),
                    _event(18, "dispatch.ended", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-end-mismatch"}, {"dispatch_id": "d-end-mismatch", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"summary": "done"}, "tier": None, "blocked_code": None, "task_id": "T02"}, at=NOW - timedelta(minutes=2, seconds=30)),
                    _event(19, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"review_id": "rv-end-conflict", "dispatch_id": "d-end-mismatch", "package": {}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=2, seconds=20)),
                ]
                rev_snap = mod.AdjudicationRecorder().snapshot_from_events(rev_events, now=NOW, drawing_id="DRW-0029", task_id="T01")
                self.assertEqual((rev_snap.drawing_rev, rev_snap.task_state), (2, flow_model.COMPLETED))
                rev_snap_t02 = mod.AdjudicationRecorder().snapshot_from_events(rev_events, now=NOW, drawing_id="DRW-0029", task_id="T02")
                self.assertEqual((rev_snap_t02.drawing_rev, rev_snap_t02.task_state), (2, flow_model.CURRENT))
                # Positive control: unanimous rev=2 dispatch + object + artifact + payload transitions T01 completed -> reviewing
                rev_events_ok = [
                    *rev_events,
                    _event(20, "dispatch.requested", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-rev2-t01"}, dispatch_api.requested_payload(dispatch_api.DispatchSpec("d-rev2-t01", "worker", "DRW-0029/T01", dispatch_api.Runner("fake", "offline", "fixture"), 30, "dispatch/DRW-0029/T01/prompt.md", "e" * 64, stage="build", drawing_id="DRW-0029", drawing_revision=2)) | {"task_id": "T01"}, at=NOW - timedelta(minutes=2, seconds=10)),
                    _event(21, "dispatch.ended", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "d-rev2-t01"}, {"dispatch_id": "d-rev2-t01", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"summary": "done"}, "tier": None, "blocked_code": None, "task_id": "T01"}, at=NOW - timedelta(minutes=2)),
                    _event(22, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01", "rev": 2}, {"review_id": "rv-rev2-clean", "dispatch_id": "d-rev2-t01", "package": {"artifact": "dispatch/DRW-0029/T01/code-bundle.json"}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}, "task_id": "T01"}, at=NOW - timedelta(minutes=1, seconds=50)),
                ]
                rev_snap_ok = mod.AdjudicationRecorder().snapshot_from_events(rev_events_ok, now=NOW, drawing_id="DRW-0029", task_id="T01")
                self.assertEqual((rev_snap_ok.drawing_rev, rev_snap_ok.task_state), (2, flow_model.REVIEWING))
                # F-03: short task object id ("T01" without drawing prefix) binds active drawing DRW-0029 and conflicts with payload.drawing_id="DRW-0030" (matching ledger_view._review_attribution:178)!
                short_obj_conflict = [
                    _event(1, "drawing.validated", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0030", "rev": 1}, {"drawing_id": "DRW-0030", "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64, "task_ids": ["T01"]}, at=NOW - timedelta(minutes=10)),
                    _event(2, "drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0030", "rev": 1}, {"drawing": {"id": "DRW-0030", "rev": 1}}, at=NOW - timedelta(minutes=9)),
                    _event(3, "task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0030/T01", "rev": 1}, {"drawing_id": "DRW-0030", "task_id": "T01"}, at=NOW - timedelta(minutes=8)),
                    _event(4, "task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0030/T01", "rev": 1}, {"drawing_id": "DRW-0030", "task_id": "T01"}, at=NOW - timedelta(minutes=7)),
                    _event(5, "drawing.validated", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 1}, {"drawing_id": "DRW-0029", "revision": 1, "drawing_hash": "c" * 64, "json_hash": "d" * 64, "task_ids": ["T01"]}, at=NOW - timedelta(minutes=6)),
                    _event(6, "drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029", "rev": 1}, {"drawing": {"id": "DRW-0029", "rev": 1}}, at=NOW - timedelta(minutes=5)),
                    _event(7, "review.requested", SUPERVISOR_ACTOR, {"kind": "task", "id": "T01"}, {"review_id": "rv-short-drw-conflict", "dispatch_id": "", "drawing_id": "DRW-0030", "task_id": "T01", "package": {}, "channels": [], "rubric": review_schema.RUBRIC, "checklist": {}}, at=NOW - timedelta(minutes=4)),
                ]
                short_snap = mod.AdjudicationRecorder().snapshot_from_events(short_obj_conflict, now=NOW, drawing_id="DRW-0030", task_id="T01")
                self.assertEqual((short_snap.drawing_rev, short_snap.task_state), (1, flow_model.COMPLETED))

        # ------------------------------------------------------------------
        # Fixture 2: stage=close with managed debt tables, segment rotation,
        # AND future-dated event in current.jsonl (F-07 time-consistent segment!)
        # Delete cache -> byte-identical L1-L4 with debt items & seq in L4!
        # ------------------------------------------------------------------
        with tempfile.TemporaryDirectory() as tmp2, tempfile.TemporaryDirectory() as tmp_home:
            with patch.dict(os.environ, {"CODIST_HOME": tmp_home}):
                root2 = Path(tmp2).resolve()
                fx2 = _seed_adjudication_workspace(root2, close_stage=True, rotate_mid=True)
                lease_env2 = _bind_supervisor_lease(root2, tmp_home, session_id="sup-session-2")
                store2: ledger_store.Ledger = fx2["store"]  # type: ignore[assignment]
                add2 = fx2["add"]
                archived_last_seq = store2.last()["seq"]

                # F-07: append a future-dated event in current.jsonl (> NOW); snapshot at NOW must still point to archive/segment-000001.jsonl!
                add2(
                    "note.recorded",
                    {"note_id": "N-FUTURE", "kind": "debt", "text": "future note in current segment", "affects_current": False},
                    obj={"kind": "task", "id": "DRW-0029/T01"},
                    role="worker",
                    at=(NOW + timedelta(hours=1)).isoformat(),
                )

                cli2 = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
                req2 = mod.AuthorityRequest(
                    action=mod.ACTION_ADJUDICATE_FINDING,
                    actor_role="supervisor",
                    actor_id="codist.supervisor",
                    target="DRW-0029/T01",
                    task_id="T01",
                    drawing_id="DRW-0029",
                    fid="F-01",
                    review_id="REV-204",
                    review_report_path=str(fx2["review_report_rel"]),
                    reason="adjudicate before close stage",
                )
                with patch.dict(os.environ, lease_env2):
                    res2 = cli2.record_adjudication(
                        root2,
                        req2,
                        now=NOW,
                        evidence_paths=(str(fx2["evidence_rel"]),),
                        verdict="upheld",
                    )
                self.assertTrue(res2["ok"])
                self.assertEqual(res2["record"]["snapshot"]["ledger_segment"], "archive/segment-000001.jsonl")
                self.assertEqual(res2["record"]["snapshot"]["ledger_seq"], archived_last_seq)
                adj_ev2 = res2["committed_events"][0]

                # Complete lifecycle to stage=close with unresumed deferred task carrying skip_seq & accepted_seq
                acc_ev = add2(
                    "task.accepted",
                    {"task_id": "T01", "drawing_id": "DRW-0029"},
                    obj={"kind": "task", "id": "DRW-0029/T01"},
                    at=(NOW + timedelta(seconds=1)).isoformat(),
                )
                skip_ev = add2(
                    "task.skipped",
                    {
                        "task_id": "T02",
                        "drawing_id": "DRW-0029",
                        "kind": "deferred",
                        "resume_after": "T01",
                        "reason": "defer to close debt check",
                        "capability_ref": "operator@2026-11-28:defer-t02",
                    },
                    obj={"kind": "task", "id": "DRW-0029/T02"},
                    at=(NOW + timedelta(seconds=2)).isoformat(),
                )
                add2(
                    "drawing.closed",
                    {
                        "drawing_id": "DRW-0029",
                        "revision": 1,
                        "drawing_hash": fx2["drw_hash"],
                        "reason": "all tasks terminal",
                        "capability_ref": "operator@2026-11-28:close-drw29",
                        "scope": [],
                        "handover": [],
                    },
                    obj=fx2["drw_obj"],
                    role="validator",
                    at=(NOW + timedelta(seconds=3)).isoformat(),
                )
                close_now = NOW + timedelta(seconds=10)
                self.assertEqual(next_model.select_stage(next_route.collect_facts(root2)), "close")

                rebuilder2 = ledger_view.FourTierRebuild(root2)
                ev_forbidden = {fx2["evidence_path"].resolve()}
                real_path_open = Path.open

                def guard_ev_open(path_obj: Path, *args, **kwargs):
                    self.assertNotIn(path_obj.resolve(), ev_forbidden, "L1-L4 projection must never open external evidence body")
                    return real_path_open(path_obj, *args, **kwargs)

                with patch.object(Path, "open", guard_ev_open):
                    before_l14 = rebuilder2.rebuild_all(now=close_now, stage="close", tiers=(1, 2, 3, 4))
                for tier in (1, 2, 3, 4):
                    self.assertIsNotNone(before_l14[tier], f"stage=close L{tier} must be non-None")

                l3_close = json.loads(before_l14[3])
                self.assertTrue(any(item["seq"] == adj_ev2["seq"] and item["type"] == "finding.adjudicated" for item in l3_close["events"]))

                l4_close = json.loads(before_l14[4])
                self.assertEqual((l4_close["tier"], l4_close["stage"], l4_close["milestone"]), (4, "close", "M9"))
                self.assertTrue(l4_close["p2_blocks_closure"])
                self.assertEqual([item["id"] for item in l4_close["debts"]["p2_review"]], ["P2-M9-1"])
                self.assertEqual([(item["table"], item["due"]) for item in l4_close["debts"]["arch_due"]], [("layers", "M9@2026-12-31")])
                self.assertEqual([(item["drawing"], item["task"]) for item in l4_close["debts"]["run_debt"]], [("DRW-0029", "T01")])
                self.assertEqual([item["id"] for item in l4_close["debts"]["teaching_debt"]], ["TEACH-M9-01"])
                self.assertEqual(
                    [
                        (item["drawing_id"], item["task_id"], item["skip_seq"], item["accepted_seq"], item["ready_to_resume"])
                        for item in l4_close["debts"]["unresumed_deferred"]
                    ],
                    [("DRW-0029", "T02", skip_ev["seq"], acc_ev["seq"], True)],
                )

                # Delete cache (HEAD.json) and rebuild L1-L4 from exact same event stream + debt snapshot
                self.assertTrue(store2.head_path.is_file())
                store2.head_path.unlink()
                with patch.object(Path, "open", guard_ev_open):
                    after_l14 = rebuilder2.rebuild_all(now=close_now, stage="close", tiers=(1, 2, 3, 4))
                self.assertFalse(store2.head_path.exists(), "cacheless L1-L4 rebuild must stay read-only")
                for tier in (1, 2, 3, 4):
                    self.assertEqual(after_l14[tier], before_l14[tier], f"stage=close L{tier} mismatch after cache delete")
                    self.assertEqual(
                        canonical_bytes(json.loads(after_l14[tier])),
                        before_l14[tier],
                        f"stage=close L{tier} must be canonical_bytes",
                    )


class AmendBudgetAuthority(unittest.TestCase):
    """DRW-0041/T01: authoritative effective_amend_budget enforces PRD authorization and matches converge."""

    def test_effective_amend_budget_valid_invalid_and_converge_parity(self) -> None:
        mod = _require_authority(self)
        converge = importlib.import_module("codist.supervisor_converge")
        gate = converge.ConvergenceAuthorityGate()

        invalid_ev = _event(
            1,
            "operator.override",
            SUPERVISOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "capability_ref": "supervisor@fake:raise-budget",
                "reason": "invalid non-operator override",
                "scope": {"drawing_id": "DRW-0029", "amend_budget": 9},
            },
            at=NOW - timedelta(minutes=2),
        )
        valid_ev = _event(
            2,
            "operator.override",
            SUPERVISOR_ACTOR,
            {"kind": "drawing", "id": "DRW-0029"},
            {
                "capability_ref": "operator@2026-11-28:raise-budget",
                "reason": "valid operator override",
                "scope": {"drawing_id": "DRW-0029", "amend_budget": 5},
            },
            at=NOW - timedelta(minutes=1),
        )

        self.assertIs(mod._effective_amend_budget, mod.effective_amend_budget)
        # Invalid capability_ref does not raise budget; both authority and converge read DEFAULT_AMEND_BUDGET.
        self.assertEqual(mod.effective_amend_budget([invalid_ev], "DRW-0029", now=NOW), mod.DEFAULT_AMEND_BUDGET)
        self.assertEqual(
            gate.amend_budget_state([invalid_ev], drawing_id="DRW-0029", now=NOW).effective_budget,
            mod.DEFAULT_AMEND_BUDGET,
        )
        # Valid operator@ capability_ref raises budget to 5; both entries read the exact same value.
        self.assertEqual(mod.effective_amend_budget([invalid_ev, valid_ev], "DRW-0029", now=NOW), 5)
        self.assertEqual(
            gate.amend_budget_state([invalid_ev, valid_ev], drawing_id="DRW-0029", now=NOW).effective_budget,
            5,
        )


class SupervisorCloseoutRegressions(unittest.TestCase):
    """DRW-0047/T02: F-11 legacy journal replay, F-12 denied payload parity, and D-9b4d cold takeover."""

    def test_legacy_journal_without_op_tag_replays(self) -> None:
        mod = _require_authority(self)
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as home_dir:
            root = Path(td)
            fx = _seed_adjudication_workspace(root, close_stage=False)
            store = ledger_store.Ledger(root)
            cli = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
            base_arch = fx["arch_block"]
            add_adr = _clone_arch(base_arch)
            add_adr["adrs"].append({"id": "ADR-99", "title": "legacy replay adr", "decision": "allow"})
            ev_rel = str(fx["evidence_rel"])
            ev_ref = mod.EvidenceRef(ev_rel, str(fx["evidence_sha"]))
            sup_env = _bind_supervisor_lease(root, home_dir, session_id="sup-f11")
            env_with_home = {**sup_env, "CODIST_HOME": home_dir}

            with patch.dict(os.environ, env_with_home, clear=False):
                # 1. Legacy committed journal without [op:] tag, matching ledger committed_seqs -> replays cleanly.
                idem_committed = "legacy-committed-no-tag"
                req = mod.AuthorityRequest(
                    action=mod.ACTION_ARCH_CHANGE,
                    actor_role="supervisor",
                    actor_id="supervisor:sup-f11",
                    target="ARCH-0001",
                    reason="legacy committed arch neighbor change",
                    arch_id="ARCH-0001",
                    base_arch=base_arch,
                    candidate_arch=add_adr,
                )
                before_events = store.verified_events()
                base_seq = int(before_events[-1]["seq"])
                legacy_rec = mod.AdjudicationRecorder().plan(
                    req, events=before_events, now=NOW, evidence=(ev_ref,), idempotency_key=None,
                )
                self.assertFalse(legacy_rec.ledger_events[0].payload["reason"].startswith("[op:"))
                committed = [
                    store.append(
                        ev.event_type,
                        {"role": ev.actor_role, "id": mod.ROLE_ACTORS.get(ev.actor_role, req.actor_id)},
                        ev.obj,
                        ev.payload,
                        at=ev.at,
                    )
                    for ev in legacy_rec.ledger_events
                ]
                c_seqs = [int(ev["seq"]) for ev in committed]
                ops_entry = supervisor_loop.OpsLog(root).append(
                    legacy_rec.ops_level,
                    legacy_rec.ops_event,
                    at=NOW,
                    data=legacy_rec.ops_payload(c_seqs, idempotency_key=idem_committed),
                )
                req_fp = mod.adjudication_request_fingerprint(
                    req, (ev_ref,), verdict=None, proposal_id=None, proposal_decision=None, capability_ref=None,
                )
                legacy_entry = {
                    "at": NOW.isoformat(),
                    "base_seq": base_seq,
                    "committed_seqs": c_seqs,
                    "ops_data": legacy_rec.ops_data,
                    "ops_entry": ops_entry,
                    "ops_event": legacy_rec.ops_event,
                    "ops_level": legacy_rec.ops_level,
                    "planned": [ev.to_dict() for ev in legacy_rec.ledger_events],
                    "request_fingerprint": req_fp,
                    "result_base": legacy_rec.cli_result([], {}),
                    "state": "committed",
                }
                supervisor._write_journal(root, idem_committed, legacy_entry)
                before_len = len(store.verified_events())
                replayed = cli.record_adjudication(
                    root, req, now=NOW, evidence_paths=(ev_rel,), idempotency_key=idem_committed,
                )
                self.assertTrue(replayed["ok"])
                self.assertTrue(replayed["replayed"])
                self.assertEqual([ev["seq"] for ev in replayed["committed_events"]], c_seqs)
                self.assertEqual(len(store.verified_events()), before_len)

                # Tampering committed_seqs (wrong int OR unhashable non-int JSON values like [] / {}) must reject as /journal conflict, never TypeError.
                for bad_seqs in ([base_seq], [[]], [{}]):
                    bad_entry = {**legacy_entry, "committed_seqs": bad_seqs}
                    with self.assertRaises(mod.AuthorityError) as bad_seq_err:
                        mod.verify_journal_entry(
                            bad_entry, events=store.verified_events(), head_seq=store.last()["seq"], idempotency_key=idem_committed,
                        )
                    self.assertEqual((bad_seq_err.exception.path, bad_seq_err.exception.kind), ("/journal", "conflict"))

                # 2. Legacy untagged pending journal -> explicit migration/manual handling conflict, no silent ledger write.
                idem_pending = "legacy-pending-no-tag"
                pending_entry = {
                    k: v for k, v in legacy_entry.items() if k not in ("committed_seqs", "ops_entry")
                } | {"state": "pending"}
                supervisor._write_journal(root, idem_pending, pending_entry)
                with self.assertRaises(mod.AuthorityError) as pend_err:
                    cli.record_adjudication(
                        root, req, now=NOW, evidence_paths=(ev_rel,), idempotency_key=idem_pending,
                    )
                self.assertEqual(pend_err.exception.kind, "conflict")
                self.assertIn("migrat", pend_err.exception.detail.lower())
                self.assertEqual(len(store.verified_events()), before_len)

                # 3. Newly written adjudication still enforces [op:] tag and rejects wrong tag.
                idem_new = "new-tagged-record"
                fresh = cli.record_adjudication(
                    root, req, now=NOW, evidence_paths=(ev_rel,), idempotency_key=idem_new,
                )
                self.assertTrue(fresh["ok"])
                self.assertTrue(fresh["committed_events"][0]["payload"]["reason"].startswith("[op:"))

    def test_denied_receipt_compares_full_payload(self) -> None:
        mod = _require_authority(self)
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as home_dir:
            root = Path(td)
            fx = _seed_adjudication_workspace(root, close_stage=False)
            cli = supervisor.SupervisorDryRunCli(now_fn=lambda: NOW)
            base_arch = fx["arch_block"]
            del_adr = _clone_arch(base_arch)
            del_adr["adrs"] = []
            sup_env = _bind_supervisor_lease(root, home_dir, session_id="sup-f12")
            env_with_home = {**sup_env, "CODIST_HOME": home_dir}
            idem = "denied-full-payload-f12"
            req = mod.AuthorityRequest(
                action=mod.ACTION_ARCH_CHANGE,
                actor_role="supervisor",
                actor_id="codist.supervisor",
                target="DRW-0029/T01",
                task_id="T01",
                drawing_id="DRW-0029",
                reason="delete adr triggers two-event denial",
                arch_id="ARCH-0001",
                base_arch=base_arch,
                candidate_arch=del_adr,
            )
            with patch.dict(os.environ, env_with_home, clear=False):
                first = cli.record_adjudication(root, req, now=NOW, idempotency_key=idem)
                self.assertFalse(first["ok"])
                self.assertEqual([ev["type"] for ev in first["committed_events"]], ["capability.denied", "task.blocked"])
                clean_replay = cli.record_adjudication(root, req, now=NOW, idempotency_key=idem)
                self.assertTrue(clean_replay["replayed"])
                self.assertEqual(clean_replay["decision"], first["decision"])

                # Tamper ONLY decision.ledger_events[1].payload.code in both decision copies while keeping
                # planned, record.ledger_events, event_type/actor_role/object/at, and input_hash intact.
                jpath = root / "run" / "supervisor" / supervisor._adj_name(idem)
                doc = json.loads(jpath.read_bytes())
                tampered_dec = json.loads(json.dumps(doc["result_base"]["decision"]))
                tampered_dec["ledger_events"][1]["payload"]["code"] = "BLOCK_VERDICT_CONFLICT"
                doc["result_base"]["decision"] = tampered_dec
                doc["result_base"]["record"]["decision"] = json.loads(json.dumps(tampered_dec))
                jpath.write_bytes(canonical_bytes(doc) + b"\n")

                with self.assertRaises(mod.AuthorityError) as err:
                    cli.record_adjudication(root, req, now=NOW, idempotency_key=idem)
                self.assertEqual((err.exception.code, err.exception.path, err.exception.kind), (mod.FIELD_RANGE, "/journal", "conflict"))

    def test_cold_takeover_without_lease_rejects(self) -> None:
        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as home_dir:
            root = Path(td)
            _seed_adjudication_workspace(root, close_stage=False)
            store = ledger_store.Ledger(root)
            guard = supervisor.SupervisorLeaseGuard(root, codist_home=home_dir, now_fn=lambda: NOW)
            self.assertIsNone(guard.store.read())
            before_denials = len([ev for ev in store.verified_events() if ev["type"] == "capability.denied"])
            rotate_calls: list[tuple[object, ...]] = []
            real_rotate = supervisor.SupervisorLeaseGuard.rotate

            def _spy_rotate(self_g, *a, **kw):
                rotate_calls.append((a, kw))
                return real_rotate(self_g, *a, **kw)

            out, err = io.StringIO(), io.StringIO()
            with (
                patch.dict(os.environ, {"CODIST_HOME": home_dir}, clear=False),
                patch.object(supervisor.clock, "utc_now", return_value=NOW),
                patch.object(supervisor.SupervisorLeaseGuard, "rotate", _spy_rotate),
                redirect_stdout(out),
                redirect_stderr(err),
            ):
                rc = supervisor.main([
                    "handover", "--takeover", "--to-session", "sup-cold-new",
                    "--reason", "cold takeover when no lease exists",
                    "--capability-ref", "operator@2026-11-29:cold-takeover",
                    "--root", str(root), "--json",
                ])
            self.assertEqual(rc, 2, f"stdout={out.getvalue()!r} stderr={err.getvalue()!r}")
            self.assertEqual(rotate_calls, [], "cold takeover without existing lease must reject before calling rotate")
            err_doc = json.loads(err.getvalue())
            self.assertEqual((err_doc["ok"], err_doc["code"], err_doc["kind"]), (False, "E_SCOPE_DRIFT", "business_reject"))
            self.assertIsNone(guard.store.read(), "rejected cold takeover must leave no lease on disk")
            after_denials = [ev for ev in store.verified_events() if ev["type"] == "capability.denied"]
            self.assertEqual(len(after_denials), before_denials + 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
