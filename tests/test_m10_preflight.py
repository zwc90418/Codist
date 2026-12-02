import errno
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zlib
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from codist import channel_adapter, doctor, process_tree, worker
from tests import test_worker_entry as entry


class ProtectedScan(unittest.TestCase):
    root = Path.cwd() / "preflight-fixture"

    def scan(self, *, walk_errors=(), probe_error=None):
        def walk(root, *, followlinks, onerror):
            yield root, ["ledger", "run"], []
            yield root / "ledger", [], ["HEAD.json"]
            yield root / "run", ["temp"], ["registry.json"]
            for error in walk_errors:
                onerror(error)

        def link(path):
            if probe_error and path == Path(probe_error.filename):
                raise probe_error
            return False

        with patch.object(worker.os, "walk", side_effect=walk), patch.object(worker, "_link", side_effect=link):
            return worker._protected(self.root, [])

    def test_runtime_os_errors_preserve_protected_paths(self):
        expected_paths, baseline_errors = self.scan()
        self.assertEqual(baseline_errors, {})
        self.assertIn(self.root / "run" / "registry.json", expected_paths)

        runtime = self.root / "run"
        walk_errors = (
            PermissionError(errno.EACCES, "denied", str(runtime / "sandbox")),
            FileNotFoundError(errno.ENOENT, "gone", str(runtime / "vanished")),
        )
        probe_error = OSError(errno.ELOOP, "link loop", str(runtime / "temp"))
        paths, errors = self.scan(walk_errors=walk_errors, probe_error=probe_error)
        self.assertEqual(errors, {})
        self.assertEqual(paths, expected_paths)

    def test_non_runtime_walk_errors_fail_closed(self):
        for relative in ("ledger/events", "dispatch/task/run/sandbox", "run-other/sandbox"):
            with self.subTest(path=relative):
                denied = self.root / relative
                error = PermissionError(errno.EACCES, "denied", str(denied))
                _, errors = self.scan(walk_errors=(error,))
                self.assertEqual(errors, {denied: str(error)})


class Preflight(unittest.TestCase):
    ids = ("interpreter", "temp", "git-worktree", "review-model", "wake-packet",
           "drawing-pin", "future-event", "write-set-margin")
    arch_path = "src/codist/thing.py"
    test_path = "tests/thing.py"

    def setUp(self):
        self.fixture = entry.WorkerEntry()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.fixture.code_fixture(task_paths=(self.arch_path, self.test_path))
        self.root, self.ledger = self.fixture.root, self.fixture.ledger
        self.project = ".codist/agents.json"
        self.config = {"review": [{"channel": "codex", "provider": "offline", "model": "fixture-review",
                                   "effort": "high", "timeout_s": 1, "priority": 1}]}
        self.fixture.put(self.project, self.config)
        self.fixture.put(".git/HEAD", "ref: refs/heads/main\n")
        self.fixture.put(".git/refs/heads/main", "a" * 40 + "\n")
        (self.root / ".git/objects").mkdir()
        self.enterContext(patch.dict(os.environ, dict.fromkeys(channel_adapter.TEMP_ENV, str(self.root.parent))))
        direct = channel_adapter._direct_executable
        self.enterContext(patch.object(channel_adapter, "_direct_executable", side_effect=(
            lambda token, cwd: sys.executable if token == "codex" else direct(token, cwd))))

    def failed_check(self, check_id):
        status, report = self.doctor_cli()
        self.assertEqual(status, 2, report)
        (failure,) = [check for check in report["checks"] if not check["ok"]]
        self.assertEqual((failure["id"], failure["code"]), (check_id, "E_FIELD_OUT_OF_RANGE"))
        self.assertTrue(failure["fix"])
        return failure

    @contextmanager
    def changed(self, relative, text):
        path = self.root / relative
        original = path.read_bytes() if path.exists() else None
        self.fixture.put(relative, text)
        try:
            yield
        finally:
            if original is None:
                path.unlink()
            else:
                path.write_bytes(original)

    def doctor_cli(self, mode="worker"):
        output = io.StringIO()
        with redirect_stdout(output), patch.object(doctor.clock, "utc_now", return_value=entry.NOW):
            status = doctor.main(["--root", str(self.root), "--preflight", mode, "--json"])
        return status, json.loads(output.getvalue())

    def worker_cli(self, *flags):
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            status = worker.main(["run", "--root", str(self.root), *flags], now=lambda: entry.NOW)
        return status, output.getvalue(), errors.getvalue()

    def test_preflight_reports_each_item(self):
        drifted = dict(self.fixture.drawing, revision=2)
        drawing = f"Draft prose\n\x60\x60\x60codist-drawing\n{json.dumps(drifted)}\n\x60\x60\x60\n"
        events = self.ledger.verified_events()
        boundary = entry.NOW + doctor.FUTURE_TOLERANCE
        future = dict(events[-1], seq=events[-1]["seq"] + 1, at=(boundary + timedelta(milliseconds=1)).isoformat())
        pending = (
            ("interpreter", patch.object(doctor.zoneinfo, "ZoneInfo", side_effect=doctor.zoneinfo.ZoneInfoNotFoundError), "Asia/Shanghai"),
            ("temp", patch.dict(os.environ, dict.fromkeys(channel_adapter.TEMP_ENV, str(self.root))), str(self.root)),
            ("git-worktree", self.changed(".git/rebase-merge", "fixture marker"), "rebase-merge"),
            ("review-model", patch.object(channel_adapter, "_direct_executable", return_value=None), "codex"),
            ("wake-packet", self.changed("run/supervisor/wake_packet.json", {}), "wake_packet.json"),
            ("drawing-pin", self.changed(entry.DRAWING_DOC, drawing), "revision=2"),
            ("future-event", patch.object(doctor.next_tool, "_events", return_value=[*events, future]), f"seq={future['seq']}"),
            ("write-set-margin", self.changed(self.arch_path, "pass\n" * 401), "remaining=-1"),
        )
        with patch.object(subprocess, "Popen", side_effect=AssertionError("preflight spawned")) as spawn:
            status, baseline = self.doctor_cli("supervisor")
            self.assertEqual(status, 0, baseline)
            self.assertEqual(baseline["mode"], "supervisor")
            self.assertEqual(baseline["line_limit"], {"value": 400, "source": "default"})
            self.assertTrue(doctor._future_check([dict(future, at=boundary.isoformat())], entry.NOW))
            for check_id, fixture, hint in pending:
                with self.subTest(check=check_id), fixture:
                    status, report = self.doctor_cli()
                    self.assertEqual(status, 2)
                    self.assertEqual(set(report), {"mode", "ok", "line_limit", "checks"})
                    self.assertEqual(report["mode"], "worker")
                    self.assertIs(report["ok"], False)
                    self.assertEqual(tuple(check["id"] for check in report["checks"]), self.ids)
                    for check in report["checks"]:
                        self.assertEqual(set(check), {"id", "code", "ok", "detail", "fix"})
                    failed = {check["id"]: check for check in report["checks"] if not check["ok"]}
                    self.assertEqual(set(failed), {check_id}, report)
                    self.assertEqual(failed[check_id]["code"], "E_FIELD_OUT_OF_RANGE")
                    self.assertIn(check_id, failed[check_id]["detail"])
                    self.assertIn(hint, failed[check_id]["detail"])
                    self.assertTrue(failed[check_id]["fix"])
        spawn.assert_not_called()

    def test_preflight_blocks_channel(self):
        with patch.dict(os.environ, dict.fromkeys(channel_adapter.TEMP_ENV, str(self.root))):
            self.assert_blocks_channel("temp")

    def test_merge_head_alone_blocks_without_spawn_or_ledger_events(self):
        with self.changed(".git/MERGE_HEAD", "fixture marker"):
            self.assertIn("MERGE_HEAD", self.failed_check("git-worktree")["detail"])
            self.assert_blocks_channel("git-worktree")

    def test_git_structure_and_detached_head_without_spawn(self):
        with (patch.object(subprocess, "Popen") as spawn, patch.object(subprocess, "run") as command):
            self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
            for length in (40, 64):
                with self.changed(".git/HEAD", "a" * length + "\n"):
                    self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
            malformed = (("ref: refs/heads/missing\n", "refs/heads/missing"), ("not a git head\n", "HEAD"),
                         ("a" * 40 + "\nnot a single commit\n", "HEAD"))
            for text, hint in malformed:
                with self.subTest(head=text), self.changed(".git/HEAD", text):
                    self.assertIn(hint, self.failed_check("git-worktree")["detail"])
            (self.root / ".git/refs/heads/main").unlink()
            (self.root / ".git/objects").rmdir()
            self.assertIn("git init", self.failed_check("git-worktree")["fix"])
        spawn.assert_not_called()
        command.assert_not_called()

    def test_git_loose_refs_resolve_commit_and_reject_malformed_values_and_cycles(self):
        def store(kind, body):
            raw = f"{kind} {len(body)}\0".encode() + body
            oid = hashlib.sha1(raw, usedforsecurity=False).hexdigest()
            path = self.root / ".git/objects" / oid[:2] / oid[2:]
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(zlib.compress(raw))
            return oid

        tree = store("tree", b"")
        identity = "Fixture <fixture@example.invalid> 0 +0000"
        commit = store("commit", f"tree {tree}\nauthor {identity}\ncommitter {identity}\n\nFixture\n".encode())
        main, alias = ".git/refs/heads/main", ".git/refs/heads/alias"
        self.fixture.put(main, commit + "\n")
        self.fixture.put(alias, "ref: refs/heads/main\n")
        with (patch.object(subprocess, "Popen") as spawn, patch.object(subprocess, "run") as command):
            self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
            with self.changed(".git/HEAD", "ref: refs/heads/alias\n"):
                self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
            self.fixture.put(".git/packed-refs", f"{commit} refs/heads/main\n")
            for invalid in ("", "\n", "z" * 40, "a" * 39, commit + "\nextra"):
                with self.subTest(ref=invalid), self.changed(main, invalid):
                    self.assertIn("refs/heads/main", self.failed_check("git-worktree")["detail"].replace("\\", "/"))
            with self.changed(main, "ref: refs/heads/alias\n"):
                self.assertIn("cyclic Git reference", self.failed_check("git-worktree")["detail"])
            with self.changed(main, "a" * 64 + "\n"):
                self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
        spawn.assert_not_called()
        command.assert_not_called()

    def test_gitfile_and_linked_worktree_use_common_objects_and_refs(self):
        (self.root / ".git").rename(self.root / "shared")
        self.fixture.put(".git", "gitdir: shared\n")
        self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
        self.fixture.put(".git", "gitdir: shared/worktrees/linked\nignored later line\n")
        self.fixture.put("shared/worktrees/linked/commondir", "../..\n")
        self.fixture.put("shared/worktrees/linked/HEAD", "ref: refs/heads/main\n")
        self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
        (self.root / "shared/refs/heads/main").unlink()
        self.fixture.put("shared/packed-refs", f"{'a' * 40} refs/heads/main\n")
        self.assertIn("inside-work-tree=true", doctor._git_check(self.root))
        (self.root / "shared/objects").rmdir()
        self.assertIn("objects", self.failed_check("git-worktree")["detail"])

    def assert_blocks_channel(self, check_id):
        before = self.ledger.verified_events()
        sentinel = AssertionError("dispatch proceeded after failed preflight")
        with (patch.object(worker, "_config", side_effect=sentinel) as config,
              patch.object(channel_adapter, "probe", side_effect=sentinel) as probe,
              patch.object(channel_adapter, "execute", side_effect=sentinel) as execute,
              patch.object(worker, "_execute", side_effect=sentinel) as runner,
              patch.object(subprocess, "Popen", side_effect=sentinel) as spawn,
              patch.object(subprocess, "run", side_effect=sentinel) as process):
            status, output, errors = self.worker_cli()
        self.assertEqual((status, output), (2, ""))
        self.assertIn(f"E_FIELD_OUT_OF_RANGE: {check_id}:", errors)
        for spy in (config, probe, execute, runner, spawn, process):
            spy.assert_not_called()
        self.assertEqual(self.ledger.verified_events(), before)

    def test_dispatch_injects_external_temp_and_effective_line_limit(self):
        self.fixture.put(self.arch_path, "pass\n" * 450)
        self.fixture.put("dispatch/M9/redispatch-list.json", [
            {"drawing_id": "DRW-0001", "task_id": "T01", "revision": 1},
            {"drawing_id": "DRW-0001", "task_id": "T02", "revision": 1},
        ])
        target = ("--dispatch-target", entry.TARGET)
        seen = []
        execute_fake, run_child = channel_adapter.execute, subprocess.run

        def execute(group, request):
            self.assertEqual(group["channel"], "fake")
            self.assertEqual({key: os.environ.get(key) for key in channel_adapter.TEMP_ENV}, parent)
            script = "import json, os; print(json.dumps({k: os.environ[k] for k in ('TEMP','TMP','TMPDIR')}))"
            output = run_child([sys.executable, "-c", script], check=True, capture_output=True, env=request.env)
            paths = {key: Path(value).resolve(strict=True) for key, value in json.loads(output.stdout).items()}
            seen.append((paths, request.prompt))
            return execute_fake(group, request)

        with (patch.object(channel_adapter, "execute", side_effect=execute) as adapter,
              patch.dict(os.environ, {"TMP": str(self.root)})):
            parent = {key: os.environ.get(key) for key in channel_adapter.TEMP_ENV}
            self.fixture.put("arch/ratchet.json", {})
            status, report = self.doctor_cli()
            self.assertEqual((status, report["line_limit"]), (2, {"value": 400, "source": "default"}))
            default_detail = f"{self.arch_path}: 450 lines, allowance=400 lines, remaining=-50, source=default (hard limit)"
            self.assertIn(default_detail, report["checks"][-1]["detail"])
            status, output, errors = self.worker_cli(*target)
            self.assertEqual((status, output), (2, ""))
            self.assertIn("E_FIELD_OUT_OF_RANGE: write-set-margin:", errors)
            self.assertIn(default_detail, errors)
            self.assertIn("preflight line_limit=400, source=default", errors)
            adapter.assert_not_called()

            self.fixture.put("arch/ratchet.json", {self.arch_path: {"lines": 500, "owner": "supervisor"}})
            status, report = self.doctor_cli()
            self.assertEqual((status, report["line_limit"]), (0, {"value": 500, "source": "ratchet"}), report)
            self.assertIn(f"{self.arch_path}: 450 lines, allowance=500 lines, remaining=50, source=ratchet (ratchet row)",
                          report["checks"][-1]["detail"])
            status, _, errors = self.worker_cli(*target, "--target", entry.TARGET)
            self.assertEqual(status, 2)
            self.assertIn("E_FIELD_OUT_OF_RANGE: --dispatch-target and --target are mutually exclusive", errors)
            status, _, errors = self.worker_cli("--dispatch-target", "DRW-0001/T02")
            self.assertEqual(status, 2)
            self.assertIn("must match the supervisor's current task", errors)
            adapter.assert_not_called()

            with patch.object(worker.next_tool, "recommendation", side_effect=AssertionError("implicit routing used")):
                status, output, errors = self.worker_cli(*target)
            self.assertEqual(status, 0, (output, errors))
            self.assertEqual({key: os.environ.get(key) for key in channel_adapter.TEMP_ENV}, parent)
        (paths, prompt), = seen
        self.assertIn(f'"target":"{entry.TARGET}"', prompt)
        self.assertEqual(len(set(paths.values())), 1)
        for path in paths.values():
            self.assertFalse(path.is_relative_to(Path.cwd().resolve()))
            self.assertFalse(path.is_relative_to(self.root))
            self.assertFalse(path.exists(), "round temp directory was not cleaned up")

    def test_ratchet_uses_larger_allowance_and_accepts_exact_limit(self):
        self.fixture.put(self.arch_path, "pass\n" * 500)
        for baseline, approval in ((450, 500), (500, 450)):
            with self.subTest(baseline=baseline, approval=approval):
                self.fixture.put("arch/ratchet.json", {self.arch_path: {"lines": baseline, "owner": "supervisor",
                    "approval": {"lines": approval, "by": "supervisor", "at": entry.NOW.isoformat(), "capability_ref": "fixture"},
                }})
                status, report = self.doctor_cli()
                self.assertEqual((status, report["line_limit"]), (0, {"value": 500, "source": "ratchet"}), report)
                self.assertIn("remaining=0", report["checks"][-1]["detail"])

    def test_ratchet_rejects_partial_approval(self):
        self.fixture.put(self.arch_path, "pass\n" * 450)
        self.fixture.put("arch/ratchet.json", {self.arch_path: {
            "lines": 500, "owner": "supervisor", "approval": {"lines": 600},
        }})
        self.assertIn("capability_ref", self.failed_check("write-set-margin")["detail"])

    def test_write_set_margin_reports_test_lines_but_only_gates_arch_paths(self):
        self.fixture.put(self.test_path, "pass\n" * 500)
        test_detail = f"{self.test_path}: 不受 arch 棘轮治理：实测 500 行，未参与判定"
        with self.changed(self.arch_path, "pass\n" * 401):
            detail = self.failed_check("write-set-margin")["detail"]
            self.assertIn(f"{self.arch_path}: 401 lines, allowance=400 lines, remaining=-1", detail)
            self.assertIn(test_detail, detail)
            self.assertNotIn("remaining=-100", detail)
        with self.changed(self.arch_path, "pass\n" * 400):
            status, report = self.doctor_cli()
            self.assertEqual((status, report["ok"], report["line_limit"]), (0, True, {"value": 400, "source": "default"}), report)
            self.assertIn(f"{self.arch_path}: 400 lines, allowance=400 lines, remaining=0", report["checks"][-1]["detail"])
            self.assertIn(test_detail, report["checks"][-1]["detail"])

    def test_write_set_margin_gates_readable_source_omitted_from_enumeration(self):
        self.fixture.put(self.test_path, "pass\n" * 500)
        test_detail = f"{self.test_path}: 不受 arch 棘轮治理：实测 500 行，未参与判定"
        with patch.object(doctor.ratchet_inputs, "source_paths", return_value=[]):
            with self.changed(self.arch_path, "pass\n" * 401):
                detail = self.failed_check("write-set-margin")["detail"]
                self.assertIn(f"{self.arch_path}: 401 lines, allowance=400 lines, remaining=-1", detail)
                self.assertIn(test_detail, detail)
            with self.changed(self.arch_path, "pass\n" * 400):
                status, report = self.doctor_cli()
                self.assertEqual((status, report["ok"]), (0, True), report)
                self.assertIn(test_detail, report["checks"][-1]["detail"])

    def test_write_set_margin_rejects_unreadable_source(self):
        target = self.fixture.put(self.arch_path, "pass\n")
        read_text = doctor.ratchet_inputs.read_text

        def read(path):
            if path == target:
                raise PermissionError(errno.EACCES, "fixture read denied", self.arch_path)
            return read_text(path)

        with (patch.object(doctor.ratchet_inputs, "source_paths", return_value=[]),
              patch.object(doctor.ratchet_inputs, "read_text", side_effect=read)):
            detail = self.failed_check("write-set-margin")["detail"]
        self.assertIn("fixture read denied", detail)
        self.assertNotIn(f"{self.arch_path}: 不受 arch 棘轮治理", detail)

    def test_doctor_preflight_rejects_invalid_temp(self):
        sentinel = AssertionError("preflight attempted to write to a workspace temp root")
        with (patch.dict(os.environ, dict.fromkeys(channel_adapter.TEMP_ENV, str(self.root))),
              patch.object(tempfile, "gettempdir", side_effect=sentinel) as auto,
              patch.object(tempfile, "NamedTemporaryFile", side_effect=sentinel) as write,
              patch.object(worker, "main", side_effect=AssertionError("worker launched")) as launch):
            status, report = self.doctor_cli()
        self.assertEqual(status, 2)
        failure = report["checks"][1]
        self.assertEqual((failure["id"], failure["code"], failure["ok"]), ("temp", "E_FIELD_OUT_OF_RANGE", False))
        self.assertIn("outside the repository", failure["fix"])
        auto.assert_not_called()
        write.assert_not_called()
        launch.assert_not_called()

    def test_git_linked_worktree_and_no_git_policy(self):
        (self.root / ".git").rename(self.root / "git-common")
        self.assertIn("not applicable", self.doctor_cli()[1]["checks"][2]["detail"])
        config = self.config | {"defaults": self.config["review"]}
        with self.changed(self.project, config):
            self.assertIn("codex worker", self.failed_check("git-worktree")["detail"])
            self.fixture.put(".git", "gitdir: git-common/worktrees/fixture\n")
            self.fixture.put("git-common/worktrees/fixture/HEAD", "ref: refs/heads/main\n")
            self.fixture.put("git-common/worktrees/fixture/commondir", "../..\n")
            self.fixture.put("git-common/CHERRY_PICK_HEAD", "different worktree")
            self.assertEqual(self.doctor_cli()[0], 0)
            self.fixture.put("git-common/worktrees/fixture/CHERRY_PICK_HEAD", "fixture marker")
            self.assertIn("CHERRY_PICK_HEAD", self.failed_check("git-worktree")["detail"])

    def test_review_uses_fake_or_actual_argv_without_live_probe(self):
        sentinel = AssertionError("preflight invoked a live probe")
        with patch.object(channel_adapter.ChannelAdapter, "_live", side_effect=sentinel) as live:
            for channel, args in (("fake", {}), ("custom-cli", {"argv": [sys.executable]})):
                with self.subTest(channel=channel), self.changed(self.project, {"review": [self.config["review"][0] | {"channel": channel} | args]}):
                    status, report = self.doctor_cli()
                    self.assertEqual(status, 0, report)
                    self.assertIn(f"found {channel}", report["checks"][3]["detail"])
            with self.changed(self.project, {"review": [self.config["review"][0] | {
                    "channel": "custom-cli", "argv": [str(self.root / "missing.exe")]}]}):
                self.assertIn("custom-cli", self.failed_check("review-model")["detail"])
        live.assert_not_called()

    def test_registered_drawing_requires_active_pin_even_when_body_matches(self):
        events = [row for row in self.ledger.verified_events() if row["type"] != "drawing.activated"]
        with patch.object(doctor.next_tool, "_events", return_value=events):
            self.assertIn("missing valid drawing.activated", self.failed_check("drawing-pin")["detail"])
            with self.changed(entry.DRAWING_DOC, "drifted body"):
                failure = self.failed_check("drawing-pin")
                self.assertIn(entry.DRAWING_DOC, failure["detail"])
                self.assertIn("机器块不可解析", failure["detail"])
        with patch.object(doctor.next_tool, "_events", return_value=[]):
            status, report = self.doctor_cli()
            self.assertEqual(status, 0, report)
            self.assertIn("no registered drawings", report["checks"][5]["detail"])

    def test_newest_registration_requires_body_and_pin_to_match(self):
        block = dict(self.fixture.drawing, revision=2)
        drawing_id = block["drawing_id"]
        events = self.ledger.verified_events()
        registered = next(row["payload"] for row in events if row["type"] == "drawing.validated")
        self.fixture.add("drawing.validated", dict(registered, revision=2, drawing_hash=entry.drawing_hash(block)),
                         "drawing", drawing_id, rev=2, role="validator")
        drift = self.failed_check("drawing-pin")
        self.assertIn("rev2", drift["detail"])
        self.assertIn("Copy-Item -LiteralPath 'drawings/archive/DRW-0001.rev2.md' -Destination 'drawings/DRW-0001.md'", drift["fix"])
        self.fixture.document(entry.DRAWING_DOC, "codist-drawing", block)
        stale = self.failed_check("drawing-pin")
        self.assertIn("active rev1", stale["detail"])
        self.assertIn("registered rev2", stale["detail"])
        self.assertIn("drawing.activated for DRW-0001 rev2", stale["fix"])
        self.fixture.add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 2}}, "drawing", drawing_id, rev=2)
        verified = self.ledger.verified_events()
        rev_one = next(row for row in verified if row["type"] == "drawing.validated")
        for stream in (verified, [*verified, dict(rev_one, seq=verified[-1]["seq"] + 1)]):
            with patch.object(doctor.next_tool, "_events", return_value=stream):
                status, report = self.doctor_cli()
                self.assertEqual(status, 0, report)
                self.assertIn("body matches drawing.activated rev=2", report["checks"][5]["detail"])

    def test_only_closed_drawing_registrations_are_not_applicable(self):
        self.fixture.add("drawing.closed", {"drawing_id": "DRW-0001", "revision": 1, "scope": [], "handover": [],
                         "drawing_hash": entry.drawing_hash(self.fixture.drawing), "reason": "closed", "capability_ref": "offline"},
                         "drawing", "DRW-0001", role="validator")
        with self.changed(entry.DRAWING_DOC, "archived history need not have a readable canonical body"):
            status, report = self.doctor_cli()
            self.assertEqual(status, 0, report)
            self.assertIn("only closed drawings", report["checks"][5]["detail"])

    def test_dispatch_rejects_linked_redispatch_list(self):
        external = self.root.parent / "external-dispatch"
        external.mkdir()
        manifest = external / "redispatch-list.json"
        manifest.write_text(json.dumps([{"drawing_id": "DRW-0001", "task_id": "T01", "revision": 1}]), encoding="utf-8")
        link = self.root / "dispatch/M9/redispatch-list.json"
        link.parent.parent.mkdir()
        if os.name == "nt":
            created = subprocess.run(["cmd", "/c", "mklink", "/J", str(link.parent), str(external)], capture_output=True)
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertTrue(link.parent.is_junction())
        else:
            link.parent.mkdir()
            try:
                link.symlink_to(manifest)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"test host cannot create a symbolic link: {exc}")
        with patch.object(channel_adapter, "probe", side_effect=AssertionError("linked list reached channel")) as probe:
            status, output, errors = self.worker_cli("--dispatch-target", entry.TARGET)
        self.assertEqual((status, output), (2, ""))
        self.assertIn("must not be links", errors)
        probe.assert_not_called()

    def test_live_probe_and_execution_pass_independent_env_to_spawn(self):
        script = ("import json, os; from pathlib import Path; "
                  "env = dict((k, os.environ[k]) for k in ('TEMP','TMP','TMPDIR')); "
                  "assert len(set(env.values())) == 1 and not Path(env['TMP']).is_relative_to(Path.cwd()); "
                  "print(json.dumps(env))")
        group = self.config["review"][0] | {"channel": "custom-cli", "argv": [sys.executable, "-c", script], "timeout_s": 10}
        self.fixture.put(self.project, {"defaults": [group]})
        adapter = channel_adapter.ChannelAdapter(live_probe=True)
        seen = []
        popen = subprocess.Popen

        def spawn(*args, **kwargs):
            self.assertEqual(os.environ["TMP"], str(self.root))
            paths = {Path(kwargs["env"][key]).resolve(strict=True) for key in channel_adapter.TEMP_ENV}
            self.assertEqual(len(paths), 1)
            (path,) = paths
            self.assertFalse(path.is_relative_to(self.root))
            seen.append(path)
            return popen(*args, **kwargs)

        with (patch.dict(os.environ, {"TMP": str(self.root)}),
              patch.object(channel_adapter, "_default", adapter),
              patch.object(channel_adapter, "probe", adapter.probe),
              patch.object(channel_adapter, "record_probe") as record,
              patch.object(subprocess, "Popen", side_effect=spawn)):
            status, output, errors = self.worker_cli()
            self.assertEqual((status, os.environ["TMP"]), (0, str(self.root)), (output, errors))
        record.assert_called_once()
        self.assertEqual(record.call_args.kwargs["verdict"], "ok")
        probe_path, worker_path = seen
        self.assertTrue(probe_path.name.startswith("codist-probe-"))
        self.assertTrue(worker_path.name.startswith("codist-dispatch-"))
        self.assertFalse(probe_path.exists() or worker_path.exists())
        (stdout,) = Path(json.loads(output)["run_dir"]).glob("channel-*/stdout.log")
        self.assertEqual(set(json.loads(stdout.read_bytes()).values()), {str(worker_path)})

    def test_linux_owner_spawn_passes_explicit_env_and_omits_default(self):
        def spawn(argv, **kwargs):
            self.assertEqual(argv[3], process_tree._LINUX_OWNER)
            os.write(int(argv[4]), b"0 0")
            return SimpleNamespace(wait=lambda: 0)

        env = dict.fromkeys(channel_adapter.TEMP_ENV, str(self.root.parent))
        args = ((sys.executable,), self.root, None, None, None, 1)
        with patch.object(subprocess, "Popen", side_effect=spawn) as owner:
            self.assertEqual(process_tree._linux_process(*args, env=env), (0, False))
            self.assertIs(owner.call_args.kwargs["env"], env)
            self.assertEqual(process_tree._linux_process(*args), (0, False))
            self.assertNotIn("env", owner.call_args.kwargs)

    def test_live_probe_passes_round_env_even_when_parent_temp_is_external(self):
        script = "import os; assert os.environ['CODIST_TEST_INHERITED'] == 'kept'"
        group = self.config["review"][0] | {"channel": "custom-cli", "project": str(self.root),
                                            "argv": [sys.executable, "-c", script]}
        adapter = channel_adapter.ChannelAdapter(live_probe=True)
        with (patch.dict(os.environ, {"CODIST_TEST_INHERITED": "kept"}), patch.object(channel_adapter, "record_probe"),
              patch.object(subprocess, "Popen", wraps=subprocess.Popen) as spawn):
            self.assertEqual(adapter.probe(group).actual_index, 0)
        spawn.assert_called_once()
        env = spawn.call_args.kwargs.get("env")
        self.assertIsNotNone(env)
        paths = {Path(env[key]) for key in channel_adapter.TEMP_ENV}
        (path,) = paths
        self.assertEqual(path.parent, self.root.parent)
        self.assertTrue(path.name.startswith("codist-probe-"))
        self.assertFalse(path.exists())

    def test_live_probe_rejects_legacy_runner_but_plain_execution_still_works(self):
        calls = []

        def legacy(argv, *, cwd, prompt_file, stdout, stderr, timeout):
            calls.append(argv)
            return channel_adapter.ProcessResult(0)

        group = self.config["review"][0] | {"channel": "custom-cli", "project": str(self.root), "argv": [sys.executable]}
        adapter = channel_adapter.ChannelAdapter(runner=legacy, live_probe=True)
        with (patch.object(channel_adapter, "round_temp_env") as probe_temp,
              patch.object(tempfile, "mkdtemp") as spool, patch.object(subprocess, "Popen") as spawn):
            probe = adapter.probe(group)
            self.assertIsNone(probe.actual_index)
            (attempt,) = probe.attempts
            self.assertEqual((attempt.ok, attempt.reason), (False, "runner_env_unsupported"))
            explicit = channel_adapter.ExecRequest("env-test", "test", self.root, env={})
            rejected = adapter.execute(group, explicit)
            self.assertEqual((rejected.ok, rejected.terminal, rejected.error), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(calls, [])
        for spy in (probe_temp, spool, spawn):
            spy.assert_not_called()
        plain = channel_adapter.ExecRequest("no-env-test", "test", self.root)
        self.assertTrue(adapter.execute(group, plain).ok)
        self.assertEqual(calls, [(sys.executable,)])

    def test_runner_and_spawn_receive_validated_private_env_snapshot(self):
        class MutableEnv(dict):
            pass

        original = MutableEnv(os.environ, CODIST_SNAPSHOT="checked")
        group = self.config["review"][0] | {"channel": "custom-cli", "project": str(self.root),
                                            "argv": [sys.executable, "-c", "import os; print(os.environ['CODIST_SNAPSHOT'])"]}
        context = channel_adapter._execution_context
        received = []

        def mutate_after_validation(*args, **kwargs):
            original["CODIST_SNAPSHOT"] = "late\0mutation"
            return context(*args, **kwargs)

        def runner(argv, *, env, **kwargs):
            self.assertIs(type(env), dict)
            self.assertIsNot(env, original)
            self.assertEqual(env["CODIST_SNAPSHOT"], "checked")
            received.append(env)
            return channel_adapter._default_runner(argv, env=env, **kwargs)

        request = channel_adapter.ExecRequest("snapshot-test", "test", self.root, env=original)
        with (patch.object(channel_adapter, "_execution_context", side_effect=mutate_after_validation),
              patch.object(subprocess, "Popen", wraps=subprocess.Popen) as spawn):
            result = channel_adapter.ChannelAdapter(runner=runner).execute(group, request)
        self.assertTrue(result.ok, result)
        self.assertEqual(original["CODIST_SNAPSHOT"], "late\0mutation")
        spawn.assert_called_once()
        self.assertIs(spawn.call_args.kwargs["env"], received[0])
        self.assertEqual(result.stdout.read_text(encoding="utf-8").strip(), "checked")

    def test_invalid_env_rejected_before_fake_or_io(self):
        group = self.config["review"][0] | {"channel": "fake", "project": str(self.root)}
        with (patch.object(channel_adapter, "_execution_context", wraps=channel_adapter._execution_context) as context,
              patch.object(subprocess, "Popen") as spawn):
            for env in ([("KEY", "value")], {1: "value"}, {"KEY": 1}, {"": "value"}, {"K\0EY": "value"}, {"KEY": "value\0"}):
                with self.subTest(env=env):
                    request = channel_adapter.ExecRequest("env-test", "test", self.root, env=env)
                    result = channel_adapter.ChannelAdapter().execute(group, request)
                    self.assertEqual((result.ok, result.terminal, result.error), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
        context.assert_not_called()
        spawn.assert_not_called()

    def test_request_repr_and_rejection_do_not_render_env(self):
        sentinel = "not-a-real-credential"
        request = channel_adapter.ExecRequest("env-test", "test", self.root, env={"KEY": sentinel + "\0"})
        result = channel_adapter.ChannelAdapter().execute({"channel": "fake", "project": str(self.root)}, request)
        self.assertNotIn(sentinel, repr(request))
        self.assertNotIn(sentinel, repr(result))
        self.assertEqual(result.error, "E_FIELD_OUT_OF_RANGE")

    def test_review_model_failure_lists_candidate_channels(self):
        groups = [
            self.config["review"][0],
            self.config["review"][0] | {"channel": "custom-cli", "priority": 2, "argv": [str(self.root / "missing.exe")]},
        ]
        with (
            self.changed(self.project, {"review": groups}),
            patch.object(channel_adapter, "_direct_executable", return_value=None),
        ):
            failure = self.failed_check("review-model")
        self.assertIn("candidates=codex, custom-cli", failure["detail"])
        self.assertIn("codex", failure["detail"])
        self.assertTrue(failure["fix"])
