"""AC-186/187: real route, authority, and lifecycle with an offline channel."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from codist import channel_adapter, config, deferred_resume, ledger_view, next as next_tool
from codist import bootstrap, next_model, prd_registry, supervisor_lease, worker, worker_notifier, worker_status
from codist.canonical import content_hash, prd_hash
from codist.codes import WORKER_CODES
from codist.drawing_arch_pin import arch_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_core import REGISTRATION_EVENTS
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

AT = "2026-01-01T00:00:00Z"
NOW = datetime.fromisoformat("2026-01-02T00:00:00Z")
TARGET = "DRW-0001/T01"
PRD_DOC = "prd/PRD-0001.md"
ARCH_DOC = "arch/ARCH-0001.md"
DRAWING_DOC = "drawings/DRW-0001.md"


class WorkerEntry(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = base / "project"
        self.root.mkdir()
        self.storage = self.root / "run-output"
        self.home = base / "isolated-home"
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in supervisor_lease.ENV_KEYS:
            os.environ.pop(key, None)
        self.put("isolated-home/agents.json", {"defaults": [{"channel": "fake", "provider": "offline",
                 "model": "fixture", "effort": "high", "timeout_s": 1, "priority": 1}],
                 "max_self_review_rounds": 4})
        self.ledger = Ledger(self.root)
        self.requests = []
        self.prd = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1,
                    "title": "Minimal PRD", "goal": "fixture goal", "confirmation": {"by": "operator"},
                    "requirements": [{"req_id": "REQ-01", "statement": "LINKED_REQUIREMENT", "acceptance": ["AC-01"]},
                                     {"req_id": "REQ-02", "statement": "OTHER_REQUIREMENT", "acceptance": ["AC-02"]}],
                    "acceptance": [{"ac_id": "AC-01", "criterion": "LINKED_ACCEPTANCE"},
                                   {"ac_id": "AC-02", "criterion": "OTHER_ACCEPTANCE"}]}
        self.prd_pin = {"id": "PRD-0001", "rev": 1, "hash": prd_hash(self.prd)}
        self.arch = {"schema": "codist/arch@4", "arch_id": "ARCH-0001", "revision": 1,
                     "title": "Minimal ARCH", "confirmation": {"by": "operator"},
                     "modules": [{"id": "thing", "component": "service", "layer": "cli"},
                                 {"id": "unrelated", "component": "other", "layer": "domain"}],
                     "layers": [{"id": "cli", "definition": "CLI_CONSTRAINT"}],
                     "components": [{"id": "service", "constraints": ["MODULE_CONSTRAINT"]},
                                    {"id": "other", "constraints": ["UNRELATED_CONSTRAINT"]}]}
        self.arch_pin = {"id": "ARCH-0001", "rev": 1, "hash": arch_hash(self.arch)}

    def put(self, relative, value):
        rel = Path(relative).as_posix()
        path = (self.home / rel.removeprefix("isolated-home/")) if rel.startswith("isolated-home/") else (self.root / relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")
        return path

    def document(self, relative, fence, block):
        return self.put(relative, f"Draft prose\n```{fence}\n{json.dumps(block)}\n```\n")

    def add(self, event, payload, object_kind, object_id, *, role="supervisor", rev=1):
        actor = {"role": role, "id": "offline"}
        obj = {"kind": object_kind, "id": object_id, "rev": rev}
        if event in REGISTRATION_EVENTS:
            return fixture_append(self.ledger, event, actor, obj, payload, at=AT)
        return self.ledger.append(event, actor, obj, payload, at=AT)

    def register_prd(self):
        self.document(PRD_DOC, "codist-prd", self.prd)
        revision = self.prd["revision"]
        prd_registry.artifact_path(self.root, self.prd).write_bytes(
            prd_registry.artifact_bytes(self.prd, prd_hash(self.prd), "d" * 64))
        self.add("prd.registered", {"prd_id": "PRD-0001", "revision": revision, "prd_hash": prd_hash(self.prd),
                 "digest": "d" * 64, "title": "Minimal PRD", "req_count": 2, "ac_count": 2,
                 "confirmed_by": "operator", "confirmed_at": AT}, "prd", "PRD-0001", role="validator", rev=revision)

    def register_arch(self):
        self.document(ARCH_DOC, "codist-arch", self.arch)
        revision = self.arch["revision"]
        self.add("arch.registered", {"arch_id": "ARCH-0001", "revision": revision, "arch_hash": arch_hash(self.arch),
                 "prd": self.prd_pin}, "arch", "ARCH-0001", role="validator", rev=revision)

    def confirm_plan(self):
        plan = {"prd": self.prd_pin, "arch": self.arch_pin, "milestones": [{"id": "M8"}],
                "requirement_milestone": {"REQ-01": "M8", "REQ-02": "M9"}}
        self.put("docs/plan.milestones.json", plan)
        self.add("milestones.confirmed", {"prd_id": "PRD-0001", "prd_rev": 1, "arch": self.arch_pin,
                 "plan_digest": content_hash(plan), "requirement_count": 2, "milestone_count": 1},
                 "milestone", "PLAN", role="validator")

    def register_drawing(self, kind="build", *, task_paths=(), retires=(), authority=(), modules=()):
        version = 1
        self.drawing = {"schema": "codist/drawing@7", "drawing_id": "DRW-0001", "revision": version,
                        "title": "ALL_DRAWING_SECRET", "prd": self.prd_pin, "milestone": "M8",
                        "confirmation": {"by": "supervisor", "at": AT},
                        "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": self.arch_pin["hash"]},
                                         "modules": [{"id": "thing", "path_prefix": "src/thing.py", "layer": "cli",
                                                      "responsibility": "IMPLEMENTATION_SCOPE"}, *modules]},
                        "tasks": [{"task_id": "T01", "title": "Target task", "kind": kind,
                                   "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                                   "declarations": {"created": [{"path": path} for path in ("src/thing.py", *task_paths)],
                                                    "authority_of": list(authority),
                                                    "retires": list(retires) or ([{"kind": "absent_file", "path": "old.py"}]
                                                                               if kind == "align" else [])}},
                                  {"task_id": "T02", "title": "OTHER_TASK_BODY", "kind": "build",
                                   "depends_on": ["T01"]},
                                  {"task_id": "T03", "title": "Dependency", "kind": "build",
                                   "depends_on": ["T01"], "traces": {"req_refs": ["REQ-02"], "ac_refs": ["AC-02"]},
                                   "declarations": {"authority_of": ["thing#main"]}}]}
        self.document(DRAWING_DOC, "codist-drawing", self.drawing)
        self.add("drawing.validated", {"drawing_id": "DRW-0001", "revision": version, "prd": self.prd_pin,
                 "drawing_hash": drawing_hash(self.drawing), "json_hash": "c" * 64, "milestone": "M8",
                 "task_ids": ["T01", "T02", "T03"]}, "drawing", "DRW-0001", role="validator")
        self.add("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": version}}, "drawing", "DRW-0001")
        self.add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0001"}, "task", TARGET)

    def code_fixture(self, kind="build", **drawing_options):
        self.register_prd()
        self.register_arch()
        self.confirm_plan()
        self.register_drawing(kind, **drawing_options)

    def run_worker(self, *args, action=None, terminal=None, expect=0, channel="fake"):
        out, err = io.StringIO(), io.StringIO()
        run_dir = self.storage / f"case-{len(list(self.storage.glob('case-*')))}"

        def fake(group, request):
            self.requests.append(request)
            self.assertEqual(group["channel"], channel)
            self.assertEqual(worker_status.read_status(run_dir).phase, worker_status.Phase.EXECUTION)
            if action:
                action()
            return terminal if terminal is not None else execute(group, request)

        execute = channel_adapter.execute
        with (patch.object(channel_adapter, "execute", side_effect=fake), redirect_stdout(out), redirect_stderr(err)):
            exit_code = worker.main(["run", "--root", str(self.root), "--run-dir", str(run_dir), *args], now=lambda: NOW)
        self.worker_stderr = err.getvalue()
        self.assertEqual(exit_code, expect, (out.getvalue(), err.getvalue()))
        if out.getvalue():
            result = json.loads(out.getvalue())
            envelope = json.loads((run_dir / "inbox" / (result["run_id"] + ".done.json")).read_bytes())
            self.assertEqual(envelope["terminal_state"], result["terminal_state"])
            self.assertEqual(worker_status.read_status(run_dir).phase, worker_status.Phase.FINALIZING)
            return run_dir, result, envelope
        return run_dir, err.getvalue(), None

    def prompt_data(self):
        return {key: json.loads(value) for line in self.requests[-1].prompt.splitlines()
                if (key := line.partition(": ")[0]) in ("Route", "L1", "L2", "Authority")
                for value in (line.partition(": ")[2],)}

    def inline_l1(self):
        return next(line.removeprefix(b"L1: ") for line in self.requests[-1].prompt.encode("utf-8").splitlines()
                    if line.startswith(b"L1: "))

    def route(self, role, artifact, stage, *, kind=None):
        facts = next_tool.collect_facts(self.root)
        expected = {"worker_type": role, "artifact_kind": artifact, "stage": stage,
                    "target": TARGET if role == "code" else None, "task_kind": kind}
        self.assertEqual({key: next_tool.recommendation(facts)[key] for key in expected}, expected)
        self.run_worker("--worker-type", role, "--artifact-kind", artifact, "--stage", stage)
        actual = self.prompt_data()
        self.assertEqual(actual["Route"], expected)
        return actual["Authority"]

    def test_routes_all_artifacts_and_align(self):
        self.put("reqdiscuss/demo/notes.md", "## Unresolved\nUNRESOLVED_SOURCE\n## Already decided\nOMIT_SOURCE\n"
                 "## Renamed\nCHANGED_SOURCE\n")
        self.put("reqdiscuss/demo/coverage.json", {"anchors": {"demo/notes#02": {"title": "Already decided",
                 "verdict": "out_of_scope", "reason": "not now"}, "demo/notes#03": {"title": "Old title",
                 "verdict": "out_of_scope", "reason": "not now"}}})
        with patch.object(config, "main", wraps=config.main) as config_cli:
            requirement = self.route("requirements", "prd", "prd")
        self.assertEqual(config_cli.call_args.args[0][0], "read")
        self.assertEqual([row["id"] for row in requirement["anchors"]], ["demo/notes#01", "demo/notes#03"])
        self.assertIn("UNRESOLVED_SOURCE", requirement["anchors"][0]["body"])
        self.assertEqual(requirement["coverage_gaps"][0]["code"], "E_SRC_NO_DISPOSITION")
        self.register_prd()
        self.document(ARCH_DOC, "codist-arch", self.arch)
        architecture = self.route("arch", "arch", "arch")
        self.assertEqual(architecture["prd_summary"]["goal"], "fixture goal")
        self.assertEqual(architecture["current_arch"]["arch_id"], "ARCH-0001")
        self.assertIn("prd", architecture["directories"])
        self.register_arch()
        milestones = self.route("management", "milestones", "milestones")
        self.assertEqual(milestones["arch_summary"]["title"], "Minimal ARCH")
        self.assertEqual(milestones["prd_summary"]["pin"]["hash"], self.prd_pin["hash"])
        self.confirm_plan()
        drawing = self.route("management", "drawing", "drawing")
        self.assertEqual([row["req_id"] for row in drawing["requirements"]], ["REQ-01"])
        self.assertEqual(drawing["skeleton"]["tasks"], [])
        self.assertEqual(drawing["module_table"], self.arch["modules"])
        self.register_drawing("align")
        code = self.route("code", "code", "dispatch", kind="align")
        self.assertEqual(code["current_task"]["declarations"]["retires"][0]["path"], "old.py")
        run_dir, error, _ = self.run_worker("--stage", "drawing", expect=2)
        self.assertIn("BLOCK_ROUTE_MISMATCH", error)
        self.assertIn(WORKER_CODES["BLOCK_ROUTE_MISMATCH"].fix, error)
        self.assertFalse(run_dir.exists())
        self.assertEqual(len(self.requests), 5)
        self.assertNotIn("dispatch.started", [row["type"] for row in self.ledger.verified_events()])

    def test_code_context_excludes_unrelated_tasks(self):
        self.code_fixture()
        independent_l1 = ledger_view.build_tier(self.root, 1, now=NOW)
        with patch.object(ledger_view, "build_tier", wraps=ledger_view.build_tier) as build:
            _, result, _ = self.run_worker()
        data = self.prompt_data()
        l1 = self.inline_l1()
        self.assertEqual(l1, independent_l1)
        self.assertEqual([(call.args, call.kwargs) for call in build.call_args_list],
                         [((self.root, 1), {"now": NOW}), ((self.root, 2), {"now": NOW})])
        self.assertEqual(result["l1_bytes"], len(l1))
        self.assertLessEqual(len(l1), 1024)
        self.assertEqual(data["L1"]["self_review"], {"limit": 4, "rounds": 0})
        self.assertNotIn("L2", data)
        self.assertNotIn("L2:", self.requests[-1].prompt)
        for marker in ("ALL_DRAWING_SECRET", "OTHER_TASK_BODY", "OTHER_REQUIREMENT", "UNRELATED_CONSTRAINT"):
            self.assertNotIn(marker, self.requests[-1].prompt)
        note = self.add("note.recorded", {"note_id": "live", "kind": "risk", "affects_current": True,
                       "text": "ACTIVE_NOTE"}, "note", "live", role="worker")
        self.run_worker()
        self.assertIn("ACTIVE_NOTE", json.dumps(self.prompt_data()["L2"]))
        self.add("note.closed", {"note_seq": note["seq"], "disposition": "resolved", "reason": "done"}, "note", "live")
        self.run_worker()
        self.assertNotIn("L2", self.prompt_data())
        print(f"L1={len(l1)} UTF-8 bytes; L2 absent/active/absent")

    def test_code_slice_includes_linked_requirements_and_module_constraints(self):
        self.code_fixture()
        self.run_worker()
        code = self.prompt_data()["Authority"]
        self.assertEqual(code["current_task"]["task_id"], "T01")
        self.assertEqual([row["statement"] for row in code["requirements"]], ["LINKED_REQUIREMENT"])
        self.assertEqual([row["criterion"] for row in code["acceptance"]], ["LINKED_ACCEPTANCE"])
        self.assertEqual([row["id"] for row in code["module_constraints"]["arch_modules"]], ["thing"])
        self.assertIn("CLI_CONSTRAINT", json.dumps(code["module_constraints"]["layers"]))
        self.assertIn("MODULE_CONSTRAINT", json.dumps(code["module_constraints"]["components"]))
        self.assertNotIn("OTHER_TASK_BODY", json.dumps(code))

    def test_legitimate_workspace_edits_without_allowlist(self):
        self.code_fixture()
        existing = self.put("outside-declarations/existing.py", "def original(): pass\n")

        def edit():
            existing.unlink()
            self.put("outside-declarations/split.py", "def replacement(): pass\n")
            self.put("tests/fixtures/added.txt", "fixture")
            self.put("drawings/DRW-9999.draft.md", "unsignable draft")
            path = self.root / DRAWING_DOC
            path.write_text(path.read_text(encoding="utf-8") + "Notes outside confirmation\n", encoding="utf-8")

        run_dir, result, _ = self.run_worker(action=edit)
        self.assertEqual(result["terminal_state"], "ready_to_accept")
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        self.assertFalse(existing.exists())
        self.assertTrue((self.root / "outside-declarations/split.py").exists())

    def test_denylist_breach_is_detected_and_audited(self):
        self.code_fixture()
        registry = self.put("nested/project/REGISTRY.json", {})
        ledger_file = self.put("ledger/replace-me.txt", "original")
        invalid_dir, error, _ = self.run_worker("--stage", "nonexistent-stage", expect=2)
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        self.assertFalse(invalid_dir.exists())
        self.assertEqual(self.requests, [])
        self.assertNotIn("dispatch.started", [row["type"] for row in self.ledger.verified_events()])

        def edit():
            self.put("ledger/added.txt", "new")
            ledger_file.write_text("mutated", encoding="utf-8")
            registry.unlink()
            self.put("other/REGISTRY.json", {})
            self.drawing["confirmation"]["by"] = "worker"
            self.document(DRAWING_DOC, "codist-drawing", self.drawing)

        run_dir, result, envelope = self.run_worker(action=edit, expect=2)
        self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        changes = {row["path"]: row["change"] for row in audit["changes"]}
        self.assertEqual(changes, {DRAWING_DOC: "modified", "ledger/added.txt": "added",
                         "ledger/replace-me.txt": "modified", "nested/project/REGISTRY.json": "deleted",
                         "other/REGISTRY.json": "added"})
        self.assertTrue(all(row["before"] != row["after"] for row in audit["changes"]))
        print(f"W-08 E_FIELD_OUT_OF_RANGE before dispatch; denylist changes={json.dumps(changes, sort_keys=True)}")

    def test_denylist_blocks_placeholder_and_dry_run_but_allows_review_report(self):
        self.code_fixture()
        run_dir, result, _ = self.run_worker(action=lambda: self.put("reviews/DRW-0001.report.md", "# review report\n"))
        self.assertEqual(result["terminal_state"], "ready_to_accept")
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        for rel in ("reviews/DRW-0001.rev1.placeholder.json", "dispatch/DRW-0001/dry-run.md"):
            with self.subTest(path=rel):
                run_dir, result, envelope = self.run_worker(action=lambda p=rel: self.put(p, "forged"), expect=2)
                self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
                audit = json.loads((run_dir / "denylist.json").read_bytes())
                self.assertEqual([(row["path"], row["change"]) for row in audit["changes"]], [(rel, "added")])
                (self.root / rel).unlink()

    def test_protected_tree_internal_directory_link_is_blocked(self):
        self.code_fixture()
        staging = self.root / "staging-target"
        staging.mkdir()
        (staging / "dry-run.md").write_text("forged", encoding="utf-8")
        (staging / "DRW-0001.rev1.placeholder.json").write_text("{}", encoding="utf-8")

        def make_link(link_path: Path) -> None:
            link_path.parent.mkdir(parents=True, exist_ok=True)
            if os.name == "nt":
                created = subprocess.run(["cmd", "/c", "mklink", "/J", str(link_path), str(staging)],
                                         capture_output=True, check=False)
                self.assertEqual(created.returncode, 0, created.stderr)
            else:
                link_path.symlink_to(staging, target_is_directory=True)

        def remove_link(link_path: Path) -> None:
            if os.name == "nt":
                link_path.rmdir()
            else:
                link_path.unlink()

        for rel in ("dispatch/DRW-0001", "reviews/linked"):
            link_path = self.root / rel
            with self.subTest(phase="during", rel=rel):
                run_dir, result, envelope = self.run_worker(action=lambda lp=link_path: make_link(lp), expect=2)
                self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
                audit = json.loads((run_dir / "denylist.json").read_bytes())
                self.assertEqual([issue["path"] for issue in audit["errors"]], [rel])
            with self.subTest(phase="before", rel=rel):
                run_dir, error, _ = self.run_worker(expect=2)
                self.assertIn("BLOCK_WORKER_DENYLIST", error)
                self.assertIn(rel, error)
                self.assertFalse(run_dir.exists())
            remove_link(link_path)

    def test_unverifiable_terminal_defers_without_final_check(self):
        self.code_fixture()
        state = channel_adapter.TERMINAL_STATE_UNVERIFIABLE
        before = list(self.ledger.verified_events())
        with (patch.object(worker, "_snapshot", wraps=worker._snapshot) as snapshot,
              patch.object(worker_notifier, "deliver", wraps=worker_notifier.deliver) as deliver):
            run_dir, result, envelope = self.run_worker(terminal=channel_adapter.ExecResult(False, state, state), expect=2)
        self.assertEqual((result["terminal_state"], result["reason"]), ("channel_deferred", state))
        self.assertEqual(envelope["suggested_action"], state)
        snapshot.assert_called_once()
        deliver.assert_called_once()
        self.assertFalse((run_dir / "denylist.json").exists())
        self.assertEqual(list(self.ledger.verified_events()), before)

    def dsh_fixture(self):
        self.code_fixture()
        settings = json.loads((self.home / "agents.json").read_bytes())
        settings["defaults"][0]["channel"] = "dsh"
        self.put("isolated-home/agents.json", settings)

    def test_dsh_bridge_prompt_cleanup_failure_defers_without_audit(self):
        self.dsh_fixture()
        before = list(self.ledger.verified_events())
        prompts = []
        original_unlink = Path.unlink

        def runner(argv, *, prompt_file, **kwargs):
            prompts.append(prompt_file)
            return channel_adapter.ProcessResult(0, False)

        def unlink(path, *args, **kwargs):
            if path in prompts:
                raise PermissionError("fixture prompt cleanup failure")
            return original_unlink(path, *args, **kwargs)

        adapter = channel_adapter.ChannelAdapter(runner=runner)
        with (patch.object(channel_adapter, "_default", adapter),
              patch.object(channel_adapter, "_dsh_workspace", return_value="offline-test"),
              patch.object(Path, "unlink", unlink)):
            run_dir, result, envelope = self.run_worker(channel="dsh", expect=2)
        self.assertEqual(len(prompts), 1)
        self.assertIn("DSH prompt cleanup failed", self.worker_stderr)
        self.assertEqual((result["terminal_state"], result["reason"]), ("channel_deferred", "terminal_state_unverifiable"))
        self.assertIsNone(envelope["receipt_path"])
        self.assertFalse((run_dir / "denylist.json").exists())
        self.assertEqual(list(self.ledger.verified_events()), before)

    def test_dsh_bridge_raised_timeout_delivers_deferred_envelope(self):
        self.dsh_fixture()
        prompts = []

        def runner(argv, *, prompt_file, **kwargs):
            prompts.append(prompt_file)
            try:
                raise channel_adapter._ProcessNotStarted("earlier attempt did not start")
            except channel_adapter._ProcessNotStarted:
                raise subprocess.TimeoutExpired(argv, timeout=kwargs["timeout"])

        adapter = channel_adapter.ChannelAdapter(runner=runner)
        with (patch.object(channel_adapter, "_default", adapter),
              patch.object(channel_adapter, "_dsh_workspace", return_value="offline-test")):
            run_dir, result, envelope = self.run_worker(channel="dsh", expect=2)
        self.assertEqual(len(prompts), 1)
        self.assertFalse(prompts[0].exists())
        self.assertEqual((result["terminal_state"], result["reason"]), ("channel_deferred", "terminal_state_unverifiable"))
        self.assertIsNone(envelope["receipt_path"])
        self.assertFalse((run_dir / "denylist.json").exists())

    @unittest.skipUnless(os.name == "nt" or sys.platform == "linux", "adapter needs a supported process owner")
    def test_dsh_os_error_at_spawn_boundary_defers_without_audit(self):
        self.dsh_fixture()
        with (patch.object(channel_adapter, "_dsh_workspace", return_value="offline-test"),
              patch.object(subprocess, "Popen", side_effect=OSError("fixture parent-side spawn error")) as spawn):
            run_dir, result, envelope = self.run_worker(channel="dsh", expect=2)
        spawn.assert_called_once()
        self.assertEqual((result["terminal_state"], result["reason"]), ("channel_deferred", "terminal_state_unverifiable"))
        self.assertIsNone(envelope["receipt_path"])
        self.assertFalse((run_dir / "denylist.json").exists())

    def test_initialized_empty_ledger_dispatches_requirements(self):
        bootstrap.init_skeleton(self.root, "demo")
        self.assertEqual(list((self.root / "ledger").iterdir()), [])
        self.assertIsNone(next_tool.collect_facts(self.root)["prd"])
        self.route("requirements", "prd", "prd")
        self.assertEqual(self.inline_l1(), ledger_view.build_tier(self.root, 1, now=NOW))
        self.assertIsNone(self.prompt_data()["L1"]["current_task"])
        self.assertNotIn("L2", self.prompt_data())

    def test_drawing_rejects_stale_plan_pins(self):
        self.register_prd()
        self.register_arch()
        self.confirm_plan()
        self.arch.update(revision=2, title="new ARCH with same id")
        self.register_arch()
        run_dir, error, _ = self.run_worker(expect=2)
        self.assertIn("stale ARCH pin", error)
        self.assertFalse(run_dir.exists())
        self.prd.update(revision=2, title="new PRD with same id")
        self.register_prd()
        run_dir, error, _ = self.run_worker(expect=2)
        self.assertIn("stale PRD pin", error)
        self.assertFalse(run_dir.exists())
        self.assertEqual(self.requests, [])

    def test_drawing_rejects_plan_pin_hash_drift_for_same_revision(self):
        self.register_prd()
        self.register_arch()
        self.prd_pin = dict(self.prd_pin, hash="f" * 64)
        self.confirm_plan()
        run_dir, error, _ = self.run_worker(expect=2)
        self.assertIn("stale PRD pin", error)
        self.assertFalse(run_dir.exists())
        self.assertEqual(self.requests, [])

    def test_code_routes_to_second_ready_task_activated_by_supervisor(self):
        self.code_fixture()
        self.add("task.accepted", {"task_id": "T01", "drawing_id": "DRW-0001"}, "task", TARGET)
        pending = next_tool.recommendation(next_tool.collect_facts(self.root))
        self.assertIsNone(pending["target"])
        self.assertIn("激活候选 DRW-0001/T02", pending["action"])
        self.add("task.activated", {"task_id": "T03", "drawing_id": "DRW-0001"}, "task", "DRW-0001/T03")
        facts = next_tool.collect_facts(self.root)
        for document in (next_tool.recommendation(facts), next_model.preflight_document(facts)):
            self.assertEqual(document["target"], "DRW-0001/T03")
            self.assertIn("派工 DRW-0001/T03", document["action"])
            self.assertNotIn("DRW-0001/T02", document["action"])
        self.run_worker("--target", "DRW-0001/T03")
        self.assertEqual(self.prompt_data()["Authority"]["current_task"]["task_id"], "T03")

    def test_code_routes_to_active_drawing_not_later_validated_drawing(self):
        self.code_fixture()
        other = dict(self.drawing, drawing_id="DRW-0002", tasks=[dict(self.drawing["tasks"][0], title="OTHER_DRAWING")])
        self.document("drawings/DRW-0002.md", "codist-drawing", other)
        self.add("drawing.validated", {"drawing_id": "DRW-0002", "revision": 1, "prd": self.prd_pin,
                 "drawing_hash": drawing_hash(other), "json_hash": "e" * 64, "milestone": "M8",
                 "task_ids": ["T01"]}, "drawing", "DRW-0002", role="validator")
        facts = next_tool.collect_facts(self.root)
        self.assertEqual(facts["drawing"]["id"], "DRW-0002")
        for document in (next_tool.recommendation(facts), next_model.preflight_document(facts)):
            self.assertEqual(document["target"], TARGET)
            self.assertIn(f"派工 {TARGET}", document["action"])
            self.assertNotIn("DRW-0002", document["action"])
        self.run_worker("--target", TARGET)
        self.assertEqual(self.prompt_data()["Authority"]["current_task"]["title"], "Target task")

    def test_undecodable_registered_confirmation_is_audited(self):
        self.code_fixture()
        path = self.root / DRAWING_DOC
        run_dir, result, envelope = self.run_worker(action=lambda: path.write_bytes(b"\xff"), expect=2)
        self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        self.assertEqual([issue["path"] for issue in audit["errors"]], [DRAWING_DOC])

    def test_recursive_registered_confirmation_is_audited(self):
        self.code_fixture()
        depth = 10 * sys.getrecursionlimit()
        recursive = '{"confirmation":' + "[" * depth + "0" + "]" * depth + "}"
        with self.assertRaises(RecursionError):
            json.loads(recursive)
        path = self.root / DRAWING_DOC
        def edit():
            path.write_text("```codist-drawing\n" + recursive + "\n```\n", encoding="utf-8")
        run_dir, result, envelope = self.run_worker(action=edit, expect=2)
        self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        self.assertEqual([issue["path"] for issue in audit["errors"]], [DRAWING_DOC])

    def test_audit_destination_collision_preserves_protected_file(self):
        self.code_fixture()
        protected = self.put("ledger/protected.txt", "untouched")
        def edit():
            os.link(protected, self.storage / "case-0" / "denylist.json")
        run_dir, result, envelope = self.run_worker(action=edit, expect=2)
        self.assertEqual((result["terminal_state"], envelope["suggested_action"]), ("failed", "BLOCK_WORKER_DENYLIST"))
        self.assertEqual(protected.read_bytes(), b"untouched")
        self.assertNotEqual(envelope["receipt_path"], "denylist.json")
        audit = json.loads((run_dir / envelope["receipt_path"]).read_bytes())
        self.assertEqual([issue["path"] for issue in audit["errors"]], ["denylist.json"])

    def test_plan_audit_compares_canonical_content_not_formatting(self):
        self.code_fixture()
        relative = "docs/plan.milestones.json"
        plan = json.loads((self.root / relative).read_bytes())
        run_dir, result, _ = self.run_worker(action=lambda: self.put(relative, json.dumps(plan, indent=2)))
        self.assertEqual(result["terminal_state"], "ready_to_accept")
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        plan["requirement_milestone"]["REQ-01"] = "M9"
        run_dir, result, _ = self.run_worker(action=lambda: self.put(relative, plan), expect=2)
        self.assertEqual(result["terminal_state"], "failed")
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        self.assertEqual([(item["path"], item["change"]) for item in audit["changes"]], [(relative, "modified")])

    def test_protected_links_and_linked_ancestors_fail_before_dispatch(self):
        self.code_fixture()
        registry = self.put("nested/REGISTRY.json", {})
        for path, expected in ((registry, "nested/REGISTRY.json"), (self.root / "arch", ARCH_DOC)):
            with self.subTest(path=path), patch.object(worker, "_link", side_effect=lambda candidate: candidate == path):
                run_dir, error, _ = self.run_worker(expect=2)
                self.assertIn("BLOCK_WORKER_DENYLIST", error)
                self.assertIn(expected, error)
                self.assertFalse(run_dir.exists())
        self.assertEqual(self.requests, [])

    def test_audited_internal_alias_does_not_block_dispatch_or_hide_registry_change(self):
        self.code_fixture()
        registry = self.put("nested/REGISTRY.json", {})
        alias = self.root / "scratch-alias"
        if os.name == "nt":
            created = subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(registry.parent)],
                                     capture_output=True, check=False)
            self.assertEqual(created.returncode, 0, created.stderr)
            self.addCleanup(alias.rmdir)
        else:
            alias.symlink_to(registry.parent, target_is_directory=True)
            self.addCleanup(alias.unlink)
        self.assertEqual(self.run_worker()[1]["terminal_state"], "ready_to_accept")
        run_dir, result, _ = self.run_worker(
            action=lambda: (alias / registry.name).write_text('{"edited":true}', encoding="utf-8"), expect=2)
        self.assertEqual(result["terminal_state"], "failed")
        changes = json.loads((run_dir / "denylist.json").read_bytes())["changes"]
        self.assertEqual([(item["path"], item["change"]) for item in changes], [("nested/REGISTRY.json", "modified")])

    def test_confirmation_scope_ignores_unregistered_canonical_draft(self):
        self.code_fixture()
        archive = "prd/archive/PRD-0001.rev1.md"
        self.document(archive, "codist-prd", self.prd)
        draft = dict(self.prd, revision=2, confirmation={"by": "draft"})
        self.document(PRD_DOC, "codist-prd", draft)
        run_dir, result, _ = self.run_worker(
            action=lambda: self.document(PRD_DOC, "codist-prd", dict(draft, confirmation={"by": "edited draft"})))
        self.assertEqual(result["terminal_state"], "ready_to_accept")
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        run_dir, result, _ = self.run_worker(
            action=lambda: self.document(archive, "codist-prd", dict(self.prd, confirmation={"by": "worker"})), expect=2)
        self.assertEqual(result["terminal_state"], "failed")
        self.assertEqual([item["path"] for item in json.loads((run_dir / "denylist.json").read_bytes())["changes"]],
                         [archive])

    def test_code_module_scope_uses_retirement_path_and_explicit_authority(self):
        self.arch["modules"].extend({"id": name, "component": "service", "layer": "cli"}
                                    for name in ("legacy", "explicit"))
        self.arch_pin["hash"] = arch_hash(self.arch)
        self.code_fixture("align", modules=[{"id": "legacy", "path_prefix": "src/legacy", "layer": "cli"}],
                          retires=[{"kind": "absent_file", "path": "src/legacy/feature.py"}],
                          authority=["explicit#replace"])
        self.run_worker()
        modules = self.prompt_data()["Authority"]["module_constraints"]["arch_modules"]
        self.assertEqual({item["id"] for item in modules}, {"thing", "legacy", "explicit"})

    def test_code_module_scope_does_not_guess_by_basename(self):
        self.code_fixture(task_paths=["src/another_pkg/unrelated.py"],
                          modules=[{"id": "unrelated", "path_prefix": "src/original_pkg/unrelated.py", "layer": "domain"}])
        self.run_worker()
        modules = self.prompt_data()["Authority"]["module_constraints"]["arch_modules"]
        self.assertEqual([item["id"] for item in modules], ["thing"])

    def test_channel_project_elsewhere_is_explicitly_rejected(self):
        self.code_fixture()
        path = self.home / "agents.json"
        settings = json.loads(path.read_bytes())
        settings["defaults"][0]["project"] = "other-workspace"
        (self.root / "other-workspace").mkdir()
        self.put("isolated-home/agents.json", settings)
        run_dir, error, _ = self.run_worker(expect=2)
        self.assertIn("BLOCK_WORKER_CONTEXT", error)
        self.assertIn("channel project", error)
        self.assertFalse(run_dir.exists())
        self.assertEqual(self.requests, [])

    def test_deferred_projection_and_status_cli_use_real_consumers(self):
        self.code_fixture()
        self.add("task.skipped", {"task_id": "T02", "drawing_id": "DRW-0001", "kind": "deferred",
                                  "reason": "wait", "capability_ref": "offline", "resume_after": "T03"},
                 "task", "DRW-0001/T02")
        self.add("task.accepted", {"task_id": "T03", "drawing_id": "DRW-0001"}, "task", "DRW-0001/T03")
        with patch.object(deferred_resume, "resume_hint", wraps=deferred_resume.resume_hint) as hint:
            run_dir, result, _ = self.run_worker()
        self.assertTrue(hint.called)
        views = self.prompt_data()
        self.assertEqual(views["L1"]["deferred"], views["L2"]["deferred"])
        self.assertEqual(views["L2"]["deferred"][0]["task_id"], "T02")
        for command, extras in (("status", []), ("watch", ["--once"])):
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(worker.main([command, "--run-dir", str(run_dir), *extras]), 0)
            self.assertEqual(json.loads(out.getvalue())["run_id"], result["run_id"])


if __name__ == "__main__":
    unittest.main()
