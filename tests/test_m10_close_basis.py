"""AC-212: exercise isolated closes; the release receipt is real and read-only."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from codist import clock, closure, drawing, grant, ledger, ledger_shapes
from codist.canonical import sha256_hex
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

AT = "2026-11-30T10:00:00+08:00"
BEFORE = "2026-11-30T09:00:00+08:00"
AFTER = "2026-11-30T11:00:00+08:00"
CAP = "operator@fixture:historical-close"
HISTORICAL = "historical_pre_ledger"
SUPERSEDED = "superseded_chain"
SUPERVISOR = {"role": "supervisor", "id": "fixture"}
VALIDATOR = {"role": "validator", "id": "fixture"}
ROOT = Path(__file__).resolve().parents[1]


def invoke(main, argv):
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


def block(drawing_id="DRW-0001", **extra):
    return {"drawing_id": drawing_id, "revision": 1, "milestone": "M1",
            "tasks": [{"task_id": "T01", "kind": "integration"}], **extra}


def workspace_root(store):
    return store.path.parents[1]


class CloseBasis(unittest.TestCase):
    def setUp(self):
        instant = datetime.fromisoformat(AT).astimezone(timezone.utc)
        self.enterContext(patch.object(clock, "utc_now", return_value=instant))
        self.enterContext(patch.object(clock, "now_ms", return_value=int(instant.timestamp() * 1000)))

    def workspace(self):
        return Ledger(Path(self.enterContext(tempfile.TemporaryDirectory())))

    def register(self, store, item):
        drawing_id, revision = item["drawing_id"], item["revision"]
        return fixture_append(store, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": drawing_id, "rev": revision},
                            {"drawing_id": drawing_id, "revision": revision, "milestone": item["milestone"],
                             "drawing_hash": drawing.drawing_hash(item), "json_hash": "0" * 64,
                             "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
                             "task_ids": [task["task_id"] for task in item["tasks"]]})

    def task(self, store, event_type, owner, **fields):
        return store.append(event_type, SUPERVISOR, {"kind": "task", "id": f"{owner}/T01"},
                            {"task_id": "T01", "drawing_id": owner, **fields})

    def close(self, store, item, **kwargs):
        return drawing.close_drawing(item, workspace_root(store), reason="fixture", capability_ref=kwargs.pop("cap", CAP), **kwargs)

    def grant(self, store, manifest_path, *, expires=AFTER, recorded=BEFORE, digest=None, ids=None):
        service = grant.GrantCli(workspace_root(store), now=lambda: datetime.fromisoformat(recorded))
        return service.record(actor=SUPERVISOR, capability_ref=CAP, object_kind="milestone", object_id="M9",
                              revision=1, reason=json.dumps({
                                  "manifest_path": drawing.HISTORICAL_CLOSE_MANIFEST.as_posix(),
                                  "manifest_sha256": digest or sha256_hex(manifest_path.read_bytes()),
                              }), expires_at=expires,
                              scope={"kind": "historical_close@1", "drawing_ids": ids or sorted(drawing.HISTORICAL_CLOSE_IDS)})

    def historical(self, store, item=None, *, registered=True, closed=True):
        item = block() if item is None else item
        reg_seq = self.register(store, item)["seq"] if registered else 0
        milestone = item["milestone"]
        closed_seq = store.append("milestone.closed", VALIDATOR, {"kind": "milestone", "id": milestone},
                                  {"milestone_id": milestone, "evidence_digest": "0" * 64})["seq"] if closed else 0
        path = workspace_root(store) / drawing.HISTORICAL_CLOSE_MANIFEST
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"format": 1, "kind": "historical_close@1", "drawings": [
            {"drawing_id": drawing_id, "revision": item["revision"], "milestone": milestone,
             "drawing_validated_seq": reg_seq, "milestone_closed_seq": closed_seq}
            for drawing_id in sorted(drawing.HISTORICAL_CLOSE_IDS)
        ]}), encoding="utf8")
        return item, path, reg_seq, closed_seq

    def summary(self, root):
        code, stdout, stderr = invoke(closure.main, ["drawing-summary", "--root", str(root)])
        self.assertEqual(code, 0, stderr)
        return json.loads(stdout)

    def test_default_basis_unchanged(self):
        store = self.workspace()
        old, current = block("DRW-9000"), block("DRW-9001")
        self.register(store, old)
        self.task(store, "task.accepted", old["drawing_id"])
        required = {"drawing_id": old["drawing_id"], "revision": 1, "drawing_hash": drawing.drawing_hash(old),
                    "reason": "old format", "capability_ref": CAP, "scope": [], "handover": []}
        self.assertEqual(set(required), set(ledger_shapes.SHAPES["drawing.closed"].required))
        original = store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": old["drawing_id"], "rev": 1}, required)
        old_bytes = store.path.read_bytes()
        self.assertEqual(self.close(store, old), original)
        self.assertEqual(store.path.read_bytes(), old_bytes)
        self.register(store, current)
        with self.assertRaisesRegex(drawing.DrawingStateError, "尚未受理"):
            self.close(store, current)
        accepted = self.task(store, "task.accepted", current["drawing_id"])
        event = self.close(store, current)
        self.assertEqual(event["payload"]["basis"],
                         {"kind": "accepted_task", "task_id": "T01", "accepted_seq": accepted["seq"]})
        self.assertEqual(event, self.close(store, current))
        self.assertTrue(store.path.read_bytes().startswith(old_bytes))
        self.assertEqual(self.summary(workspace_root(store))["verified"][0]["basis"], {"kind": "accepted_task"})

    def test_historical_preconditions(self):
        cases = {"unregistered": "已注册", "task-object": "task\\.\\*", "task-payload": "task\\.\\*",
                 "dispatch-target": "dispatch\\.\\*", "milestone": "里程碑", "reopened": "重开",
                 "ungranted": "授权", "wrong-capability": "授权", "revoked": "授权", "expired": "授权",
                 "future": "授权", "wrong-digest": "授权", "short-scope": "授权", "duplicate": "授权",
                 "out-of-cohort": "21 张历史图"}
        for invalid, expected in cases.items():
            with self.subTest(invalid=invalid):
                store = self.workspace()
                item, path, *_ = self.historical(
                    store, block("DRW-0044") if invalid == "out-of-cohort" else None,
                    registered=invalid != "unregistered", closed=invalid != "milestone")
                if invalid != "ungranted":
                    recorded = self.grant(store, path, expires=AT if invalid == "expired" else AFTER,
                                          recorded=AFTER if invalid == "future" else BEFORE,
                                          digest="0" * 64 if invalid == "wrong-digest" else None,
                                          ids=[item["drawing_id"]] if invalid == "short-scope" else None)
                if invalid in {"task-object", "task-payload"}:
                    did = item["drawing_id"]
                    obj = {"kind": "task", "id": f"{did}/T01" if invalid == "task-object" else "T01"}
                    payload = {"task_id": "T01"} if invalid == "task-object" else {"task_id": "T01", "drawing_id": did}
                    store.append("task.activated", SUPERVISOR, obj, payload)
                if invalid == "dispatch-target":
                    store.append("dispatch.requested", SUPERVISOR, {"kind": "dispatch", "id": "D-fixture"},
                                 {"dispatch_id": "D-fixture", "kind": "task", "target": "DRW-0001/T01",
                                  "runner": {}, "timeout_s": 1, "prompt": {}, "fingerprint": "0" * 64})
                if invalid == "reopened":
                    store.append("drawing.reopened", SUPERVISOR, {"kind": "drawing", "id": item["drawing_id"], "rev": 1},
                                 {"drawing_id": item["drawing_id"], "revision": 1, "reason": "fixture",
                                  "approved_by": "operator", "capability_ref": CAP, "scope": ["T01"]})
                if invalid == "revoked":
                    service = grant.GrantCli(workspace_root(store), now=lambda: datetime.fromisoformat(AT))
                    service.revoke(grant_id=str(recorded["seq"]), actor=SUPERVISOR, reason="fixture", capability_ref=CAP)
                if invalid == "duplicate":
                    self.grant(store, path)
                before = store.path.read_bytes()
                with self.assertRaisesRegex(drawing.DrawingStateError, expected):
                    self.close(store, item, basis=HISTORICAL, cap="operator@wrong:test" if invalid == "wrong-capability" else CAP)
                self.assertEqual(store.path.read_bytes(), before)

    def chain(self, store, *, mode="valid", **source_fields):
        source, middle, successor = (block(owner) for owner in ("DRW-0044", "DRW-0045", "DRW-0046"))
        source.update(source_fields)
        for item in (source, middle, successor):
            self.register(store, item)
        target = "DRW-0099/T01" if mode == "broken" else "DRW-0045/T01"
        skips = []
        if mode != "not-skipped":
            skips.append(self.task(store, "task.skipped", "DRW-0044", kind="superseded", superseded_by=target,
                                   reason="fixture", capability_ref=CAP)["seq"])
        next_target = "DRW-0044/T01" if mode == "cycle" else "DRW-0046/T01"
        skips.append(self.task(store, "task.skipped", "DRW-0045", kind="superseded", superseded_by=next_target,
                               reason="fixture", capability_ref=CAP)["seq"])
        end = None if mode == "not-accepted" else self.task(store, "task.accepted", "DRW-0046")["seq"]
        return source, {"kind": SUPERSEDED, "skipped_seqs": skips, "accepted_seq": end}

    def test_superseded_chain_rejected(self):
        for mode in ("not-skipped", "not-accepted", "broken", "cycle"):
            with self.subTest(mode=mode):
                store = self.workspace()
                item, _ = self.chain(store, mode=mode)
                before = store.path.read_bytes()
                with self.assertRaisesRegex(drawing.DrawingStateError, "替代链"):
                    self.close(store, item, basis=SUPERSEDED)
                self.assertEqual(store.path.read_bytes(), before)

    def test_basis_recorded_and_reported(self):
        store = self.workspace()
        hist, path, reg_seq, closed_seq = self.historical(store)
        grant_seq = self.grant(store, path)["seq"]
        historical = {"kind": HISTORICAL, "drawing_validated_seq": reg_seq,
                      "milestone_closed_seq": closed_seq, "grant_seq": grant_seq}
        root = workspace_root(store)
        path = root / "fixture.md"
        path.write_text(f"# fixture\n\n```codist-drawing\n{json.dumps(hist)}\n```\n", encoding="utf8")
        code, _, stderr = invoke(drawing.main, ["close", str(path), "--root", str(root), "--basis", HISTORICAL,
                                               "--capability-ref", CAP, "--reason", "fixture"])
        self.assertEqual(code, 0, stderr)
        self.assertEqual(store.verified_events()[-1]["payload"]["basis"], historical)
        superseded, evidence = self.chain(store)
        self.assertEqual(self.close(store, superseded, basis=SUPERSEDED)["payload"]["basis"], evidence)
        normal = block("DRW-9001")
        self.register(store, normal)
        self.task(store, "task.accepted", normal["drawing_id"])
        self.close(store, normal)
        report = self.summary(root)
        self.assertEqual(report["counts"], {"by_basis": {"accepted_task": 1, SUPERSEDED: 1, HISTORICAL: 1},
                                            "verified": 1, "closed_with_waiver": 2})
        self.assertEqual([row["drawing_id"] for row in report["verified"]], [normal["drawing_id"]])
        self.assertEqual([row["basis"] for row in report["closed_with_waiver"]], [historical, evidence])
        drawing.reopen_drawing(superseded, root, reason="repair", approved_by="operator", capability_ref=CAP, scope=["T01"])
        self.assertEqual(self.summary(root)["counts"]["closed_with_waiver"], 1)

    def test_no_task_events_invented(self):
        store = self.workspace()
        item, path, *_ = self.historical(store)
        self.grant(store, path)
        before = store.verified_events()
        event = self.close(store, item, basis=HISTORICAL)
        self.assertEqual(event["type"], "drawing.closed")
        self.assertEqual(self.close(store, item, basis=HISTORICAL), event)
        self.assertEqual(store.verified_events(), before + [event])

    def test_ledger_verify_still_catches_tamper(self):
        store = self.workspace()
        item, path, *_ = self.historical(store)
        self.grant(store, path)
        event = self.close(store, item, basis=HISTORICAL)
        for basis in ({"kind": "unknown"}, {"kind": HISTORICAL, "drawing_validated_seq": True},
                      {"kind": SUPERSEDED, "skipped_seqs": [1, 1], "accepted_seq": 2}):
            with self.subTest(basis=basis), self.assertRaises(LedgerError):
                store.append("drawing.closed", VALIDATOR, event["object"], {**event["payload"], "basis": basis})
        root = str(workspace_root(store))
        argv = ["verify", "--full", "--root", root]
        code, _, stderr = invoke(ledger.main, argv)
        self.assertEqual(code, 0, stderr)
        damaged = store.path.read_bytes().replace(b'"grant_seq":3', b'"grant_seq":2')
        self.assertNotEqual(damaged, store.path.read_bytes())
        store.path.write_bytes(damaged)
        for main, args in ((ledger.main, argv), (closure.main, ["drawing-summary", "--root", root])):
            code, stdout, stderr = invoke(main, args)
            self.assertNotEqual(code, 0)
            self.assertFalse(stdout)
            self.assertIn("E_SEGMENT_TAMPERED", stderr)
        other = self.workspace()
        source, _ = self.chain(other, handover=[{"module": "fixture", "to_drawing": "DRW-0046",
                                                 "to_task": "T01", "capability_ref": CAP}])
        with self.assertRaisesRegex(drawing.DrawingStateError, "移交写权"):
            self.close(other, source, basis=SUPERSEDED)
        with self.assertRaisesRegex(drawing.DrawingStateError, "21 张历史图"):
            self.close(other, source, basis=HISTORICAL)

    def test_historical_manifest_closes_exactly_twenty_one(self):
        raw = (ROOT / drawing.HISTORICAL_CLOSE_MANIFEST).read_bytes()
        manifest = json.loads(raw)
        self.assertEqual((manifest["format"], manifest["kind"]), (1, "historical_close@1"))
        entries = manifest["drawings"]
        ids = {row["drawing_id"] for row in entries}
        self.assertEqual(len(entries), 21)
        self.assertEqual(len(ids), 21)
        self.assertEqual(ids, drawing.HISTORICAL_CLOSE_IDS)
        events = Ledger(ROOT).verified_events()
        by_seq = {event["seq"]: event for event in events}
        for row in entries:
            validated = by_seq[row["drawing_validated_seq"]]
            milestone = by_seq[row["milestone_closed_seq"]]
            self.assertEqual(validated["type"], "drawing.validated")
            self.assertEqual(validated["payload"]["drawing_id"], row["drawing_id"])
            self.assertEqual(validated["payload"]["revision"], row["revision"])
            self.assertEqual(milestone["type"], "milestone.closed")
            self.assertEqual(milestone["payload"]["milestone_id"], row["milestone"])

        closures = [event for event in events if event["type"] == "drawing.closed"
                    and event["payload"].get("basis", {}).get("kind") == HISTORICAL]
        self.assertEqual(len(closures), 21, "AC-212/c7 requires 21 real supervisor closes; fixtures do not count")
        self.assertEqual({event["payload"]["drawing_id"] for event in closures}, ids)
        grant_seqs = {event["payload"]["basis"]["grant_seq"] for event in closures}
        self.assertEqual(len(grant_seqs), 1)
        authorized = by_seq[grant_seqs.pop()]
        self.assertEqual((authorized["type"], authorized["actor"]["role"]), ("grant.recorded", "supervisor"))
        auth = authorized["payload"]
        self.assertEqual(auth["scope"]["kind"], "historical_close@1")
        self.assertEqual(set(auth["scope"]["drawing_ids"]), ids)
        binding = json.loads(auth["reason"])
        self.assertEqual(binding["manifest_path"], drawing.HISTORICAL_CLOSE_MANIFEST.as_posix())
        self.assertEqual(binding["manifest_sha256"], sha256_hex(raw))
        report = self.summary(ROOT)
        self.assertEqual(report["counts"]["by_basis"][HISTORICAL], 21)
        reported = {row["drawing_id"]: row for row in report["closed_with_waiver"] if row["basis"]["kind"] == HISTORICAL}
        self.assertEqual(reported.keys(), ids)
        by_id = {event["payload"]["drawing_id"]: event for event in closures}
        for row in entries:
            event = by_id[row["drawing_id"]]
            at = datetime.fromisoformat(event["at"])
            grants, revoked, ambiguous = grant.project_grants(events[:event["seq"] - 1], at)
            grant_id = str(authorized["seq"])
            self.assertIn(grant_id, grants)
            self.assertNotIn(grant_id, revoked)
            self.assertFalse(any(grant_id in entry["grant_ids"] for entry in ambiguous))
            self.assertLess(at, datetime.fromisoformat(auth["expires_at"]))
            self.assertEqual(event["payload"]["capability_ref"], auth["authorization"])
            self.assertEqual(event["payload"]["revision"], row["revision"])
            saved = event["payload"]["basis"]
            for key in ("drawing_validated_seq", "milestone_closed_seq"):
                self.assertEqual(saved[key], row[key])
            self.assertEqual(reported[row["drawing_id"]], {"drawing_id": row["drawing_id"], "revision": row["revision"],
                                                           "close_seq": event["seq"], "basis": saved})
