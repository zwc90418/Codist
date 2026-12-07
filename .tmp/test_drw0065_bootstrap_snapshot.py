"""Offline tests for the DRW-0065 bootstrap guard with isolated ledger fixtures."""

from __future__ import annotations

import importlib.util
import copy
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from drw0065_test_scratch import Scratch
import check_drw0065_host_scan as scanner

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("drw0065_snapshot_guard", ROOT / ".tmp/run_drw0065_bootstrap_with_snapshot.py")
guard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(guard)


def event(seq: int, at: str, prev_hash: str = "") -> dict:
    return {
        "seq": seq,
        "at": at,
        "hash": f"{seq:064x}",
        "prev_hash": prev_hash or f"{seq - 1:064x}",
        "type": "operator.override" if seq == 2 else "test.event",
        "payload": {},
    }


def facts(events: list[dict]) -> SimpleNamespace:
    return SimpleNamespace(
        active=SimpleNamespace(**guard.EXPECTED_ACTIVE),
        registered={("DRW-0065", 1): SimpleNamespace(drawing_id="DRW-0065", revision=1, drawing_hash="f" * 64)},
    )


class SnapshotGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.first = event(1, "2026-12-06T09:00:00+00:00")
        self.override = event(2, "2026-12-06T09:00:01+00:00", self.first["hash"])
        self.later = event(3, "2026-12-06T09:02:00+00:00", self.override["hash"])
        self.preconditions = {"host_scan": {"token_fingerprint": "a" * 64}, "impact_r2": {"drawings": ["DRW-0065"]}}
        self.process = {"pid": 10, "ppid": 11, "launcher": "python.exe", "entrypoint": "bootstrap.py"}
        self.snapshot = guard.make_snapshot(
            gate_at=guard.ledger_time_view.parse_at("2026-12-06T09:00:00+00:00"),
            visible=[self.first],
            physical=[self.first],
            active=guard.EXPECTED_ACTIVE,
            preconditions=self.preconditions,
            bootstrap_process=self.process,
        )

    def verify(self, events):
        guard.verify_snapshot(self.snapshot, events, self.override, facts, self.preconditions)

    def test_created_snapshot_replays_after_override(self) -> None:
        self.verify([self.first, self.override, self.later])

    def test_saved_gate_time_excludes_later_visible_events(self) -> None:
        self.assertEqual(
            [row["seq"] for row in guard.ledger_time_view.visible_prefix([self.first, self.override, self.later], guard.ledger_time_view.parse_at(self.snapshot["gate_at"]))],
            [1],
        )

    def test_same_timestamp_override_and_activation_do_not_change_snapshot(self) -> None:
        self.override["at"] = self.first["at"]
        self.later["at"] = self.first["at"]
        self.verify([self.first, self.override, self.later])

    def test_visible_gate_cutoff_replays_prefix(self) -> None:
        cutoff = guard.visible_gate_at([self.first])
        replayed = guard.ledger_time_view.visible_prefix([self.first, self.override], cutoff)
        self.assertEqual([row["seq"] for row in replayed], [1])

    def test_tampered_active_pin_is_rejected(self) -> None:
        self.snapshot["active_drawing"] = {**guard.EXPECTED_ACTIVE, "revision": 2}
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_SNAPSHOT_REUSE"):
            self.verify([self.first, self.override])

    def test_override_must_be_immediate_successor(self) -> None:
        self.override["seq"] = 3
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_SNAPSHOT_REUSE"):
            self.verify([self.first, self.override])

    def test_override_prev_hash_must_match_snapshot(self) -> None:
        self.override["prev_hash"] = "f" * 64
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_SNAPSHOT_REUSE"):
            self.verify([self.first, self.override])

    def test_old_snapshot_schema_is_rejected(self) -> None:
        self.snapshot["schema"] = "codist/drw0065-bootstrap-before@2"
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_SNAPSHOT_SCHEMA"):
            self.verify([self.first, self.override])

    def test_precondition_binding_is_replayed(self) -> None:
        self.snapshot["preconditions"] = {"host_scan": {"token_fingerprint": "b" * 64}}
        with self.assertRaisesRegex(guard.WrapperError, "preconditions"):
            self.verify([self.first, self.override])

    def test_resume_requires_physical_head_and_unconsumed_override(self) -> None:
        approved = guard.load_approved_bootstrap(guard.APPROVED.read_bytes())
        self.addCleanup(sys.modules.pop, approved.__name__, None)
        self.override.update(actor={"role": "supervisor", "id": "offline"}, object={"kind": "drawing", "id": "DRW-0065"},
                             cause_seq=None, payload={"capability_ref": approved.CAPABILITY_REF,
                                                      "reason": approved.OVERRIDE_REASON, "scope": approved.SCOPE})
        guard.verify_resume_window(approved, [self.first, self.override], self.override)
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_RESUME_WINDOW"):
            guard.verify_resume_window(approved, [self.first, self.override, self.later], self.override)
        self.later.update(type="drawing.activated", cause_seq=self.override["seq"], payload={"drawing": {"id": "DRW-0065", "rev": 1}})
        with self.assertRaisesRegex(approved.BootstrapError, "E_BOOTSTRAP_ALREADY_CONSUMED|E_BOOTSTRAP_ALREADY_ACTIVE|E_BOOTSTRAP_OVERRIDE_CONSUMED"):
            guard.verify_resume_window(approved, [self.first, self.override, self.later], self.override)

    def test_approved_bootstrap_executes_exact_verified_bytes(self) -> None:
        source = b"VALUE = 'from-exact-source-bytes'\n"
        module = guard.load_approved_bootstrap(source)
        try:
            self.assertEqual(module.VALUE, "from-exact-source-bytes")
            self.assertEqual(module.__file__, str(guard.APPROVED))
        finally:
            sys.modules.pop(module.__name__, None)

    def test_approved_bootstrap_bytes_unchanged(self) -> None:
        raw = guard.APPROVED.read_bytes()
        self.assertEqual(len(raw), 15490)
        self.assertEqual(guard.sha(raw), "e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c")
        self.assertEqual(guard.sha(raw), guard.APPROVED_SHA256)

    def test_host_identity_persists_only_token_digest(self) -> None:
        with patch.object(guard.HOST_IDENTITY, "_whoami", side_effect=["user-secret", "group-secret"]):
            identity = guard.HOST_IDENTITY.capture_host_identity()
        self.assertEqual(identity["schema"], "codist/drw0065-host-token@1")
        self.assertEqual(len(identity["token_fingerprint"]), 64)
        self.assertNotIn("user-secret", str(identity))
        self.assertNotIn("group-secret", str(identity))
        self.assertGreater(identity["process"]["pid"], 0)
        self.assertGreater(identity["process"]["ppid"], 0)


class PreconditionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Scratch()
        self.addCleanup(self.temp.cleanup)
        self.root = self.temp.path
        self.old = guard.ROOT, guard.HOST_SCAN, guard.IMPACT_R2
        guard.ROOT = self.root
        guard.HOST_SCAN = self.root / "dispatch/DRW-0065/protected-scan-bootstrap.json"
        guard.IMPACT_R2 = self.root / "arch/impacts/PRD-0001.rev54__ARCH-0001.rev76.r2.json"
        guard.HOST_SCAN.parent.mkdir(parents=True)
        guard.IMPACT_R2.parent.mkdir(parents=True)
        from drw0065_protected_snapshot import SOURCE_PATHS
        for path in SOURCE_PATHS:
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.encode("utf-8"))
        self.identity = {
            "schema": "codist/drw0065-host-token@1",
            "token_fingerprint": "a" * 64,
            "process": {"pid": 10, "ppid": 11, "launcher": "python.exe", "entrypoint": "scan.py"},
        }
        self.events = [event(1, "2026-12-06T09:00:00+00:00")]
        self.scan = {
            "schema": guard.SCAN_SCHEMA,
            "ok": True,
            "identity": json.loads(json.dumps(self.identity)),
            "protected": {"paths": ["ledger", "ledger/.lock", guard.CURRENT_PATH, guard.HEAD_PATH], "errors": []},
            "snapshot": {"fingerprints": {
                "ledger": "directory", "ledger/.lock": "file:" + "e" * 64,
                guard.CURRENT_PATH: "file:" + "a" * 64, guard.HEAD_PATH: "file:" + "b" * 64,
            }, "errors": []},
            "ledger": {"head_seq": 1, "head_hash": self.events[-1]["hash"]},
            "active_drawing": guard.EXPECTED_ACTIVE,
            "repair_registration": {"drawing_id": "DRW-0065", "revision": 1, "drawing_hash": "f" * 64},
            "sources": guard.source_hashes(self.root),
        }
        self.impact = {
            "schema": "codist/impact@2",
            "pair": {"prd_id": "PRD-0001", "prd_rev": 54, "arch_id": "ARCH-0001", "arch_rev": 76},
            "revision": 2,
            "affected": {"drawings": ["DRW-0065"]},
            "cone": {"sha256": "c" * 64, "inputs": [
                {"kind": "drawing", "id": "DRW-0065", "rev": 1, "hash": "f" * 64},
            ]},
        }
        self.scan_current = copy.deepcopy((self.scan["protected"], self.scan["snapshot"]))
        self.patches = [
            patch.object(guard, "capture_protection", side_effect=lambda *args, **kwargs: copy.deepcopy(self.scan_current)),
            patch.object(scanner.impact_points, "validate_v2_record_common", return_value=[]),
            patch.object(scanner.impact_cone, "verify_record", return_value=[]),
            patch.object(scanner.impact_cone, "verify_content", return_value=[]),
        ]
        for item in self.patches:
            item.start()
        raw = json.dumps(self.impact).encode("utf-8")
        guard.IMPACT_R2.write_bytes(raw)
        self.scan["impact_r2"] = scanner.verified_impact_r2(self.root, guard.IMPACT_R2, raw, self.events, "f" * 64)
        guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")

    def tearDown(self) -> None:
        for item in reversed(self.patches):
            item.stop()
        guard.ROOT, guard.HOST_SCAN, guard.IMPACT_R2 = self.old

    def load(self, **kwargs):
        return guard.load_preconditions(
            self.events, ledger=guard.Ledger(self.root), repair_hash="f" * 64, identity=self.identity, **kwargs,
        )

    def test_current_zero_error_scan_and_impact_r2_pass(self) -> None:
        value = self.load()
        self.assertEqual(value["host_scan"]["token_fingerprint"], "a" * 64)
        self.assertEqual(value["impact_r2"]["drawings"], ["DRW-0065"])
        self.assertEqual(value["impact_r2"], self.scan["impact_r2"])

    def test_scan_captured_before_impact_r2_rejected(self) -> None:
        prior = self.scan.pop("impact_r2")
        guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_HOST_SCAN.*scan_impact_r2"):
            self.load()
        self.scan["impact_r2"] = {**prior, "sha256": "1" * 64}
        guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_HOST_SCAN.*differs"):
            self.load()

    def test_scan_rejects_impact_r2_without_registered_cone_input(self) -> None:
        self.impact["cone"]["inputs"] = []
        guard.IMPACT_R2.write_text(json.dumps(self.impact), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_IMPACT_R2.*registered DRW-0065"):
            self.load()
        with (
            patch.object(scanner, "Ledger") as ledger,
            patch.object(scanner.supervisor_queue, "drawing_facts", side_effect=facts),
            patch.object(scanner, "capture_protection") as protect,
        ):
            ledger.return_value.verified_events.return_value = self.events
            with self.assertRaisesRegex(ValueError, "registered DRW-0065"):
                scanner.build_scan(self.root, require_impact_r2=True)
            protect.assert_not_called()

    def test_bootstrap_scan_binds_r2_and_rejects_mid_scan_drift(self) -> None:
        raw = guard.IMPACT_R2.read_bytes()
        with (
            patch.object(scanner, "Ledger") as ledger,
            patch.object(scanner.supervisor_queue, "drawing_facts", side_effect=facts),
            patch.object(scanner, "capture_host_identity", return_value=self.identity),
            patch.object(scanner, "capture_protection", return_value=self.scan_current) as capture,
        ):
            ledger.return_value.verified_events.return_value = self.events
            scan = scanner.build_scan(self.root, require_impact_r2=True)
            self.assertEqual(scan["impact_r2"], self.scan["impact_r2"])
            self.assertTrue(scanner.impact_cone.verify_record.call_args.kwargs["require_head"])
            ledger.return_value.verified_events.side_effect = [
                self.events, [*self.events, event(2, "2026-12-06T09:00:01+00:00")],
            ]
            with self.assertRaisesRegex(ValueError, "changed during the scan"):
                scanner.build_scan(self.root, require_impact_r2=True)
            ledger.return_value.verified_events.side_effect = None

            def replace_r2(*args):
                guard.IMPACT_R2.write_bytes(raw + b"\n")
                return self.scan_current

            capture.side_effect = replace_r2
            with self.assertRaisesRegex(ValueError, "changed during the scan"):
                scanner.build_scan(self.root, require_impact_r2=True)

    def test_token_drift_is_rejected(self) -> None:
        self.scan["identity"]["token_fingerprint"] = "b" * 64
        guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "same_token"):
            self.load()

    def test_zero_error_fields_are_explicit_arrays(self) -> None:
        for field in ("protected", "snapshot"):
            for value in (None, False, {}, "", 0, [{"detail": "scan error"}]):
                with self.subTest(field=field, value=value):
                    self.scan[field]["errors"] = value
                    guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
                    with self.assertRaisesRegex(guard.WrapperError, "scan_no_errors"):
                        self.load()
            del self.scan[field]["errors"]
            guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
            with self.assertRaisesRegex(guard.WrapperError, "scan_no_errors"):
                self.load()
            self.scan[field]["errors"] = []

    def test_new_process_does_not_change_stable_preconditions(self) -> None:
        original_process = self.identity["process"]
        first = self.load()
        saved = guard.make_snapshot(
            gate_at=guard.visible_gate_at(self.events), visible=self.events, physical=self.events,
            active=guard.EXPECTED_ACTIVE, preconditions=first, bootstrap_process=original_process,
        )
        self.identity["process"] = {**self.identity["process"], "pid": 20, "ppid": 21}
        second = self.load()
        self.assertEqual(first, second)
        self.assertEqual(saved["bootstrap_process"], original_process)
        override = event(2, "2026-12-06T09:00:01+00:00", self.events[0]["hash"])
        guard.verify_snapshot(saved, [*self.events, override], override, facts, second)

    def test_scan_and_impact_hash_the_same_once_read_bytes(self) -> None:
        raw = {path: path.read_bytes() for path in (guard.HOST_SCAN, guard.IMPACT_R2)}
        reads = []
        read_bytes = Path.read_bytes

        def read(path):
            if path in raw:
                reads.append(path)
                return raw[path] if reads.count(path) == 1 else b"substituted"
            return read_bytes(path)

        with patch.object(Path, "read_bytes", read):
            evidence = self.load()
        self.assertEqual(reads, list(raw))
        self.assertEqual(evidence["host_scan"]["sha256"], guard.sha(raw[guard.HOST_SCAN]))
        self.assertEqual(evidence["impact_r2"]["sha256"], guard.sha(raw[guard.IMPACT_R2]))

    def test_in_lock_scan_rejects_path_and_fingerprint_drift(self) -> None:
        for section, key, value in (
            (0, "paths", ["ledger"]),
            (0, "paths", ["ledger", "ledger/.lock", "ledger/new"]),
            (1, "fingerprints", {"ledger": "directory", "ledger/.lock": "file:" + "a" * 64}),
            (1, "errors", [{"path": "ledger/.lock", "detail": "read failed"}]),
        ):
            with self.subTest(key=key, value=value):
                self.scan_current = copy.deepcopy((self.scan["protected"], self.scan["snapshot"]))
                self.scan_current[section][key] = value
                with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_HOST_SCAN_DRIFT"):
                    self.load()

    def test_retry_replays_scan_digest_and_requires_storage_proof(self) -> None:
        predecessor = self.events[0]
        override = event(2, "2026-12-06T09:00:01+00:00", predecessor["hash"])
        initial = self.load()
        self.assertEqual(initial["host_scan"]["current_fingerprint"], "file:" + "a" * 64)
        self.scan_current[1]["fingerprints"].update({guard.CURRENT_PATH: "file:" + "d" * 64, guard.HEAD_PATH: "file:" + "e" * 64})
        saved = guard.make_snapshot(
            gate_at=guard.visible_gate_at(self.events), visible=self.events, physical=self.events,
            active=guard.EXPECTED_ACTIVE, preconditions=initial, bootstrap_process=self.identity["process"],
        )
        with patch.object(guard._ledger_recover, "matches_append_bytes", return_value=False):
            with self.assertRaisesRegex(guard.WrapperError, "physical append"):
                self.load(override=override)
        original_r2 = guard.IMPACT_R2.read_bytes()
        guard.IMPACT_R2.write_bytes(original_r2 + b"\n")
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_HOST_SCAN.*differs"):
            self.load(override=override)
        guard.IMPACT_R2.write_bytes(original_r2)
        with patch.object(guard._ledger_recover, "matches_append_bytes", return_value=True) as match:
            self.assertEqual(self.load(override=override), initial)
            match.assert_called_once_with([self.root / guard.CURRENT_PATH], guard.canonical_bytes(override) + b"\n", "file:" + "a" * 64)
            guard.HOST_SCAN.write_bytes(guard.HOST_SCAN.read_bytes() + b"\n")
            with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_SNAPSHOT_REUSE.*preconditions"):
                guard.verify_snapshot(saved, [predecessor, override], override, facts, self.load(override=override))

    def test_initial_scan_must_supply_raw_current_fingerprint(self) -> None:
        self.scan["snapshot"]["fingerprints"].pop(guard.CURRENT_PATH)
        self.scan_current = copy.deepcopy((self.scan["protected"], self.scan["snapshot"]))
        guard.HOST_SCAN.write_text(json.dumps(self.scan), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "lacks a raw file SHA-256"):
            self.load()

    def test_impact_r2_must_include_repair_drawing(self) -> None:
        self.impact["affected"]["drawings"] = []
        guard.IMPACT_R2.write_text(json.dumps(self.impact), encoding="utf-8")
        with self.assertRaisesRegex(guard.WrapperError, "E_BOOTSTRAP_IMPACT_R2"):
            self.load()


class PreparedLedgerTests(unittest.TestCase):
    def setUp(self) -> None:
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        self.ledger = guard.PreparedLedger(scratch.path)
        self.writer = guard.Ledger(scratch.path)
        self.module = guard.load_approved_bootstrap(guard.APPROVED.read_bytes())
        self.addCleanup(sys.modules.pop, self.module.__name__, None)

    def append(self, *, authorized=False, reason=None):
        return self.writer.append(
            "operator.override", {"role": "supervisor", "id": "offline"},
            {"kind": "drawing", "id": "DRW-0065"},
            {"capability_ref": self.module.CAPABILITY_REF if authorized else "operator@fixture:unrelated",
             "scope": dict(self.module.SCOPE), "reason": reason or self.module.OVERRIDE_REASON},
        )

    def protection(self, events, *, locked=False):
        return guard.capture_protection(self.ledger.dir.parent, events, lock_path=self.ledger.lock_path if locked else None)

    def check_append(self, before, *, override=None):
        history = self.ledger.prepare()
        with self.ledger.locked():
            actual = history[-1] if override is None else override
            guard.verify_resume_window(self.module, history, actual)
            prior = guard.check_protection(self.ledger, *before, *self.protection(history[:-1], locked=True), override=actual)
            self.assertEqual(prior, before[1]["fingerprints"][guard.CURRENT_PATH])

    def test_gate_consumes_the_outside_verified_history_without_scanning_under_lock(self) -> None:
        expected = self.append()
        with patch.object(self.ledger, "verified_events", wraps=self.ledger.verified_events) as verify:
            self.assertEqual(self.ledger.prepare(), [expected])
            with self.ledger.locked():
                returned = self.ledger.gate_view()
                self.assertIs(returned, self.ledger.captured_gate)
                self.assertEqual(returned[2], [expected])
        verify.assert_called_once_with()

    def test_lock_rejects_changed_ledger_and_bad_head_segment(self) -> None:
        self.append()
        self.ledger.prepare()
        self.append()
        with self.assertRaisesRegex(guard.WrapperError, "changed before the write lock"):
            with self.ledger.locked():
                self.fail("drifted ledger was admitted")
        head = self.writer._read_head()
        self.writer._write_head({**head, "segment": "archive/segment-000001.jsonl"})
        with self.assertRaisesRegex(guard.WrapperError, "HEAD does not match the physical tail"):
            self.ledger.prepare()

    def test_existing_archive_and_non_one_head_first_seq_accept_exact_append(self) -> None:
        first = self.append()
        self.assertTrue(self.writer.rotate())
        predecessor = self.append()
        process = {"pid": 10, "ppid": 11, "launcher": "python.exe", "entrypoint": "bootstrap.py"}
        original = [first, predecessor]
        saved = guard.make_snapshot(
            gate_at=guard.visible_gate_at(original), visible=original, physical=original,
            active=guard.EXPECTED_ACTIVE, preconditions={}, bootstrap_process=process,
        )
        old_head = self.writer._read_head()
        before = self.protection(original)
        override = self.append(authorized=True)
        updated_head = {**self.writer._read_head(), "first_seq": 2}
        self.writer._write_head(updated_head)
        self.ledger.prepare()
        with self.ledger.locked():
            _, _, history = self.ledger.gate_view()
            selected = self.module._select_override(history)
            self.assertEqual(selected, override)
            guard.verify_resume_window(self.module, history, selected)
            guard.verify_snapshot(saved, history, selected, facts, {})
        self.check_append(before, override=override)

        self.writer._write_head(old_head)
        with self.assertRaisesRegex(guard.WrapperError, "HEAD does not match the physical tail"):
            self.ledger.prepare()

    def test_exact_append_without_rotation(self) -> None:
        before = self.protection([self.append()])
        override = self.append(authorized=True)
        self.assertEqual(self.writer._segments(), ["current.jsonl"])
        self.check_append(before, override=override)

    def test_append_rotates_current_into_the_new_archive(self) -> None:
        history = [self.append()]
        before = self.protection(history)
        with patch("codist.ledger_store.should_rotate", return_value=True):
            override = self.append(authorized=True)
        self.assertEqual(self.writer._segments(), ["archive/segment-000001.jsonl", "current.jsonl"])
        self.check_append(before, override=override)

    def test_existing_archive_accepts_one_new_rotation_on_override(self) -> None:
        first = self.append()
        self.assertTrue(self.writer.rotate())
        predecessor = self.append()
        existing = self.writer.dir / "archive/segment-000001.jsonl"
        existing_raw = existing.read_bytes()
        prior_current = self.writer.path.read_bytes()
        before = self.protection([first, predecessor])

        with patch("codist.ledger_store.should_rotate", return_value=True):
            override = self.append(authorized=True)

        new_archive = "archive/segment-000002.jsonl"
        self.assertEqual(self.writer._segments(), ["archive/segment-000001.jsonl", new_archive, "current.jsonl"])
        self.assertEqual(existing.read_bytes(), existing_raw)
        self.assertEqual((self.writer.dir / new_archive).read_bytes(), prior_current)
        self.assertEqual(self.writer.path.read_bytes(), guard.canonical_bytes(override) + b"\n")
        self.check_append(before, override=override)

    def test_equivalent_json_cannot_rewrite_the_original_prefix(self) -> None:
        first = self.append()
        before = self.protection([first])
        override = self.append(authorized=True)
        self.writer.path.write_bytes(b" " + self.writer.path.read_bytes())
        self.assertEqual(self.writer.verified_events(), [first, override])
        with self.assertRaisesRegex(guard.WrapperError, "physical append differs"):
            self.check_append(before)

    def test_extra_event_after_override_is_rejected(self) -> None:
        before = self.protection([self.append()])
        override = self.append(authorized=True)
        self.append()
        with self.assertRaisesRegex(guard.WrapperError, "not the physical head"):
            self.check_append(before, override=override)

    def test_extra_suffix_bytes_are_rejected_even_with_valid_physical_tail(self) -> None:
        first = self.append()
        before = self.protection([first])
        override = self.append(authorized=True)
        self.writer.path.write_bytes(self.writer.path.read_bytes()[:-1] + b" \n")
        self.assertEqual(self.writer.verified_events(), [first, override])
        with self.assertRaisesRegex(guard.WrapperError, "physical append differs"):
            self.check_append(before, override=override)

    def test_two_new_archives_are_rejected_even_with_valid_chain(self) -> None:
        original = [self.append(), self.append()]
        before = self.protection(original)
        first, second = self.writer.path.read_bytes().splitlines(keepends=True)
        self.assertTrue(self.writer.rotate())
        existing = self.writer.dir / "archive/segment-000001.jsonl"
        existing.write_bytes(first)
        existing.with_name("segment-000002.jsonl").write_bytes(second)
        override = self.append(authorized=True)
        self.assertEqual(self.writer.verified_events(), [*original, override])
        with self.assertRaisesRegex(guard.WrapperError, "outside a single ledger rotation"):
            self.check_append(before)

    def test_existing_archive_rejects_two_new_rotations_with_exact_bytes(self) -> None:
        first = self.append()
        self.assertTrue(self.writer.rotate())
        predecessor = self.append()
        prior_current = self.writer.path.read_bytes()
        before = self.protection([first, predecessor])

        with patch("codist.ledger_store.should_rotate", return_value=True):
            override = self.append(authorized=True)
        self.assertTrue(self.writer.rotate())

        segments = self.writer._segments()
        self.assertEqual(segments, [
            "archive/segment-000001.jsonl", "archive/segment-000002.jsonl",
            "archive/segment-000003.jsonl", "current.jsonl",
        ])
        self.assertEqual(
            b"".join((self.writer.dir / name).read_bytes() for name in segments[1:]),
            prior_current + guard.canonical_bytes(override) + b"\n",
        )
        self.assertEqual(self.writer.verified_events(), [first, predecessor, override])
        with self.assertRaisesRegex(guard.WrapperError, "outside a single ledger rotation"):
            self.check_append(before, override=override)

    def test_existing_archive_drift_is_rejected_even_with_valid_chain(self) -> None:
        first = self.append()
        self.assertTrue(self.writer.rotate())
        second = self.append()
        before = self.protection([first, second])
        with patch("codist.ledger_store.should_rotate", return_value=True):
            override = self.append(authorized=True)
        archive = self.writer.dir / "archive/segment-000001.jsonl"
        archive.write_bytes(b" " + archive.read_bytes())
        self.assertEqual(self.writer.verified_events(), [first, second, override])
        with self.assertRaisesRegex(guard.WrapperError, "protected fingerprints changed"):
            self.check_append(before)

    def test_existing_archive_missing_from_both_fingerprint_maps_is_rejected(self) -> None:
        first = self.append()
        self.assertTrue(self.writer.rotate())
        predecessor = self.append()
        before = self.protection([first, predecessor])
        override = self.append(authorized=True)
        relative = "ledger/archive/segment-000001.jsonl"
        archive = self.writer.dir.parent / relative
        archive.write_bytes(b" " + archive.read_bytes())
        self.assertEqual(self.ledger.prepare(), [first, predecessor, override])

        with self.ledger.locked():
            after = self.protection([first, predecessor], locked=True)
            for paths, snapshot in (before, after):
                self.assertIn(relative, paths["paths"])
                del snapshot["fingerprints"][relative]
            with self.assertRaisesRegex(guard.WrapperError, "protection lacks physical segment fingerprints"):
                guard.check_protection(self.ledger, *before, *after, override=override)

    def test_wrong_override_is_rejected_even_when_physically_appended(self) -> None:
        before = self.protection([self.append()])
        self.append(authorized=True, reason="not the approved override reason")
        with self.assertRaisesRegex(guard.WrapperError, "not the exact authorized override"):
            self.check_append(before)


class OfficialProtectionTests(unittest.TestCase):
    def test_locked_sentinel_keeps_official_fingerprint_without_suppressing_errors(self) -> None:
        from drw0065_protected_snapshot import capture_protection

        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        ledger = guard.Ledger(scratch.path)
        ledger.lock_path.parent.mkdir()
        ledger.lock_path.write_bytes(b"\0")
        recorded = capture_protection(scratch.path, [])
        self.assertEqual(recorded[0]["errors"], [])
        self.assertEqual(recorded[1]["errors"], [])
        with ledger.locked():
            current = capture_protection(scratch.path, [], lock_path=ledger.lock_path)
        self.assertEqual(current, recorded)
        self.assertEqual(current[1]["fingerprints"]["ledger/.lock"], "file:" + guard.sha(b"\0"))


if __name__ == "__main__":
    unittest.main()
