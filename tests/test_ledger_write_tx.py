"""Batch 1 central write transaction and grant.revoke vertical tests."""

from __future__ import annotations

import ast
import os
import tempfile
import unittest
import uuid
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import datetime, timedelta
from pathlib import Path
from threading import Barrier
from types import MappingProxyType
from unittest.mock import patch

from codist import clock, flow_model, grant, ledger_core, ledger_time_view, ledger_write_tx
from codist.canonical import canonical_bytes
from codist.ledger_codes import CapabilityError, LedgerError, validate_append_at
from codist.ledger_store import CURRENT_SEGMENT, HEAD_SCHEMA, Ledger, uuid7
from codist.ledger_time_view import SuffixPolicy, WriteOutcome, WritePlan, WriteStatus, WriteView

REPO_ROOT = Path(__file__).resolve().parents[1]
T0 = datetime.fromisoformat("2026-12-05T10:00:00+00:00")
ACTOR = {"role": "supervisor", "id": "fixture-sup"}
WORKER = {"role": "worker", "id": "fixture-worker"}
DRW_64 = {"kind": "drawing", "id": "DRW-0064", "rev": 1}
AUTH = "operator@2026-12-05T10:00+00:00:batch1-grant"
REVOKE_AUTH = "operator@2026-12-05T10:00+00:00:batch1-revoke"


def at_min(minute: int) -> datetime:
    return T0 + timedelta(minutes=minute)


def seed_grant_revoked(
    ledger: Ledger,
    actor: dict[str, str],
    obj: dict[str, object],
    payload: dict[str, object],
    *,
    at: str | None = None,
    locked: bool = False,
    cause_seq: int | None = None,
) -> dict[str, object]:
    """Isolated test-only seed for legacy grant.revoked fixtures; refuses real repo root."""
    root = ledger.dir.parent.resolve()
    if root == REPO_ROOT or ledger.dir.resolve() == (REPO_ROOT / "ledger").resolve():
        raise ValueError("历史 grant.revoked 夹具只能写入隔离测试账本")
    if actor.get("role") not in ledger_core.allowed_roles("grant.revoked"):
        raise CapabilityError(f"{actor.get('role')} 无权产生 grant.revoked")
    validate_append_at(at)
    ledger_core.validate_payload("grant.revoked", payload, for_write=True, object_kind=str(obj["kind"]))
    with nullcontext() if locked else ledger.locked():
        events = ledger._write_history()
        previous = events[-1] if events else None
        effective = ledger.monotonic_writes()
        if at is None:
            if effective:
                effective_at, stamp = ledger._effective_stamp(events)
            else:
                stamp = ledger._clock_ms()
                effective_at = ledger_time_view.require_at(stamp)
        else:
            stamp = at
            effective_at = ledger_time_view.require_at(stamp)
        event: dict[str, object] = {
            "v": 1,
            "seq": previous["seq"] + 1 if previous else 1,
            "event_id": uuid7(effective_at),
            "type": "grant.revoked",
            "at": stamp,
            "actor": dict(actor),
            "object": dict(obj),
            "cause_seq": cause_seq,
            "payload": dict(payload),
            "prev_hash": previous["hash"] if previous else ledger_core.ZERO_HASH,
        }
        event["hash"] = ledger_core.envelope_hash(event)
        encoded = canonical_bytes(event)
        with ledger.path.open("ab") as handle:
            handle.write(encoded + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        events.append(dict(event))
        ledger._write_head({
            "schema": HEAD_SCHEMA,
            "segment": CURRENT_SEGMENT,
            "first_seq": 1,
            "last_seq": event["seq"],
            "last_hash": event["hash"],
        })
        return event


_SEALED_EVENT_CONSTS: frozenset[str] = frozenset(ledger_write_tx.MIGRATED_EVENT_TYPES)
_SEALED_EVENT_NAMES: frozenset[str] = frozenset({"GRANT_REVOKED", "REVIEW_WAIVED"})


def _collect_string_bindings(body: list[ast.stmt], inherited: Mapping[str, frozenset[str]] | None = None) -> dict[str, frozenset[str]]:
    env = dict(inherited or {})
    for stmt in body:
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            vals = _resolve_const_strs(stmt.value, env)
            if vals:
                env[stmt.targets[0].id] = vals
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) and stmt.value is not None:
            vals = _resolve_const_strs(stmt.value, env)
            if vals:
                env[stmt.target.id] = vals
    return env


def _resolve_const_strs(node: ast.AST, env: Mapping[str, frozenset[str]]) -> frozenset[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return frozenset({node.value})
    if isinstance(node, ast.IfExp):
        return _resolve_const_strs(node.body, env) | _resolve_const_strs(node.orelse, env)
    if isinstance(node, ast.Name):
        if node.id in _SEALED_EVENT_NAMES:
            return frozenset({"grant.revoked" if node.id == "GRANT_REVOKED" else "review.waived"})
        return env.get(node.id, frozenset())
    if isinstance(node, ast.Attribute) and node.attr in _SEALED_EVENT_NAMES:
        return frozenset({"grant.revoked" if node.attr == "GRANT_REVOKED" else "review.waived"})
    return frozenset()


def _iter_scoped_nodes(tree: ast.Module):
    mod_env = _collect_string_bindings(tree.body)
    def walk_scope(node: ast.AST, env: dict[str, frozenset[str]]):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            inner_env = _collect_string_bindings(node.body, env)
            for child in ast.iter_child_nodes(node):
                if child in node.body:
                    yield from walk_scope(child, inner_env)
                else:
                    yield child, env
            return
        yield node, env
        for child in ast.iter_child_nodes(node):
            yield from walk_scope(child, env)
    for stmt in tree.body:
        yield from walk_scope(stmt, mod_env)


def scan_migrated_production_bypasses(source_map: dict[str, str]) -> list[str]:
    """AST gate proving production code never bare-writes migrated events or bypasses write_tx/_commit_raw."""
    violations: list[str] = []
    for rel, text in sorted(source_map.items()):
        tree = ast.parse(text)
        for node, env in _iter_scoped_nodes(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("tests"):
                    violations.append(f"{rel}:{node.lineno}: imports test module {node.module}")
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("tests"):
                            violations.append(f"{rel}:{node.lineno}: imports test module {alias.name}")
            if rel not in ("src/codist/ledger_store.py", "src/codist/ledger_write_tx.py"):
                if isinstance(node, ast.Attribute) and node.attr == "_commit_raw":
                    violations.append(f"{rel}:{node.lineno}: accesses private _commit_raw outside ledger_store/ledger_write_tx")
                elif isinstance(node, ast.Constant) and node.value == "_commit_raw":
                    violations.append(f"{rel}:{node.lineno}: references string '_commit_raw' outside ledger_store/ledger_write_tx")
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else None)
            recv = ast.unparse(func.value) if isinstance(func, ast.Attribute) else ""
            if name == "_commit_raw" and rel not in ("src/codist/ledger_store.py", "src/codist/ledger_write_tx.py"):
                violations.append(f"{rel}:{node.lineno}: calls private _commit_raw outside ledger_store/ledger_write_tx")
            if name == "_commit_registration" and rel != "src/codist/arch_register.py":
                violations.append(f"{rel}:{node.lineno}: calls legacy _commit_registration outside arch_register.py")
            if name == "seed_grant_revoked":
                violations.append(f"{rel}:{node.lineno}: calls test helper seed_grant_revoked")
            if name in ("append", "append_planned") and not recv.endswith("WritePlan"):
                ev_arg: ast.AST | None = node.args[0] if node.args else None
                if ev_arg is None:
                    ev_arg = next((kw.value for kw in node.keywords if kw.arg == "event_type"), None)
                resolved = _resolve_const_strs(ev_arg, env) if ev_arg is not None else frozenset()
                hit = sorted(resolved & _SEALED_EVENT_CONSTS)
                if hit and not (rel == "src/codist/drawing_rituals.py" and recv == "tx"):
                    violations.append(f"{rel}:{node.lineno}: bare {name} for migrated event {hit!r} ({ast.unparse(ev_arg)})")
    return violations


def scan_registered_write_edges(source_map: dict[str, str]) -> set[str]:
    """AST scan returning all entrypoint_ids statically invoked by production write_tx / begin calls."""
    edges: set[str] = set()
    for rel, text in sorted(source_map.items()):
        if rel in ("src/codist/ledger_write_tx.py", "src/codist/registration_transaction.py"):
            continue
        tree = ast.parse(text)
        for node, env in _iter_scoped_nodes(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else (func.id if isinstance(func, ast.Name) else None)
            if name == "write_tx":
                arg = node.args[0] if node.args else next((kw.value for kw in node.keywords if kw.arg == "entrypoint_id"), None)
                if arg is not None:
                    edges.update(_resolve_const_strs(arg, env))
            elif name == "begin":
                arg = next((kw.value for kw in node.keywords if kw.arg == "entrypoint_id"), None)
                if arg is not None:
                    edges.update(_resolve_const_strs(arg, env))
    return edges


class _LockedCountingClock:
    def __init__(self, ledger: Ledger, instant: datetime) -> None:
        self.ledger = ledger
        self.instant = instant
        self.calls = 0

    def read_utc(self) -> datetime:
        if not self.ledger._owns_lock():
            raise AssertionError("clock read outside ledger write lock")
        self.calls += 1
        return self.instant


class CentralWriteTxTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.now = at_min(0)
        self.ledger = Ledger(self.root, clock_source=lambda: self.now)

    def _activate_foundation(self, at: datetime | None = None) -> dict[str, object]:
        return self.ledger.append(
            "drawing.activated",
            ACTOR,
            DRW_64,
            {"drawing": {"id": "DRW-0064", "rev": 1}},
            at=(at or at_min(2)).isoformat(),
        )

    def _seed_note(self, ledger: Ledger, note_id: str, at: datetime) -> dict[str, object]:
        return ledger.append(
            "note.recorded",
            WORKER,
            {"kind": "note", "id": note_id},
            {"note_id": note_id, "kind": "risk", "affects_current": False, "text": note_id},
            at=at.isoformat(),
        )

    def _record_grant(self, service: grant.GrantCli, *, revision: int = 1, auth: str = AUTH) -> dict[str, object]:
        return service.record(
            actor=ACTOR,
            capability_ref=auth,
            object_kind="prd",
            object_id="PRD-0001",
            revision=revision,
            reason="batch1 fixture",
            expires_at=at_min(60).isoformat(),
            scope={"kind": "fastlane@1", "milestone": "M10C", "req_ids": ["REQ-210"]},
        )

    def _ledger_bytes(self) -> tuple[bytes, bytes]:
        return (
            self.ledger.path.read_bytes() if self.ledger.path.exists() else b"",
            self.ledger.head_path.read_bytes() if self.ledger.head_path.exists() else b"",
        )

    def test_pure_domain_write_view_is_deeply_immutable_and_hides_physical_history(self) -> None:
        self._seed_note(self.ledger, "n1", at_min(0))
        self._seed_note(self.ledger, "n2", at_min(2))
        self._seed_note(self.ledger, "n3", at_min(1))
        physical = self.ledger.verified_events()

        view_early = ledger_time_view.build_write_view(
            physical, gate_at=at_min(1), stamp_at=at_min(1).isoformat(), foundation_seq=None,
        )
        self.assertIsInstance(view_early, WriteView)
        self.assertIsInstance(view_early.visible, tuple)
        self.assertEqual([ev["seq"] for ev in view_early.visible], [1])
        self.assertEqual(view_early.visible_head_seq, 1)
        self.assertEqual(view_early.visible_head_hash, physical[0]["hash"])
        self.assertFalse(view_early.monotonic)
        self.assertFalse(hasattr(view_early, "physical"))
        self.assertIsInstance(view_early.visible[0], MappingProxyType)
        with self.assertRaises(Exception):
            view_early.visible = ()  # type: ignore[misc]
        with self.assertRaises(TypeError):
            view_early.visible[0]["type"] = "tampered"  # type: ignore[index]
        with self.assertRaises(TypeError):
            view_early.visible[0]["payload"]["text"] = "tampered"  # type: ignore[index]

        view_late = ledger_time_view.build_write_view(
            physical, gate_at=at_min(2), stamp_at=at_min(2).isoformat(), foundation_seq=None,
        )
        self.assertEqual([ev["seq"] for ev in view_late.visible], [1, 2, 3])
        self.assertEqual(view_late.visible_head_seq, 3)

    def test_pure_domain_suffix_policies_cover_all_four_policies_and_seven_cases(self) -> None:
        def row(seq: int, key: str, sem: str, rel: bool = False) -> dict[str, object]:
            return {"seq": seq, "key": key, "sem": sem, "rel": rel}

        plan = WritePlan.append(
            "grant.revoked",
            ACTOR,
            {"kind": "grant", "id": "1"},
            {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
            key_match=lambda ev: ev.get("key") == "k1",
            semantic_match=lambda ev: ev.get("key") == "k1" and ev.get("sem") == "s1",
            relevant=lambda ev: ev.get("key") == "k1" or bool(ev.get("rel")),
        )
        scenarios = {
            "clear": ([row(1, "other", "x")], [row(1, "other", "x")]),
            "visible_replay": ([row(1, "k1", "s1")], [row(1, "k1", "s1")]),
            "visible_mismatch": ([row(1, "k1", "s2")], [row(1, "k1", "s2")]),
            "hidden_same_write": ([row(1, "other", "x"), row(2, "k1", "s1")], [row(1, "other", "x")]),
            "hidden_mismatch": ([row(1, "other", "x"), row(2, "k1", "s2")], [row(1, "other", "x")]),
            "two_hidden_same": (
                [row(1, "other", "x"), row(2, "k1", "s1"), row(3, "k1", "s1")],
                [row(1, "other", "x")],
            ),
            "hidden_relevant": ([row(1, "other", "x"), row(2, "other", "x", rel=True)], [row(1, "other", "x")]),
            "same_plus_conflict": (
                [row(1, "other", "x"), row(2, "k1", "s1"), row(3, "other", "x", rel=True)],
                [row(1, "other", "x")],
            ),
        }
        expected = {
            SuffixPolicy.IDEMPOTENT_RETURN: {
                "clear": None,
                "visible_replay": WriteStatus.REPLAYED_VISIBLE,
                "visible_mismatch": WriteStatus.CONFLICT,
                "hidden_same_write": WriteStatus.DEFERRED_HIDDEN,
                "hidden_mismatch": WriteStatus.CONFLICT,
                "two_hidden_same": WriteStatus.CONFLICT,
                "hidden_relevant": WriteStatus.CONFLICT,
                "same_plus_conflict": WriteStatus.CONFLICT,
            },
            SuffixPolicy.IDEMPOTENT_DEFER: {
                "clear": None,
                "visible_replay": WriteStatus.REPLAYED_VISIBLE,
                "visible_mismatch": WriteStatus.CONFLICT,
                "hidden_same_write": WriteStatus.DEFERRED_HIDDEN,
                "hidden_mismatch": WriteStatus.CONFLICT,
                "two_hidden_same": WriteStatus.CONFLICT,
                "hidden_relevant": WriteStatus.DEFERRED_HIDDEN,
                "same_plus_conflict": WriteStatus.CONFLICT,
            },
            SuffixPolicy.UNIQUE_LIFECYCLE: {
                "clear": None,
                "visible_replay": WriteStatus.CONFLICT,
                "visible_mismatch": WriteStatus.CONFLICT,
                "hidden_same_write": WriteStatus.CONFLICT,
                "hidden_mismatch": WriteStatus.CONFLICT,
                "two_hidden_same": WriteStatus.CONFLICT,
                "hidden_relevant": WriteStatus.CONFLICT,
                "same_plus_conflict": WriteStatus.CONFLICT,
            },
            SuffixPolicy.AUDIT_APPEND_ONLY: {name: None for name in scenarios},
        }
        for policy, matrix in expected.items():
            for name, (physical, visible) in scenarios.items():
                with self.subTest(policy=policy.kind, scenario=name):
                    status, _, _ = ledger_time_view.evaluate_write_gate(physical, visible, policy, plan)
                    self.assertEqual(status, matrix[name])

    def test_registry_is_frozen_and_binds_grant_revoke_policy_and_permissions(self) -> None:
        self.assertIsInstance(ledger_write_tx.ENTRYPOINT_REGISTRY, MappingProxyType)
        self.assertEqual(set(ledger_write_tx.ENTRYPOINT_REGISTRY), {
            "grant.revoke", "prd.register", "prd.resign", "arch.register",
            "milestones.confirm", "drawing.register", "drawing.activate", "ledger.record_grant",
            "drawing.record_evidence_waiver", "ledger.record_waiver",
        })
        spec = ledger_write_tx.ENTRYPOINT_REGISTRY["grant.revoke"]
        self.assertEqual(spec.policy, SuffixPolicy.IDEMPOTENT_RETURN)
        self.assertEqual(spec.event_types, frozenset({"grant.revoked"}))
        self.assertEqual(spec.allowed_roles, frozenset({"supervisor"}))
        self.assertEqual(ledger_write_tx.ENTRYPOINT_REGISTRY["ledger.record_grant"].policy, SuffixPolicy.AUDIT_APPEND_ONLY)
        waiver_spec = ledger_write_tx.ENTRYPOINT_REGISTRY["drawing.record_evidence_waiver"]
        self.assertEqual(waiver_spec.policy, SuffixPolicy.IDEMPOTENT_RETURN)
        self.assertEqual(waiver_spec.event_types, frozenset({"evidence.waived"}))
        self.assertFalse(waiver_spec.seal_legacy_append); self.assertTrue(waiver_spec.clock_gate)
        self.assertFalse(ledger_write_tx.ENTRYPOINT_REGISTRY["grant.revoke"].clock_gate)
        self.assertFalse(ledger_write_tx.ENTRYPOINT_REGISTRY["drawing.activate"].clock_gate)
        self.assertTrue(ledger_write_tx.ENTRYPOINT_REGISTRY["drawing.activate"].allow_planned_at)
        self.assertFalse(ledger_write_tx.ENTRYPOINT_REGISTRY["grant.revoke"].allow_planned_at)

        with self.assertRaises(CapabilityError):
            with self.ledger.write_tx("unregistered.entry", decide=lambda _: WritePlan.reject("E_X", "x")):
                pass
        with self.assertRaises(CapabilityError):
            with self.ledger.write_tx("grant.revoke", planned_at=at_min(0).isoformat(), decide=lambda _: WritePlan.reject("E_X", "x")):
                pass
        with self.assertRaises(CapabilityError):
            with self.ledger.write_tx(
                "grant.revoke",
                policy=SuffixPolicy.AUDIT_APPEND_ONLY,
                decide=lambda _: WritePlan.reject("E_X", "x"),
            ):
                pass
        with self.assertRaises(CapabilityError):
            with self.ledger.write_tx(
                "grant.revoke",
                decide=lambda _: WritePlan.append(
                    "note.recorded",
                    WORKER,
                    {"kind": "note", "id": "wrong"},
                    {"note_id": "wrong", "kind": "risk", "affects_current": False, "text": "wrong"},
                ),
            ):
                pass

    def test_grant_record_is_audit_append_even_when_hidden(self) -> None:
        self._seed_note(self.ledger, "grant-future-barrier", at_min(10))
        payload = {
            "object": {"kind": "drawing", "id": "DRW-0001", "revision": 1},
            "authorization": AUTH, "reason": "hidden audit append", "expires_at": at_min(20).isoformat(),
            "scope": {"kind": "evidence_waiver@1", "stage": "nature_review",
                      "artifact": "drawing/DRW-0001@1:" + "a" * 64, "finding_hash": "b" * 64},
        }
        service = grant.GrantCli(self.root, now=lambda: self.now)
        request = {"actor": ACTOR, "capability_ref": AUTH, "object_kind": "drawing", "object_id": "DRW-0001", "revision": 1,
                   "reason": payload["reason"], "expires_at": payload["expires_at"], "scope": payload["scope"]}
        first = service.record(**request)
        self.assertEqual(first["type"], "grant.recorded")
        self.assertNotIn(first["seq"], [ev["seq"] for ev in ledger_time_view.visible_prefix(self.ledger.verified_events(), at_min(0))])
        self.assertIn(first["seq"], [ev["seq"] for ev in ledger_time_view.visible_prefix(self.ledger.verified_events(), at_min(10))])
        second = service.record(**request)
        self.assertEqual(second["seq"], first["seq"] + 1)

    def test_central_four_scenarios_plus_double_hidden_and_semantic_mismatch(self) -> None:
        service = grant.GrantCli(self.root, now=lambda: self.now)
        recorded = self._record_grant(service)
        gid = str(recorded["seq"])
        obj = recorded["object"]
        base_payload = {"grant_id": gid, "reason": "central-revoke", "capability_ref": REVOKE_AUTH}

        def make_plan(payload: dict[str, object], *, actor: dict[str, str] = ACTOR) -> WritePlan:
            return WritePlan.append(
                "grant.revoked",
                actor,
                obj,
                payload,
                key_match=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"].get("grant_id") == gid,
                semantic_match=lambda ev: (
                    ev.get("type") == "grant.revoked"
                    and ev["actor"] == actor
                    and ev["object"] == obj
                    and ev["payload"] == payload
                    and ev.get("cause_seq") is None
                ),
                relevant=lambda ev: ev.get("type") == "grant.revoked" and (
                    ev["payload"].get("grant_id") in (gid, AUTH)
                    or ev["payload"].get("capability_ref") == AUTH
                ),
            )

        # 1. Visible append
        with self.ledger.write_tx("grant.revoke", decide=lambda _: make_plan(base_payload)) as tx:
            first = tx.outcome
        self.assertIsInstance(first, WriteOutcome)
        self.assertEqual(first.status, WriteStatus.APPENDED_VISIBLE)
        self.assertTrue(first.post_visible)
        self.assertIsNotNone(first.event)
        self.assertEqual(first.committed_head, first.event["hash"])

        # 2. Unauthorized actor rejected BEFORE visible replay can succeed
        before = self._ledger_bytes()
        with self.assertRaises(CapabilityError):
            with self.ledger.write_tx("grant.revoke", decide=lambda _: make_plan(base_payload, actor=WORKER)):
                pass

        # 3. Visible replay returns existing visible event with zero append
        before = self._ledger_bytes()
        with self.ledger.write_tx("grant.revoke", decide=lambda _: make_plan(base_payload)) as tx:
            replayed = tx.outcome
        self.assertEqual(replayed.status, WriteStatus.REPLAYED_VISIBLE)
        self.assertTrue(replayed.post_visible)
        self.assertEqual(replayed.event["seq"], first.event["seq"])
        self.assertEqual(self._ledger_bytes(), before)

        # 4. Visible same-key different semantics -> conflict, zero append
        with self.ledger.write_tx(
            "grant.revoke", decide=lambda _: make_plan(base_payload | {"reason": "other"}),
        ) as tx:
            vis_conflict = tx.outcome
        self.assertEqual(vis_conflict.status, WriteStatus.CONFLICT)
        self.assertFalse(vis_conflict.post_visible)
        self.assertIsNone(vis_conflict.event)
        self.assertEqual(self._ledger_bytes(), before)

        # 5. Hidden scenarios behind pre-activation barrier
        second = self._record_grant(service, revision=2, auth="operator@2026-12-05T10:00+00:00:g2")
        gid2 = str(second["seq"])
        obj2 = second["object"]
        p2 = {"grant_id": gid2, "reason": "hidden-revoke", "capability_ref": REVOKE_AUTH}
        self._seed_note(self.ledger, "barrier-1", at_min(4))
        self.now = at_min(1)

        def plan_for_g2(payload: dict[str, object]) -> WritePlan:
            return WritePlan.append(
                "grant.revoked",
                ACTOR,
                obj2,
                payload,
                key_match=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"].get("grant_id") == gid2,
                semantic_match=lambda ev: (
                    ev.get("type") == "grant.revoked"
                    and ev["actor"] == ACTOR
                    and ev["object"] == obj2
                    and ev["payload"] == payload
                    and ev.get("cause_seq") is None
                ),
                relevant=lambda ev: ev.get("type") == "grant.revoked" and (
                    ev["payload"].get("grant_id") in (gid2, "operator@2026-12-05T10:00+00:00:g2")
                ),
            )

        # First write behind barrier -> appended_hidden
        with self.ledger.write_tx("grant.revoke", decide=lambda _: plan_for_g2(p2)) as tx:
            app_hidden = tx.outcome
        self.assertEqual(app_hidden.status, WriteStatus.APPENDED_HIDDEN)
        self.assertFalse(app_hidden.post_visible)
        after_hidden = self._ledger_bytes()

        # Retry same key + same semantics -> deferred_hidden, zero append, no hidden event leak
        with self.ledger.write_tx("grant.revoke", decide=lambda _: plan_for_g2(p2)) as tx:
            deferred = tx.outcome
        self.assertEqual(deferred.status, WriteStatus.DEFERRED_HIDDEN)
        self.assertFalse(deferred.post_visible)
        self.assertIsNone(deferred.event)
        self.assertEqual(self._ledger_bytes(), after_hidden)

        # Retry same key + different semantics -> conflict, zero append
        with self.ledger.write_tx("grant.revoke", decide=lambda _: plan_for_g2(p2 | {"reason": "changed"})) as tx:
            mismatch = tx.outcome
        self.assertEqual(mismatch.status, WriteStatus.CONFLICT)
        self.assertIsNone(mismatch.event)
        self.assertEqual(self._ledger_bytes(), after_hidden)

        # Two hidden same writes -> conflict, zero append
        seed_grant_revoked(self.ledger, ACTOR, obj2, p2, at=at_min(1).isoformat())
        after_double = self._ledger_bytes()
        with self.ledger.write_tx("grant.revoke", decide=lambda _: plan_for_g2(p2)) as tx:
            double_conflict = tx.outcome
        self.assertEqual(double_conflict.status, WriteStatus.CONFLICT)
        self.assertIsNone(double_conflict.event)
        self.assertEqual(self._ledger_bytes(), after_double)

    def test_concurrent_head_advance_cas_and_expected_vs_observed_head_separation(self) -> None:
        service = grant.GrantCli(self.root, now=lambda: self.now)
        recorded = self._record_grant(service)
        stale_head = recorded["hash"]
        advanced = self._seed_note(self.ledger, "concurrent-advance", at_min(0))
        before = self._ledger_bytes()
        called = []

        with self.ledger.write_tx(
            "grant.revoke",
            expected_head=stale_head,
            decide=lambda view: (called.append(view), WritePlan.reject("E_NEVER", "never"))[1],
        ) as tx:
            cas_out = tx.outcome
        self.assertEqual(cas_out.status, WriteStatus.CONFLICT)
        self.assertEqual(cas_out.error_code, "E_HEAD_MISMATCH")
        self.assertEqual(cas_out.expected_head, stale_head)
        self.assertEqual(cas_out.observed_head, advanced["hash"])
        self.assertEqual(cas_out.committed_head, advanced["hash"])
        self.assertEqual(called, [])
        self.assertEqual(self._ledger_bytes(), before)

        with self.assertRaises(LedgerError) as caught:
            service.revoke(
                actor=ACTOR,
                capability_ref=REVOKE_AUTH,
                grant_id=str(recorded["seq"]),
                reason="stale head revoke",
                expected_head=stale_head,
            )
        self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
        self.assertEqual(self._ledger_bytes(), before)

        # Real concurrent thread race with same expected_head: exactly one succeeds, other hits CAS conflict
        head_now = advanced["hash"]
        barrier = Barrier(2)

        def racer(tag: str) -> str:
            barrier.wait(timeout=10)
            cli = grant.GrantCli(self.root, now=lambda: self.now)
            cli.ledger._lock_retry_delays = (0.02, 0.05, 0.1, 0.2)
            try:
                cli.revoke(
                    actor=ACTOR,
                    capability_ref=REVOKE_AUTH,
                    grant_id=str(recorded["seq"]),
                    reason=f"race-{tag}",
                    expected_head=head_now,
                )
                return "ok"
            except LedgerError as exc:
                return exc.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(racer, ("a", "b")))
        self.assertEqual(sorted(results), ["E_HEAD_MISMATCH", "ok"])
        revokes = [ev for ev in self.ledger.verified_events() if ev["type"] == "grant.revoked"]
        self.assertEqual(len(revokes), 1)

    def test_multi_step_session_updates_tail_and_visible_prefix_with_single_clock_read(self) -> None:
        self._activate_foundation(at_min(2))
        counting = _LockedCountingClock(self.ledger, at_min(0))
        self.ledger._read_clock = counting.read_utc
        service = grant.GrantCli(self.root, now=lambda: at_min(2))
        g1 = self._record_grant(service, revision=1)
        g2 = self._record_grant(service, revision=2)
        seen_counts: list[int] = []

        with self.ledger.write_tx("grant.revoke") as tx:
            def step_plan(target: dict[str, object]) -> WritePlan:
                seen_counts.append(len(tx.view.visible))
                gid = str(target["seq"])
                payload = {"grant_id": gid, "reason": f"multi-{gid}", "capability_ref": REVOKE_AUTH}
                return WritePlan.append(
                    "grant.revoked",
                    ACTOR,
                    target["object"],
                    payload,
                    key_match=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"].get("grant_id") == gid,
                    semantic_match=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"] == payload,
                )

            first = tx.apply(lambda _: step_plan(g1))
            second = tx.apply(lambda _: step_plan(g2))

        self.assertEqual(counting.calls, 1)
        self.assertEqual(first.status, WriteStatus.APPENDED_VISIBLE)
        self.assertEqual(second.status, WriteStatus.APPENDED_VISIBLE)
        self.assertEqual(seen_counts[1], seen_counts[0] + 1)
        self.assertEqual(second.observed_head, first.committed_head)
        self.assertEqual(second.event["prev_hash"], first.event["hash"])
        self.assertEqual(first.event["at"], second.event["at"])
        self.assertEqual(datetime.fromisoformat(first.event["at"]), at_min(2))

    def test_explicit_at_boundary_single_clock_read_and_hidden_grant_unrevocable(self) -> None:
        # Pre-activation: explicit_at works with 0 clock reads; hidden grant rejected with 0 append
        service = grant.GrantCli(self.root, now=lambda: self.now)
        self.now = at_min(3)
        future_grant = self._record_grant(service, revision=10)
        self.now = at_min(1)
        before = self._ledger_bytes()
        with self.assertRaises(grant.GrantError) as hidden_err:
            service.revoke(
                actor=ACTOR, capability_ref=REVOKE_AUTH, grant_id=str(future_grant["seq"]), reason="too early",
            )
        self.assertEqual(hidden_err.exception.code, "E_GRANT_NOT_FOUND")
        self.assertEqual(self._ledger_bytes(), before)

        counting = _LockedCountingClock(service.ledger, at_min(5))
        service.ledger._read_clock = counting.read_utc
        pre_revoked = service.revoke(
            actor=ACTOR,
            capability_ref=REVOKE_AUTH,
            grant_id=str(future_grant["seq"]),
            reason="pre-activation explicit at",
            at=at_min(3).isoformat(),
        )
        self.assertEqual(pre_revoked["at"], at_min(3).isoformat())
        self.assertEqual(counting.calls, 0)

        # Post-activation: explicit_at rejected BEFORE clock read with zero append
        self._activate_foundation(at_min(10))
        g_post = self._record_grant(service, revision=11)
        counting.instant = at_min(8)
        counting.calls = 0
        before_post = self._ledger_bytes()
        with self.assertRaises(LedgerError) as post_err:
            service.revoke(
                actor=ACTOR,
                capability_ref=REVOKE_AUTH,
                grant_id=str(g_post["seq"]),
                reason="forbidden explicit at",
                at=at_min(10).isoformat(),
            )
        self.assertEqual(post_err.exception.code, flow_model.FIELD_OUT_OF_RANGE)
        self.assertEqual(counting.calls, 0)
        self.assertEqual(self._ledger_bytes(), before_post)

        # Normal post-activation revoke reads clock ONCE under lock and stamps monotonic max(8, 10) = 10
        committed = service.revoke(
            actor=ACTOR,
            capability_ref=REVOKE_AUTH,
            grant_id=str(g_post["seq"]),
            reason="monotonic post revoke",
        )
        self.assertEqual(counting.calls, 1)
        self.assertEqual(datetime.fromisoformat(committed["at"]), at_min(10))

    def test_bare_append_and_private_commit_raw_reject_without_permit_and_seed_refuses_real_repo(self) -> None:
        service = grant.GrantCli(self.root, now=lambda: self.now)
        recorded = self._record_grant(service)
        payload = {"grant_id": str(recorded["seq"]), "reason": "rogue", "capability_ref": REVOKE_AUTH}

        with self.assertRaises(CapabilityError):
            self.ledger.append("grant.revoked", ACTOR, recorded["object"], payload)
        with self.ledger.locked(), self.assertRaises(CapabilityError):
            self.ledger.append("grant.revoked", ACTOR, recorded["object"], payload, locked=True)
        with self.assertRaises(CapabilityError):
            self.ledger.append_planned("grant.revoked", ACTOR, recorded["object"], payload, planned_at=at_min(0).isoformat())
        with self.ledger.locked(), self.assertRaises(CapabilityError):
            self.ledger._commit_raw("grant.revoked", ACTOR, recorded["object"], payload)
        self.assertEqual([ev for ev in self.ledger.verified_events() if ev["type"] == "grant.revoked"], [])

        real_ledger = Ledger(REPO_ROOT)
        with self.assertRaisesRegex(ValueError, "隔离测试账本"):
            seed_grant_revoked(real_ledger, ACTOR, recorded["object"], payload, at=at_min(0).isoformat())

    def test_production_ast_has_zero_grant_revoked_bypass_and_scanner_catches_negatives(self) -> None:
        negatives = {
            "src/codist/rogue_const.py": "def f(l):\n    l.append('grant.revoked', {}, {}, {})\n",
            "src/codist/rogue_name.py": "def f(l):\n    l.append(GRANT_REVOKED, {}, {}, {})\n",
            "src/codist/rogue_raw.py": "def f(l):\n    l._commit_raw('grant.revoked', {}, {}, {})\n",
            "src/codist/rogue_test_import.py": "from tests.test_ledger_write_tx import seed_grant_revoked\n",
        }
        for path, snippet in negatives.items():
            with self.subTest(negative=path):
                self.assertTrue(scan_migrated_production_bypasses({path: snippet}))

        repo_sources = {
            p.relative_to(REPO_ROOT).as_posix(): p.read_text(encoding="utf-8-sig")
            for base in ("src/codist", "scripts")
            for p in sorted((REPO_ROOT / base).rglob("*.py"))
        }
        self.assertEqual(scan_migrated_production_bypasses(repo_sources), [])

    def test_other_suffix_policies_end_to_end_via_session(self) -> None:
        spec_unique = ledger_write_tx.EntrypointSpec(
            entrypoint_id="fixture.unique",
            policy=SuffixPolicy.UNIQUE_LIFECYCLE,
            event_types=frozenset({"note.recorded"}),
            allowed_roles=frozenset({"worker"}),
        )
        spec_defer = ledger_write_tx.EntrypointSpec(
            entrypoint_id="fixture.defer",
            policy=SuffixPolicy.IDEMPOTENT_DEFER,
            event_types=frozenset({"note.recorded"}),
            allowed_roles=frozenset({"worker"}),
        )
        spec_audit = ledger_write_tx.EntrypointSpec(
            entrypoint_id="fixture.audit",
            policy=SuffixPolicy.AUDIT_APPEND_ONLY,
            event_types=frozenset({"capability.denied"}),
            allowed_roles=frozenset({"validator"}),
        )
        patched = MappingProxyType({
            **ledger_write_tx.ENTRYPOINT_REGISTRY,
            "fixture.unique": spec_unique,
            "fixture.defer": spec_defer,
            "fixture.audit": spec_audit,
        })
        with patch.object(ledger_write_tx, "ENTRYPOINT_REGISTRY", patched):
            self._seed_note(self.ledger, "barrier-p", at_min(5))
            self._seed_note(self.ledger, "hidden-rel", at_min(1))
            self.now = at_min(1)
            plan_note = WritePlan.append(
                "note.recorded",
                WORKER,
                {"kind": "note", "id": "u1"},
                {"note_id": "u1", "kind": "risk", "affects_current": False, "text": "u1"},
                key_match=lambda ev: ev.get("type") == "note.recorded" and ev["payload"].get("note_id") == "u1",
                semantic_match=lambda ev: ev.get("type") == "note.recorded" and ev["payload"].get("note_id") == "u1",
                relevant=lambda ev: ev.get("type") == "note.recorded" and ev["payload"].get("note_id") == "hidden-rel",
            )
            before = self._ledger_bytes()
            with self.ledger.write_tx("fixture.unique", decide=lambda _: plan_note) as tx:
                self.assertEqual(tx.outcome.status, WriteStatus.CONFLICT)
            with self.ledger.write_tx("fixture.defer", decide=lambda _: plan_note) as tx:
                self.assertEqual(tx.outcome.status, WriteStatus.DEFERRED_HIDDEN)
            self.assertEqual(self._ledger_bytes(), before)

            audit_plan = WritePlan.append(
                "capability.denied",
                {"role": "validator", "id": "codist.ledger"},
                {"kind": "system", "id": "audit"},
                {"attempted_type": "note.recorded", "actor_role": "worker", "actor_id": "w", "reason": "fixture"},
            )
            with self.ledger.write_tx("fixture.audit", decide=lambda _: audit_plan) as tx:
                self.assertEqual(tx.outcome.status, WriteStatus.APPENDED_HIDDEN)
            with self.ledger.write_tx("fixture.audit", decide=lambda _: audit_plan) as tx:
                self.assertEqual(tx.outcome.status, WriteStatus.APPENDED_HIDDEN)

    def test_r1_predicates_receive_deeply_frozen_snapshots_zero_append_and_verify(self) -> None:
        # 1. Direct pure-domain gate: mutable visible and hidden rows are deeply frozen before predicates run.
        vis_row: dict[str, object] = {
            "seq": 1,
            "key": "k1",
            "sem": "s1",
            "payload": {"nested": {"flag": "ok"}, "items": [{"v": 1}], "tags": {"a", "b"}},
        }
        hid_row: dict[str, object] = {
            "seq": 2,
            "key": "other",
            "sem": "x",
            "rel": True,
            "payload": {"nested": {"flag": "hidden"}, "items": [{"v": 2}], "tags": {"c"}},
        }
        seen_types: list[tuple[int, type, type, type, type]] = []

        def inspect_readonly(row: object) -> bool:
            assert isinstance(row, MappingProxyType)
            payload = row["payload"]
            seen_types.append((
                row["seq"],
                type(row),
                type(payload["nested"]),
                type(payload["items"]),
                type(payload["tags"]),
            ))
            return row["key"] == "k1"

        plan_ok = WritePlan.append(
            "grant.revoked",
            ACTOR,
            {"kind": "grant", "id": "1"},
            {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
            key_match=inspect_readonly,
            semantic_match=lambda row: row["sem"] == "s1",
            relevant=lambda row: bool(row.get("rel")),
        )
        status, _, _ = ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, plan_ok)
        self.assertEqual(status, WriteStatus.CONFLICT)
        self.assertEqual(
            seen_types,
            [
                (1, MappingProxyType, MappingProxyType, tuple, frozenset),
                (2, MappingProxyType, MappingProxyType, tuple, frozenset),
            ],
        )

        def mutate_top(row: object) -> bool:
            row["seq"] = 999  # type: ignore[index]
            return False

        def mutate_nested_map(row: object) -> bool:
            row["payload"]["nested"]["flag"] = "tampered"  # type: ignore[index]
            return False

        def mutate_nested_list(row: object) -> bool:
            row["payload"]["items"][0] = {"v": 999}  # type: ignore[index]
            return False

        def mutate_nested_list_map(row: object) -> bool:
            row["payload"]["items"][0]["v"] = 999  # type: ignore[index]
            return False

        def mutate_nested_set(row: object) -> bool:
            row["payload"]["tags"] |= {"z"}  # type: ignore[index]
            return False

        for label, mutator in (
            ("top", mutate_top),
            ("nested_map", mutate_nested_map),
            ("nested_list", mutate_nested_list),
            ("nested_list_map", mutate_nested_list_map),
            ("nested_set", mutate_nested_set),
        ):
            with self.subTest(target="visible_key_match", case=label):
                bad_plan = WritePlan.append(
                    "grant.revoked", ACTOR, {"kind": "grant", "id": "1"},
                    {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
                    key_match=mutator,
                )
                with self.assertRaises(TypeError):
                    ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, bad_plan)
            with self.subTest(target="visible_semantic_match", case=label):
                bad_plan = WritePlan.append(
                    "grant.revoked", ACTOR, {"kind": "grant", "id": "1"},
                    {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
                    key_match=lambda r: r["seq"] == 1,
                    semantic_match=mutator,
                )
                with self.assertRaises(TypeError):
                    ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, bad_plan)
            with self.subTest(target="hidden_key_match", case=label):
                bad_plan = WritePlan.append(
                    "grant.revoked", ACTOR, {"kind": "grant", "id": "1"},
                    {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
                    key_match=lambda r, m=mutator: m(r) if r["seq"] == 2 else False,
                )
                with self.assertRaises(TypeError):
                    ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, bad_plan)
            with self.subTest(target="hidden_semantic_match", case=label):
                bad_plan = WritePlan.append(
                    "grant.revoked", ACTOR, {"kind": "grant", "id": "1"},
                    {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
                    key_match=lambda r: r["seq"] == 2,
                    semantic_match=mutator,
                )
                with self.assertRaises(TypeError):
                    ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, bad_plan)
            with self.subTest(target="hidden_relevant", case=label):
                bad_plan = WritePlan.append(
                    "grant.revoked", ACTOR, {"kind": "grant", "id": "1"},
                    {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
                    key_match=lambda _r: False,
                    relevant=lambda r, m=mutator: m(r) if r["seq"] == 2 else False,
                )
                with self.assertRaises(TypeError):
                    ledger_time_view.evaluate_write_gate([vis_row, hid_row], [vis_row], SuffixPolicy.IDEMPOTENT_RETURN, bad_plan)
        self.assertEqual(vis_row["seq"], 1)
        self.assertEqual(hid_row["seq"], 2)
        self.assertEqual(vis_row["payload"]["nested"]["flag"], "ok")
        self.assertEqual(hid_row["payload"]["nested"]["flag"], "hidden")

        # 2. End-to-end central write_tx: visible & hidden top-level and nested writes fail with TypeError, 0 append, ledger verifies.
        service = grant.GrantCli(self.root, now=lambda: self.now)
        recorded = self._record_grant(service)
        self._seed_note(self.ledger, "barrier-r1", at_min(2))
        self.now = at_min(1)
        payload = {"grant_id": str(recorded["seq"]), "reason": "r1-probe", "capability_ref": REVOKE_AUTH}
        before = self._ledger_bytes()

        def make_mutating_pred(target_type: str, nested: bool):
            def pred(row: object) -> bool:
                if row.get("type") == target_type:  # type: ignore[attr-defined]
                    if nested:
                        row["payload"]["reason" if target_type == "grant.recorded" else "text"] = "tampered"  # type: ignore[index]
                    else:
                        row["seq"] = 999  # type: ignore[index]
                return False
            return pred

        for case_name, target_type, nested, slot in (
            ("visible_top_key", "grant.recorded", False, "key_match"),
            ("visible_nested_key", "grant.recorded", True, "key_match"),
            ("hidden_top_key", "note.recorded", False, "key_match"),
            ("hidden_nested_key", "note.recorded", True, "key_match"),
            ("hidden_top_relevant", "note.recorded", False, "relevant"),
            ("hidden_nested_relevant", "note.recorded", True, "relevant"),
        ):
            with self.subTest(tx_case=case_name):
                mut = make_mutating_pred(target_type, nested)
                kwargs = {slot: mut} if slot == "key_match" else {"key_match": lambda _r: False, "relevant": mut}
                with self.assertRaises(TypeError):
                    with self.ledger.write_tx(
                        "grant.revoke",
                        decide=lambda _view, kw=kwargs: WritePlan.append(
                            "grant.revoked", ACTOR, recorded["object"], payload, **kw,
                        ),
                    ):
                        pass
                self.assertEqual(self._ledger_bytes(), before)
                self.assertEqual(self.ledger.verify(), 2)

    def test_r2_visible_replay_with_hidden_suffix_combination_matrix(self) -> None:
        def row(seq: int, key: str, sem: str, rel: bool = False) -> dict[str, object]:
            return {"seq": seq, "key": key, "sem": sem, "rel": rel}

        plan = WritePlan.append(
            "grant.revoked",
            ACTOR,
            {"kind": "grant", "id": "1"},
            {"grant_id": "1", "reason": "r", "capability_ref": REVOKE_AUTH},
            key_match=lambda ev: ev.get("key") == "k1",
            semantic_match=lambda ev: ev.get("key") == "k1" and ev.get("sem") == "s1",
            relevant=lambda ev: ev.get("key") == "k1" or bool(ev.get("rel")),
        )
        vis_same = row(1, "k1", "s1")
        vis_diff = row(1, "k1", "s2")
        combined = {
            "vis_replay_plus_clear": ([vis_same], [vis_same]),
            "vis_replay_plus_hidden_same": ([vis_same, row(2, "k1", "s1")], [vis_same]),
            "vis_replay_plus_hidden_mismatch": ([vis_same, row(2, "k1", "s2")], [vis_same]),
            "vis_replay_plus_two_hidden_same": ([vis_same, row(2, "k1", "s1"), row(3, "k1", "s1")], [vis_same]),
            "vis_replay_plus_hidden_relevant": ([vis_same, row(2, "other", "x", rel=True)], [vis_same]),
            "vis_replay_plus_same_and_conflict": (
                [vis_same, row(2, "k1", "s1"), row(3, "other", "x", rel=True)],
                [vis_same],
            ),
            "vis_mismatch_plus_hidden_same": ([vis_diff, row(2, "k1", "s1")], [vis_diff]),
            "vis_mismatch_plus_hidden_relevant": ([vis_diff, row(2, "other", "x", rel=True)], [vis_diff]),
        }
        expected = {
            SuffixPolicy.IDEMPOTENT_RETURN: {
                "vis_replay_plus_clear": WriteStatus.REPLAYED_VISIBLE,
                "vis_replay_plus_hidden_same": WriteStatus.DEFERRED_HIDDEN,
                "vis_replay_plus_hidden_mismatch": WriteStatus.CONFLICT,
                "vis_replay_plus_two_hidden_same": WriteStatus.CONFLICT,
                "vis_replay_plus_hidden_relevant": WriteStatus.CONFLICT,
                "vis_replay_plus_same_and_conflict": WriteStatus.CONFLICT,
                "vis_mismatch_plus_hidden_same": WriteStatus.CONFLICT,
                "vis_mismatch_plus_hidden_relevant": WriteStatus.CONFLICT,
            },
            SuffixPolicy.IDEMPOTENT_DEFER: {
                "vis_replay_plus_clear": WriteStatus.REPLAYED_VISIBLE,
                "vis_replay_plus_hidden_same": WriteStatus.DEFERRED_HIDDEN,
                "vis_replay_plus_hidden_mismatch": WriteStatus.CONFLICT,
                "vis_replay_plus_two_hidden_same": WriteStatus.CONFLICT,
                "vis_replay_plus_hidden_relevant": WriteStatus.DEFERRED_HIDDEN,
                "vis_replay_plus_same_and_conflict": WriteStatus.CONFLICT,
                "vis_mismatch_plus_hidden_same": WriteStatus.CONFLICT,
                "vis_mismatch_plus_hidden_relevant": WriteStatus.CONFLICT,
            },
            SuffixPolicy.UNIQUE_LIFECYCLE: {name: WriteStatus.CONFLICT for name in combined},
            SuffixPolicy.AUDIT_APPEND_ONLY: {name: None for name in combined},
        }
        for policy, matrix in expected.items():
            for name, (physical, visible) in combined.items():
                with self.subTest(policy=policy.kind, scenario=name):
                    status, _, _ = ledger_time_view.evaluate_write_gate(physical, visible, policy, plan)
                    self.assertEqual(status, matrix[name])

        # End-to-end WriteTxSession: visible replay + hidden suffix under IDEMPOTENT_RETURN and IDEMPOTENT_DEFER.
        spec_defer = ledger_write_tx.EntrypointSpec(
            entrypoint_id="fixture.r2_defer",
            policy=SuffixPolicy.IDEMPOTENT_DEFER,
            event_types=frozenset({"grant.revoked"}),
            allowed_roles=frozenset({"supervisor"}),
        )
        patched = MappingProxyType({**ledger_write_tx.ENTRYPOINT_REGISTRY, "fixture.r2_defer": spec_defer})
        for case, expect_return, expect_defer in (
            ("clear", WriteStatus.REPLAYED_VISIBLE, WriteStatus.REPLAYED_VISIBLE),
            ("hidden_same", WriteStatus.DEFERRED_HIDDEN, WriteStatus.DEFERRED_HIDDEN),
            ("hidden_mismatch", WriteStatus.CONFLICT, WriteStatus.CONFLICT),
            ("two_hidden_same", WriteStatus.CONFLICT, WriteStatus.CONFLICT),
            ("hidden_relevant", WriteStatus.CONFLICT, WriteStatus.DEFERRED_HIDDEN),
            ("same_plus_conflict", WriteStatus.CONFLICT, WriteStatus.CONFLICT),
        ):
            with self.subTest(tx_combo=case):
                root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
                now_box = [at_min(0)]
                store = Ledger(root, clock_source=lambda: now_box[0])
                cli = grant.GrantCli(root, now=lambda: now_box[0])
                rec = self._record_grant(cli)
                gid = str(rec["seq"])
                payload = {"grant_id": gid, "reason": "r2-same", "capability_ref": REVOKE_AUTH}
                cli.revoke(actor=ACTOR, capability_ref=REVOKE_AUTH, grant_id=gid, reason="r2-same")
                self._seed_note(store, f"bar-{case}", at_min(2))
                if case == "hidden_same":
                    seed_grant_revoked(store, ACTOR, rec["object"], payload, at=at_min(1).isoformat())
                elif case == "hidden_mismatch":
                    seed_grant_revoked(store, ACTOR, rec["object"], payload | {"reason": "r2-diff"}, at=at_min(1).isoformat())
                elif case == "two_hidden_same":
                    seed_grant_revoked(store, ACTOR, rec["object"], payload, at=at_min(1).isoformat())
                    seed_grant_revoked(store, ACTOR, rec["object"], payload, at=at_min(1).isoformat())
                elif case == "hidden_relevant":
                    seed_grant_revoked(
                        store, ACTOR, rec["object"],
                        {"grant_id": AUTH, "reason": "legacy-auth", "capability_ref": AUTH},
                        at=at_min(1).isoformat(),
                    )
                elif case == "same_plus_conflict":
                    seed_grant_revoked(store, ACTOR, rec["object"], payload, at=at_min(1).isoformat())
                    seed_grant_revoked(
                        store, ACTOR, rec["object"],
                        {"grant_id": AUTH, "reason": "legacy-auth", "capability_ref": AUTH},
                        at=at_min(1).isoformat(),
                    )
                now_box[0] = at_min(1)
                before = (store.path.read_bytes(), store.head_path.read_bytes())

                def make_plan(_view: WriteView) -> WritePlan:
                    return WritePlan.append(
                        "grant.revoked",
                        ACTOR,
                        rec["object"],
                        payload,
                        key_match=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"].get("grant_id") == gid,
                        semantic_match=lambda ev: (
                            ev.get("type") == "grant.revoked"
                            and ev["actor"] == ACTOR
                            and ev["object"] == rec["object"]
                            and ev["payload"] == payload
                            and ev.get("cause_seq") is None
                        ),
                        relevant=lambda ev: ev.get("type") == "grant.revoked" and ev["payload"].get("grant_id") in (gid, AUTH),
                    )

                with store.write_tx("grant.revoke", decide=make_plan) as tx_ret:
                    out_ret = tx_ret.outcome
                self.assertEqual(out_ret.status, expect_return)
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)
                if expect_return != WriteStatus.REPLAYED_VISIBLE:
                    self.assertIsNone(out_ret.event)
                with patch.object(ledger_write_tx, "ENTRYPOINT_REGISTRY", patched):
                    with store.write_tx("fixture.r2_defer", decide=make_plan) as tx_def:
                        out_def = tx_def.outcome
                self.assertEqual(out_def.status, expect_defer)
                self.assertEqual((store.path.read_bytes(), store.head_path.read_bytes()), before)

    def test_r3_uuid7_derives_from_event_time_without_global_wall_clock(self) -> None:
        def assert_uuid7_matches(event: Mapping[str, object], expected_dt: datetime) -> None:
            parsed = uuid.UUID(str(event["event_id"]))
            self.assertEqual(parsed.version, 7)
            self.assertEqual(parsed.variant, uuid.RFC_4122)
            self.assertEqual(parsed.int >> 80, int(expected_dt.timestamp() * 1000))

        # 1. Pre-foundation explicit at: 0 global clock reads (utc_now & now_ms) and 0 injected clock reads.
        service = grant.GrantCli(self.root, now=lambda: self.now)
        g1 = self._record_grant(service, revision=1)
        g2 = self._record_grant(service, revision=2)
        g3 = self._record_grant(service, revision=3)
        counting = _LockedCountingClock(service.ledger, at_min(9))
        service.ledger._read_clock = counting.read_utc
        ledger_counting = _LockedCountingClock(self.ledger, at_min(9))
        self.ledger._read_clock = ledger_counting.read_utc

        with (
            patch.object(clock, "utc_now", side_effect=AssertionError("unexpected clock.utc_now")) as utc_mock,
            patch.object(clock, "now_ms", side_effect=AssertionError("unexpected clock.now_ms")) as ms_mock,
        ):
            explicit_iso = at_min(4).isoformat()
            rev_explicit = service.revoke(
                actor=ACTOR, capability_ref=REVOKE_AUTH, grant_id=str(g1["seq"]),
                reason="explicit-pre", at=explicit_iso,
            )
            self.assertEqual(rev_explicit["at"], explicit_iso)
            assert_uuid7_matches(rev_explicit, at_min(4))
            self.assertEqual((counting.calls, utc_mock.call_count, ms_mock.call_count), (0, 0, 0))

            note_explicit = self.ledger.append(
                "note.recorded", WORKER, {"kind": "note", "id": "r3-explicit"},
                {"note_id": "r3-explicit", "kind": "risk", "affects_current": False, "text": "r3"},
                at=explicit_iso,
            )
            self.assertEqual(note_explicit["at"], explicit_iso)
            assert_uuid7_matches(note_explicit, at_min(4))
            self.assertEqual((ledger_counting.calls, utc_mock.call_count, ms_mock.call_count), (0, 0, 0))

            seed_explicit = seed_grant_revoked(
                self.ledger, ACTOR, g2["object"],
                {"grant_id": str(g2["seq"]), "reason": "seed-explicit", "capability_ref": REVOKE_AUTH},
                at=at_min(5).isoformat(),
            )
            self.assertEqual(seed_explicit["at"], at_min(5).isoformat())
            assert_uuid7_matches(seed_explicit, at_min(5))
            self.assertEqual((ledger_counting.calls, utc_mock.call_count, ms_mock.call_count), (0, 0, 0))

            # 2. Pre-foundation default path (at=None): injected clock read exactly once, 0 global clock reads.
            counting.instant = at_min(6)
            counting.calls = 0
            rev_default = service.revoke(
                actor=ACTOR, capability_ref=REVOKE_AUTH, grant_id=str(g3["seq"]), reason="default-pre",
            )
            self.assertEqual((counting.calls, utc_mock.call_count, ms_mock.call_count), (1, 0, 0))
            assert_uuid7_matches(rev_default, at_min(6))

            ledger_counting.instant = at_min(7)
            ledger_counting.calls = 0
            note_default = self.ledger.append(
                "note.recorded", WORKER, {"kind": "note", "id": "r3-default"},
                {"note_id": "r3-default", "kind": "risk", "affects_current": False, "text": "r3"},
            )
            self.assertEqual((ledger_counting.calls, utc_mock.call_count, ms_mock.call_count), (1, 0, 0))
            assert_uuid7_matches(note_default, at_min(7))

            counting.instant = at_min(7)
            g4 = self._record_grant(service, revision=4)
            ledger_counting.instant = at_min(8)
            ledger_counting.calls = 0
            seed_default = seed_grant_revoked(
                self.ledger, ACTOR, g4["object"],
                {"grant_id": str(g4["seq"]), "reason": "seed-default", "capability_ref": REVOKE_AUTH},
            )
            self.assertEqual((ledger_counting.calls, utc_mock.call_count, ms_mock.call_count), (1, 0, 0))
            assert_uuid7_matches(seed_default, at_min(8))

            # 3. Post-foundation monotonic path: injected clock read once, rollback clamps UUIDv7 to effective_at.
            self._activate_foundation(at_min(15))
            g5 = self._record_grant(service, revision=5)
            counting.instant = at_min(10)
            counting.calls = 0
            rev_mono = service.revoke(
                actor=ACTOR, capability_ref=REVOKE_AUTH, grant_id=str(g5["seq"]), reason="mono-post",
            )
            self.assertEqual((counting.calls, utc_mock.call_count, ms_mock.call_count), (1, 0, 0))
            self.assertEqual(datetime.fromisoformat(rev_mono["at"]), at_min(15))
            assert_uuid7_matches(rev_mono, at_min(15))

            g6 = self._record_grant(service, revision=6)
            ledger_counting.instant = at_min(11)
            ledger_counting.calls = 0
            seed_mono = seed_grant_revoked(
                self.ledger, ACTOR, g6["object"],
                {"grant_id": str(g6["seq"]), "reason": "seed-mono", "capability_ref": REVOKE_AUTH},
            )
            self.assertEqual((ledger_counting.calls, utc_mock.call_count, ms_mock.call_count), (1, 0, 0))
            self.assertEqual(datetime.fromisoformat(seed_mono["at"]), at_min(15))
            assert_uuid7_matches(seed_mono, at_min(15))
        self.ledger.verify()


if __name__ == "__main__":
    unittest.main()
