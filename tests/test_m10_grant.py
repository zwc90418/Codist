"""DRW-0048/T01: offline grant lifecycle and ledger-boundary evidence."""

from __future__ import annotations

import io
import json
import shlex
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from codist import arch_ratchet, clock, ledger_core, supervisor_authority, supervisor_queue
from codist.grant import GrantCli, GrantError, main
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

NOW = datetime.fromisoformat("2026-11-30T00:07:00+08:00")
EXPIRY = (NOW + timedelta(days=1)).isoformat()
ACTOR = {"role": "supervisor", "id": "fixture"}
CAPABILITY = "operator@fixture:grant"
SCOPES = (
    {"kind": "fastlane@1", "milestone": "M10A", "req_ids": ["REQ-201"]},
    {"kind": "ratchet_headroom@1", "milestone": "M10A"},
    {"kind": "historical_close@1", "drawing_ids": ["DRW-0001", "DRW-0002"]},
    {"kind": "evidence_waiver@1", "artifact": "drawings/DRW-0048.md", "finding_hash": "a" * 64},
)


class Grant(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.moment = NOW
        self.enterContext(patch.object(clock, "utc_now", side_effect=AssertionError("unexpected wall clock")))
        self.enterContext(patch.object(clock, "now_ms", return_value=1795968420000))
        self.ledger = Ledger(self.root)
        self.service = GrantCli(self.root, now=lambda: self.moment)

    def _record(self, **changes):
        args = {"actor": ACTOR, "capability_ref": CAPABILITY, "scope": SCOPES[0],
                "object_kind": "prd", "object_id": "PRD-0001", "revision": 51,
                "reason": "fixture grant", "expires_at": EXPIRY}
        return self.service.record(**(args | changes))

    def _headroom(self, **changes):
        args = {"object_kind": "arch", "object_id": arch_ratchet.ARCH_ID, "scope": SCOPES[1]}
        return self._record(**(args | changes))

    def _allocation_valid(self, event):
        allocation = {"grant_seq": event["seq"], "file": "src/codist/example.py", "from": 401, "to": 402}
        return arch_ratchet.allocation_valid(self.ledger.verified_events(), allocation, self.moment)

    def _revoke(self, event, **changes):
        args = {"actor": ACTOR, "capability_ref": "operator@fixture:revoke", "grant_id": str(event["seq"]),
                "reason": "fixture revoke"}
        return self.service.revoke(**(args | changes))

    def _legacy(self, object_id="PRD-0002", authorization="operator@legacy:grant"):
        payload = ledger_core.review_fact_payload(object_kind="prd", object_id=object_id, revision=51,
                                                  reason="legacy fixture", expires_at=EXPIRY,
                                                  authorization=authorization)
        return self.ledger.append("grant.recorded", ACTOR, {"kind": "prd", "id": object_id, "rev": 51},
                                  payload, at=NOW.isoformat())

    def _old_revoke(self, event, *, grant_id, cause_seq=None, capability_ref="operator@legacy:revoke"):
        return self.ledger.append("grant.revoked", ACTOR, event["object"],
                                  {"grant_id": grant_id, "reason": "old revoke", "capability_ref": capability_ref},
                                  cause_seq=cause_seq, at=self.moment.isoformat())

    def _ratchet_registration(self, revision):
        marker = {"path": "arch/ratchet.fixture.json", "sha256": "b" * 64}
        parent_sha = "a" * 64
        source = "src/codist/example.py"
        parent, child = {source: {"lines": 401}}, {source: {"lines": 402}}
        changes = [{"path": source, "from": 401, "to": 402}]
        parent_rev = revision - 1
        parent_event = fixture_append(self.ledger,
            "arch.registered", {"role": "validator", "id": "fixture"},
            {"kind": "arch", "id": arch_ratchet.ARCH_ID, "rev": parent_rev},
            {"arch_id": arch_ratchet.ARCH_ID, "revision": parent_rev, "arch_hash": "c" * 64}, at=NOW.isoformat(),
        )
        target = self._headroom(revision=revision, reason=arch_ratchet._reason(marker, parent_sha, changes))
        return target, (revision, marker, parent_event, parent_sha, parent, child, NOW)

    def _assert_legacy_target_fixed_at_revoke(self, field):
        baseline = self.service.list()
        authorization = "operator@fixture:time-bound"
        first = self._headroom(revision=70, capability_ref=authorization)
        future_at = NOW + timedelta(minutes=2)
        self.moment = future_at
        future = self._headroom(revision=71, capability_ref=authorization)
        revoked_at = NOW + timedelta(minutes=1)
        self.moment = revoked_at
        refs = {"grant_id": "old-id", field: authorization}
        revoke = self._old_revoke(first, **refs)
        self.assertLess(first["seq"], future["seq"])
        self.assertLess(future["seq"], revoke["seq"])

        for moment, future_visible in ((revoked_at, False), (future_at, True)):
            with self.subTest(legacy_field=field, now=moment):
                self.moment = moment
                expected = [(str(first["seq"]), revoke["seq"])]
                if future_visible:
                    expected.append((str(future["seq"]), None))
                view = self.service.list()
                self.assertEqual(view["conflicts"], baseline["conflicts"])
                self.assertEqual(view.get("historical_ambiguities"), baseline.get("historical_ambiguities"))
                self.assertEqual([(row["grant_id"], row["revoked_by_seq"]) for row in view["grants"]
                                  if row["authorization"] == authorization], expected)
                self.assertFalse(self._allocation_valid(first))
                self.assertIs(self._allocation_valid(future), future_visible)

    def _bytes(self):
        return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def _cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(["--root", str(self.root), *args], now=lambda: self.moment)
        return code, json.loads(out.getvalue()) if out.getvalue() else None, err.getvalue()

    def _apply_revoke_fix(self, fix, target_placeholder, event):
        substitutions = {target_placeholder: str(event["seq"]), "<supervisor-id>": ACTOR["id"],
                         "<operator-ref>": "operator@fixture:revoke", "<reason>": "fixture resolution"}
        for placeholder, value in substitutions.items():
            fix = fix.replace(placeholder, value)
        args = shlex.split(fix)
        self.assertEqual(args[:4], ["python", "-m", "codist.grant", "revoke"])
        code, revoked, stderr = self._cli(*args[3:])
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(revoked["payload"]["grant_id"], str(event["seq"]))

    def test_record_list_revoke(self):
        event_ids = []
        write = ("--actor-id", "fixture", "--capability-ref", CAPABILITY, "--reason", "fixture")
        for index, scope in enumerate(SCOPES, start=1):
            with self.subTest(kind=scope["kind"]):
                code, recorded, stderr = self._cli("record", *write, "--object-kind", "prd", "--object-id",
                                                   f"PRD-{index:04d}", "--revision", "1", "--expires-at", EXPIRY,
                                                   "--scope", json.dumps(scope))
                self.assertEqual((code, stderr), (0, ""))
                grant_id = str(recorded["seq"])
                event_ids.append(grant_id)
                code, view, _ = self._cli("list", "--kind", scope["kind"], "--status", "active")
                self.assertEqual(code, 0)
                self.assertEqual([(row["grant_id"], row["scope"]) for row in view["grants"]], [(grant_id, scope)])
                code, revoked, stderr = self._cli("revoke", *write, "--grant-id", grant_id)
                self.assertEqual((code, stderr, revoked["payload"]["grant_id"]), (0, "", grant_id))
        history = self._legacy()
        before = self._bytes()
        for scope in ({"kind": "unknown@1"}, SCOPES[0] | {"typo": True}, SCOPES[2] | {"drawing_ids": ["DRW-0001"] * 2},
                      SCOPES[0] | {"req_ids": ["REQ-201", 1]}, SCOPES[3] | {"finding_hash": "not-a-hash"}):
            with self.subTest(scope=scope), self.assertRaises(ledger_core.PayloadSchemaError):
                self._record(scope=scope)
        inbox_view = GrantCli(self.root, now=lambda: self.moment).list()
        self.assertEqual([row["grant_id"] for row in inbox_view["grants"] if row["revoked"]], event_ids)
        self.assertEqual(set(history["payload"]), {"object", "reason", "expires_at", "authorization"})
        self.assertEqual(set(history["payload"]["object"]), {"kind", "id", "revision"})
        self.assertNotIn("scope", inbox_view["grants"][-1])
        with self.assertRaises(ledger_core.CapabilityError):
            self._record(actor={"role": "inbox", "id": "read-side"})
        self.assertEqual(self._bytes(), before)

        target = self._record()
        other_object = self._record(object_id="PRD-0002")
        other_revision = self._record(revision=52)
        filters = {"kind": SCOPES[0]["kind"], "status": "active"}
        for extra, expected in (({}, [target, other_object, other_revision]),
                                ({"object_id": "PRD-0001"}, [target, other_revision]),
                                ({"revision": 51}, [target, other_object]),
                                ({"object_id": "PRD-0001", "revision": 51}, [target])):
            with self.subTest(filters=extra):
                rows = self.service.list(**(filters | extra))["grants"]
                self.assertEqual([row["grant_id"] for row in rows], [str(event["seq"]) for event in expected])

    def test_record_repair_amend_grant_matches_authority(self):
        scope = {"kind": "repair_amend@1", "drawing_id": "DRW-0056", "revision": 6}
        code, recorded, stderr = self._cli(
            "record", "--actor-id", ACTOR["id"], "--capability-ref", CAPABILITY,
            "--reason", "repair_amend: fixture", "--object-kind", "drawing",
            "--object-id", "DRW-0056", "--revision", "6", "--expires-at", EXPIRY,
            "--scope", json.dumps(scope),
        )
        self.assertEqual((code, stderr), (0, ""))
        self.assertEqual(recorded["type"], "grant.recorded")
        self.assertEqual(recorded["payload"]["scope"], scope)
        self.assertTrue(supervisor_authority._repair_grant_matches(
            self.ledger.verified_events(), CAPABILITY, drawing_id="DRW-0056",
            base_rev=5, cand_rev=6, moment=self.moment,
        ))

    def test_record_repair_amend_grant_rejects_invalid_scope(self):
        scope = {"kind": "repair_amend@1", "drawing_id": "DRW-0056", "revision": 6}
        for changes, detail in (
            ({"drawing_id": "PRD-0056"}, "scope.drawing_id"),
            ({"revision": 0}, "scope.revision"),
            ({"revision": True}, "scope.revision"),
            ({"extra": 1}, "extra"),
        ):
            with self.subTest(changes=changes):
                code, recorded, stderr = self._cli(
                    "record", "--actor-id", ACTOR["id"], "--capability-ref", CAPABILITY,
                    "--reason", "repair_amend: fixture", "--object-kind", "drawing",
                    "--object-id", "DRW-0056", "--revision", "6", "--expires-at", EXPIRY,
                    "--scope", json.dumps(scope | changes),
                )
                self.assertEqual((code, recorded), (1, None))
                self.assertIn("E_SEGMENT_TAMPERED", stderr)
                self.assertIn(detail, stderr)
        self.assertFalse(self.ledger.path.exists())

    def test_expiry_listed_and_allocation_invalid(self):
        expiring = self._record(expires_at=NOW.isoformat())
        unexpired = self._record(object_id="PRD-0002", expires_at=EXPIRY)
        self.moment -= timedelta(seconds=1)
        self.assertEqual(self.service.list()["grants"], [])
        self.moment = NOW
        self.assertEqual([row["grant_id"] for row in self.service.list(status="expired")["grants"]],
                         [str(expiring["seq"])])
        active = self.service.list(kind="fastlane@1", status="active", object_id="PRD-0002", revision=51)["grants"]
        self.assertEqual([(row["grant_id"], row["expired"], row["revoked"]) for row in active],
                         [(str(unexpired["seq"]), False, False)])
        self.assertEqual(self.service.list(kind="historical_close@1", status="active")["grants"], [])

        target = self._record(object_kind="arch", object_id=arch_ratchet.ARCH_ID, revision=52, scope=SCOPES[1])
        allocation = {"grant_seq": target["seq"], "file": "src/codist/example.py", "from": 401, "to": 402}
        events = self.ledger.verified_events()
        self.assertTrue(arch_ratchet.allocation_valid(events, allocation, NOW))
        self.assertTrue(arch_ratchet.allocation_valid(events, allocation | {"grant_seq": str(target["seq"])}, NOW))
        self.assertFalse(arch_ratchet.allocation_valid(events, allocation, datetime.fromisoformat(EXPIRY)))
        for invalid_seq in (unexpired["seq"], target["seq"] + 1, True, f"grant.recorded#{target['seq']}"):
            with self.subTest(grant_seq=invalid_seq):
                self.assertFalse(arch_ratchet.allocation_valid(events, allocation | {"grant_seq": invalid_seq}, NOW))

        revoked = self._revoke(target)
        self.assertEqual(revoked["payload"]["grant_id"], str(target["seq"]))
        self.assertFalse(arch_ratchet.allocation_valid(self.ledger.verified_events(), allocation, NOW))
        self.assertEqual([row["grant_id"] for row in self.service.list(status="revoked")["grants"]],
                         [str(target["seq"])])
        self._assert_legacy_target_fixed_at_revoke("grant_id")

    def test_allocation_invalid_after_revoke(self):
        marker = {"path": "arch/ratchet.fixture.json", "sha256": "b" * 64}
        parent_sha = "a" * 64
        source = "src/codist/example.py"
        parent, child = {source: {"lines": 401}}, {source: {"lines": 402}}
        changes = [{"path": source, "from": 401, "to": 402}]
        target = self._record(object_kind="arch", object_id=arch_ratchet.ARCH_ID, revision=52, scope=SCOPES[1],
                              reason=arch_ratchet._reason(marker, parent_sha, changes))
        args = (52, marker, None, parent_sha, parent, child, NOW)
        allocation = {"grant_seq": str(target["seq"]), "file": source, "from": 401, "to": 402, "task": "T01"}
        events = self.ledger.verified_events()
        self.assertTrue(arch_ratchet.allocation_valid(events, allocation, NOW))
        arch_ratchet._authorize(events, *args)
        other = self._record(object_kind="arch", object_id=arch_ratchet.ARCH_ID, revision=53, scope=SCOPES[1])
        self._revoke(target)
        events = self.ledger.verified_events()
        self.assertFalse(arch_ratchet.allocation_valid(events, allocation, NOW))
        self.assertTrue(arch_ratchet.allocation_valid(events, allocation | {"grant_seq": other["seq"]}, NOW))
        with self.assertRaises(arch_ratchet.RatchetError) as caught:
            arch_ratchet._authorize(events, *args)
        self.assertEqual([item["code"] for item in caught.exception.findings], ["E_ARCH_RATCHET_GROWTH"])

    def test_allocation_invalid_after_legacy_revoke(self):
        for revision, field in enumerate(("grant_id", "capability_ref", "cause_seq"), start=52):
            with self.subTest(field=field):
                target = self._headroom(revision=revision)
                self.assertTrue(self._allocation_valid(target))
                refs = {"grant_id": "legacy-revoke", field: (target["seq"] if field == "cause_seq"
                                                               else f"grant.recorded#{target['seq']}")}
                self._old_revoke(target, **refs)
                self.assertFalse(self._allocation_valid(target))

    def test_allocation_rejects_other_grant_objects(self):
        for kind, object_id in (("prd", "PRD-0001"), ("arch", "ARCH-0002"), ("drawing", "DRW-0048")):
            with self.subTest(kind=kind, object_id=object_id):
                target = self._headroom(object_kind=kind, object_id=object_id)
                self.assertFalse(self._allocation_valid(target))

    def test_allocation_requires_integer_envelope_revision(self):
        payload = ledger_core.review_fact_payload(object_kind="arch", object_id=arch_ratchet.ARCH_ID, revision=1,
                                                  reason="fixture grant", expires_at=EXPIRY, authorization=CAPABILITY)
        payload["scope"] = SCOPES[1]
        for revision, expected in ((True, False), (1, True)):
            with self.subTest(revision_type=type(revision).__name__):
                envelope = {"kind": "arch", "id": arch_ratchet.ARCH_ID, "rev": revision}
                target = self.ledger.append("grant.recorded", ACTOR, envelope, payload, at=NOW.isoformat())
                persisted = next(event for event in self.ledger.verified_events() if event["seq"] == target["seq"])
                self.assertIs(type(persisted["object"]["rev"]), type(revision))
                self.assertIs(type(persisted["payload"]["object"]["revision"]), int)
                self.assertIs(self._allocation_valid(persisted), expected)

    def test_allocation_requires_headroom_scope_for_valid_arch(self):
        wrong_scope = self._headroom(scope=SCOPES[0])
        self.assertFalse(self._allocation_valid(wrong_scope))
        self.assertTrue(self._allocation_valid(self._headroom()))

    def test_allocation_and_list_share_as_of_time(self):
        target = self._headroom()
        grant_id = str(target["seq"])
        step = timedelta(microseconds=1)
        self.moment = NOW - step
        self.assertFalse(self._allocation_valid(target))
        self.assertEqual(self.service.list()["grants"], [])

        self.moment = NOW
        self.assertTrue(self._allocation_valid(target))
        self.assertEqual([row["grant_id"] for row in self.service.list(status="active")["grants"]], [grant_id])

        revocation_time = NOW + timedelta(seconds=1)
        self.moment = revocation_time
        revoke = self._revoke(target)
        self.moment = revocation_time - step
        self.assertTrue(self._allocation_valid(target))
        self.assertEqual([row["grant_id"] for row in self.service.list(status="active")["grants"]], [grant_id])
        self.moment = revocation_time
        self.assertFalse(self._allocation_valid(target))
        self.assertEqual([row["revoked_by_seq"] for row in self.service.list(status="revoked")["grants"]],
                         [revoke["seq"]])

    def test_legacy_exact_reference_beats_conflicting_cause_seq(self):
        first = self._headroom(revision=52)
        second, args = self._ratchet_registration(53)
        arch_ratchet._authorize(self.ledger.verified_events(), *args)
        revoke = self._old_revoke(first, grant_id=f"grant.recorded#{first['seq']}", cause_seq=second["seq"])
        self.assertFalse(self._allocation_valid(first))
        self.assertTrue(self._allocation_valid(second))
        self.assertEqual([(row["grant_id"], row["revoked_by_seq"]) for row in self.service.list()["grants"]],
                         [(str(first["seq"]), revoke["seq"]), (str(second["seq"]), None)])
        with self.assertRaises(arch_ratchet.RatchetError) as caught:
            arch_ratchet._authorize(self.ledger.verified_events(), *args)
        self.assertEqual([item["code"] for item in caught.exception.findings], ["E_ARCH_RATCHET_GROWTH"])

    def test_legacy_exact_revocation_blocks_stage_grant(self):
        identity = {"kind": "drawing", "id": "DRW-0048", "revision": 2}
        grant, _ = self.ledger.record_grant(
            {"object": identity, "authorization": "operator@fixture:design confirmation",
             "reason": "fixture confirmation", "expires_at": EXPIRY}, actor=ACTOR, at=NOW.isoformat(),
        )
        self.assertEqual(supervisor_queue.stage_grant("drawing", identity, self.ledger.verified_events(), NOW), grant)
        self._old_revoke(grant, grant_id=f"grant.recorded#{grant['seq']}")
        self.assertIsNone(supervisor_queue.stage_grant("drawing", identity, self.ledger.verified_events(), NOW))

    def test_registration_ignores_unrelated_malformed_decimal_revoke(self):
        target, args = self._ratchet_registration(52)
        other = self._record()
        self._old_revoke(other, grant_id=str(other["seq"]), capability_ref="old-capability")
        with self.assertRaises(GrantError) as malformed:
            self.service.list()
        self.assertEqual(malformed.exception.code, "E_GRANT_HISTORY")
        arch_ratchet._authorize(self.ledger.verified_events(), *args)

        self._old_revoke(other, grant_id=str(other["seq"]), cause_seq=target["seq"])
        arch_ratchet._authorize(self.ledger.verified_events(), *args)

        self._old_revoke(target, grant_id=str(target["seq"]))
        with self.assertRaises(arch_ratchet.RatchetError) as caught:
            arch_ratchet._authorize(self.ledger.verified_events(), *args)
        self.assertEqual([item["code"] for item in caught.exception.findings], ["E_ARCH_RATCHET_GROWTH"])

    def test_legacy_revocation_shapes_from_ledger_target_only_exact_grants(self):
        grants = []
        for revision, version_field, authorization in ((30, "revision", CAPABILITY), (30, "rev", CAPABILITY),
                                                       (48, "rev", "operator@fixture:rev48")):
            payload = ledger_core.review_fact_payload(object_kind="arch", object_id=arch_ratchet.ARCH_ID,
                                                      revision=revision, reason="legacy fixture", expires_at=EXPIRY,
                                                      authorization=authorization)
            envelope = {"kind": "arch", "id": arch_ratchet.ARCH_ID, version_field: revision}
            grants.append(self.ledger.append("grant.recorded", ACTOR, envelope, payload, at=NOW.isoformat()))
        kept, first, second = grants
        first_revoke = self._old_revoke(first, grant_id=f"grant.recorded#{first['seq']}",
                                        capability_ref=CAPABILITY, cause_seq=first["seq"])
        second_ref = f"grant.recorded#{second['seq']}"
        second_revoke = self._old_revoke(second, grant_id=second_ref, capability_ref=second_ref)

        code, view, stderr = self._cli("list")
        self.assertEqual((code, stderr, view["conflicts"]), (0, "", []))
        self.assertNotIn("historical_ambiguities", view)
        self.assertEqual([(row["grant_id"], row["revoked_by_seq"]) for row in view["grants"]],
                         [(str(kept["seq"]), None), (str(first["seq"]), first_revoke["seq"]),
                          (str(second["seq"]), second_revoke["seq"])])

    def test_legacy_capability_only_revocation_matches_allocation_and_list(self):
        target = self._headroom()
        self.assertTrue(self._allocation_valid(target))
        revoke = self._old_revoke(target, grant_id="old-id", capability_ref=CAPABILITY)
        self.assertFalse(self._allocation_valid(target))
        row, = self.service.list(status="revoked")["grants"]
        self.assertEqual((row["grant_id"], row["revoked_by_seq"]), (str(target["seq"]), revoke["seq"]))

    def test_duplicate_grant_conflict(self):
        first = self._record()
        second = self._record(scope=SCOPES[1])
        code, view, stderr = self._cli("list", "--kind", SCOPES[0]["kind"])
        self.assertEqual((code, stderr), (1, ""))
        conflict, = view["conflicts"]
        self.assertEqual(conflict["code"], "E_GRANT_CONFLICT")
        self.assertEqual(conflict["grant_ids"], [str(first["seq"]), str(second["seq"])])
        self._apply_revoke_fix(conflict["fix"], "<unwanted-seq>", second)
        code, view, stderr = self._cli("list", "--status", "active")
        self.assertEqual((code, stderr, view["conflicts"]), (0, "", []))
        self.assertEqual([row["grant_id"] for row in view["grants"]], [str(first["seq"])])

    def test_capability_ref_required(self):
        target = self._record()
        before = self._bytes()
        write = ("--actor-id", ACTOR["id"], "--reason", "fixture")
        record = ("--object-kind", "prd", "--object-id", "PRD-0001", "--revision", "51",
                  "--expires-at", EXPIRY, "--scope", json.dumps(SCOPES[0]))
        revoke = ("--grant-id", str(target["seq"]))
        for invalid in (None, "", "worker@fixture:grant", "operator@", "operator@fixture", "operator@fixture: "):
            with self.subTest(capability=invalid):
                with self.assertRaises(GrantError) as caught:
                    self._record(capability_ref=invalid)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                with self.assertRaises(GrantError) as caught:
                    self._revoke(target, capability_ref=invalid)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                capability = () if invalid is None else ("--capability-ref", invalid)
                for command, args in (("record", record), ("revoke", revoke)):
                    with self.subTest(command=command):
                        code, result, stderr = self._cli(command, *write, *args, *capability)
                        self.assertEqual((code, result, stderr.partition(":")[0]), (1, None, "E_FIELD_OUT_OF_RANGE"))
                self.assertEqual(self._bytes(), before)

    def test_non_supervisor_rejected_and_list_is_readonly(self):
        self.assertEqual(self._cli("list"), (0, {"grants": [], "conflicts": []}, ""))
        self.assertEqual(list(self.root.iterdir()), [])
        target = self._record()
        before = self._bytes()
        for role in ("worker", "operator", "validator"):
            with self.subTest(role=role):
                actor = {"role": role, "id": "fixture"}
                with self.assertRaises(ledger_core.CapabilityError):
                    self._record(actor=actor)
                with self.assertRaises(ledger_core.CapabilityError):
                    self._revoke(target, actor=actor)
        self.assertEqual(self._cli("list")[0], 0)
        self.assertEqual(self._bytes(), before)

    def test_revoke_targets_recorded_grant_id(self):
        first, second = self._record(), self._record()
        old = self._legacy()
        third = self._legacy("PRD-0003", "operator@legacy:other")
        from_capability = self._legacy("PRD-0004", "operator@legacy:capability")
        authorization = from_capability["payload"]["authorization"]
        for invalid in ("999", "001"):
            self._old_revoke(from_capability, grant_id=invalid, capability_ref=authorization)
        self.assertEqual(self.service.list(status="revoked")["grants"], [])
        capability_revoke = self._old_revoke(from_capability, grant_id="old-id", capability_ref=authorization)
        self._old_revoke(third, grant_id="old-id", cause_seq=third["seq"])
        self._old_revoke(old, grant_id=old["payload"]["authorization"], capability_ref=old["payload"]["authorization"])
        shared = self._old_revoke(first, grant_id=CAPABILITY)
        left = self._legacy("PRD-0005", "operator@legacy:left")
        right = self._legacy("PRD-0006", "operator@legacy:right")
        split = self._old_revoke(left, grant_id=left["payload"]["authorization"],
                                 capability_ref=right["payload"]["authorization"])
        code, view, stderr = self._cli("list")
        self.assertEqual((code, stderr), (1, ""))
        self.assertEqual([row["revoked"] for row in view["grants"]], [False, False, True, True, True, False, False])
        self.assertEqual(view["grants"][4]["revoked_by_seq"], capability_revoke["seq"])
        ambiguous = {item["revocation_seq"]: item for item in view["conflicts"]
                     if item["code"] == "E_GRANT_REVOKE_AMBIGUOUS"}
        self.assertEqual({seq: item["grant_ids"] for seq, item in ambiguous.items()},
                         {shared["seq"]: [str(first["seq"]), str(second["seq"])],
                          split["seq"]: [str(left["seq"]), str(right["seq"])]})
        self._apply_revoke_fix(ambiguous[split["seq"]]["fix"], "<intended-seq>", left)
        self.assertEqual([row["revoked"] for row in self.service.list()["grants"][-2:]], [True, False])
        revoked = self._revoke(first, capability_ref=CAPABILITY)
        self.assertEqual(revoked["payload"]["grant_id"], str(first["seq"]))
        self.assertIsNone(revoked["cause_seq"])
        rows = self.service.list()["grants"]
        self.assertTrue(rows[0]["revoked"])
        self.assertFalse(rows[1]["revoked"])
        before = self._bytes()
        for invalid in ("999", str(revoked["seq"]), CAPABILITY, f"grant.recorded#{first['seq']}", "001"):
            with self.subTest(grant_id=invalid), self.assertRaises(GrantError):
                self._revoke(second, grant_id=invalid)
        with self.assertRaisesRegex(GrantError, "already revoked"):
            self._revoke(first)
        self.assertEqual(self._bytes(), before)
        self._assert_legacy_target_fixed_at_revoke("capability_ref")

    def test_decimal_revoke_cannot_precede_its_grant(self):
        revoked_at = NOW + timedelta(minutes=1)
        granted_at = NOW + timedelta(minutes=2)
        self.moment = granted_at
        grant = self._headroom()
        self.moment = revoked_at
        with self.assertRaisesRegex(GrantError, "no visible grant"):
            self._revoke(grant)
        premature = self._old_revoke(grant, grant_id=str(grant["seq"]))
        self.assertLess(grant["seq"], premature["seq"])
        self.assertEqual(self.service.list()["grants"], [])
        self.moment = granted_at
        self.assertTrue(self._allocation_valid(grant))
        self.assertFalse(self.service.list()["grants"][0]["revoked"])
        valid = self._revoke(grant)
        self.assertEqual(self.service.list()["grants"][0]["revoked_by_seq"], valid["seq"])
        self.assertFalse(self._allocation_valid(grant))

    def test_legacy_ambiguity_history_is_not_an_open_conflict(self):
        first, second = self._headroom(revision=52), self._headroom(revision=53)
        kept = self._headroom(revision=54, capability_ref="operator@fixture:keep")
        ambiguous = self._old_revoke(first, grant_id=CAPABILITY)
        missing = self._old_revoke(first, grant_id="old-missing-reference")
        history = [{"revocation_seq": ambiguous["seq"], "grant_ids": [str(first["seq"]), str(second["seq"])]},
                   {"revocation_seq": missing["seq"], "grant_ids": []}]
        code, view, stderr = self._cli("list")
        self.assertEqual((code, stderr, view["historical_ambiguities"]), (1, "", history))
        conflict, = view["conflicts"]
        self.assertEqual(conflict["grant_ids"], history[0]["grant_ids"])
        self.assertTrue(self._allocation_valid(first))
        self.assertTrue(self._allocation_valid(second))

        self._apply_revoke_fix(conflict["fix"], "<intended-seq>", first)
        code, view, stderr = self._cli("list")
        self.assertEqual((code, stderr, view["historical_ambiguities"]), (1, "", history))
        pending, = view["conflicts"]
        self.assertEqual((pending["code"], pending["revocation_seq"], pending["grant_ids"]),
                         ("E_GRANT_REVOKE_AMBIGUOUS", ambiguous["seq"], [str(second["seq"])]))
        self.assertTrue(self._allocation_valid(second))

        self._apply_revoke_fix(pending["fix"], "<intended-seq>", second)
        code, view, stderr = self._cli("list")
        self.assertEqual((code, stderr, view["conflicts"], view["historical_ambiguities"]), (0, "", [], history))
        self.assertEqual([row["grant_id"] for row in view["grants"] if not row["revoked"]], [str(kept["seq"])])
        self.assertTrue(self._allocation_valid(kept))

    def test_ledger_rejects_unknown_scope_kind(self):
        payload = self._legacy()["payload"]
        ledger_core.validate_payload("grant.recorded", payload)
        ledger_core.validate_payload("grant.recorded", payload | {"scope": {"kind": "ratchet_headroom@1"}})
        for scope in ({"kind": "unknown@1"}, {"kind": {}}, SCOPES[1] | {"other": 1, 2: True}):
            with self.subTest(scope=scope), self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                ledger_core.validate_payload("grant.recorded", payload | {"scope": scope})
            self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
            self.assertIn("scope", str(caught.exception))

    def test_other_optional_shapes(self):
        closed = {"drawing_id": "DRW-0048", "revision": 1, "drawing_hash": "a" * 64, "reason": "closed",
                  "capability_ref": CAPABILITY, "scope": [], "handover": []}
        blocked = {"task_id": "T01", "code": "BLOCK_AUTH_REQUIRED", "suggested_action": "grant",
                   "default_if_ignored": "wait"}
        ledger_core.validate_payload("drawing.closed", closed)
        ledger_core.validate_payload("task.blocked", blocked)
        for basis in ({"kind": "accepted_task", "task_id": "T01", "accepted_seq": 5},
                      {"kind": "superseded_chain", "skipped_seqs": [3, 4], "accepted_seq": 5},
                      {"kind": "historical_pre_ledger", "drawing_validated_seq": 1, "milestone_closed_seq": 2,
                       "grant_seq": 3}):
            with self.subTest(basis=basis):
                ledger_core.validate_payload("drawing.closed", closed | {"basis": basis})
                incomplete = {key: value for key, value in basis.items() if key == "kind"}
                with self.assertRaises(ledger_core.PayloadSchemaError):
                    ledger_core.validate_payload("drawing.closed", closed | {"basis": incomplete})
        for invalid in ({"kind": "none"}, {"kind": "accepted_task", "task_id": "T01", "accepted_seq": True},
                        {"kind": "superseded_chain", "skipped_seqs": [3, 3], "accepted_seq": 5}):
            with self.subTest(basis=invalid), self.assertRaises(ledger_core.PayloadSchemaError):
                ledger_core.validate_payload("drawing.closed", closed | {"basis": invalid})
        for version in ("BLOCK_CODE_TABLE@1", "BLOCK_CODE_TABLE@2"):
            ledger_core.validate_payload("task.blocked", blocked | {"block_code_table": version})
        for version in ("BLOCK_CODE_TABLE@99", "", 2):
            with self.subTest(version=version), self.assertRaises(ledger_core.PayloadSchemaError):
                ledger_core.validate_payload("task.blocked", blocked | {"block_code_table": version})
