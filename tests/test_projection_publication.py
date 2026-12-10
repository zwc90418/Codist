"""Offline tests for R-25 persistent projection publication endpoints and crash recovery."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest import mock

from codist import (
    arch_layers,
    arch_register,
    arch_schema,
    arch_snapshot,
    clock,
    drawing,
    drawing_archive,
    drawing_registry,
    ledger_store,
    ledger_time_view,
    milestones,
    ownership,
    plan_inputs,
    prd,
    prd_registry,
    projection_publication,
)
from codist.canonical import canonical_bytes, prd_digest, prd_hash, sha256_hex
from codist.ledger_codes import LedgerError
from codist.ledger_core import LedgerBusy
from codist.ledger_store import Ledger
from tests import change_support as cs, design_chain_support as dcs, support as prd_support
from tests.registration_support import fixture_append
from tests.support import ROOT

UTC = timezone.utc
T1 = datetime(2026, 12, 10, 10, 0, 0, tzinfo=UTC)
T2 = datetime(2026, 12, 10, 10, 5, 0, tzinfo=UTC)
T3_INV = datetime(2026, 12, 10, 10, 2, 0, tzinfo=UTC)
T3_FUT = datetime(2026, 12, 10, 10, 10, 0, tzinfo=UTC)
T_AFTER_2 = datetime(2026, 12, 10, 10, 6, 0, tzinfo=UTC)

PUB_SCHEMA = "codist/projection-publication@1"
RECORD_RELS = {
    "plan": Path("docs") / ".plan-publication.json",
    "prd": Path("prd") / ".registration-publication.json",
    "arch": Path("arch") / ".registration-publication.json",
    "drawing": Path("drawings") / ".projection-publication.json",
}


def _make_plan(label: str, req: str) -> dict[str, Any]:
    return {
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64},
        "milestones": [{"id": label, "requirements": [req]}],
        "requirement_milestone": {req: label},
    }


def _append_plan(root: Path, ledger: Ledger, rev: int, plan: dict[str, Any], at: datetime) -> dict[str, Any]:
    plan_inputs.write_plan_snapshot(root, rev, plan)
    return fixture_append(
        ledger,
        "milestones.confirmed",
        {"role": "validator", "id": "codist.milestones"},
        {"kind": "milestone", "id": "PLAN", "rev": rev},
        {
            "prd_id": "PRD-0001",
            "prd_rev": 1,
            "milestone_count": len(plan["milestones"]),
            "requirement_count": len(plan["requirement_milestone"]),
            "plan_digest": sha256_hex(canonical_bytes(plan)),
        },
        at=at.isoformat(),
    )


def _append_prd(root: Path, ledger: Ledger, rev: int, at: datetime, *, title: str | None = None) -> dict[str, Any]:
    blk = prd_support.signed_sample()
    blk["revision"] = rev
    blk["title"] = title or f"PRD rev {rev}"
    dig = prd_digest(blk["requirements"], blk["acceptance"])
    blk["confirmation"]["digest"] = dig
    blk["confirmation"]["at"] = at.isoformat()
    ph = prd_hash(blk)
    prd_registry.write_immutable_artifact(root, blk, ph, dig)
    return fixture_append(
        ledger,
        "prd.registered",
        {"role": "validator", "id": "codist.prd"},
        {"kind": "prd", "id": "PRD-0001", "rev": rev},
        {
            "prd_id": "PRD-0001",
            "revision": rev,
            "prd_hash": ph,
            "digest": dig,
            "title": blk["title"],
            "req_count": len(blk["requirements"]),
            "ac_count": len(blk["acceptance"]),
            "confirmed_by": blk["confirmation"]["by"],
            "confirmed_at": at.isoformat(),
            "authorization": blk["confirmation"].get("authorization"),
        },
        at=at.isoformat(),
    )


def _append_arch(root: Path, ledger: Ledger, rev: int, at: datetime) -> dict[str, Any]:
    blk = dcs.arch_block()
    blk["revision"] = rev
    txt = dcs.arch_markdown(blk) + f"\n<!-- pub rev {rev} -->\n"
    snap = arch_snapshot.write_snapshot(root, "ARCH-0001", rev, txt)
    dig = arch_schema.content_digest(blk)
    return fixture_append(
        ledger,
        "arch.registered",
        {"role": "validator", "id": "codist.arch"},
        {"kind": "arch", "id": "ARCH-0001", "rev": rev},
        arch_snapshot.event_payload(blk, dig, snap),
        at=at.isoformat(),
    )


def _append_drawing(
    root: Path,
    ledger: Ledger,
    rev: int,
    at: datetime,
    *,
    drawing_id: str = "DRW-9250",
    owners: list[dict[str, str]] | None = None,
    archive_bytes: bytes | None = None,
) -> tuple[dict[str, Any], bytes]:
    phash = "a" * 64
    tasks: list[dict[str, Any]] = [{"task_id": "T01", "declarations": {"owners": owners or []}}]
    dhash = sha256_hex(f"{drawing_id}-rev{rev}-{owners}".encode("utf-8"))
    art_doc = {
        "schema": "codist/drawing-json@1",
        "drawing_id": drawing_id,
        "revision": rev,
        "drawing_hash": dhash,
        "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
        "architecture": {},
        "tasks": tasks,
        "forbidden": [],
        "validator": {"name": "codist.drawing", "version": 1},
        "verdict": "pass",
    }
    art = canonical_bytes(art_doc) + b"\n"
    drawing_archive.write_immutable_drawing_json(root, drawing_id, rev, art)
    actor: dict[str, str] = {"role": "validator", "id": "codist.drawing"}
    if archive_bytes is not None:
        drawing_archive.write_immutable_archive(root, drawing_id, rev, archive_bytes)
        actor["archive_sha256"] = sha256_hex(archive_bytes)
    ev = fixture_append(
        ledger,
        "drawing.validated",
        actor,
        {"kind": "drawing", "id": drawing_id, "rev": rev},
        {
            "drawing_id": drawing_id,
            "revision": rev,
            "drawing_hash": dhash,
            "json_hash": sha256_hex(art),
            "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
            "task_ids": ["T01"],
        },
        at=at.isoformat(),
    )
    return ev, art


def _run_drawing_cli(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = drawing.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def _read_record(root: Path, kind: str) -> dict[str, Any]:
    path = root / RECORD_RELS[kind]
    if not path.is_file():
        raise AssertionError(f"missing publication record: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


class ProjectionPublicationR25Test(unittest.TestCase):
    """R-25: persistent publication endpoints, unified rebuild edges, lock domain, and crash matrix."""

    def test_01_s07_closed_across_all_four_publishers_and_same_effective_time_suffix(self) -> None:
        """S-07: stale call preserves P and NEVER leaks later-seq inversion or same-effective-time suffix."""
        # 1a) PLAN S-07 (rev1@10:00, rev2@10:05 -> publish rev2 -> append rev3@10:02 -> stale rev1@10:00 and @10:05)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            before = (root / "docs/plan.milestones.json").read_bytes()
            self.assertEqual(json.loads(before)["milestones"][0]["id"], "M2")
            rec = _read_record(root, "plan")
            self.assertEqual(rec["schema"], PUB_SCHEMA)
            self.assertEqual(rec["state"], "committed")
            self.assertEqual(rec["endpoint"], {"seq": e2["seq"], "hash": e2["hash"]})

            _append_plan(root, ledger, 3, _make_plan("M3", "REQ-003"), T3_INV)
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / "docs/plan.milestones.json").read_bytes(), before, "S-07 plan leaked M3 on rollback")
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T2)
            self.assertEqual((root / "docs/plan.milestones.json").read_bytes(), before, "S-07 plan leaked M3 at same cutoff")

        # 1b) PRD S-07
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T2)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            before = (root / prd_registry.REGISTRY_PATH).read_bytes()
            self.assertEqual([e["revision"] for e in prd_registry.load_registry(root)], [1, 2])
            self.assertEqual(_read_record(root, "prd")["endpoint"]["seq"], e2["seq"])

            _append_prd(root, ledger, 3, T3_INV)
            prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), before, "S-07 PRD leaked rev3")
            prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T2)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), before, "S-07 PRD leaked rev3 at T2")

        # 1c) ARCH S-07 + NO hidden rev leak into orphans diagnostic field
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            e2 = _append_arch(root, ledger, 2, T2)
            pub = arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)
            self.assertTrue(pub["ok"], pub)
            before = (root / arch_snapshot.REGISTRY).read_bytes()
            self.assertEqual(_read_record(root, "arch")["endpoint"]["seq"], e2["seq"])

            _append_arch(root, ledger, 3, T3_INV)
            pub_stale = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertTrue(pub_stale["ok"], pub_stale)
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), before, "S-07 ARCH leaked rev3")
            reg_doc = json.loads((root / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))
            self.assertEqual([a["revision"] for a in reg_doc["archs"]], [1, 2])
            self.assertNotIn("ARCH-0001.rev3.md", reg_doc.get("orphans", []), "hidden rev3 leaked into ARCH orphans")

            # Even when rebuilding/publishing rev2 AFTER rev3 exists as strict future, rev3 must not appear in orphans
            (root / arch_snapshot.REGISTRY).unlink()
            pub_rec = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertTrue(pub_rec["ok"], pub_rec)
            reg_rec = json.loads((root / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))
            self.assertEqual([a["revision"] for a in reg_rec["archs"]], [1, 2])
            self.assertNotIn("ARCH-0001.rev3.md", reg_rec.get("orphans", []), "recovery leaked hidden rev3 into ARCH orphans")

        # 1d) DRAWING S-07
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1, owners=[{"path": "src/codist/a.py", "owner": "DRW-9250/T01", "reason": "r1"}])
            e2, _ = _append_drawing(root, ledger, 2, T2, owners=[{"path": "src/codist/b.py", "owner": "DRW-9250/T01", "reason": "r2"}])
            drawing_archive.publish_drawing_projections(
                root, [e1, e2], target_id="DRW-9250", target_rev=2,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T2, read_clock=lambda: T2,
            )
            before_reg = (root / drawing_registry.REGISTRY_PATH).read_bytes()
            before_own = (root / "OWNERS.json").read_bytes()
            self.assertEqual(_read_record(root, "drawing")["endpoint"]["seq"], e2["seq"])

            _append_drawing(root, ledger, 3, T3_INV, owners=[{"path": "src/codist/c.py", "owner": "DRW-9250/T01", "reason": "r3"}])
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), before_reg, "S-07 drawing REGISTRY leaked rev3")
            self.assertEqual((root / "OWNERS.json").read_bytes(), before_own, "S-07 drawing OWNERS leaked rev3")

    def test_02_two_writers_reversed_phase_c_and_interleaved_explicit_rebuilds(self) -> None:
        """Reversed Phase C order (published vs appended-only) + explicit ARCH/drawing rebuild interleaving."""
        # 2a) New writer only appended (not yet published):
        #     (i) When a committed baseline P already exists, stale writer W=[e1, e2] advances to M2 without leaking unpublished M3;
        #     (ii) When both projection and record are missing (no P), same-cutoff stale W=[e1] fails closed per R-31.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            e3 = _append_plan(root, ledger, 3, _make_plan("M3", "REQ-003"), T2)  # same cutoff T2, not published yet
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])
            # Now writer 3 completes Phase C -> advances cleanly to M3
            plan_inputs.publish_plan_from_events(root, [e1, e2, e3], target_rev=3, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M3")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e3["seq"])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T1)  # same cutoff T1, no baseline P
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])

        # 2b) Same-cutoff multiple events all included in seq order when authorized by W
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T1)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual([r["revision"] for r in prd_registry.load_registry(root)], [1, 2])
            self.assertEqual(_read_record(root, "prd")["endpoint"]["seq"], e2["seq"])

        # 2c) ARCH explicit rebuild computes inside projection lock & interleaves safely with Phase C + hides future rev
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            e2 = _append_arch(root, ledger, 2, T2)
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)["ok"])
            _append_arch(root, ledger, 3, T3_FUT)
            # Explicit arch_register.rebuild_file at T_AFTER_2 must NOT leak future rev3 into archs or orphans
            with mock.patch.object(clock, "utc_now", return_value=T_AFTER_2):
                res = arch_register.rebuild_file(root)
            self.assertTrue(res["ok"], res)
            reg_doc = json.loads((root / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))
            self.assertEqual([a["revision"] for a in reg_doc["archs"]], [1, 2])
            self.assertNotIn("ARCH-0001.rev3.md", reg_doc.get("orphans", []))
            # Stale arch_snapshot.rebuild([e1]) interleaving after Phase C rev2 must preserve rev2
            stale_rb = arch_snapshot.rebuild(root, [e1])
            self.assertTrue(stale_rb["ok"], stale_rb)
            self.assertEqual([a["revision"] for a in arch_snapshot.load_registry(root)["archs"]], [1, 2])
            # Verify arch_register.rebuild_file calls registry_document INSIDE sidecar_lock
            lock_depth = {"n": 0}
            doc_depths: list[int] = []
            lock_mod = sys.modules.get("codist.projection_lock") or sys.modules.get("codist.projection_publication") or drawing_archive
            real_lock = lock_mod.sidecar_lock
            real_doc = arch_snapshot.registry_document

            @contextlib.contextmanager
            def spy_lock(lp: Path):
                with real_lock(lp):
                    lock_depth["n"] += 1
                    try:
                        yield
                    finally:
                        lock_depth["n"] -= 1

            def spy_doc(*a, **kw):
                doc_depths.append(lock_depth["n"])
                return real_doc(*a, **kw)

            with (
                mock.patch.object(lock_mod, "sidecar_lock", spy_lock),
                mock.patch.object(arch_snapshot, "registry_document", side_effect=spy_doc),
                mock.patch.object(clock, "utc_now", return_value=T_AFTER_2),
            ):
                r_chk = arch_register.rebuild_file(root)
            self.assertTrue(r_chk["ok"], r_chk)
            self.assertTrue(doc_depths and all(d > 0 for d in doc_depths), f"ARCH rebuild computed outside projection lock: {doc_depths}")

        # 2d) Drawing explicit rebuild shares projection lock & publication protocol with Phase C (cannot regress rev2 -> rev1 or leak future rev3)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            e2, _ = _append_drawing(root, ledger, 2, T2)
            drawing_archive.publish_drawing_projections(
                root, [e1, e2], target_id="DRW-9250", target_rev=2,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T2, read_clock=lambda: T2,
            )
            _append_drawing(root, ledger, 3, T3_FUT)
            # Explicit drawing registry rebuild at T1 (rollback) must preserve rev2 and NOT leak future rev3
            with mock.patch.object(clock, "utc_now", return_value=T1):
                code, out, err = _run_drawing_cli("registry", "rebuild", "--root", str(root))
            self.assertEqual(code, 0, (out, err))
            self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])
            self.assertEqual(_read_record(root, "drawing")["endpoint"]["seq"], e2["seq"])

    def test_03_plan_aba_and_all_four_registry_tail_loss_corrupt_projection_and_bad_records(self) -> None:
        """PLAN A->B->A, missing tail rows across all registries, corrupted projections/records, wrong chain/object."""
        # 3a) PLAN A -> B -> A with publication record: rollback + stale rev2 call preserves rev3 (A), NOT B!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            plan_a = _make_plan("MA", "REQ-001")
            plan_b = _make_plan("MB", "REQ-002")
            e1 = _append_plan(root, ledger, 1, plan_a, T1)
            e2 = _append_plan(root, ledger, 2, plan_b, T2)
            t3 = datetime(2026, 12, 10, 10, 8, 0, tzinfo=UTC)
            e3 = _append_plan(root, ledger, 3, plan_a, t3)
            plan_inputs.publish_plan_from_events(root, [e1, e2, e3], target_rev=3, min_cutoff=t3, read_clock=lambda: t3)
            self.assertEqual(_read_record(root, "plan")["endpoint"], {"seq": e3["seq"], "hash": e3["hash"]})
            # Rollback to T2 with stale rev2 call: MUST keep rev3 (MA), NOT regress to MB!
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "MA")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e3["seq"])
            # Corrupt docs/plan.milestones.json while trusted record exists -> recovered back to MA (rev3)
            (root / "docs/plan.milestones.json").write_bytes(b"{corrupt")
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "MA")

        # 3b) Missing tail row + corrupted projection recovery (with trusted record) + orphan/conflict refusal across PRD/ARCH/drawing
        # PRD:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T2)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            full_bytes = (root / prd_registry.REGISTRY_PATH).read_bytes()
            # Drop tail row (rev2) + rollback -> MUST restore rev2 via persisted endpoint P
            entries = prd_registry.load_registry(root)
            (root / prd_registry.REGISTRY_PATH).write_bytes(canonical_bytes({"schema": prd_registry.REGISTRY_SCHEMA, "entries": entries[:1]}) + b"\n")
            prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), full_bytes, "PRD failed to restore missing tail row under rollback")
            # Corrupt PRD registry with trusted record -> recovers
            (root / prd_registry.REGISTRY_PATH).write_bytes(b"{corrupt-prd")
            prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), full_bytes)
            # Orphan row in PRD registry -> fail-closed, file preserved
            orphan_doc = canonical_bytes({"schema": prd_registry.REGISTRY_SCHEMA, "entries": entries + [{**entries[0], "revision": 99}]}) + b"\n"
            (root / prd_registry.REGISTRY_PATH).write_bytes(orphan_doc)
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), orphan_doc)

        # ARCH:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            e2 = _append_arch(root, ledger, 2, T2)
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)["ok"])
            full_bytes = (root / arch_snapshot.REGISTRY).read_bytes()
            reg = arch_snapshot.load_registry(root)
            # Drop tail row + rollback -> restores rev2
            (root / arch_snapshot.REGISTRY).write_text(json.dumps({"schema": arch_snapshot.REGISTRY_SCHEMA, "archs": reg["archs"][:1]}), encoding="utf-8")
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)["ok"])
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), full_bytes, "ARCH failed to restore missing tail row under rollback")
            # Corrupt ARCH registry with trusted record -> recovers
            (root / arch_snapshot.REGISTRY).write_bytes(b"{corrupt-arch")
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)["ok"])
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), full_bytes)
            # Orphan row in ARCH registry -> fail-closed
            orphan_arch = json.dumps({"schema": arch_snapshot.REGISTRY_SCHEMA, "archs": reg["archs"] + [{**reg["archs"][0], "revision": 99}]}).encode("utf-8")
            (root / arch_snapshot.REGISTRY).write_bytes(orphan_arch)
            bad = arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)
            self.assertFalse(bad["ok"])
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), orphan_arch)

        # DRAWING:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            e2, _ = _append_drawing(root, ledger, 2, T2)
            drawing_archive.publish_drawing_projections(
                root, [e1, e2], target_id="DRW-9250", target_rev=2,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T2, read_clock=lambda: T2,
            )
            full_bytes = (root / drawing_registry.REGISTRY_PATH).read_bytes()
            entries = drawing_registry.load_registry(root)
            # Drop tail row + rollback -> restores rev2
            (root / drawing_registry.REGISTRY_PATH).write_bytes(drawing_registry.registry_bytes(entries[:1]))
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), full_bytes, "drawing failed to restore missing tail row under rollback")
            # Corrupt drawing registry with trusted record -> recovers
            (root / drawing_registry.REGISTRY_PATH).write_bytes(b"{corrupt-drw")
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), full_bytes)

        # 3c) Corrupted record, wrong-object record, wrong-chain record, forged caller events -> fail-closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec_path = root / RECORD_RELS["plan"]
            good_rec = rec_path.read_bytes()
            good_proj = (root / "docs/plan.milestones.json").read_bytes()

            # Corrupt record JSON -> fail-closed, preserves files
            rec_path.write_bytes(b"{bad-record")
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual(rec_path.read_bytes(), b"{bad-record")
            self.assertEqual((root / "docs/plan.milestones.json").read_bytes(), good_proj)

            # Wrong object (kind=prd copied to plan record) -> fail-closed
            wrong_obj = json.loads(good_rec)
            wrong_obj["kind"] = "prd"
            rec_path.write_bytes(canonical_bytes(wrong_obj) + b"\n")
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)

            # Wrong chain (different endpoint hash) -> fail-closed
            wrong_chain = json.loads(good_rec)
            wrong_chain["endpoint"]["hash"] = "f" * 64
            rec_path.write_bytes(canonical_bytes(wrong_chain) + b"\n")
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)

            # Restore good record; forged caller events -> fail-closed
            rec_path.write_bytes(good_rec)
            forged = copy.deepcopy(e1)
            forged["hash"] = "0" * 64
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [forged], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)

    def test_04_crash_breakpoints_across_prepared_and_every_target_including_drawing_three_targets(self) -> None:
        """Inject crash at prepared record and every target replace; verify idempotent retry + snapshot tamper fail-closed."""
        # 4a) PLAN: crash after prepared (before plan.milestones.json) and crash after plan.milestones.json (before committed)
        for fail_on in ("plan.milestones.json", ".plan-publication.json:committed"):
            with self.subTest(kind="plan", fail_on=fail_on), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                ledger = Ledger(root)
                e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
                e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
                real_replace = os.replace
                fired = {"n": 0}

                def crash_replace(src, dst):
                    dst_p = Path(dst)
                    if fail_on == "plan.milestones.json" and dst_p.name == "plan.milestones.json" and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError("injected crash before plan replace")
                    if fail_on == ".plan-publication.json:committed" and dst_p.name == ".plan-publication.json":
                        data = json.loads(Path(src).read_text(encoding="utf-8"))
                        if data.get("state") == "committed" and fired["n"] == 0:
                            fired["n"] += 1
                            raise OSError("injected crash before committed record")
                    return real_replace(src, dst)

                with mock.patch("os.replace", side_effect=crash_replace):
                    with self.assertRaises(OSError):
                        plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(fired["n"], 1)
                self.assertEqual(_read_record(root, "plan")["state"], "prepared")
                self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])

                # Immutable snapshot tamper during prepared recovery MUST fail closed
                snap2 = plan_inputs.plan_snapshot_path(root, 2)
                good_snap = snap2.read_bytes()
                snap2.write_bytes(b'{"tampered": true}\n')
                with self.assertRaises(LedgerError):
                    plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(_read_record(root, "plan")["state"], "prepared")
                snap2.write_bytes(good_snap)

                # Retry completes cleanly and commits
                plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(_read_record(root, "plan")["state"], "committed")
                self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")

        # 4b) DRAWING: all 4 breakpoints (before archive, before REGISTRY.json, before OWNERS.json, before committed)
        for target_break in ("DRW-9250.rev2.md", "REGISTRY.json", "OWNERS.json", ".projection-publication.json:committed"):
            with self.subTest(kind="drawing", fail_on=target_break), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                ledger = Ledger(root)
                arch1 = b"# DRW-9250 rev1 archive\n"
                arch2 = b"# DRW-9250 rev2 archive\n"
                e1, _ = _append_drawing(root, ledger, 1, T1, owners=[{"path": "src/codist/o1.py", "owner": "DRW-9250/T01", "reason": "r1"}], archive_bytes=arch1)
                drawing_archive.publish_drawing_projections(
                    root, [e1], target_id="DRW-9250", target_rev=1,
                    rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                    min_cutoff=T1, read_clock=lambda: T1,
                )
                e2, _ = _append_drawing(root, ledger, 2, T2, owners=[{"path": "src/codist/o2.py", "owner": "DRW-9250/T01", "reason": "r2"}], archive_bytes=arch2)
                # Delete rev2 archive to exercise replay restoring archive + REGISTRY + OWNERS across all 3 targets!
                arch2_path = root / drawing_archive.ARCHIVE_DIR / "DRW-9250.rev2.md"
                arch2_path.unlink()
                real_replace = os.replace
                fired = {"n": 0}

                def crash_drw(src, dst):
                    dst_p = Path(dst)
                    if target_break == ".projection-publication.json:committed" and dst_p.name == ".projection-publication.json":
                        if json.loads(Path(src).read_text(encoding="utf-8")).get("state") == "committed" and fired["n"] == 0:
                            fired["n"] += 1
                            raise OSError("injected crash before drawing committed")
                    elif dst_p.name == target_break and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError(f"injected crash on {target_break}")
                    return real_replace(src, dst)

                with mock.patch("os.replace", side_effect=crash_drw):
                    with self.assertRaises(OSError):
                        drawing_archive.publish_drawing_projections(
                            root, [e1, e2], target_id="DRW-9250", target_rev=2,
                            archive_source=arch2, replayed=True,
                            rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                            min_cutoff=T2, read_clock=lambda: T2,
                        )
                self.assertEqual(fired["n"], 1)
                prep_rec = _read_record(root, "drawing")
                self.assertEqual(prep_rec["state"], "prepared")
                self.assertEqual(prep_rec["endpoint"]["seq"], e2["seq"])
                target_paths = [t["path"] for t in prep_rec["targets"]]
                self.assertIn("drawings/REGISTRY.json", target_paths)
                self.assertIn("OWNERS.json", target_paths)
                self.assertIn("drawings/archive/DRW-9250.rev2.md", target_paths)

                # Retry completes cleanly and skips already-written targets
                replaces_on_retry: list[str] = []

                def spy_retry(src, dst):
                    replaces_on_retry.append(Path(dst).name)
                    return real_replace(src, dst)

                with mock.patch("os.replace", side_effect=spy_retry):
                    drawing_archive.publish_drawing_projections(
                        root, [e1, e2], target_id="DRW-9250", target_rev=2,
                        archive_source=arch2, replayed=True,
                        rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                        min_cutoff=T2, read_clock=lambda: T2,
                    )
                self.assertEqual(_read_record(root, "drawing")["state"], "committed")
                self.assertEqual(arch2_path.read_bytes(), arch2)
                self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])
                owners_paths = {row["path"] for row in json.loads((root / "OWNERS.json").read_text(encoding="utf-8"))["entries"]}
                self.assertEqual(owners_paths, {"src/codist/o1.py", "src/codist/o2.py"})
                if target_break == "OWNERS.json":
                    self.assertNotIn("DRW-9250.rev2.md", replaces_on_retry)
                    self.assertNotIn("REGISTRY.json", replaces_on_retry)
                    self.assertIn("OWNERS.json", replaces_on_retry)
                elif target_break == ".projection-publication.json:committed":
                    self.assertNotIn("DRW-9250.rev2.md", replaces_on_retry)
                    self.assertNotIn("REGISTRY.json", replaces_on_retry)
                    self.assertNotIn("OWNERS.json", replaces_on_retry)

    def test_05_first_migration_bootstrap_ambiguity_and_missing_both_rollback_fail_closed(self) -> None:
        """First migration unique bootstrap, ambiguous A->B->A/tail-loss/corrupt fail-closed, and missing-both+rollback fail-closed."""
        # 5a) Legacy PLAN A->B->A without record: stale rev2 MUST fail-closed and preserve file; full view rev3 recovers!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            plan_a = _make_plan("MA", "REQ-001")
            plan_b = _make_plan("MB", "REQ-002")
            e1 = _append_plan(root, ledger, 1, plan_a, T1)
            e2 = _append_plan(root, ledger, 2, plan_b, T2)
            t3 = datetime(2026, 12, 10, 10, 8, 0, tzinfo=UTC)
            e3 = _append_plan(root, ledger, 3, plan_a, t3)
            # Legacy repo: docs/plan.milestones.json has A, NO .plan-publication.json
            (root / "docs/plan.milestones.json").write_bytes(plan_inputs.plan_bytes(plan_a))
            before_bytes = (root / "docs/plan.milestones.json").read_bytes()
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual((root / "docs/plan.milestones.json").read_bytes(), before_bytes, "ambiguous A->B->A must preserve file")
            self.assertFalse((root / RECORD_RELS["plan"]).exists())
            # Fresh visible view covering seq 3 recovers and persists record
            plan_inputs.publish_plan_from_events(root, [e1, e2, e3], target_rev=3, min_cutoff=t3, read_clock=lambda: t3)
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e3["seq"])

        # 5b) Legacy PRD registry missing tail row without record: stale rev1 MUST fail-closed; full rev2 recovers!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T2)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            # Simulate legacy repo without record + missing tail row (only rev1 on disk)
            entries = prd_registry.load_registry(root)
            (root / RECORD_RELS["prd"]).unlink()
            partial = canonical_bytes({"schema": prd_registry.REGISTRY_SCHEMA, "entries": entries[:1]}) + b"\n"
            (root / prd_registry.REGISTRY_PATH).write_bytes(partial)
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), partial)
            # Full visible view covers seq 2 -> recovers cleanly
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual([r["revision"] for r in prd_registry.load_registry(root)], [1, 2])
            self.assertEqual(_read_record(root, "prd")["endpoint"]["seq"], e2["seq"])

        # 5c) Legacy corrupted projection without record -> ALWAYS fail-closed and preserve suspicious file
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            (root / prd_registry.REGISTRY_PATH).write_bytes(b"{corrupt-legacy")
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual((root / prd_registry.REGISTRY_PATH).read_bytes(), b"{corrupt-legacy")

        # 5d) Both projection AND record missing + clock rollback -> fail-closed across ALL 4 kinds; fresh view recovers!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            (root / "docs/plan.milestones.json").unlink()
            (root / RECORD_RELS["plan"]).unlink()
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / "docs/plan.milestones.json").exists())
            self.assertFalse((root / RECORD_RELS["plan"]).exists())
            # Fresh visible view covering seq 2 recovers cleanly
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")

        # 5e) Clean cold start (empty root, P=0) succeeds for explicit rebuilds
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            res = arch_register.rebuild_file(root)
            self.assertTrue(res["ok"], res)
            self.assertEqual(_read_record(root, "arch")["endpoint"], {"seq": 0, "hash": None})

    def test_06_cross_process_lock_domain_independent_of_temp_and_no_repo_lock_files(self) -> None:
        """Two processes with DIFFERENT TEMP/TMP must contend on the exact same sidecar lock and leave no repo .lock."""
        child_code = (
            "import sys, time\n"
            "from pathlib import Path\n"
            "from codist import drawing_archive\n"
            "lock_target = Path(sys.argv[1])\n"
            "marker = Path(sys.argv[2])\n"
            "with drawing_archive.sidecar_lock(lock_target):\n"
            "    marker.write_text('held', encoding='utf-8')\n"
            "    time.sleep(30)\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "docs").mkdir()
            temp_a = root / "_temp_a"
            temp_b = root / "_temp_b"
            temp_a.mkdir()
            temp_b.mkdir()
            lock_target = root / "docs" / ".lock"
            marker = root / "held.marker"
            env_a = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "TEMP": str(temp_a), "TMP": str(temp_a), "TMPDIR": str(temp_a)}
            proc = subprocess.Popen(
                [sys.executable, "-X", "utf8", "-B", "-c", child_code, str(lock_target), str(marker)],
                cwd=ROOT, env=env_a, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
            )
            try:
                for _ in range(100):
                    if marker.is_file():
                        break
                    if proc.poll() is not None:
                        self.fail(f"lock holder exited early: {proc.stderr.read() if proc.stderr else ''}")
                    import time as _t
                    _t.sleep(0.05)
                else:
                    self.fail("lock holder did not acquire lock in time")
                # Now run second process with DIFFERENT TEMP/TMP trying to acquire SAME lock (with short delays)
                probe_code = (
                    "import sys\n"
                    "from pathlib import Path\n"
                    "from codist import drawing_archive\n"
                    "from codist.ledger_core import LedgerBusy\n"
                    "for mod_name in ('codist.projection_lock', 'codist.projection_publication'):\n"
                    "    mod = sys.modules.get(mod_name)\n"
                    "    if mod is not None and hasattr(mod, '_SIDECAR_DELAYS'): mod._SIDECAR_DELAYS = (0.01,)\n"
                    "if hasattr(drawing_archive, '_SIDECAR_DELAYS'): drawing_archive._SIDECAR_DELAYS = (0.01,)\n"
                    "try:\n"
                    "    with drawing_archive.sidecar_lock(Path(sys.argv[1])):\n"
                    "        print('ACQUIRED')\n"
                    "except LedgerBusy:\n"
                    "    print('BUSY')\n"
                )
                env_b = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "TEMP": str(temp_b), "TMP": str(temp_b), "TMPDIR": str(temp_b)}
                res = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", "-c", probe_code, str(lock_target)],
                    cwd=ROOT, env=env_b, capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(res.stdout.strip(), "BUSY", f"different TEMP/TMP bypassed lock domain: {res.stdout!r}")
                self.assertFalse(lock_target.exists(), "sidecar_lock must not leave .lock inside repository")
            finally:
                proc.terminate()
                proc.wait(timeout=10)
                if proc.stderr is not None:
                    proc.stderr.close()

    def test_07_real_repository_isolated_first_migration_bootstrap_all_four_kinds(self) -> None:
        """Isolated copy of real repository cleanly bootstraps all 4 publication records from verified ledger + projections."""
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp).resolve()
            shutil.copytree(ROOT / "ledger", iso / "ledger")
            shutil.copytree(ROOT / "docs", iso / "docs")
            shutil.copytree(ROOT / "prd", iso / "prd")
            shutil.copytree(ROOT / "arch", iso / "arch")
            shutil.copytree(ROOT / "drawings", iso / "drawings")
            shutil.copy2(ROOT / "OWNERS.json", iso / "OWNERS.json")

            physical = Ledger(iso).verified_events()
            now = clock.utc_now()
            visible = ledger_time_view.visible_prefix(physical, now)
            genesis = physical[0]["hash"]

            # 1) PLAN bootstrap (rev43 / seq 2023)
            plan_before = (iso / "docs/plan.milestones.json").read_bytes()
            plan_inputs.publish_plan_from_events(iso, visible, target_rev=43, min_cutoff=now, read_clock=lambda: now)
            self.assertEqual((iso / "docs/plan.milestones.json").read_bytes(), plan_before)
            plan_rec = _read_record(iso, "plan")
            self.assertEqual(plan_rec["state"], "committed")
            self.assertEqual(plan_rec["chain"]["genesis_hash"], genesis)
            self.assertEqual(plan_rec["previous"]["seq"], 2023)
            self.assertEqual(plan_rec["endpoint"]["seq"], 2023)

            # 2) PRD bootstrap (rev54 / seq 2021)
            prd_before = (iso / prd_registry.REGISTRY_PATH).read_bytes()
            prd_registry.rebuild_registry_from_events(iso, visible, target_id="PRD-0001", target_rev=54, min_cutoff=now, read_clock=lambda: now)
            self.assertEqual((iso / prd_registry.REGISTRY_PATH).read_bytes(), prd_before)
            prd_rec = _read_record(iso, "prd")
            self.assertEqual(prd_rec["state"], "committed")
            self.assertEqual(prd_rec["previous"]["seq"], 2021)
            self.assertEqual(prd_rec["endpoint"]["seq"], 2021)

            # 3) ARCH bootstrap (rev76 / seq 2022)
            arch_before = (iso / arch_snapshot.REGISTRY).read_bytes()
            with mock.patch.object(clock, "utc_now", return_value=now):
                arch_res = arch_register.rebuild_file(iso)
            self.assertTrue(arch_res["ok"], arch_res)
            self.assertEqual((iso / arch_snapshot.REGISTRY).read_bytes(), arch_before)
            arch_rec = _read_record(iso, "arch")
            self.assertEqual(arch_rec["state"], "committed")
            self.assertEqual(arch_rec["previous"]["seq"], 2022)
            self.assertEqual(arch_rec["endpoint"]["seq"], 2022)

            # 4) DRAWING bootstrap (DRW-0065 rev1 / seq 2026) via explicit drawing registry rebuild
            drw_before = (iso / drawing_registry.REGISTRY_PATH).read_bytes()
            code, out, err = _run_drawing_cli("registry", "rebuild", "--root", str(iso))
            self.assertEqual(code, 0, (out, err))
            self.assertEqual((iso / drawing_registry.REGISTRY_PATH).read_bytes(), drw_before)
            drw_rec = _read_record(iso, "drawing")
            self.assertEqual(drw_rec["state"], "committed")
            self.assertEqual(drw_rec["previous"]["seq"], 2026)
            self.assertEqual(drw_rec["endpoint"]["seq"], 2026)

    def test_08_prd_arch_crash_breakpoints_drawing_rebuild_prepared_recovery_and_all_four_missing_both(self) -> None:
        """PRD/ARCH prepared+target crash breakpoints, drawing rebuild recovering prepared OWNERS, repeat-publish zero-rewrite, and missing-both+rollback across PRD/ARCH/drawing."""
        # 8a) PRD prepared & committed breakpoints + snapshot tamper fail-closed
        for fail_on in ("REGISTRY.json", ".registration-publication.json:committed"):
            with self.subTest(kind="prd", fail_on=fail_on), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                ledger = Ledger(root)
                e1 = _append_prd(root, ledger, 1, T1)
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
                e2 = _append_prd(root, ledger, 2, T2)
                real_replace = os.replace
                fired = {"n": 0}

                def crash_prd(src, dst):
                    dst_p = Path(dst)
                    if fail_on == "REGISTRY.json" and dst_p.name == "REGISTRY.json" and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError("injected crash before prd REGISTRY replace")
                    if fail_on == ".registration-publication.json:committed" and dst_p.name == ".registration-publication.json":
                        if json.loads(Path(src).read_text(encoding="utf-8")).get("state") == "committed" and fired["n"] == 0:
                            fired["n"] += 1
                            raise OSError("injected crash before prd committed")
                    return real_replace(src, dst)

                with mock.patch("os.replace", side_effect=crash_prd):
                    with self.assertRaises(OSError):
                        prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(fired["n"], 1)
                self.assertEqual(_read_record(root, "prd")["state"], "prepared")
                prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(_read_record(root, "prd")["state"], "committed")
                self.assertEqual([r["revision"] for r in prd_registry.load_registry(root)], [1, 2])
                # Repeat publish is byte-identical and executes zero target replaces
                replaces: list[str] = []
                with mock.patch("os.replace", side_effect=lambda s, d: (replaces.append(Path(d).name), real_replace(s, d))[1]):
                    prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(replaces, [], f"repeat publish rewrote unchanged target/record: {replaces}")

        # 8b) ARCH prepared & committed breakpoints + immutable snapshot tamper fail-closed
        for fail_on in ("REGISTRY.json", ".registration-publication.json:committed"):
            with self.subTest(kind="arch", fail_on=fail_on), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                ledger = Ledger(root)
                e1 = _append_arch(root, ledger, 1, T1)
                self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)["ok"])
                e2 = _append_arch(root, ledger, 2, T2)
                real_replace = os.replace
                fired = {"n": 0}

                def crash_arch(src, dst):
                    dst_p = Path(dst)
                    if fail_on == "REGISTRY.json" and dst_p.name == "REGISTRY.json" and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError("injected crash before arch REGISTRY replace")
                    if fail_on == ".registration-publication.json:committed" and dst_p.name == ".registration-publication.json":
                        if json.loads(Path(src).read_text(encoding="utf-8")).get("state") == "committed" and fired["n"] == 0:
                            fired["n"] += 1
                            raise OSError("injected crash before arch committed")
                    return real_replace(src, dst)

                with mock.patch("os.replace", side_effect=crash_arch):
                    with self.assertRaises(OSError):
                        arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)
                self.assertEqual(fired["n"], 1)
                self.assertEqual(_read_record(root, "arch")["state"], "prepared")
                # Tampered ARCH snapshot during prepared recovery fails closed
                snap2 = arch_snapshot.snapshot_path(root, "ARCH-0001", 2)
                good_snap = snap2.read_bytes()
                snap2.write_bytes(b"# tampered\n")
                tampered_res = arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)
                self.assertFalse(tampered_res["ok"])
                self.assertEqual(_read_record(root, "arch")["state"], "prepared")
                snap2.write_bytes(good_snap)
                self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)["ok"])
                self.assertEqual(_read_record(root, "arch")["state"], "committed")
                self.assertEqual([a["revision"] for a in arch_snapshot.load_registry(root)["archs"]], [1, 2])

        # 8c) Explicit drawing registry rebuild recovers interrupted prepared OWNERS.json before committing
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1, owners=[{"path": "src/codist/x1.py", "owner": "DRW-9250/T01", "reason": "r1"}])
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            e2, _ = _append_drawing(root, ledger, 2, T2, owners=[{"path": "src/codist/x2.py", "owner": "DRW-9250/T01", "reason": "r2"}])
            real_replace = os.replace
            fired = {"n": 0}

            def crash_owners(src, dst):
                if Path(dst).name == "OWNERS.json" and fired["n"] == 0:
                    fired["n"] += 1
                    raise OSError("crash before OWNERS")
                return real_replace(src, dst)

            with mock.patch("os.replace", side_effect=crash_owners):
                with self.assertRaises(OSError):
                    drawing_archive.publish_drawing_projections(
                        root, [e1, e2], target_id="DRW-9250", target_rev=2,
                        rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                        min_cutoff=T2, read_clock=lambda: T2,
                    )
            self.assertEqual(_read_record(root, "drawing")["state"], "prepared")
            with mock.patch.object(clock, "utc_now", return_value=T2):
                code, out, err = _run_drawing_cli("registry", "rebuild", "--root", str(root))
            self.assertEqual(code, 0, (out, err))
            self.assertEqual(_read_record(root, "drawing")["state"], "committed")
            owners_paths = {row["path"] for row in json.loads((root / "OWNERS.json").read_text(encoding="utf-8"))["entries"]}
            self.assertEqual(owners_paths, {"src/codist/x1.py", "src/codist/x2.py"})

        # 8d) Missing BOTH projection and record + clock rollback -> fail-closed for PRD, ARCH, drawing too
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T2)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            (root / prd_registry.REGISTRY_PATH).unlink()
            (root / RECORD_RELS["prd"]).unlink()
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / prd_registry.REGISTRY_PATH).exists())
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual([r["revision"] for r in prd_registry.load_registry(root)], [1, 2])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            e2 = _append_arch(root, ledger, 2, T2)
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)["ok"])
            (root / arch_snapshot.REGISTRY).unlink()
            (root / RECORD_RELS["arch"]).unlink()
            bad = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse(bad["ok"])
            self.assertFalse((root / arch_snapshot.REGISTRY).exists())
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2)["ok"])
            self.assertEqual([a["revision"] for a in arch_snapshot.load_registry(root)["archs"]], [1, 2])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            e2, _ = _append_drawing(root, ledger, 2, T2)
            drawing_archive.publish_drawing_projections(root, [e1, e2], target_id="DRW-9250", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            (root / drawing_registry.REGISTRY_PATH).unlink()
            (root / RECORD_RELS["drawing"]).unlink()
            with self.assertRaises(LedgerError):
                drawing_archive.publish_drawing_projections(root, [e1], target_id="DRW-9250", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
            drawing_archive.publish_drawing_projections(root, [e1, e2], target_id="DRW-9250", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])

    def test_09_end_to_end_hidden_defer_conflict_zero_record_tampered_committed_and_rebuild_race(self) -> None:
        """End-to-end hidden/deferred/conflict zero record, tampered committed target sha refusal, and slow drawing rebuild vs Phase C race."""
        t_barrier = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
        t_visible = datetime(2026, 12, 10, 13, 0, 0, tzinfo=UTC)

        # 9a) PRD hidden write -> deferred hidden -> conflict -> zero projection AND zero publication record; visible replay publishes cleanly
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            ledger.append(
                "task.accepted", {"role": "supervisor", "id": "fx"},
                {"kind": "task", "id": "DRW-0099/T99", "rev": 1}, {"drawing_id": "DRW-0099", "task_id": "T99"},
                at=t_barrier.isoformat(),
            )
            blk = prd_support.signed_sample()
            blk["confirmation"]["at"] = T1.isoformat()
            p = root / "prd" / "PRD-0001.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(prd_support.sample_markdown(blk), encoding="utf-8", newline="\n")
            with mock.patch.object(clock, "utc_now", return_value=T1):
                with self.assertRaises(LedgerBusy):
                    prd.register_file(p, root=root, today=T1.date())
                self.assertFalse((root / prd_registry.REGISTRY_PATH).exists())
                self.assertFalse((root / RECORD_RELS["prd"]).exists())
                with self.assertRaises(LedgerBusy):
                    prd.register_file(p, root=root, today=T1.date())
                self.assertFalse((root / RECORD_RELS["prd"]).exists())
                alt = copy.deepcopy(blk)
                alt["title"] = "conflict title"
                p_alt = root / "prd" / "PRD-0001.alt.md"
                p_alt.write_text(prd_support.sample_markdown(alt), encoding="utf-8", newline="\n")
                conf = prd.register_file(p_alt, root=root, today=T1.date())
                self.assertFalse(conf["ok"])
                self.assertFalse((root / RECORD_RELS["prd"]).exists())
            before_count = len(ledger.verified_events())
            with mock.patch.object(clock, "utc_now", return_value=t_visible):
                ok = prd.register_file(p, root=root, today=t_visible.date())
            self.assertTrue(ok["ok"], ok)
            self.assertTrue(ok["already"])
            self.assertEqual(len(ledger.verified_events()), before_count, "visible replay must append 0 events")
            self.assertEqual(_read_record(root, "prd")["state"], "committed")

        # 9b) Tampered committed publication record target/snapshot SHA-256 -> fail-closed
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec_path = root / RECORD_RELS["plan"]
            good = json.loads(rec_path.read_text(encoding="utf-8"))
            bad_target = copy.deepcopy(good)
            bad_target["targets"][0]["sha256"] = "e" * 64
            rec_path.write_bytes(canonical_bytes(bad_target) + b"\n")
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            bad_snap = copy.deepcopy(good)
            bad_snap["input"]["snapshots"][0]["sha256"] = "d" * 64
            rec_path.write_bytes(canonical_bytes(bad_snap) + b"\n")
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)

        # 9c) Slow drawing registry rebuild (snapshotted W=seq1 before sidecar_lock) interleaved with Phase C rev2 -> preserves rev2!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            e2, _ = _append_drawing(root, ledger, 2, T2)
            drawing_archive.publish_drawing_projections(
                root, [e1, e2], target_id="DRW-9250", target_rev=2,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T2, read_clock=lambda: T2,
            )
            # Stale explicit rebuild carrying W=[e1] (as if it finished Step 1 before Phase C rev2 ran)
            entries, blocking, changed = drawing_archive.rebuild_drawing_registry(
                root, [e1], min_cutoff=T1, read_clock=lambda: T1,
                recover_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
            )
            self.assertEqual(blocking, [])
            self.assertFalse(changed)
            self.assertEqual([e["revision"] for e in entries], [1, 2])
            self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])


class ProjectionPublicationR27ToR32Test(unittest.TestCase):
    """R-27 to R-32 targeted regression tests (red-before-green)."""

    def test_r27_drawing_rebuild_must_not_advance_shared_endpoint_without_owners(self) -> None:
        """R-27: drawing explicit rebuild without prior record must publish OWNERS or fail-closed; stale rev1 never first-publishes rev2 OWNERS."""
        # Case 1: CLI drawing registry rebuild with rev1/rev2 owners -> publishes BOTH REGISTRY and OWNERS before endpoint rev2; stale rev1 preserves rev2.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1, owners=[{"path": "src/codist/r27_a.py", "owner": "DRW-9250/T01", "reason": "r1"}])
            e2, _ = _append_drawing(root, ledger, 2, T2, owners=[{"path": "src/codist/r27_b.py", "owner": "DRW-9250/T01", "reason": "r2"}])
            self.assertFalse((root / "OWNERS.json").exists())
            with mock.patch.object(clock, "utc_now", return_value=T2):
                code, out, err = _run_drawing_cli("registry", "rebuild", "--root", str(root))
            self.assertEqual(code, 0, (out, err))
            self.assertTrue((root / "OWNERS.json").is_file(), "explicit drawing rebuild must publish OWNERS.json before committing endpoint rev2")
            rec = _read_record(root, "drawing")
            self.assertEqual(rec["endpoint"]["seq"], e2["seq"])
            self.assertIn("OWNERS.json", [t["path"] for t in rec["targets"]])
            owners_after_rebuild = (root / "OWNERS.json").read_bytes()
            reg_after_rebuild = (root / drawing_registry.REGISTRY_PATH).read_bytes()
            owners_paths = {row["path"] for row in json.loads(owners_after_rebuild.decode("utf-8"))["entries"]}
            self.assertEqual(owners_paths, {"src/codist/r27_a.py", "src/codist/r27_b.py"})

            # Rollback clock to T1 and execute stale Phase C rev1 -> must NOT regress REGISTRY or OWNERS
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            self.assertEqual((root / drawing_registry.REGISTRY_PATH).read_bytes(), reg_after_rebuild)
            self.assertEqual((root / "OWNERS.json").read_bytes(), owners_after_rebuild)

        # Case 2: Direct rebuild_drawing_registry WITHOUT recover_owners_fn when blocks declare owners -> MUST fail-closed and NOT advance REGISTRY/record!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1, owners=[{"path": "src/codist/r27_a.py", "owner": "DRW-9250/T01", "reason": "r1"}])
            e2, _ = _append_drawing(root, ledger, 2, T2, owners=[{"path": "src/codist/r27_b.py", "owner": "DRW-9250/T01", "reason": "r2"}])
            with self.assertRaises(LedgerError):
                drawing_archive.rebuild_drawing_registry(root, [e1, e2], min_cutoff=T2, read_clock=lambda: T2, recover_owners_fn=None)
            self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
            self.assertFalse((root / RECORD_RELS["drawing"]).exists())
            self.assertFalse((root / "OWNERS.json").exists())

        # Case 3: Direct rebuild_drawing_registry WITHOUT recover_owners_fn when existing non-empty OWNERS.json exists -> MUST fail-closed!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            (root / "OWNERS.json").write_bytes(canonical_bytes({
                "schema": "codist/owners@1",
                "entries": [{"path": "src/codist/old.py", "owner": "DRW-9250/T01", "reason": "existing"}],
            }) + b"\n")
            with self.assertRaises(LedgerError):
                drawing_archive.rebuild_drawing_registry(root, [e1], min_cutoff=T1, read_clock=lambda: T1, recover_owners_fn=None)
            self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
            self.assertFalse((root / RECORD_RELS["drawing"]).exists())

    def test_r28_prepared_and_committed_manifests_verified_at_old_endpoint_including_arch(self) -> None:
        """R-28: tampered prepared + new endpoint and tampered ARCH committed + same endpoint fail-closed; valid recovery/repair still works."""
        # 28a) Tampered PLAN prepared record + NEW endpoint (rev2 > rev1) -> MUST fail-closed and preserve tampered record!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            real_replace = os.replace
            fired = {"n": 0}

            def crash_before_plan(src, dst):
                if Path(dst).name == "plan.milestones.json" and fired["n"] == 0:
                    fired["n"] += 1
                    raise OSError("crash before rev1 plan")
                return real_replace(src, dst)

            with mock.patch("os.replace", side_effect=crash_before_plan):
                with self.assertRaises(OSError):
                    plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec_path = root / RECORD_RELS["plan"]
            prep = json.loads(rec_path.read_text(encoding="utf-8"))
            self.assertEqual(prep["state"], "prepared")
            tampered = copy.deepcopy(prep)
            tampered["targets"][0]["sha256"] = "e" * 64
            tampered_bytes = canonical_bytes(tampered) + b"\n"
            rec_path.write_bytes(tampered_bytes)

            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(rec_path.read_bytes(), tampered_bytes, "tampered prepared record must be preserved on refusal")
            self.assertFalse((root / "docs/plan.milestones.json").exists())

        # 28b) Untampered PLAN prepared record interrupted before target replace + NEW endpoint -> MUST reject until recovered at old endpoint!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            real_replace = os.replace
            fired = {"n": 0}

            def crash_before_plan2(src, dst):
                if Path(dst).name == "plan.milestones.json" and fired["n"] == 0:
                    fired["n"] += 1
                    raise OSError("crash before rev1 target")
                return real_replace(src, dst)

            with mock.patch("os.replace", side_effect=crash_before_plan2):
                with self.assertRaises(OSError):
                    plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec_path = root / RECORD_RELS["plan"]
            prep_bytes = rec_path.read_bytes()
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(rec_path.read_bytes(), prep_bytes)
            # Recover at old endpoint rev1 first -> succeeds, then advance to rev2 -> succeeds!
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual(_read_record(root, "plan")["state"], "committed")
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")

        # 28c) Tampered ARCH committed record + SAME endpoint -> MUST fail-closed and preserve tampered record!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)["ok"])
            rec_path = root / RECORD_RELS["arch"]
            reg_before = (root / arch_snapshot.REGISTRY).read_bytes()
            good = json.loads(rec_path.read_text(encoding="utf-8"))
            tampered = copy.deepcopy(good)
            tampered["targets"][0]["sha256"] = "e" * 64
            tampered_bytes = canonical_bytes(tampered) + b"\n"
            rec_path.write_bytes(tampered_bytes)

            bad = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse(bad["ok"], f"ARCH tampered committed record must fail-closed: {bad}")
            self.assertEqual(rec_path.read_bytes(), tampered_bytes, "tampered ARCH committed record must be preserved")
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), reg_before)

            # Restore valid record, corrupt ARCH projection -> MUST still repair corrupted projection!
            rec_path.write_bytes(canonical_bytes(good) + b"\n")
            (root / arch_snapshot.REGISTRY).write_bytes(b"{corrupt-arch")
            repaired = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertTrue(repaired["ok"], repaired)
            self.assertEqual((root / arch_snapshot.REGISTRY).read_bytes(), reg_before)

        # 28d) Untampered prepared record interrupted AFTER all old targets landed (right before committed) -> advancing completes old committed first then advances!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            real_replace = os.replace
            seen_rec_replaces = {"n": 0}

            def crash_before_committed(src, dst):
                if Path(dst).name == ".plan-publication.json":
                    seen_rec_replaces["n"] += 1
                    if seen_rec_replaces["n"] == 2:
                        raise OSError("crash right before rev1 committed")
                return real_replace(src, dst)

            with mock.patch("os.replace", side_effect=crash_before_committed):
                with self.assertRaises(OSError):
                    plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual(_read_record(root, "plan")["state"], "prepared")
            self.assertTrue((root / "docs/plan.milestones.json").is_file())
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(_read_record(root, "plan")["state"], "committed")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")

        # 28e) Dual-tamper: BOTH prepared targets sha256 AND on-disk projection altered to match fake bytes + NEW endpoint -> MUST still fail-closed!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec_path = root / RECORD_RELS["plan"]
            fake_bytes = b'{"milestones":[{"id":"EVIL"}]}\n'
            (root / "docs/plan.milestones.json").write_bytes(fake_bytes)
            dual = json.loads(rec_path.read_text(encoding="utf-8"))
            dual["state"] = "prepared"
            dual["targets"][0]["sha256"] = sha256_hex(fake_bytes)
            dual_bytes = canonical_bytes(dual) + b"\n"
            rec_path.write_bytes(dual_bytes)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T2)
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            self.assertEqual(rec_path.read_bytes(), dual_bytes)
            self.assertEqual((root / "docs/plan.milestones.json").read_bytes(), fake_bytes)

    def test_r29_arch_register_and_rebuild_share_target_builder_and_recover_cross_entrypoint(self) -> None:
        """R-29: ARCH register replay and explicit rebuild produce identical bytes (including baseline orphans) and recover each other's prepared records."""
        for first_entry, second_entry in (("rebuild", "register"), ("register", "rebuild")):
            with self.subTest(first=first_entry, second=second_entry), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                dcs.write_prd_registry(root)
                dcs.write_clock_sources(root)
                blk1 = dcs.arch_block()
                txt1 = dcs.arch_markdown(blk1)
                arch_path = root / "arch" / "ARCH-0001.md"
                arch_path.parent.mkdir(parents=True, exist_ok=True)
                arch_path.write_text(txt1, encoding="utf-8", newline="\n")

                # Register rev1 first at T1 so committed P=rev1 exists on disk
                with mock.patch.object(clock, "utc_now", return_value=T1):
                    r1 = arch_register.register_file(arch_path, root, require_review_record=False)
                self.assertTrue(r1["ok"], r1)

                # Prepare rev2 candidate + unreferenced baseline orphan + hidden future rev3 baseline/snapshot
                blk2 = copy.deepcopy(blk1)
                blk2["revision"] = 2
                txt2 = dcs.arch_markdown(blk2) + "\n<!-- r29 rev 2 -->\n"
                arch_path.write_text(txt2, encoding="utf-8", newline="\n")
                baselines = root / "arch" / "ratchet-baselines"
                baselines.mkdir(parents=True, exist_ok=True)
                (baselines / "ARCH-0001.rev99.json").write_text("{}\n", encoding="utf-8", newline="\n")

                real_replace = os.replace
                fired = {"n": 0}

                def crash_before_arch_reg(src, dst):
                    if Path(dst).name == "REGISTRY.json" and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError("crash after prepared before arch REGISTRY.json")
                    return real_replace(src, dst)

                def crash_before_pub_rec(src, dst):
                    if Path(dst).name == ".registration-publication.json" and fired["n"] == 0:
                        fired["n"] += 1
                        raise OSError("crash before rev2 publication record")
                    return real_replace(src, dst)

                if first_entry == "rebuild":
                    # Commit rev2 ledger event cleanly via register_file but interrupt before Phase C writes publication record
                    with mock.patch.object(clock, "utc_now", return_value=T2), mock.patch("os.replace", side_effect=crash_before_pub_rec):
                        interrupted = arch_register.register_file(arch_path, root, require_review_record=False)
                    self.assertFalse(interrupted["ok"], interrupted)
                    self.assertEqual(fired["n"], 1)
                    fired["n"] = 0
                    # Append hidden future ARCH-0002 rev1 snapshot (different arch_id, must not enter orphans or block ARCH-0001 replay)
                    blk_h = dcs.arch_block()
                    blk_h["arch_id"] = "ARCH-0002"
                    blk_h["revision"] = 1
                    txt_h = dcs.arch_markdown(blk_h) + "\n<!-- hidden arch2 -->\n"
                    snap_h = arch_snapshot.write_snapshot(root, "ARCH-0002", 1, txt_h)
                    fixture_append(
                        Ledger(root), "arch.registered", {"role": "validator", "id": "codist.arch"},
                        {"kind": "arch", "id": "ARCH-0002", "rev": 1},
                        arch_snapshot.event_payload(blk_h, arch_schema.content_digest(blk_h), snap_h),
                        at=T3_FUT.isoformat(),
                    )
                    # Explicit rebuild writes prepared for rev2 and crashes before REGISTRY.json
                    with mock.patch.object(clock, "utc_now", return_value=T2), mock.patch("os.replace", side_effect=crash_before_arch_reg):
                        with self.assertRaises(OSError):
                            arch_register.rebuild_file(root)
                else:
                    # register_file commits rev2, writes prepared for rev2, and crashes before REGISTRY.json
                    with mock.patch.object(clock, "utc_now", return_value=T2), mock.patch("os.replace", side_effect=crash_before_arch_reg):
                        interrupted = arch_register.register_file(arch_path, root, require_review_record=False)
                    self.assertFalse(interrupted["ok"], interrupted)
                    # Append hidden future ARCH-0001 rev3 snapshot & baseline (must never enter orphans)
                    _append_arch(root, Ledger(root), 3, T3_FUT)
                    (baselines / "ARCH-0001.rev3.json").write_text("{}\n", encoding="utf-8", newline="\n")

                self.assertEqual(fired["n"], 1)
                prep = _read_record(root, "arch")
                self.assertEqual(prep["state"], "prepared")

                # Recover via the OTHER entrypoint -> must succeed with exact same target SHA-256!
                with mock.patch.object(clock, "utc_now", return_value=T2):
                    if second_entry == "register":
                        rec_res = arch_register.register_file(arch_path, root, require_review_record=False)
                    else:
                        rec_res = arch_register.rebuild_file(root)
                self.assertTrue(rec_res["ok"], f"{first_entry}->{second_entry} cross-entrypoint recovery failed: {rec_res}")
                self.assertEqual(_read_record(root, "arch")["state"], "committed")
                reg_doc = json.loads((root / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))
                self.assertEqual([a["revision"] for a in reg_doc["archs"]], [1, 2])
                self.assertNotIn("orphans", reg_doc, "persisted arch/REGISTRY.json must remain pure ledger-derived")
                dry_rep = arch_register.rebuild_file(root, dry_run=True)
                self.assertIn("ratchet-baselines/ARCH-0001.rev99.json", dry_rep["registry"].get("orphans", []))
                self.assertNotIn("ARCH-0002.rev1.md", reg_doc.get("orphans", []))
                self.assertNotIn("ARCH-0001.rev3.md", reg_doc.get("orphans", []))
                self.assertNotIn("ratchet-baselines/ARCH-0001.rev3.json", reg_doc.get("orphans", []))

    def test_r30_lock_root_ignores_localappdata_xdg_and_temp_overrides(self) -> None:
        """R-30: two processes with different TEMP AND different LOCALAPPDATA/XDG_CACHE_HOME/USERPROFILE/HOME share one lock file and exclude each other."""
        path_probe = (
            "import importlib, sys\n"
            "from pathlib import Path\n"
            "try:\n"
            "    mod = importlib.import_module('codist.projection_lock')\n"
            "except ModuleNotFoundError:\n"
            "    mod = importlib.import_module('codist.projection_publication')\n"
            "print(str(mod.lock_file_for(Path(sys.argv[1]))))\n"
        )
        holder_code = (
            "import sys, time\n"
            "from pathlib import Path\n"
            "from codist import drawing_archive\n"
            "with drawing_archive.sidecar_lock(Path(sys.argv[1])):\n"
            "    Path(sys.argv[2]).write_text('held', encoding='utf-8')\n"
            "    time.sleep(30)\n"
        )
        contender_code = (
            "import importlib, sys\n"
            "from pathlib import Path\n"
            "from codist import drawing_archive\n"
            "from codist.ledger_core import LedgerBusy\n"
            "for name in ('codist.projection_lock', 'codist.projection_publication'):\n"
            "    try:\n"
            "        m = importlib.import_module(name)\n"
            "        if hasattr(m, '_SIDECAR_DELAYS'):\n"
            "            m._SIDECAR_DELAYS = (0.01,)\n"
            "    except ModuleNotFoundError:\n"
            "        pass\n"
            "try:\n"
            "    with drawing_archive.sidecar_lock(Path(sys.argv[1])):\n"
            "        print('ACQUIRED')\n"
            "except LedgerBusy:\n"
            "    print('BUSY')\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "docs").mkdir()
            lock_target = root / "docs" / ".lock"
            marker = root / "held.marker"
            dir_a = root / "env_a"
            dir_b = root / "env_b"
            dir_a.mkdir()
            dir_b.mkdir()
            env_a = {
                **os.environ,
                "PYTHONPATH": str(ROOT / "src"),
                "TEMP": str(dir_a), "TMP": str(dir_a), "TMPDIR": str(dir_a),
                "LOCALAPPDATA": str(dir_a), "XDG_CACHE_HOME": str(dir_a),
                "USERPROFILE": str(dir_a), "HOME": str(dir_a),
            }
            env_b = {
                **os.environ,
                "PYTHONPATH": str(ROOT / "src"),
                "TEMP": str(dir_b), "TMP": str(dir_b), "TMPDIR": str(dir_b),
                "LOCALAPPDATA": str(dir_b), "XDG_CACHE_HOME": str(dir_b),
                "USERPROFILE": str(dir_b), "HOME": str(dir_b),
            }
            pa = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", path_probe, str(lock_target)], cwd=ROOT, env=env_a, capture_output=True, text=True, timeout=15)
            pb = subprocess.run([sys.executable, "-X", "utf8", "-B", "-c", path_probe, str(lock_target)], cwd=ROOT, env=env_b, capture_output=True, text=True, timeout=15)
            self.assertEqual(pa.returncode, 0, pa.stderr)
            self.assertEqual(pb.returncode, 0, pb.stderr)
            self.assertEqual(pa.stdout.strip(), pb.stdout.strip(), f"lock path differed under spoofed env: {pa.stdout.strip()!r} vs {pb.stdout.strip()!r}")
            self.assertFalse(Path(pa.stdout.strip()).is_relative_to(dir_a), f"lock path used spoofed LOCALAPPDATA/XDG: {pa.stdout.strip()}")

            proc = subprocess.Popen(
                [sys.executable, "-X", "utf8", "-B", "-c", holder_code, str(lock_target), str(marker)],
                cwd=ROOT, env=env_a, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
            )
            try:
                for _ in range(100):
                    if marker.is_file():
                        break
                    if proc.poll() is not None:
                        self.fail(f"lock holder exited early: {proc.stderr.read() if proc.stderr else ''}")
                    import time as _t
                    _t.sleep(0.05)
                else:
                    self.fail("lock holder did not acquire lock in time")
                res = subprocess.run(
                    [sys.executable, "-X", "utf8", "-B", "-c", contender_code, str(lock_target)],
                    cwd=ROOT, env=env_b, capture_output=True, text=True, timeout=15,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                self.assertEqual(res.stdout.strip(), "BUSY", f"spoofed LOCALAPPDATA/XDG bypassed cross-process lock: {res.stdout!r}")
                self.assertFalse(lock_target.exists(), "sidecar_lock must not leave .lock inside repository")
            finally:
                proc.terminate()
                proc.wait(timeout=10)
                if proc.stderr is not None:
                    proc.stderr.close()

    def test_r31_double_loss_same_cutoff_stale_w_fails_closed(self) -> None:
        """R-31: when both projection and record are missing, stale W at SAME cutoff T must fail-closed; full W covering all relevant events recovers."""
        # PLAN same-cutoff double loss
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            e2 = _append_plan(root, ledger, 2, _make_plan("M2", "REQ-002"), T1)
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            (root / "docs/plan.milestones.json").unlink()
            (root / RECORD_RELS["plan"]).unlink()
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, [e1], target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / "docs/plan.milestones.json").exists(), "stale W must not write projection on double loss")
            self.assertFalse((root / RECORD_RELS["plan"]).exists(), "stale W must not write record on double loss")
            # Fresh W covering all relevant physical events rebuilds cleanly
            plan_inputs.publish_plan_from_events(root, [e1, e2], target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual(json.loads((root / "docs/plan.milestones.json").read_text(encoding="utf-8"))["milestones"][0]["id"], "M2")
            self.assertEqual(_read_record(root, "plan")["endpoint"]["seq"], e2["seq"])

        # PRD, ARCH, drawing same-cutoff double loss
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T1)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            (root / prd_registry.REGISTRY_PATH).unlink()
            (root / RECORD_RELS["prd"]).unlink()
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / prd_registry.REGISTRY_PATH).exists())
            self.assertFalse((root / RECORD_RELS["prd"]).exists())
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual([r["revision"] for r in prd_registry.load_registry(root)], [1, 2])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_arch(root, ledger, 1, T1)
            e2 = _append_arch(root, ledger, 2, T1)
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T1, read_clock=lambda: T1)["ok"])
            (root / arch_snapshot.REGISTRY).unlink()
            (root / RECORD_RELS["arch"]).unlink()
            bad = arch_snapshot.publish_registry_from_events(root, [e1], min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse(bad["ok"], bad)
            self.assertFalse((root / arch_snapshot.REGISTRY).exists())
            self.assertFalse((root / RECORD_RELS["arch"]).exists())
            self.assertTrue(arch_snapshot.publish_registry_from_events(root, [e1, e2], min_cutoff=T1, read_clock=lambda: T1)["ok"])
            self.assertEqual([a["revision"] for a in arch_snapshot.load_registry(root)["archs"]], [1, 2])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            e2, _ = _append_drawing(root, ledger, 2, T1)
            drawing_archive.publish_drawing_projections(root, [e1, e2], target_id="DRW-9250", target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            (root / drawing_registry.REGISTRY_PATH).unlink()
            (root / RECORD_RELS["drawing"]).unlink()
            with self.assertRaises(LedgerError):
                drawing_archive.publish_drawing_projections(root, [e1], target_id="DRW-9250", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse((root / drawing_registry.REGISTRY_PATH).exists())
            self.assertFalse((root / RECORD_RELS["drawing"]).exists())
            drawing_archive.publish_drawing_projections(root, [e1, e2], target_id="DRW-9250", target_rev=2, min_cutoff=T1, read_clock=lambda: T1)
            self.assertEqual([e["revision"] for e in drawing_registry.load_registry(root)], [1, 2])

    def test_r32_no_production_dependency_cycle_and_in_lock_verified_reader_injection(self) -> None:
        """R-32: projection_publication never imports ledger_store; zero production import cycles in publication/ledger graph; chain check runs inside projection lock."""
        edges = arch_layers.scan_imports(ROOT)
        self.assertFalse(("projection_publication", "ledger_store") in edges, "projection_publication must not import ledger_store")
        self.assertFalse(("projection_publication", "ratchet_inputs") in edges, "projection_publication must not import ratchet_inputs")

        mods = sorted({u for u, v in edges} | {v for u, v in edges})
        graph = {m: set() for m in mods}
        for u, v in edges:
            if u != v:
                graph[u].add(v)
        idx = [0]
        stack: list[str] = []
        on_stack: set[str] = set()
        indices: dict[str, int] = {}
        lowlink: dict[str, int] = {}
        sccs: list[list[str]] = []

        def strongconnect(v: str) -> None:
            indices[v] = lowlink[v] = idx[0]
            idx[0] += 1
            stack.append(v)
            on_stack.add(v)
            for w in sorted(graph[v]):
                if w not in indices:
                    strongconnect(w)
                    lowlink[v] = min(lowlink[v], lowlink[w])
                elif w in on_stack:
                    lowlink[v] = min(lowlink[v], indices[w])
            if lowlink[v] == indices[v]:
                comp: list[str] = []
                while True:
                    w = stack.pop()
                    on_stack.remove(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    sccs.append(sorted(comp))

        for m in mods:
            if m not in indices:
                strongconnect(m)

        pub_domain = {"projection_publication", "projection_lock", "arch_snapshot", "drawing_archive", "plan_inputs", "prd_registry", "arch_register", "ratchet_inputs"}
        bad_sccs = [c for c in sccs if pub_domain & set(c)]
        self.assertEqual(bad_sccs, [], f"production dependency cycles found involving publication modules: {bad_sccs}")

        # Runtime import check in fresh subprocess: importing projection_publication must NOT pull in ledger_store or ratchet_inputs
        rt_probe = (
            "import sys\n"
            "import codist.projection_publication\n"
            "leaked = [m for m in ('codist.ledger_store', 'codist.ratchet_inputs') if m in sys.modules]\n"
            "print(','.join(leaked))\n"
        )
        res = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", "-c", rt_probe],
            cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "", f"runtime import leaked ledger modules: {res.stdout.strip()}")

        # Verify chain verification callback runs INSIDE sidecar_lock and rejects forged caller across ALL FOUR publishers
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            ep_plan = _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            ep_prd = _append_prd(root, ledger, 1, T1)
            ep_arch = _append_arch(root, ledger, 1, T1)
            ep_drw, _ = _append_drawing(root, ledger, 1, T1)
            all_vis = ledger.verified_events()
            lock_mod = sys.modules.get("codist.projection_lock") or projection_publication
            real_lock = lock_mod.sidecar_lock
            real_verified = ledger_store._LedgerHead.verified_events
            lock_depth = {"n": 0}
            seen_by_kind: dict[str, list[int]] = {}

            @contextlib.contextmanager
            def spy_lock(lp: Path):
                with real_lock(lp):
                    lock_depth["n"] += 1
                    try:
                        yield
                    finally:
                        lock_depth["n"] -= 1

            current_kind = {"k": ""}

            def spy_verified(inst):
                seen_by_kind.setdefault(current_kind["k"], []).append(lock_depth["n"])
                return real_verified(inst)

            with mock.patch.object(lock_mod, "sidecar_lock", spy_lock), mock.patch.object(ledger_store._LedgerHead, "verified_events", spy_verified):
                current_kind["k"] = "plan"
                plan_inputs.publish_plan_from_events(root, all_vis, target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
                current_kind["k"] = "prd"
                prd_registry.rebuild_registry_from_events(root, all_vis, target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
                current_kind["k"] = "arch"
                with mock.patch.object(clock, "utc_now", return_value=T1):
                    self.assertTrue(arch_register.rebuild_file(root)["ok"])
                current_kind["k"] = "drawing"
                drawing_archive.publish_drawing_projections(
                    root, all_vis, target_id="DRW-9250", target_rev=1,
                    rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                    min_cutoff=T1, read_clock=lambda: T1,
                )
            for k in ("plan", "prd", "arch", "drawing"):
                depths = seen_by_kind.get(k, [])
                self.assertTrue(depths and all(d > 0 for d in depths), f"{k} ledger verify ran outside projection lock: {depths}")

            forged = copy.deepcopy(all_vis)
            forged[-1]["hash"] = "0" * 64
            with self.assertRaises(LedgerError):
                plan_inputs.publish_plan_from_events(root, forged, target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, forged, target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            self.assertFalse(arch_snapshot.publish_registry_from_events(root, forged, min_cutoff=T1, read_clock=lambda: T1)["ok"])
            with self.assertRaises(LedgerError):
                drawing_archive.publish_drawing_projections(root, forged, target_id="DRW-9250", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)


class ProjectionPublicationR33AndHiddenP1sTest(unittest.TestCase):
    """R-33 + 4 newly uncovered P1 regression tests (pure ledger-derived projections & shared lock probe)."""

    def test_r33_arch_consistent_orphan_tamper_rejected_at_same_and_advancing_endpoint(self) -> None:
        """R-33: consistent tamper of ARCH committed record + arch/REGISTRY.json fails closed on both same and advancing endpoints."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            dcs.write_prd_registry(root)
            dcs.write_clock_sources(root)
            blk1 = dcs.arch_block()
            arch_path = root / "arch" / "ARCH-0001.md"
            arch_path.parent.mkdir(parents=True, exist_ok=True)
            arch_path.write_text(dcs.arch_markdown(blk1), encoding="utf-8", newline="\n")
            baselines = root / "arch" / "ratchet-baselines"
            baselines.mkdir(parents=True, exist_ok=True)
            (baselines / "ARCH-0001.rev99.json").write_text("{}\n", encoding="utf-8", newline="\n")

            with mock.patch.object(clock, "utc_now", return_value=T1):
                r1 = arch_register.register_file(arch_path, root, require_review_record=False)
            self.assertTrue(r1["ok"], r1)

            rec_path = root / RECORD_RELS["arch"]
            reg_path = root / arch_snapshot.REGISTRY
            rec = json.loads(rec_path.read_text(encoding="utf-8"))
            self.assertNotIn("orphans", rec["input"])
            reg = json.loads(reg_path.read_text(encoding="utf-8"))
            self.assertNotIn("orphans", reg)

            # Variant A: inject fake orphans into REGISTRY.json + update record target sha256 consistently
            fake_reg = copy.deepcopy(reg)
            fake_reg["orphans"] = ["ratchet-baselines/ARCH-0001.rev88.json"]
            fake_reg_bytes = (json.dumps(fake_reg, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
            tampered_rec = copy.deepcopy(rec)
            tampered_rec["targets"][0]["sha256"] = sha256_hex(fake_reg_bytes)
            tampered_rec_bytes = canonical_bytes(tampered_rec) + b"\n"
            reg_path.write_bytes(fake_reg_bytes)
            rec_path.write_bytes(tampered_rec_bytes)

            # Same-endpoint rebuild must fail-closed and preserve tampered bytes
            with mock.patch.object(clock, "utc_now", return_value=T1):
                res_same = arch_register.rebuild_file(root)
            self.assertFalse(res_same["ok"], res_same)
            self.assertEqual(rec_path.read_bytes(), tampered_rec_bytes)
            self.assertEqual(reg_path.read_bytes(), fake_reg_bytes)

            # Advancing-endpoint register rev2 must ALSO fail-closed and preserve tampered rev1 record
            blk2 = copy.deepcopy(blk1)
            blk2["revision"] = 2
            arch_path.write_text(dcs.arch_markdown(blk2) + "\n<!-- rev2 -->\n", encoding="utf-8", newline="\n")
            with mock.patch.object(clock, "utc_now", return_value=T2):
                res_adv = arch_register.register_file(arch_path, root, require_review_record=False)
            self.assertFalse(res_adv["ok"], res_adv)
            self.assertEqual(rec_path.read_bytes(), tampered_rec_bytes)
            self.assertEqual(reg_path.read_bytes(), fake_reg_bytes)

            # Variant B: also attempt injecting extra `input.orphans` key into record -> schema check rejects
            with_key = copy.deepcopy(tampered_rec)
            with_key["input"]["orphans"] = ["ratchet-baselines/ARCH-0001.rev88.json"]
            raw_with_key = canonical_bytes(with_key) + b"\n"
            rec_path.write_bytes(raw_with_key)
            with mock.patch.object(clock, "utc_now", return_value=T1):
                res_key = arch_register.rebuild_file(root)
            self.assertFalse(res_key["ok"], res_key)
            self.assertEqual(rec_path.read_bytes(), raw_with_key)

    def test_r34_arch_legitimate_recovery_and_corrupt_rebuild_succeed_after_new_disk_orphan_appears(self) -> None:
        """New orphan files on disk (e.g. failed Phase A pre-writes) never brick corrupt REGISTRY repair or prepared recovery."""
        # 34a) Committed record + new orphan snapshot on disk + corrupted REGISTRY.json -> rebuild repairs cleanly!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            dcs.write_prd_registry(root)
            dcs.write_clock_sources(root)
            blk1 = dcs.arch_block()
            arch_path = root / "arch" / "ARCH-0001.md"
            arch_path.parent.mkdir(parents=True, exist_ok=True)
            arch_path.write_text(dcs.arch_markdown(blk1), encoding="utf-8", newline="\n")
            with mock.patch.object(clock, "utc_now", return_value=T1):
                self.assertTrue(arch_register.register_file(arch_path, root, require_review_record=False)["ok"])
            (root / "arch" / "ARCH-0001.rev2.md").write_text("orphan prewrite", encoding="utf-8")
            (root / arch_snapshot.REGISTRY).write_bytes(b"{corrupt-json")
            with mock.patch.object(clock, "utc_now", return_value=T1):
                repaired = arch_register.rebuild_file(root)
            self.assertTrue(repaired["ok"], repaired)
            self.assertEqual(repaired["registry"].get("orphans"), ["ARCH-0001.rev2.md"])
            on_disk = json.loads((root / arch_snapshot.REGISTRY).read_text(encoding="utf-8"))
            self.assertNotIn("orphans", on_disk)
            self.assertEqual([a["revision"] for a in on_disk["archs"]], [1])

        # 34b) Prepared record + new orphan snapshot on disk before recovery -> recovery succeeds cleanly!
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            dcs.write_prd_registry(root)
            dcs.write_clock_sources(root)
            blk1 = dcs.arch_block()
            arch_path = root / "arch" / "ARCH-0001.md"
            arch_path.parent.mkdir(parents=True, exist_ok=True)
            arch_path.write_text(dcs.arch_markdown(blk1), encoding="utf-8", newline="\n")
            real_replace = os.replace
            fired = {"n": 0}

            def crash_reg(src, dst):
                if Path(dst).name == "REGISTRY.json" and fired["n"] == 0:
                    fired["n"] += 1
                    raise OSError("crash before REGISTRY.json")
                return real_replace(src, dst)

            with mock.patch.object(clock, "utc_now", return_value=T1), mock.patch("os.replace", side_effect=crash_reg):
                arch_register.register_file(arch_path, root, require_review_record=False)
            self.assertEqual(_read_record(root, "arch")["state"], "prepared")
            (root / "arch" / "ARCH-0002.rev1.md").write_text("orphan prewrite", encoding="utf-8")
            with mock.patch.object(clock, "utc_now", return_value=T1):
                recovered = arch_register.rebuild_file(root)
            self.assertTrue(recovered["ok"], recovered)
            self.assertEqual(_read_record(root, "arch")["state"], "committed")
            self.assertEqual(recovered["registry"].get("orphans"), ["ARCH-0002.rev1.md"])

    def test_r35_prd_stale_phase_c_preserves_all_selected_snapshots_and_rejects_deleted_latest_snapshot(self) -> None:
        """Stale PRD Phase C must bind all snapshots in plan.selected and never unbind newer revision snapshots."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1 = _append_prd(root, ledger, 1, T1)
            e2 = _append_prd(root, ledger, 2, T2)
            prd_registry.rebuild_registry_from_events(root, [e1, e2], target_id="PRD-0001", target_rev=2, min_cutoff=T2, read_clock=lambda: T2)
            # Stale rev1 Phase C runs after rev2 published
            prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)
            rec = _read_record(root, "prd")
            self.assertEqual([s["path"] for s in rec["input"]["snapshots"]], ["prd/PRD-0001.rev1.json", "prd/PRD-0001.rev2.json"])
            # Deleting PRD-0001.rev2.json must fail-closed even when replaying rev1
            (root / "prd" / "PRD-0001.rev2.json").unlink()
            (root / prd_registry.REGISTRY_PATH).write_bytes(b"{corrupt")
            with self.assertRaises(LedgerError):
                prd_registry.rebuild_registry_from_events(root, [e1], target_id="PRD-0001", target_rev=1, min_cutoff=T1, read_clock=lambda: T1)

    def test_r36_drawing_tampered_record_with_unbound_archive_target_fails_closed(self) -> None:
        """Injecting an unbound drawings/archive/*.rev*.md target into drawing publication record fails closed at same endpoint."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            e1, _ = _append_drawing(root, ledger, 1, T1)
            drawing_archive.publish_drawing_projections(
                root, [e1], target_id="DRW-9250", target_rev=1,
                rebuild_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                min_cutoff=T1, read_clock=lambda: T1,
            )
            evil_rel = "drawings/archive/DRW-EVIL.rev99.md"
            (root / evil_rel).parent.mkdir(parents=True, exist_ok=True)
            (root / evil_rel).write_bytes(b"evil archive")
            rec_path = root / RECORD_RELS["drawing"]
            rec = json.loads(rec_path.read_text(encoding="utf-8"))
            rec["targets"].append({"path": evil_rel, "sha256": sha256_hex(b"evil archive")})
            rec["targets"].sort(key=lambda item: item["path"])
            tampered_bytes = canonical_bytes(rec) + b"\n"
            rec_path.write_bytes(tampered_bytes)

            with self.assertRaises(LedgerError):
                drawing_archive.rebuild_drawing_registry(
                    root, [e1], min_cutoff=T1, read_clock=lambda: T1,
                    recover_owners_fn=lambda blocks, r: ownership.rebuild_owners(blocks, root=r),
                )
            self.assertEqual(rec_path.read_bytes(), tampered_bytes)

    def test_r37_concurrent_readonly_phase_a_preflights_never_false_busy_each_other(self) -> None:
        """Concurrent read-only Phase A preflight_visible probes use shared lock and never throw LedgerBusy without a writer."""
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from codist import registration_transaction
        from codist.ledger_core import LedgerBusy

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            ledger = Ledger(root)
            _append_plan(root, ledger, 1, _make_plan("M1", "REQ-001"), T1)
            for _ in range(25):
                barrier = threading.Barrier(4)

                def probe():
                    barrier.wait(timeout=5)
                    return registration_transaction.preflight_visible(Ledger(root), at=T1)

                with ThreadPoolExecutor(4) as pool:
                    futures = [pool.submit(probe) for _ in range(4)]
                    for fut in futures:
                        vis, head, _ = fut.result(timeout=10)
                        self.assertEqual(len(vis), 1)
                        self.assertTrue(head)
            # When an actual writer holds Ledger.locked(), assert_lock_available still raises LedgerBusy
            with Ledger(root).locked():
                with self.assertRaises(LedgerBusy):
                    drawing_archive.assert_lock_available(Ledger(root).lock_path)


if __name__ == "__main__":
    unittest.main()
