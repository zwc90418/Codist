"""DRW-0064/T01 Batch 2: central write_tx for registrations, grants/waivers, and snapshots."""

from __future__ import annotations

import ast
import contextlib
import copy
import io
import json
import os
import subprocess
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest import mock

from codist import (
    arch,
    arch_register,
    arch_schema,
    arch_snapshot,
    activation,
    clock,
    closure_model,
    drawing,
    drawing_archive,
    drawing_registry,
    drawing_rituals,
    evidence_waiver,
    grant,
    ledger_core,
    ledger_store,
    ledger_time_view,
    ledger_write_tx,
    milestones,
    plan_inputs,
    prd,
    prd_registry,
    registration_transaction,
    run_debt,
)
from codist.canonical import canonical_bytes, content_hash, prd_digest, prd_hash, sha256_hex
from codist.declarations import drawing_hash
from codist.ledger_codes import CapabilityError, LedgerError
from codist.ledger_store import Ledger, LedgerBusy

from tests import change_support as cs
from tests import design_chain_support as dcs
from tests import support as prd_support
from tests.registration_support import fixture_append
from tests.support import ROOT

UTC = timezone.utc
T_BASE = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)
T_BARRIER = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
T_VISIBLE = datetime(2026, 12, 10, 13, 0, 0, tzinfo=UTC)
SUPERVISOR = {"role": "supervisor", "id": "sup-batch2"}
REVIEWER = {"role": "reviewer", "id": "rev-batch2"}
CAP_AUTH = "operator@2026-12-10T02:34:56+08:00:batch2-test"


def _step_clock(start: datetime):
    state = {"current": start}

    def read() -> datetime:
        return state["current"]

    def set_at(moment: datetime) -> None:
        state["current"] = moment

    return read, set_at


def _append_barrier(ledger: Ledger, at: datetime = T_BARRIER) -> dict[str, Any]:
    """Append a non-migrated future-timestamp event so writes at T_BASE become hidden."""
    return ledger.append(
        "task.accepted",
        SUPERVISOR,
        {"kind": "task", "id": "DRW-0099/T99", "rev": 1},
        {"drawing_id": "DRW-0099", "task_id": "T99"},
        at=at.isoformat(),
    )


def _activate_foundation(ledger: Ledger, *, at: datetime = T_BASE) -> dict[str, Any]:
    return ledger.append(
        "drawing.activated",
        SUPERVISOR,
        {"kind": "drawing", "id": "DRW-0064"},
        {"drawing": {"id": "DRW-0064", "rev": 3}},
        at=at.isoformat(),
    )


def _write_prd_file(root: Path, block: dict[str, Any]) -> Path:
    path = root / "prd" / f"{block['prd_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(prd_support.sample_markdown(block), encoding="utf-8", newline="\n")
    return path


def _seed_arch_root(root: Path) -> tuple[Path, dict[str, Any], str]:
    dcs.write_prd_registry(root)
    dcs.write_clock_sources(root)
    block = dcs.arch_block()
    text = dcs.arch_markdown(block)
    path = root / "arch" / "ARCH-0001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path, block, text


def _seed_drawing_root(root: Path, *, drawing_id: str = "DRW-9002") -> tuple[Path, dict[str, Any]]:
    prd_block = cs.seed_project(root)
    block = cs.base_block(prd_block, drawing_id=drawing_id, revision=1)
    created = block["tasks"][0]["declarations"]["created"][0]
    created_path = created["path"] if isinstance(created, dict) else created
    block["tasks"][0]["declarations"]["owners"] = [
        {"path": created_path, "owner": f"{drawing_id}/T01", "reason": "owned by T01"},
    ]
    block = cs.resign(block)
    path = cs.write_candidate(root, block)
    return path, block


def _run_cli(fn, argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fn(argv)
    return code, out.getvalue(), err.getvalue()


@contextlib.contextmanager
def _patch_clocks(read_fn):
    with (
        mock.patch.object(clock, "utc_now", side_effect=read_fn),
        mock.patch.object(registration_transaction.clock, "utc_now", side_effect=read_fn),
        mock.patch.object(ledger_store.clock, "utc_now", side_effect=read_fn),
        mock.patch.object(prd.clock, "utc_now", side_effect=read_fn),
    ):
        yield


class Batch2RegistrationWriteTxTest(unittest.TestCase):
    """Covers Batch 2 adjudication section 4 proof items 1-9."""

    def test_1_registry_entrypoints_and_bare_append_sealing(self) -> None:
        expected = {
            "grant.revoke",
            "prd.register",
            "prd.resign",
            "arch.register",
            "milestones.confirm",
            "drawing.register",
            "drawing.activate",
            "ledger.record_grant",
            "drawing.record_evidence_waiver",
            "ledger.record_waiver",
        }
        self.assertEqual(set(ledger_write_tx.ENTRYPOINT_REGISTRY), expected)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = Ledger(root)
            sealed = [
                ("grant.revoked", SUPERVISOR, {"kind": "grant", "id": "1", "rev": 1},
                 {"grant_id": "1", "capability_ref": CAP_AUTH, "reason": "x"}),
                ("prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": 1},
                 {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "a" * 64, "digest": "b" * 64,
                  "title": "t", "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": T_BASE.isoformat()}),
                ("prd.resigned", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": 1},
                 {"prd_id": "PRD-0001", "revision": 1, "prd_hash": "a" * 64, "digest": "b" * 64,
                  "confirmed_by": "operator", "confirmed_at": T_BASE.isoformat(),
                  "superseded": {"digest": "c" * 64, "at": T_BASE.isoformat()}}),
                ("arch.registered", {"role": "validator", "id": "codist.arch"}, {"kind": "arch", "id": "ARCH-0001", "rev": 1},
                 {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "a" * 64}),
                ("milestones.confirmed", {"role": "validator", "id": "codist.milestones"}, {"kind": "milestone", "id": "PLAN", "rev": 1},
                 {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1, "plan_digest": "a" * 64}),
                ("drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": "DRW-0001", "rev": 1},
                 {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
                  "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64}, "task_ids": ["T01"]}),
                ("review.waived", SUPERVISOR, {"kind": "drawing", "id": "DRW-0001", "rev": 1},
                 {"object": "drawing/DRW-0001@1", "reason": "r", "capability_ref": CAP_AUTH}),
            ]
            for etype, actor, obj, payload in sealed:
                with self.subTest(event_type=etype, method="append"):
                    with self.assertRaises(CapabilityError):
                        ledger.append(etype, actor, obj, payload, at=T_BASE.isoformat())
                with self.subTest(event_type=etype, method="append_planned"):
                    with self.assertRaises(CapabilityError):
                        ledger.append_planned(etype, actor, obj, payload, planned_at=T_BASE.isoformat())
            self.assertEqual([e for e in ledger.events() if e["type"] != "capability.denied"], [])

    def test_2_prd_register_six_scenarios_and_crash_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            block = prd_support.signed_sample()
            path = _write_prd_file(root, block)
            ledger = Ledger(root, clock_source=read_clock)

            # 2a) Visible first write + visible replay (with changed confirmation -> snapshot untouched)
            with _patch_clocks(read_clock):
                first = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertTrue(first["ok"], first)
                self.assertFalse(first["already"])
                snap = root / "prd" / "PRD-0001.rev1.json"
                reg = root / "prd" / "REGISTRY.json"
                self.assertTrue(snap.is_file() and reg.is_file())
                snap_bytes = snap.read_bytes()

                # Replay with changed confirmation does not overwrite first snapshot or append
                alt = copy.deepcopy(block)
                alt["confirmation"]["at"] = (T_BASE + timedelta(minutes=5)).isoformat()
                _write_prd_file(root, alt)
                second = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertTrue(second["ok"], second)
                self.assertTrue(second["already"])
                self.assertEqual(snap.read_bytes(), snap_bytes)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.registered"]), 1)

                # Crash recovery: missing projection rebuilt (+0 events)
                reg.unlink()
                rebuilt = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertTrue(rebuilt["ok"] and rebuilt["already"])
                self.assertTrue(reg.is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.registered"]), 1)

                # Crash recovery: missing or tampered snapshot -> fail-closed
                snap.write_bytes(b'{"tampered": true}\n')
                tampered = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertFalse(tampered["ok"], "tampered PRD snapshot must fail-closed")
                snap.unlink()
                missing = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertFalse(missing["ok"], "missing PRD snapshot must fail-closed")
                self.assertFalse(snap.exists(), "must not fabricate snapshot from working draft")

        # 2b) Hidden same-write, deferred hidden, hidden semantic conflict, and CLI exit 4 / zero projection
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            block = prd_support.signed_sample()
            path = _write_prd_file(root, block)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)

            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy) as caught1:
                    prd.register_file(path, root=root, today=T_BASE.date())
                self.assertIn("seq=", caught1.exception.detail)
                self.assertFalse((root / "prd" / "REGISTRY.json").exists(), "hidden register must not publish registry")
                hidden_count = len([e for e in ledger.events() if e["type"] == "prd.registered"])
                self.assertEqual(hidden_count, 1)

                # Same-cutoff reentry behind barrier -> deferred_hidden (LedgerBusy, CLI 4, +0 events, zero projection)
                code, _out, err = _run_cli(prd.main, ["register", str(path), "--root", str(root)])
                self.assertEqual(code, 4, err)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.registered"]), 1)
                self.assertFalse((root / "prd" / "REGISTRY.json").exists())

                # Hidden relevant suffix conflict: same rev, different content -> conflict (CLI 2, +0 events)
                other = copy.deepcopy(block)
                other["title"] = "different title on hidden rev1"
                _write_prd_file(root, other)
                code2, _out2, _err2 = _run_cli(prd.main, ["register", str(path), "--root", str(root)])
                self.assertEqual(code2, 2)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.registered"]), 1)
                self.assertFalse((root / "prd" / "REGISTRY.json").exists())

                # Advance clock past barrier -> visible replay publishes projection (+0 events)
                _write_prd_file(root, block)
                set_clock(T_VISIBLE)
                ok = prd.register_file(path, root=root, today=T_VISIBLE.date())
                self.assertTrue(ok["ok"] and ok["already"], ok)
                self.assertTrue((root / "prd" / "REGISTRY.json").is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.registered"]), 1)

    def test_3_prd_resign_central_tx_hidden_crash_recovery_and_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            block = prd_support.signed_sample()
            path = _write_prd_file(root, block)
            # Modify requirement statement so resign is needed
            block["requirements"][0]["statement"] = "修改后需求需要重签。"
            _write_prd_file(root, block)
            original_raw = path.read_bytes()
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)

            # Hidden resign: raises LedgerBusy, CLI 4, and MUST NOT mutate PRD file
            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    prd.confirm(path, by="agent", resign=True, root=root)
                self.assertEqual(path.read_bytes(), original_raw, "hidden resign must never mutate PRD body")
                code, _out, err = _run_cli(prd.main, ["confirm", str(path), "--resign", "--root", str(root)])
                self.assertEqual(code, 4, err)
                self.assertEqual(path.read_bytes(), original_raw)
                resign_events = [e for e in ledger.events() if e["type"] == "prd.resigned"]
                self.assertEqual(len(resign_events), 1)
                self.assertEqual(resign_events[0]["payload"]["confirmed_at"], resign_events[0]["at"])

                # Advance past barrier -> crash-recovery replay writes file using event signature facts (+0 events)
                set_clock(T_VISIBLE)
                res = prd.confirm(path, by="agent", resign=True, root=root)
                self.assertTrue(res["already"] or res["digest"])
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.resigned"]), 1)
                updated_block, findings = prd.read_document(path)
                self.assertEqual(findings, [])
                self.assertEqual(updated_block["confirmation"]["at"], resign_events[0]["payload"]["confirmed_at"])
                self.assertEqual(updated_block["confirmation"]["digest"], resign_events[0]["payload"]["digest"])

    def test_4_arch_register_six_scenarios_registry_refresh_and_orphan_immutability(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            path, block, text = _seed_arch_root(root)
            ledger = Ledger(root, clock_source=read_clock)

            # Orphan snapshot with different bytes must be refused (not overwritten, not deleted)
            orphan = root / "arch" / "ARCH-0001.rev1.md"
            orphan.parent.mkdir(parents=True, exist_ok=True)
            orphan.write_bytes(b"different orphan bytes\n")
            with _patch_clocks(read_clock):
                refused = arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse(refused["ok"])
                self.assertEqual(orphan.read_bytes(), b"different orphan bytes\n")
                self.assertEqual([e for e in ledger.events() if e["type"] == "arch.registered"], [])
            orphan.unlink()

            # Visible first write -> publishes arch/REGISTRY.json outside lock
            with _patch_clocks(read_clock):
                first = arch_register.register_file(path, root, require_review_record=False)
                self.assertTrue(first["ok"] and not first["already"], first)
                reg = root / "arch" / "REGISTRY.json"
                self.assertTrue(reg.is_file(), "visible ARCH register must refresh arch/REGISTRY.json")

                # Missing registry repaired on visible replay (+0 events)
                reg.unlink()
                replay = arch_register.register_file(path, root, require_review_record=False)
                self.assertTrue(replay["ok"] and replay["already"], replay)
                self.assertTrue(reg.is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "arch.registered"]), 1)

                # Missing or tampered snapshot fails closed
                snap = root / "arch" / "ARCH-0001.rev1.md"
                snap.write_text(text.replace("夹具架构", "篡改标题"), encoding="utf-8")
                bad = arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse(bad["ok"])
                snap.unlink()
                bad2 = arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse(bad2["ok"])
                self.assertFalse(snap.exists())

        # Hidden ARCH register -> raises LedgerBusy, CLI exit 4, zero REGISTRY.json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            path, block, _text = _seed_arch_root(root)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)

            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse((root / "arch" / "REGISTRY.json").exists(), "hidden ARCH must not publish registry")
                code, _out, err = _run_cli(arch.main, ["register", str(path), "--root", str(root), "--no-placeholder"])
                self.assertEqual(code, 4, err)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "arch.registered"]), 1)
                self.assertFalse((root / "arch" / "REGISTRY.json").exists())

                set_clock(T_VISIBLE)
                code_ok, _out_ok, err_ok = _run_cli(arch.main, ["register", str(path), "--root", str(root), "--no-placeholder"])
                self.assertEqual(code_ok, 0, err_ok)
                self.assertTrue((root / "arch" / "REGISTRY.json").is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "arch.registered"]), 1)

    def test_5_milestones_confirm_snapshot_idempotency_hidden_and_recovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            fx = dcs.milestones_confirm_root(root)
            dcs.write_plan_placeholder(root, fx["plan"])
            ledger = Ledger(root, clock_source=read_clock)

            with _patch_clocks(read_clock):
                code, out, err = _run_cli(milestones.main, ["confirm", "--root", str(root), "--json"])
                self.assertEqual(code, 0, out + err)
                snap = root / "docs" / "plan.milestones.rev1.json"
                current = root / "docs" / "plan.milestones.json"
                self.assertTrue(snap.is_file(), "milestones confirm must write immutable docs/plan.milestones.rev1.json")
                self.assertTrue(current.is_file())
                ev_count = len([e for e in ledger.events() if e["type"] == "milestones.confirmed"])
                self.assertEqual(ev_count, 1)

                # Same-digest reentry is idempotent (+0 events) and repairs deleted projection
                current.unlink()
                code2, out2, err2 = _run_cli(milestones.main, ["confirm", "--root", str(root), "--json"])
                self.assertEqual(code2, 0, out2 + err2)
                self.assertTrue(current.is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "milestones.confirmed"]), 1)

                # Missing or tampered immutable plan snapshot fails closed on replay
                snap.write_text('{"tampered": true}\n', encoding="utf-8")
                code_bad, _o, _e = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                self.assertEqual(code_bad, 2)
                snap.unlink()
                code_miss, _o2, _e2 = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                self.assertEqual(code_miss, 2)
                self.assertFalse(snap.exists())

        # Hidden milestones confirm behind barrier -> CLI 4, zero current plan projection
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            fx = dcs.milestones_confirm_root(root)
            dcs.write_plan_placeholder(root, fx["plan"])
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)

            with _patch_clocks(read_clock):
                code, _out, err = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                self.assertEqual(code, 4, err)
                self.assertFalse((root / "docs" / "plan.milestones.json").exists(), "hidden confirm must not publish current plan")
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "milestones.confirmed"]), 1)

                # Same cutoff reentry -> deferred_hidden -> CLI 4, +0 events
                code2, _out2, err2 = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                self.assertEqual(code2, 4, err2)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "milestones.confirmed"]), 1)

                # Advance clock -> visible replay publishes current plan (+0 events)
                set_clock(T_VISIBLE)
                code3, out3, err3 = _run_cli(milestones.main, ["confirm", "--root", str(root), "--json"])
                self.assertEqual(code3, 0, out3 + err3)
                self.assertTrue((root / "docs" / "plan.milestones.json").is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "milestones.confirmed"]), 1)

    def test_6_drawing_register_hidden_recovery_and_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            path, block = _seed_drawing_root(root)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)

            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    drawing.check_file(path, root=root, register=True)
                self.assertFalse((root / "drawings" / "REGISTRY.json").exists(), "hidden drawing must not publish REGISTRY")
                self.assertFalse((root / "OWNERS.json").exists(), "hidden drawing must not publish OWNERS")
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "drawing.validated"]), 1)

                # Same cutoff reentry -> deferred_hidden -> LedgerBusy, CLI 4, +0 events
                code, _out, err = _run_cli(drawing.main, ["register", str(path), "--root", str(root)])
                self.assertEqual(code, 4, err)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "drawing.validated"]), 1)

                # Advance past barrier -> visible replay publishes REGISTRY + OWNERS (+0 events)
                set_clock(T_VISIBLE)
                findings = drawing.check_file(path, root=root, register=True)
                self.assertEqual(findings, [])
                self.assertTrue((root / "drawings" / "REGISTRY.json").is_file())
                self.assertTrue((root / "OWNERS.json").is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "drawing.validated"]), 1)

                # Crash recovery: delete REGISTRY + OWNERS -> visible replay rebuilds both (+0 events)
                (root / "drawings" / "REGISTRY.json").unlink()
                (root / "OWNERS.json").unlink()
                self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                self.assertTrue((root / "drawings" / "REGISTRY.json").is_file())
                self.assertTrue((root / "OWNERS.json").is_file())
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "drawing.validated"]), 1)

                # Missing/tampered .rev1.json snapshot fails closed
                snap = root / "drawings" / "DRW-9002.rev1.json"
                snap.write_bytes(b'{"tampered": true}\n')
                bad = drawing.check_file(path, root=root, register=True)
                self.assertTrue(any(f.get("severity") == "block" for f in bad), bad)
                snap.unlink()
                bad2 = drawing.check_file(path, root=root, register=True)
                self.assertTrue(any(f.get("severity") == "block" for f in bad2), bad2)
                self.assertFalse(snap.exists())

    def test_7_p04_hidden_prerequisites_do_not_leak_and_n01_low_level_approvals(self) -> None:
        # 7a) P-04: hidden prd.registered behind future barrier cannot satisfy arch.register
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            dcs.write_clock_sources(root)
            prd_block = prd_support.signed_sample()
            p_hash = prd_hash(prd_block)
            prd_path = _write_prd_file(root, prd_block)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)
            # Hidden PRD registration at T_BASE (behind T_BARRIER)
            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    prd.register_file(prd_path, root=root, today=T_BASE.date())
                # Even if a stale file placed prd/REGISTRY.json, ARCH register must see visible events only!
                (root / "prd" / "REGISTRY.json").write_text(
                    json.dumps({
                        "schema": "codist/prd-registry@1",
                        "entries": [{"prd_id": "PRD-0001", "revision": 1, "prd_hash": p_hash, "digest": p_hash, "at": T_BASE.isoformat()}],
                    }),
                    encoding="utf-8",
                )
                arch_block = dcs.arch_block(prd={"id": "PRD-0001", "rev": 1, "hash": p_hash})
                arch_path = root / "arch" / "ARCH-0001.md"
                arch_path.parent.mkdir(parents=True, exist_ok=True)
                arch_path.write_text(dcs.arch_markdown(arch_block), encoding="utf-8")
                res = arch_register.register_file(arch_path, root, require_review_record=False)
                self.assertFalse(res["ok"], f"hidden PRD must not satisfy ARCH register: {res}")

        # 7b) P-08 record_grant/record_waiver via write_tx + N-01 hidden grant cannot approve ratchet.allocated
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)
            grant_payload = {
                "object": {"kind": "arch", "id": "ARCH-0001", "revision": 1},
                "authorization": CAP_AUTH,
                "reason": "hidden ratchet headroom",
                "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                "scope": {"kind": "ratchet_headroom@1", "milestone": "M10C"},
            }
            waiver_payload = {
                "object": {"kind": "drawing", "id": "DRW-0001", "revision": 1},
                "authorization": CAP_AUTH,
                "reason": "hidden placeholder waiver",
                "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
            }
            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    ledger.record_grant(grant_payload, actor=SUPERVISOR)
                # Audit-append semantics: exact duplicates and different scopes still append behind the barrier.
                grant_count = len([e for e in ledger.events() if e["type"] == "grant.recorded"])
                self.assertEqual(grant_count, 1)
                with self.assertRaises(LedgerBusy):
                    ledger.record_grant(grant_payload, actor=SUPERVISOR)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "grant.recorded"]), 2)
                # Different semantic payload on same object behind barrier -> audit append + LedgerBusy.
                with self.assertRaises(LedgerError):
                    ledger.record_grant({**grant_payload, "reason": "conflicting grant"}, actor=SUPERVISOR)
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "grant.recorded"]), 3)
                with self.assertRaises(LedgerBusy):
                    ledger.record_waiver(waiver_payload, actor=SUPERVISOR)
                hidden_grant_seq = next(e["seq"] for e in ledger.events() if e["type"] == "grant.recorded")
                sample_py = root / "src" / "codist" / "demo_ratchet.py"
                sample_py.parent.mkdir(parents=True, exist_ok=True)
                sample_py.write_text("x = 1\n", encoding="utf-8")
                ratchet_obj = {"kind": "arch", "id": "ARCH-0001", "rev": 1}
                ratchet_payload = {
                    "file": "src/codist/demo_ratchet.py",
                    "from": 1, "to": 10, "limit": 400,
                    "milestone": "M10C", "grant_seq": hidden_grant_seq,
                }
                # N-01: hidden grant exists physically, but visible prefix at T_BASE has NO grant -> ratchet.allocated MUST reject!
                with self.assertRaises(LedgerError) as caught:
                    ledger.append("ratchet.allocated", SUPERVISOR, ratchet_obj, ratchet_payload)
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self.assertIn("grant", str(caught.exception).lower())
                # Advance past barrier -> audit-append a new visible grant and ratchet.allocated is NOW approved!
                set_clock(T_VISIBLE)
                ev_g, created_g = ledger.record_grant(grant_payload, actor=SUPERVISOR)
                self.assertTrue(created_g)
                self.assertEqual(ev_g["type"], "grant.recorded")
                ev_w, created_w = ledger.record_waiver(waiver_payload, actor=SUPERVISOR)
                self.assertFalse(created_w)
                self.assertEqual(ev_w["type"], "review.waived")
                ev_r = ledger.append("ratchet.allocated", SUPERVISOR, ratchet_obj, ratchet_payload)
                self.assertEqual(ev_r["type"], "ratchet.allocated")

    def test_8_n05_exact_finding_hash_waiver_in_drawing_register(self) -> None:
        from tests import test_m10_waiver as waiver_mod

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            helper = waiver_mod.Waiver("test_waiver_bound_to_finding_hash")
            helper.root = root
            helper.moment = waiver_mod.T0
            helper.ledger = Ledger(root)
            helper.grants = grant.GrantCli(root, now=lambda: helper.moment)
            with _patch_clocks(lambda: helper.moment.astimezone(UTC)):
                reg_prd = cs.seed_project(root)
                block = cs.base_block(reg_prd, drawing_id="DRW-0094", revision=1)
                task0 = block["tasks"][0]
                step0 = copy.deepcopy(task0["steps"][0])
                step0["run"]["id"] = "C-01"
                step0["run"]["cmd"] = "{python} -m unittest tests.test_demo.Demo.test_ok"
                step1 = copy.deepcopy(step0)
                step1["n"] = 2
                step1["run"]["id"] = "C-02"
                step1["run"]["cmd"] = "{python} -m unittest tests.test_demo.Demo.test_ok2"
                task0["steps"] = [step0, step1]
                task0["expected"] = [
                    {"id": "X-01", "kind": "machine", "assert": "ok1", "run": "C-01"},
                    {"id": "X-02", "kind": "machine", "assert": "ok2", "run": "C-02"},
                ]
                task0["done_when"]["evidence"] = ["C-01", "C-02"]
                (root / "tests").mkdir(parents=True, exist_ok=True)
                (root / "tests" / "test_demo.py").write_text(
                    "import unittest\nclass Demo(unittest.TestCase):\n"
                    "    def test_ok(self): self.assertTrue(True)\n"
                    "    def test_ok2(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                for idx, ep in enumerate(block["architecture"].get("entrypoints") or ()):
                    ep["invoke"] = "{python} -m unittest tests.test_demo.Demo.test_ok"
                    ep["e2e"]["cmd"] = "{python} -m unittest tests.test_demo.Demo.test_ok"
                for idx, w in enumerate(block["architecture"].get("wiring") or ()):
                    method = "test_ok" if idx == 0 else "test_ok2"
                    w["e2e"]["cmd"] = f"{{python}} -m unittest tests.test_demo.Demo.{method}"
                    if "negative" in w:
                        w["negative"]["cmd"] = f"{{python}} -m unittest tests.test_demo.Demo.{method}"
                        w["negative"]["expect_exit"] = 0
                block = cs.resign(block)
                path = cs.write_candidate(root, block)
                art = {"kind": "drawing", "id": "DRW-0094", "rev": 1, "hash": drawing_hash(block)}
                debt_items = [
                    {
                        "drawing": "DRW-0094", "rev": 1, "task": "T01", "run": "C-01",
                        "expected": "X-01", "cmd": "{python} -m unittest tests.test_demo.Demo.test_ok",
                        "reason": "expired A", "target_milestone": "M9",
                    },
                    {
                        "drawing": "DRW-0094", "rev": 1, "task": "T01", "run": "C-02",
                        "expected": "X-02", "cmd": "{python} -m unittest tests.test_demo.Demo.test_ok2",
                        "reason": "expired B", "target_milestone": "M9",
                    },
                ]
                (root / "drawings" / "RUN-DEBT.json").write_text(
                    json.dumps({"schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-11-29", "items": debt_items}, ensure_ascii=False),
                    encoding="utf-8",
                )
                debt = run_debt.load(root)
                fhash_a = closure_model.finding_hash({
                    "level": "L0", "code": "E_RUN_DEBT_EXPIRED",
                    "subject": "DRW-0094/T01/C-01", "detail": run_debt.expired_message(debt.items[0], debt),
                })
                fhash_b = closure_model.finding_hash({
                    "level": "L0", "code": "E_RUN_DEBT_EXPIRED",
                    "subject": "DRW-0094/T01/C-02", "detail": run_debt.expired_message(debt.items[1], debt),
                })
                self.assertNotEqual(fhash_a, fhash_b)
                chain_a = helper._build_waiver_chain(block, art, fhash_a, review_id="RV-N05-A", source=path)
                waiver_a = drawing.record_evidence_waiver(root, chain_a["payload"], actor=SUPERVISOR, block=block, at=helper._tick(), source=path)

                before_count = len([e for e in helper.ledger.events() if e["type"] == "drawing.validated"])
                findings = drawing.check_file(
                    path, root=root, register=True, strict=False, now=helper._tick(),
                    waiver_seq=waiver_a["seq"], expected_finding_hash=fhash_a,
                )
                blocking = [f for f in findings if f.get("severity") == "block"]
                self.assertEqual([f["code"] for f in blocking], ["E_RUN_DEBT_EXPIRED"], findings)
                self.assertEqual(len([e for e in helper.ledger.events() if e["type"] == "drawing.validated"]), before_count)

    def test_9_in_lock_io_scan_subprocess_and_projection_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            prd_block = prd_support.signed_sample()
            prd_path = _write_prd_file(root, prd_block)

            lock_depth = {"n": 0}
            violations: list[str] = []
            real_locked = Ledger.locked
            real_replace = os.replace
            real_popen = subprocess.Popen
            real_path_open = Path.open

            @contextlib.contextmanager
            def spy_locked(self_ledger):
                with real_locked(self_ledger):
                    lock_depth["n"] += 1
                    try:
                        yield
                    finally:
                        lock_depth["n"] -= 1

            def spy_replace(src, dst):
                if lock_depth["n"] > 0:
                    name = Path(dst).name
                    if name in ("REGISTRY.json", "OWNERS.json", "plan.milestones.json") or name.endswith(".md"):
                        violations.append(f"in-lock replace: {dst}")
                return real_replace(src, dst)

            def spy_popen(*args, **kwargs):
                if lock_depth["n"] > 0:
                    violations.append(f"in-lock subprocess: {args}")
                return real_popen(*args, **kwargs)

            def spy_path_open(self_path, mode="r", *args, **kwargs):
                if lock_depth["n"] > 0:
                    norm = self_path.as_posix()
                    allowed = ("/ledger/" in norm or norm.endswith(".rev1.json") or norm.endswith(".rev1.md"))
                    if not allowed:
                        violations.append(f"in-lock open({mode}): {norm}")
                return real_path_open(self_path, mode, *args, **kwargs)

            with (
                _patch_clocks(read_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(os, "replace", side_effect=spy_replace),
                mock.patch.object(subprocess, "Popen", side_effect=spy_popen),
                mock.patch.object(Path, "open", spy_path_open),
            ):
                res = prd.register_file(prd_path, root=root, today=T_BASE.date())
                self.assertTrue(res["ok"], res)
            self.assertEqual(violations, [], f"forbidden in-lock operations: {violations}")

    def test_10_dual_candidate_competition_and_cas_across_producers(self) -> None:
        from concurrent.futures import ThreadPoolExecutor
        import threading

        # 10a) Dual-candidate same-rev competition on PRD: exactly one succeeds, loser leaves zero event & untouched snapshot
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            blk_a = prd_support.signed_sample()
            blk_b = copy.deepcopy(blk_a)
            blk_b["title"] = "竞争候选 B"
            pa = root / "prd" / "cand-a.md"
            pb = root / "prd" / "cand-b.md"
            pa.parent.mkdir(parents=True, exist_ok=True)
            pa.write_text(prd_support.sample_markdown(blk_a), encoding="utf-8", newline="\n")
            pb.write_text(prd_support.sample_markdown(blk_b), encoding="utf-8", newline="\n")
            barrier = threading.Barrier(2)
            real_write = prd_registry.write_immutable_artifact

            def race_write(*args, **kwargs):
                barrier.wait(timeout=10)
                return real_write(*args, **kwargs)

            with _patch_clocks(read_clock), mock.patch.object(prd_registry, "write_immutable_artifact", side_effect=race_write):
                with ThreadPoolExecutor(2) as pool:
                    results = list(pool.map(lambda p: prd.register_file(p, root=root, today=T_BASE.date()), (pa, pb)))
            self.assertEqual(sum(bool(r["ok"]) for r in results), 1, results)
            evs = [e for e in Ledger(root).events() if e["type"] == "prd.registered"]
            self.assertEqual(len(evs), 1)
            snap = json.loads((root / "prd" / "PRD-0001.rev1.json").read_text(encoding="utf-8"))
            self.assertEqual(snap["prd_hash"], evs[0]["payload"]["prd_hash"])

        # 10b) Dual-candidate same-rev competition on drawing: exactly one succeeds, snapshot never overwritten
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                prd_b = cs.seed_project(root)
                blk_a = cs.resign(cs.base_block(prd_b, drawing_id="DRW-9010", revision=1))
                blk_b = copy.deepcopy(blk_a)
                blk_b["title"] = "竞争图纸 B"
                blk_b = cs.resign(blk_b)
                cs.write_dry_run(root, blk_a)
                pa = root / "drawings" / "cand-a.md"
                pb = root / "drawings" / "cand-b.md"
                pa.parent.mkdir(parents=True, exist_ok=True)
                pa.write_text(f"# A\n\n```codist-drawing\n{json.dumps(blk_a, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
                pb.write_text(f"# B\n\n```codist-drawing\n{json.dumps(blk_b, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
                barrier = threading.Barrier(2)
                real_j = drawing_archive.write_immutable_drawing_json

                def race_j(*args, **kwargs):
                    barrier.wait(timeout=10)
                    return real_j(*args, **kwargs)

                with mock.patch.object(drawing_archive, "write_immutable_drawing_json", side_effect=race_j):
                    with ThreadPoolExecutor(2) as pool:
                        res_list = list(pool.map(lambda p: drawing.check_file(p, root=root, register=True), (pa, pb)))
                wins = [r for r in res_list if not any(f.get("severity") == "block" for f in r)]
                self.assertEqual(len(wins), 1, res_list)
                evs = [e for e in Ledger(root).events() if e["type"] == "drawing.validated" and e["payload"]["drawing_id"] == "DRW-9010"]
                self.assertEqual(len(evs), 1)
                snap_bytes = (root / "drawings" / "DRW-9010.rev1.json").read_bytes()
                self.assertEqual(sha256_hex(snap_bytes), evs[0]["payload"]["json_hash"])

        # 10c) CAS head-advance refusal across all 5 central entrypoints
        def advance_head(target_root: Path, _note_id: str) -> None:
            _append_barrier(Ledger(target_root), T_BASE)

        # PRD register CAS
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            path = _write_prd_file(root, prd_support.signed_sample())
            real_begin = registration_transaction.begin
            bumped = {"done": False}
            def bump_begin(*a, **kw):
                if not bumped["done"]:
                    bumped["done"] = True
                    advance_head(root, "cas-prd")
                return real_begin(*a, **kw)
            with _patch_clocks(read_clock), mock.patch.object(registration_transaction, "begin", side_effect=bump_begin):
                res = prd.register_file(path, root=root, today=T_BASE.date())
            self.assertFalse(res["ok"])
            self.assertIn("E_HEAD_MISMATCH", [f["code"] for f in res["findings"]])
            self.assertEqual([e for e in Ledger(root).events() if e["type"] == "prd.registered"], [])

        # PRD resign CAS
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            blk_r = prd_support.signed_sample()
            blk_r["requirements"][0]["statement"] = "修改后需求需要重签 CAS。"
            path = _write_prd_file(root, blk_r)
            with _patch_clocks(read_clock):
                real_wtx = Ledger.write_tx
                bumped = {"done": False}
                def bump_wtx(inst, *a, **kw):
                    if not bumped["done"] and a and a[0] == "prd.resign":
                        bumped["done"] = True
                        advance_head(root, "cas-resign")
                    return real_wtx(inst, *a, **kw)
                with mock.patch.object(Ledger, "write_tx", bump_wtx), self.assertRaises(LedgerError) as caught_r:
                    prd.confirm(path, by="agent", resign=True, root=root)
            self.assertEqual(caught_r.exception.code, "E_HEAD_MISMATCH")
            self.assertEqual([e for e in Ledger(root).events() if e["type"] == "prd.resigned"], [])

        # Milestones confirm CAS
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                fx = dcs.milestones_confirm_root(root)
                dcs.write_plan_placeholder(root, fx["plan"])
                real_begin = registration_transaction.begin
                bumped = {"done": False}
                def bump_ms(*a, **kw):
                    if not bumped["done"]:
                        bumped["done"] = True
                        advance_head(root, "cas-ms")
                    return real_begin(*a, **kw)
                with mock.patch.object(registration_transaction, "begin", side_effect=bump_ms):
                    code, _o, err = _run_cli(milestones.main, ["confirm", "--root", str(root)])
            self.assertEqual(code, 2, err)
            self.assertIn("E_HEAD_MISMATCH", err)
            self.assertEqual([e for e in Ledger(root).events() if e["type"] == "milestones.confirmed"], [])

        # Drawing register CAS
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                path, _ = _seed_drawing_root(root, drawing_id="DRW-9011")
                real_begin = registration_transaction.begin
                bumped = {"done": False}
                def bump_drw(*a, **kw):
                    if not bumped["done"]:
                        bumped["done"] = True
                        advance_head(root, "cas-drw")
                    return real_begin(*a, **kw)
                with mock.patch.object(registration_transaction, "begin", side_effect=bump_drw):
                    findings = drawing.check_file(path, root=root, register=True)
            self.assertIn("E_HEAD_MISMATCH", [f["code"] for f in findings])
            self.assertEqual([e for e in Ledger(root).events() if e["type"] == "drawing.validated" and e["payload"]["drawing_id"] == "DRW-9011"], [])

    def test_11_p04_hidden_policy_provisional_and_foundation_boundary(self) -> None:
        # 11a) N-01: hidden arch.registered behind future barrier cannot approve arch.module.provisional
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, set_clock = _step_clock(T_BASE)
            path, _blk, _txt = _seed_arch_root(root)
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)
            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    arch_register.register_file(path, root, require_review_record=False)
                # Hidden arch.registered exists physically, but visible prefix at T_BASE has NO arch.registered
                with self.assertRaises(LedgerError) as caught:
                    ledger.append(
                        "arch.module.provisional",
                        SUPERVISOR,
                        {"kind": "arch", "id": "ARCH-0001", "rev": 1},
                        {"module": "provisional_demo", "layer": "domain", "reason": "n01 test"},
                    )
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

        # 11b) Pre-foundation explicit_at accepted vs post-foundation explicit_at rejected with zero append
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            read_clock, _ = _step_clock(T_VISIBLE)
            ledger = Ledger(root, clock_source=read_clock)
            grant_p = {
                "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                "authorization": CAP_AUTH,
                "reason": "pre-foundation explicit at",
                "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
            }
            ev, created = ledger.record_grant(grant_p, actor=SUPERVISOR, at=T_BASE.isoformat())
            self.assertTrue(created)
            self.assertEqual(ev["at"], T_BASE.isoformat())
            # Activate DRW-0064 foundation
            _activate_foundation(ledger, at=T_VISIBLE)
            before_bytes = ledger.path.read_bytes()
            with self.assertRaises(LedgerError) as caught:
                ledger.record_waiver(
                    {
                        "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                        "authorization": CAP_AUTH,
                        "reason": "post-foundation explicit at forbidden",
                        "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                    },
                    actor=SUPERVISOR,
                    at=T_VISIBLE.isoformat(),
                )
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(ledger.path.read_bytes(), before_bytes)

    def test_12_ast_registry_equals_write_edges_equals_triggered_set_and_all_in_lock_guards(self) -> None:
        from tests.test_ledger_write_tx import scan_migrated_production_bypasses

        repo_root = Path(__file__).resolve().parents[1]
        sources = {
            p.relative_to(repo_root).as_posix(): p.read_text(encoding="utf-8-sig")
            for base in ("src/codist", "scripts")
            for p in sorted((repo_root / base).rglob("*.py"))
        }
        self.assertEqual(scan_migrated_production_bypasses(sources), [])

        # Collect every registered entrypoint actually triggered through real production paths
        triggered: set[str] = set()
        real_write_tx = Ledger.write_tx

        def spy_write_tx(self_ledger, entrypoint_id=None, *args, **kwargs):
            cm = real_write_tx(self_ledger, entrypoint_id, *args, **kwargs)
            if entrypoint_id:
                triggered.add(entrypoint_id)
            return cm

        # Also guard in-lock IO / tree-scan / subprocess / projection across all 5 registration producers
        lock_depth = {"n": 0}
        io_violations: list[str] = []
        real_locked = Ledger.locked
        real_replace = os.replace
        real_popen = subprocess.Popen
        real_walk = os.walk

        @contextlib.contextmanager
        def spy_locked(self_ledger):
            with real_locked(self_ledger):
                lock_depth["n"] += 1
                try:
                    yield
                finally:
                    lock_depth["n"] -= 1

        def spy_replace(src, dst):
            if lock_depth["n"] > 0 and Path(dst).name in ("REGISTRY.json", "OWNERS.json", "plan.milestones.json"):
                io_violations.append(f"in-lock projection replace: {dst}")
            return real_replace(src, dst)

        def spy_popen(*args, **kwargs):
            if lock_depth["n"] > 0:
                io_violations.append(f"in-lock subprocess: {args}")
            return real_popen(*args, **kwargs)

        def spy_walk(*args, **kwargs):
            if lock_depth["n"] > 0:
                io_violations.append(f"in-lock os.walk: {args}")
            return real_walk(*args, **kwargs)

        with (
            mock.patch.object(Ledger, "write_tx", spy_write_tx),
            mock.patch.object(Ledger, "locked", spy_locked),
            mock.patch.object(os, "replace", side_effect=spy_replace),
            mock.patch.object(subprocess, "Popen", side_effect=spy_popen),
            mock.patch.object(os, "walk", side_effect=spy_walk),
        ):
            # 1) prd.register + prd.resign
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                read_clock, set_clock = _step_clock(T_BASE)
                blk_t = prd_support.signed_sample()
                path = _write_prd_file(root, blk_t)
                with _patch_clocks(read_clock):
                    self.assertTrue(prd.register_file(path, root=root, today=T_BASE.date())["ok"])
                    blk_t["requirements"][0]["statement"] = "触发 prd.resign。"
                    _write_prd_file(root, blk_t)
                    set_clock(T_BASE + timedelta(minutes=1))
                    self.assertTrue(prd.confirm(path, by="agent", resign=True, root=root)["digest"])

            # 2) arch.register
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                read_clock, _ = _step_clock(T_BASE)
                path, _, _ = _seed_arch_root(root)
                with _patch_clocks(read_clock):
                    self.assertTrue(arch_register.register_file(path, root, require_review_record=False)["ok"])

            # 3) milestones.confirm
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    fx = dcs.milestones_confirm_root(root)
                    dcs.write_plan_placeholder(root, fx["plan"])
                    code, _o, err = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                    self.assertEqual(code, 0, err)

            # 4) drawing.register + drawing.activate
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    path, _ = _seed_drawing_root(root, drawing_id="DRW-9012")
                    self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                    with self.assertRaises(activation.ActivationError):
                        activation.activate(root, "DRW-9013", 1, actor=SUPERVISOR, at=T_BASE.isoformat())

            # 5) ledger.record_grant + ledger.record_waiver + grant.revoke + evidence.waived entrypoint
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                read_clock, _ = _step_clock(T_BASE)
                ledger = Ledger(root, clock_source=read_clock)
                with _patch_clocks(read_clock):
                    ev_g, _ = ledger.record_grant(
                        {
                            "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                            "authorization": CAP_AUTH,
                            "reason": "trigger grant",
                            "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                        },
                        actor=SUPERVISOR,
                    )
                    ledger.record_waiver(
                        {
                            "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                            "authorization": CAP_AUTH,
                            "reason": "trigger waiver",
                            "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                        },
                        actor=SUPERVISOR,
                    )
                    grant.GrantCli(root, now=read_clock).revoke(
                        actor=SUPERVISOR,
                        capability_ref="operator@2026-12-10T02:34:56+08:00:revoke-trigger",
                        grant_id=str(ev_g["seq"]),
                        reason="trigger revoke",
                    )
                    with self.assertRaises(CapabilityError):
                        drawing.record_evidence_waiver(root, {}, actor={"role": "worker", "id": "trigger"}, at=T_BASE.isoformat())

        self.assertEqual(triggered, set(ledger_write_tx.ENTRYPOINT_REGISTRY))
        self.assertEqual(io_violations, [], f"in-lock violations: {io_violations}")


class Batch2Repair1Test(unittest.TestCase):
    """Red-first verification suite for Batch 2 Repair 1 findings R-01 through R-12."""

    def test_r01_doc_review_policy_cutover_invalidates_phase_a_approval(self) -> None:
        from codist import review_inputs, review_placeholder

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path, block, _text = _seed_arch_root(root)
            raw = path.read_bytes()
            digest = arch_schema.content_digest(block)
            review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                "arch", "ARCH-0001", 1, digest,
                reason="r01 fixture", target_milestone="M1", created_by="supervisor", at=T_BASE.isoformat(),
            ))
            ledger = Ledger(root, clock_source=lambda: T_BASE)
            pref_vis, _head, _now = registration_transaction.preflight_visible(ledger, at=T_BASE)
            prepared = registration_transaction.prepare_receipt(
                root, kind="arch", artifact_id="ARCH-0001", revision=1, digest=digest,
                path=path, snapshot=raw, pins=[{"kind": "prd", **block["prd"]}],
                scope={"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
                arch_fixture=False, events=pref_vis, at=T_BASE.isoformat(),
            )
            self.assertEqual(prepared.findings, [])
            self.assertTrue(prepared.gate_checked)
            self.assertFalse(prepared.effective_at_prep)

            # Policy cutover becomes effective at T_BASE + 10m (same physical chain with future override)
            cutover_at = T_BASE + timedelta(minutes=10)
            ledger.append(
                "operator.override", SUPERVISOR, {"kind": "review", "id": "document-review"},
                {"scope": {"kind": review_inputs.DOC_POLICY_SCOPE}, "reason": "r01 cutover", "capability_ref": CAP_AUTH},
                at=cutover_at.isoformat(),
            )
            # Same-policy before cutover MUST still approve cleanly
            with _patch_clocks(lambda: T_BASE + timedelta(minutes=1)):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: T_BASE + timedelta(minutes=1))) as tx:
                    self.assertEqual(tx.approve_prepared_receipt(prepared), [])
                    self.assertIsNotNone(tx._approved)
            # After cutover -> MUST reject with E_REVIEW_RECORD_STALE and _approved is None
            after_cutover = cutover_at + timedelta(minutes=5)
            with _patch_clocks(lambda: after_cutover):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: after_cutover)) as tx:
                    findings = tx.approve_prepared_receipt(prepared)
                    self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in findings], findings)
                    self.assertIsNone(tx._approved)
            self.assertEqual([e for e in Ledger(root).events() if e["type"] == "arch.registered"], [])
            self.assertFalse((root / "arch" / "REGISTRY.json").exists())

            # Host-policy drift between Phase A and Phase B (after cutover) must also invalidate approval
            art_bind = {"kind": "arch", "id": "ARCH-0001", "rev": 1, "sha256": sha256_hex(raw)}
            ledger.append(
                "operator.override", SUPERVISOR, {"kind": "review", "id": "doc-review-host"},
                {"scope": {"kind": review_inputs.DOC_HOST_SCOPE, "artifact": art_bind, "provider": "openai", "model": "gpt-5.4"},
                 "reason": "r01 host bind 1", "capability_ref": CAP_AUTH},
                at=(after_cutover + timedelta(minutes=1)).isoformat(),
            )
            t_post1 = after_cutover + timedelta(minutes=2)
            vis_post1, _, _ = registration_transaction.preflight_visible(ledger, at=t_post1)
            from codist import review_record_gate
            _, _, _, fp1 = registration_transaction._policy_fp(
                vis_post1, "arch", "ARCH-0001", 1, sha256_hex(raw), "c" * 64, t_post1.isoformat(), block, True, False,
            )
            pol1 = review_record_gate.policy_snapshot(vis_post1, "arch", "ARCH-0001", 1, sha256_hex(raw), "c" * 64, t_post1.isoformat())
            proof1 = ledger_time_view.freeze_value({
                "mode": "review@2", "snap_sha": sha256_hex(raw), "digest": digest,
                "report_sha256": "b" * 64, "report_bytes_len": 128,
                "doc_receipt": {"sha256": "d" * 64, "bytes_len": 64, "exec_sha256": "c" * 64, "exec_bytes_len": 32},
                "policy": pol1, "waived_blocking": [],
            })
            synth_post = registration_transaction.PreparedReceipt(
                "arch", "ARCH-0001", 1, digest, block, True, False, True, False, None, [], True,
                (sha256_hex(raw), "c" * 64, "review@2", fp1, review_record_gate.proof_fp(proof1)), proof1,
            )
            with _patch_clocks(lambda: t_post1):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: t_post1)) as tx:
                    self.assertEqual(tx.approve_prepared_receipt(synth_post), [])
                    self.assertIsNotNone(tx._approved)
            # Second distinct host binding changes resolved author -> Phase B MUST invalidate approval
            ledger.append(
                "operator.override", SUPERVISOR, {"kind": "review", "id": "doc-review-host"},
                {"scope": {"kind": review_inputs.DOC_HOST_SCOPE, "artifact": art_bind, "provider": "anthropic", "model": "claude-opus-4"},
                 "reason": "r01 host bind 2", "capability_ref": CAP_AUTH},
                at=(t_post1 + timedelta(minutes=1)).isoformat(),
            )
            t_post2 = t_post1 + timedelta(minutes=2)
            with _patch_clocks(lambda: t_post2):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: t_post2)) as tx:
                    host_findings = tx.approve_prepared_receipt(synth_post)
                    self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in host_findings], host_findings)
                    self.assertIsNone(tx._approved)

    def test_r02_no_in_lock_candidate_io_snapshot_write_or_full_parse(self) -> None:
        from codist import review_placeholder, supervisor

        # 2a) Supervisor ARCH sign must not read candidate ARCH-0001.md while holding Ledger.locked
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            path, block, _text = _seed_arch_root(root)
            block.pop("confirmation", None)
            path.write_text(dcs.arch_markdown(block), encoding="utf-8", newline="\n")
            digest = arch_schema.content_digest(block)
            review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                "arch", "ARCH-0001", 1, digest,
                reason="r02 sup arch", target_milestone="M1", created_by="supervisor", at=T_BASE.isoformat(),
            ))
            ledger = Ledger(root, clock_source=read_clock)
            pin = block["prd"]
            fixture_append(
                ledger, "prd.registered", {"role": "validator", "id": "codist.prd"},
                {"kind": "prd", "id": pin["id"], "rev": pin["rev"]},
                {
                    "prd_id": pin["id"], "revision": pin["rev"], "prd_hash": pin["hash"], "digest": pin["hash"],
                    "title": "fixture", "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": T_BASE.isoformat(),
                },
                at=T_BASE.isoformat(),
            )
            with _patch_clocks(read_clock):
                ledger.record_grant(
                    {
                        "object": {"kind": "arch", "id": "ARCH-0001", "revision": 1},
                        "authorization": f"operator@{T_BASE.isoformat()}:design confirmation",
                        "reason": "r02 sup arch grant",
                        "expires_at": (T_BASE + timedelta(hours=2)).isoformat(),
                    },
                    actor=SUPERVISOR,
                )
            depth = {"n": 0}
            in_lock_reads: list[str] = []
            real_locked = Ledger.locked
            real_read_bytes = Path.read_bytes

            @contextlib.contextmanager
            def spy_locked(self_ledger):
                with real_locked(self_ledger):
                    depth["n"] += 1
                    try:
                        yield
                    finally:
                        depth["n"] -= 1

            def spy_read_bytes(self_path):
                if depth["n"] > 0 and self_path.name == "ARCH-0001.md":
                    in_lock_reads.append(self_path.name)
                return real_read_bytes(self_path)

            runtime = supervisor._QueueRuntime(root)
            with (
                _patch_clocks(read_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(Path, "read_bytes", spy_read_bytes),
            ):
                outcome = runtime.design_confirmation(T_BASE)
            self.assertEqual((outcome or {}).get("from_stage"), "arch", outcome)
            self.assertEqual((outcome or {}).get("stage"), "milestones", outcome)
            self.assertEqual(in_lock_reads, [], f"candidate read under ledger lock: {in_lock_reads}")
            self.assertEqual(len([e for e in Ledger(root).events() if e["type"] == "arch.registered"]), 1)

            # 2d) ARCH visible replay must NOT call arch_snapshot.verify_payload inside Ledger.locked
            in_lock_arch_parse: list[str] = []
            real_verify_payload = arch_snapshot.verify_payload

            def spy_verify_payload(*args, **kwargs):
                if depth["n"] > 0:
                    in_lock_arch_parse.append("arch_snapshot.verify_payload")
                return real_verify_payload(*args, **kwargs)

            signed_text = (root / "arch" / "ARCH-0001.rev1.md").read_text(encoding="utf-8")
            path.write_text(signed_text, encoding="utf-8", newline="\n")
            with (
                _patch_clocks(read_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(arch_snapshot, "verify_payload", side_effect=spy_verify_payload),
            ):
                rep_arch = arch_register.register_file(path, root, require_review_record=False)
            self.assertTrue(rep_arch["ok"] and rep_arch["already"], rep_arch)
            self.assertEqual(in_lock_arch_parse, [], f"ARCH replay parsed inside lock: {in_lock_arch_parse}")

        # 2b) PRD and milestones visible replays must not call full snapshot parsers inside Ledger.locked
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            blk = prd_support.signed_sample()
            path = _write_prd_file(root, blk)
            with _patch_clocks(read_clock):
                self.assertTrue(prd.register_file(path, root=root, today=T_BASE.date())["ok"])
            depth = {"n": 0}
            in_lock_parses: list[str] = []
            real_locked = Ledger.locked
            real_verify_prd = prd_registry.verify_snapshot_artifact

            @contextlib.contextmanager
            def spy_locked(self_ledger):
                with real_locked(self_ledger):
                    depth["n"] += 1
                    try:
                        yield
                    finally:
                        depth["n"] -= 1

            def spy_verify_prd(*args, **kwargs):
                if depth["n"] > 0:
                    in_lock_parses.append("prd.verify_snapshot_artifact")
                return real_verify_prd(*args, **kwargs)

            with (
                _patch_clocks(read_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(prd_registry, "verify_snapshot_artifact", side_effect=spy_verify_prd),
            ):
                rep = prd.register_file(path, root=root, today=T_BASE.date())
            self.assertTrue(rep["ok"] and rep["already"], rep)
            self.assertEqual(in_lock_parses, [], f"full parse in lock: {in_lock_parses}")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                fx = dcs.milestones_confirm_root(root)
                dcs.write_plan_placeholder(root, fx["plan"])
                code, _o, err = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                self.assertEqual(code, 0, err)
            depth = {"n": 0}
            in_lock_ms: list[str] = []
            real_locked = Ledger.locked
            real_verify_ms = plan_inputs.verify_plan_snapshot

            @contextlib.contextmanager
            def spy_locked(self_ledger):
                with real_locked(self_ledger):
                    depth["n"] += 1
                    try:
                        yield
                    finally:
                        depth["n"] -= 1

            def spy_verify_ms(*args, **kwargs):
                if depth["n"] > 0:
                    in_lock_ms.append("plan_inputs.verify_plan_snapshot")
                return real_verify_ms(*args, **kwargs)

            with (
                _patch_clocks(read_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(plan_inputs, "verify_plan_snapshot", side_effect=spy_verify_ms),
            ):
                code2, _o2, err2 = _run_cli(milestones.main, ["confirm", "--root", str(root)])
            self.assertEqual(code2, 0, err2)
            self.assertEqual(in_lock_ms, [], f"full parse in lock: {in_lock_ms}")

        # 2c) amend --apply writes rev2 JSON + archive snapshots OUTSIDE Ledger.locked and replay restores projections with +0 events
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, set_clock = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                prd_b = cs.seed_project(root)
                rev1 = cs.base_block(prd_b, drawing_id="DRW-9022", revision=1)
                c1 = rev1["tasks"][0]["declarations"]["created"][0]
                p1 = c1["path"] if isinstance(c1, dict) else c1
                rev1["tasks"][0]["declarations"]["owners"] = [{"path": p1, "owner": "DRW-9022/T01", "reason": "r02 apply"}]
                rev1 = cs.resign(rev1)
                p_rev1 = cs.write_candidate(root, rev1)
                self.assertEqual(drawing.check_file(p_rev1, root=root, register=True), [])
                ledger = Ledger(root, clock_source=read_clock)
                ledger.append("drawing.activated", SUPERVISOR, {"kind": "drawing", "id": "DRW-9022"}, {"drawing": {"id": "DRW-9022", "rev": 1}})
                ledger.append("task.activated", SUPERVISOR, {"kind": "task", "id": "DRW-9022/T01", "rev": 1}, {"drawing_id": "DRW-9022", "task_id": "T01"})
                grant_ref = f"operator@{T_BASE.isoformat()}:repair-apply"
                ledger.record_grant(
                    {
                        "object": {"kind": "drawing", "id": "DRW-9022", "revision": 2},
                        "authorization": grant_ref, "reason": "repair_amend: r02 apply grant",
                        "expires_at": (T_BASE + timedelta(hours=2)).isoformat(),
                        "scope": {"kind": "repair_amend@1", "drawing_id": "DRW-9022", "revision": 2},
                    },
                    actor=SUPERVISOR,
                )
                rev2 = cs.resign(cs.repair_candidate(rev1))
                cand = root / "drawings" / "DRW-9022.rev2.cand.md"
                cand.write_text(f"# rev2\n\n```codist-drawing\n{json.dumps(rev2, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8", newline="\n")
                set_clock(T_BASE + timedelta(minutes=1))
                depth = {"n": 0}
                snap_writes: list[tuple[str, bool]] = []
                real_locked = Ledger.locked
                real_wj = drawing_archive.write_immutable_drawing_json
                real_wa = drawing_archive.write_immutable_archive

                @contextlib.contextmanager
                def spy_locked(self_ledger):
                    with real_locked(self_ledger):
                        depth["n"] += 1
                        try:
                            yield
                        finally:
                            depth["n"] -= 1

                def spy_wj(*a, **kw):
                    snap_writes.append(("json", depth["n"] > 0))
                    return real_wj(*a, **kw)

                def spy_wa(*a, **kw):
                    snap_writes.append(("archive", depth["n"] > 0))
                    return real_wa(*a, **kw)

                req = drawing_rituals.ApplyRequest(grant_ref, "T01")
                with (
                    mock.patch.object(Ledger, "locked", spy_locked),
                    mock.patch.object(drawing_archive, "write_immutable_drawing_json", side_effect=spy_wj),
                    mock.patch.object(drawing_archive, "write_immutable_archive", side_effect=spy_wa),
                ):
                    apply_findings = drawing.amend_file(cand, reason="repair", of=1, root=root, apply=req)
                self.assertEqual([f for f in apply_findings if f.get("severity") == "block"], [], apply_findings)
                self.assertEqual(snap_writes, [("json", False), ("archive", False)])
                ev_count = len(Ledger(root).verified_events())
                owners_before = (root / "OWNERS.json").read_bytes()
                reg_before = (root / "drawings" / "REGISTRY.json").read_bytes()
                (root / "OWNERS.json").unlink()
                (root / "drawings" / "REGISTRY.json").unlink()
                replay_findings = drawing.amend_file(cand, reason="repair", of=1, root=root, apply=req)
                self.assertEqual([f for f in replay_findings if f.get("severity") == "block"], [], replay_findings)
                self.assertEqual(len(Ledger(root).verified_events()), ev_count)
                self.assertEqual((root / "OWNERS.json").read_bytes(), owners_before)
                self.assertEqual((root / "drawings" / "REGISTRY.json").read_bytes(), reg_before)

    def test_r03_phase_c_stale_prefix_cannot_regress_projections(self) -> None:
        # 3a) Milestones plan publisher must re-read current visible prefix and not regress rev2 -> rev1
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            events = []
            for rev, at in ((1, "2026-12-09T10:00:00+00:00"), (2, "2026-12-09T10:01:00+00:00")):
                plan = {
                    "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
                    "milestones": [{"id": f"M{rev}", "requirements": [f"REQ-{rev:03d}"]}],
                    "requirement_milestone": {f"REQ-{rev:03d}": f"M{rev}"},
                }
                plan_inputs.write_plan_snapshot(root, rev, plan)
                payload = {
                    "prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1,
                    "requirement_count": 1, "plan_digest": sha256_hex(canonical_bytes(plan)),
                }
                events.append(fixture_append(
                    ledger, "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
                    {"kind": "milestone", "id": "PLAN", "rev": rev}, payload, at=at,
                ))
            with _patch_clocks(lambda: T_VISIBLE):
                plan_inputs.publish_plan_from_events(root, events, target_rev=2)
                before = (root / "docs/plan.milestones.json").read_bytes()
                plan_inputs.publish_plan_from_events(root, events[:1], target_rev=1)
                after = (root / "docs/plan.milestones.json").read_bytes()
            self.assertEqual(before, after, "stale rev1 prefix regressed current plan")

        # 3b) PRD registry publisher must not regress rev2 -> rev1 when called with stale prefix
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, set_clock = _step_clock(T_BASE)
            blk1 = prd_support.signed_sample()
            p1 = _write_prd_file(root, blk1)
            with _patch_clocks(read_clock):
                r1 = prd.register_file(p1, root=root, today=T_BASE.date())
                self.assertTrue(r1["ok"], r1)
                stale_evs = Ledger(root).verified_events()
                blk2 = copy.deepcopy(blk1)
                blk2["revision"] = 2
                blk2["title"] = "第二版"
                p2 = _write_prd_file(root, blk2)
                set_clock(T_BASE + timedelta(minutes=1))
                r2 = prd.register_file(p2, root=root, today=T_BASE.date())
                self.assertTrue(r2["ok"], r2)
                reg_before = (root / "prd/REGISTRY.json").read_bytes()
                prd_registry.rebuild_registry_from_events(root, stale_evs, target_id="PRD-0001", target_rev=1)
                reg_after = (root / "prd/REGISTRY.json").read_bytes()
            self.assertEqual(reg_before, reg_after, "stale prefix regressed prd/REGISTRY.json")

        # 3c) ARCH registry publisher must not regress rev2 -> rev1
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, set_clock = _step_clock(T_BASE)
            path, blk1, _ = _seed_arch_root(root)
            with _patch_clocks(read_clock):
                self.assertTrue(arch_register.register_file(path, root, require_review_record=False)["ok"])
                stale_evs = Ledger(root).verified_events()
                blk2 = copy.deepcopy(blk1)
                blk2["revision"] = 2
                path.write_text(dcs.arch_markdown(blk2), encoding="utf-8", newline="\n")
                set_clock(T_BASE + timedelta(minutes=1))
                self.assertTrue(arch_register.register_file(path, root, require_review_record=False)["ok"])
                reg_before = (root / "arch/REGISTRY.json").read_bytes()
                arch_snapshot.publish_registry_from_events(root, stale_evs)
                reg_after = (root / "arch/REGISTRY.json").read_bytes()
            self.assertEqual(reg_before, reg_after, "stale prefix regressed arch/REGISTRY.json")

    def test_r04_drawing_projection_fail_closed_and_deterministic_owners(self) -> None:
        from codist import ownership

        # 4a) Missing non-target historical drawing snapshot must fail closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "drawings").mkdir()
            phash = "a" * 64
            events = []
            for seq, did in enumerate(("DRW-9001", "DRW-9002"), start=1):
                dhash = sha256_hex(did.encode("ascii"))
                raw = canonical_bytes({
                    "schema": "codist/drawing-json@1", "drawing_id": did, "revision": 1,
                    "drawing_hash": dhash, "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
                    "architecture": {}, "tasks": [], "forbidden": [],
                    "validator": {"name": "codist.drawing", "version": 1}, "verdict": "pass",
                }) + b"\n"
                (root / "drawings" / f"{did}.rev1.json").write_bytes(raw)
                events.append({
                    "seq": seq, "at": f"2026-12-10T10:00:0{seq}+00:00", "type": "drawing.validated",
                    "actor": {"role": "validator", "id": "codist.drawing"},
                    "object": {"kind": "drawing", "id": did, "rev": 1}, "cause_seq": None,
                    "payload": {"drawing_id": did, "revision": 1, "drawing_hash": dhash,
                                "json_hash": sha256_hex(raw), "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
                                "task_ids": []},
                })
            (root / "drawings" / "DRW-9001.rev1.json").unlink()
            with self.assertRaises(LedgerError):
                drawing_archive.publish_drawing_projections(root, events, target_id="DRW-9002", target_rev=1)
            self.assertFalse((root / "drawings" / "REGISTRY.json").exists())

        # 4b) Deterministic OWNERS rebuild preserves historical-only owner entries even after deleting OWNERS.json
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, set_clock = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                prd_b = cs.seed_project(root)
                rev1 = cs.base_block(prd_b, drawing_id="DRW-9040", revision=1)
                c1 = rev1["tasks"][0]["declarations"]["created"][0]
                p1_str = c1["path"] if isinstance(c1, dict) else c1
                rev1["tasks"][0]["declarations"]["owners"] = [
                    {"path": p1_str, "owner": "DRW-9040/T01", "reason": "rev1 unique owner"},
                ]
                rev1 = cs.resign(rev1)
                path1 = cs.write_candidate(root, rev1)
                self.assertEqual(drawing.check_file(path1, root=root, register=True), [])

                rev2 = cs.repair_candidate(rev1)
                rev2["tasks"][0]["declarations"]["owners"] = [
                    {"path": "src/codist/rev2_extra.py", "owner": "DRW-9040/T01", "reason": "rev2 owner"},
                ]
                rev2 = cs.resign(rev2)
                path2 = cs.write_candidate(root, rev2)
                set_clock(T_BASE + timedelta(minutes=1))
                self.assertEqual(drawing.amend_file(path2, reason="repair", of=1, root=root), [])

                owners_path = root / "OWNERS.json"
                before_owners = owners_path.read_bytes()
                before_map = {row["path"]: row["owner"] for row in json.loads(before_owners)["entries"]}
                self.assertIn(p1_str, before_map)
                self.assertIn("src/codist/rev2_extra.py", before_map)
                owners_path.unlink()
                # Replay rev2 must deterministically reconstruct BOTH rev1 and rev2 owner entries
                self.assertEqual(drawing.amend_file(path2, reason="repair", of=1, root=root), [])
                self.assertTrue(owners_path.is_file())
                self.assertEqual(owners_path.read_bytes(), before_owners)

    def test_r05_plain_drawing_register_binds_archive_bytes_and_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                path, blk = _seed_drawing_root(root, drawing_id="DRW-9050")
                raw = path.read_bytes()
                self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                ev = Ledger(root).find_event("drawing.validated", drawing_id="DRW-9050", revision=1)
                self.assertIsNotNone(ev)
                self.assertEqual(drawing_archive.bound_archive_sha(ev), sha256_hex(raw))
                arch_path = root / "drawings" / "archive" / "DRW-9050.rev1.md"
                # Tamper archive -> replay must fail closed
                arch_path.write_bytes(raw + b"\ntampered\n")
                with self.assertRaises(LedgerError):
                    drawing.check_file(path, root=root, register=True)
                # Delete archive and replay with exact bound bytes -> restores archive with +0 events
                arch_path.unlink()
                ev_count = len(Ledger(root).verified_events())
                self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                self.assertTrue(arch_path.is_file())
                self.assertEqual(arch_path.read_bytes(), raw)
                self.assertEqual(len(Ledger(root).verified_events()), ev_count)

    def test_r06_prd_snapshot_binds_first_signature_and_canonical_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            blk = prd_support.signed_sample()
            path = _write_prd_file(root, blk)
            with _patch_clocks(read_clock):
                res = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertTrue(res["ok"], res)
                snap_path = root / "prd" / "PRD-0001.rev1.json"
                orig_bytes = snap_path.read_bytes()
                # Tamper ONLY confirmation.at (prd_hash & digest unchanged) -> must fail closed!
                tampered = json.loads(orig_bytes.decode("utf-8"))
                tampered["machine"]["confirmation"]["at"] = "2099-01-01T00:00:00+00:00"
                snap_path.write_bytes(canonical_bytes(tampered) + b"\n")
                rep_tampered = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertFalse(rep_tampered["ok"], "tampered confirmation.at must be rejected")
                # Non-canonical JSON formatting -> must fail closed!
                snap_path.write_text(json.dumps(json.loads(orig_bytes), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                rep_noncanon = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertFalse(rep_noncanon["ok"], "non-canonical JSON bytes must be rejected")
                # Restore original snapshot -> replay with different candidate confirmation preserves first snapshot
                snap_path.write_bytes(orig_bytes)
                blk_reconfirm = copy.deepcopy(blk)
                blk_reconfirm["confirmation"]["at"] = "2026-12-10T11:11:11+00:00"
                _write_prd_file(root, blk_reconfirm)
                rep_ok = prd.register_file(path, root=root, today=T_BASE.date())
                self.assertTrue(rep_ok["ok"] and rep_ok["already"], rep_ok)
                self.assertEqual(snap_path.read_bytes(), orig_bytes)

    def test_r07_drawing_replay_compares_current_request_not_history(self) -> None:
        from codist import review_placeholder, supervisor_queue

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            with _patch_clocks(read_clock):
                prd_b = cs.seed_project(root)
                blk = cs.base_block(prd_b, drawing_id="DRW-9070", revision=1)
                blk.pop("confirmation", None)
                path = cs.write_candidate(root, blk)
                identity = {"kind": "drawing", "id": "DRW-9070", "revision": 1}
                review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                    "drawing", "DRW-9070", 1, drawing_hash(blk),
                    reason="r07 fixture", target_milestone=blk["milestone"], created_by="supervisor", at=T_BASE.isoformat(),
                ))
                grant_ev, _ = Ledger(root).record_grant(
                    {
                        "object": identity,
                        "authorization": f"operator@{T_BASE.isoformat()}:design confirmation",
                        "reason": "r07 fixture",
                        "expires_at": (T_BASE + timedelta(hours=2)).isoformat(),
                    },
                    actor=SUPERVISOR,
                )
                self.assertEqual(supervisor_queue.register_drawing_candidate(root, identity, grant_ev, T_BASE, drawing.check_file), [])
                # Replaying the signed event via plain check_file (no sign, different actor & cause_seq=None) MUST conflict
                signed_bytes = (root / "drawings" / "archive" / "DRW-9070.rev1.md").read_bytes()
                path.write_bytes(signed_bytes)
                plain_findings = drawing.check_file(path, root=root, register=True)
                self.assertTrue(any(f.get("severity") == "block" for f in plain_findings),
                                f"different request actor/cause_seq must conflict, got: {plain_findings}")

    def test_r08_arch_rev23_replay_allows_confirmation_only_change_rejects_prose_marker(self) -> None:
        from codist import arch_ratchet
        from tests.test_arch_ratchet_anchor import ArchRatchetAnchorTest, NOW

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            helper = ArchRatchetAnchorTest()
            cur_time = {"t": NOW}
            with (
                _patch_clocks(lambda: cur_time["t"]),
                mock.patch.object(arch_ratchet.clock, "utc_now", side_effect=lambda: cur_time["t"]),
            ):
                helper.prepare(root)
                _base, path, first = helper.bootstrap(root)
                self.assertTrue(first["ok"], first)
                snap_path = root / first["snapshot"]["path"]
                orig_snap = snap_path.read_bytes()
                reg_path = root / "arch" / "REGISTRY.json"
                reg_path.unlink()

                # Change ONLY confirmation.at (at later timestamp, e.g. supervisor re-sign) -> replay succeeds and preserves first snapshot
                cur_time["t"] = NOW + timedelta(minutes=15)
                text = path.read_bytes().decode("utf-8")
                blk, _ = arch_schema.parse(text)
                assert blk is not None
                blk["confirmation"] = {**blk["confirmation"], "at": cur_time["t"].isoformat()}
                match = arch_schema.BLOCK.search(text)
                assert match is not None
                new_body = json.dumps(blk, ensure_ascii=False, indent=2, sort_keys=True)
                path.write_bytes((text[:match.start(1)] + new_body + text[match.end(1):]).encode("utf-8"))
                replay = arch_register.register_file(path, root, require_review_record=False)
                self.assertTrue(replay["ok"] and replay["already"], replay)
                self.assertEqual(replay["event_seq"], first["event_seq"])
                self.assertEqual(snap_path.read_bytes(), orig_snap)
                self.assertTrue(reg_path.is_file())

                # Prose change outside machine block must STILL be refused with E_ARCH_REVISION_REWRITTEN
                path.write_bytes(orig_snap + b"\nProse drift.\n")
                refused = arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse(refused["ok"], refused)
                self.assertIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in refused["findings"]])

                # Tampering baseline marker outside machine block (valid 64-hex digest) must ALSO be refused with E_ARCH_REVISION_REWRITTEN
                orig_text = orig_snap.decode("utf-8")
                idx_sha = orig_text.index("sha256=") + len("sha256=")
                flipped = "1" if orig_text[idx_sha] == "0" else "0"
                bad_marker = (orig_text[:idx_sha] + flipped + orig_text[idx_sha + 1:]).encode("utf-8")
                path.write_bytes(bad_marker)
                refused_m = arch_register.register_file(path, root, require_review_record=False)
                self.assertFalse(refused_m["ok"], refused_m)
                self.assertIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in refused_m["findings"]])

    def test_r09_prd_resign_hidden_retry_and_serialized_body_cas(self) -> None:
        from codist import prd_registration

        # 9a) Hidden retry of prd.resign at later clock must be DEFERRED_HIDDEN (LedgerBusy), NOT conflict
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, set_clock = _step_clock(T_BASE)
            blk = prd_support.signed_sample()
            blk["requirements"][0]["statement"] = "R-09 隐藏重签新需求。"
            path = _write_prd_file(root, blk)
            orig_bytes = path.read_bytes()
            ledger = Ledger(root, clock_source=read_clock)
            _append_barrier(ledger, T_BARRIER)
            with _patch_clocks(read_clock):
                with self.assertRaises(LedgerBusy):
                    prd.confirm(path, by="agent", resign=True, root=root)
                self.assertEqual(path.read_bytes(), orig_bytes)
                evs_after_1 = [e for e in ledger.events() if e["type"] == "prd.resigned"]
                self.assertEqual(len(evs_after_1), 1)
                first_confirmed_at = evs_after_1[0]["payload"]["confirmed_at"]

                # Advance clock by 5 minutes (still < T_BARRIER) and retry same resign intent
                set_clock(T_BASE + timedelta(minutes=5))
                try:
                    prd.confirm(path, by="agent", resign=True, root=root)
                except LedgerBusy:
                    pass
                except LedgerError as exc:
                    self.fail(f"expected LedgerBusy (DEFERRED_HIDDEN) on hidden retry, got LedgerError({exc.code}): {exc.detail}")
                else:
                    self.fail("expected LedgerBusy on hidden retry")
                self.assertEqual(len([e for e in ledger.events() if e["type"] == "prd.resigned"]), 1)
                self.assertEqual(path.read_bytes(), orig_bytes)

                # Advance past barrier -> visible replay reuses first event's confirmed_at
                set_clock(T_VISIBLE)
                res = prd.confirm(path, by="agent", resign=True, root=root)
                self.assertTrue(res["ok"] and res["already"], res)
                final_blk, errs = prd.parse_document(path.read_text(encoding="utf-8"))
                self.assertEqual(errs, [])
                self.assertEqual(final_blk["confirmation"]["at"], first_confirmed_at)

        # 9b) write_confirmation must refuse concurrent body drift with E_HEAD_MISMATCH
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            blk = prd_support.signed_sample()
            blk.pop("confirmation", None)
            path = _write_prd_file(root, blk)
            real_replace_block = prd_registration._replace_machine_block

            def tamper_mid_flight(text: str, updated: dict[str, Any]) -> str:
                path.write_text(text + "\n<!-- concurrent edit -->\n", encoding="utf-8", newline="\n")
                return real_replace_block(text, updated)

            with mock.patch.object(prd_registration, "_replace_machine_block", side_effect=tamper_mid_flight):
                with self.assertRaises(LedgerError) as caught:
                    prd_registration.write_confirmation(path, by="agent", at=T_BASE.isoformat())
            self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
            self.assertIn("concurrent edit", path.read_text(encoding="utf-8"))

    def test_r10_run_debt_expiry_recomputed_at_phase_b_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pre_midnight = datetime(2026, 12, 10, 23, 59, 50, tzinfo=UTC)
            post_midnight = datetime(2026, 12, 11, 0, 0, 10, tzinfo=UTC)
            with _patch_clocks(lambda: pre_midnight):
                prd_b = cs.seed_project(root)
                blk = cs.base_block(prd_b, drawing_id="DRW-9100", revision=1)
                step0 = blk["tasks"][0]["steps"][0]
                step0["run"]["id"] = "C-01"
                step0["run"]["cmd"] = "{python} -m unittest tests.test_r10.Demo.test_ok"
                blk["tasks"][0]["expected"] = [{"id": "X-01", "kind": "machine", "assert": "ok", "run": "C-01"}]
                blk["tasks"][0]["done_when"]["evidence"] = ["C-01"]
                (root / "tests").mkdir(exist_ok=True)
                (root / "tests" / "test_r10.py").write_text(
                    "import unittest\nclass Demo(unittest.TestCase):\n"
                    "    def test_ok(self): self.assertTrue(True)\n"
                    "    def test_ok2(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                blk["tasks"][0]["declarations"]["created"].append("tests/test_r10.py")
                for ep in blk["architecture"].get("entrypoints") or ():
                    ep["invoke"] = "{python} -m unittest tests.test_r10.Demo.test_ok"
                    ep["e2e"]["cmd"] = "{python} -m unittest tests.test_r10.Demo.test_ok"
                for idx, w in enumerate(blk["architecture"].get("wiring") or ()):
                    method = "test_ok" if idx == 0 else "test_ok2"
                    w["e2e"]["cmd"] = f"{{python}} -m unittest tests.test_r10.Demo.{method}"
                    if "negative" in w:
                        w["negative"]["cmd"] = f"{{python}} -m unittest tests.test_r10.Demo.{method}"
                        w["negative"]["expect_exit"] = 0
                blk = cs.resign(blk)
                path = cs.write_candidate(root, blk)
                (root / "drawings" / "RUN-DEBT.json").write_text(json.dumps({
                    "schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-12-10",
                    "items": [{
                        "drawing": "DRW-9100", "rev": 1, "task": "T01", "run": "C-01",
                        "expected": "X-01", "cmd": "{python} -m unittest tests.test_r10.Demo.test_ok",
                        "reason": "midnight test", "target_milestone": "M9",
                    }],
                }, ensure_ascii=False), encoding="utf-8")

            locked_state = {"in_lock": False}
            real_locked = Ledger.locked

            @contextlib.contextmanager
            def spy_locked(self_ledger):
                with real_locked(self_ledger):
                    locked_state["in_lock"] = True
                    try:
                        yield
                    finally:
                        locked_state["in_lock"] = False

            def midnight_clock() -> datetime:
                return post_midnight if locked_state["in_lock"] else pre_midnight

            before_events = len(Ledger(root).verified_events())
            with _patch_clocks(midnight_clock), mock.patch.object(Ledger, "locked", spy_locked):
                findings = drawing.check_file(path, root=root, register=True, strict=False)
            self.assertIn("E_RUN_DEBT_EXPIRED", [f["code"] for f in findings if f.get("severity") == "block"], findings)
            self.assertEqual(len(Ledger(root).verified_events()), before_events)
            self.assertFalse((root / "drawings" / "REGISTRY.json").exists())

    def test_r11_real_commit_raw_edge_and_indirect_ast_bypasses(self) -> None:
        from codist import review_placeholder, supervisor
        from tests.test_ledger_write_tx import scan_migrated_production_bypasses, scan_registered_write_edges

        # 11a) Indirect bypass probes MUST be caught by AST scanner
        synthetic = {
            "src/codist/fake_bypass.py": (
                "def bad(ledger, actor, obj, payload):\n"
                "    ev = 'prd.registered'\n"
                "    ledger.append(ev, actor, obj, payload)\n"
                "    ledger.append(event_type='drawing.validated', actor=actor, obj=obj, payload=payload)\n"
                "    getattr(ledger, '_commit_raw')('prd.registered', actor, obj, payload)\n"
                "    arch_register._commit_registration(root, path, tx)\n"
            ),
        }
        hits = scan_migrated_production_bypasses(synthetic)
        self.assertGreaterEqual(len(hits), 4, f"AST scanner missed indirect bypasses: {hits}")

        # 11b) Real repo AST: zero bypasses AND static write edges == ENTRYPOINT_REGISTRY
        repo_root = Path(__file__).resolve().parents[1]
        sources = {
            p.relative_to(repo_root).as_posix(): p.read_text(encoding="utf-8-sig")
            for base in ("src/codist", "scripts")
            for p in sorted((repo_root / base).rglob("*.py"))
        }
        self.assertEqual(scan_migrated_production_bypasses(sources), [])
        self.assertEqual(scan_registered_write_edges(sources), set(ledger_write_tx.ENTRYPOINT_REGISTRY))

        # 11c) Observe real _commit_raw edges AND strict in-lock IO/walk/subprocess/projection guard
        committed_entrypoints: list[str] = []
        real_commit = Ledger._commit_raw
        real_locked = Ledger.locked
        real_path_open = Path.open
        real_read_bytes = Path.read_bytes
        real_walk = os.walk
        real_path_walk = Path.walk
        real_popen = subprocess.Popen
        real_replace = os.replace
        lock_depth = {"n": 0}
        io_violations: list[str] = []

        @contextlib.contextmanager
        def spy_locked(self_ledger):
            with real_locked(self_ledger):
                lock_depth["n"] += 1
                try:
                    yield
                finally:
                    lock_depth["n"] -= 1

        def _allowed_locked_path(path_obj: Path) -> bool:
            norm = path_obj.as_posix()
            name = path_obj.name
            return (
                "/ledger/" in norm
                or ".rev" in name and (name.endswith(".json") or name.endswith(".md"))
            )

        def spy_path_open(self_path, mode="r", *args, **kwargs):
            if lock_depth["n"] > 0 and not _allowed_locked_path(self_path):
                io_violations.append(f"in-lock Path.open({mode}): {self_path}")
            return real_path_open(self_path, mode, *args, **kwargs)

        def spy_read_bytes(self_path):
            if lock_depth["n"] > 0 and not _allowed_locked_path(self_path):
                io_violations.append(f"in-lock Path.read_bytes: {self_path}")
            return real_read_bytes(self_path)

        def spy_walk(*args, **kwargs):
            if lock_depth["n"] > 0:
                io_violations.append(f"in-lock os.walk: {args}")
            return real_walk(*args, **kwargs)

        def spy_path_walk(self_path, *args, **kwargs):
            if lock_depth["n"] > 0:
                io_violations.append(f"in-lock Path.walk: {self_path}")
            return real_path_walk(self_path, *args, **kwargs)

        def spy_popen(*args, **kwargs):
            if lock_depth["n"] > 0:
                io_violations.append(f"in-lock subprocess.Popen: {args}")
            return real_popen(*args, **kwargs)

        def spy_replace(src, dst):
            if lock_depth["n"] > 0 and Path(dst).name in ("REGISTRY.json", "OWNERS.json", "plan.milestones.json"):
                io_violations.append(f"in-lock projection replace: {dst}")
            return real_replace(src, dst)

        def spy_commit(self_ledger, *args, **kwargs):
            permit = ledger_write_tx._active_tx_permit.get()
            if permit is not None:
                committed_entrypoints.append(permit.entrypoint_id)
            return real_commit(self_ledger, *args, **kwargs)

        with (
            mock.patch.object(Ledger, "_commit_raw", spy_commit),
            mock.patch.object(Ledger, "locked", spy_locked),
            mock.patch.object(Path, "open", spy_path_open),
            mock.patch.object(Path, "read_bytes", spy_read_bytes),
            mock.patch.object(os, "walk", spy_walk),
            mock.patch.object(Path, "walk", spy_path_walk),
            mock.patch.object(subprocess, "Popen", spy_popen),
            mock.patch.object(os, "replace", side_effect=spy_replace),
        ):
            # 1) prd.register + visible replay (0 _commit_raw) + conflict (0 _commit_raw) + prd.resign
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, set_clock = _step_clock(T_BASE)
                blk = prd_support.signed_sample()
                path = _write_prd_file(root, blk)
                with _patch_clocks(read_clock):
                    self.assertTrue(prd.register_file(path, root=root, today=T_BASE.date())["ok"])
                    before_replay = len(committed_entrypoints)
                    rep = prd.register_file(path, root=root, today=T_BASE.date())
                    self.assertTrue(rep["ok"] and rep["already"])
                    self.assertEqual(len(committed_entrypoints), before_replay)
                    # Conflict: same rev different content -> 0 _commit_raw, concrete code, zero projection drift
                    reg_before = (root / prd_registry.REGISTRY_PATH).read_bytes()
                    snap_before = (root / "prd" / "PRD-0001.rev1.json").read_bytes()
                    blk_bad = copy.deepcopy(blk)
                    blk_bad["title"] = "冲突标题"
                    _write_prd_file(root, blk_bad)
                    conf = prd.register_file(path, root=root, today=T_BASE.date())
                    self.assertFalse(conf["ok"])
                    self.assertIn("E_REVISION_REWRITTEN", [f["code"] for f in conf["findings"]], conf)
                    self.assertEqual(len(committed_entrypoints), before_replay)
                    self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), reg_before)
                    self.assertEqual((root / "prd" / "PRD-0001.rev1.json").read_bytes(), snap_before)
                    # Resign
                    blk["requirements"][0]["statement"] = "触发真实 _commit_raw resign。"
                    _write_prd_file(root, blk)
                    set_clock(T_BASE + timedelta(minutes=1))
                    self.assertTrue(prd.confirm(path, by="agent", resign=True, root=root)["digest"])

            # 2) arch.register (including supervisor sign path) + visible replay (0 _commit_raw)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                path, blk_a, _ = _seed_arch_root(root)
                blk_a.pop("confirmation", None)
                path.write_text(dcs.arch_markdown(blk_a), encoding="utf-8", newline="\n")
                review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                    "arch", "ARCH-0001", 1, arch_schema.content_digest(blk_a),
                    reason="r11 sup arch", target_milestone="M1", created_by="supervisor", at=T_BASE.isoformat(),
                ))
                pin = blk_a["prd"]
                fixture_append(
                    Ledger(root), "prd.registered", {"role": "validator", "id": "codist.prd"},
                    {"kind": "prd", "id": pin["id"], "rev": pin["rev"]},
                    {
                        "prd_id": pin["id"], "revision": pin["rev"], "prd_hash": pin["hash"], "digest": pin["hash"],
                        "title": "fixture", "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": T_BASE.isoformat(),
                    },
                    at=T_BASE.isoformat(),
                )
                with _patch_clocks(read_clock):
                    Ledger(root, clock_source=read_clock).record_grant(
                        {
                            "object": {"kind": "arch", "id": "ARCH-0001", "revision": 1},
                            "authorization": f"operator@{T_BASE.isoformat()}:design confirmation",
                            "reason": "r11 sup arch", "expires_at": (T_BASE + timedelta(hours=2)).isoformat(),
                        },
                        actor=SUPERVISOR,
                    )
                    res_sup = supervisor._QueueRuntime(root).design_confirmation(T_BASE)
                    self.assertEqual((res_sup or {}).get("from_stage"), "arch", res_sup)
                    path.write_bytes((root / "arch" / "ARCH-0001.rev1.md").read_bytes())
                    before_replay = len(committed_entrypoints)
                    rep_a = arch_register.register_file(path, root, require_review_record=False)
                    self.assertTrue(rep_a["ok"] and rep_a["already"])
                    self.assertEqual(len(committed_entrypoints), before_replay)

            # 3) milestones.confirm + visible replay (0 _commit_raw)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    fx = dcs.milestones_confirm_root(root)
                    dcs.write_plan_placeholder(root, fx["plan"])
                    code, _o, err = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                    self.assertEqual(code, 0, err)
                    before_replay = len(committed_entrypoints)
                    code2, _o2, err2 = _run_cli(milestones.main, ["confirm", "--root", str(root)])
                    self.assertEqual(code2, 0, err2)
                    self.assertEqual(len(committed_entrypoints), before_replay)

            # 4) drawing.register + visible replay (0 _commit_raw) + hidden append & defer (0 _commit_raw, zero projection)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    path, _ = _seed_drawing_root(root, drawing_id="DRW-9110")
                    self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                    before_replay = len(committed_entrypoints)
                    self.assertEqual(drawing.check_file(path, root=root, register=True), [])
                    self.assertEqual(len(committed_entrypoints), before_replay)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    path_h, _ = _seed_drawing_root(root, drawing_id="DRW-9111")
                    _append_barrier(Ledger(root), T_BARRIER)
                    before_h = len(committed_entrypoints)
                    with self.assertRaises(LedgerBusy):
                        drawing.check_file(path_h, root=root, register=True)
                    self.assertEqual(len(committed_entrypoints), before_h + 1)
                    self.assertFalse((root / "drawings" / "REGISTRY.json").exists())
                    self.assertFalse((root / "OWNERS.json").exists())
                    with self.assertRaises(LedgerBusy):
                        drawing.check_file(path_h, root=root, register=True)
                    self.assertEqual(len(committed_entrypoints), before_h + 1)
                    self.assertFalse((root / "drawings" / "REGISTRY.json").exists())
                    self.assertFalse((root / "OWNERS.json").exists())

            # 5) ledger.record_grant + ledger.record_waiver + grant.revoke
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                ledger = Ledger(root, clock_source=read_clock)
                with _patch_clocks(read_clock):
                    ev_g, _ = ledger.record_grant(
                        {
                            "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                            "authorization": CAP_AUTH, "reason": "r11 grant",
                            "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                        },
                        actor=SUPERVISOR,
                    )
                    ledger.record_waiver(
                        {
                            "object": {"kind": "prd", "id": "PRD-0001", "revision": 1},
                            "authorization": CAP_AUTH, "reason": "r11 waiver",
                            "expires_at": (T_VISIBLE + timedelta(hours=2)).isoformat(),
                        },
                        actor=SUPERVISOR,
                    )
                    grant.GrantCli(root, now=read_clock).revoke(
                        actor=SUPERVISOR,
                        capability_ref="operator@2026-12-10T02:34:56+08:00:r11-revoke",
                        grant_id=str(ev_g["seq"]), reason="r11 revoke",
                    )

        registration_entrypoints = {"grant.revoke", "prd.register", "prd.resign", "arch.register", "milestones.confirm",
                                    "drawing.register", "ledger.record_grant", "ledger.record_waiver"}
        self.assertEqual(set(committed_entrypoints), registration_entrypoints)
        self.assertEqual(scan_registered_write_edges(sources), set(ledger_write_tx.ENTRYPOINT_REGISTRY))
        self.assertEqual(io_violations, [], f"forbidden in-lock operations: {io_violations}")

    def test_r12_milestones_rev43_strict_backfill_and_refusals(self) -> None:
        self.assertTrue(
            hasattr(plan_inputs, "backfill_confirmed_snapshot"),
            "plan_inputs.backfill_confirmed_snapshot must exist for strict confirmed plan snapshot backfill",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            plan = {
                "schema": "codist/plan-milestones@2",
                "prd": {"id": "PRD-0001", "rev": 54, "hash": "a" * 64},
                "arch": {"id": "ARCH-0001", "rev": 76, "hash": "b" * 64},
                "milestones": [{"id": "M1", "requirements": ["REQ-01"]}],
                "requirement_milestone": {"REQ-01": "M1"},
                "scale_hint": {"mode": "target_count", "derived_count": 1},
            }
            digest = sha256_hex(canonical_bytes(plan))
            ev = fixture_append(
                ledger, "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
                {"kind": "milestone", "id": "PLAN", "rev": 43},
                {
                    "prd_id": "PRD-0001", "prd_rev": 54,
                    "arch": {"id": "ARCH-0001", "rev": 76, "hash": "b" * 64},
                    "milestone_count": 1, "requirement_count": 1,
                    "plan_digest": digest, "scale_hint": {"mode": "target_count", "derived_count": 1},
                },
                at=T_BASE.isoformat(),
            )
            proj = root / "docs" / "plan.milestones.json"
            proj.parent.mkdir(parents=True, exist_ok=True)
            proj.write_bytes(plan_inputs.plan_bytes(plan))

            # Positive backfill
            snap_path, snap_sha, created = plan_inputs.backfill_confirmed_snapshot(
                root, event_seq=ev["seq"], revision=43, now=T_VISIBLE,
            )
            self.assertTrue(created)
            self.assertEqual(snap_path, root / "docs" / "plan.milestones.rev43.json")
            self.assertEqual(sha256_hex(snap_path.read_bytes()), snap_sha)
            # Idempotent same-bytes repeat
            _, snap_sha2, created2 = plan_inputs.backfill_confirmed_snapshot(
                root, event_seq=ev["seq"], revision=43, now=T_VISIBLE,
            )
            self.assertFalse(created2)
            self.assertEqual(snap_sha2, snap_sha)
            # Refuses existing different-bytes snapshot
            snap_path.write_bytes(b'{"tampered": true}\n')
            with self.assertRaises(drawing_archive.SnapshotConflictError) as sc:
                plan_inputs.backfill_confirmed_snapshot(root, event_seq=ev["seq"], revision=43, now=T_VISIBLE)
            self.assertEqual(sc.exception.code, "E_REVISION_REWRITTEN")
            snap_path.unlink()
            # Refuses wrong seq / wrong rev / tampered projection digest / tampered counts / tampered pin
            with self.assertRaises(LedgerError):
                plan_inputs.backfill_confirmed_snapshot(root, event_seq=9999, revision=43, now=T_VISIBLE)
            with self.assertRaises(LedgerError):
                plan_inputs.backfill_confirmed_snapshot(root, event_seq=ev["seq"], revision=42, now=T_VISIBLE)
            bad_plan = copy.deepcopy(plan)
            bad_plan["milestones"].append({"id": "M2", "requirements": []})
            proj.write_bytes(plan_inputs.plan_bytes(bad_plan))
            with self.assertRaises(LedgerError):
                plan_inputs.backfill_confirmed_snapshot(root, event_seq=ev["seq"], revision=43, now=T_VISIBLE)
            self.assertFalse(snap_path.exists())


class Batch2Repair2Test(unittest.TestCase):
    """Red-first verification suite for Batch 2 Repair 2 findings R-13 through R-24."""

    def test_r13_single_read_receipt_proof_and_waiver_expiry_rebinding(self) -> None:
        from codist import review_debt, review_placeholder, review_record_gate
        from tests.test_review_record_gate import report_of

        # 13a) Single-read receipt proof: report swapped to fail+untrusted exec after gate() cannot hijack Phase B
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            prd_b = dcs.prd_block(("REQ-01", "REQ-02"))
            prd_h = prd_hash(prd_b)
            dcs.write_prd_registry(root, revision=19, prd_hash=prd_h)
            with _patch_clocks(lambda: T_BASE):
                dcs.write_prd_history(root, revisions=(19,), requirements=("REQ-01", "REQ-02"))
            dcs.write_clock_sources(root)
            pin = {"id": "PRD-0001", "rev": 19, "hash": prd_h}
            block = dcs.arch_block(revision=1, prd=pin)
            path = root / "arch" / "ARCH-0001.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dcs.arch_markdown(block), encoding="utf-8", newline="\n")
            raw = path.read_bytes()
            digest = arch_schema.content_digest(block)
            pins = [{"kind": "prd", **pin}]
            scope = {"anchors": [], "req_refs": ["REQ-01", "REQ-02"], "ac_refs": [], "tasks": []}
            ledger = Ledger(root, clock_source=lambda: T_BASE)
            rep_a = report_of(root, kind="arch", artifact_id="ARCH-0001", revision=1, path=path, pins=pins, scope=scope)
            rep_path = review_placeholder.review_path(root, "ARCH-0001", 1)
            rep_path.parent.mkdir(parents=True, exist_ok=True)
            rep_a_bytes = (json.dumps(rep_a, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            rep_path.write_bytes(rep_a_bytes)
            rep_b = copy.deepcopy(rep_a)
            rep_b["conclusion"] = "fail"
            rep_b["input"]["doc_receipt"] = {
                "path": "reviews/fake.receipt.json", "sha256": "e" * 64, "bytes_len": 12,
                "exec_path": "reviews/fake.exec.json", "exec_sha256": "f" * 64, "exec_bytes_len": 12,
            }
            rep_b_bytes = (json.dumps(rep_b, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

            pref_vis, _head, _now = registration_transaction.preflight_visible(ledger, at=T_BASE)
            read_count = {"n": 0}
            real_read_bytes = Path.read_bytes
            real_gate = review_record_gate.gate

            def spy_read_bytes(self_path):
                if self_path.resolve() == rep_path.resolve():
                    read_count["n"] += 1
                return real_read_bytes(self_path)

            def swap_after_gate(*args, **kwargs):
                res = real_gate(*args, **kwargs)
                rep_path.write_bytes(rep_b_bytes)
                return res

            with (
                mock.patch.object(Path, "read_bytes", spy_read_bytes),
                mock.patch.object(review_record_gate, "gate", side_effect=swap_after_gate),
            ):
                prepared = registration_transaction.prepare_receipt(
                    root, kind="arch", artifact_id="ARCH-0001", revision=1, digest=digest,
                    path=path, snapshot=raw, pins=pins, scope=scope,
                    arch_fixture=False, events=pref_vis, at=T_BASE.isoformat(),
                )
            self.assertEqual(prepared.findings, [])
            self.assertEqual(read_count["n"], 1, f"report must be read exactly once, got {read_count['n']}")
            self.assertIsNotNone(getattr(prepared, "proof", None), "PreparedReceipt must bind gate-emitted proof")
            self.assertEqual(prepared.proof["report_sha256"], sha256_hex(rep_a_bytes))
            self.assertIsNone(prepared.binding[1], "report B untrusted exec_sha256 must not be bound")
            with _patch_clocks(lambda: T_BASE):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: T_BASE)) as tx:
                    self.assertEqual(tx.approve_prepared_receipt(prepared), [])
                    self.assertIsNotNone(tx._approved)
            # Forged/drifted proof fingerprint must fail closed in Phase B (never accept arbitrary non-empty pfp)
            forged = registration_transaction.PreparedReceipt(
                "arch", "ARCH-0001", 1, digest, block, False, False, True, False, None, [], True,
                (sha256_hex(raw), None, "review@2", prepared.binding[3], "a" * 64),
            )
            with _patch_clocks(lambda: T_BASE):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: T_BASE)) as tx:
                    forged_err = tx.approve_prepared_receipt(forged)
                    self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in forged_err], forged_err)
                    self.assertIsNone(tx._approved)

        # 13b) Shared P2-DEBT waived P1 expiring between Phase A and Phase B (same ledger HEAD & policy)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            prd_b = dcs.prd_block(("REQ-01", "REQ-02"))
            prd_h = prd_hash(prd_b)
            dcs.write_prd_registry(root, revision=19, prd_hash=prd_h)
            with _patch_clocks(lambda: T_BASE):
                dcs.write_prd_history(root, revisions=(19,), requirements=("REQ-01", "REQ-02"))
            dcs.write_clock_sources(root)
            pin = {"id": "PRD-0001", "rev": 19, "hash": prd_h}
            block = dcs.arch_block(revision=1, prd=pin)
            path = root / "arch" / "ARCH-0001.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(dcs.arch_markdown(block), encoding="utf-8", newline="\n")
            raw = path.read_bytes()
            digest = arch_schema.content_digest(block)
            pins = [{"kind": "prd", **pin}]
            scope = {"anchors": [], "req_refs": ["REQ-01", "REQ-02"], "ac_refs": [], "tasks": []}
            ledger = Ledger(root, clock_source=lambda: T_BASE)
            rep = report_of(root, kind="arch", artifact_id="ARCH-0001", revision=1, path=path, pins=pins, scope=scope)
            rep_path = review_placeholder.review_path(root, "ARCH-0001", 1)
            rep_path.parent.mkdir(parents=True, exist_ok=True)
            rep_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            waiver_exp = T_BASE + timedelta(minutes=5)
            p2_path = root / review_debt.P2_PATH
            p2_path.parent.mkdir(parents=True, exist_ok=True)
            p2_path.write_text(json.dumps({
                "schema": review_debt.P2_SCHEMA,
                "items": [{
                    "id": "P1-R13", "severity": "p1", "status": "waived",
                    "owner": "supervisor", "due": "2026-12-31", "artifact": "ARCH-0001",
                    "summary": "temporary waived p1",
                    "waiver": {"authorization": CAP_AUTH, "expires_at": waiver_exp.isoformat()},
                }],
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            pref_vis, _head, _now = registration_transaction.preflight_visible(ledger, at=T_BASE)
            before_evs = len(Ledger(root).verified_events())
            prepared = registration_transaction.prepare_receipt(
                root, kind="arch", artifact_id="ARCH-0001", revision=1, digest=digest,
                path=path, snapshot=raw, pins=pins, scope=scope,
                arch_fixture=False, events=pref_vis, at=T_BASE.isoformat(),
            )
            self.assertEqual(prepared.findings, [])
            # While waiver is still valid -> replay/approval succeeds without touching reviews/
            t_still_valid = T_BASE + timedelta(minutes=2)
            t_expired = T_BASE + timedelta(minutes=10)
            in_lock_review_reads: list[str] = []
            real_open = Path.open
            real_read = Path.read_bytes

            def spy_no_review_open(self_p, *a, **kw):
                if "/reviews/" in self_p.as_posix():
                    in_lock_review_reads.append(str(self_p))
                return real_open(self_p, *a, **kw)

            def spy_no_review_read(self_p):
                if "/reviews/" in self_p.as_posix():
                    in_lock_review_reads.append(str(self_p))
                return real_read(self_p)

            with _patch_clocks(lambda: t_still_valid):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: t_still_valid)) as tx:
                    with mock.patch.object(Path, "open", spy_no_review_open), mock.patch.object(Path, "read_bytes", spy_no_review_read):
                        self.assertEqual(tx.approve_prepared_receipt(prepared), [])
                        self.assertIsNotNone(tx._approved)
            # After waiver expires (same ledger HEAD & same policy) -> stale, _approved=None, zero review IO
            with _patch_clocks(lambda: t_expired):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: t_expired)) as tx:
                    with mock.patch.object(Path, "open", spy_no_review_open), mock.patch.object(Path, "read_bytes", spy_no_review_read):
                        exp_err = tx.approve_prepared_receipt(prepared)
                        self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in exp_err], exp_err)
                        self.assertIsNone(tx._approved)
            self.assertEqual(in_lock_review_reads, [], f"Phase B must not read reviews/: {in_lock_review_reads}")
            self.assertEqual(len(Ledger(root).verified_events()), before_evs)
            self.assertFalse((root / "arch" / "REGISTRY.json").exists())
            # Drifted waiver shape in bound proof must also be rejected as stale
            bad_proof_dict = ledger_time_view.thaw_value(prepared.proof)
            bad_proof_dict["waived_blocking"][0]["waiver"]["authorization"] = "not-operator"
            bad_proof = ledger_time_view.freeze_value(bad_proof_dict)
            bad_prep = registration_transaction.PreparedReceipt(
                prepared.kind, prepared.artifact_id, prepared.revision, prepared.digest, prepared.block,
                prepared.effective_at_prep, prepared.prd_required_at_prep, prepared.legacy_required, prepared.arch_fixture,
                prepared.review_policy, prepared.findings, prepared.gate_checked,
                (*prepared.binding[:4], review_record_gate.proof_fp(bad_proof)), bad_proof,
            )
            with _patch_clocks(lambda: t_still_valid):
                with registration_transaction.begin(root, Ledger(root, clock_source=lambda: t_still_valid)) as tx:
                    shape_err = tx.approve_prepared_receipt(bad_prep)
                    self.assertIn("E_REVIEW_RECORD_STALE", [f["code"] for f in shape_err], shape_err)
                    self.assertIsNone(tx._approved)

    def test_r14_amend_apply_single_bounded_in_lock_snapshot_verify(self) -> None:
        from tests.test_m10_rituals import Rituals

        case = Rituals()
        case.setUp()
        try:
            with _patch_clocks(lambda: T_BASE):
                base, candidate, path = case.candidate()
            owner = base["drawing_id"]
            stamp = T_BASE
            actor = {"role": "supervisor", "id": "codist.supervisor"}
            case.store.append("drawing.activated", actor, {"kind": "drawing", "id": owner}, {"drawing": {"id": owner, "rev": 1}}, at=stamp.isoformat())
            case.store.append("task.activated", actor, {"kind": "task", "id": f"{owner}/T01", "rev": 1}, {"task_id": "T01", "drawing_id": owner}, at=stamp.isoformat())
            auth = "operator@2026-12-10T02:34:56+08:00:r14-amend"
            with _patch_clocks(lambda: stamp):
                case.store.record_grant(
                    {"object": {"kind": "drawing", "id": owner, "revision": 1}, "reason": "repair_amend: r14",
                     "authorization": auth, "expires_at": (stamp + timedelta(hours=1)).isoformat()},
                    actor={"role": "supervisor", "id": "fixture"},
                )
            args = ("amend", str(path), "--of", "1", "--reason", "repair", "--apply", "--task-id", "T01", "--capability-ref", auth)
            snap_names = {f"{owner}.rev2.json", f"{owner}.rev2.md"}
            lock_depth = {"n": 0}
            in_bounded = {"n": 0}
            raw_in_lock_snap_reads: list[str] = []
            bounded_in_lock_calls: list[str] = []
            real_locked = Ledger.locked
            real_read = Path.read_bytes
            real_bounded = drawing_archive.verify_bounded_sha256

            @contextlib.contextmanager
            def spy_locked(self_l):
                with real_locked(self_l):
                    lock_depth["n"] += 1
                    try:
                        yield
                    finally:
                        lock_depth["n"] -= 1

            def spy_bounded(p, expected_sha, **kw):
                if lock_depth["n"] > 0 and Path(p).name in snap_names:
                    bounded_in_lock_calls.append(Path(p).name)
                in_bounded["n"] += 1
                try:
                    return real_bounded(p, expected_sha, **kw)
                finally:
                    in_bounded["n"] -= 1

            def spy_read(self_p):
                if lock_depth["n"] > 0 and self_p.name in snap_names and in_bounded["n"] == 0:
                    raw_in_lock_snap_reads.append(self_p.name)
                return real_read(self_p)

            with (
                _patch_clocks(lambda: stamp),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(drawing_archive, "verify_bounded_sha256", side_effect=spy_bounded),
                mock.patch.object(Path, "read_bytes", spy_read),
            ):
                code, out, err = case.invoke(drawing.main, *args)
            self.assertEqual(code, 0, (out, err))
            self.assertEqual(raw_in_lock_snap_reads, [], f"in-lock raw snapshot reads forbidden: {raw_in_lock_snap_reads}")
            self.assertEqual(sorted(bounded_in_lock_calls), sorted(snap_names), f"expected 1 bounded check per snapshot: {bounded_in_lock_calls}")
        finally:
            case.doCleanups()

    def test_r15_published_prefix_floor_prevents_clock_rollback_across_all_four_publishers(self) -> None:
        t1 = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)
        t2 = datetime(2026, 12, 10, 10, 5, 0, tzinfo=UTC)
        t3 = datetime(2026, 12, 10, 10, 10, 0, tzinfo=UTC)
        t_after_r2 = datetime(2026, 12, 10, 10, 6, 0, tzinfo=UTC)
        t_rollback = datetime(2026, 12, 10, 10, 2, 0, tzinfo=UTC)

        # 15a) plan publisher
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            evs = []
            def _add_plan(rev: int, ts: datetime) -> None:
                plan = {
                    "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
                    "milestones": [{"id": f"M{rev}", "requirements": [f"REQ-{rev:02d}"]}],
                    "requirement_milestone": {f"REQ-{rev:02d}": f"M{rev}"},
                }
                plan_inputs.write_plan_snapshot(root, rev, plan)
                evs.append(fixture_append(
                    ledger, "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
                    {"kind": "milestone", "id": "PLAN", "rev": rev},
                    {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1, "plan_digest": sha256_hex(canonical_bytes(plan))},
                    at=ts.isoformat(),
                ))
            for rev, ts in ((1, t1), (2, t2)):
                _add_plan(rev, ts)
            plan_inputs.publish_plan_from_events(root, evs[:2], target_rev=2, min_cutoff=t2, read_clock=lambda: t_after_r2)
            _add_plan(3, t3)
            before = (root / "docs" / "plan.milestones.json").read_bytes()
            self.assertEqual(json.loads(before)["milestones"][0]["id"], "M2")
            plan_inputs.publish_plan_from_events(root, evs[:1], target_rev=1, min_cutoff=t1, read_clock=lambda: t_rollback)
            after = (root / "docs" / "plan.milestones.json").read_bytes()
            self.assertEqual(after, before, "clock rollback must not regress published plan from rev2 to rev1 or leak rev3")

        # 15b) PRD publisher
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            evs = []
            def _add_prd(rev: int, ts: datetime) -> None:
                blk = prd_support.signed_sample()
                blk["revision"] = rev
                blk["title"] = f"PRD rev {rev}"
                dig = prd_digest(blk["requirements"], blk["acceptance"])
                blk["confirmation"]["digest"] = dig
                blk["confirmation"]["at"] = ts.isoformat()
                ph = prd_hash(blk)
                prd_registry.write_immutable_artifact(root, blk, ph, dig)
                evs.append(fixture_append(
                    ledger, "prd.registered", {"role": "validator", "id": "codist.prd"},
                    {"kind": "prd", "id": "PRD-0001", "rev": rev},
                    {"prd_id": "PRD-0001", "revision": rev, "prd_hash": ph, "digest": dig, "title": blk["title"],
                     "req_count": len(blk["requirements"]), "ac_count": len(blk["acceptance"]),
                     "confirmed_by": blk["confirmation"]["by"], "confirmed_at": ts.isoformat(),
                     "authorization": blk["confirmation"].get("authorization")},
                    at=ts.isoformat(),
                ))
            for rev, ts in ((1, t1), (2, t2)):
                _add_prd(rev, ts)
            prd_registry.rebuild_registry_from_events(root, evs[:2], target_id="PRD-0001", target_rev=2, min_cutoff=t2, read_clock=lambda: t_after_r2)
            _add_prd(3, t3)
            before = (root / prd_registry.REGISTRY_PATH).read_bytes()
            self.assertEqual([e["revision"] for e in prd_registry.load_registry(root)], [1, 2])
            prd_registry.rebuild_registry_from_events(root, evs[:1], target_id="PRD-0001", target_rev=1, min_cutoff=t1, read_clock=lambda: t_rollback)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), before, "clock rollback must not shrink PRD registry or leak rev3")

        # 15c) ARCH publisher
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            evs = []
            def _add_arch(rev: int, ts: datetime) -> None:
                blk = dcs.arch_block()
                blk["revision"] = rev
                txt = dcs.arch_markdown(blk) + f"\n<!-- rev {rev} -->\n"
                snap = arch_snapshot.write_snapshot(root, "ARCH-0001", rev, txt)
                dig = arch_schema.content_digest(blk)
                evs.append(fixture_append(
                    ledger, "arch.registered", {"role": "validator", "id": "codist.arch"},
                    {"kind": "arch", "id": "ARCH-0001", "rev": rev},
                    arch_snapshot.event_payload(blk, dig, snap),
                    at=ts.isoformat(),
                ))
            for rev, ts in ((1, t1), (2, t2)):
                _add_arch(rev, ts)
            pub2 = arch_snapshot.publish_registry_from_events(root, evs[:2], min_cutoff=t2, read_clock=lambda: t_after_r2)
            self.assertTrue(pub2["ok"], pub2)
            _add_arch(3, t3)
            before = (root / arch_snapshot.REGISTRY).read_bytes()
            self.assertEqual([a["revision"] for a in arch_snapshot.load_registry(root)["archs"]], [1, 2])
            pub1 = arch_snapshot.publish_registry_from_events(root, evs[:1], min_cutoff=t1, read_clock=lambda: t_rollback)
            self.assertTrue(pub1["ok"], pub1)
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), before, "clock rollback must not shrink ARCH registry or leak rev3")

        # 15d) drawing publisher
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            phash = "a" * 64
            evs = []
            def _add_drw(rev: int, ts: datetime) -> None:
                dhash = sha256_hex(f"DRW-9150-rev{rev}".encode("ascii"))
                art = canonical_bytes({
                    "schema": "codist/drawing-json@1", "drawing_id": "DRW-9150", "revision": rev,
                    "drawing_hash": dhash, "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
                    "architecture": {}, "tasks": [], "forbidden": [],
                    "validator": {"name": "codist.drawing", "version": 1}, "verdict": "pass",
                }) + b"\n"
                drawing_archive.write_immutable_drawing_json(root, "DRW-9150", rev, art)
                evs.append(fixture_append(
                    ledger, "drawing.validated", {"role": "validator", "id": "codist.drawing"},
                    {"kind": "drawing", "id": "DRW-9150", "rev": rev},
                    {"drawing_id": "DRW-9150", "revision": rev, "drawing_hash": dhash, "json_hash": sha256_hex(art),
                     "prd": {"id": "PRD-0001", "rev": 1, "hash": phash}, "task_ids": []},
                    at=ts.isoformat(),
                ))
            for rev, ts in ((1, t1), (2, t2)):
                _add_drw(rev, ts)
            drawing_archive.publish_drawing_projections(root, evs[:2], target_id="DRW-9150", target_rev=2, min_cutoff=t2, read_clock=lambda: t_after_r2)
            _add_drw(3, t3)
            before = (root / drawing_registry.REGISTRY_PATH).read_bytes()
            self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])
            drawing_archive.publish_drawing_projections(root, evs[:1], target_id="DRW-9150", target_rev=1, min_cutoff=t1, read_clock=lambda: t_rollback)
            self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), before, "clock rollback must not shrink drawing registry or leak rev3")

    def test_r16_duplicate_drawing_archive_binding_conflict_fail_closed(self) -> None:
        from codist import ownership

        phash = "a" * 64
        dhash = sha256_hex(b"DRW-9160-v1")
        art = canonical_bytes({
            "schema": "codist/drawing-json@1", "drawing_id": "DRW-9160", "revision": 1,
            "drawing_hash": dhash, "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
            "architecture": {}, "tasks": [], "forbidden": [],
            "validator": {"name": "codist.drawing", "version": 1}, "verdict": "pass",
        }) + b"\n"
        arch_a = b"# DRW-9160 archive A\n"
        sha_a = sha256_hex(arch_a)
        sha_b = sha256_hex(b"# DRW-9160 archive B\n")
        payload = {"drawing_id": "DRW-9160", "revision": 1, "drawing_hash": dhash, "json_hash": sha256_hex(art),
                   "prd": {"id": "PRD-0001", "rev": 1, "hash": phash}, "task_ids": []}

        def make_ev(seq: int, actor_extra: dict[str, Any]) -> dict[str, Any]:
            return {
                "seq": seq, "at": f"2026-12-10T10:00:0{seq}+00:00", "type": "drawing.validated",
                "actor": {"role": "validator", "id": "codist.drawing", **actor_extra},
                "object": {"kind": "drawing", "id": "DRW-9160", "rev": 1}, "cause_seq": None, "payload": dict(payload),
            }

        cases = (
            ("different_archive_sha", [make_ev(1, {"archive_sha256": sha_a}), make_ev(2, {"archive_sha256": sha_b})]),
            ("bound_then_unbound", [make_ev(1, {"archive_sha256": sha_a}), make_ev(2, {})]),
            ("unbound_then_bound", [make_ev(1, {}), make_ev(2, {"archive_sha256": sha_a})]),
            ("single_multi_binding", [make_ev(1, {"archive_sha256": sha_a, "signed_archive_sha256": sha_b})]),
        )
        for label, events in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                drawing_archive.write_immutable_drawing_json(root, "DRW-9160", 1, art)
                drawing_archive.write_immutable_archive(root, "DRW-9160", 1, arch_a)
                _entries, findings = drawing_registry.rebuild_entries(root, events)
                self.assertTrue(findings, f"{label}: rebuild_entries must fail closed on archive binding conflict")
                with self.assertRaises(LedgerError):
                    drawing_archive.publish_drawing_projections(
                        root, events, target_id="DRW-9160", target_rev=1,
                        rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                    )
                self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists(), f"{label}: REGISTRY must not be written")
                self.assertFalse((root / "OWNERS.json").exists(), f"{label}: OWNERS must not be written")

    def test_r17_completed_amend_recovers_missing_projections_after_grant_expiry(self) -> None:
        from tests.test_m10_rituals import Rituals

        case = Rituals()
        case.setUp()
        try:
            with _patch_clocks(lambda: T_BASE):
                base, candidate, path = case.candidate()
            created = candidate["tasks"][0]["declarations"]["created"][0]
            created_path = created["path"] if isinstance(created, dict) else created
            candidate["tasks"][0]["declarations"]["owners"] = [
                {"path": created_path, "owner": f"{base['drawing_id']}/T01", "reason": "owned by T01"},
            ]
            cs.resign(candidate)
            cs.write_block(case.root, candidate, "candidate.md").replace(path)
            cs.write_dry_run(case.root, candidate)
            owner = base["drawing_id"]
            t_start = T_BASE
            t_expired = T_BASE + timedelta(hours=3)
            actor = {"role": "supervisor", "id": "codist.supervisor"}
            case.store.append("drawing.activated", actor, {"kind": "drawing", "id": owner}, {"drawing": {"id": owner, "rev": 1}}, at=t_start.isoformat())
            case.store.append("task.activated", actor, {"kind": "task", "id": f"{owner}/T01", "rev": 1}, {"task_id": "T01", "drawing_id": owner}, at=t_start.isoformat())
            auth = "operator@2026-12-10T02:34:56+08:00:r17-amend"
            with _patch_clocks(lambda: t_start):
                case.store.record_grant(
                    {"object": {"kind": "drawing", "id": owner, "revision": 1}, "reason": "repair_amend: r17",
                     "authorization": auth, "expires_at": (t_start + timedelta(hours=1)).isoformat()},
                    actor={"role": "supervisor", "id": "fixture"},
                )
            args = ("amend", str(path), "--of", "1", "--reason", "repair", "--apply", "--task-id", "T01", "--capability-ref", auth)
            with _patch_clocks(lambda: t_start):
                code, out, err = case.invoke(drawing.main, *args)
            self.assertEqual(code, 0, (out, err))
            reg_path = case.root / drawing_registry.REGISTRY_PATH
            owners_path = case.root / "OWNERS.json"
            arch_path = case.root / drawing_archive.ARCHIVE_DIR / f"{owner}.rev2.md"
            snap_json = case.root / "drawings" / f"{owner}.rev2.json"
            reg_bytes, owners_bytes, arch_bytes = reg_path.read_bytes(), owners_path.read_bytes(), arch_path.read_bytes()
            events_before = len(case.store.verified_events())

            # Grant expires; delete REGISTRY, OWNERS, and event-bound archive -> zero-append recovery must succeed
            reg_path.unlink()
            owners_path.unlink()
            arch_path.unlink()
            with _patch_clocks(lambda: t_expired):
                code2, out2, err2 = case.invoke(drawing.main, *args)
            self.assertEqual(code2, 0, (out2, err2))
            self.assertEqual(len(case.store.verified_events()), events_before, "replay recovery must append 0 events")
            self.assertEqual(reg_path.read_bytes(), reg_bytes)
            self.assertEqual(owners_path.read_bytes(), owners_bytes)
            self.assertEqual(arch_path.read_bytes(), arch_bytes)

            # Deleting immutable JSON registration snapshot MUST still fail closed
            snap_json.unlink()
            with _patch_clocks(lambda: t_expired):
                code3, out3, err3 = case.invoke(drawing.main, *args)
            self.assertNotEqual(code3, 0, (out3, err3))
            self.assertEqual(len(case.store.verified_events()), events_before)
        finally:
            case.doCleanups()

    def test_r18_prd_registry_derives_non_target_from_events_and_keeps_rev29_direct_refusal(self) -> None:
        import shutil

        real_rev29_path = ROOT / "prd" / "PRD-0001.rev29.json"
        real_ledger_path = ROOT / "ledger" / "current.jsonl"
        rev29_sha_before = sha256_hex(real_rev29_path.read_bytes())
        ledger_sha_before = sha256_hex(real_ledger_path.read_bytes())
        visible = ledger_time_view.visible_prefix(Ledger(ROOT).verified_events(), clock.utc_now())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            shutil.copytree(ROOT / "ledger", root / "ledger")
            shutil.copytree(ROOT / "prd", root / "prd")
            shutil.copytree(ROOT / "arch", root / "arch")
            # Valid target rev54 rebuild MUST succeed despite unrelated historical rev29 drift
            try:
                artifact = prd_registry.rebuild_registry_from_events(root, visible, target_id="PRD-0001", target_rev=54)
            except LedgerError as exc:
                self.fail(f"valid target rev54 rebuild must not be blocked by historical rev29 drift: {exc}")
            self.assertEqual(artifact, root / "prd" / "PRD-0001.rev54.json")
            revs = [e["revision"] for e in prd_registry.load_registry(root)]
            self.assertIn(29, revs)
            self.assertIn(54, revs)
            # Direct target rev29 replay/rebuild MUST still be refused
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, visible, target_id="PRD-0001", target_rev=29)
        self.assertEqual(sha256_hex(real_rev29_path.read_bytes()), rev29_sha_before)
        self.assertEqual(sha256_hex(real_ledger_path.read_bytes()), ledger_sha_before)

    def test_r19_empty_owners_publishes_deterministic_empty_projection(self) -> None:
        from codist import ownership

        expected_bytes = canonical_bytes({"schema": ownership.OWNERS_SCHEMA, "entries": []}) + b"\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            owners_path = root / "OWNERS.json"
            owners_path.write_text(json.dumps({
                "schema": ownership.OWNERS_SCHEMA,
                "entries": [{"path": "stale.py", "owner": "DRW-9000/T01", "reason": "stale"}],
            }, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
            result = ownership.rebuild_owners([], root)
            self.assertEqual(result, owners_path)
            self.assertEqual(owners_path.read_bytes(), expected_bytes)
            # Zero-owner drawing block also produces exact same empty canonical projection
            zero_block = {"drawing_id": "DRW-9190", "revision": 1, "tasks": [{"task_id": "T01", "declarations": {"owners": []}}]}
            result2 = ownership.rebuild_owners([zero_block], root)
            self.assertEqual(result2, owners_path)
            self.assertEqual(owners_path.read_bytes(), expected_bytes)

    def test_r20_prd_snapshot_rejects_tampered_confirmation_projection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            read_clock, _ = _step_clock(T_BASE)
            blk = prd_support.signed_sample()
            path = _write_prd_file(root, blk)
            with _patch_clocks(read_clock):
                res = prd.register_file(path, root=root, today=T_BASE.date())
            self.assertTrue(res["ok"], res)
            ev = [e for e in Ledger(root).verified_events() if e["type"] == "prd.registered"][-1]
            snap_path = root / "prd" / "PRD-0001.rev1.json"
            snap_doc = json.loads(snap_path.read_text(encoding="utf-8"))
            snap_doc["machine"]["confirmation"]["projection"] = {"requirements": [], "acceptance": []}
            tampered_bytes = prd_registry.artifact_bytes(snap_doc["machine"], snap_doc["prd_hash"], snap_doc["digest"])
            snap_path.write_bytes(tampered_bytes)

            ok, reason = prd_registry.verify_snapshot_artifact(
                root, "PRD-0001", 1, snap_doc["prd_hash"], snap_doc["digest"], event_payload=ev["payload"],
            )
            self.assertFalse(ok, "tampered confirmation.projection must be rejected")
            self.assertIn("E_CONFIRMATION_STALE", reason)

            reg_before = (root / prd_registry.REGISTRY_PATH).read_bytes()
            events_before = len(Ledger(root).verified_events())
            with _patch_clocks(read_clock):
                replay_res = prd.register_file(path, root=root, today=T_BASE.date())
            self.assertFalse(replay_res["ok"])
            self.assertIn("E_CONFIRMATION_STALE", [f["code"] for f in replay_res["findings"]], replay_res)
            self.assertEqual(len(Ledger(root).verified_events()), events_before)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), reg_before)

    def test_r26_non_target_prd_snapshot_projection_tamper_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            events: list[dict[str, Any]] = []
            for rev, moment in ((1, T_BASE), (2, T_BASE + timedelta(minutes=1))):
                block = copy.deepcopy(prd_support.signed_sample())
                block["revision"] = rev
                block["title"] = f"PRD rev {rev}"
                digest = prd_digest(block["requirements"], block["acceptance"])
                block["confirmation"]["digest"] = digest
                block["confirmation"]["at"] = moment.isoformat()
                phash = prd_hash(block)
                prd_registry.write_immutable_artifact(root, block, phash, digest)
                events.append(fixture_append(
                    ledger, "prd.registered", {"role": "validator", "id": "codist.prd"},
                    {"kind": "prd", "id": "PRD-0001", "rev": rev},
                    {"prd_id": "PRD-0001", "revision": rev, "prd_hash": phash, "digest": digest,
                     "title": block["title"], "req_count": len(block["requirements"]),
                     "ac_count": len(block["acceptance"]), "confirmed_by": block["confirmation"]["by"],
                     "confirmed_at": moment.isoformat(), "authorization": block["confirmation"].get("authorization")},
                    at=moment.isoformat(),
                ))
            snapshot_reads = {"rev1": 0, "rev2": 0}
            real_read_bytes = Path.read_bytes

            def spy_snapshot_read(path_self: Path, *args, **kwargs):
                if path_self.name == "PRD-0001.rev1.json":
                    snapshot_reads["rev1"] += 1
                elif path_self.name == "PRD-0001.rev2.json":
                    snapshot_reads["rev2"] += 1
                return real_read_bytes(path_self, *args, **kwargs)

            with mock.patch.object(Path, "read_bytes", spy_snapshot_read):
                prd_registry.rebuild_registry_from_events(
                    root, events, target_id="PRD-0001", target_rev=2,
                    min_cutoff=T_BASE + timedelta(minutes=1), read_clock=lambda: T_BASE + timedelta(minutes=1),
                )
            self.assertEqual(snapshot_reads, {"rev1": 1, "rev2": 1}, "each PRD snapshot must be verified and bound from one read")
            registry_before = (root / prd_registry.REGISTRY_PATH).read_bytes()
            snap_path = root / "prd" / "PRD-0001.rev1.json"
            snap_doc = json.loads(snap_path.read_text(encoding="utf-8"))
            snap_doc["machine"]["confirmation"]["projection"] = {"requirements": [], "acceptance": []}
            snap_path.write_bytes(prd_registry.artifact_bytes(snap_doc["machine"], snap_doc["prd_hash"], snap_doc["digest"]))
            with self.assertRaises(LedgerError) as caught:
                prd_registry.rebuild_registry_from_events(
                    root, events, target_id="PRD-0001", target_rev=2,
                    min_cutoff=T_BASE + timedelta(minutes=1), read_clock=lambda: T_BASE + timedelta(minutes=1),
                )
            self.assertIn("E_CONFIRMATION_STALE", str(caught.exception))
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), registry_before)

    def test_r21_arch_rejects_prose_drift_for_all_snapshot_bound_revisions(self) -> None:
        from codist import arch_ratchet

        rev22_src = (ROOT / "arch" / "ARCH-0001.rev22.md").read_text(encoding="utf-8")
        blk22, errs22 = arch_schema.parse(rev22_src)
        self.assertIsNotNone(blk22)
        self.assertEqual(errs22, [])
        dig22 = arch_schema.content_digest(blk22)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            snap = arch_snapshot.write_snapshot(root, "ARCH-0001", 22, rev22_src)
            ledger = Ledger(root)
            ev22 = fixture_append(
                ledger, "arch.registered", {"role": "validator", "id": "codist.arch"},
                {"kind": "arch", "id": "ARCH-0001", "rev": 22},
                arch_snapshot.event_payload(blk22, dig22, snap),
                at=T_BASE.isoformat(),
            )
            # Tamper ONLY prose outside codist-arch fence (arch_hash stays identical)
            drifted_text = rev22_src + "\n<!-- unauthorized prose drift on rev22 -->\n"
            prep_drift = arch_ratchet.prepare_registration(root, blk22, drifted_text, [ev22])
            findings_drift = arch_ratchet.verify_prepared_registration(prep_drift, [ev22], now=T_BASE)
            self.assertIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in findings_drift], findings_drift)

            direct_drift = arch_ratchet.check_registration(root, blk22, drifted_text, [ev22], now=T_BASE)
            self.assertIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in direct_drift], direct_drift)

            # Confirmation-only change on rev22 MUST still be allowed (returns no E_ARCH_REVISION_REWRITTEN)
            conf_only_text = rev22_src.replace(blk22["confirmation"]["at"], "2026-12-10T10:15:00+00:00", 1)
            prep_ok = arch_ratchet.prepare_registration(root, blk22, conf_only_text, [ev22])
            findings_ok = arch_ratchet.verify_prepared_registration(prep_ok, [ev22], now=T_BASE)
            self.assertNotIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in findings_ok], findings_ok)

            # Snapshot-less legacy revision (rev < 23, no snapshot field) keeps explicit legacy compatibility
            ev_legacy = fixture_append(
                Ledger(Path(tmp) / "legacy_sub"), "arch.registered", {"role": "validator", "id": "codist.arch"},
                {"kind": "arch", "id": "ARCH-0001", "rev": 3},
                {"arch_id": "ARCH-0001", "revision": 3, "arch_hash": dig22, "prd": blk22["prd"], "component_count": len(blk22["components"]), "module_count": len(blk22["modules"])},
                at=T_BASE.isoformat(),
            )
            blk3 = copy.deepcopy(blk22)
            blk3["revision"] = 3
            prep_leg = arch_ratchet.prepare_registration(root, blk3, drifted_text, [ev_legacy])
            findings_leg = arch_ratchet.verify_prepared_registration(prep_leg, [ev_legacy], now=T_BASE)
            self.assertNotIn("E_ARCH_REVISION_REWRITTEN", [f["code"] for f in findings_leg], findings_leg)

    def test_r22_run_debt_single_phase_a_read_shared_across_check_waiver_and_phase_b(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            pre_midnight = datetime(2026, 12, 10, 23, 59, 50, tzinfo=UTC)
            post_midnight = datetime(2026, 12, 11, 0, 0, 10, tzinfo=UTC)
            with _patch_clocks(lambda: pre_midnight):
                prd_b = cs.seed_project(root)
                blk = cs.base_block(prd_b, drawing_id="DRW-9220", revision=1)
                step0 = blk["tasks"][0]["steps"][0]
                step0["run"]["id"] = "C-01"
                step0["run"]["cmd"] = "{python} -m unittest tests.test_r22.Demo.test_ok"
                blk["tasks"][0]["expected"] = [{"id": "X-01", "kind": "machine", "assert": "ok", "run": "C-01"}]
                blk["tasks"][0]["done_when"]["evidence"] = ["C-01"]
                (root / "tests").mkdir(exist_ok=True)
                (root / "tests" / "test_r22.py").write_text(
                    "import unittest\nclass Demo(unittest.TestCase):\n"
                    "    def test_ok(self): self.assertTrue(True)\n"
                    "    def test_ok2(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                blk["tasks"][0]["declarations"]["created"].append("tests/test_r22.py")
                for ep in blk["architecture"].get("entrypoints") or ():
                    ep["invoke"] = "{python} -m unittest tests.test_r22.Demo.test_ok"
                    ep["e2e"]["cmd"] = "{python} -m unittest tests.test_r22.Demo.test_ok"
                for idx, w in enumerate(blk["architecture"].get("wiring") or ()):
                    method = "test_ok" if idx == 0 else "test_ok2"
                    w["e2e"]["cmd"] = f"{{python}} -m unittest tests.test_r22.Demo.{method}"
                    if "negative" in w:
                        w["negative"]["cmd"] = f"{{python}} -m unittest tests.test_r22.Demo.{method}"
                        w["negative"]["expect_exit"] = 0
                blk = cs.resign(blk)
                path = cs.write_candidate(root, blk)
                debt_json = json.dumps({
                    "schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-12-10",
                    "items": [{
                        "drawing": "DRW-9220", "rev": 1, "task": "T01", "run": "C-01",
                        "expected": "X-01", "cmd": "{python} -m unittest tests.test_r22.Demo.test_ok",
                        "reason": "r22 single read", "target_milestone": "M9",
                    }],
                }, ensure_ascii=False)
                (root / "drawings" / "RUN-DEBT.json").write_text(debt_json, encoding="utf-8")

            from codist import drawing_checks, drawing_task

            load_calls: list[Any] = []
            task_debts: list[Any] = []
            phase_b_debts: list[Any] = []
            real_load = run_debt.load
            real_check_tc = drawing_task.check_task_contracts
            real_pb_debt = drawing_rituals._phase_b_debt_findings
            locked_state = {"in_lock": False}
            real_locked = Ledger.locked

            def spy_load(r):
                loaded = real_load(r)
                load_calls.append(loaded)
                return loaded

            def spy_check_tc(*args, **kwargs):
                task_debts.append(kwargs.get("debt"))
                return real_check_tc(*args, **kwargs)

            def spy_pb_debt(debt, *args, **kwargs):
                phase_b_debts.append(debt)
                return real_pb_debt(debt, *args, **kwargs)

            @contextlib.contextmanager
            def spy_locked(self_l):
                with real_locked(self_l):
                    locked_state["in_lock"] = True
                    try:
                        yield
                    finally:
                        locked_state["in_lock"] = False

            def midnight_clock() -> datetime:
                return post_midnight if locked_state["in_lock"] else pre_midnight

            before_events = len(Ledger(root).verified_events())
            with (
                _patch_clocks(midnight_clock),
                mock.patch.object(Ledger, "locked", spy_locked),
                mock.patch.object(run_debt, "load", side_effect=spy_load),
                mock.patch.object(drawing_checks, "check_task_contracts", side_effect=spy_check_tc) if hasattr(drawing, "validate_machine") else contextlib.nullcontext(),
                mock.patch.object(drawing_rituals, "_phase_b_debt_findings", side_effect=spy_pb_debt),
            ):
                findings = drawing.check_file(path, root=root, register=True, strict=False)
            self.assertEqual(len(load_calls), 1, f"Phase A must read RUN-DEBT exactly once, got {len(load_calls)}")
            self.assertEqual(len(task_debts), 1)
            self.assertIs(task_debts[0], load_calls[0], "check_task_contracts must receive the exact Phase A RunDebt instance")
            self.assertEqual(len(phase_b_debts), 1)
            self.assertIs(phase_b_debts[0], load_calls[0], "Phase B must receive the exact Phase A RunDebt instance")
            self.assertIn("E_RUN_DEBT_EXPIRED", [f["code"] for f in findings if f.get("severity") == "block"], findings)
            self.assertEqual(len(Ledger(root).verified_events()), before_events)
            self.assertFalse((root / "drawings" / "REGISTRY.json").exists())

    def test_r23_real_commit_raw_guard_covers_hidden_defer_conflicts_and_amend_apply(self) -> None:
        from tests.test_m10_rituals import Rituals

        committed_entrypoints: list[str] = []
        real_commit = Ledger._commit_raw
        real_locked = Ledger.locked
        real_read = Path.read_bytes
        real_bounded = drawing_archive.verify_bounded_sha256
        lock_depth = {"n": 0}
        in_bounded = {"n": 0}
        raw_snap_reads: list[str] = []

        @contextlib.contextmanager
        def spy_locked(self_l):
            with real_locked(self_l):
                lock_depth["n"] += 1
                try:
                    yield
                finally:
                    lock_depth["n"] -= 1

        def spy_bounded(p, expected_sha, **kw):
            in_bounded["n"] += 1
            try:
                return real_bounded(p, expected_sha, **kw)
            finally:
                in_bounded["n"] -= 1

        def spy_read(self_p):
            if lock_depth["n"] > 0 and in_bounded["n"] == 0 and (
                self_p.name.endswith((".rev2.json", ".rev2.md"))
                or (self_p.name.startswith(("DRW-923", "PRD-0001")) and ".rev" in self_p.name)
            ):
                raw_snap_reads.append(self_p.name)
            return real_read(self_p)

        def spy_commit(self_ledger, *args, **kwargs):
            permit = ledger_write_tx._active_tx_permit.get()
            if permit is not None:
                committed_entrypoints.append(permit.entrypoint_id)
            return real_commit(self_ledger, *args, **kwargs)

        with (
            mock.patch.object(Ledger, "_commit_raw", spy_commit),
            mock.patch.object(Ledger, "locked", spy_locked),
            mock.patch.object(drawing_archive, "verify_bounded_sha256", side_effect=spy_bounded),
            mock.patch.object(Path, "read_bytes", spy_read),
        ):
            # 23a) Drawing hidden append + same-intent hidden defer (+0 _commit_raw, zero projections)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    path_h, _ = _seed_drawing_root(root, drawing_id="DRW-9230")
                    _append_barrier(Ledger(root), T_BARRIER)
                    before_h1 = len(committed_entrypoints)
                    with self.assertRaises(LedgerBusy):
                        drawing.check_file(path_h, root=root, register=True)
                    self.assertEqual(len(committed_entrypoints), before_h1 + 1)
                    self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
                    self.assertFalse((root / "OWNERS.json").exists())
                    # Second same-intent request -> DEFERRED_HIDDEN (+0 _commit_raw, zero projections)
                    with self.assertRaises(LedgerBusy):
                        drawing.check_file(path_h, root=root, register=True)
                    self.assertEqual(len(committed_entrypoints), before_h1 + 1, "hidden defer must not call _commit_raw")
                    self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
                    self.assertFalse((root / "OWNERS.json").exists())

            # 23b) Concrete conflict error codes & zero projection drift (PRD + drawing)
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                blk = prd_support.signed_sample()
                path = _write_prd_file(root, blk)
                with _patch_clocks(read_clock):
                    self.assertTrue(prd.register_file(path, root=root, today=T_BASE.date())["ok"])
                    reg_before = (root / prd_registry.REGISTRY_PATH).read_bytes()
                    snap_before = (root / "prd" / "PRD-0001.rev1.json").read_bytes()
                    before_c = len(committed_entrypoints)
                    blk_bad = copy.deepcopy(blk)
                    blk_bad["title"] = "R23 冲突标题"
                    _write_prd_file(root, blk_bad)
                    conf = prd.register_file(path, root=root, today=T_BASE.date())
                    self.assertFalse(conf["ok"])
                    self.assertIn("E_REVISION_REWRITTEN", [f["code"] for f in conf["findings"]], conf)
                    self.assertEqual(len(committed_entrypoints), before_c)
                    self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), reg_before)
                    self.assertEqual((root / "prd" / "PRD-0001.rev1.json").read_bytes(), snap_before)

            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                read_clock, _ = _step_clock(T_BASE)
                with _patch_clocks(read_clock):
                    path_d, blk_d = _seed_drawing_root(root, drawing_id="DRW-9231")
                    self.assertEqual(drawing.check_file(path_d, root=root, register=True), [])
                    reg_before = (root / drawing_registry.REGISTRY_PATH).read_bytes()
                    owners_before = (root / "OWNERS.json").read_bytes()
                    before_c = len(committed_entrypoints)
                    blk_d2 = copy.deepcopy(blk_d)
                    blk_d2["tasks"][0]["title"] = "R23 冲突标题"
                    cs.resign(blk_d2)
                    cs.write_candidate(root, blk_d2)
                    conf_d = drawing.check_file(path_d, root=root, register=True)
                    self.assertIn("E_REVISION_REWRITTEN", [f["code"] for f in conf_d], conf_d)
                    self.assertEqual(len(committed_entrypoints), before_c)
                    self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), reg_before)
                    self.assertEqual((root / "OWNERS.json").read_bytes(), owners_before)

            # 23c) amend --apply first write (+1 _commit_raw, 0 raw snapshot reads in lock) + visible replay (+0 _commit_raw)
            case = Rituals()
            case.setUp()
            try:
                with _patch_clocks(lambda: T_BASE):
                    base, candidate, path_a = case.candidate()
                owner = base["drawing_id"]
                actor = {"role": "supervisor", "id": "codist.supervisor"}
                case.store.append("drawing.activated", actor, {"kind": "drawing", "id": owner}, {"drawing": {"id": owner, "rev": 1}}, at=T_BASE.isoformat())
                case.store.append("task.activated", actor, {"kind": "task", "id": f"{owner}/T01", "rev": 1}, {"task_id": "T01", "drawing_id": owner}, at=T_BASE.isoformat())
                auth = "operator@2026-12-10T02:34:56+08:00:r23-amend"
                with _patch_clocks(lambda: T_BASE):
                    case.store.record_grant(
                        {"object": {"kind": "drawing", "id": owner, "revision": 1}, "reason": "repair_amend: r23",
                         "authorization": auth, "expires_at": (T_BASE + timedelta(hours=1)).isoformat()},
                        actor={"role": "supervisor", "id": "fixture"},
                    )
                args = ("amend", str(path_a), "--of", "1", "--reason", "repair", "--apply", "--task-id", "T01", "--capability-ref", auth)
                before_apply = len(committed_entrypoints)
                with _patch_clocks(lambda: T_BASE):
                    c1, o1, e1 = case.invoke(drawing.main, *args)
                self.assertEqual(c1, 0, (o1, e1))
                self.assertEqual(committed_entrypoints[before_apply:], ["drawing.register"])
                before_replay = len(committed_entrypoints)
                with _patch_clocks(lambda: T_BASE):
                    c2, o2, e2 = case.invoke(drawing.main, *args)
                self.assertEqual(c2, 0, (o2, e2))
                self.assertEqual(len(committed_entrypoints), before_replay, "amend visible replay must not call _commit_raw")
            finally:
                case.doCleanups()

        self.assertEqual(raw_snap_reads, [], f"amend --apply must not raw-read snapshots in lock: {raw_snap_reads}")

    def test_r24_backfill_always_verifies_against_current_visible_ledger(self) -> None:
        real_rev43 = ROOT / "docs" / "plan.milestones.rev43.json"
        self.assertEqual(
            sha256_hex(real_rev43.read_bytes()),
            "3f96ff337b4f4c3f7643e2760cc73c32099d4faf0bfb42daca74b4ab8e7e13e6",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            plan = {
                "schema": "codist/plan-milestones@2",
                "prd": {"id": "PRD-0001", "rev": 54, "hash": "a" * 64},
                "arch": {"id": "ARCH-0001", "rev": 76, "hash": "b" * 64},
                "milestones": [{"id": "M1", "requirements": ["REQ-01"]}],
                "requirement_milestone": {"REQ-01": "M1"},
                "scale_hint": {"mode": "target_count", "derived_count": 1},
            }
            digest = sha256_hex(canonical_bytes(plan))
            payload = {
                "prd_id": "PRD-0001", "prd_rev": 54,
                "arch": {"id": "ARCH-0001", "rev": 76, "hash": "b" * 64},
                "milestone_count": 1, "requirement_count": 1,
                "plan_digest": digest, "scale_hint": {"mode": "target_count", "derived_count": 1},
            }
            real_ev = fixture_append(
                ledger, "milestones.confirmed", {"role": "validator", "id": "codist.milestones"},
                {"kind": "milestone", "id": "PLAN", "rev": 43}, payload, at=T_BASE.isoformat(),
            )
            proj = root / "docs" / "plan.milestones.json"
            proj.parent.mkdir(parents=True, exist_ok=True)
            proj.write_bytes(plan_inputs.plan_bytes(plan))

            # Forged caller visible_events (seq 1000000 / rev 99999) MUST be rejected against verified ledger
            forged = [{
                "seq": 1000000, "at": T_BASE.isoformat(), "type": "milestones.confirmed",
                "actor": {"role": "validator", "id": "codist.milestones"},
                "object": {"kind": "milestone", "id": "PLAN", "rev": 99999},
                "cause_seq": None, "payload": payload, "hash": "f" * 64,
            }]
            with self.assertRaises(LedgerError):
                plan_inputs.backfill_confirmed_snapshot(
                    root, event_seq=1000000, revision=99999, visible_events=forged, now=T_VISIBLE,
                )
            self.assertFalse((root / "docs" / "plan.milestones.rev99999.json").exists())

            # Tampered hash for real seq MUST also be rejected
            tampered_ev = {**real_ev, "hash": "0" * 64}
            with self.assertRaises(LedgerError):
                plan_inputs.backfill_confirmed_snapshot(
                    root, event_seq=real_ev["seq"], revision=43, visible_events=[tampered_ev], now=T_VISIBLE,
                )
            self.assertFalse((root / "docs" / "plan.milestones.rev43.json").exists())

            # Genuine ledger-matching visible_events succeeds
            snap_path, snap_sha, created = plan_inputs.backfill_confirmed_snapshot(
                root, event_seq=real_ev["seq"], revision=43, visible_events=[real_ev], now=T_VISIBLE,
            )
            self.assertTrue(created)
            self.assertEqual(sha256_hex(snap_path.read_bytes()), snap_sha)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
