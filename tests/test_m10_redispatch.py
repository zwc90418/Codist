"""AC-216: explicit worker routing and backward-compatible task block records."""

import json
import subprocess
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from codist import channel_adapter, drawing_parse, flow_model, ledger_core, ledger_shapes, supervisor_converge, supervisor_judge, worker
from codist.drawing_schema import drawing_hash
from tests import test_m10_preflight as preflight
from tests import test_worker_entry as entry


MANIFEST = "dispatch/M9/redispatch-list.json"
DRAWING, TASK = entry.TARGET.split("/")
VERSION_1, VERSION_2 = flow_model.BLOCK_CODE_TABLE_V1, flow_model.BLOCK_CODE_TABLE_V2
NO_ROUTE = flow_model.BLOCK_NO_ROUTE
ERROR = "E_FIELD_OUT_OF_RANGE"


class Redispatch(unittest.TestCase):
    def fixture(self):
        harness = preflight.Preflight()
        self.addCleanup(harness.doCleanups)
        harness.setUp()
        self.repo, self.ledger, self.worker_cli = harness.fixture, harness.ledger, harness.worker_cli
        self.repo.add("milestone.closed", {"milestone_id": "M8", "evidence_digest": "c" * 64},
                      "milestone", "M8", role="validator")
        self.task = self.repo.drawing["tasks"][0]
        self.candidate = supervisor_judge.redispatch_brief(DRAWING, 1, self.task)
        self.repo.put(MANIFEST, [self.candidate])

    def close_drawing(self):
        self.repo.add("drawing.closed", {"drawing_id": DRAWING, "revision": 1,
                      "drawing_hash": drawing_hash(self.repo.drawing), "reason": "offline closure",
                      "capability_ref": "fixture-close", "scope": [], "handover": []},
                      "drawing", DRAWING, role="validator")

    def activate_revision(self, revision):
        drawing = {**self.repo.drawing, "revision": revision}
        self.repo.document(entry.DRAWING_DOC, "codist-drawing", drawing)
        self.repo.add("drawing.validated", {"drawing_id": DRAWING, "revision": revision, "prd": self.repo.prd_pin,
                      "drawing_hash": drawing_hash(drawing), "json_hash": "c" * 64, "milestone": "M8",
                      "task_ids": [task["task_id"] for task in drawing["tasks"]]}, "drawing", DRAWING,
                      role="validator", rev=revision)
        self.repo.add("drawing.activated", {"drawing": {"id": DRAWING, "rev": revision}}, "drawing", DRAWING, rev=revision)
        self.repo.add("task.activated", {"drawing_id": DRAWING, "task_id": TASK}, "task", entry.TARGET, rev=revision)

    def assert_refused(self, reason, *flags, judge_calls=1, code=ERROR):
        before = self.ledger.verified_events()
        with (patch.object(channel_adapter, "probe", side_effect=AssertionError("unexpected channel probe")) as probe,
              patch.object(channel_adapter, "execute", side_effect=AssertionError("unexpected channel execution")) as execute,
              patch.object(subprocess, "Popen", side_effect=AssertionError("unexpected process")) as spawn,
              patch.object(supervisor_judge, "judge_redispatch", wraps=supervisor_judge.judge_redispatch) as judge):
            status, output, errors = self.worker_cli("--dispatch-target", entry.TARGET, *flags)
        self.assertEqual((status, output), (2, ""), errors)
        self.assertIn(code, errors)
        self.assertIn(reason, errors)
        self.assertEqual(judge.call_count, judge_calls)
        probe.assert_not_called()
        execute.assert_not_called()
        spawn.assert_not_called()
        self.assertEqual(self.ledger.verified_events(), before)

    def assert_fake_dispatch(self):
        before = self.ledger.verified_events()
        with (patch.object(channel_adapter, "execute", wraps=channel_adapter.execute) as execute,
              patch.object(supervisor_judge, "judge_redispatch", wraps=supervisor_judge.judge_redispatch) as judge,
              patch.object(worker.next_tool, "recommendation", side_effect=AssertionError("implicit route used"))):
            status, output, errors = self.worker_cli("--dispatch-target", entry.TARGET)
        self.assertEqual(status, 0, (output, errors))
        judge.assert_called_once()
        execute.assert_called_once()
        group, request = execute.call_args.args
        self.assertEqual(group["channel"], "fake")
        self.assertIn(f'"target":"{entry.TARGET}"', request.prompt)
        self.assertEqual(json.loads(output)["terminal_state"], "ready_to_accept")
        self.assertEqual(self.ledger.verified_events(), before)

    def test_explicit_redispatch(self):
        self.fixture()
        facts = worker.next_tool.collect_facts(self.repo.root, events=self.ledger.verified_events())
        self.assertTrue(facts["milestone_closed"])
        self.assert_fake_dispatch()

        self.repo.put(MANIFEST, [{**self.candidate, "revision": 2}])
        self.assert_refused("revision mismatch")
        self.repo.put(MANIFEST, [self.candidate])

        self.close_drawing()
        events = self.ledger.verified_events()
        self.assertEqual(worker.next_tool._latest_drawing_for(events)["drawing_id"], DRAWING)
        self.assert_refused("drawing is closed")
        self.repo.add("drawing.reopened", {"drawing_id": DRAWING, "revision": 1, "reason": "offline reopen",
                      "approved_by": "operator", "capability_ref": "fixture-reopen", "scope": []}, "drawing", DRAWING)
        self.assert_fake_dispatch()

        self.repo.add("task.completed", {"drawing_id": DRAWING, "task_id": TASK}, "task", entry.TARGET)
        self.assert_refused("task already ended by task.completed")
        self.repo.add("task.blocked", {"drawing_id": DRAWING, "task_id": TASK, "code": "BLOCK_AUTH_REQUIRED",
                      "suggested_action": "Restore authority", "default_if_ignored": "Keep blocked"}, "task", entry.TARGET)
        self.repo.add("task.unblocked", {"drawing_id": DRAWING, "task_id": TASK, "to": "current"}, "task", entry.TARGET)
        self.assert_refused("task already ended by task.blocked")

    def test_redispatch_guards(self):
        self.fixture()
        frozen = self.repo.put("src/thing.py", "FROZEN = True\n")
        original = frozen.read_bytes()
        drawing_file = self.repo.root / entry.DRAWING_DOC
        authentic = drawing_file.read_bytes()
        events = self.ledger.verified_events()
        milestone_close = next(event for event in events if event["type"] == "milestone.closed")

        bad_summary = {**self.candidate["write_set"], "paths": ["src/frozen.py"]}
        self.repo.put(MANIFEST, [{**self.candidate, "write_set": bad_summary}])
        self.assert_refused("write-set drift")
        self.repo.put(MANIFEST, [self.candidate])
        drifted = deepcopy(self.repo.drawing)
        drifted["tasks"][0]["declarations"]["created"].append({"path": "src/frozen.py"})
        self.repo.document(entry.DRAWING_DOC, "codist-drawing", drifted)
        self.assert_refused("write-set drift")
        drawing_file.write_bytes(authentic)

        self.repo.add("task.accepted", {"drawing_id": DRAWING, "task_id": TASK}, "task", entry.TARGET)
        self.assert_refused("task already ended by task.accepted")
        self.close_drawing()
        self.assert_refused("drawing is closed")
        self.assertEqual(frozen.read_bytes(), original)
        self.assertEqual(drawing_file.read_bytes(), authentic)
        self.assertEqual([event for event in self.ledger.verified_events() if event["type"] == "milestone.closed"],
                         [milestone_close])

    def block_action(self, code, **fields):
        return supervisor_judge.JudgeAction("pause_stop", entry.TARGET, "No eligible route", {
            "code": code, "suggested_action": "Restore a verified route", "default_if_ignored": "Keep blocked", **fields,
        })

    def plan_block(self, code, **fields):
        action = supervisor_judge.validate_judge_action(self.block_action(code, **fields))
        return supervisor_judge.plan_action_event(action, now=entry.NOW)

    def test_accepted_task_cannot_be_redispatched_in_a_new_revision(self):
        self.fixture()
        self.activate_revision(7)
        self.repo.add("task.accepted", {"drawing_id": DRAWING, "task_id": TASK}, "task", entry.TARGET, rev=7)
        self.activate_revision(8)
        self.repo.put(MANIFEST, [supervisor_judge.redispatch_brief(DRAWING, 8, self.task)])
        facts = worker.next_tool.collect_facts(self.repo.root, events=self.ledger.verified_events())
        self.assertEqual((facts["active_contract"]["revision"], facts["current_task"]["task_id"]), (8, TASK))
        self.assert_refused("task already ended by task.accepted")

    def test_invalid_unrequested_rows_reject_the_whole_manifest(self):
        self.fixture()
        other = {"drawing_id": DRAWING, "task_id": "T99", "revision": 1}
        for manifest, reason in (
            (self.candidate, "must contain an array"),
            ([self.candidate, None], "row 2 requires"),
            ([self.candidate, {"drawing_id": DRAWING, "task_id": "T99"}], "row 2 requires"),
            ([self.candidate, other | {"revision": True}], "row 2 requires"),
            ([self.candidate, other, other | {"revision": 2}], "sorted and unique"),
            ([other, self.candidate], "sorted and unique"),
        ):
            with self.subTest(manifest=manifest):
                self.repo.put(MANIFEST, manifest)
                self.assert_refused(reason, judge_calls=0)
        self.repo.put(MANIFEST, [self.candidate, other])
        self.assert_fake_dispatch()

    def test_block_no_route(self):
        self.fixture()
        self.assertEqual(flow_model.blocked_codes(VERSION_2) - flow_model.blocked_codes(VERSION_1), {NO_ROUTE})
        self.assertEqual(flow_model.task_blocked_codes(VERSION_2),
                         flow_model.blocked_codes(VERSION_2) - {"BLOCK_LEDGER_UNRECOVERABLE"})
        cases = flow_model.ladder(VERSION_2)
        self.assertEqual({case.code for case in cases if case.tier == 4}, flow_model.blocked_codes(VERSION_2))
        self.assertEqual(flow_model.ladder_issues(version=VERSION_2), ())
        (no_route,) = [case for case in cases if case.code == NO_ROUTE]
        self.assertEqual((no_route.tier, no_route.object_kind), (4, "task"))
        self.assertTrue(flow_model.handle_failure(no_route, version=VERSION_2).human_required)

        before = self.ledger.verified_events()
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        self.assertEqual(self.ledger.verified_events(), before)
        self.assertEqual((planned.event_type, planned.actor_role, planned.obj["id"]),
                         ("task.blocked", "supervisor", entry.TARGET))
        ledger_core.validate_payload(planned.event_type, planned.payload)
        self.repo.add(planned.event_type, planned.payload, planned.obj["kind"], planned.obj["id"], role=planned.actor_role)
        after = self.ledger.verified_events()
        self.assertEqual(after[:-1], before)
        recorded = after[-1]["payload"]
        self.assertEqual(recorded, planned.payload)
        brief = supervisor_judge.redispatch_brief(DRAWING, 1, self.task, blocked_seq=after[-1]["seq"], events=after)
        manifest = self.repo.put(MANIFEST, [brief])
        (candidate,) = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertEqual(candidate, brief)
        self.assertEqual((candidate["block_code"], candidate["block_code_table"], candidate["reason"], candidate["suggested_action"]),
                         (NO_ROUTE, VERSION_2, recorded["reason"], recorded["suggested_action"]))
        self.assert_refused("task already ended by task.blocked")
        self.assertEqual(supervisor_converge.active_block_codes(after), {after[-1]["seq"]: NO_ROUTE})
        gate = supervisor_converge.ConvergenceAuthorityGate()
        self.assertTrue(gate.guard_dispatch(before, target=entry.TARGET, now=entry.NOW).allowed)
        with self.assertRaisesRegex(supervisor_converge.ConvergenceError, NO_ROUTE) as refused:
            gate.guard_dispatch(after, target=entry.TARGET, now=entry.NOW)
        self.assertEqual(refused.exception.code, supervisor_converge.AMEND_OUT_OF_SCOPE)

    def test_reactivation_does_not_clear_active_tier_four_block(self):
        self.fixture()
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        blocked = self.repo.add(planned.event_type, planned.payload, "task", entry.TARGET)
        self.repo.add("task.activated", {"drawing_id": DRAWING, "task_id": TASK}, "task", entry.TARGET)
        events = self.ledger.verified_events()
        brief = supervisor_judge.redispatch_brief(DRAWING, 1, self.task, blocked_seq=blocked["seq"], events=events)
        self.repo.put(MANIFEST, [brief])
        facts = worker.next_tool.collect_facts(self.repo.root, events=events)
        supervisor_judge.judge_redispatch(brief, facts, events, now=entry.NOW)
        self.assertTrue(worker.doctor.preflight(self.repo.root, "worker", now=entry.NOW)["ok"])

        self.assert_refused(f"is blocked ({NO_ROUTE})", code=supervisor_converge.AMEND_OUT_OF_SCOPE)

    def test_unversioned_loop_only_code_cannot_be_appended_to_task(self):
        self.fixture()
        payload = {**self.plan_block("BLOCK_AUTH_REQUIRED").payload, "code": "BLOCK_LEDGER_UNRECOVERABLE"}
        self.assertNotIn("block_code_table", payload)
        before = self.ledger.verified_events()
        with self.assertRaises(ledger_core.PayloadSchemaError) as refused:
            self.repo.add("task.blocked", payload, "task", entry.TARGET)
        self.assertEqual(refused.exception.code, ERROR)
        self.assertEqual(self.ledger.verified_events(), before)

    def test_task_block_codes_require_a_task_envelope(self):
        self.fixture()
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        before = self.ledger.verified_events()
        with self.assertRaises(ledger_core.PayloadSchemaError) as refused:
            self.repo.add(planned.event_type, planned.payload, "system", entry.TARGET)
        self.assertEqual(refused.exception.code, ERROR)
        self.assertEqual(self.ledger.verified_events(), before)

        recorded = self.repo.add(planned.event_type, planned.payload, "task", entry.TARGET)
        after = self.ledger.verified_events()
        self.assertEqual(after, [*before, recorded])
        self.assertEqual(supervisor_converge.active_block_codes(after), {recorded["seq"]: NO_ROUTE})

    def test_verified_events_rejects_rehashed_block_with_system_envelope(self):
        self.fixture()
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        before = self.ledger.verified_events()
        recorded = self.repo.add(planned.event_type, planned.payload, "task", entry.TARGET)
        self.assertEqual(self.ledger.verified_events(), [*before, recorded])

        wrong_envelope = {**recorded, "object": {**recorded["object"], "kind": "system"}}
        wrong_envelope["hash"] = ledger_core.envelope_hash(wrong_envelope)
        segment = self.ledger.path
        lines = segment.read_bytes().splitlines(keepends=True)
        segment.write_bytes(b"".join(lines[:-1]) + ledger_core.canonical_bytes(wrong_envelope) + b"\n")

        with self.assertRaises(ledger_core.LedgerError) as refused:
            self.ledger.verified_events()
        self.assertNotIsInstance(refused.exception, ledger_core.PayloadSchemaError)
        self.assertEqual(refused.exception.code, "E_SEGMENT_TAMPERED")

    def assert_ledger_append_rejects_invalid_ninth_code_versions(self):
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        self.assertEqual(ledger_shapes.block_code_table_violations(planned.payload), [])
        before = self.ledger.verified_events()
        unversioned = {key: value for key, value in planned.payload.items() if key != "block_code_table"}
        cases = (
            ("missing version", unversioned, ERROR),
            ("v1 ninth code", {**planned.payload, "block_code_table": VERSION_1}, ERROR),
            ("unknown version", {**planned.payload, "block_code_table": "BLOCK_CODE_TABLE@99"}, ERROR),
            ("loop-only code", {**planned.payload, "code": "BLOCK_LEDGER_UNRECOVERABLE"}, ERROR),
            ("unknown key", {**planned.payload, "unknown": True}, "E_SEGMENT_TAMPERED"),
            ("invalid version type", {**planned.payload, "block_code_table": 99}, "E_SEGMENT_TAMPERED"),
            ("unknown key and missing version", {**unversioned, "unknown": True}, "E_SEGMENT_TAMPERED"),
        )
        for case, payload, expected in cases:
            with self.subTest(case=case):
                with self.assertRaises(ledger_core.PayloadSchemaError) as refused:
                    self.repo.add(planned.event_type, payload, planned.obj["kind"], planned.obj["id"], role=planned.actor_role)
                self.assertEqual(self.ledger.verified_events(), before)
                self.assertEqual(refused.exception.code, expected)

        rehashed = {**before[-1], "payload": unversioned}
        rehashed["hash"] = ledger_core.envelope_hash(rehashed)
        with self.assertRaises(ledger_core.PayloadSchemaError) as refused:
            ledger_core.verify_chain([*before[:-1], rehashed])
        self.assertEqual(refused.exception.code, "E_SEGMENT_TAMPERED")

    def test_brief_requires_verified_matching_block_event(self):
        self.fixture()
        planned = self.plan_block(NO_ROUTE, block_code_table=VERSION_2)
        other_drawing = "DRW-0099"
        self.repo.add("task.blocked", {**planned.payload, "drawing_id": other_drawing}, "task", f"{other_drawing}/{TASK}")
        other = self.ledger.verified_events()[-1]
        self.repo.add("task.blocked", {key: value for key, value in planned.payload.items() if key != "drawing_id"}, "task", TASK)
        unscoped = self.ledger.verified_events()[-1]
        self.assertNotIn("drawing_id", unscoped["payload"])
        self.repo.add("task.blocked", planned.payload, "task", entry.TARGET)
        old = self.ledger.verified_events()[-1]
        self.activate_revision(2)
        events = self.ledger.verified_events()
        for revision, event in ((1, other), (1, unscoped), (2, old)):
            with self.subTest(revision=revision, seq=event["seq"]), self.assertRaises(supervisor_judge.JudgeError) as refused:
                supervisor_judge.redispatch_brief(DRAWING, revision, self.task, blocked_seq=event["seq"], events=events)
            self.assertEqual(refused.exception.code, ERROR)
        forged = deepcopy(events)
        forged[old["seq"] - 1]["payload"]["reason"] = "not a verified reason"
        with self.assertRaisesRegex(supervisor_judge.JudgeError, "verified ledger chain"):
            supervisor_judge.redispatch_brief(DRAWING, 1, self.task, blocked_seq=old["seq"], events=forged)

    def test_flags_mutually_exclusive(self):
        self.fixture()
        self.assert_refused("mutually exclusive; use only one", "--target", entry.TARGET, judge_calls=0)

    def test_v1_readable_and_unversioned_ninth_code_rejected(self):
        expected = {"BLOCK_CONFIRM_REQUIRED", "BLOCK_AMEND_BUDGET", "BLOCK_SCOPE_CHANGE", "BLOCK_AUTH_REQUIRED",
                    "BLOCK_REVIEW_WAIVER", "BLOCK_REQUIREMENT_CONFLICT", "BLOCK_VERDICT_CONFLICT", "BLOCK_LEDGER_UNRECOVERABLE"}
        self.assertEqual(flow_model.blocked_codes(VERSION_1), expected)
        self.assertEqual(flow_model.ladder_issues(version=VERSION_1), ())
        self.fixture()
        before = self.ledger.verified_events()
        appended = []
        for code in sorted(flow_model.task_blocked_codes(VERSION_1)):
            planned = self.plan_block(code)
            self.assertNotIn("block_code_table", planned.payload)
            appended.append(self.repo.add(planned.event_type, planned.payload, "task", entry.TARGET))
        events = self.ledger.verified_events()
        replay = events[len(before):]
        self.assertEqual(replay, appended)
        self.assertEqual({event["payload"]["code"] for event in replay}, expected - {"BLOCK_LEDGER_UNRECOVERABLE"})
        self.assertEqual(supervisor_converge.active_block_codes(events), {event["seq"]: event["payload"]["code"] for event in replay})
        for event in replay:
            payload = event["payload"]
            brief = supervisor_judge.redispatch_brief(DRAWING, 1, self.task, blocked_seq=event["seq"], events=events)
            self.assertEqual(brief["block_code"], payload["code"])
            self.assertIsNone(brief["block_code_table"])
            self.assertNotIn("block_code_table", payload)

        for fields in ({"block_code_table": VERSION_1}, {"block_code_table": "BLOCK_CODE_TABLE@99"}, {}):
            with self.subTest(fields=fields), self.assertRaises(supervisor_judge.JudgeError) as refused:
                self.plan_block(NO_ROUTE, **fields)
            self.assertEqual(refused.exception.code, ERROR)
        self.assert_ledger_append_rejects_invalid_ninth_code_versions()

    def test_redispatch_list_matches_registered_drawing(self):
        root = Path(__file__).resolve().parents[1]
        rows = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
        block, issues = drawing_parse.parse_document((root / "drawings/DRW-0048.md").read_text(encoding="utf-8"))
        self.assertFalse(issues)
        (task,) = [task for task in block["tasks"] if task["task_id"] == "T03"]
        self.assertEqual(rows, [supervisor_judge.redispatch_brief(block["drawing_id"], block["revision"], task)])
