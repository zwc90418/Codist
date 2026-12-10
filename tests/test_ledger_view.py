"""AC-190: canonical L1/L2 bytes from a real temporary ledger."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from codist import dispatch as dispatch_api
from codist.bootstrap import init_skeleton
from codist import findings, flow_model, ledger_core, ledger_query, ledger_shapes, ledger_view, review_debt
from codist.canonical import canonical_bytes
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append
from tests.test_ledger_write_tx import seed_grant_revoked


AT = "2026-01-01T00:00:00Z"
NOW = datetime.fromisoformat("2026-01-02T00:00:00Z")
EXPIRY = "2026-01-03T00:00:00Z"
DRAWING = {"kind": "drawing", "id": "DRW-0001", "rev": 1}
TASK = {"task_id": "T01", "drawing_id": "DRW-0001"}
TARGET = "DRW-0001/T01"


class LedgerView(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = Ledger(self.root)
        self.config_home = self.root / "home"
        self.home_override = patch.dict(os.environ, {"CODIST_HOME": str(self.config_home)})
        self.home_override.start()
        self.addCleanup(self.home_override.stop)
        self.drawing = {
            "schema": "codist/drawing@7", "drawing_id": "DRW-0001", "revision": 1,
            "milestone": "M8A", "prd": {"id": "PRD-0001", "rev": 37, "hash": "a" * 64},
            "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 25, "hash": "b" * 64}},
            "tasks": [
                {"task_id": "T01", "title": "实现账本只读投影", "traces": {"ac_refs": ["AC-190"]}},
                {"task_id": "T02", "title": "暂缓的工作"},
                {"task_id": "T03", "title": "独立依赖"},
            ],
            "forbidden": ["ledger/**", "**/REGISTRY.json"],
        }
        self.register_drawing(self.drawing)
        self.add("task.activated", TASK)

    def register_drawing(self, drawing):
        drawing_id = drawing["drawing_id"]
        path = self.root / "drawings" / f"{drawing_id}.md"
        path.parent.mkdir(exist_ok=True)
        fence = chr(96) * 3
        path.write_text(f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8")
        revision = drawing["revision"]
        obj = {"kind": "drawing", "id": drawing_id, "rev": revision}
        self.add("drawing.validated", {
            "drawing_id": drawing_id, "revision": revision, "prd": drawing["prd"],
            "drawing_hash": drawing_hash(drawing), "json_hash": "c" * 64,
            "task_ids": [task["task_id"] for task in drawing["tasks"]], "milestone": "M8A",
        }, obj=obj, role="validator")
        self.add("drawing.activated", {"drawing": {"id": drawing_id, "rev": revision}}, obj=obj)

    def add(self, event_type, payload, *, obj=None, role="supervisor", at=AT, cause_seq=None):
        actor = {"role": role, "id": "offline"}
        obj = obj or {"kind": "task", "id": TARGET}
        if event_type in ledger_core.REGISTRATION_EVENTS:
            return fixture_append(self.store, event_type, actor, obj, payload, at=at, cause_seq=cause_seq)
        if event_type == "grant.revoked":
            return seed_grant_revoked(self.store, actor, obj, payload, at=at, cause_seq=cause_seq)
        return self.store.append(event_type, actor, obj, payload, at=at, cause_seq=cause_seq)

    def view(self, tier, **kwargs):
        return ledger_view.build_tier(self.root, tier, **({"now": NOW} | kwargs))

    def test_initialized_empty_ledger_projects_zero_events_but_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            init_skeleton(root, "demo")
            first = ledger_view.build_tier(root, 1, now=NOW)
            view = json.loads(first)
            self.assertIsNone(view["current_task"])
            self.assertIsNone(view["active_drawing"])
            self.assertEqual(view["pins"], {})
            self.assertIsNone(ledger_view.build_tier(root, 2, now=NOW))
            for name in ("HEAD.json", "archive", "current.jsonl"):
                with self.subTest(name=name):
                    bad = root / "ledger" / name
                    if name == "archive":
                        bad.mkdir()
                    else:
                        bad.write_bytes(b"not JSON\n")
                    try:
                        for tier in (1, 2):
                            with self.assertRaises((ledger_core.LedgerError, ValueError)):
                                ledger_view.build_tier(root, tier, now=NOW)
                    finally:
                        bad.rmdir() if bad.is_dir() else bad.unlink()
            self.assertEqual(ledger_view.build_tier(root, 1, now=NOW), first)

    def review(self, review_id, dispatch_id="offline", *, task_id="T01", obj=None):
        payload = {"review_id": review_id, "dispatch_id": dispatch_id, "package": {},
                   "channels": [], "rubric": "offline", "checklist": {}}
        if task_id is not None:
            payload["task_id"] = task_id
        return self.add("review.requested", payload, obj=obj or {"kind": "review", "id": review_id})

    def note(self, note_id, *, affects_current=True, at=AT):
        return self.add("note.recorded", {
            "note_id": note_id, "kind": "risk", "affects_current": affects_current, "text": note_id,
        }, obj={"kind": "note", "id": note_id}, role="worker", at=at)

    def close_note(self, note):
        self.add("note.closed", {"note_seq": note["seq"], "disposition": "resolved", "reason": "done"})

    def dispatch(self, dispatch_id, *, outcome="timeout", target=TARGET, blocked_code=None):
        self.start_dispatch(dispatch_id, target=target)
        self.end_dispatch(dispatch_id, outcome=outcome, blocked_code=blocked_code)

    def start_dispatch(self, dispatch_id, *, target=TARGET, task_id="T01", revision=1, drawing_id="DRW-0001"):
        obj = {"kind": "dispatch", "id": dispatch_id}
        spec = dispatch_api.DispatchSpec(dispatch_id, "worker", target, dispatch_api.Runner("fake", "offline", "fixture"),
                                         10, "dispatch/prompt.md", "c" * 64, stage="build",
                                         drawing_id=drawing_id, drawing_revision=revision)
        extras = {"task_id": task_id} if task_id is not None else {}
        requested = self.add("dispatch.requested", dispatch_api.requested_payload(spec) | extras, obj=obj)
        self.add("dispatch.started", {"dispatch_id": dispatch_id, "prompt_sha256": "e" * 64}, obj=obj)
        return requested

    def end_dispatch(self, dispatch_id, *, outcome="timeout", blocked_code=None, task_id=None):
        extras = {"task_id": task_id} if task_id is not None else {}
        return self.add("dispatch.ended", {
            "dispatch_id": dispatch_id, "outcome": outcome, "exit_code": None,
            "error_class": "run_timeout" if outcome == "timeout" else None,
            "excerpt": {"stderr": "not part of the summary"}, "tier": None, "blocked_code": blocked_code,
        } | extras, obj={"kind": "dispatch", "id": dispatch_id})

    def grant(self, grant_id, *, expiry=EXPIRY, target=TARGET, drawing_id="DRW-0001", milestone="M8A"):
        self.add("grant.issued", {
            "grant_id": grant_id, "task": target, "owner": "operator",
            "scope": {"drawings": [drawing_id], "milestones": [milestone]},
            "expires_at": expiry, "capability_ref": "offline", "reason": "fixture",
        }, obj={"kind": "grant", "id": grant_id})

    def write_debt(self, status):
        debt = review_debt.p2_path(self.root)
        debt.parent.mkdir(exist_ok=True)
        row = {"id": "debt-waiver", "severity": "p2", "status": status, "artifact": "drawings/DRW-0001.md",
               "owner": "offline", "due": "2026-01-03", "summary": "fixture"}
        if status == "waived":
            row["waiver"] = {"authorization": "operator@offline:fixture", "expires_at": EXPIRY}
        debt.write_bytes(canonical_bytes({"schema": "codist/p2-debt@1", "items": [row]}))

    def cli(self, *args):
        source = Path(ledger_view.__file__).resolve().parents[1]
        env = os.environ | {"CODIST_HOME": str(self.config_home), "PYTHONPATH": str(source)}
        return subprocess.run([sys.executable, "-m", "codist.ledger", "view", "--root", str(self.root), *args],
                              env=env, capture_output=True, check=False, timeout=15)

    def review_fact(self, identity, *, grant=False, expiry=EXPIRY):
        method = self.store.record_grant if grant else self.store.record_waiver
        event, created = method({"object": identity, "reason": "temporary", "expires_at": expiry,
                                 "authorization": "operator@offline:fixture"},
                                actor={"role": "supervisor", "id": "offline"}, at=AT)
        self.assertTrue(created)
        return event

    def files(self):
        return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def test_rebuilds_l1_l2_byte_for_byte(self):
        self.dispatch("round-1")
        self.dispatch("round-2", target="drw-0001/T01")
        self.add("task.blocked", TASK | {"code": "BLOCK_AUTH_REQUIRED", "suggested_action": "fix", "default_if_ignored": "wait"})
        self.add("operator.override", {"scope": {"drawing_id": "DRW-0001", "revision": 1},
                                       "reason": "approved", "capability_ref": "offline"})
        self.grant("live-grant")
        self.grant("unrelated-grant", target="DRW-0002/T01")
        self.note("wake")
        self.note("audit only", affects_current=False)
        self.write_debt("waived")
        skip = self.add("task.skipped", {
            "task_id": "T02", "kind": "deferred", "resume_after": "T03", "reason": "wait",
            "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T02"})
        for tier in (1, 2):
            self.assertNotIn("deferred", json.loads(self.view(tier)))
        accepted = self.add("task.accepted", {"task_id": "T03"}, obj={"kind": "task", "id": "DRW-0001/T03"})
        hint = {"drawing_id": "DRW-0001", "revision": 1, "task_id": "T02", "skip_seq": skip["seq"],
                "resume_after": "T03", "accepted_seq": accepted["seq"], "hint": "待恢复原任务"}
        original = self.files()
        first, second = (self.view(tier) for tier in (1, 2))
        self.assertEqual(self.files(), original)
        l1, l2 = json.loads(first), json.loads(second)
        self.assertLessEqual(len(first), 1024)
        self.assertEqual(l1["milestone"], "M8A")
        self.assertEqual(l1["stage"], "build")
        self.assertEqual(l1["active_drawing"], {"id": "DRW-0001", "rev": 1})
        self.assertEqual(l1["pins"], {"prd": self.drawing["prd"], "arch": self.drawing["architecture"]["arch"]})
        self.assertEqual(l1["current_task"], {"id": "T01", "goal": "实现账本只读投影", "state": "blocked", "attempt": 2})
        self.assertEqual(l1["blocked_codes"], ["BLOCK_AUTH_REQUIRED"])
        self.assertEqual(l1["forbidden"], ["**/REGISTRY.json", "ledger/**"])
        self.assertEqual(set(l2), {"overrides", "grants", "waivers", "deferred", "notes", "last_failure"})
        self.assertEqual(l2["overrides"][0]["reason"], "approved")
        self.assertEqual([item["grant_id"] for item in l2["grants"]], ["live-grant"])
        self.assertEqual([item["id"] for item in l2["waivers"]], ["debt-waiver"])
        self.assertEqual(l1["deferred"], [hint])
        self.assertEqual(l2["deferred"], [hint])
        self.assertEqual([item["note_id"] for item in l2["notes"]], ["wake"])
        self.assertEqual(l2["last_failure"]["dispatch_id"], "round-2")
        self.assertNotIn(b"not part of the summary", second)
        self.store.head_path.unlink()
        cacheless = self.files()
        for tier, expected in ((1, first), (2, second)):
            self.assertEqual(self.view(tier), expected)
        self.assertEqual(self.files(), cacheless)
        print(f"AC-190/c1 canonical L1={len(first)} bytes, L2={len(second)} bytes; no writes, cacheless replay identical")

    def test_excludes_closed_items_and_higher_tiers(self):
        self.close_note(self.note("closed"))
        self.note("silent", affects_current=False)
        self.grant("revoked")
        self.add("grant.revoked", {"grant_id": "revoked", "reason": "done", "capability_ref": "offline"})
        self.grant("expired", expiry=NOW.isoformat())
        self.dispatch("failed")
        self.dispatch("fixed", outcome="returned")
        self.write_debt("closed")
        identity = {"kind": "drawing", "id": "DRW-0001", "revision": 1}
        self.review_fact(identity, expiry=NOW.isoformat())
        self.note("future", at="2026-01-03T00:00:00Z")
        for relative in ("ledger/tier-3.json", "ledger/tier-4.json", "drawings/RUN-DEBT.json",
                         "arch/layers-allowlist.json", "reviews/REVIEW-DEBT.json"):
            path = self.root / relative
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"not a projection input")
        allowed = {self.store.path, self.store.head_path, self.root / "drawings" / "DRW-0001.md",
                   review_debt.p2_path(self.root), self.config_home / "agents.json",
                   self.root / ".codist" / "agents.json"}
        path_open = Path.open

        def watched(path, *args, **kwargs):
            self.assertIn(path, allowed, f"unexpected input: {path.name}")
            return path_open(path, *args, **kwargs)

        with patch.object(Path, "open", watched):
            self.assertIsNotNone(self.view(1))
            self.assertIsNone(self.view(2))
            for tier in (4, 5):
                with self.assertRaises(ledger_view.ViewInputError) as rejected:
                    self.view(tier)
                self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
        print("AC-190/c2 closed/revoked/expired/recovered items absent; no L3/L4 inputs opened")

    def test_dispatch_inlines_l1_and_only_active_l2(self):
        config = self.root / ".codist" / "agents.json"
        config.parent.mkdir()
        config.write_text('{"max_self_review_rounds":4}', encoding="utf-8")
        self.review("first")
        self.review("second")
        self.review("other-task", task_id="T02")
        ordinary = self.view(1)
        self.assertLessEqual(len(ordinary), 1024)
        self.assertEqual(json.loads(ordinary)["self_review"], {"limit": 4, "rounds": 2})
        self.assertEqual(json.loads(ordinary)["current_task"]["attempt"], 0)
        self.assertIsNone(self.view(2))
        open_note = self.note("needs attention")
        self.assertEqual(json.loads(self.view(2))["notes"][0]["note_id"], "needs attention")
        self.close_note(open_note)
        self.assertIsNone(self.view(2))
        denied = self.cli("--tier", "5")
        self.assertEqual((denied.returncode, denied.stdout), (3, b""))
        self.assertTrue(denied.stderr.startswith(b"E_FIELD_OUT_OF_RANGE:"), denied.stderr)
        print(f"AC-190/c3 provider L1={len(ordinary)} bytes; self-review 2/4; L2 None -> present -> None")
        print("W-06 invalid tier exit=3 E_FIELD_OUT_OF_RANGE; stdout=0 bytes")

    def test_cli_emits_real_tiers_and_no_empty_l2_placeholder(self):
        run = self.cli
        help_result = run("--tier", "1", "--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn(b"{1,2,3}", help_result.stdout)
        self.assertEqual(run().returncode, 3)
        self.dispatch("cli-run", outcome="returned")
        self.review("cli-first")
        self.review("cli-second")
        note = self.note("CLI active note")
        before = self.files()
        first, second = run("--tier", "1"), run("--tier", "2")
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, self.view(1))
        self.assertEqual(json.loads(first.stdout)["self_review"], {"limit": 3, "rounds": 2})
        self.assertEqual(second.stdout, self.view(2))
        self.assertEqual(self.files(), before)
        self.close_note(note)
        empty = run("--tier", "2")
        self.assertEqual((empty.returncode, empty.stdout, empty.stderr), (0, b"", b""))
        print(f"CLI_PROOF tier=1 exit=0 bytes={len(first.stdout)} {first.stdout.decode('utf-8')}")
        print(f"CLI_PROOF tier=2 exit=0 bytes={len(second.stdout)} {second.stdout.decode('utf-8')}")
        print("CLI_PROOF empty tier=2 exit=0 bytes=0; help exit=0; missing tier exit=3")

    def test_close_and_reopen_latest_activation_without_revision_fallback(self):
        revised = self.drawing | {"revision": 2, "prd": self.drawing["prd"] | {"rev": 38}}
        self.dispatch("old-failure")
        self.register_drawing(revised)
        self.add("task.activated", TASK)
        self.assertEqual(json.loads(self.view(2))["last_failure"]["dispatch_id"], "old-failure")
        self.add("drawing.closed", {"drawing_id": "DRW-0001", "revision": 2, "drawing_hash": drawing_hash(revised),
                                    "reason": "complete", "capability_ref": "offline", "scope": [], "handover": []},
                 obj=DRAWING | {"rev": 2}, role="validator")
        closed = json.loads(self.view(1))
        self.assertIsNone(closed["active_drawing"])
        self.assertIsNone(closed["current_task"])
        self.assertIsNone(self.view(2))
        self.add("drawing.reopened", {"drawing_id": "DRW-0001", "revision": 2, "reason": "new review",
                                      "approved_by": "operator", "capability_ref": "offline", "scope": []},
                 obj=DRAWING | {"rev": 2})
        reopened = json.loads(self.view(1))
        self.assertEqual(reopened["active_drawing"], {"id": "DRW-0001", "rev": 2})
        self.assertEqual(reopened["pins"]["prd"]["rev"], 38)
        self.assertEqual(reopened["current_task"]["id"], "T01")
        self.assertEqual(reopened["current_task"]["attempt"], 1)
        self.assertIsNone(self.view(2))

    def test_task_review_and_unblock_preserve_workflow_state(self):
        self.dispatch("completed-run", outcome="returned")
        self.add("task.completed", TASK)
        self.review("check", "completed-run")
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)
        for state in (flow_model.REPAIRING, flow_model.COMPLETED, flow_model.REVIEWING):
            self.add("task.blocked", TASK | {"code": "BLOCK_AUTH_REQUIRED", "suggested_action": "fix",
                                            "default_if_ignored": "wait"})
            self.add("task.unblocked", TASK | {"to": state})
            self.assertEqual(json.loads(self.view(1))["current_task"]["state"], state)

    def test_late_events_for_old_revision_cannot_change_current_task(self):
        self.register_drawing(self.drawing | {"revision": 2})
        current = {"kind": "task", "id": TARGET, "rev": 2}
        stale = current | {"rev": 1}
        self.add("task.activated", TASK, obj=current)
        self.add("task.completed", TASK, obj=current)
        self.add("review.requested", {"review_id": "stale", "dispatch_id": "offline", "package": {},
                                      "channels": [], "rubric": "offline", "checklist": {}}, obj=stale)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        code = "BLOCK_AUTH_REQUIRED"
        self.add("task.blocked", TASK | {"code": code, "suggested_action": "fix", "default_if_ignored": "wait"}, obj=current)
        self.add("task.accepted", TASK, obj=stale)
        self.add("task.accepted", TASK, obj=DRAWING)
        self.add("task.unblocked", TASK | {"to": flow_model.CURRENT}, obj=stale)
        view = json.loads(self.view(1))
        self.assertEqual(view["active_drawing"]["rev"], 2)
        self.assertEqual(view["current_task"]["state"], flow_model.BLOCKED)
        self.assertEqual(view["blocked_codes"], [code])

    def test_unblock_retires_failure_without_new_dispatch(self):
        code = "BLOCK_AUTH_REQUIRED"
        self.dispatch("blocked-run", blocked_code=code)
        self.add("task.blocked", TASK | {"code": code, "suggested_action": "allow", "default_if_ignored": "wait"})
        self.assertEqual(json.loads(self.view(1))["blocked_codes"], [code])
        self.assertEqual(json.loads(self.view(2))["last_failure"]["dispatch_id"], "blocked-run")
        self.add("task.unblocked", TASK | {"to": flow_model.CURRENT})
        self.assertEqual(json.loads(self.view(1))["blocked_codes"], [])
        self.assertIsNone(self.view(2))
        self.dispatch("failed-again", blocked_code=code)
        self.assertEqual(json.loads(self.view(2))["last_failure"]["dispatch_id"], "failed-again")
        self.add("task.completed", TASK)
        self.assertEqual(json.loads(self.view(1))["blocked_codes"], [])
        self.assertIsNone(self.view(2))

    def test_recorded_grants_revoke_by_each_authoritative_link(self):
        identities = [{"kind": "arch", "id": "ARCH-0001", "revision": 25},
                      {"kind": "prd", "id": "PRD-0001", "revision": 37},
                      {"kind": "drawing", "id": "DRW-0001", "revision": 1}]
        events = [self.review_fact(identity, grant=True) for identity in identities]
        self.assertEqual(len(json.loads(self.view(2))["grants"]), 3)
        for index, (event, field) in enumerate(zip(events, ("grant_id", "capability_ref", "cause_seq"), strict=True)):
            payload = {"grant_id": "offline", "capability_ref": "offline", "reason": "withdrawn"}
            if field != "cause_seq":
                payload[field] = f"{ledger_core.GRANT_RECORDED}#{event['seq']}"
            self.add("grant.revoked", payload, cause_seq=event["seq"] if field == "cause_seq" else None)
            result = self.view(2)
            if index == 2:
                self.assertIsNone(result)
            else:
                self.assertCountEqual([entry["object"] for entry in json.loads(result)["grants"]], identities[index + 1:])

    def test_passing_review_does_not_revoke_waiver_before_expiry(self):
        identity = {"kind": "arch", "id": "ARCH-0001", "revision": 25}
        self.review_fact(identity)
        self.add("review.received", {"review_id": "clean", "dispatch_id": "offline", "verdict": "pass",
                                     "counts": {}, "findings": [], "report": {}},
                 obj={"kind": "arch", "id": "ARCH-0001", "rev": 25}, role="reviewer")
        self.assertEqual(json.loads(self.view(2))["waivers"][0]["object"], identity)
        self.assertIsNone(self.view(2, now=datetime.fromisoformat(EXPIRY)))
        cli = self.cli("--tier", "2")
        self.assertEqual((cli.returncode, cli.stdout, cli.stderr), (0, b"", b""))

    def test_issued_grants_are_scoped_to_task_drawing_and_milestone(self):
        self.grant("other-drawing", drawing_id="DRW-0002")
        self.grant("other-milestone", milestone="M9")
        self.assertIsNone(self.view(2))
        self.grant("matches")
        self.assertEqual([grant["grant_id"] for grant in json.loads(self.view(2))["grants"]], ["matches"])

    def test_waivers_and_grants_follow_current_ac_and_prd_revision(self):
        identity = {"kind": "ac", "id": "AC-190", "revision": 37}
        self.review_fact(identity | {"id": "AC-191"})
        self.review_fact(identity | {"revision": 36}, grant=True)
        self.assertIsNone(self.view(2))
        self.review_fact(identity)
        self.review_fact(identity, grant=True)
        projected = json.loads(self.view(2))
        self.assertEqual([row["object"] for row in projected["waivers"]], [identity])
        self.assertEqual([row["object"] for row in projected["grants"]], [identity])
        self.assertIsNone(self.view(2, now=datetime.fromisoformat(EXPIRY)))

    def test_bare_task_facts_do_not_follow_same_task_id_to_another_drawing(self):
        identity = {"kind": "task", "id": "T01", "revision": 1}
        live_for_cli = "2099-01-01T00:00:00Z"
        self.review_fact(identity, expiry=live_for_cli)
        self.review_fact(identity, grant=True, expiry=live_for_cli)
        self.review_fact(identity | {"id": TARGET}, grant=True, expiry=live_for_cli)
        initial = self.cli("--tier", "2")
        self.assertEqual(initial.returncode, 0, initial.stderr)
        self.assertEqual(set(json.loads(initial.stdout)), {"grants", "waivers"})
        next_drawing = "DRW-0002"
        self.register_drawing(self.drawing | {"drawing_id": next_drawing})
        self.add("task.activated", TASK | {"drawing_id": next_drawing}, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.assertIsNone(self.view(2))
        moved = self.cli("--tier", "2")
        self.assertEqual((moved.returncode, moved.stdout, moved.stderr), (0, b"", b""))

    def test_milestone_facts_require_confirmed_plan_matching_current_pins(self):
        old = {"kind": "milestone", "id": "M8A", "revision": 1}
        plan = {"kind": "milestone", "id": "PLAN", "revision": 2}
        artifact = plan | {"id": "MILESTONES"}
        self.review_fact(old)
        self.review_fact(plan, grant=True)
        self.review_fact(artifact)
        self.assertIsNone(self.view(2))
        prd = self.drawing["prd"]
        arch = self.drawing["architecture"]["arch"]
        payload = {"prd_id": prd["id"], "prd_rev": prd["rev"], "milestone_count": 1, "requirement_count": 1,
                   "arch": {"id": arch["arch_id"], "rev": arch["revision"], "hash": arch["hash"]}}
        for revision in (1, 2, 3):
            pinned = payload if revision != 3 else payload | {"prd_rev": prd["rev"] + 1}
            self.add("milestones.confirmed", pinned, obj={"kind": "milestone", "id": "PLAN", "rev": revision}, role="validator")
        active = json.loads(self.view(2))
        self.assertEqual([row["object"] for row in active["grants"]], [plan])
        self.assertEqual([row["object"] for row in active["waivers"]], [artifact])

    def test_out_of_order_ends_do_not_restore_a_superseded_failure(self):
        code = "BLOCK_AUTH_REQUIRED"
        self.start_dispatch("attempt-a")
        self.start_dispatch("attempt-b")
        self.end_dispatch("attempt-b", outcome="returned")
        self.end_dispatch("attempt-a", blocked_code=code)
        view = json.loads(self.view(1))
        self.assertEqual(view["current_task"]["attempt"], 2)
        self.assertEqual(view["blocked_codes"], [])
        self.assertIsNone(self.view(2))

    def test_out_of_order_failed_ends_use_the_latest_ledger_result(self):
        self.start_dispatch("started-first")
        self.start_dispatch("started-second")
        self.end_dispatch("started-second", blocked_code="BLOCK_AUTH_REQUIRED")
        self.end_dispatch("started-first", blocked_code="GATE_WAIT")
        failure = json.loads(self.view(2))["last_failure"]
        self.assertEqual((failure["dispatch_id"], failure["blocked_code"]), ("started-first", "GATE_WAIT"))
        self.assertEqual(json.loads(self.view(1))["blocked_codes"], ["GATE_WAIT"])

    def test_rounds_are_task_keyed_and_independent_of_drawing_revision(self):
        self.start_dispatch("unfinished")
        self.assertEqual(json.loads(self.view(1))["current_task"]["attempt"], 0)
        self.end_dispatch("unfinished", outcome="returned")
        self.review("before-revision")
        self.register_drawing(self.drawing | {"revision": 2})
        self.add("task.activated", TASK)
        self.start_dispatch("missing-request-key", task_id=None, revision=2)
        self.end_dispatch("missing-request-key", task_id="T01")
        self.start_dispatch("other", target="DRW-0001/T02", task_id="T02", revision=2)
        self.end_dispatch("other", task_id="T02")
        current = json.loads(self.view(1))
        self.assertEqual(current["current_task"]["attempt"], 2)
        self.assertEqual(current["self_review"], {"limit": 3, "rounds": 1})
        self.assertEqual(json.loads(self.view(2))["last_failure"]["dispatch_id"], "missing-request-key")

    def test_recovery_survives_revision_change_but_late_old_recovery_does_not_apply(self):
        self.dispatch("old-failure", blocked_code="GATE_WAIT")
        self.add("task.completed", TASK, obj=DRAWING)
        self.assertIsNone(self.view(2))
        self.register_drawing(self.drawing | {"revision": 2})
        self.add("task.activated", TASK)
        current = json.loads(self.view(1))
        self.assertEqual(current["current_task"]["attempt"], 1)
        self.assertEqual(current["blocked_codes"], [])
        empty = self.cli("--tier", "2")
        self.assertEqual((empty.returncode, empty.stdout, empty.stderr), (0, b"", b""))

        self.start_dispatch("new-failure", revision=2)
        self.end_dispatch("new-failure", blocked_code="BLOCK_AUTH_REQUIRED")
        self.add("task.completed", TASK, obj=DRAWING)
        current = json.loads(self.view(1))
        self.assertEqual(current["current_task"]["state"], flow_model.CURRENT)
        self.assertEqual(current["blocked_codes"], ["BLOCK_AUTH_REQUIRED"])
        self.assertEqual(json.loads(self.view(2))["last_failure"]["dispatch_id"], "new-failure")

    def test_unregistered_activation_does_not_change_recovery_revision(self):
        self.register_drawing(self.drawing | {"revision": 2})
        self.add("task.activated", TASK)
        self.start_dispatch("valid-failure", revision=2)
        self.end_dispatch("valid-failure", blocked_code="GATE_WAIT")
        unregistered = DRAWING | {"rev": 3}
        self.add("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 3}}, obj=unregistered)
        self.add("task.completed", TASK, obj=DRAWING | {"rev": 2})
        current = json.loads(self.view(1))
        self.assertEqual(current["active_drawing"]["rev"], 2)
        self.assertEqual(current["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(current["current_task"]["attempt"], 1)
        self.assertEqual(current["blocked_codes"], [])
        empty = self.cli("--tier", "2")
        self.assertEqual((empty.returncode, empty.stdout, empty.stderr), (0, b"", b""))

    def test_legacy_events_are_visible_without_inventing_rounds_or_failure(self):
        self.register_drawing(self.drawing | {"revision": 2})
        self.add("task.activated", TASK)
        self.add("task.completed", TASK)
        request = self.start_dispatch("stale", task_id=None, revision=1)
        ended = self.end_dispatch("stale", blocked_code="BLOCK_AUTH_REQUIRED")
        old_review = self.review("legacy-review", "stale", task_id=None)
        self.review("countable-review", "stale")
        current = json.loads(self.view(1))
        self.assertEqual(current["current_task"]["attempt"], 0)
        self.assertEqual(current["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(current["blocked_codes"], [])
        self.assertEqual(current["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        response = self.cli("--tier", "2")
        self.assertEqual(response.returncode, 0, response.stderr)
        self.assertEqual(json.loads(response.stdout), {"ambiguous_history": [
            {"seq": event["seq"], "reason": "missing_task_id"} for event in (request, ended, old_review)
        ]})

    def test_optional_identity_rejects_blank_without_requiring_legacy_keys(self):
        events = (self.start_dispatch("legacy", task_id=None), self.end_dispatch("legacy"),
                  self.review("legacy", task_id=None))
        for event in events:
            self.assertFalse(ledger_shapes.violations(event["type"], event["payload"]))
            self.assertTrue(ledger_shapes.violations(event["type"], event["payload"] | {"task_id": " "}))

    def test_dispatch_linked_review_uses_only_identity_evidence_already_recorded(self):
        self.add("task.completed", TASK)
        self.start_dispatch("conflicting")
        self.end_dispatch("conflicting", task_id="T02")
        self.review("conflicting-review", "conflicting")
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        self.start_dispatch("missing-at-request", task_id=None)
        self.review("premature-review", "missing-at-request")
        self.end_dispatch("missing-at-request", outcome="returned", task_id="T01")
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        self.review("proved-review", "missing-at-request")
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)

    def test_legacy_worker_with_unstructured_target_is_still_ambiguous(self):
        request = self.start_dispatch("unstructured", target="offline", task_id=None)
        ended = self.end_dispatch("unstructured")
        self.assertEqual(json.loads(self.view(1))["current_task"]["attempt"], 0)
        self.assertEqual(json.loads(self.view(2)), {"ambiguous_history": [
            {"seq": event["seq"], "reason": "missing_task_id"} for event in (request, ended)
        ]})

    def test_bare_task_events_use_fallback_drawing_after_other_drawing_closes(self):
        other = "DRW-0002"
        self.register_drawing(self.drawing | {"drawing_id": other})
        self.add("drawing.closed", {"drawing_id": other, "revision": 1, "drawing_hash": "d" * 64,
                                     "reason": "closed", "capability_ref": "offline", "scope": [], "handover": []},
                 obj=DRAWING | {"id": other}, role="validator")
        task = {"kind": "task", "id": "T01"}
        self.add("task.completed", {"task_id": "T01"}, obj=task)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        self.review("bare", obj=task)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)

    def test_reopen_retires_old_module_override_until_new_approval(self):
        scope = {"drawing_id": "DRW-0001", "revision": 1, "module": "ledger_view"}
        approval = {"scope": scope, "reason": "approve", "capability_ref": "offline"}
        self.add("operator.override", approval)
        self.assertEqual(json.loads(self.view(2))["overrides"], [approval])
        self.add("drawing.closed", {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": "d" * 64,
                                     "reason": "close", "capability_ref": "offline", "scope": [], "handover": []},
                 obj=DRAWING, role="validator")
        self.add("drawing.reopened", {"drawing_id": "DRW-0001", "revision": 1, "reason": "reopen",
                                       "approved_by": "operator", "capability_ref": "offline", "scope": []}, obj=DRAWING)
        self.add("operator.override", approval | {"reason": " "})
        empty = self.cli("--tier", "2")
        self.assertEqual((empty.returncode, empty.stdout, empty.stderr), (0, b"", b""))
        new_approval = approval | {"reason": "approve after reopen"}
        self.add("operator.override", new_approval)
        result = self.cli("--tier", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["overrides"], [new_approval])

    def test_corrupt_debt_is_not_an_empty_view(self):
        path = review_debt.p2_path(self.root)
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(b"invalid JSON")
        result = self.cli("--tier", "2")
        self.assertEqual((result.returncode, result.stdout), (2, b""))
        self.assertTrue(result.stderr.startswith(b"E_REVIEW_DEBT_SHAPE:"), result.stderr)
        invalid_tier = self.cli("--tier", "4")
        self.assertEqual((invalid_tier.returncode, invalid_tier.stdout), (3, b""))
        self.assertTrue(invalid_tier.stderr.startswith(b"E_FIELD_OUT_OF_RANGE:"), invalid_tier.stderr)

    def test_target_override_projects_specific_task_without_activation(self):
        # 1. Unactivated registered drawing projects cleanly with state="current" and no KeyError.
        with tempfile.TemporaryDirectory() as workspace:
            root = Path(workspace)
            store = Ledger(root)
            unact = self.drawing | {"drawing_id": "DRW-0002"}
            dpath = root / "drawings" / "DRW-0002.md"
            dpath.parent.mkdir(exist_ok=True)
            fence = chr(96) * 3
            dpath.write_text(f"{fence}codist-drawing\n{json.dumps(unact)}\n{fence}\n", encoding="utf-8")
            dhash = drawing_hash(unact)
            fixture_append(store, "drawing.validated", {"role": "validator", "id": "offline"},
                         {"kind": "drawing", "id": "DRW-0002", "rev": 1},
                         {"drawing_id": "DRW-0002", "revision": 1, "prd": unact["prd"], "drawing_hash": dhash,
                          "json_hash": "c" * 64, "task_ids": ["T01", "T02", "T03"], "milestone": "M8A"}, at=AT)
            verified, events = ledger_query.load_verified_events(root, now=NOW)
            reg = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash,
                   "prd": dict(unact["prd"]), "milestone": "M8A"}
            raw_l1 = ledger_view._project_tier(root, 1, verified, events, now=NOW, target_override=(reg, unact, "T01"))
            raw_l2 = ledger_view._project_tier(root, 2, verified, events, now=NOW, target_override=(reg, unact, "T01"))
            l1 = json.loads(raw_l1)
            self.assertEqual(l1["active_drawing"], {"id": "DRW-0002", "rev": 1})
            self.assertEqual(l1["current_task"], {"id": "T01", "state": "current", "goal": "实现账本只读投影", "attempt": 0})
            self.assertEqual(l1["milestone"], "M8A")
            self.assertEqual(l1["pins"], {"prd": unact["prd"], "arch": unact["architecture"]["arch"]})
            self.assertIsNone(raw_l2)

        # 2. Activated drawing: T01 blocked/repairing parity with build_tier, unactivated T02 defaults to current,
        #    and historical milestone cache matches by (drawing_id, revision, drawing_hash) tuple.
        self.dispatch("override-fail", blocked_code="BLOCK_AUTH_REQUIRED")
        self.add("task.blocked", TASK | {"code": "BLOCK_AUTH_REQUIRED", "suggested_action": "fix", "default_if_ignored": "wait"})
        self.add("task.skipped", {"task_id": "T02", "kind": "deferred", "resume_after": "T03", "reason": "wait",
                                  "capability_ref": "offline"}, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.add("task.accepted", {"task_id": "T03"}, obj={"kind": "task", "id": "DRW-0001/T03"})
        verified, events = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        with patch.object(ledger_view, "_registered_contract", side_effect=AssertionError("must hit tuple cache")):
            ov_l1 = ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01"))
            ov_l2 = ledger_view._project_tier(self.root, 2, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01"))
        self.assertEqual(ov_l1, self.view(1))
        self.assertEqual(ov_l2, self.view(2))
        self.assertEqual(json.loads(ov_l1)["current_task"]["state"], flow_model.BLOCKED)

        # Unactivated sibling T04 falls back to "current" while preserving drawing-level blocked_codes.
        extra_drawing = self.drawing | {"tasks": [*self.drawing["tasks"], {"task_id": "T04", "title": "未激活兄弟"}]}
        ov_t04 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg1, extra_drawing, "T04")))
        self.assertEqual(ov_t04["current_task"], {"id": "T04", "state": "current", "goal": "未激活兄弟", "attempt": 0})
        self.assertEqual(ov_t04["blocked_codes"], ["BLOCK_AUTH_REQUIRED"])

        # Repairing state parity.
        self.add("task.unblocked", TASK | {"to": flow_model.REPAIRING})
        verified2, events2 = ledger_query.load_verified_events(self.root, now=NOW)
        self.assertEqual(
            ledger_view._project_tier(self.root, 1, verified2, events2, now=NOW, target_override=(reg1, self.drawing, "T01")),
            self.view(1),
        )
        # Compaction under target_override matches L1_MAX_BYTES rule.
        huge = self.drawing | {"forbidden": [f"dir_{i:03d}/file_{i:03d}.py" for i in range(80)]}
        compacted = ledger_view._project_tier(self.root, 1, verified2, events2, now=NOW, target_override=(reg1, huge, "T01"))
        self.assertLessEqual(len(compacted), ledger_view.L1_MAX_BYTES)
        self.assertIsInstance(json.loads(compacted)["forbidden"], dict)

        # R8 T01-B01: Leading non-mapping entries or non-list/None tasks never raise AttributeError/TypeError.
        with_leading_null = self.drawing | {"tasks": [None, "junk", *self.drawing["tasks"]]}
        self.assertEqual(
            ledger_view._project_tier(self.root, 1, verified2, events2, now=NOW, target_override=(reg1, with_leading_null, "T01")),
            self.view(1),
        )
        for non_list in (None, "not-a-list", 42):
            degraded = json.loads(
                ledger_view._project_tier(self.root, 1, verified2, events2, now=NOW, target_override=(reg1, self.drawing | {"tasks": non_list}, "T01"))
            )
            self.assertEqual(degraded["current_task"]["id"], "T01")
            self.assertIsNone(degraded["current_task"]["goal"])

        # R8 T01-B02 & R9 R8-04: Single P2-DEBT.json reading semantics across build_tier(2) and rebuild_all(tiers=(2,)):
        # PermissionError (both read_text and stat) propagates identically without caching failures; invalid content raises ViewInputError.
        p2_path = review_debt.p2_path(self.root)
        p2_path.parent.mkdir(exist_ok=True)
        p2_path.write_text('{"schema":"codist/p2-debt@1","items":[]}\n', encoding="utf-8")
        orig_read_text = Path.read_text
        orig_stat = Path.stat
        def _deny_p2(path_self: Path, *a, **kw):
            if path_self == p2_path:
                raise PermissionError(13, "p2 denied")
            return orig_read_text(path_self, *a, **kw)
        def _deny_p2_stat(path_self: Path, *a, **kw):
            if path_self == p2_path:
                raise PermissionError(13, "p2 stat denied")
            return orig_stat(path_self, *a, **kw)
        rebuilder = ledger_view.FourTierRebuild(self.root)
        for label, target_attr, hook in (("read_text", "read_text", _deny_p2), ("stat", "stat", _deny_p2_stat)):
            with self.subTest(p2_io_fault=label), patch.object(Path, target_attr, hook):
                with self.assertRaises(PermissionError):
                    ledger_view.build_tier(self.root, 2, now=NOW)
                with self.assertRaises(PermissionError):
                    rebuilder.rebuild_all(now=NOW, tiers=(2,))
                # Retrying after failure still raises (errors are never cached).
                with self.assertRaises(PermissionError):
                    rebuilder.rebuild_all(now=NOW, tiers=(2,))
        for bad_label, bad_bytes in (("invalid_json", b"{not-json"), ("invalid_utf8", b"\xff\xfe"), ("deep_json", (b"[" * 1200) + (b"]" * 1200))):
            with self.subTest(p2_invalid=bad_label):
                p2_path.write_bytes(bad_bytes)
                with self.assertRaises(ledger_view.ViewInputError) as e_single:
                    ledger_view.build_tier(self.root, 2, now=NOW)
                with self.assertRaises(ledger_view.ViewInputError) as e_all:
                    rebuilder.rebuild_all(now=NOW, tiers=(2,))
                self.assertEqual((e_single.exception.code, e_all.exception.code), ("E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_SHAPE"))
                cli_bad = self.cli("--tier", "2")
                self.assertEqual((cli_bad.returncode, cli_bad.stdout), (2, b""))
                self.assertTrue(cli_bad.stderr.startswith(b"E_REVIEW_DEBT_SHAPE:"), cli_bad.stderr)
        p2_path.unlink()

    def test_r21_f02_findings_unreadable_p2_returns_structured_error(self):
        """R21 F-02: unreadable P2-DEBT.json returns E_REVIEW_DEBT_SHAPE via review_debt public API and findings CLI without breaking strict ledger_view propagation."""
        p2_path = review_debt.p2_path(self.root)
        p2_path.parent.mkdir(exist_ok=True)
        p2_path.write_text('{"schema":"codist/p2-debt@1","items":[]}\n', encoding="utf-8")
        orig_read_text, orig_stat = Path.read_text, Path.stat
        def _deny_read(path_self: Path, *a, **kw):
            if path_self == p2_path:
                raise PermissionError(13, "p2 read denied")
            return orig_read_text(path_self, *a, **kw)
        def _deny_stat(path_self: Path, *a, **kw):
            if path_self == p2_path:
                raise PermissionError(13, "p2 stat denied")
            return orig_stat(path_self, *a, **kw)
        try:
            for label, attr, hook in (("read_text", "read_text", _deny_read), ("stat", "stat", _deny_stat)):
                with self.subTest(fault=label), patch.object(Path, attr, hook):
                    problems, present = review_debt.p2_problems(self.root)
                    self.assertTrue(present)
                    self.assertEqual([p["code"] for p in problems], ["E_REVIEW_DEBT_SHAPE"])
                    self.assertEqual([p["code"] for p in review_debt.closure_gate(self.root)], ["E_REVIEW_DEBT_SHAPE"])
                    self.assertEqual(review_debt.p2_rows(self.root), [])
                    self.assertEqual(review_debt.p2_state(self.root)["state"], "malformed")
                    err = io.StringIO()
                    with contextlib.redirect_stderr(err):
                        code = findings.main(["--severity", "p2", "--open", "--root", str(self.root)])
                    self.assertEqual(code, 2)
                    self.assertTrue(err.getvalue().startswith("E_REVIEW_DEBT_SHAPE:"), err.getvalue())
                    # Strict projection reader still surfaces PermissionError for preview/ledger_view R6 classification.
                    with self.assertRaises(PermissionError):
                        ledger_view.build_tier(self.root, 2, now=NOW)
        finally:
            p2_path.unlink(missing_ok=True)

    def test_r21_f03_review_rounds_isolated_across_drawings_with_same_task_id(self):
        """R21 F-03: self_review.rounds keys on (drawing_id, task_id); DRW-0001/T01 reviews never leak onto DRW-0002/T01."""
        # Record 3 review.requested events for DRW-0001/T01 (dispatch-linked, contextual review object, and explicit task object).
        self.start_dispatch("d-drw1-t01", target="DRW-0001/T01", task_id="T01")
        self.review("rv-drw1-1", "d-drw1-t01", task_id="T01")
        self.review("rv-drw1-2", "offline", task_id="T01")
        self.review("rv-drw1-3", "offline", task_id="T01", obj={"kind": "task", "id": "DRW-0001/T01"})

        # Register DRW-0002 (not yet activated) also containing T01.
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        verified, events = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        l1_drw1 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01")))
        l1_drw2 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg2, drw2, "T01")))
        self.assertEqual(l1_drw1["self_review"], {"limit": 3, "rounds": 3})
        self.assertEqual(l1_drw2["self_review"], {"limit": 3, "rounds": 0})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": 3})

        # After activating DRW-0002/T01, active build_tier(1) also reports rounds=0 while DRW-0001/T01 retains 3.
        self.add("drawing.activated", {"drawing": {"id": "DRW-0002", "rev": 1}}, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1})
        self.add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0002"}, obj={"kind": "task", "id": "DRW-0002/T01"})
        # A late review.requested linked to DRW-0001's dispatch_id must still attribute to DRW-0001, not DRW-0002.
        self.review("rv-drw1-late", "d-drw1-t01", task_id="T01")
        verified2, events2 = ledger_query.load_verified_events(self.root, now=NOW)
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": 0})
        l1_drw1_after = json.loads(ledger_view._project_tier(self.root, 1, verified2, events2, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertEqual(l1_drw1_after["self_review"], {"limit": 3, "rounds": 4})

    def test_r22_f01_other_drawing_missing_task_id_review_does_not_taint_current_drawing(self):
        """R22 F-01: reviews provably owned by another drawing with missing task_id must not taint current drawing's self_review rounds or L2 ambiguous_history, while truly unattributed reviews remain ambiguous."""
        # DRW-0001 reviews missing task_id but provably bound to DRW-0001 via dispatch_id or drawing object.
        self.start_dispatch("d-drw1-missing-tid", target="DRW-0001/T01", task_id="T01")
        rv_disp = self.review("rv-drw1-disp-no-tid", "d-drw1-missing-tid", task_id=None)
        rv_drw_obj = self.review("rv-drw1-obj-no-tid", "offline", task_id=None, obj={"kind": "drawing", "id": "DRW-0001"})

        # Register DRW-0002 (same task IDs T01/T02/T03, never reviewed).
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        verified, events = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # Projecting unreviewed DRW-0002/T01 must have rounds=0, ambiguous=0 (key omitted), and no L2 ambiguity.
        l1_drw2 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg2, drw2, "T01")))
        l2_drw2 = ledger_view._project_tier(self.root, 2, verified, events, now=NOW, target_override=(reg2, drw2, "T01"))
        self.assertEqual(l1_drw2["self_review"], {"limit": 3, "rounds": 0})
        self.assertNotIn("ambiguous", l1_drw2["self_review"])
        self.assertIsNone(l2_drw2)

        # DRW-0001/T01 itself still sees its own missing_task_id reviews as ambiguous.
        l1_drw1 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01")))
        l2_drw1 = json.loads(ledger_view._project_tier(self.root, 2, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertEqual(l1_drw1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 2})
        self.assertEqual(l2_drw1["ambiguous_history"], [
            {"seq": rv_disp["seq"], "reason": "missing_task_id"},
            {"seq": rv_drw_obj["seq"], "reason": "missing_task_id"},
        ])

        # Activate DRW-0002/T01 and verify build_tier(1/2) matches rounds=0 and no L2 ambiguity.
        self.add("drawing.activated", {"drawing": {"id": "DRW-0002", "rev": 1}}, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1})
        self.add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0002"}, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": 0})
        self.assertIsNone(self.view(2))

        # Reverse proof: a genuinely unattributed review missing task_id still activates the ambiguity branch.
        rv_unknown = self.review("rv-unattributed", "unregistered-dispatch", task_id=None)
        l1_after = json.loads(self.view(1))
        l2_after = json.loads(self.view(2))
        self.assertEqual(l1_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(l2_after["ambiguous_history"], [{"seq": rv_unknown["seq"], "reason": "missing_task_id"}])

    def test_r23_f01_artifact_path_proves_other_drawing_ownership_without_task_id(self):
        """R23 F-01: review.requested carrying only package.artifact for another drawing (no task_id, no dispatch mapping) must not taint current drawing's self_review rounds or L2 ambiguous_history; missing/ambiguous artifact still activates ambiguity."""
        # Producer shapes for DRW-0001 reviews with NO task_id and NO matching dispatch_id:
        # 1. review.py _requested_payload string artifact path;
        # 2. submit.py begin_code_review mapping artifact {path, sha256};
        # 3. drawing review string artifact path drawings/DRW-0001.md.
        rv_str = self.add("review.requested", {
            "review_id": "rv-drw1-art-str", "dispatch_id": "",
            "package": {"source": "request", "type": "code", "artifact": "dispatch/DRW-0001/T01/code-bundle.json"},
            "channels": ["auto"], "rubric": "codist/review-rubric@1", "checklist": {"source": "request", "type": "code"},
        }, obj={"kind": "review", "id": "rv-drw1-art-str"})
        rv_dict = self.add("review.requested", {
            "review_id": "rv-drw1-art-dict", "dispatch_id": "unmapped-dispatch",
            "package": {"artifact": {"path": "dispatch/DRW-0001/T01/code-bundle.json", "sha256": "a" * 64}},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-drw1-art-dict"})
        rv_drw = self.add("review.requested", {
            "review_id": "rv-drw1-art-drw", "dispatch_id": "",
            "package": {"source": "request", "type": "drawing", "artifact": "drawings/DRW-0001.md"},
            "channels": ["auto"], "rubric": "codist/review-rubric@1", "checklist": {"source": "request", "type": "drawing"},
        }, obj={"kind": "review", "id": "rv-drw1-art-drw"})

        # Register DRW-0002 (never reviewed, same task ID T01).
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        verified, events = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # Projecting unreviewed DRW-0002/T01: rounds=0, ambiguous=0 (omitted), L2=None.
        l1_drw2 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg2, drw2, "T01")))
        l2_drw2 = ledger_view._project_tier(self.root, 2, verified, events, now=NOW, target_override=(reg2, drw2, "T01"))
        self.assertEqual(l1_drw2["self_review"], {"limit": 3, "rounds": 0})
        self.assertNotIn("ambiguous", l1_drw2["self_review"])
        self.assertIsNone(l2_drw2)

        # DRW-0001/T01 itself still treats its own missing_task_id reviews as ambiguous.
        l1_drw1 = json.loads(ledger_view._project_tier(self.root, 1, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01")))
        l2_drw1 = json.loads(ledger_view._project_tier(self.root, 2, verified, events, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertEqual(l1_drw1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 3})
        self.assertEqual(l2_drw1["ambiguous_history"], [
            {"seq": rv_str["seq"], "reason": "missing_task_id"},
            {"seq": rv_dict["seq"], "reason": "missing_task_id"},
            {"seq": rv_drw["seq"], "reason": "missing_task_id"},
        ])

        # Activate DRW-0002/T01 and verify active build_tier(1/2) matches rounds=0 and no ambiguity.
        self.add("drawing.activated", {"drawing": {"id": "DRW-0002", "rev": 1}}, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1})
        self.add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0002"}, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": 0})
        self.assertIsNone(self.view(2))

        # Reverse proof 1: missing artifact path still activates the ambiguity branch.
        rv_missing = self.review("rv-missing-artifact", "unmapped-dispatch", task_id=None)
        l1_missing = json.loads(self.view(1))
        l2_missing = json.loads(self.view(2))
        self.assertEqual(l1_missing["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(l2_missing["ambiguous_history"], [{"seq": rv_missing["seq"], "reason": "missing_task_id"}])

        # Reverse proof 2: escaped/non-unique artifact path and conflicting drawing clues stay ambiguous.
        rv_escaped = self.add("review.requested", {
            "review_id": "rv-escaped", "dispatch_id": "",
            "package": {"artifact": "dispatch/DRW-0001/../DRW-0003/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-escaped"})
        rv_conflict = self.add("review.requested", {
            "review_id": "rv-conflict", "dispatch_id": "",
            "package": {"artifact": "dispatch/DRW-0003/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        l1_amb = json.loads(self.view(1))
        l2_amb = json.loads(self.view(2))
        self.assertEqual(l1_amb["self_review"], {"limit": 3, "rounds": None, "ambiguous": 3})
        self.assertEqual(l2_amb["ambiguous_history"], [
            {"seq": rv_missing["seq"], "reason": "missing_task_id"},
            {"seq": rv_escaped["seq"], "reason": "missing_task_id"},
            {"seq": rv_conflict["seq"], "reason": "missing_task_id"},
        ])

    def test_r24_f01_conflicting_drawing_ownership_with_task_id_is_ambiguous_not_zero(self):
        """R24 F-01: review.requested with valid task_id but conflicting explicit drawing owners enters ambiguous_history with conflicting_drawing_id and leaves rounds unknown (None) across projections, while uniquely attributed reviews still count normally."""
        # Register DRW-0002 (same task ID T01) alongside existing DRW-0001.
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # 1. Baseline: uniquely attributed event counts normally for DRW-0001/T01 and leaves DRW-0002/T01 at 0 without ambiguity.
        self.add("review.requested", {
            "review_id": "rv-unique-drw1", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0001/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        ver0, evs0 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_d1_clean = json.loads(ledger_view._project_tier(self.root, 1, ver0, evs0, now=NOW, target_override=(reg1, self.drawing, "T01")))
        l1_d2_clean = json.loads(ledger_view._project_tier(self.root, 1, ver0, evs0, now=NOW, target_override=(reg2, drw2, "T01")))
        self.assertEqual(l1_d1_clean["self_review"], {"limit": 3, "rounds": 1})
        self.assertEqual(l1_d2_clean["self_review"], {"limit": 3, "rounds": 0})
        self.assertIsNone(ledger_view._project_tier(self.root, 2, ver0, evs0, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertIsNone(ledger_view._project_tier(self.root, 2, ver0, evs0, now=NOW, target_override=(reg2, drw2, "T01")))

        # 2. Add conflicting ownership event carrying a valid task_id=T01 (obj=DRW-0001 vs artifact=DRW-0002).
        rv_conflict_tid = self.add("review.requested", {
            "review_id": "rv-conflict-tid", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)
        for label, reg, blk in (("DRW-0001", reg1, self.drawing), ("DRW-0002", reg2, drw2)):
            with self.subTest(drawing=label):
                l1 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg, blk, "T01")))
                l2 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg, blk, "T01")))
                self.assertEqual(l1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
                self.assertIsNot(l1["self_review"]["rounds"], 0)
                self.assertEqual(l2["ambiguous_history"], [{"seq": rv_conflict_tid["seq"], "reason": "conflicting_drawing_id"}])

        # 3. Also verify conflicting event citing DRW-0001 vs DRW-0003 with task_id=T01 increments ambiguity by +1 on both DRW-0001 and DRW-0002.
        rv_conflict_other = self.add("review.requested", {
            "review_id": "rv-conflict-drw3", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0003/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        ver2, evs2 = ledger_query.load_verified_events(self.root, now=NOW)
        for label, reg, blk in (("DRW-0001", reg1, self.drawing), ("DRW-0002", reg2, drw2)):
            with self.subTest(drawing_second_conflict=label):
                l1 = json.loads(ledger_view._project_tier(self.root, 1, ver2, evs2, now=NOW, target_override=(reg, blk, "T01")))
                l2 = json.loads(ledger_view._project_tier(self.root, 2, ver2, evs2, now=NOW, target_override=(reg, blk, "T01")))
                self.assertEqual(l1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 2})
                self.assertEqual(l2["ambiguous_history"], [
                    {"seq": rv_conflict_tid["seq"], "reason": "conflicting_drawing_id"},
                    {"seq": rv_conflict_other["seq"], "reason": "conflicting_drawing_id"},
                ])

        # 4. Another uniquely attributed event does not inflate ambiguity count (still 2) and normal counting stays intact.
        self.add("review.requested", {
            "review_id": "rv-unique-drw2", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0002"})
        ver3, evs3 = ledger_query.load_verified_events(self.root, now=NOW)
        rounds_d1, amb_d1 = ledger_view._review_history(evs3, ("DRW-0001", "T01"), {}, "DRW-0001")
        rounds_d2, amb_d2 = ledger_view._review_history(evs3, ("DRW-0002", "T01"), {}, "DRW-0002")
        self.assertEqual((rounds_d1, len(amb_d1)), (1, 2))
        self.assertEqual((rounds_d2, len(amb_d2)), (1, 2))

    def test_r25_f01_conflicting_drawing_with_task_id_does_not_taint_other_task_rounds(self):
        """R25 F-01: a conflicting-drawing review carrying an explicit task_id=T01 preserves the diagnostic conflict in L2 ambiguous_history without tainting unreviewed T02's L1 self_review rounds (0) or ambiguous count (0), while T01 keeps rounds=None and ambiguous=1."""
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # 1. Conflicting drawing ownership (DRW-0001 vs DRW-0002) with explicit task_id=T01.
        rv_conflict_t01 = self.add("review.requested", {
            "review_id": "rv-conflict-t01", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)

        # Projecting never-reviewed T02 on DRW-0001 (and DRW-0002): rounds=0, ambiguous count=0 (omitted), L2 retains conflict fact.
        for label, reg, blk in (("DRW-0001", reg1, self.drawing), ("DRW-0002", reg2, drw2)):
            with self.subTest(other_task_t02=label):
                l1_t02 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg, blk, "T02")))
                l2_t02 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg, blk, "T02")))
                self.assertEqual(l1_t02["self_review"], {"limit": 3, "rounds": 0})
                self.assertEqual(l1_t02["self_review"].get("ambiguous", 0), 0)
                self.assertEqual(l2_t02["ambiguous_history"], [{"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"}])
                self.assertEqual(ledger_view._review_history(evs1, (label, "T02"), {}, label), (0, []))

        # Projecting T01 on DRW-0001 (and DRW-0002): rounds=None, ambiguous=1, L2 retains conflict fact.
        for label, reg, blk in (("DRW-0001", reg1, self.drawing), ("DRW-0002", reg2, drw2)):
            with self.subTest(affected_task_t01=label):
                l1_t01 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg, blk, "T01")))
                l2_t01 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg, blk, "T01")))
                self.assertEqual(l1_t01["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
                self.assertEqual(l2_t01["ambiguous_history"], [{"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"}])

        # Active projection after activating DRW-0001/T02 matches target_override parity.
        self.add("task.activated", {"task_id": "T02", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": 0})
        self.assertEqual(json.loads(self.view(2))["ambiguous_history"], [{"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"}])

        # 2. missing_drawing_id with explicit task_id=T01 also preserves diagnostics without tainting T02.
        rv_missing_drw = {"seq": 9999, "type": "review.requested", "object": {"kind": "review", "id": "rv-nodrw"},
                          "payload": {"review_id": "rv-nodrw", "dispatch_id": "", "task_id": "T01", "package": {}}}
        self.assertEqual(ledger_view._review_history_detail([*evs1, rv_missing_drw], ("DRW-0001", "T02"), {}, "DRW-0001"), (
            0, [], [{"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"}, {"seq": 9999, "reason": "missing_drawing_id"}],
        ))
        self.assertEqual(ledger_view._review_history_detail([*evs1, rv_missing_drw], ("DRW-0001", "T01"), {}, "DRW-0001")[1], [
            {"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"}, {"seq": 9999, "reason": "missing_drawing_id"},
        ])

        # 3. Reverse proof: a conflicting-drawing review missing task_id DOES taint T02 (rounds=None, ambiguous=1).
        rv_conflict_notid = self.add("review.requested", {
            "review_id": "rv-conflict-notid", "dispatch_id": "",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        l1_t02_after = json.loads(self.view(1))
        l2_t02_after = json.loads(self.view(2))
        self.assertEqual(l1_t02_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(l2_t02_after["ambiguous_history"], [
            {"seq": rv_conflict_t01["seq"], "reason": "conflicting_drawing_id"},
            {"seq": rv_conflict_notid["seq"], "reason": "missing_task_id"},
        ])

    def test_r26_f03_conflicting_task_coordinates_within_same_drawing_yields_unknown_rounds_and_diagnostics(self):
        """R26 F-03: within a single drawing, contradictory explicit task coordinates (payload/object/artifact) must never award a definite round to either candidate task and must emit L2 diagnostics naming the conflicting sources; consistent or single-source coordinates still count normally."""
        # Register DRW-0002 to confirm DRW-0001-scoped task conflict does not leak across drawings.
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # 1. Exact F-03 reproduction: object drawing DRW-0001, payload.task_id=T01, package.artifact pointing to DRW-0001/T02.
        rv_pa = self.add("review.requested", {
            "review_id": "rv-same-drw-task-conflict", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0001/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0001"})
        expected_diag = {"seq": rv_pa["seq"], "reason": "conflicting_task_id", "sources": {"artifact": "T02", "payload": "T01"}}

        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)
        for tid in ("T01", "T02"):
            with self.subTest(candidate_task=tid):
                l1 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, tid)))
                l2 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, tid)))
                self.assertEqual(l1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
                self.assertNotEqual(l1["self_review"]["rounds"], 1)
                self.assertEqual(l2["ambiguous_history"], [expected_diag])

        # Active view parity for T01 and T02.
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(json.loads(self.view(2))["ambiguous_history"], [expected_diag])
        self.add("task.activated", {"task_id": "T02", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(json.loads(self.view(2))["ambiguous_history"], [expected_diag])

        # Unrelated sibling T03 on DRW-0001 keeps rounds=0 while L2 retains the diagnostic; DRW-0002/T01 is unaffected.
        l1_t03 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T03")))
        l2_t03 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T03")))
        self.assertEqual(l1_t03["self_review"], {"limit": 3, "rounds": 0})
        self.assertEqual(l2_t03["ambiguous_history"], [expected_diag])
        l1_drw2 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg2, drw2, "T01")))
        l2_drw2 = ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg2, drw2, "T01"))
        self.assertEqual(l1_drw2["self_review"], {"limit": 3, "rounds": 0})
        self.assertIsNone(l2_drw2)

        # 2. Payload vs object conflict AND object vs artifact conflict both record their exact conflicting sources.
        rv_po = self.add("review.requested", {
            "review_id": "rv-payload-obj-conflict", "dispatch_id": "", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T03"})
        rv_oa = self.add("review.requested", {
            "review_id": "rv-obj-art-conflict", "dispatch_id": "",
            "package": {"artifact": "dispatch/DRW-0001/T03/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T02"})
        ver2, evs2 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_t03_after = json.loads(ledger_view._project_tier(self.root, 1, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T03")))
        l2_t03_after = json.loads(ledger_view._project_tier(self.root, 2, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T03")))
        self.assertEqual(l1_t03_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 2})
        self.assertEqual(l2_t03_after["ambiguous_history"], [
            expected_diag,
            {"seq": rv_po["seq"], "reason": "conflicting_task_id", "sources": {"object": "T03", "payload": "T01"}},
            {"seq": rv_oa["seq"], "reason": "conflicting_task_id", "sources": {"artifact": "T03", "object": "T02"}},
        ])

        # 3. Positive control: when all explicit coordinates agree (or only one is present), rounds count cleanly on DRW-0002/T01.
        self.add("review.requested", {
            "review_id": "rv-agree-all", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.add("review.requested", {
            "review_id": "rv-single-source", "dispatch_id": "", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "drawing", "id": "DRW-0002"})
        ver3, evs3 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_drw2_ok = json.loads(ledger_view._project_tier(self.root, 1, ver3, evs3, now=NOW, target_override=(reg2, drw2, "T01")))
        l2_drw2_ok = ledger_view._project_tier(self.root, 2, ver3, evs3, now=NOW, target_override=(reg2, drw2, "T01"))
        self.assertEqual(l1_drw2_ok["self_review"], {"limit": 3, "rounds": 2})
        self.assertIsNone(l2_drw2_ok)

    def test_r27_f02_dispatch_linked_review_task_conflict_yields_unknown_rounds_and_diagnostics(self):
        """R27 F-02: dispatch.requested retains full (drawing_id, task_id) coordinates for review attribution; when a review's payload task_id conflicts with its linked dispatch task_id, neither candidate task receives a definite round and L2 records conflicting_task_id diagnostics."""
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        dpath2 = self.root / "drawings" / "DRW-0002.md"
        fence = chr(96) * 3
        dpath2.write_text(f"{fence}codist-drawing\n{json.dumps(drw2)}\n{fence}\n", encoding="utf-8")
        dhash2 = drawing_hash(drw2)
        self.add("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": drw2["prd"],
            "drawing_hash": dhash2, "json_hash": "c" * 64,
            "task_ids": ["T01", "T02", "T03"], "milestone": "M8A",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")

        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": dhash2,
                "prd": dict(drw2["prd"]), "milestone": "M8A"}

        # 1. Exact F-02 repro: dispatch D points to DRW-0001/T01 (target & task_id), review(D) writes payload task_id=T02,
        #    object is kind=review, package has no task path. Neither T01 nor T02 may get a definite round!
        self.start_dispatch("d-drw1-t01-only", target="DRW-0001/T01", task_id="T01")
        rv_disp_mismatch = self.review("rv-disp-t01-pay-t02", "d-drw1-t01-only", task_id="T02")
        expected_diag = {"seq": rv_disp_mismatch["seq"], "reason": "conflicting_task_id", "sources": {"dispatch": "T01", "payload": "T02"}}

        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)
        for tid in ("T01", "T02"):
            with self.subTest(candidate_task=tid):
                l1 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, tid)))
                l2 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, tid)))
                self.assertEqual(l1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
                self.assertNotEqual(l1["self_review"]["rounds"], 1)
                self.assertEqual(l2["ambiguous_history"], [expected_diag])

        # Active view parity for T01 and after switching active task to T02.
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(json.loads(self.view(2))["ambiguous_history"], [expected_diag])
        self.add("task.activated", {"task_id": "T02", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.assertEqual(json.loads(self.view(1))["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(json.loads(self.view(2))["ambiguous_history"], [expected_diag])

        # Unrelated sibling T03 on DRW-0001 keeps rounds=0 while L2 retains diagnostic; DRW-0002/T01 is unaffected.
        l1_t03 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T03")))
        l2_t03 = json.loads(ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T03")))
        self.assertEqual(l1_t03["self_review"], {"limit": 3, "rounds": 0})
        self.assertEqual(l2_t03["ambiguous_history"], [expected_diag])
        l1_drw2 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg2, drw2, "T01")))
        l2_drw2 = ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg2, drw2, "T01"))
        self.assertEqual(l1_drw2["self_review"], {"limit": 3, "rounds": 0})
        self.assertIsNone(l2_drw2)

        # 2. Target-only dispatch (no payload task_id) still catches payload mismatch; self-contradicting dispatch catches conflict too.
        d_target_only = self.start_dispatch("d-target-only-t01", target="DRW-0001/T01", task_id=None)
        rv_target_mismatch = self.review("rv-target-only-t03", "d-target-only-t01", task_id="T03")
        d_self_conflict = self.start_dispatch("d-self-conflict", target="DRW-0001/T01", task_id="T03")
        rv_self_conflict = self.review("rv-self-conflict", "d-self-conflict", task_id="T01")
        ver2, evs2 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_t03_after = json.loads(ledger_view._project_tier(self.root, 1, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T03")))
        l2_t03_after = json.loads(ledger_view._project_tier(self.root, 2, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T03")))
        self.assertEqual(l1_t03_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 2})
        self.assertIn({"seq": rv_target_mismatch["seq"], "reason": "conflicting_task_id", "sources": {"dispatch": "T01", "payload": "T03"}}, l2_t03_after["ambiguous_history"])
        self.assertIn({"seq": rv_self_conflict["seq"], "reason": "conflicting_task_id", "sources": {"dispatch_target": "T01", "dispatch_task_id": "T03", "payload": "T01"}}, l2_t03_after["ambiguous_history"])

        # 3. Positive control: consistent dispatch -> review on DRW-0002/T01 counts cleanly with zero review ambiguity.
        spec_drw2 = dispatch_api.DispatchSpec("d-drw2-clean", "worker", "DRW-0002/T01", dispatch_api.Runner("fake", "offline", "fixture"),
                                              10, "dispatch/prompt.md", "c" * 64, stage="build", drawing_id="DRW-0002", drawing_revision=1)
        self.add("dispatch.requested", dispatch_api.requested_payload(spec_drw2) | {"task_id": "T01"}, obj={"kind": "dispatch", "id": "d-drw2-clean"})
        self.review("rv-drw2-clean", "d-drw2-clean", task_id="T01")
        ver3, evs3 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_drw2_clean = json.loads(ledger_view._project_tier(self.root, 1, ver3, evs3, now=NOW, target_override=(reg2, drw2, "T01")))
        l1_drw2_t02 = json.loads(ledger_view._project_tier(self.root, 1, ver3, evs3, now=NOW, target_override=(reg2, drw2, "T02")))
        l2_drw2_clean = json.loads(ledger_view._project_tier(self.root, 2, ver3, evs3, now=NOW, target_override=(reg2, drw2, "T01")))
        self.assertEqual(l1_drw2_clean["self_review"], {"limit": 3, "rounds": 1})
        self.assertEqual(l1_drw2_t02["self_review"], {"limit": 3, "rounds": 0})
        self.assertEqual(l2_drw2_clean, {"ambiguous_history": [
            {"reason": "missing_task_id", "seq": d_target_only["seq"]},
            {"reason": "conflicting_task_id", "seq": d_self_conflict["seq"]},
        ]})

    def test_r28_f02_review_state_transition_shares_attribution_with_rounds(self):
        """R28 F-02: review.requested state transition (completed -> reviewing) and self-review round counting share one attribution decision over all 4 coordinate sources (object, payload, artifact, dispatch); coordinate conflicts preserve L2 diagnostics without advancing any candidate task state, while consistent 4-source coordinates advance normally."""
        # 1. Exact F-02 repro: completed T01 receives review.requested with object=DRW-0001/T01, payload.task_id=T01,
        #    but package.artifact pointing to DRW-0001/T02. T01 must stay COMPLETED (not REVIEWING) and L2 must record the conflict.
        self.add("task.completed", TASK)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        rv_art_conflict = self.add("review.requested", {
            "review_id": "rv-r28-art-conflict", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0001/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T01"})
        expected_art_diag = {
            "seq": rv_art_conflict["seq"], "reason": "conflicting_task_id",
            "sources": {"artifact": "T02", "object": "T01", "payload": "T01"},
        }
        l1_after = json.loads(self.view(1))
        l2_after = json.loads(self.view(2))
        self.assertEqual(l1_after["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(l2_after["ambiguous_history"], [expected_art_diag])

        # Neither T01 nor T02 enters reviewing via target_override preview projection either.
        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        ov_t01 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T01")))
        ov_t02 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg1, self.drawing, "T02")))
        self.assertEqual(ov_t01["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(ov_t02["current_task"]["state"], flow_model.CURRENT)
        self.assertEqual(ov_t01["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertEqual(ov_t02["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})

        # 2. Additional cross-source conflicts (dispatch vs object/payload, drawing conflict, dispatch-ended conflict) also block state transition and record L2 diagnostics.
        self.start_dispatch("d-t02", target="DRW-0001/T02", task_id="T02")
        self.end_dispatch("d-t02", outcome="returned", task_id="T02")
        rv_disp_conflict = self.add("review.requested", {
            "review_id": "rv-r28-disp-conflict", "dispatch_id": "d-t02", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T01"})
        rv_drw_conflict = self.add("review.requested", {
            "review_id": "rv-r28-drw-conflict", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0002/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T01"})
        self.start_dispatch("d-end-mismatch", target="DRW-0001/T01", task_id="T01")
        self.end_dispatch("d-end-mismatch", outcome="returned", task_id="T02")
        rv_end_conflict = self.add("review.requested", {
            "review_id": "rv-r28-end-conflict", "dispatch_id": "d-end-mismatch", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/T01"})

        l1_multi = json.loads(self.view(1))
        l2_multi = json.loads(self.view(2))
        self.assertEqual(l1_multi["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_multi["self_review"], {"limit": 3, "rounds": None, "ambiguous": 4})
        self.assertIn({"seq": rv_disp_conflict["seq"], "reason": "conflicting_task_id", "sources": {"dispatch": "T02", "object": "T01", "payload": "T01"}}, l2_multi["ambiguous_history"])
        self.assertIn({"seq": rv_drw_conflict["seq"], "reason": "conflicting_drawing_id"}, l2_multi["ambiguous_history"])
        self.assertIn({"seq": rv_end_conflict["seq"], "reason": "conflicting_task_id", "sources": {"dispatch_ended": "T02", "dispatch_target": "T01", "dispatch_task_id": "T01", "object": "T01", "payload": "T01"}}, l2_multi["ambiguous_history"])

        # 3. Positive control on a clean task (DRW-0002/T02, untouched by T01 conflicts): all 4 sources
        #    (object, payload, artifact, linked dispatch) unanimously point to DRW-0002/T02 ->
        #    state advances completed -> reviewing, rounds=1, no conflict from this review.
        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        self.register_drawing(drw2)
        task2 = {"task_id": "T02", "drawing_id": "DRW-0002"}
        self.add("task.activated", task2, obj={"kind": "task", "id": "DRW-0002/T02"})
        self.start_dispatch("d-drw2-t02-agree", target="DRW-0002/T02", task_id="T02", drawing_id="DRW-0002")
        self.end_dispatch("d-drw2-t02-agree", outcome="returned", task_id="T02")
        self.add("task.completed", task2, obj={"kind": "task", "id": "DRW-0002/T02"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        self.add("review.requested", {
            "review_id": "rv-r28-all4-agree", "dispatch_id": "d-drw2-t02-agree", "task_id": "T02",
            "package": {"artifact": "dispatch/DRW-0002/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0002/T02"})
        l1_ok = json.loads(self.view(1))
        self.assertEqual(l1_ok["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(l1_ok["self_review"], {"limit": 3, "rounds": 1})

        # 4. Also verify dispatch-linked review (object.kind=review) with artifact mismatch blocks state transition too.
        task3 = {"task_id": "T03", "drawing_id": "DRW-0002"}
        self.add("task.activated", task3, obj={"kind": "task", "id": "DRW-0002/T03"})
        self.start_dispatch("d-drw2-t03", target="DRW-0002/T03", task_id="T03", drawing_id="DRW-0002")
        self.end_dispatch("d-drw2-t03", outcome="returned", task_id="T03")
        self.add("task.completed", task3, obj={"kind": "task", "id": "DRW-0002/T03"})
        rv_disp_art = self.add("review.requested", {
            "review_id": "rv-r28-disp-art-conflict", "dispatch_id": "d-drw2-t03", "task_id": "T03",
            "package": {"artifact": "dispatch/DRW-0002/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r28-disp-art-conflict"})
        l1_t03 = json.loads(self.view(1))
        l2_t03 = json.loads(self.view(2))
        self.assertEqual(l1_t03["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_t03["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertIn({"seq": rv_disp_art["seq"], "reason": "conflicting_task_id", "sources": {"artifact": "T02", "dispatch": "T03", "payload": "T03"}}, l2_t03["ambiguous_history"])

    def test_r30_f04_late_conflicting_dispatch_ended_does_not_revert_earlier_review(self):
        """R30 F-04: replay attribution uses only dispatch evidence already recorded up to each review.requested seq; a later conflicting dispatch.ended must not retroactively revert an earlier completed -> reviewing transition or corrupt its attribution."""
        self.add("task.completed", TASK)
        req = self.start_dispatch("d-r30-late-end", target="DRW-0001/T01", task_id="T01")
        rv_early = self.review("rv-r30-before-end", "d-r30-late-end", task_id="T01")
        before_l1 = json.loads(self.view(1))
        self.assertEqual(before_l1["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(before_l1["self_review"], {"limit": 3, "rounds": 1})
        self.assertIsNone(self.view(2))

        # Append a conflicting dispatch.ended for the same dispatch_id AFTER review.requested.
        end = self.end_dispatch("d-r30-late-end", outcome="returned", task_id="T02")
        after_l1 = json.loads(self.view(1))
        after_l2 = json.loads(self.view(2))
        self.assertEqual(after_l1["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(after_l1["self_review"], {"limit": 3, "rounds": 1})
        self.assertEqual(after_l2["ambiguous_history"], [
            {"seq": req["seq"], "reason": "conflicting_task_id"},
            {"seq": end["seq"], "reason": "conflicting_task_id"},
        ])
        self.assertNotIn(rv_early["seq"], [row["seq"] for row in after_l2["ambiguous_history"]])

        # Target-override parity for T01 also retains REVIEWING and rounds=1.
        ver, evs = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        ov_t01 = json.loads(ledger_view._project_tier(self.root, 1, ver, evs, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertEqual(ov_t01["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(ov_t01["self_review"], {"limit": 3, "rounds": 1})

        # Reverse control: a later review.requested recorded AFTER the conflicting dispatch.ended DOES see the conflict and cannot advance T03.
        task3 = {"task_id": "T03", "drawing_id": "DRW-0001"}
        self.add("task.activated", task3, obj={"kind": "task", "id": "DRW-0001/T03"})
        self.add("task.completed", task3, obj={"kind": "task", "id": "DRW-0001/T03"})
        self.start_dispatch("d-r30-early-end", target="DRW-0001/T03", task_id="T03")
        self.end_dispatch("d-r30-early-end", outcome="returned", task_id="T02")
        rv_after = self.review("rv-r30-after-end", "d-r30-early-end", task_id="T03", obj={"kind": "task", "id": "DRW-0001/T03"})
        l1_t03 = json.loads(self.view(1))
        l2_t03 = json.loads(self.view(2))
        self.assertEqual(l1_t03["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_t03["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertIn({"seq": rv_after["seq"], "reason": "conflicting_task_id",
                       "sources": {"dispatch_ended": "T02", "dispatch_target": "T03", "dispatch_task_id": "T03", "object": "T03", "payload": "T03"}},
                      l2_t03["ambiguous_history"])

    def test_r30_f05_bare_task_review_uses_event_drawing_for_cross_drawing_conflict(self):
        """R30 F-05: a bare task object (id='T01') contributes the active drawing at event time as its object drawing source; when package.artifact points to another drawing's T01, cross-drawing conflict diagnostics are preserved and neither candidate task advances, while unambiguous same-drawing bare task reviews and non-task review objects behave unchanged."""
        self.add("task.completed", TASK)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        drw2 = self.drawing | {"drawing_id": "DRW-0002"}
        self.register_drawing(drw2)
        task2_t01 = {"task_id": "T01", "drawing_id": "DRW-0002"}
        self.add("task.activated", task2_t01, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.add("task.completed", task2_t01, obj={"kind": "task", "id": "DRW-0002/T01"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        # While DRW-0002 is active, bare object T01 + payload.task_id=T01 + artifact DRW-0001/T01 -> cross-drawing conflict.
        rv_bare_cross = self.add("review.requested", {
            "review_id": "rv-r30-bare-cross", "dispatch_id": "", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0001/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "T01"})
        expected_diag = {"seq": rv_bare_cross["seq"], "reason": "conflicting_drawing_id"}

        ver1, evs1 = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0002", "revision": 1, "drawing_hash": drawing_hash(drw2),
                "prd": dict(drw2["prd"]), "milestone": "M8A"}
        for label, reg, blk in (("DRW-0001", reg1, self.drawing), ("DRW-0002", reg2, drw2)):
            with self.subTest(conflict_drawing=label):
                l1 = json.loads(ledger_view._project_tier(self.root, 1, ver1, evs1, now=NOW, target_override=(reg, blk, "T01")))
                self.assertEqual(l1["current_task"]["state"], flow_model.COMPLETED)
                self.assertEqual(l1["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
                raw_l2 = ledger_view._project_tier(self.root, 2, ver1, evs1, now=NOW, target_override=(reg, blk, "T01"))
                self.assertIsNotNone(raw_l2)
                self.assertEqual(json.loads(raw_l2)["ambiguous_history"], [expected_diag])
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)
        raw_active_l2 = self.view(2)
        self.assertIsNotNone(raw_active_l2)
        self.assertEqual(json.loads(raw_active_l2)["ambiguous_history"], [expected_diag])

        # Positive control 1: unambiguous bare task review within the active drawing (DRW-0002/T02) advances normally.
        task2_t02 = {"task_id": "T02", "drawing_id": "DRW-0002"}
        self.add("task.activated", task2_t02, obj={"kind": "task", "id": "DRW-0002/T02"})
        self.add("task.completed", task2_t02, obj={"kind": "task", "id": "DRW-0002/T02"})
        self.add("review.requested", {
            "review_id": "rv-r30-bare-same", "dispatch_id": "", "task_id": "T02",
            "package": {"artifact": "dispatch/DRW-0002/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "T02"})
        l1_same = json.loads(self.view(1))
        self.assertEqual(l1_same["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(l1_same["self_review"], {"limit": 3, "rounds": 1})

        # Positive control 2: non-task review object (kind='review') while DRW-0002 is active pointing to DRW-0001/T02 does not spuriously conflict.
        self.add("review.requested", {
            "review_id": "rv-r30-non-task-other-drw", "dispatch_id": "", "task_id": "T02",
            "package": {"artifact": "dispatch/DRW-0001/T02/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r30-non-task-other-drw"})
        ver2, evs2 = ledger_query.load_verified_events(self.root, now=NOW)
        l1_a_t02 = json.loads(ledger_view._project_tier(self.root, 1, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T02")))
        l2_a_t02 = json.loads(ledger_view._project_tier(self.root, 2, ver2, evs2, now=NOW, target_override=(reg1, self.drawing, "T02")))
        self.assertEqual(l1_a_t02["self_review"], {"limit": 3, "rounds": 1})
        self.assertEqual(l2_a_t02["ambiguous_history"], [expected_diag])

    def test_r31_f01_upgraded_drawing_dispatch_review_advances_completed_to_reviewing(self):
        """R31 F-01: dispatch-linked kind=review transitions bind by the effective drawing revision when dispatch.requested occurred, not by requiring a single historical activation; both pre-upgrade (rev1) and post-upgrade (rev2) dispatches advance completed -> reviewing while rev1 dispatches cannot advance rev2."""
        # 1. Pre-upgrade (rev1): normal dispatch + completed + kind=review advances T01 to reviewing.
        self.start_dispatch("d-r31-rev1", target="DRW-0001/T01", task_id="T01", revision=1)
        self.end_dispatch("d-r31-rev1", outcome="returned", task_id="T01")
        self.add("task.completed", TASK, obj={"kind": "task", "id": TARGET, "rev": 1})
        self.add("review.requested", {
            "review_id": "rv-r31-rev1", "dispatch_id": "d-r31-rev1", "task_id": "T01",
            "package": {"artifact": {"path": "dispatch/DRW-0001/T01/code-bundle.json", "sha256": "a" * 64}},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r31-rev1"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)

        # 2. Upgrade same drawing to rev2 and activate + complete T01 on rev2.
        rev1_drawing = dict(self.drawing)
        rev2_drawing = self.drawing | {"revision": 2}
        self.register_drawing(rev2_drawing)
        self.add("task.activated", TASK, obj={"kind": "task", "id": TARGET, "rev": 2})
        self.add("task.completed", TASK, obj={"kind": "task", "id": TARGET, "rev": 2})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        # 3. Negative guard: a review linked to the old rev1 dispatch must NOT advance rev2's completed T01.
        self.add("review.requested", {
            "review_id": "rv-r31-stale-rev1-disp", "dispatch_id": "d-r31-rev1", "task_id": "T01",
            "package": {"artifact": {"path": "dispatch/DRW-0001/T01/code-bundle.json", "sha256": "a" * 64}},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r31-stale-rev1-disp"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        # 4. Post-upgrade (rev2): dispatch created while rev2 is active + kind=review advances T01 completed -> reviewing.
        self.start_dispatch("d-r31-rev2-t01", target="DRW-0001/T01", task_id="T01", revision=2)
        self.end_dispatch("d-r31-rev2-t01", outcome="returned", task_id="T01")
        self.add("review.requested", {
            "review_id": "rv-r31-rev2-t01", "dispatch_id": "d-r31-rev2-t01", "task_id": "T01",
            "package": {"artifact": {"path": "dispatch/DRW-0001/T01/code-bundle.json", "sha256": "b" * 64}},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r31-rev2-t01"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)

        # 5. Exact submit.begin_code_review shape on rev2 T02 (kind=review, no payload.task_id, artifact mapping).
        task2 = {"task_id": "T02", "drawing_id": "DRW-0001"}
        self.add("task.activated", task2, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 2})
        self.start_dispatch("d-r31-rev2-t02", target="DRW-0001/T02", task_id="T02", revision=2)
        self.end_dispatch("d-r31-rev2-t02", outcome="returned", task_id="T02")
        self.add("task.completed", task2, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 2})
        self.add("review.requested", {
            "review_id": "rv-r31-rev2-submit", "dispatch_id": "d-r31-rev2-t02",
            "package": {"artifact": {"path": "dispatch/DRW-0001/T02/code-bundle.json", "sha256": "c" * 64}},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "review", "id": "rv-r31-rev2-submit"})
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.REVIEWING)

        # 6. Historical target_override projection for rev1 still preserves rev1 T01 in reviewing, and rev2 T01/T02 in reviewing.
        ver, evs = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(rev1_drawing),
                "prd": dict(rev1_drawing["prd"]), "milestone": "M8A"}
        reg2 = {"drawing_id": "DRW-0001", "revision": 2, "drawing_hash": drawing_hash(rev2_drawing),
                "prd": dict(rev2_drawing["prd"]), "milestone": "M8A"}
        ov_rev1 = json.loads(ledger_view._project_tier(self.root, 1, ver, evs, now=NOW, target_override=(reg1, rev1_drawing, "T01")))
        ov_rev2_t01 = json.loads(ledger_view._project_tier(self.root, 1, ver, evs, now=NOW, target_override=(reg2, rev2_drawing, "T01")))
        ov_rev2_t02 = json.loads(ledger_view._project_tier(self.root, 1, ver, evs, now=NOW, target_override=(reg2, rev2_drawing, "T02")))
        self.assertEqual(ov_rev1["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(ov_rev2_t01["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(ov_rev2_t02["current_task"]["state"], flow_model.REVIEWING)

    def test_r31_f02_unparseable_explicit_task_object_preserves_diagnostics_without_advancing(self):
        """R31 F-02: an explicit task object whose id cannot be parsed (e.g. TXX, DRW-0001/TXX, empty) must preserve conflict/invalid diagnostics, never count a self-review round, and never advance any task state; non-task objects (kind=review/drawing) keep existing behavior."""
        self.add("task.completed", TASK)
        self.assertEqual(json.loads(self.view(1))["current_task"]["state"], flow_model.COMPLETED)

        # 1. Exact F-02 repro: explicit task object with unparseable id='TXX' and payload.task_id='T01'.
        rv_txx = self.add("review.requested", {
            "review_id": "rv-r31-bad-txx", "dispatch_id": "", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "TXX"})
        l1_txx = json.loads(self.view(1))
        raw_l2_txx = self.view(2)
        self.assertEqual(l1_txx["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_txx["self_review"], {"limit": 3, "rounds": None, "ambiguous": 1})
        self.assertIsNotNone(raw_l2_txx)
        self.assertEqual(json.loads(raw_l2_txx)["ambiguous_history"], [
            {"seq": rv_txx["seq"], "reason": "invalid_task_coordinates"},
        ])

        # 2. Additional unparseable explicit task objects (qualified DRW-0001/TXX with artifact/dispatch, and blank id) also fail closed.
        self.start_dispatch("d-r31-t01-ok", target="DRW-0001/T01", task_id="T01")
        self.end_dispatch("d-r31-t01-ok", outcome="returned", task_id="T01")
        rv_qual_bad = self.add("review.requested", {
            "review_id": "rv-r31-qual-bad", "dispatch_id": "d-r31-t01-ok", "task_id": "T01",
            "package": {"artifact": "dispatch/DRW-0001/T01/code-bundle.json"},
            "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": "DRW-0001/TXX"})
        rv_empty_id = self.add("review.requested", {
            "review_id": "rv-r31-empty-id", "dispatch_id": "", "task_id": "T01",
            "package": {}, "channels": [], "rubric": "codist/review-rubric@1", "checklist": {},
        }, obj={"kind": "task", "id": ""})
        l1_after = json.loads(self.view(1))
        l2_after = json.loads(self.view(2))
        self.assertEqual(l1_after["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(l1_after["self_review"], {"limit": 3, "rounds": None, "ambiguous": 3})
        self.assertEqual(l2_after["ambiguous_history"], [
            {"seq": rv_txx["seq"], "reason": "invalid_task_coordinates"},
            {"seq": rv_qual_bad["seq"], "reason": "invalid_task_coordinates"},
            {"seq": rv_empty_id["seq"], "reason": "invalid_task_coordinates"},
        ])

        # Target-override parity for T01 confirms state stays COMPLETED and rounds stay None.
        ver, evs = ledger_query.load_verified_events(self.root, now=NOW)
        reg1 = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(self.drawing),
                "prd": dict(self.drawing["prd"]), "milestone": "M8A"}
        ov_t01 = json.loads(ledger_view._project_tier(self.root, 1, ver, evs, now=NOW, target_override=(reg1, self.drawing, "T01")))
        self.assertEqual(ov_t01["current_task"]["state"], flow_model.COMPLETED)
        self.assertEqual(ov_t01["self_review"], {"limit": 3, "rounds": None, "ambiguous": 3})

        # 3. Positive controls ("no task object" and valid task object keep existing behavior on sibling T02/T03).
        task2 = {"task_id": "T02", "drawing_id": "DRW-0001"}
        self.add("task.activated", task2, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.start_dispatch("d-r31-t02-ok", target="DRW-0001/T02", task_id="T02")
        self.end_dispatch("d-r31-t02-ok", outcome="returned", task_id="T02")
        self.add("task.completed", task2, obj={"kind": "task", "id": "DRW-0001/T02"})
        self.review("rv-r31-t02-notaskobj", "d-r31-t02-ok", task_id="T02")
        l1_t02 = json.loads(self.view(1))
        self.assertEqual(l1_t02["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(l1_t02["self_review"], {"limit": 3, "rounds": 1})

        task3 = {"task_id": "T03", "drawing_id": "DRW-0001"}
        self.add("task.activated", task3, obj={"kind": "task", "id": "DRW-0001/T03"})
        self.add("task.completed", task3, obj={"kind": "task", "id": "DRW-0001/T03"})
        self.review("rv-r31-t03-validobj", "offline", task_id="T03", obj={"kind": "task", "id": "DRW-0001/T03"})
        l1_t03 = json.loads(self.view(1))
        self.assertEqual(l1_t03["current_task"]["state"], flow_model.REVIEWING)
        self.assertEqual(l1_t03["self_review"], {"limit": 3, "rounds": 1})
