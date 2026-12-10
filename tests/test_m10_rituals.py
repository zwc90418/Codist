"""DRW-0057/T01 acceptance cases, using disposable project roots."""
from __future__ import annotations

import contextlib
import errno
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from codist import activation, channel_adapter, clock, drawing, drawing_rituals, ledger, ledger_core, ledger_store
from codist import plan_inputs, plan_render, process_tree, rebind, review_debt, supervisor, supervisor_budget, supervisor_loop
from codist.drawing_parse import parse_document_bytes
from scripts import ledger_task_event
from tests import change_support as fixture
from tests.registration_support import fixture_append


class Rituals(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.store = ledger_store.Ledger(self.root)

    def invoke(self, main, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main([*args, "--root", str(self.root)])
        return result, stdout.getvalue(), stderr.getvalue()

    def snapshot(self):
        return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

    def candidate(self, *, signed=True):
        base = fixture.build_root(self.root)
        candidate = fixture.repair_candidate(base)
        if not signed:
            candidate.pop("confirmation")
        folder = self.root / "dispatch" / base["drawing_id"]
        path = fixture.write_block(self.root, candidate, "candidate.md").replace(folder / "candidate.md")
        fixture.write_dry_run(self.root, candidate)
        return base, candidate, path

    def test_foundation_review_debt_and_lifecycle_helper(self):
        early = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
        boundary = early + timedelta(minutes=2)
        actor = {"role": "supervisor", "id": "fixture"}
        args = ("--type", "task.activated", "--drawing-id", "DRW-0001", "--task-id", "T01")
        before = self.snapshot()
        code, preview, err = self.invoke(ledger_task_event.main, *args, "--at", early.isoformat())
        self.assertEqual(code, 0, err)
        self.assertIn("dry-run", preview)
        self.assertEqual(self.snapshot(), before)
        code, written, err = self.invoke(ledger_task_event.main, *args, "--at", early.isoformat(), "--write")
        self.assertEqual((code, written), (2, ""))
        self.assertIn("supervisor task selection", err)
        self.assertEqual(self.snapshot(), before)

        debt_path = review_debt.p2_path(self.root)
        debt_path.parent.mkdir()
        debt_path.write_text(json.dumps({"schema": review_debt.P2_SCHEMA, "items": [
            {"id": fid, "severity": "p2", "status": "open", "owner": "supervisor", "due": "2026-12-31",
             "artifact": "DRW-0001/T01:src/codist/ledger_store.py:1", "summary": "fixture"}
            for fid in ("F-01", "F-02")
        ]}), encoding="utf-8")

        def dispute(fid, **kwargs):
            return review_debt.argue(self.root, fid=fid, review_id="review-fixture", reason="fixture",
                                     evidence=("fixture.md",), ledger=self.store, match_review=True, **kwargs)

        legacy, _ = dispute("F-01", at=early.isoformat())
        self.assertEqual(legacy["at"], early.isoformat())
        self.store.append("drawing.activated", actor, {"kind": "drawing", "id": "DRW-0064"},
                          {"drawing": {"id": "DRW-0064", "rev": 3}}, at=boundary.isoformat())
        before = self.snapshot()
        code, _, error = self.invoke(ledger_task_event.main, *args, "--at", early.isoformat(), "--write")
        self.assertEqual(code, 2, error)
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        with self.assertRaisesRegex(ledger_core.LedgerError, "explicit event at"):
            dispute("F-02", at=early.isoformat())
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.invoke(ledger_task_event.main, *args)[0], 0)
        self.assertEqual(self.snapshot(), before)

        locked = []
        original = ledger_store.Ledger.locked
        @contextlib.contextmanager
        def track_lock(store):
            with original(store):
                locked.append(store)
                try:
                    yield
                finally:
                    locked.pop()

        def read():
            self.assertEqual(len(locked), 1)
            self.assertTrue(locked[0]._owns_lock())
            return early

        with patch.object(ledger_store.Ledger, "locked", track_lock), patch.object(clock, "utc_now", side_effect=read) as reader:
            code, json_event, err = self.invoke(ledger_task_event.main, *args, "--write")
            self.assertEqual((code, json_event), (2, ""))
            self.assertIn("supervisor task selection", err)
            self.assertEqual(self.snapshot(), before)
            reader.assert_not_called()
            event, row = dispute("F-02")
            self.assertEqual(datetime.fromisoformat(event["at"]), boundary)
            self.assertEqual(row["status"], "argued")
            self.assertEqual(dispute("F-02"), (event, row))
            reader.assert_called_once_with()
        self.assertFalse(review_debt._pending_path(self.root).exists())
        self.assertEqual(len([event for event in self.store.verified_events() if event["type"] == "finding.disputed"]), 2)

    def test_lifecycle_script_cannot_activate_an_unregistered_drawing(self):
        args = ("--type", "drawing.activated", "--drawing-id", "DRW-0064", "--revision", "987")
        stamp = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc)
        for activated in (False, True):
            if activated:
                self.store.append("drawing.activated", {"role": "supervisor", "id": "fixture"},
                                  {"kind": "drawing", "id": "DRW-0064"},
                                  {"drawing": {"id": "DRW-0064", "rev": 1}}, at=stamp.isoformat())
            before = self.snapshot()
            code, preview, error = self.invoke(ledger_task_event.main, *args)
            self.assertEqual(code, 0, error)
            self.assertIn('"rev": 987', preview)
            for options in ((), ("--at", stamp.isoformat())):
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as refusal:
                    ledger_task_event.main([*args, *options, "--write", "--root", str(self.root)])
                self.assertEqual(refusal.exception.code, 2)
                self.assertIn("codist.dispatch activate", err.getvalue())
                self.assertEqual(self.snapshot(), before)

    def test_lifecycle_script_cannot_accept_without_review_and_receipt(self):
        task = {"kind": "task", "id": "DRW-0001/T01", "rev": 1}
        actor = {"role": "supervisor", "id": "fixture"}
        stamp = datetime(2026, 12, 5, 10, 0, tzinfo=timezone.utc).isoformat()
        self.store.append("task.activated", actor, task, {"drawing_id": "DRW-0001", "task_id": "T01"}, at=stamp)
        args = ("--type", "task.accepted", "--drawing-id", "DRW-0001", "--task-id", "T01")
        for activated in (False, True):
            if activated:
                self.store.append("drawing.activated", actor, {"kind": "drawing", "id": "DRW-0064"},
                                  {"drawing": {"id": "DRW-0064", "rev": 1}}, at=stamp)
            before = self.snapshot()
            code, preview, err = self.invoke(ledger_task_event.main, *args)
            self.assertEqual(code, 0, err)
            self.assertIn('"type": "task.accepted"', preview)
            for review_options in ((), ("--review-id", "review-forged", "--commit", "fake")):
                with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as refusal:
                    ledger_task_event.main([*args, *review_options, "--write", "--root", str(self.root)])
                self.assertEqual(refusal.exception.code, 2)
                self.assertIn("accept_code", err.getvalue())
                self.assertEqual(self.snapshot(), before)

    def test_amend_apply(self):
        base, candidate, path = self.candidate()
        owner = base["drawing_id"]
        stamp = clock.utc_now()
        actor = {"role": "supervisor", "id": "codist.supervisor"}
        base_task = {"kind": "task", "id": f"{owner}/T01", "rev": 1}
        drawing_object = {"kind": "drawing", "id": owner}
        self.store.append("drawing.activated", actor, drawing_object, {"drawing": {"id": owner, "rev": 1}})
        self.store.append("task.activated", actor, base_task, {"task_id": "T01", "drawing_id": owner})
        arguments = ("amend", str(path), "--of", "1", "--reason", "repair", "--apply", "--task-id", "T01")
        before = self.snapshot()
        result, stdout, stderr = self.invoke(drawing.main, *arguments)
        self.assertEqual(result, 2, stderr)
        self.assertIn("E_FIELD_MISSING", stdout)
        self.assertEqual(self.snapshot(), before)
        auth = "operator@2026-11-19T09:00+08:00:repair-fixture"
        self.store.record_grant({"object": {"kind": "drawing", "id": owner, "revision": 1},
                                 "reason": "repair_amend: fixture", "authorization": auth,
                                 "expires_at": (stamp + timedelta(hours=1)).isoformat()},
                                actor={"role": "supervisor", "id": "fixture"})
        arguments += ("--capability-ref", auth)
        before = self.snapshot()
        lock_states, active_locks = [], []
        real_locked = ledger_store.Ledger.locked

        @contextlib.contextmanager
        def track_lock(store):
            with real_locked(store):
                active_locks.append(store.lock_path)
                try:
                    yield
                finally:
                    active_locks.pop()

        def grant_matches(*args, **kwargs):
            locked = self.store.lock_path in active_locks
            lock_states.append(locked)
            return not locked

        with (patch.object(ledger_store.Ledger, "locked", track_lock),
              patch.object(drawing_rituals.supervisor_authority, "_repair_grant_matches", side_effect=grant_matches)):
            result, stdout, _ = self.invoke(drawing.main, *arguments)
        self.assertEqual(lock_states, [False, True])
        self.assertEqual(result, 2, stdout)
        self.assertIn("E_CAPABILITY", stdout)
        # R-02.2: Phase A pre-writes immutable rev2 snapshots outside lock; refusal leaves ledger/canonical/projections untouched.
        after = self.snapshot()
        prewritten = {Path("drawings") / f"{owner}.rev2.json", Path("drawings") / "archive" / f"{owner}.rev2.md"}
        self.assertEqual({k: v for k, v in after.items() if k not in prewritten}, before)
        self.assertEqual(after[Path("drawings") / "archive" / f"{owner}.rev2.md"], path.read_bytes())
        original = ledger_store.Ledger.append
        def interrupted(store, kind, *args, **kwargs):
            if kind == "drawing.activated":
                raise OSError("fixture interruption between activations")
            return original(store, kind, *args, **kwargs)
        with patch.object(ledger_store.Ledger, "append", interrupted):
            result, _, stderr = self.invoke(drawing.main, *arguments)
        self.assertNotEqual(result, 0, stderr)
        self.assertIn("fixture interruption", stderr)
        code, stdout, stderr = self.invoke(drawing.main, *arguments)
        self.assertEqual(code, 0, (stdout, stderr))
        self.assertEqual((self.root / "drawings" / f"{owner}.md").read_bytes(), path.read_bytes())
        self.assertEqual(drawing.load_registry(self.root)[-1]["drawing_hash"], drawing.drawing_hash(candidate))
        rows = [event for event in self.store.verified_events() if (
            event["type"] == "task.activated" and event["object"].get("rev") == 2 or
            event["type"] == "drawing.activated" and event["payload"]["drawing"]["rev"] == 2)]
        self.assertEqual([row["type"] for row in rows], ["task.activated", "drawing.activated"])
        self.assertTrue(all(stamp <= datetime.fromisoformat(row["at"]) <= clock.utc_now() for row in rows))
        before = self.snapshot()
        self.assertEqual(self.invoke(drawing.main, *arguments)[0], 0)
        self.assertEqual(self.snapshot(), before)

    def test_future_event_rejected(self):
        now = datetime(2026, 11, 19, tzinfo=timezone.utc)
        actor = {"id": "supervisor", "role": "supervisor"}
        for rev in (1, 2, 3):
            fixture_append(self.store,
                "drawing.validated", {"role": "validator", "id": "fixture"},
                {"kind": "drawing", "id": "DRW-9002", "rev": rev},
                {"drawing_id": "DRW-9002", "revision": rev, "drawing_hash": "a" * 64,
                 "json_hash": "b" * 64, "prd": {"id": "PRD-9002", "rev": 1, "hash": "c" * 64},
                 "task_ids": ["T01"]},
                at=now.isoformat(),
            )
        tolerance = ledger_store.FUTURE_AT_TOLERANCE
        self.assertEqual(tolerance, timedelta(seconds=5))
        within_at = (now + tolerance - timedelta(microseconds=1)).isoformat()
        boundary_at = (now + tolerance).isoformat()
        beyond_at = (now + tolerance + timedelta(microseconds=1)).isoformat()
        with patch.object(clock, "utc_now", side_effect=AssertionError("unexpected wall clock")):
            first = activation.activate(self.root, "DRW-9002", 1, actor=actor, at=within_at, ledger=self.store, now=lambda: now)
            second = activation.activate(self.root, "DRW-9002", 2, actor=actor, at=boundary_at, ledger=self.store, now=lambda: now)
            self.assertEqual((first["type"], first["at"]), ("drawing.activated", within_at))
            self.assertEqual((second["type"], second["at"]), ("drawing.activated", boundary_at))
            before = self.snapshot()
            before_segment = self.store.path.read_bytes()
            before_head = self.store.head_path.read_bytes()
            with self.assertRaises(activation.ActivationError) as error:
                activation.activate(self.root, "DRW-9002", 3, actor=actor, at=beyond_at, ledger=self.store, now=lambda: now)
            self.assertEqual(error.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertIn("future tolerance", error.exception.detail)
            self.assertEqual(self.store.path.read_bytes(), before_segment)
            self.assertEqual(self.store.head_path.read_bytes(), before_head)
            self.assertEqual(self.snapshot(), before)
        with patch.object(clock, "utc_now", return_value=now - timedelta(days=1)):
            self.assertEqual(self.store.verify(), 5)

    def test_rebind_three_classes(self):
        base, candidate, path = self.candidate(signed=False)
        old_hash = candidate["prd"]["hash"]
        task_hashes = {task["task_id"]: task["traces"]["prd"]["hash"] for task in candidate["tasks"]}
        candidate["prd"]["hash"] = "0" * 64
        for task in candidate["tasks"]:
            task["traces"]["prd"]["hash"] = "0" * 64
        fixture.write_block(self.root, candidate, "candidate.md").replace(path)
        args = ("--drawing", str(path), "--finding", "E_PRD_HASH_MISMATCH", "--finding", "E_PROGRESS_STALE",
                "--finding", "E_REVIEW_RECORD_STALE", "--finding", "E_CONFIRMATION_STALE", "--finding", "E_ARCH_STALE", "--finding", "E_UNKNOWN")
        prior = self.snapshot()
        code, stdout, stderr = self.invoke(rebind.main, "--dry-run", *args)
        self.assertEqual(code, 0, stderr)
        report = json.loads(stdout)
        self.assertEqual({row["code"] for row in report["mechanical"]}, {"E_PRD_HASH_MISMATCH", "E_PROGRESS_STALE"}, report)
        self.assertEqual({row["code"] for row in report["waiver_todo"]}, {"E_REVIEW_RECORD_STALE", "E_CONFIRMATION_STALE", "E_ARCH_STALE"})
        self.assertEqual([row["code"] for row in report["operator"]], ["E_UNKNOWN"])
        self.assertEqual(self.snapshot(), prior)
        self.assertEqual(self.invoke(rebind.main, "--apply", *args)[0], 0)
        after = self.snapshot()
        self.assertEqual({name for name in prior.keys() | after.keys() if prior.get(name) != after.get(name)},
                         {Path("docs/PROGRESS.md"), path.relative_to(self.root)})
        repaired, findings = parse_document_bytes(path.read_bytes())
        self.assertFalse(findings)
        self.assertEqual(repaired["prd"]["hash"], old_hash)
        self.assertEqual({task["task_id"]: task["traces"]["prd"]["hash"] for task in repaired["tasks"]}, task_hashes)
        self.assertEqual(after[Path("docs/PROGRESS.md")], plan_render.render(plan_inputs.derive(self.root)).encode("utf-8"))
        dry_run = fixture.write_dry_run(self.root, repaired)
        dry_run.write_bytes(dry_run.read_bytes() + "\n结论：有缺口\n".encode("utf-8"))
        current_evidence = dry_run.read_bytes()
        dry_run.write_bytes(current_evidence.replace(b"drawing_hash:", b"wrong_hash:"))
        prior = self.snapshot()
        code, stdout, stderr = self.invoke(rebind.main, "--apply", "--drawing", str(path), "--finding", "E_DRY_RUN_OPEN")
        self.assertEqual(code, 0, stderr)
        self.assertEqual([row["code"] for row in json.loads(stdout)["operator"]], ["E_DRY_RUN_OPEN"], stdout)
        self.assertEqual(self.snapshot(), prior)
        dry_run.write_bytes(current_evidence)
        code, stdout, stderr = self.invoke(rebind.main, "--apply", "--drawing", str(path), "--finding", "E_DRY_RUN_OPEN")
        self.assertEqual(code, 0, stderr)
        self.assertEqual([row["code"] for row in json.loads(stdout)["mechanical"]], ["E_DRY_RUN_OPEN"], stdout)
        self.assertIn("结论：无缺口", dry_run.read_text(encoding="utf-8"))

    def test_check_no_side_effect(self):
        prd = fixture.seed_project(self.root)
        path = fixture.write_candidate(self.root, fixture.base_block(prd))
        prior = self.snapshot()
        result, stdout, stderr = self.invoke(drawing.main, "check", str(path), "--stage", "full")
        self.assertEqual(result, 0, (stdout, stderr))
        self.assertEqual(self.snapshot(), prior)
        result, _, stderr = self.invoke(supervisor.main, "wait")
        self.assertEqual(result, 2)
        self.assertIn("--timeout-s", stderr)
        real_wait = supervisor.supervisor_wake.wait
        monotonic = Mock(side_effect=(10, 10, 10, 11))
        sleep = Mock()
        with patch.object(supervisor.supervisor_wake, "wait", side_effect=lambda root, timeout_s:
                          real_wait(root, timeout_s=timeout_s, monotonic=monotonic, sleep=sleep)) as wait:
            self.assertEqual(self.invoke(supervisor.main, "wait", "--timeout-s", "1")[0], 1)
        wait.assert_called_once_with(self.root, timeout_s=1)
        sleep.assert_called_once_with(0.05)
        self.assertEqual(self.snapshot(), prior)
        self.assertEqual(self.invoke(drawing.main, "register", str(path))[0], 0)
        self.assertTrue((self.root / "drawings" / "REGISTRY.json").is_file())

    def test_bounded_channel_startup_transient_retries(self):
        request = channel_adapter.ExecRequest("fixture", "run fixture", self.root)
        group = {"channel": "agy", "provider": "fixture", "model": "fixture", "effort": "high",
                 "project": str(self.root), "timeout_s": 60, "priority": 1}
        control = process_tree.TreeControl()
        def run(*args, stdout, stderr, **kwargs):
            stdout.write_bytes(b"")
            stderr.write_bytes(b'error: Eligibility check failed: Get account endpoint: EOF\n')
            return channel_adapter.ProcessResult(1, False)
        with patch.object(control.cancelled, "wait", return_value=False) as wait, patch.object(channel_adapter, "_native_argv", return_value=("fake-agy",)):
            runner = Mock(side_effect=run)
            adapter = channel_adapter.ChannelAdapter(runner=runner, control=control)
            result = adapter.execute(group, request)
            self.assertEqual((result.terminal, result.error), ("failed", "channel_startup_transient"))
            self.assertEqual(runner.call_count, 3)
            self.assertEqual(wait.call_args_list, [call(25), call(25)])
            runner.reset_mock(side_effect=True)
            wait.reset_mock()
            runner.side_effect = PermissionError("not an EOF failure")
            self.assertEqual(adapter.execute(group, request).error, "process_launch_failed")
            self.assertEqual(runner.call_count, 1)
            wait.assert_not_called()

    def test_channel_startup_error_families_and_non_target_process_exit(self):
        request = channel_adapter.ExecRequest("fixture", "run fixture", self.root)
        group = {"channel": "agy", "provider": "fixture", "model": "fixture", "effort": "high",
                 "project": str(self.root), "timeout_s": 60, "priority": 1}
        startup_error = b"error: failed to start conversation: backend returned an empty conversation id\n"
        startup_result = b'{"event":"result","result":{"conversation_id":"","status":"ERROR","response":"","error":"failed to start conversation: backend returned an empty conversation id","duration_seconds":0,"num_turns":0,"usage":{"input_tokens":0,"output_tokens":0,"thinking_tokens":0,"cache_read_tokens":0,"total_tokens":0},"finished_reason":"error"}}\n'
        cases = (
            ("combined stdout", startup_error + startup_result, b"", True),
            ("split streams", b"starting agy\n" + startup_result, startup_error, True),
            ("other process error", b"starting agy\n", b"error: failed to start conversation: bad configuration\n", False),
            ("already active", b'{"type":"assistant","message":{"content":"working"}}\n', startup_error, False),
        )
        for name, out, err, transient in cases:
            with self.subTest(name=name):
                control = process_tree.TreeControl()

                def run(*args, stdout, stderr, **kwargs):
                    stdout.write_bytes(out)
                    stderr.write_bytes(err)
                    return channel_adapter.ProcessResult(1, False)

                with (patch.object(control.cancelled, "wait", return_value=False) as wait,
                      patch.object(channel_adapter, "_native_argv", return_value=("fake-agy",))):
                    runner = Mock(side_effect=run)
                    result = channel_adapter.ChannelAdapter(runner=runner, control=control).execute(group, request)
                self.assertEqual(result.exit_code, 1)
                self.assertEqual(result.error, "channel_startup_transient" if transient else channel_adapter.TERMINAL_STATE_UNVERIFIABLE)
                self.assertEqual(runner.call_count, 3 if transient else 1)
                self.assertEqual(wait.call_args_list, [call(25), call(25)] if transient else [])

    def test_ledger_rotate_busy_exhausts_retries(self):
        self.store.append("task.activated", {"role": "supervisor", "id": "fixture"},
                          {"kind": "task", "id": "DRW-9002/T01"}, {"task_id": "T01"})
        with self.store.locked(), patch.object(ledger_store.time, "sleep") as sleep:
            result, _, stderr = self.invoke(ledger.main, "rotate", "--force")
        self.assertEqual(result, 2)
        self.assertIn("E_LEDGER_BUSY", stderr)
        self.assertEqual(sleep.call_args_list, [call(0.05), call(0.10), call(0.20)])

    def orphan_reconcile_loop(self, *, startup_context=None):
        actor = {"role": "supervisor", "id": "fixture"}
        dispatch = {"kind": "dispatch", "id": "D-0001"}
        stamp = clock.utc_now()
        self.store.append(ledger_core.DISPATCH_REQUESTED, actor, dispatch, {
            "dispatch_id": "D-0001", "kind": "worker", "target": "DRW-9002/T01",
            "runner": {"channel": "local", "vendor": "offline", "model": "fixture"},
            "timeout_s": 120, "prompt": {"path": "dispatch/prompt.md", "sha256": "a" * 64},
            "fingerprint": "b" * 64, "stage": "build", "task_id": "T01",
        }, at=stamp.isoformat())
        self.store.append(ledger_core.DISPATCH_STARTED, actor, dispatch,
                          {"dispatch_id": "D-0001", "prompt_sha256": "a" * 64}, at=stamp.isoformat())
        supervisor_loop.write_inflight_meta(self.root, "D-0001", pid=424242)
        observation = stamp + timedelta(seconds=1)
        return supervisor_loop.SupervisorLoop(self.root, supervisor._WAKE_CFG, now_fn=lambda: observation,
                                               install_signals=False, is_pid_alive=lambda _: False, diff_provider=lambda _: b"",
                                               startup_context=startup_context)

    def test_startup_reconcile_retries_real_ledger_contention(self):
        loop = self.orphan_reconcile_loop()
        before = self.store.verified_events()
        with contextlib.ExitStack() as holder:
            holder.enter_context(self.store.locked())

            def release_on_last_delay(delay):
                self.assertEqual(self.store.verified_events(), before)
                if delay == 0.20:
                    holder.close()

            with patch.object(ledger_store.time, "sleep", side_effect=release_on_last_delay) as sleep:
                summary = loop.run(max_ticks=1)
        self.assertEqual(sleep.call_args_list, [call(0.05), call(0.10), call(0.20)])
        self.assertEqual(summary.reconcile.reconciled_recorded, 1)
        self.assertEqual([event["type"] for event in self.store.verified_events()[len(before):]],
                         [ledger_core.DISPATCH_RECONCILED])

    def test_startup_reconcile_does_not_retry_non_contention_lock_error(self):
        error = OSError(errno.EIO, "injected ledger lock failure")
        backend, lock_call = ("msvcrt", "locking") if os.name == "nt" else ("fcntl", "flock")
        acquire = Mock(side_effect=error)
        loop = self.orphan_reconcile_loop(startup_context=lambda: patch.object(import_module(backend), lock_call, acquire))
        before = {path: data for path, data in self.snapshot().items() if path.parts[0] == "ledger"}
        with patch.object(ledger_store.time, "sleep") as sleep, self.assertRaises(OSError) as raised:
            loop.run(max_ticks=1)
        acquire.assert_called_once()
        sleep.assert_not_called()
        self.assertIs(raised.exception, error)
        self.assertEqual({path: data for path, data in self.snapshot().items() if path.parts[0] == "ledger"}, before)

    def run_supervisor_once(self):
        with (patch.object(supervisor.SupervisorLeaseGuard, "run_lease", return_value=contextlib.nullcontext((None, False, False))),
              patch.object(supervisor.agents_config, "resolve", return_value=SimpleNamespace(supervisor=supervisor._WAKE_CFG)),
              patch.object(supervisor.supervisor_wake, "dsh_transport", return_value=None)):
            return self.invoke(supervisor.main, "run", "--max-ticks", "1", "--json")

    def test_startup_archives_unchanged_wake(self):
        root = self.root / "run" / "supervisor"
        root.mkdir(parents=True)
        wake = root / "wake_packet.json"
        original = b'{ "old": true }\r\n'
        wake.write_bytes(original)
        with patch.object(supervisor.supervisor_wake.WakeService, "tick", return_value=None):
            result, stdout, stderr = self.run_supervisor_once()
        self.assertEqual(result, 0, (stdout, stderr))
        self.assertEqual(json.loads(stdout)["ticks"], 1)
        self.assertFalse(wake.exists())
        self.assertEqual([path.read_bytes() for path in root.glob("wake_packet.archived-*.json")], [original])

    def test_startup_preserves_wake_published_before_archive_lock(self):
        wake = self.root / supervisor.supervisor_wake.WAKE_PATH
        wake.parent.mkdir(parents=True)
        original = b'{ "schema": "codist/supervisor-wake@1", "trigger": "soft_budget", "dispatch_id": "D-0001", "wake_id": "old" }\r\n'
        wake.write_bytes(original)
        replacement = {"schema": "codist/supervisor-wake@1", "trigger": "propose_pending", "target": "DRW-9002/T01",
                       "reason": "new proposal", "actions": ["inspect"], "evidence": ["run/supervisor/ops.jsonl"]}
        reconcile = supervisor_loop._reconcile_startup
        writer_lock = supervisor_budget.SupervisorBudget._locked
        recovered = False

        def reconcile_then_arm(*args):
            nonlocal recovered
            summary = reconcile(*args)
            recovered = True
            return summary

        @contextlib.contextmanager
        def publish_before_acquiring(budget):
            nonlocal recovered
            if recovered:
                recovered = False
                self.assertEqual(wake.read_bytes(), original)
                supervisor._publish_wake(self.root, replacement["target"], None, replacement, replace_wake=("D-0001", "old"))
            with writer_lock(budget) as pinned:
                yield pinned

        with (patch.object(supervisor_loop, "_reconcile_startup", side_effect=reconcile_then_arm) as startup,
              patch.object(supervisor_budget.SupervisorBudget, "_locked", publish_before_acquiring)):
            result, stdout, stderr = self.run_supervisor_once()
        self.assertEqual(result, 0, (stdout, stderr))
        self.assertEqual(json.loads(stdout)["action"], "paused")
        startup.assert_called_once()
        self.assertEqual([path.read_bytes() for path in wake.parent.glob("wake_packet.archived-*.json")], [original])
        self.assertEqual(supervisor.supervisor_wake.wait(self.root, timeout_s=0), replacement)
