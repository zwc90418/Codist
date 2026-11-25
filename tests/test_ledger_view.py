"""AC-190: canonical L1/L2 bytes from a real temporary ledger."""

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
from codist import flow_model, ledger_core, ledger_shapes, ledger_view, review_debt
from codist.canonical import canonical_bytes
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger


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
        return self.store.append(event_type, {"role": role, "id": "offline"},
                                 obj or {"kind": "task", "id": TARGET}, payload, at=at, cause_seq=cause_seq)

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

    def start_dispatch(self, dispatch_id, *, target=TARGET, task_id="T01", revision=1):
        obj = {"kind": "dispatch", "id": dispatch_id}
        spec = dispatch_api.DispatchSpec(dispatch_id, "worker", target, dispatch_api.Runner("fake", "offline", "fixture"),
                                         10, "dispatch/prompt.md", "c" * 64, stage="build",
                                         drawing_id="DRW-0001", drawing_revision=revision)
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
        self.add("task.blocked", TASK | {"code": "GATE_WAIT", "suggested_action": "fix", "default_if_ignored": "wait"})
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
        self.assertEqual(l1["blocked_codes"], ["GATE_WAIT"])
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
        self.note("future", at="2026-01-03T00:00:00Z")
        self.grant("revoked")
        self.add("grant.revoked", {"grant_id": "revoked", "reason": "done", "capability_ref": "offline"})
        self.grant("expired", expiry=NOW.isoformat())
        self.dispatch("failed")
        self.dispatch("fixed", outcome="returned")
        self.write_debt("closed")
        identity = {"kind": "drawing", "id": "DRW-0001", "revision": 1}
        self.review_fact(identity, expiry=NOW.isoformat())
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
