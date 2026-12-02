"""DRW-0049/T01: allocation replay and headroom policy in isolated fixtures."""

from __future__ import annotations

import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from codist import arch_headroom, arch_ratchet, clock, ledger_core, ratchet_inputs
from codist.canonical import canonical_bytes
from codist.grant import GrantCli
from codist.ledger_store import Ledger, uuid7
from codist.ledger_shapes import RATCHET_MEASURED_FROM
from tests.test_arch_ratchet_anchor import candidate, grant as grant_baseline, marker, pin_baseline, register
from tests.test_arch_register import write_prd_registry

NOW = datetime.fromisoformat("2026-11-30T00:07:00+08:00")
EXPIRES = NOW + timedelta(hours=1)
REVISION = 54
ACTOR = {"role": "supervisor", "id": "fixture"}
OBJECT = {"kind": "arch", "id": arch_ratchet.ARCH_ID, "rev": REVISION}
SOURCE = "src/codist/example.py"
PEER = "src/codist/peer.py"
EVENT = ledger_core.RATCHET_ALLOCATED
GROWTH = "E_ARCH_RATCHET_GROWTH"


class Engine(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.moment = NOW
        self.enterContext(patch.object(clock, "utc_now", side_effect=lambda: self.moment))
        self.enterContext(patch.object(clock, "now_ms", return_value=1795968420000))
        self.ledger = Ledger(self.root)
        self.grants = GrantCli(self.root, now=lambda: self.moment)
        self._source(400)
        self._source(400, PEER)

    def _grant(self, **options):
        arguments = dict(actor=ACTOR, capability_ref="operator@fixture:grant", object_kind="arch",
                         object_id=arch_ratchet.ARCH_ID, revision=REVISION, reason="fixture grant",
                         expires_at=EXPIRES.isoformat(), scope={"kind": "ratchet_headroom@1", "milestone": "M10A"})
        return self.grants.record(**(arguments | options))

    def _write(self, payload, actor=ACTOR, *, obj=OBJECT):
        return self.ledger.append(EVENT, actor, obj, payload, at=self.moment.isoformat())

    def _write_legacy(self, payload, event_type=EVENT, *, obj=OBJECT):
        previous = self.ledger.verified_events()[-1]
        event = previous | {"seq": previous["seq"] + 1, "event_id": uuid7(), "type": event_type, "object": obj,
                            "at": self.moment.isoformat(), "payload": payload, "prev_hash": previous["hash"]}
        event["hash"] = ledger_core.envelope_hash(event)
        with self.ledger.path.open("ab") as handle:
            handle.write(canonical_bytes(event) + b"\n")
        self.assertEqual(self.ledger.verified_events()[-1], event)
        return event

    def _payload(self, grant_seq, **changes):
        return {"file": SOURCE, "from": 400, "to": 405, "grant_seq": grant_seq,
                "milestone": "M10A", "limit": 400} | changes

    def _source(self, lines, relative=SOURCE):
        source = self.root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text("\n".join(["pass"] * lines), encoding="utf-8")

    def _register_baseline(self, lines):
        write_prd_registry(self.root)
        revision = arch_ratchet.BOOTSTRAP_REV
        pin = pin_baseline(self.root, revision, {SOURCE: {"owner": "fixture", "lines": lines}})
        document = candidate(self.root, revision, marker(pin), modules=("example", "peer"))
        grant_baseline(self.root, revision, pin, None, [], expires=EXPIRES.isoformat())
        result = register(self.root, document)
        self.assertTrue(result["ok"], result)

    def _codes(self):
        return [(row["code"], row["path"]) for row in
                arch_ratchet.check_repository(self.root, REVISION, now=self.moment)]

    def _project(self, file=SOURCE, **options):
        return arch_headroom.pick_allocation(self.ledger.verified_events(), file, self.moment, **options)

    def test_allocation_replay(self):
        self._register_baseline(401)
        baseline = self.root / arch_ratchet.WORKING_BASELINE
        before = baseline.read_bytes()
        self._source(405)
        self._source(405, PEER)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}"), (GROWTH, f"/ratchet/{PEER}")])
        grant = self._grant()
        self.moment += timedelta(minutes=1)
        payload = self._payload(grant["seq"], **{"from": 401})
        self._source(401)
        recorded = self._write(payload)
        self.assertEqual(self.ledger.verified_events()[-1], recorded)
        self._source(405)
        self.assertEqual(self._project(), payload)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{PEER}")])
        self._source(400, PEER)
        self._write(self._payload(grant["seq"], file=PEER))
        self._source(405, PEER)
        self.assertEqual(self._codes(), [])
        self._source(406)
        self._source(406, PEER)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}"), (GROWTH, f"/ratchet/{PEER}")])
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "from=404.*measured_from=406"):
            self._write(self._payload(grant["seq"], **{"from": 404, "to": 407}))
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}"), (GROWTH, f"/ratchet/{PEER}")])
        self.assertEqual(baseline.read_bytes(), before)

    def test_allocation_overwrites_caller_reported_measurement_on_disk(self):
        grant = self._grant()
        payload = self._payload(grant["seq"], **{RATCHET_MEASURED_FROM: 1})
        self._write(payload)
        recorded = Ledger(self.root).verified_events()[-1]
        self.assertEqual(recorded["type"], EVENT)
        self.assertEqual(recorded["payload"], payload | {RATCHET_MEASURED_FROM: 400})

    def test_allocation_requires_supervisor(self):
        grant = self._grant()
        for role in ("worker", "validator", "operator"):
            with self.subTest(role=role), self.assertRaises(ledger_core.CapabilityError):
                self._write(self._payload(grant["seq"]), {"role": role, "id": "fixture"})
        verified = self.ledger.verified_events()
        self.assertEqual([row["type"] for row in verified], ["grant.recorded"] + ["capability.denied"] * 3)
        self.assertIsNone(self._project())
        recorded = self._write(self._payload(grant["seq"]))
        forged = recorded | {"actor": {"role": "worker", "id": "fixture"}}
        forged["hash"] = ledger_core.envelope_hash(forged)
        with self.assertRaises(ledger_core.LedgerError):
            ledger_core.verify_chain(verified + [forged])

    def test_allocation_rejects_malformed_payload(self):
        grant = self._grant()
        payload = self._payload(grant["seq"])
        bad = [{key: value for key, value in payload.items() if key != missing}
               for missing in ("file", "from", "to", "grant_seq")]
        bad.extend(payload | changes for changes in (
            {"file": "/src/codist/example.py"}, {"file": r"src\codist\example.py"},
            {"file": "src/codist/../example.py"}, {"file": "src/codist/sub/example.py"},
            {"file": "src/codist/example.txt"}, {"from": -1}, {"from": True}, {"to": 400}, {"to": 399},
            {"to": True}, {"grant_seq": True}, {"grant_seq": "1"}, {"grant_seq": 0},
            {"milestone": "M10/"}, {"milestone": None}, {"extra": "value"},
        ))
        for malformed in bad:
            with self.subTest(payload=malformed):
                with self.assertRaises(ledger_core.PayloadSchemaError):
                    self._write(malformed)
                with self.assertRaises(ledger_core.PayloadSchemaError):
                    ledger_core.validate_payload(EVENT, malformed, for_write=False)
        self.assertEqual(self.ledger.verified_events(), [grant])
        unscoped = self._grant(scope={"kind": "ratchet_headroom@1"})
        payload.pop("milestone")
        payload["grant_seq"] = unscoped["seq"]
        self.assertEqual(self._write(payload)["payload"], payload | {RATCHET_MEASURED_FROM: 400})

    def test_invalid_references_are_rejected_without_appending(self):
        wrong_scope = self._grant(scope={"kind": "fastlane@1", "milestone": "M10A", "req_ids": ["REQ-184"]})
        grant = self._grant()
        allocation = self._write(self._payload(grant["seq"]))
        before = self.ledger.verified_events()
        for seq in (wrong_scope["seq"], allocation["seq"], allocation["seq"] + 1, 1000):
            with self.subTest(seq=seq), self.assertRaises(ledger_core.PayloadSchemaError):
                self._write(self._payload(seq))
        self.assertEqual(self.ledger.verified_events(), before)

    def test_single_grant_rejects_second_append_and_replays_only_first_seq(self):
        grant = self._grant(scope={"kind": "ratchet_headroom@1", "milestone": "M10A",
                                   "single_grant": {"file": SOURCE, "to": 700}})
        original = self._payload(grant["seq"], to=700)
        for mismatch in (original | {"file": PEER}, original | {"to": 701}, original | {"to": 600}):
            with self.subTest(mismatch=mismatch):
                before = self.ledger.verified_events()
                with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "single-grant intent"):
                    self._write(mismatch)
                self.assertEqual(self.ledger.verified_events(), before)
                self._write_legacy(mismatch | {RATCHET_MEASURED_FROM: 400})
                self.assertIsNone(self._project(mismatch["file"]))
                self.assertFalse(arch_ratchet.allocation_valid(self.ledger.verified_events(), mismatch, self.moment))
        self._source(700, PEER)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{PEER}")])
        self.moment += timedelta(minutes=1)
        self._write(original)
        duplicate = original | {"from": 399}
        self._source(399)
        before = self.ledger.verified_events()
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "already has an allocation"):
            self._write(duplicate)
        self.assertEqual(self.ledger.verified_events(), before)
        self.moment = NOW
        self._write_legacy(duplicate | {RATCHET_MEASURED_FROM: 399})
        self._source(700)
        self.assertIsNone(self._project(PEER))
        self.moment += timedelta(minutes=1)
        self.assertEqual(self._project(), original)
        self.assertIsNone(self._project(PEER))
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{PEER}")])
        events = self.ledger.verified_events()
        self.assertTrue(arch_ratchet.allocation_valid(events, original, self.moment))
        self.assertFalse(arch_ratchet.allocation_valid(events, duplicate, self.moment))

    def test_legacy_boolean_grant_reads_but_cannot_raise_the_standing_cap(self):
        self._source(700)
        standing = self._grant()
        for flag in (True, False):
            with self.subTest(flag=flag):
                scope = standing["payload"]["scope"] | {"single_grant": flag}
                with self.assertRaises(ledger_core.PayloadSchemaError):
                    self._grant(scope=scope)
                legacy = self._write_legacy(standing["payload"] | {"scope": scope}, "grant.recorded")
                ordinary = self._payload(legacy["seq"], to=600)
                excess = ordinary | {"to": 700}
                self._write_legacy(ordinary | {RATCHET_MEASURED_FROM: 400})
                self._write_legacy(excess | {RATCHET_MEASURED_FROM: 400})
                events = self.ledger.verified_events()
                self.assertEqual(self._project(), ordinary)
                self.assertTrue(arch_ratchet.allocation_valid(events, ordinary, self.moment))
                self.assertFalse(arch_ratchet.allocation_valid(events, excess, self.moment))
                self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_explicit_milestone_requires_matching_grant_for_append_and_replay(self):
        self._source(405)
        scoped = self._grant()
        unscoped = self._grant(scope={"kind": "ratchet_headroom@1"})
        for payload in (self._payload(scoped["seq"], milestone="M10B"), self._payload(unscoped["seq"])):
            with self.subTest(payload=payload):
                before = self.ledger.verified_events()
                with self.assertRaises(ledger_core.PayloadSchemaError):
                    self._write(payload)
                self.assertEqual(self.ledger.verified_events(), before)
                self.assertFalse(arch_ratchet.allocation_valid(before, payload, self.moment))
                self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400})
                self.assertIsNone(self._project())
                self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_omitted_milestone_inherits_grant_scope_without_backing_other_milestones(self):
        grant = self._grant()
        inherited = self._payload(grant["seq"])
        inherited.pop("milestone")
        self.assertEqual(self._write(inherited)["payload"], inherited | {RATCHET_MEASURED_FROM: 400})
        self._source(405)
        self.assertTrue(arch_ratchet.allocation_valid(self.ledger.verified_events(), inherited, self.moment))
        self.assertEqual(self._project(), inherited)
        self.assertEqual(self._codes(), [])

        mismatch = self._payload(grant["seq"], milestone="M10B", to=406)
        before = self.ledger.verified_events()
        with self.assertRaises(ledger_core.PayloadSchemaError):
            self._write(mismatch)
        self.assertEqual(self.ledger.verified_events(), before)
        self.assertFalse(arch_ratchet.allocation_valid(before, mismatch, self.moment))
        self._write_legacy(mismatch | {RATCHET_MEASURED_FROM: 400})
        self.assertEqual(self._project(), inherited)
        self._source(406)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_legacy_bad_reference_does_not_mask_older_credit(self):
        grant = self._grant()
        original = self._payload(grant["seq"])
        self._write(original)
        self._source(405)
        self._write_legacy(self._payload(1000, to=409) | {RATCHET_MEASURED_FROM: 400})
        self.assertEqual(self._project(), original)
        self.assertEqual(self._codes(), [])

    def test_grant_must_be_visible_at_allocation_time(self):
        self.moment += timedelta(minutes=1)
        later = self._grant()
        self.moment = NOW
        payload = self._payload(later["seq"])
        before = self.ledger.verified_events()
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "grant.at must be at or before allocation.at"):
            self._write(payload)
        self.assertEqual(self.ledger.verified_events(), before)
        self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400})
        self._source(405)
        self.moment += timedelta(minutes=1)
        self.assertIsNone(self._project())
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_append_checks_and_persists_same_implicit_timestamp(self):
        grant = self._grant()
        at = self.moment.astimezone(UTC).isoformat().replace("+00:00", "Z")
        with patch("codist.ledger_store.utc_now_ms", return_value=at) as now:
            event = self.ledger.append(EVENT, ACTOR, OBJECT, self._payload(grant["seq"]))
        now.assert_called_once_with()
        self.assertEqual(event["at"], at)
        self.assertEqual(self._project(), self._payload(grant["seq"]))

    def test_closed_milestone_invalidates_inherited_and_explicit_allocations(self):
        grant = self._grant()
        explicit = self._payload(grant["seq"], file=PEER)
        inherited = self._payload(grant["seq"])
        inherited.pop("milestone")
        for payload in (inherited, explicit):
            self._write(payload)
        self._source(405)
        self._source(405, PEER)
        self.moment += timedelta(minutes=1)
        for milestone in ("M10B", "M10A"):
            self.ledger.append("milestone.closed", {"role": "validator", "id": "fixture"},
                               {"kind": "milestone", "id": milestone},
                               {"milestone_id": milestone, "evidence_digest": "a" * 64},
                               at=(self.moment + timedelta(minutes=int(milestone == "M10A"))).isoformat())
        self.assertEqual(self._codes(), [])
        self.moment += timedelta(minutes=1)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}"), (GROWTH, f"/ratchet/{PEER}")])
        events = self.ledger.verified_events()
        for payload in (inherited, explicit):
            self.assertFalse(arch_ratchet.allocation_valid(events, payload, self.moment))

    def test_allocations_and_revocations_are_visible_at_their_own_time(self):
        grant = self._grant()
        self.moment = NOW + timedelta(minutes=1)
        self._write(self._payload(grant["seq"]))
        self._source(405)
        self.assertEqual(self._codes(), [])
        self.moment = NOW
        self.assertIsNone(self._project())
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])
        self.moment = EXPIRES - timedelta(microseconds=1)
        self.assertEqual(self._codes(), [])
        self.moment = EXPIRES
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])
        self.moment = NOW + timedelta(minutes=2)
        self.grants.revoke(actor=ACTOR, capability_ref="operator@fixture:revoke",
                           grant_id=str(grant["seq"]), reason="fixture revoke")
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])
        self.moment -= timedelta(microseconds=1)
        self.assertEqual(self._codes(), [])

    def test_expired_or_revoked_allocation_does_not_mask_older_credit(self):
        grant = self._grant()
        original = self._payload(grant["seq"])
        self._write(original)
        self.moment += timedelta(minutes=1)
        replacement = self._grant(expires_at=(NOW + timedelta(minutes=2)).isoformat())
        self._write(self._payload(replacement["seq"], to=410))
        self.assertEqual(self._project()["to"], 410)
        self.moment = NOW
        self.assertEqual(self._project(), original)
        self.moment = NOW + timedelta(minutes=2)
        self.assertEqual(self._project(), original)
        self._write(self._payload(replacement["seq"], to=411))
        self.assertEqual(self._project(), original)
        self.grants.revoke(actor=ACTOR, capability_ref="operator@fixture:revoke",
                           grant_id=str(grant["seq"]), reason="fixture revoke")
        self._write(self._payload(grant["seq"], to=412))
        self.assertIsNone(self._project())
        self._source(405)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_replay_enforces_standing_and_single_grant_caps(self):
        for special, target, cap in ((False, 600, 600), (False, 601, 600), (True, 800, 800), (True, 801, 800)):
            with self.subTest(single_grant=special, target=target):
                scope = {"kind": "ratchet_headroom@1", "milestone": "M10A"}
                if special:
                    scope["single_grant"] = {"file": SOURCE, "to": target}
                grant = self._grant(scope=scope)
                payload = self._payload(grant["seq"], to=target)
                self._source(400)
                if target <= cap:
                    self._write(payload)
                else:
                    with self.assertRaisesRegex(ledger_core.PayloadSchemaError, f"allowed_to={cap}"):
                        self._write(payload)
                    self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400})
                self._source(target)
                findings = arch_ratchet.check_repository(self.root, REVISION, now=self.moment)
                self.assertIs(arch_ratchet.allocation_valid(self.ledger.verified_events(), payload, self.moment),
                              target <= cap)
                if target <= cap:
                    self.assertEqual(findings, [])
                else:
                    self.assertEqual([row["code"] for row in findings], [GROWTH])
                    self.assertIn(f"from=400, to={target}, allowed_to={cap}", findings[0]["message"])

    def test_over_cap_allocation_is_skipped_and_approved_limit_is_pinned(self):
        grant = self._grant()
        original = self._payload(grant["seq"])
        self._write(original)
        over_cap = self._payload(grant["seq"], to=601)
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "allowed_to=600"):
            self._write(over_cap)
        self._write_legacy(over_cap | {RATCHET_MEASURED_FROM: 400})
        self._source(405)
        self.assertEqual(self._project(), original)
        self.assertEqual(self._codes(), [])
        self._source(601)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])
        findings = arch_ratchet.check_repository(self.root, REVISION, now=self.moment, limit=401)
        self.assertEqual([row["code"] for row in findings], [GROWTH])
        self.assertIn("allowed_to=600", findings[0]["message"])
        self.assertFalse(arch_ratchet.allocation_valid(self.ledger.verified_events(),
                                                     self._payload(grant["seq"], to=601), self.moment, limit=401))

    def test_missing_approved_limit_is_legacy_read_only(self):
        grant = self._grant()
        payload = self._payload(grant["seq"], to=601)
        payload.pop("limit")
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "limit is required at approval"):
            self._write(payload)
        self.assertEqual(self.ledger.verified_events(), [grant])
        self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400})
        self._source(601)
        self.assertIsNone(self._project())
        self.assertIsNone(self._project(limit=401))
        self.assertEqual([row["code"] for row in
                          arch_ratchet.check_repository(self.root, REVISION, now=self.moment, limit=401)], [GROWTH])

    def test_reported_limit_cannot_raise_the_effective_cap(self):
        for special, cap in ((False, 600), (True, 800)):
            with self.subTest(single_grant=special):
                scope = {"kind": "ratchet_headroom@1", "milestone": "M10A"}
                if special:
                    scope["single_grant"] = {"file": SOURCE, "to": 1200}
                grant = self._grant(scope=scope)
                payload = self._payload(grant["seq"], to=1200, limit=100000)
                self._source(400)
                self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400})
                self._source(1200)
                self.assertFalse(arch_ratchet.allocation_valid(self.ledger.verified_events(), payload, self.moment,
                                                              limit=400, measured=1200))
                findings = arch_ratchet.check_repository(self.root, REVISION, now=self.moment, limit=400)
                self.assertEqual([row["code"] for row in findings], [GROWTH])
                self.assertIn(f"from=400, to=1200, allowed_to={cap}", findings[0]["message"])

    def test_approved_start_and_cap_survive_second_replay_after_growth(self):
        self._source(450)
        self._register_baseline(450)
        grant = self._grant()
        before = self.ledger.verified_events()
        payload = self._payload(grant["seq"], **{"from": 450, "to": 650})
        read_text = ratchet_inputs.read_text

        def read_locked(path):
            with self.assertRaises(ledger_core.LedgerBusy), Ledger(self.root).locked():
                pass
            self.assertEqual(self.ledger.verified_events(), before)
            return read_text(path)

        with patch.object(ratchet_inputs, "read_text", side_effect=read_locked) as read:
            recorded = self._write(payload)
        source = self.root.resolve() / SOURCE
        self.assertEqual([entry.args[0] for entry in read.call_args_list],
                         [source, *(path for path in ratchet_inputs.source_paths(self.root) if path != source)])
        self.assertEqual(recorded["payload"][RATCHET_MEASURED_FROM], 450)
        self.assertEqual(self._project(measured=450), payload)
        self.assertEqual(self._codes(), [])
        self._source(650)
        self.assertEqual(self.ledger.verified_events(), [*before, recorded])
        self.assertEqual(self._codes(), [])

        too_high = payload | {"to": 651}
        self._write_legacy(too_high | {RATCHET_MEASURED_FROM: 450})
        self._source(651)
        self.assertEqual(self._project(measured=651), payload)
        findings = arch_ratchet.check_repository(self.root, REVISION, now=self.moment)
        self.assertEqual([row["code"] for row in findings], [GROWTH])
        self.assertIn("from=450, to=651, allowed_to=650", findings[0]["message"])

    def test_inflated_start_is_rejected_and_stays_invalid_after_growth(self):
        self._source(450)
        self._register_baseline(700)
        grant = self._grant()
        before = self.ledger.verified_events()
        inflated = self._payload(grant["seq"], **{"from": 700, "to": 900})
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "from=700.*measured_from=450"):
            self._write(inflated)
        self.assertEqual(self.ledger.verified_events(), before)
        self._write_legacy(inflated)
        diagnostics = []
        self.assertIsNone(self._project(measured=450, anchor=700, over_limit=diagnostics))
        self.assertEqual(diagnostics, ["from=700, to=900, allowed_to=650"])
        self._write_legacy(inflated | {RATCHET_MEASURED_FROM: 450})
        before_growth = self.ledger.verified_events()
        self._source(900)
        self.assertEqual(self.ledger.verified_events(), before_growth)
        self.assertIsNone(self._project(measured=900, anchor=700))
        with patch.object(arch_ratchet, "pick_allocation", wraps=arch_headroom.pick_allocation) as pick:
            self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])
        self.assertEqual(pick.call_args.kwargs["measured"], 900)

    def test_caller_measurement_cannot_replace_missing_source(self):
        grant = self._grant()
        payload = self._payload(grant["seq"], **{RATCHET_MEASURED_FROM: 400})
        (self.root / SOURCE).unlink()
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, f"cannot measure {SOURCE}"):
            self._write(payload)
        self.assertEqual(self.ledger.verified_events(), [grant])

    def test_wrong_arch_envelope_cannot_be_appended_or_cover_growth(self):
        grant = self._grant()
        payload = self._payload(grant["seq"])
        for obj in (OBJECT | {"id": "ARCH-0002"}, OBJECT | {"rev": True}, OBJECT | {"rev": 0},
                    {"kind": "arch", "id": OBJECT["id"]}, OBJECT | {"kind": "system"}):
            with self.subTest(obj=obj):
                before = self.ledger.verified_events()
                with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "object must identify arch/ARCH-0001"):
                    self._write(payload, obj=obj)
                self.assertEqual(self.ledger.verified_events(), before)
                self._write_legacy(payload | {RATCHET_MEASURED_FROM: 400}, obj=obj)
        self._source(405)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_invalid_predecessors_do_not_spend_single_grant(self):
        self._register_baseline(500)
        grant = self._grant(scope={"kind": "ratchet_headroom@1", "single_grant": {"file": SOURCE, "to": 900}})
        before = self.ledger.verified_events()
        over_cap = self._payload(grant["seq"], to=900)
        over_cap.pop("milestone")
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, "allowed_to=800"):
            self._write(over_cap)
        self.assertEqual(self.ledger.verified_events(), before)
        self._write_legacy(over_cap | {RATCHET_MEASURED_FROM: 400})
        valid = over_cap | {"from": 500}
        self._write_legacy(valid)
        self._write_legacy(valid | {RATCHET_MEASURED_FROM: 500}, obj=OBJECT | {"id": "ARCH-0002"})
        self.moment -= timedelta(seconds=1)
        self._write_legacy(valid | {RATCHET_MEASURED_FROM: 500})
        self.moment = NOW
        self._source(500)
        self.assertIsNone(self._project(measured=500))
        self._write(valid)
        self._source(900)
        self.assertEqual(self._codes(), [])

    def test_skip_outside_anchor_but_do_not_skip_intentional_tightening(self):
        grant = self._grant()
        original = self._payload(grant["seq"], to=600)
        non_covering = self._payload(grant["seq"], **{"from": 500, "to": 650})
        self._write(original)
        self._source(500)
        self._write(non_covering)
        self._source(550)
        self.assertEqual(self._project(measured=550), non_covering)
        self.assertEqual(self._project(measured=550, anchor=400), original)
        self.assertEqual(self._codes(), [])
        tightened = self._payload(grant["seq"], to=540)
        self._source(400)
        self._write(tightened)
        self._source(550)
        self.assertEqual(self._project(measured=550, anchor=400), tightened)
        self.assertEqual(self._codes(), [(GROWTH, f"/ratchet/{SOURCE}")])

    def test_standing_and_single_grant_caps(self):
        self.assertEqual(arch_headroom.ceiling(400, 399), 600)
        self.assertEqual(arch_headroom.ceiling(401, 401), 601)
        self.assertEqual(arch_headroom.headroom(400, 400), 200)
        self.assertEqual(arch_headroom.headroom(400, 500), 200)
        self.assertEqual(arch_headroom.headroom(500, 500), 250)
        self.assertEqual(arch_headroom.headroom(400, 500, 700), 0)
        with self.assertRaises(arch_headroom.HeadroomError):
            arch_headroom.headroom(400, 500, 701)
        self.assertEqual(arch_headroom.ceiling(400, 500, granted=900), 900)
        self.assertEqual(arch_headroom.headroom(400, 500, 900, granted=900), 0)
        with self.assertRaises(arch_headroom.HeadroomError):
            arch_headroom.ceiling(400, 500, granted=901)
        with self.assertRaises(arch_headroom.HeadroomError):
            arch_headroom.headroom(400, 500, 901, granted=900)

    def test_legacy_file_caps_allow_small_growth(self):
        self.assertEqual(arch_headroom.ceiling(400, 979), 1179)
        self.assertEqual(arch_headroom.ceiling(400, 979, granted=1379), 1379)
        self.assertEqual(arch_headroom.headroom(400, 979, 984), 195)

    def test_legacy_file_rejects_growth_above_default_without_grant(self):
        with self.assertRaises(arch_headroom.HeadroomError):
            arch_headroom.headroom(400, 979, 1180)


class Policy(unittest.TestCase):
    def test_source_measurement_uses_splitlines_and_fixed_threshold(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        source = root / SOURCE
        source.parent.mkdir(parents=True)
        self.assertEqual(arch_headroom.resolve_limit({"line_limit": 500}), 500)
        for lines in (400, 401):
            with self.subTest(lines=lines):
                source.write_bytes("\r\n".join(["pass"] * lines).encode("utf-8"))
                self.assertEqual(len(source.read_bytes().decode("utf-8").splitlines()), lines)
                findings = arch_ratchet.check_repository(root, REVISION, now=NOW)
                self.assertEqual([row["code"] for row in findings], [] if lines == 400 else [GROWTH])

    def test_runtime_floor_excludes_fixed_historical_anchors(self):
        rows = {SOURCE: {"owner": "fixture", "lines": 401}, PEER: {"owner": "fixture", "lines": 400}}
        measured = {SOURCE: 402, PEER: 399}
        for limit in (399, 500):
            with self.subTest(limit=limit):
                exempt = arch_headroom.grandfathered(rows, limit)
                self.assertEqual(exempt, {SOURCE})
                floor = max(lines for path, lines in measured.items() if path not in exempt)
                self.assertEqual(arch_headroom.resolve_limit({"line_limit": limit}, non_exempt_max=floor), limit)
                self.assertEqual([row["code"] for row in
                                  arch_ratchet.check([{"path": SOURCE, **rows[SOURCE]}], measured, REVISION)],
                                 [GROWTH])
        self.assertEqual(arch_headroom.resolve_limit(), 400)
        self.assertEqual(arch_headroom.resolve_limit({}, non_exempt_max=401), 400)
        for value in (-1, 0, True, "400", 400.0, None, 398):
            with self.subTest(value=value), self.assertRaisesRegex(arch_headroom.HeadroomError, "fix: .*399"):
                arch_headroom.resolve_limit({"line_limit": value}, non_exempt_max=399)
        for section in ([], None, {"invalid": 400}):
            with self.subTest(section=section), self.assertRaisesRegex(arch_headroom.HeadroomError, "fix:"):
                arch_headroom.validate_arch_section(section)

    def test_provisional_layer_uses_only_registered_layers_and_new_modules(self):
        registry = {"layers": {"service", "domain"}, "module_layers": {"existing": "domain"}}
        arch_headroom.validate_provisional_layer("new", "service", **registry)
        with self.assertRaisesRegex(arch_headroom.HeadroomError, "unknown layer"):
            arch_headroom.validate_provisional_layer("new", "invented", **registry)
        with self.assertRaisesRegex(arch_headroom.HeadroomError, "already has a registered layer"):
            arch_headroom.validate_provisional_layer("existing", "service", **registry)
