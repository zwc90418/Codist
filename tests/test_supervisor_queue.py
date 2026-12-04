"""Offline acceptance for the supervisor drawing queue."""

from __future__ import annotations

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import activation, arch_impact, arch_schema, drawing_registry, ledger_store, ledger_view, milestones, next_model, review_placeholder
from codist import next as next_route
from codist import channel_adapter, drawing_parse, prd_registry, supervisor, supervisor_lease, supervisor_loop, supervisor_queue
from codist.canonical import content_hash, prd_digest, prd_hash
from codist.declarations import drawing_hash
from tests import drawing_support
from tests import test_arch_register as arch_fixture
from tests import test_drawing_contract as drawing_fixture
from tests import test_drawing_relations as relations_fixture
from tests import test_milestones as plan_fixture
from tests.support import write_review_record
from tests.registration_support import fixture_append

NOW = datetime(2026, 11, 25, tzinfo=timezone.utc)
AT = NOW.isoformat()
ACTOR = {"role": "supervisor", "id": "supervisor"}
VALIDATOR = {"role": "validator", "id": "fixture-validator"}
PRD = {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}
FIRST, SECOND, THIRD = "DRW-0001", "DRW-0002", "DRW-0003"


class QueueFixture(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.store = ledger_store.Ledger(self.root)
        self.enterContext(patch.dict(os.environ, {}, clear=False))
        for key in (*supervisor_lease.ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(channel_adapter._default, "_live_probe", False))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        lease = supervisor.SupervisorLeaseGuard(
            self.root, codist_home=self.home, now_fn=lambda: NOW, ledger=self.store,
        ).bind("fixture-queue-session", now=NOW)
        self.enterContext(patch.dict(os.environ, {
            "CODIST_HOME": str(self.home),
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease.lease_key,
        }))
        self.queue = self.root / supervisor_queue.QUEUE_PATH
        self.pins = {}

    def append(self, event, kind, owner, payload, actor=VALIDATOR):
        return self.store.append(event, actor, {"kind": kind, "id": owner, "rev": 1}, payload, at=AT)

    def seed_drawing(self, owner, *, deps=(), kind="build", reqs=(), prd=PRD, arch=None, validated=True, milestone="M9"):
        block = {"schema": "codist/drawing@7", "drawing_id": owner, "revision": 1, "milestone": milestone,
                 "prd": prd, "tasks": [{"task_id": "T01", "kind": kind, "depends_on": list(deps),
                                         "traces": {"req_refs": list(reqs)}}]}
        if arch is not None:
            block["architecture"] = {"arch": {"arch_id": arch["id"], "revision": arch["rev"], "hash": arch["hash"]}}
        path = self.root / "drawings" / f"{owner}.md"
        path.parent.mkdir(exist_ok=True)
        fence = chr(96) * 3
        path.write_text(f"{fence}codist-drawing\n{json.dumps(block)}\n{fence}\n", encoding="utf-8")
        digest = drawing_hash(block)
        self.pins[owner] = digest
        drawing_registry.append_registry(self.root, {"drawing_id": owner, "revision": 1, "drawing_hash": digest,
                                                      "prd_hash": prd["hash"], "at": AT})
        if validated:
            fixture_append(self.store, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": owner, "rev": 1},
                           {"drawing_id": owner, "revision": 1, "drawing_hash": digest, "json_hash": "d" * 64,
                            "prd": prd, "task_ids": ["T01"], "milestone": milestone}, at=AT)

    def seed_prd(self, prd):
        return fixture_append(self.store, "prd.registered", VALIDATOR, {"kind": "prd", "id": prd["id"], "rev": prd["rev"]},
                                 {"prd_id": prd["id"], "revision": prd["rev"], "prd_hash": prd["hash"],
                                  "digest": prd["hash"], "title": "fixture", "req_count": 1, "ac_count": 1,
                                  "confirmed_by": "operator", "confirmed_at": AT}, at=AT)

    def activate(self, drawing_id):
        activation.activate(self.root, drawing_id, 1, actor=ACTOR, at=AT, ledger=self.store)

    def close(self, drawing_id, task_id="T01"):
        for event in ("task.completed", "task.accepted"):
            self.append(event, "task", f"{drawing_id}/{task_id}", {"task_id": task_id, "drawing_id": drawing_id}, ACTOR)
        self.append("drawing.closed", "drawing", drawing_id, {
            "drawing_id": drawing_id, "revision": 1, "drawing_hash": self.pins[drawing_id],
            "reason": "offline fake worker and reviewer finished", "capability_ref": "operator@fixture:close",
            "scope": [], "handover": [],
        })

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = supervisor.main([*args, "--root", str(self.root), "--json"])
        return result, stdout.getvalue(), stderr.getvalue()

    def cli(self, action, *args):
        return self.run_cli("queue", action, *args)

    def ok(self, *args):
        code, stdout, stderr = self.cli(*args)
        self.assertEqual(code, 0, stderr)
        return json.loads(stdout)

    def tick(self):
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, stdout, stderr = self.run_cli("run", "--max-ticks", "1")
        self.assertEqual(code, 0, stderr)
        return json.loads(stdout)

    def reject(self, error, *args):
        before = self.queue.read_bytes() if self.queue.exists() else None
        code, stdout, stderr = self.cli(*args)
        self.assertEqual(code, 2, stderr)
        self.assertEqual(stdout, "")
        result = json.loads(stderr)
        self.assertEqual(result["code"], error)
        self.assertEqual(result["fix"], supervisor_queue.OTHER_CODES[error]["fix"])
        self.assertTrue(result["fix"])
        after = self.queue.read_bytes() if self.queue.exists() else None
        self.assertEqual(after, before)
        return result


class QueueOrder(QueueFixture):
    def test_three_drawings_in_order(self):
        self.seed_drawing(FIRST)
        self.seed_drawing(SECOND, deps=(f"{FIRST}/T01",))
        self.seed_drawing(THIRD, deps=(f"{SECOND}/T01",))
        self.activate(FIRST)
        before = (self.root / "ledger" / "current.jsonl").read_bytes()
        self.ok("add", SECOND)
        self.ok("add", THIRD)
        listed = self.ok("list")
        self.assertEqual(listed["active"]["drawing_id"], FIRST)
        self.assertEqual([item["drawing_id"] for item in listed["pending"]], [SECOND, THIRD])
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), before)
        for owner in (FIRST, SECOND, THIRD):
            self.tick()
            self.assertEqual(self.ok("list")["active"]["drawing_id"], owner)
            self.close(owner)
        self.tick()
        self.assertIsNone(self.ok("list")["active"])
        self.assertEqual(self.ok("list")["pending"], [])
        events = self.store.verified_events()
        self.assertEqual([event["payload"]["drawing"]["id"] for event in events
                          if event["type"] == "drawing.activated"], [FIRST, SECOND, THIRD])
        self.assertEqual([event["payload"]["drawing_id"] for event in events
                          if event["type"] == "drawing.closed"], [FIRST, SECOND, THIRD])

    def test_dependency_inversion_rejected(self):
        self.seed_drawing(FIRST, deps=(f"{THIRD}/T01",))
        self.seed_drawing(SECOND)
        self.seed_drawing(THIRD, deps=(f"{FIRST}/T01",))
        self.ok("add", SECOND)
        self.activate(FIRST)
        result = self.reject("E_DEPENDS_CYCLE", "add", THIRD)
        self.assertIn(f"{FIRST} depends on {THIRD}", result["message"])
        self.assertEqual(result["kind"], "business_reject")
        self.reject("E_DEPENDS_CYCLE", "add", "DRW-9999")

    def test_registry_tuple_must_match_ledger_before_enqueue(self):
        self.seed_drawing(FIRST)
        self.seed_drawing(SECOND, validated=False)
        self.seed_drawing(THIRD)
        self.ok("add", FIRST)
        self.assertEqual(self.reject("E_DEPENDS_CYCLE", "add", SECOND)["kind"], "business_reject")
        for revision, digest in ((1, "c" * 64), (2, self.pins[THIRD])):
            with self.subTest(revision=revision):
                registry = self.root / "drawings/REGISTRY.json"
                document = json.loads(registry.read_bytes())
                row = next(item for item in document["entries"] if item["drawing_id"] == THIRD)
                row.update(revision=revision, drawing_hash=digest)
                registry.write_text(json.dumps(document), encoding="utf-8")
                result = self.reject("E_DEPENDS_CYCLE", "add", THIRD)
                self.assertEqual(result["kind"], "business_reject")

    def test_duplicate_corruption_and_schema_are_invalid(self):
        self.seed_drawing(FIRST)
        self.ok("add", FIRST)
        result = self.reject("E_SUPERVISOR_QUEUE_INVALID", "add", FIRST)
        self.assertEqual(result["kind"], "conflict")
        valid = self.queue.read_bytes()
        for raw in (valid[:20], valid.replace(b"queue@1", b"queue@2"), b'{"schema":1,"schema":2}'):
            with self.subTest(raw=raw):
                self.queue.write_bytes(raw)
                self.reject("E_SUPERVISOR_QUEUE_INVALID", "list")
                self.reject("E_SUPERVISOR_QUEUE_INVALID", "add", FIRST)
                before = self.store.verified_events()
                self.tick()
                self.assertEqual(self.store.verified_events(), before)
                self.assertEqual(self.queue.read_bytes(), raw)

    def test_drop_keeps_dependencies_and_injected_clock(self):
        self.seed_drawing(FIRST)
        self.seed_drawing(SECOND, deps=(f"{FIRST}/T01",))
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            self.ok("add", FIRST)
        state = self.ok("list")
        shanghai = "2026-11-25T08:00:00+08:00"
        self.assertEqual((state["updated_at"], state["pending"][0]["enqueued_at"]), (shanghai, shanghai))
        self.ok("add", SECOND)
        self.reject("E_DEPENDS_CYCLE", "drop", FIRST)
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            state = self.ok("drop", SECOND)
        self.assertEqual((state["updated_at"], state["pending"][0]["enqueued_at"]), (shanghai, shanghai))
        self.assertEqual(self.ok("drop", FIRST)["pending"], [])


class RepairStack(QueueFixture):
    def test_pop_back_to_main(self):
        self.seed_drawing(FIRST)
        self.seed_drawing(SECOND)
        self.seed_drawing(THIRD, kind="repair")
        self.activate(FIRST)
        self.append("task.activated", "task", f"{FIRST}/T01", {"task_id": "T01", "drawing_id": FIRST}, ACTOR)
        self.ok("add", SECOND)
        before = self.queue.read_bytes()
        self.ok("add", THIRD, "--repair")
        self.assertEqual(self.ok("list")["active"]["drawing_id"], THIRD)
        self.close(THIRD)
        self.tick()
        self.assertEqual(self.ok("list")["active"]["drawing_id"], FIRST)
        self.assertEqual(self.queue.read_bytes(), before)
        projection = json.loads(ledger_view.build_tier(self.root, 1, now=NOW))
        resumed = projection["active_drawing"]["id"], projection["current_task"]["id"]
        self.assertEqual(resumed, (FIRST, "T01"))
        self.close(*resumed)
        self.tick()
        self.assertEqual(self.ok("list")["active"]["drawing_id"], SECOND)
        self.assertEqual([event["payload"]["drawing"]["id"] for event in self.store.verified_events()
                          if event["type"] == "drawing.activated"], [FIRST, THIRD, SECOND])


class Delegation(QueueFixture):
    def prepare_design(self, *, prd_block=None, milestone="M9"):
        arch_block = {key: value for key, value in arch_fixture.SAMPLE.items() if key != "confirmation"}
        if prd_block is not None:
            arch_block["prd"] = {"id": prd_block["prd_id"], "rev": prd_block["revision"], "hash": prd_hash(prd_block)}
            arch_block["modules"] = [{**row, "layer": "cli"} if row["id"] == "portability" else row
                                     for row in arch_block["modules"]]
        prd = arch_block["prd"]
        self.seed_prd(prd)
        arch_fixture.write_prd_registry(self.root, rev=prd["rev"], prd_hash=prd["hash"])
        if prd_block is not None:
            (self.root / "prd/PRD-0001.md").write_text(
                "```codist-prd\n" + json.dumps(prd_block) + "\n```\n", encoding="utf-8")
            prd_registry.write_artifact(self.root, prd_block, prd["hash"],
                                       prd_digest(prd_block["requirements"], prd_block["acceptance"]))
            write_review_record(self.root, prd_block, at="2026-11-24T00:00:00Z")
        arch_path = arch_fixture.write_arch(self.root, arch_block)
        (self.root / "arch").mkdir()
        arch_path = arch_path.rename(self.root / "arch/ARCH-0001.md")
        unsigned = arch_path.read_bytes()
        arch = {"id": "ARCH-0001", "rev": 1, "hash": arch_schema.content_digest(arch_block)}
        review_placeholder.write_placeholder(self.root, review_placeholder.make_placeholder(
            "arch", arch["id"], arch["rev"], arch["hash"], reason="offline fake reviewer",
            target_milestone=milestone, created_by="supervisor", at=AT))
        plan = plan_fixture.block2(prd=prd, arch=arch, milestones=[{
            **plan_fixture.block()["milestones"][0], "id": milestone, "req_refs": ["REQ-01"],
        }], scale_hint={"mode": "target_count", "target": 1, "derived_count": 1, "rationale": "one milestone"})
        (self.root / "docs").mkdir()
        (self.root / "docs/MILESTONES.draft.md").write_text(plan_fixture.proposal(plan), encoding="utf-8")
        impact = json.loads(plan_fixture.write_impact(self.root).read_bytes())
        impact["pair"] = arch_impact.pair(prd["id"], prd["rev"], arch["id"], arch["rev"])
        arch_impact.write_record(self.root, impact)
        plan_fixture.write_placeholder(self.root, 1, content_hash(milestones.plan_document(plan)))
        return prd, arch, arch_path, unsigned

    def grant(self, kind, owner, revision=1, *, purpose="design confirmation", reason="fixture", source="fixture"):
        return self.store.record_grant({"object": {"kind": kind, "id": owner, "revision": revision},
            "reason": reason, "authorization": f"operator@{source}:{purpose}",
            "expires_at": "2026-12-01T00:00:00Z"}, actor=ACTOR, at=AT)[0]

    def blocked(self, stage):
        before = self.store.verified_events()
        outcome = self.tick()
        self.assertEqual((outcome.get("stage"), outcome.get("blocker"), outcome["ticks"]),
                         (stage, "BLOCK_CONFIRM_REQUIRED", 1), outcome)
        self.assertEqual(self.store.verified_events(), before)
        self.assertIsNone(self.ok("list")["active"])

    def test_stage_delegation_advances_and_missing_blocks_confirm(self):
        prd_block = json.loads(json.dumps(arch_fixture.PRD_BLOCK))
        prd_block["acceptance"][0]["verify"] = {"kind": "manual", "steps": ["inspect fixture"],
            "why": "offline fixture", "judge": "operator", "due": "2026-12-31"}
        _, arch, arch_path, unsigned = self.prepare_design(prd_block=prd_block, milestone="M1")
        self.blocked("arch")
        self.grant("arch", arch["id"], 2)
        self.blocked("arch")
        for stage, kind, owner, target in (("arch", "arch", arch["id"], "milestones"),
                ("milestones", "milestone", "PLAN", "drawing"), ("drawing", "drawing", FIRST, "dispatch")):
            if stage == "drawing":
                block = drawing_fixture.at3_signed(prd_block)
                block = json.loads(json.dumps(block).replace("demo.domain", "arch_schema").replace("demo.cli", "portability"))
                graph = block["architecture"]
                graph["layers"] = [row for row in graph["layers"] if row["id"] != "io"]
                for row in graph["layers"]:
                    for field in ("may_depend_on", "must_not_depend_on"):
                        row[field] = [layer for layer in row[field] if layer != "io"]
                block["architecture"]["arch"] = {"arch_id": arch["id"], "revision": arch["rev"], "hash": arch["hash"]}
                block.pop("confirmation")
                draft = self.root / "drawings" / f"{FIRST}.md"
                draft.parent.mkdir()
                draft.write_text(drawing_support.drawing_markdown(block), encoding="utf-8")
                draft_bytes = draft.read_bytes()
                digest = drawing_hash(block)
                relations_fixture.dry_run(self.root, block, "# Offline dry run\n")
                review_placeholder.write_placeholder(self.root, review_placeholder.make_placeholder(
                    "drawing", FIRST, 1, digest, reason="offline fake reviewer", target_milestone="M1",
                    created_by="supervisor", at=AT))
                self.assertFalse(drawing_registry.load_registry(self.root))
                self.assertFalse(any(event["type"] == "drawing.validated" for event in self.store.verified_events()))
            self.blocked(stage)
            authorized = self.grant(kind, owner)
            outcome = self.tick()
            self.assertEqual((outcome.get("stage"), outcome.get("grant_seq")), (target, authorized["seq"]), outcome)
            self.assertNotIn("blocker", outcome)
            self.assertEqual(next_model.select_stage(next_route.collect_facts(self.root)), target)
        self.assertEqual(self.ok("list")["active"]["drawing_id"], FIRST)
        self.assertEqual(arch_path.read_bytes(), unsigned)
        registered_arch = next(event["payload"] for event in self.store.verified_events() if event["type"] == "arch.registered")
        self.assertEqual(registered_arch["confirmation"]["capability_ref"], "operator@fixture:design confirmation")
        self.assertEqual(draft.read_bytes(), draft_bytes)
        validated, activated = self.store.verified_events()[-2:]
        self.assertEqual((validated["type"], activated["type"]), ("drawing.validated", "drawing.activated"))
        self.assertEqual(validated["actor"]["id"], "codist.drawing")
        self.assertEqual(drawing_registry.load_registry(self.root)[0]["drawing_hash"], digest)
        archived, findings = drawing_parse.parse_document_bytes((self.root / f"drawings/archive/{FIRST}.rev1.md").read_bytes())
        self.assertEqual(findings, [])
        self.assertEqual(archived["confirmation"]["capability_ref"], authorized["payload"]["authorization"])

    def test_timestamped_grant_confirms_stage(self):
        _, arch, _, _ = self.prepare_design()
        authorized = self.grant("arch", arch["id"], arch["rev"], source="2026-11-25T08:00:00+08:00")

        outcome = self.tick()

        self.assertEqual((outcome.get("stage"), outcome.get("grant_seq")), ("milestones", authorized["seq"]), outcome)
        self.assertNotIn("blocker", outcome)
        registered = next(event for event in self.store.verified_events() if event["type"] == "arch.registered")
        self.assertEqual(registered["payload"]["confirmation"]["capability_ref"],
                         "operator@2026-11-25T08:00:00+08:00:design confirmation")

    def test_other_grant_for_same_arch_does_not_confirm_stage(self):
        _, arch, _, _ = self.prepare_design()
        self.grant("arch", arch["id"], arch["rev"], purpose="ratchet", reason='{"kind":"ratchet_baseline"}')
        self.blocked("arch")

    def enqueue_before_first_activation(self):
        prd, arch, _, _ = self.prepare_design()
        self.grant("arch", arch["id"])
        self.assertEqual(self.tick()["stage"], "milestones")
        self.grant("milestone", "PLAN")
        self.assertEqual(self.tick()["stage"], "drawing")
        self.seed_drawing(FIRST, prd=prd, arch=arch, reqs=("REQ-01",))
        self.ok("add", FIRST)

    def test_pending_does_not_bypass_confirmation(self):
        self.enqueue_before_first_activation()
        before = self.queue.read_bytes()
        self.blocked("drawing")
        self.assertEqual(self.queue.read_bytes(), before)
        self.grant("drawing", FIRST)
        self.assertEqual(self.tick()["stage"], "dispatch")
        self.assertEqual(self.ok("list")["pending"], [])

    def test_add_then_drop_stops_in_standby(self):
        self.enqueue_before_first_activation()
        self.ok("drop", FIRST)
        before = self.store.verified_events()
        outcome = self.tick()
        self.assertEqual(outcome["action"], "standby")
        self.assertNotIn("stage", outcome)
        self.assertEqual(self.store.verified_events(), before)


class QueueExhausted(QueueFixture):
    def test_milestone_coverage_gates_stage_close(self):
        milestone = "M17"
        self.seed_drawing(FIRST, reqs=("REQ-001",), milestone=milestone)
        self.activate(FIRST)
        self.close(FIRST)
        plan_path = self.root / "docs" / "plan.milestones.json"
        plan_path.parent.mkdir()
        plan = {"schema": "codist/milestone-plan@1", "prd": PRD, "milestones": [{"id": milestone}],
                "requirement_milestone": {"REQ-001": milestone, "REQ-002": milestone}}
        plan_path.write_text(json.dumps(plan), encoding="utf-8")
        fixture_append(self.store, "milestones.confirmed", VALIDATOR, {"kind": "milestone", "id": milestone, "rev": 1},
                       {"prd_id": PRD["id"], "prd_rev": PRD["rev"], "milestone_count": 1, "requirement_count": 2,
                        "plan_digest": content_hash(plan)}, at=AT)
        wake = self.root / "run/supervisor/wake_packet.json"
        before = self.store.verified_events()
        outcome = self.tick()
        self.assertEqual(outcome["action"], "standby")
        self.assertNotIn("stage", outcome)
        self.assertFalse(wake.exists())
        self.assertEqual(self.store.verified_events(), before)
        self.seed_drawing(SECOND, reqs=("REQ-002",), milestone=milestone)
        self.ok("add", SECOND)
        self.tick()
        self.close(SECOND)
        before = self.store.verified_events()
        self.assertEqual(self.ok("list")["pending"], [])
        outcome = self.tick()
        self.assertEqual((outcome["action"], outcome["stage"]), ("close", "close"))
        self.assertEqual(self.root / outcome["wake_packet"], wake)
        packet = json.loads(wake.read_bytes())
        self.assertEqual((packet["stage"], packet["trigger"], packet["actions"]), ("close", "stage=close", ["close"]))
        self.assertEqual((packet["milestone"], packet["head_seq"]), (milestone, before[-1]["seq"]))
        self.assertEqual(packet["target"], {"kind": "milestone", "id": milestone})
        self.assertEqual(packet["argv"], ["{python}", "-m", "codist.closure", "confirm", "--milestone", milestone])
        self.assertEqual(packet["precheck_argv"], ["{python}", "-m", "codist.closure", "check", "--milestone", milestone])
        self.assertFalse(any(event["type"] == "milestone.closed" and event["payload"]["milestone_id"] == milestone
                             for event in before))
        self.assertEqual(packet["gaps"], [{"kind": "event", "object": milestone,
                                          "reason": "milestone.closed is absent; run the synchronous closure check first"}])
        self.assertNotIn("missing_projection", packet)
        self.assertNotIn("l4", packet)
        self.assertEqual(self.store.verified_events(), before)
        rows = [row["data"] for row in supervisor_loop.read_ops_logs(self.root)
                if row["event"] == "supervisor.queue.exhausted"]
        self.assertEqual([row["action"] for row in rows], ["standby", "close"])
        self.assertNotIn("stage", rows[0])
        self.assertEqual(rows[1]["stage"], "close")
        original = wake.read_bytes()
        wake.unlink()
        self.assertEqual(self.tick()["stage"], "close")
        self.assertEqual(wake.read_bytes(), original)
