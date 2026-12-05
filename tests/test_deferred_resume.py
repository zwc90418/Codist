"""AC-191 and W-07 through the real writer and both read-only ledger projections."""

import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from codist import ledger_view, plan_model
from codist.drawing_schema import drawing_hash
from codist.ledger_core import PayloadSchemaError
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append


AT = "2026-01-01T00:00:00Z"
NOW = datetime.fromisoformat(AT)
DRAWING_ID = "DRW-0001"
MILESTONE = "M8"


class DeferredResume(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.root / "home")}))
        self.store = Ledger(self.root)
        self.register(DRAWING_ID, ("T01", "T02", "T03"), active=True, include_milestone=False)
        self.register("DRW-0002", ("T02", "T04"))

    def append(self, kind, payload, *, obj, role="supervisor", at=AT):
        return self.store.append(kind, {"role": role, "id": "offline"}, obj, payload, at=at)

    def register(self, owner, tasks, *, revision=1, active=False, include_milestone=True, milestone=MILESTONE):
        drawing = {
            "schema": "codist/drawing@7", "drawing_id": owner, "revision": revision,
            "milestone": milestone, "prd": {"id": "PRD-0001", "rev": 37, "hash": "a" * 64},
            "tasks": [{"task_id": task, "title": task} for task in tasks],
        }
        obj = {"kind": "drawing", "id": owner, "rev": revision}
        registration = {
            "drawing_id": owner, "revision": revision, "prd": drawing["prd"],
            "task_ids": list(tasks),
            "drawing_hash": drawing_hash(drawing), "json_hash": "b" * 64,
        }
        if include_milestone:
            registration["milestone"] = milestone
        fixture_append(self.store, "drawing.validated", {"role": "validator", "id": "offline"},
                       obj, registration, at=AT)
        archive = self.root / "drawings" / "archive"
        archive.mkdir(parents=True, exist_ok=True)
        fence = chr(96) * 3
        (archive / f"{owner}.rev{revision}.md").write_text(
            f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8",
        )
        if active:
            self.activate(owner, revision)

    def activate(self, owner, revision, *, at=AT):
        directory = self.root / "drawings"
        source = directory / "archive" / f"{owner}.rev{revision}.md"
        if source.exists():
            (directory / f"{owner}.md").write_bytes(source.read_bytes())
        self.append("drawing.activated", {"drawing": {"id": owner, "rev": revision}},
                    obj={"kind": "drawing", "id": owner, "rev": revision}, at=at)

    def task_fact(self, event_type, task, *, owner=DRAWING_ID, revision=None, at=AT, **details):
        obj = {"kind": "task", "id": f"{owner}/{task}"}
        if revision is not None:
            obj["rev"] = revision
        return self.append(event_type, {"task_id": task, "drawing_id": owner, **details}, obj=obj, at=at)

    def skip(self, task="T01", **details):
        payload = {"kind": "deferred", "reason": "wait", "capability_ref": "offline"} | details
        return self.task_fact("task.skipped", task, **payload)

    def hints(self, tier, *, now=NOW):
        raw = ledger_view.build_tier(self.root, tier, now=now)
        return json.loads(raw or b"{}").get("deferred", [])

    def test_accepted_dependency_highlights_resume(self):
        skip = self.skip(resume_after="T02")
        accepted = self.task_fact("task.accepted", "T02", at="2026-01-01T00:00:01Z")
        expected = {
            "drawing_id": DRAWING_ID, "revision": 1, "task_id": "T01", "skip_seq": skip["seq"],
            "hint": "待恢复原任务", "resume_after": "T02", "accepted_seq": accepted["seq"],
        }
        before_read = self.store.path.read_bytes()
        for tier in (1, 2):
            with self.subTest(tier=tier):
                self.assertEqual(self.hints(tier), [])
                self.assertEqual(self.hints(tier, now=datetime.fromisoformat(accepted["at"])), [expected])
        self.assertEqual(self.store.path.read_bytes(), before_read)

    def test_no_early_or_retired_resume_hint(self):
        first = self.skip(resume_after="T02")
        second = self.skip("T03", resume_after="T02")
        self.task_fact("task.completed", "T02")
        self.append("review.received", {
            "review_id": "offline", "dispatch_id": "fake", "verdict": "pass",
            "counts": {}, "findings": [], "report": {},
        }, obj={"kind": "task", "id": f"{DRAWING_ID}/T02", "rev": 1}, role="reviewer")
        self.task_fact("task.accepted", "T02", owner="DRW-0002")
        self.assertEqual(self.hints(1), [])
        self.assertIsNone(ledger_view.build_tier(self.root, 2, now=NOW))

        self.activate(DRAWING_ID, 2)
        self.register(DRAWING_ID, ("T01", "T02", "T03", "T05"), revision=2, milestone="M9")
        before_rejections = self.store.path.read_bytes()
        for invalid in ("T99", "T04", "T05", "DRW-0002/T02", "", None, 2, []):
            with self.subTest(resume_after=invalid):
                with self.assertRaises(PayloadSchemaError) as refused:
                    self.skip(resume_after=invalid)
                self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(PayloadSchemaError) as refused:
            self.skip("T99", resume_after="T02")
        self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(PayloadSchemaError) as refused:
            self.append("task.skipped", {
                "task_id": "T01", "drawing_id": None, "kind": "deferred", "reason": "wait",
                "capability_ref": "offline", "resume_after": "T02",
            }, obj={"kind": "task", "id": f"{DRAWING_ID}/T01"})
        self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.path.read_bytes(), before_rejections)
        self.assertEqual(self.hints(2), [])

        self.task_fact("task.accepted", "T02")
        self.assertCountEqual([hint["skip_seq"] for hint in self.hints(2)], [first["seq"], second["seq"]])
        self.activate(DRAWING_ID, 2)
        self.task_fact("task.resumed", "T01", reason="resume", capability_ref="offline")
        self.assertEqual([hint["skip_seq"] for hint in self.hints(2)], [second["seq"]])
        old = self.skip()
        self.assertNotIn("resume_after", self.store.verified_events()[old["seq"] - 1]["payload"])
        self.assertEqual([hint["skip_seq"] for hint in self.hints(2)], [second["seq"]])

        self.append("milestone.closed", {"milestone_id": MILESTONE, "evidence_digest": "c" * 64},
                    obj={"kind": "milestone", "id": MILESTONE}, role="validator")
        self.assertEqual(self.hints(1), [])
        self.assertIsNone(ledger_view.build_tier(self.root, 2, now=NOW))
        self.assertEqual(self.store.verified_events()[second["seq"] - 1], second)

        future_activation = "2026-01-01T00:02:00Z"
        resumed_at = "2026-01-01T00:01:00Z"
        self.register(DRAWING_ID, ("T01", "T02"), revision=3, active=True, milestone="M9")
        self.skip(resume_after="T02")
        self.task_fact("task.accepted", "T02")
        self.assertEqual(len(self.hints(2)), 1)
        self.register(DRAWING_ID, ("T01", "T02"), revision=4, milestone="M9")
        self.activate(DRAWING_ID, 4, at=future_activation)
        self.task_fact("task.resumed", "T01", at=resumed_at, reason="resume", capability_ref="offline")
        self.assertEqual(self.hints(2, now=datetime.fromisoformat(resumed_at)), [])

    def test_registered_revision_and_skip_kind_are_checked(self):
        self.register(DRAWING_ID, ("T01", "T05"), revision=2)
        before = self.store.last()
        for details in ({"resume_after": "T05"}, {"resume_after": "T02", "revision": 2},
                        {"resume_after": "T02", "kind": "superseded", "superseded_by": "T03"}):
            with self.subTest(details=details), self.assertRaises(PayloadSchemaError) as refused:
                self.skip(**details)
            self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.last(), before)
        self.skip(resume_after="T02")
        self.task_fact("task.accepted", "T02", revision=2)
        self.assertEqual(self.hints(2), [])

    def test_bare_task_uses_the_active_registered_drawing(self):
        other = "DRW-0002"
        self.register(other, ("T01", "T02"), revision=2)
        obj = {"kind": "task", "id": "T01"}
        payload = {"task_id": "T01", "kind": "deferred", "reason": "wait",
                   "capability_ref": "offline", "resume_after": "T02"}
        for replacement_owner in (None, "payload", "qualified", "bare"):
            with self.subTest(replacement_owner=replacement_owner):
                skip = self.append("task.skipped", payload, obj=obj)
                accepted = self.append("task.accepted", {"task_id": "T02"}, obj={"kind": "task", "id": "T02"})
                self.assertEqual([(hint["skip_seq"], hint["accepted_seq"]) for hint in self.hints(2)],
                                 [(skip["seq"], accepted["seq"])])
                self.assertEqual(skip["payload"]["drawing_id"], DRAWING_ID)
                self.assertNotIn("drawing_id", payload)
                if replacement_owner == "payload":
                    replacement = self.skip()
                elif replacement_owner:
                    replacement_obj = obj if replacement_owner == "bare" else {"kind": "task", "id": f"{DRAWING_ID}/T01"}
                    replacement = self.append("task.skipped", {key: value for key, value in payload.items() if key != "resume_after"},
                                              obj=replacement_obj)
                if replacement_owner:
                    self.assertNotIn("resume_after", replacement["payload"])
                    self.assertEqual(replacement["payload"].get("drawing_id"), DRAWING_ID)
                    self.assertEqual(self.hints(2), [])
                events = self.store.verified_events()
                for drawing in (DRAWING_ID, other):
                    self.assertEqual(set(plan_model.fold_skips(events, drawing)), {f"{DRAWING_ID}/T01"})
                resumed = self.append("task.resumed", {"task_id": "T01", "reason": "resume", "capability_ref": "offline"}, obj=obj)
                self.assertEqual(self.hints(2), [])
                self.assertEqual(resumed["payload"].get("drawing_id"), DRAWING_ID)
                after = self.store.verified_events()
                self.assertEqual(after[:-1], events)
                for drawing in (DRAWING_ID, other):
                    self.assertEqual(plan_model.fold_skips(after, drawing), {})

    def test_conflicting_skip_and_resume_coordinates_are_refused(self):
        self.skip(resume_after="T02")
        self.task_fact("task.accepted", "T02")
        expected_hints = self.hints(2)
        self.assertEqual(len(expected_hints), 1)
        before = self.store.path.read_bytes()
        payload = {"task_id": "T01", "drawing_id": DRAWING_ID, "reason": "reconsider", "capability_ref": "offline"}
        other_task = {"kind": "task", "id": "DRW-0002/T01"}
        conflicting_revision = {"kind": "task", "id": f"{DRAWING_ID}/T01", "rev": 1, "revision": 2}
        for obj in (other_task, conflicting_revision):
            for kind, details in (("task.resumed", payload), ("task.skipped", payload | {"kind": "deferred"})):
                with self.subTest(kind=kind, obj=obj):
                    with self.assertRaises(PayloadSchemaError) as refused:
                        self.append(kind, details, obj=obj)
                    self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        unpinned = {key: value for key, value in payload.items() if key != "drawing_id"}
        invalid = {"kind": "drawing", "id": ""}
        for kind, extra in (("task.resumed", {}), ("task.skipped", {"kind": "deferred"}),
                            ("task.skipped", {"kind": "deferred", "resume_after": "T02"})):
            with self.subTest(kind=kind, obj=invalid, extra=extra):
                with self.assertRaises(PayloadSchemaError) as refused:
                    self.append(kind, unpinned | extra, obj=invalid)
                self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.path.read_bytes(), before)
        self.assertEqual(self.hints(2), expected_hints)
        self.append("task.resumed", payload, obj={"kind": "task", "id": f"{DRAWING_ID}/T01"})
        for tier in (1, 2):
            self.assertEqual(self.hints(tier), [])
        self.assertEqual(plan_model.fold_skips(self.store.verified_events(), DRAWING_ID), {})

    def test_preupgrade_unowned_skip_and_new_pinned_resume_do_not_block_either_drawing(self):
        other = "DRW-0002"
        obj = {"kind": "task", "id": "T01"}
        authorization = {"task_id": "T01", "reason": "wait", "capability_ref": "offline"}
        with patch("codist.ledger_store.deferred_resume.is_lifecycle", return_value=False):
            legacy = self.append("task.skipped", authorization | {"kind": "deferred"}, obj=obj)
        self.assertNotIn("drawing_id", legacy["payload"])
        raw_legacy = self.store.path.read_bytes()
        for drawing in (DRAWING_ID, other):
            with self.subTest(drawing=drawing, phase="before resume"):
                events = self.store.verified_events()
                self.assertEqual(plan_model.fold_skips(events, drawing), {})
                self.assertEqual(plan_model.task_state(events, drawing, "T01"), "pending")
        resumed = self.append("task.resumed", authorization, obj=obj)
        self.assertEqual(resumed["payload"]["drawing_id"], DRAWING_ID)
        self.assertTrue(self.store.path.read_bytes().startswith(raw_legacy))
        for drawing in (DRAWING_ID, other):
            with self.subTest(drawing=drawing, phase="after resume"):
                self.assertEqual(plan_model.fold_skips(self.store.verified_events(), drawing), {})
        self.assertEqual(json.loads(ledger_view.build_tier(self.root, 2, now=NOW))["ambiguous_history"],
                         [{"seq": legacy["seq"], "reason": "missing_drawing_id"}])

        independent = self.skip(owner=other, task="T02", resume_after="T04")
        self.task_fact("task.accepted", "T04", owner=other)
        with patch("codist.ledger_store.deferred_resume.is_lifecycle", return_value=False):
            self.append("task.resumed", authorization | {"task_id": "T02"}, obj={"kind": "task", "id": "T02"})
        events = self.store.verified_events()
        for drawing in (DRAWING_ID, other):
            self.assertEqual(plan_model.fold_skips(events, drawing), {f"{other}/T02": independent["payload"]})
        self.assertEqual(plan_model.task_state(events, other, "T02"), "skipped")
        self.assertEqual([hint["skip_seq"] for hint in self.hints(2)], [independent["seq"]])

        self.append("task.resumed", authorization, obj=obj)
        events = self.store.verified_events()
        for drawing in (DRAWING_ID, other):
            with self.subTest(drawing=drawing, phase="duplicate resume"):
                with self.assertRaises(plan_model.SkipStateError):
                    plan_model.fold_skips(events, drawing)

    def test_legacy_resume_consumes_one_ambiguity_before_pinned_resume(self):
        obj = {"kind": "task", "id": "T01"}
        authorization = {"task_id": "T01", "reason": "reconsider", "capability_ref": "offline"}
        with patch("codist.ledger_store.deferred_resume.is_lifecycle", return_value=False):
            deferred = self.append("task.skipped", authorization | {"kind": "deferred"}, obj=obj)
            legacy_resume = self.append("task.resumed", authorization, obj=obj)
        events = self.store.verified_events()
        for drawing in (DRAWING_ID, "DRW-0002"):
            self.assertEqual(plan_model.fold_skips(events, drawing), {})
        ambiguity = json.loads(ledger_view.build_tier(self.root, 2, now=NOW))["ambiguous_history"]
        self.assertEqual([entry["seq"] for entry in ambiguity], [deferred["seq"], legacy_resume["seq"]])
        pinned = self.append("task.resumed", authorization, obj=obj)
        self.assertEqual(pinned["payload"]["drawing_id"], DRAWING_ID)
        after = self.store.verified_events()
        self.assertEqual(after[:-1], events)
        for drawing in (DRAWING_ID, "DRW-0002"):
            with self.subTest(drawing=drawing), self.assertRaises(plan_model.SkipStateError):
                plan_model.fold_skips(after, drawing)

    def test_unregistered_revision_retires_by_task_owner_without_becoming_acceptance_evidence(self):
        other = "DRW-0002"
        self.skip(resume_after="T02")
        self.task_fact("task.accepted", "T02", revision=2)
        self.assertEqual(self.hints(2), [])
        self.task_fact("task.accepted", "T02")
        authorization = {"task_id": "T01", "reason": "reconsider", "capability_ref": "offline"}
        for identity in ("T01", f"{DRAWING_ID}/T01"):
            for kind in ("task.skipped", "task.resumed"):
                with self.subTest(identity=identity, kind=kind):
                    self.skip(resume_after="T02")
                    self.assertEqual(len(self.hints(2)), 1)
                    payload = authorization | ({"kind": "deferred"} if kind == "task.skipped" else {})
                    fact = self.append(kind, payload, obj={"kind": "task", "id": identity, "rev": 2})
                    self.assertEqual(fact["payload"].get("drawing_id"), DRAWING_ID)
                    for tier in (1, 2):
                        self.assertEqual(self.hints(tier), [])
                    for drawing in (DRAWING_ID, other):
                        expected = {f"{DRAWING_ID}/T01": fact["payload"]} if kind == "task.skipped" else {}
                        self.assertEqual(plan_model.fold_skips(self.store.verified_events(), drawing), expected)

    def test_bare_task_without_active_drawing_and_conflicting_coordinates_are_rejected(self):
        payload = {"task_id": "T01", "kind": "deferred", "reason": "wait",
                   "capability_ref": "offline", "resume_after": "T02"}
        with self.assertRaises(PayloadSchemaError) as refused:
            self.append("task.skipped", payload | {"drawing_id": "DRW-0002"},
                        obj={"kind": "task", "id": f"{DRAWING_ID}/T01"})
        self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.root = self.root / "no-activation"
        self.store = Ledger(self.root)
        self.register(DRAWING_ID, ("T01", "T02"))
        before = self.store.last()
        with self.assertRaises(PayloadSchemaError) as refused:
            self.append("task.skipped", payload, obj={"kind": "task", "id": "T01"})
        self.assertEqual(refused.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.last(), before)

    def test_as_of_does_not_reassign_a_backdated_skip(self):
        self.assert_backdated_skip(resume_after="T02")

    def test_as_of_does_not_reassign_a_legacy_backdated_skip(self):
        self.assert_backdated_skip()

    def assert_backdated_skip(self, **dependency):
        self.task_fact("task.activated", "T01")
        self.task_fact("task.accepted", "T02")
        self.register(DRAWING_ID, ("T01", "T02"), revision=2)
        self.activate(DRAWING_ID, 2, at="2026-01-01T00:02:00Z")
        skip = self.skip(at="2026-01-01T00:01:00Z", **dependency)
        accepted = self.task_fact("task.accepted", "T02", at="2026-01-01T00:03:00Z")
        l1 = json.loads(ledger_view.build_tier(self.root, 1, now=datetime.fromisoformat(skip["at"])))
        self.assertEqual(l1["active_drawing"]["rev"], 1)
        self.assertEqual(l1["current_task"]["id"], "T01")
        self.assertEqual(l1["current_task"]["state"], "current")
        for tier in (1, 2):
            with self.subTest(tier=tier):
                self.assertEqual(self.hints(tier, now=datetime.fromisoformat(skip["at"])), [])
                self.assertEqual(self.hints(tier, now=datetime.fromisoformat("2026-01-01T00:02:00Z")), [])
                self.assertEqual([hint["accepted_seq"] for hint in self.hints(tier, now=datetime.fromisoformat(accepted["at"]))],
                                 [accepted["seq"]] if dependency else [])

    def test_historical_expiry_fails_closed_without_an_authentic_contract(self):
        self.skip(resume_after="T02")
        self.task_fact("task.accepted", "T02")
        self.register(DRAWING_ID, ("T01", "T02"), revision=2, active=True, milestone="M9")
        self.append("milestone.closed", {"milestone_id": MILESTONE, "evidence_digest": "c" * 64},
                    obj={"kind": "milestone", "id": MILESTONE}, role="validator")
        archive = self.root / "drawings" / "archive" / f"{DRAWING_ID}.rev1.md"
        authentic = archive.read_text(encoding="utf-8")
        archive.write_text(authentic.replace('"M8"', '"M7"'), encoding="utf-8")
        for problem in ("hash mismatch", "missing"):
            if problem == "missing":
                archive.unlink()
            for tier in (1, 2):
                with self.subTest(tier=tier, problem=problem):
                    with self.assertRaisesRegex(ValueError, rf"cannot verify registered drawing {DRAWING_ID} rev1"):
                        self.hints(tier)
