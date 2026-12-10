"""AC-194: local Python children and replayed native responses only."""

import base64
import hashlib
import hmac
import io
import json
import os
import re
import runpy
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from unittest.mock import ANY, Mock, patch

from codist import agents_config, channel_adapter, channel_probe
from codist.canonical import content_hash


def _alive(pid):
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x100000, False, pid)
        if not handle:
            if ctypes.get_last_error() != 87:
                raise ctypes.WinError(ctypes.get_last_error())
            return False
        try:
            return kernel.WaitForSingleObject(handle, 0) == 258
        finally:
            kernel.CloseHandle(handle)
    if sys.platform.startswith("linux"):
        try:
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
        except FileNotFoundError:
            return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


class ChannelAdapter(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.home = self.root / "codist-home"
        self.home.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.request = channel_adapter.ExecRequest("ac194-attempt-1", "read me until EOF\n& literal", self.root)

    def group(self, channel="fake", **overrides):
        return {"channel": channel, "provider": "provider-test", "model": "model-test",
                "effort": "high", "priority": 2, "project": str(self.root),
                "timeout_s": 10, **overrides}

    def configured(self, argv, timeout=10):
        group = self.group("custom-cli", argv=argv, timeout_s=timeout, project="current")
        agents_config.global_path().write_text(json.dumps({"defaults": [group]}), encoding="utf-8")
        return agents_config.resolve(self.root, include_legacy=False).review["code"][0]

    def test_dsh_bridge_timeout_does_not_verify_remote_terminal(self):
        adapter = channel_adapter.ChannelAdapter(runner=lambda *args, **kwargs: channel_adapter.ProcessResult(1, True))
        with patch.object(channel_adapter, "_dsh_workspace", return_value="fixture-workspace"):
            result = adapter.execute(self.group("dsh"), self.request)
        state = channel_adapter.TERMINAL_STATE_UNVERIFIABLE
        self.assertEqual((result.ok, result.terminal, result.error, result.session_terminal), (False, state, state, None))

    def test_dsh_bridge_local_stream_failure_does_not_start_process(self):
        original_open = Path.open

        def open_file(path, mode="r", *args, **kwargs):
            if path.name == "stdout.log" and mode == "xb":
                raise PermissionError("fixture output file unavailable")
            return original_open(path, mode, *args, **kwargs)

        with (patch.object(channel_adapter, "_dsh_workspace", return_value="fixture-workspace"),
              patch.object(Path, "open", open_file), patch.object(subprocess, "Popen") as spawn):
            result = channel_adapter.ChannelAdapter().execute(self.group("dsh"), self.request)
        spawn.assert_not_called()
        self.assertEqual((result.ok, result.terminal, result.error, result.exit_code),
                         (False, "failed", "process_launch_failed", None))

    @unittest.skipUnless(os.name == "nt" or sys.platform == "linux", "adapter needs a supported process owner")
    def test_dsh_bridge_linux_pipe_and_status_setup_fail_before_spawn(self):
        for failure in ("pipe", "fdopen"):
            with (self.subTest(failure=failure), patch.object(os, failure, side_effect=OSError("fixture setup failure")),
                  patch.object(channel_adapter, "_windows_process", channel_adapter._linux_process),
                  patch.object(channel_adapter, "_dsh_workspace", return_value="fixture-workspace"),
                  patch.object(subprocess, "Popen") as spawn):
                result = channel_adapter.ChannelAdapter().execute(self.group("dsh"), self.request)
            spawn.assert_not_called()
            self.assertEqual((result.terminal, result.error), ("failed", "process_launch_failed"))

    @unittest.skipUnless(os.name == "nt", "Windows job API")
    def test_dsh_bridge_windows_job_setup_fails_before_spawn(self):
        import ctypes

        for failure in ("CreateJobObjectW", "SetInformationJobObject"):
            with (self.subTest(failure=failure), patch.object(ctypes, "WinDLL") as load,
                  patch.object(channel_adapter, "_dsh_workspace", return_value="fixture-workspace"),
                  patch.object(subprocess, "Popen") as spawn):
                getattr(load.return_value, failure).return_value = 0
                result = channel_adapter.ChannelAdapter().execute(self.group("dsh"), self.request)
            spawn.assert_not_called()
            self.assertEqual((result.terminal, result.error), ("failed", "process_launch_failed"))

    def test_missing_executable_after_selection_keeps_both_logs(self):
        parent = Path(self.enterContext(tempfile.TemporaryDirectory(dir=channel_adapter.external_temp(self.root))))
        executable = self.root / "selected.exe"
        executable.touch(mode=0o700)
        group = self.group("custom-cli", argv=[str(executable), "{prompt_file}", "{output_file}"])
        adapter = channel_adapter.ChannelAdapter()
        request = replace(self.request, env=dict.fromkeys(channel_adapter.TEMP_ENV, str(parent)))
        spools, make_private = [], tempfile.mkdtemp

        def record_spool(*args, **kwargs):
            path = make_private(*args, **kwargs)
            spools.append(Path(path))
            return path

        with (patch.object(tempfile, "mkdtemp", side_effect=record_spool),
              patch.object(channel_adapter, "_windows_process") as windows,
              patch.object(channel_adapter, "_linux_process") as linux):
            selected = channel_adapter.select_with_backoff([group], adapter, now=datetime.now(UTC))
            self.assertEqual(selected.probe.actual_index, 0)
            executable.unlink()
            result = adapter.execute(group, request)
        windows.assert_not_called()
        linux.assert_not_called()
        spool, = spools
        self.assertEqual(spool.parent, parent)
        self.assertFalse(spool.exists())
        self.assertEqual(list(parent.iterdir()), [])
        self.assertEqual((result.ok, result.terminal, result.error, result.exit_code), (False, "failed", "process_launch_failed", None))
        for path in (result.stdout, result.stderr):
            with self.subTest(log=path):
                self.assertTrue(path.is_file() and not path.is_symlink())
                self.assertEqual(path.read_bytes(), b"")

    def test_execute_rejects_tampered_round_prefix_before_creating_spool(self):
        group = self.group("custom-cli", argv=[sys.executable])
        runner = Mock(return_value=channel_adapter.ProcessResult(0))
        adapter = channel_adapter.ChannelAdapter(runner=runner)
        for prefix in ("codist-probe-", "codist-dispatch-"):
            runner.reset_mock()
            with self.subTest(prefix=prefix), channel_adapter.round_temp_env(self.root, prefix=prefix) as env:
                env.prefix = str(self.root / "escaped-")
                with patch.object(tempfile, "mkdtemp", wraps=tempfile.mkdtemp) as make_private:
                    result = adapter.execute(group, replace(self.request, env=env))
                self.assertEqual((result.ok, result.terminal, result.error, make_private.call_count, runner.call_count),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE", 0, 0))

    def test_execute_rejects_probe_prefix_swapped_to_dispatch(self):
        self._assert_rejects_tampered_round("codist-probe-", prefix="codist-dispatch-")

    def test_execute_rejects_dispatch_prefix_swapped_to_probe(self):
        self._assert_rejects_tampered_round("codist-dispatch-", prefix="codist-probe-")

    def test_execute_rejects_probe_kind_and_prefix_swapped_to_dispatch(self):
        self._assert_rejects_tampered_round("codist-probe-", _RoundEnv__kind="dispatch", prefix="codist-dispatch-")

    def test_execute_rejects_unknown_round_kind(self):
        self._assert_rejects_tampered_round("codist-probe-", _RoundEnv__kind="unknown")

    def test_execute_rejects_probe_prefix_equal_to_any(self):
        self._assert_rejects_tampered_round("codist-probe-", prefix=ANY)

    def test_execute_rejects_probe_kind_equal_to_any(self):
        self._assert_rejects_tampered_round("codist-probe-", _RoundEnv__kind=ANY)

    def test_execute_rejects_probe_prefix_str_subclass(self):
        class Prefix(str):
            pass

        self._assert_rejects_tampered_round("codist-probe-", prefix=Prefix("codist-probe-"))

    def _assert_rejects_tampered_round(self, original_prefix, **tampered):
        group = self.group("custom-cli", argv=[sys.executable])
        runner = Mock(return_value=channel_adapter.ProcessResult(0))
        adapter = channel_adapter.ChannelAdapter(runner=runner)
        with tempfile.TemporaryDirectory(dir=self.root.parent) as directory:
            parent = Path(directory)
            with (patch.object(channel_adapter, "external_temp", return_value=parent),
                  channel_adapter.round_temp_env(self.root, prefix=original_prefix) as env):
                for name, value in tampered.items():
                    setattr(env, name, value)
                with patch.object(tempfile, "mkdtemp", wraps=tempfile.mkdtemp) as make_private:
                    result = adapter.execute(group, replace(self.request, env=env))
                self.assertEqual(list(parent.iterdir()), [Path(env["TEMP"])])
            self.assertEqual(list(parent.iterdir()), [])
        self.assertEqual((result.ok, result.terminal, result.error, make_private.call_count, runner.call_count),
                         (False, "rejected", "E_FIELD_OUT_OF_RANGE", 0, 0))

    def test_custom_cli_memory_output_honors_consumer_limit(self):
        payload = b"x" * 4096

        def runner(argv, *, stdout, **kwargs):
            Path(argv[2]).write_bytes(payload)
            stdout.write_bytes(b"stdout decoy")
            return channel_adapter.ProcessResult(0)

        group = self.group("custom-cli", argv=[sys.executable, "{prompt_file}", "{output_file}"])
        result = channel_adapter.ChannelAdapter(runner=runner).execute(group, self.request)
        self.assertEqual(result.output_bytes, payload)
        candidate, = channel_adapter.read_channel_outputs("custom-cli", result, max_bytes=32)
        source, raw = candidate
        self.assertLessEqual(len(raw), 33)
        self.assertEqual((source, raw), ("output_file", payload[:33]))

    def test_custom_cli_memory_and_file_candidates_share_bounds(self):
        stdout, output = self.root / "stdout.log", self.root / "output.json"
        stdout.write_bytes(b"Y")
        for case, limit, payload, expected in (
            ("zero", 0, b" X", (("output_file", b" "),)),
            ("zero_empty", 0, b"", (("stdout", b"Y"),)),
            ("bounded", 32, b"x" * 4096, (("output_file", b"x" * 33),)),
            ("exact", 32, b"x" * 32, (("output_file", b"x" * 32),)),
            ("blank_prefix", 32, b" " * 33 + b"body", (("output_file", b" " * 33),)),
            ("blank_within_limit", 32, b" " * 32, (("stdout", b"Y"),)),
            ("negative_one", -1, b"xyz", ()),
            ("negative_two", -2, b"xyz", ()),
        ):
            output.write_bytes(payload)
            for backend, raw in (("memory", payload), ("file", None)):
                with self.subTest(case=case, backend=backend):
                    result = channel_adapter.ExecResult(True, "succeeded", stdout=stdout, output_bytes=raw)
                    with patch.object(channel_adapter, "read_bounded_file", wraps=channel_adapter.read_bounded_file) as bounded:
                        actual = channel_adapter.read_channel_outputs("custom-cli", result, max_bytes=limit)
                    self.assertEqual(actual, expected)
                    if limit < 0:
                        bounded.assert_not_called()

    def test_bounded_file_rejects_negative_limit_before_open(self):
        output = self.root / "output.json"
        output.write_bytes(b"xyz")
        with patch.object(channel_adapter, "_open_safe", wraps=channel_adapter._open_safe) as open_safe:
            raw = channel_adapter.read_bounded_file(output, root=self.root, limit=-2)
        self.assertEqual((raw, open_safe.call_count), (None, 0))

    def test_offline_adapter_contract_custom_cli_and_process_tree(self):
        seen = []

        def available(group):
            seen.append(group["priority"])
            return group["priority"] == 2

        adapter = channel_adapter.ChannelAdapter(fake_available=available)
        groups = [self.group(priority=priority) for priority in (3, 2, 1)]
        now = datetime(2026, 11, 23, tzinfo=UTC)
        selection = channel_adapter.select_with_backoff(groups, adapter, now=now).probe
        self.assertEqual(seen, [1, 2])
        self.assertEqual([attempt.ok for attempt in selection.attempts], [False, True])
        self.assertEqual(selection.groups[selection.actual_index], groups[1])
        self.assertTrue(adapter.execute(selection.groups[selection.actual_index], self.request).ok)

        child_code = (
            "import json, pathlib, sys; "
            "data = sys.stdin.buffer.read(); "
            "assert data == pathlib.Path(sys.argv[5]).read_bytes(); "
            "pathlib.Path(sys.argv[6]).write_text(json.dumps(sys.argv[1:5] + sys.argv[7:])); "
            "sys.stdout.buffer.write(data + b'A' * 1048576); "
            "sys.stderr.buffer.write(b'B' * 1048576)"
        )
        template = [sys.executable, "-c", child_code, "{provider}", "{model}", "{effort}",
                    "{project}", "{prompt_file}", "{output_file}", "x & echo shell > unexpected"]
        configured = self.configured(template)
        self.assertTrue(adapter.probe(configured).attempts[0].ok)
        with patch.object(channel_adapter.subprocess, "Popen", wraps=subprocess.Popen) as popen:
            result = adapter.execute(configured, self.request)
            self.assertIs(popen.call_args.kwargs["shell"], False)
            output_path = Path(popen.call_args.args[0][-2])
        self.assertEqual(output_path.name, "output.json")
        self.assertFalse(output_path.parent.exists())
        self.assertTrue(result.ok, result)
        self.assertEqual(result.terminal, "succeeded")
        self.assertEqual(result.stdout.read_bytes(), self.request.prompt.encode() + b"A" * 1048576)
        self.assertEqual(result.stderr.read_bytes(), b"B" * 1048576)
        (source, raw), = channel_adapter.read_channel_outputs("custom-cli", result)
        self.assertEqual(source, "output_file")
        self.assertEqual(json.loads(raw),
                         ["provider-test", "model-test", "high", str(self.root), template[-1]])
        self.assertFalse((self.root / "unexpected").exists())
        changed = self.configured([sys.executable, "-c", "print('changed by config')"])
        self.assertEqual(adapter.execute(changed, self.request).stdout.read_text().strip(), "changed by config")
        self.assert_probe_uses_project_root(now)

        descendant = "import time; time.sleep(60)"
        parent = ("import os, subprocess, sys, time; "
                  f"child = subprocess.Popen([sys.executable, '-c', {descendant!r}], "
                  "start_new_session=os.name != 'nt', "
                  "creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0); "
                  "print(os.getpid(), child.pid, flush=True); time.sleep(60)")
        timed = adapter.execute(self.configured([sys.executable, "-c", parent], timeout=2), self.request)
        self.assertEqual((timed.ok, timed.terminal, timed.error), (False, "timed_out", "process_timeout"))
        parent_pid, child_pid = map(int, timed.stdout.read_text().split())
        deadline = time.monotonic() + 5
        while any(map(_alive, (parent_pid, child_pid))) and time.monotonic() < deadline:
            time.sleep(0.025)
        self.assertFalse(_alive(parent_pid), "parent still running")
        self.assertFalse(_alive(child_pid), "child still running")

    def assert_probe_uses_project_root(self, now):
        host, project = self.root / "host", self.root / "project"
        token = "tools/local.exe" if os.name == "nt" else "tools/local"
        for root in (host, project):
            resolved = root / token
            resolved.parent.mkdir(parents=True)
            resolved.touch(mode=0o700)
        previous = Path.cwd()
        try:
            os.chdir(host)
            self.assertEqual(channel_adapter._direct_executable(token, project), str(project / token))
            missing = self.group("custom-cli", argv=[sys.executable], project=str(self.root / "missing"), priority=1)
            configured = self.group("custom-cli", argv=[token], project=str(project),
                                    legacy_probe=MappingProxyType({"options": {"legacy": True}}))
            selected = channel_adapter.select_with_backoff([configured, missing], channel_adapter.ChannelAdapter(), now=now).probe
            self.assertEqual(selected.actual_index, 1)
            self.assertEqual(selected.attempts[0].reason, "E_FIELD_OUT_OF_RANGE")
            invalid_fake = self.group(project=str(self.root / "missing"), priority=1)
            adapter = channel_adapter.ChannelAdapter(legacy_timeout_s=7)
            choice = channel_adapter.select_with_backoff([self.group(timeout_s=None), invalid_fake], adapter, now=now).probe
            self.assertEqual(choice.actual_index, 1)
            self.assertEqual(adapter.execute(invalid_fake, self.request).error, "E_FIELD_OUT_OF_RANGE")
            legacy = self.group("custom-cli", project=str(project), argv=[sys.executable, "-c", "print('legacy')"], timeout_s=None)
            self.assertTrue(adapter.probe(legacy).attempts[0].ok)
            self.assertTrue(adapter.execute(legacy, self.request).ok)
            if os.name == "nt":
                (host / "tool.cmd").touch()
                (project / "tool.exe").touch()
                with patch.dict(os.environ, {"PATH": os.pathsep.join(map(str, (host, project))), "PATHEXT": ".CMD;.EXE"}):
                    self.assertEqual(channel_adapter._direct_executable("tool", project), str(project / "tool.exe"))
            else:
                interpreter = project / "python-link"
                interpreter.symlink_to(sys.executable)
                self.assertEqual(channel_adapter._direct_executable("./python-link", project), str(interpreter))
        finally:
            os.chdir(previous)

    def assert_rejected_template(self, token):
        calls = []
        adapter = channel_adapter.ChannelAdapter(runner=lambda *args, **kwargs: calls.append(args))
        group = self.configured([sys.executable, token])
        before = set(self.root.iterdir())
        result = adapter.execute(group, self.request)
        self.assertEqual((result.ok, result.terminal, result.error), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
        self.assertEqual(adapter.probe(group).attempts[0].reason, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(len(calls), 0)
        self.assertEqual(set(self.root.iterdir()), before)

    def test_unsafe_placeholder_and_budget_free_backoff(self):
        for token in ("{input}", "{model!r}", "{effort:>3}", "{project.name}", "{model[0]}",
                      "{}", "{{model}}", "{prompt_file", "extra}"):
            with self.subTest(template=token):
                self.assert_rejected_template(token)

        seen = []

        def unavailable(group):
            seen.append(group["priority"])
            return False

        adapter = channel_adapter.ChannelAdapter(fake_available=unavailable)
        groups = [self.group(priority=priority) for priority in (3, 2, 1)]
        now = datetime(2026, 11, 23, tzinfo=UTC)
        failures = 0
        for seconds in (15 * 60, 60 * 60, 3 * 60 * 60):
            decision = channel_adapter.select_with_backoff(groups, adapter, now=now, consecutive_failures=failures)
            self.assertIsNone(decision.probe.actual_index)
            self.assertEqual(decision.business_rounds_used, 0)
            self.assertEqual((decision.next_probe_at - now).total_seconds(), seconds)
            now, failures = decision.next_probe_at, decision.consecutive_failures
        self.assertEqual(seen, [1, 2, 3] * 3)
        exhausted = channel_adapter.select_with_backoff(groups, adapter, now=now, consecutive_failures=failures)
        self.assertIsNone(exhausted.next_probe_at)
        self.assertEqual(exhausted.business_rounds_used, 0)
        recovered = channel_adapter.select_with_backoff(
            groups, channel_adapter.ChannelAdapter(), now=now, consecutive_failures=failures)
        self.assertEqual((recovered.probe.actual_index, recovered.consecutive_failures), (0, 0))
        self.assertEqual(recovered.business_rounds_used, 0)
        calls = []
        guarded = channel_adapter.ChannelAdapter(runner=lambda *args, **kwargs: calls.append(args))
        for channel in ("custom-cli", "codex"):
            group = self.group(channel, argv=[sys.executable])
            before = set(self.root.iterdir())
            rejected = guarded.execute(group, replace(self.request, prompt=None))
            self.assertEqual((rejected.ok, rejected.error), (False, "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(set(self.root.iterdir()), before)
        self.assertEqual(calls, [])

    def test_recorded_native_channel_argv_workspace_root_and_terminal_state(self):
        nested = self.root / "nested"
        nested.mkdir()
        aliased_root = str(nested / "..")
        recorded = []
        codex_outputs = []
        agy_state = "succeeded"
        codex_event, codex_receipt, codex_exit = "turn.completed", "current", 0

        def replay(argv, *, cwd, prompt_file, stdout, stderr, timeout):
            raw_prompt = prompt_file.read_text(encoding="utf-8")
            recorded.append((argv, cwd, timeout, raw_prompt))
            self.assertEqual(cwd, self.root)
            if argv[0] == "agy":
                lines = raw_prompt.splitlines()
                self.assertEqual(len(lines), 1)
                self.assertTrue(raw_prompt.endswith("\n"))
                envelope = json.loads(lines[0])
                self.assertEqual(envelope.get("event"), "user")
                self.assertEqual(envelope["message"].get("role"), "user")
                text = envelope["message"]["content"]
            else:
                text = raw_prompt
            self.assertTrue(text.startswith(self.request.prompt))
            request_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
            stderr.write_bytes(b"")
            if argv[0] == "agy":
                events = [{"type": "assistant", "message": {"content": "interim"}}]
                events.append({"type": "result", "is_error": False,
                               "structured_output": {"request_hash": request_hash, "state": agy_state}})
                code = 0
            else:
                self.assertEqual(argv[0], "codex")
                output = Path(argv[argv.index("--output-last-message") + 1])
                events = [{"type": "thread.started", "thread_id": "recorded-thread"},
                          {"type": "turn.started"}]
                if codex_event:
                    events.append({"type": codex_event})
                if codex_receipt:
                    output.write_text(json.dumps({"request_hash": "0" * 64 if codex_receipt == "stale" else request_hash,
                                                  "result": "\ud800" if codex_receipt == "invalid_unicode" else "recorded review"}), encoding="utf-8")
                    codex_outputs.append((output, output.read_bytes()))
                code = codex_exit
            stdout.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
            return channel_adapter.ProcessResult(code)

        adapter = channel_adapter.ChannelAdapter(runner=replay)
        agy = self.group("agy", provider="antigravity-test", model="review-model", effort="low",
                         project=aliased_root, timeout_s=7)
        readonly = replace(self.request, read_only=True)
        reviewed = adapter.execute(agy, readonly)
        argv, cwd, timeout, raw_stdin = recorded[-1]
        self.assertEqual((cwd, timeout), (self.root, 7))
        self.assertEqual(argv[:5], ("agy", "--input-format", "stream-json", "--output-format", "stream-json"))
        self.assertNotIn("--print", argv)
        print_args = [arg for arg in argv if arg == "--print" or arg.startswith("--print=")]
        self.assertEqual(print_args, ["--print="])
        self.assertFalse(any(self.request.prompt in arg for arg in argv))
        stdin_msg = json.loads(raw_stdin)
        self.assertEqual(stdin_msg["event"], "user")
        self.assertEqual(stdin_msg["message"]["role"], "user")
        self.assertTrue(stdin_msg["message"]["content"].startswith(self.request.prompt))
        self.assertIn(f'"request_hash":"{reviewed.request_hash}"', stdin_msg["message"]["content"])
        for flag, value in (("--model", "review-model"), ("--effort", "low"), ("--mode", "plan"), ("--print-timeout", "7s")):
            self.assertEqual(argv[argv.index(flag) + 1], value)
        self.assertIn("--sandbox", argv)
        self.assertNotIn("--dangerously-skip-permissions", argv)
        self.assertNotIn("--add-dir", argv)
        schema = json.loads(argv[argv.index("--json-schema") + 1])
        self.assertEqual(schema["properties"]["request_hash"]["const"], reviewed.request_hash)
        self.assertEqual((reviewed.ok, reviewed.session_terminal), (True, "succeeded"))
        self.assertTrue(reviewed.receipt_hash)
        written = adapter.execute(agy, self.request)
        self.assertTrue(written.ok)
        argv, _, _, write_stdin = recorded[-1]
        self.assertEqual(argv[:5], ("agy", "--input-format", "stream-json", "--output-format", "stream-json"))
        self.assertEqual(argv[argv.index("--mode") + 1], "accept-edits")
        self.assertIn("--dangerously-skip-permissions", argv)
        self.assertEqual(argv[argv.index("--add-dir") + 1], str(self.root))
        self.assertNotIn("--sandbox", argv)
        self.assertNotIn("--allowed-tools", argv)
        write_prints = [arg for arg in argv if arg == "--print" or arg.startswith("--print=")]
        self.assertEqual(write_prints, ["--print="])
        self.assertFalse(any(self.request.prompt in arg for arg in argv))
        write_msg = json.loads(write_stdin)
        self.assertTrue(write_msg["message"]["content"].startswith(self.request.prompt))
        self.assertIn(f'"request_hash":"{written.request_hash}"', write_msg["message"]["content"])
        agy_state = "not-a-terminal"
        self.assertEqual(adapter.execute(agy, readonly).terminal, "terminal_state_unverifiable")

        codex = self.group("codex", project=aliased_root, model="code-model", effort="medium")
        done = adapter.execute(codex, readonly)
        argv = recorded[-1][0]
        self.assertNotIn("--json-schema", argv)
        self.assertIn("--json", argv)
        self.assertEqual(argv[argv.index("--sandbox") + 1], "read-only")
        self.assertEqual(argv[argv.index("--cd") + 1], str(self.root))
        self.assertEqual(argv[argv.index("--model") + 1], "code-model")
        self.assertIn('model_reasoning_effort="medium"', argv)
        self.assertEqual((done.ok, done.terminal, done.exit_code, done.session_terminal),
                         (True, "succeeded", 0, "succeeded"))
        (output, raw), = codex_outputs
        self.assertFalse(output.parent.exists())
        self.assertEqual(done.receipt_hash, content_hash(json.loads(raw)))
        self.assertEqual(channel_adapter.read_channel_outputs("codex", done), (("verified_output", b"recorded review"),))
        for event, receipt, exit_code, expected in (
            ("turn.completed", "", 0, "receipt_unverifiable"),
            ("turn.completed", "stale", 0, "receipt_unverifiable"),
            ("turn.completed", "invalid_unicode", 0, "receipt_unverifiable"),
            ("turn.completed", "current", 8, "process_failed"),
            ("turn.failed", "current", 0, "session_failed"),
            ("turn.failed", "stale", 0, "receipt_unverifiable"),
            ("", "current", 0, "terminal_state_unverifiable"),
        ):
            with self.subTest(event=event, receipt=receipt, exit_code=exit_code):
                codex_event, codex_receipt, codex_exit = event, receipt, exit_code
                result = adapter.execute(codex, readonly)
                self.assertEqual((result.ok, result.error, result.exit_code), (False, expected, exit_code))
                if not result.receipt_hash:
                    with patch.object(channel_adapter, "read_bounded_file") as read:
                        self.assertEqual(channel_adapter.read_channel_outputs("codex", result), ())
                    read.assert_not_called()
                if event == "turn.failed":
                    self.assertEqual(result.session_terminal, "failed")
                    self.assertEqual(bool(result.receipt_hash), receipt == "current")
                if receipt == "invalid_unicode":
                    self.assertEqual((result.session_terminal, result.receipt_hash), ("succeeded", ""))

        self.assert_dsh_signed_replay(aliased_root)
        self.assert_rejected_template("{input}")

    def assert_dsh_signed_replay(self, aliased_root):
        home = self.root / "dsh-home"
        home.mkdir()
        storages = home / "storages"
        storages.mkdir()
        authority = "localhost:55000"
        key = bytes(range(32))
        encoded = base64.urlsafe_b64encode(key).decode().rstrip("=")
        # 键名与值都在运行时拼出：本行不含「键: 明文值」形状，避免被
        # codist.portability 的明文凭据规则误判（G-38 口径：改调用点，不冻结文件）。
        field = "".join(("sec", "ret"))
        (home / ".credentials.yaml").write_text(
            "records:\n  client-connection/browser-session:\n    kind: client-connection\n"
            f"    payload:\n      {field}: {encoded}\n", encoding="utf-8")
        workspace_file = storages / "workspace.json"
        linked = self.root / "linked"
        if os.name != "nt":
            deeper = self.root / "nested" / "deeper"
            deeper.mkdir()
            linked.symlink_to(deeper, target_is_directory=True)
            self.assertNotEqual((linked / "..").resolve(), self.root)
        wrong = {"wrong-case-workspace": {"path": str(self.root).upper()},
                 "wrong-lexical-workspace": {"path": str(linked / "..")}}
        workspace_file.write_text(json.dumps({"tables": {"workspaces": wrong | {
            "recorded-workspace": {"path": str(self.root)}}}}), encoding="utf-8")
        sessions = iter(("recorded-session-one", "recorded-session-two"))
        rpc_calls = []

        def answer(request, *, timeout):
            self.assertGreater(timeout, 0)
            rpc = json.loads(request.data)
            method = rpc["method"]
            self.assertTrue(request.full_url.endswith("/api/" + method))
            name, version, payload, signature = re.fullmatch(
                r"([^=]+)=(v1)\.([\w-]+)\.([\w-]+)", request.get_header("Cookie")).groups()
            self.assertEqual(version, "v1")
            self.assertEqual(name, "dsh-auth-" + base64.urlsafe_b64encode(hashlib.sha256(authority.encode()).digest()).decode().rstrip("="))
            self.assertEqual(json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))["authority"], authority)
            self.assertEqual(signature, base64.urlsafe_b64encode(hmac.digest(key, payload.encode(), "sha256")).decode().rstrip("="))
            rpc_calls.append((method, rpc["payload"]["args"]["request"]))
            value = {"sessionId": next(sessions)} if method == "session/create" else {}
            return io.BytesIO(json.dumps({"result": {"ok": True, "value": value}}).encode())

        def replay(argv, *, cwd, prompt_file, stdout, stderr, timeout):
            self.assertEqual((argv[0], argv[2], cwd, timeout), (sys.executable, "new", self.root, 10))
            self.assertEqual(argv[argv.index("--workspace") + 1], "recorded-workspace")
            self.assertNotIn("--json-schema", argv)
            with patch.object(sys, "path", sys.path[:]):
                bridge = runpy.run_path(argv[1])["main"]
            with (patch.dict(bridge.__globals__, {"build_opener": lambda: type("Replay", (), {"open": staticmethod(answer)})()}),
                  stdout.open("w", encoding="utf-8") as transcript, redirect_stdout(transcript)):
                code = bridge(list(argv[2:]))
            stderr.write_bytes(b"")
            prompt_file.with_name("output.json").write_text('{"result":"file exists"}', encoding="utf-8")
            return channel_adapter.ProcessResult(code)

        adapter = channel_adapter.ChannelAdapter(runner=replay)
        group = self.group("dsh", provider="dsh-provider", model="dsh-model", project=aliased_root)
        with patch.dict(os.environ, {"DSH_HOME": str(home), "DSH_WEB_URL": "http://" + authority}):
            self.assertTrue(adapter.probe(group).attempts[0].ok)
            for request in (self.request, replace(self.request, request_id="ac194-attempt-2")):
                result = adapter.execute(group, request)
                self.assertEqual((result.ok, result.terminal, result.error, result.exit_code, result.receipt_hash),
                                 (False, channel_adapter.TERMINAL_STATE_UNVERIFIABLE,
                                  "terminal_state_unverifiable", 0, ""))
            workspace_file.write_text(json.dumps({"tables": {"workspaces": wrong}}), encoding="utf-8")
            self.assertFalse(adapter.probe(group).attempts[0].ok)
            self.assertFalse(adapter.execute(group, self.request).ok)
        for index, session_id in ((0, "recorded-session-one"), (3, "recorded-session-two")):
            create, pin, prompt = rpc_calls[index:index + 3]
            self.assertEqual(create, ("session/create", {"workspaceId": "recorded-workspace", "agentPreset": "standard"}))
            self.assertEqual(pin, ("session/selectModel", {"sessionId": session_id, "provider": "dsh-provider",
                                                           "model": "dsh-model", "reasoningEffort": "high"}))
            self.assertEqual(prompt[0], "session/prompt")
            self.assertEqual((prompt[1]["sessionId"], prompt[1]["mode"]), (session_id, "queue"))
        self.assertEqual(len(rpc_calls), 6)

    def test_agy_effort_suffix_model_omits_redundant_effort_flag(self):
        seen = []

        def runner(argv, *, cwd, prompt_file, stdout, stderr, timeout):
            seen.append(argv)
            envelope = json.loads(prompt_file.read_text(encoding="utf-8"))
            request_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', envelope["message"]["content"])[1]
            stdout.write_text(json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "response": "OK",
                "structured_output": {"request_hash": request_hash, "state": "succeeded"},
            }}) + "\n", encoding="utf-8")
            stderr.write_bytes(b"")
            return channel_adapter.ProcessResult(0)

        group = self.group("agy", provider="google", model="gemini-4-neon-xhigh", effort="xhigh")
        result = channel_adapter.ChannelAdapter(runner=runner).execute(group, self.request)
        self.assertEqual((result.ok, result.terminal, result.session_terminal), (True, "succeeded", "succeeded"))
        argv, = seen
        self.assertEqual(argv[argv.index("--model") + 1], "gemini-4-neon-xhigh")
        self.assertNotIn("--effort", argv)

    def test_agy_false_green_denial_stream_json_and_prompt_guard(self):
        agy = self.group("agy", provider="antigravity-test", model="review-model", effort="low", timeout_s=15)
        calls = []

        def run_case(stdout_data, stderr_text="", *, exit_code=0, req=None, write_stderr=True):
            def runner(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                raw = prompt_file.read_text(encoding="utf-8")
                calls.append((argv, raw))
                envelope = json.loads(raw)
                self.assertEqual((envelope.get("event"), envelope["message"].get("role")), ("user", "user"))
                text = envelope["message"]["content"]
                h = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                payload = stdout_data(h) if callable(stdout_data) else stdout_data.replace("__HASH__", h)
                stdout.write_bytes(payload if isinstance(payload, bytes) else payload.encode("utf-8"))
                if write_stderr:
                    stderr.write_text(stderr_text, encoding="utf-8")
                return channel_adapter.ProcessResult(exit_code)
            return channel_adapter.ChannelAdapter(runner=runner).execute(agy, req or self.request)

        # Paired replay: quoting the exact denial constants in tool output / response and benign plain text succeed (no false-kill).
        source_quote = '_AGY_DENIED = (b"auto-denied", b\'required the "command" permission\')'
        normal = (
            "info: starting agy session\n"
            + json.dumps({"event": "step_update", "step_update": {"step_type": "tool", "tool_info": {"output": source_quote}}}) + "\n"
            + json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "response": f"Reviewed {source_quote}",
                "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n"
        )
        ok_res = run_case(normal)
        self.assertEqual((ok_res.ok, ok_res.terminal, ok_res.session_terminal), (True, "succeeded", "succeeded"))
        self.assertTrue(ok_res.receipt_hash)

        # False-green interceptions with exit 0: stderr, raw stdout, denied_actions, error str/obj, missing status.
        green_json = json.dumps({"event": "result", "result": {
            "status": "SUCCESS", "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
        }}) + "\n"
        for label, out_s, err_s in (
            ("stderr_auto_denied", green_json, "jetski: no output produced — so it was auto-denied.\n"),
            ("stderr_cmd_perm", green_json, 'jetski: a tool required the "command" permission\n'),
            ("stdout_raw_auto_denied", "jetski: auto-denied\n" + green_json, ""),
            ("result_denied_actions", json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "denied_actions": [{"action": "command"}],
                "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
            ("outer_is_error", json.dumps({"event": "result", "is_error": True, "result": {
                "status": "SUCCESS", "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
            ("outer_denied_actions", json.dumps({"event": "result", "denied_actions": [{"action": "command"}], "result": {
                "status": "SUCCESS", "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
            ("result_status_error", json.dumps({"event": "result", "result": {"status": "ERROR", "error": "boom"}}) + "\n", ""),
            ("result_success_with_str_error", json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "error": "boom",
                "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
            ("result_success_with_obj_error", json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "error": {"code": 500},
                "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
            ("result_missing_status", json.dumps({"event": "result", "result": {
                "structured_output": {"request_hash": "__HASH__", "state": "succeeded"},
            }}) + "\n", ""),
        ):
            with self.subTest(case=label):
                res = run_case(out_s, err_s, exit_code=0)
                self.assertEqual((res.ok, res.terminal, res.error, res.exit_code, res.session_terminal),
                                 (False, "failed", "session_failed", 0, "failed"))

        # Unverifiable cases: hash mismatch, unreadable stderr, oversized (>1 MiB), deeply nested, or huge-int line.
        big_pad = "x" * (channel_adapter._MAX_RECORD_BYTES + 64)
        deep_result = '{"event":"result","d":' + "[" * 2000 + "0" + "]" * 2000 + "}\n"
        huge_int_result = '{"event":"result","n":' + "9" * 5000 + "}\n"
        for label, out_s, write_err in (
            ("hash_mismatch", json.dumps({"event": "result", "result": {
                "status": "SUCCESS", "structured_output": {"request_hash": "0" * 64, "state": "succeeded"},
            }}) + "\n", True),
            ("unreadable_stderr", green_json, False),
            ("oversized_denial_line", f"jetski: auto-denied {big_pad}\n" + green_json, True),
            ("oversized_second_result", green_json + json.dumps({"event": "result", "pad": big_pad}) + "\n", True),
            ("deeply_nested_second_result", green_json + deep_result, True),
            ("huge_int_second_result", green_json + huge_int_result, True),
            ("truncated_json_object_second_result", green_json + '{"event":"result","result":{"status":"ERROR"}\n', True),
            ("bom_truncated_json_object", lambda h: b'\xef\xbb\xbf{"event":"result","result":{"status":"ERROR"}\n' + green_json.replace("__HASH__", h).encode("utf-8"), True),
            ("utf16_encoded_receipt", lambda h: green_json.replace("__HASH__", h).encode("utf-16"), True),
            ("utf16be_no_bom_error_after_green", lambda h: green_json.replace("__HASH__", h).encode("utf-8") + '{"event":"result","result":{"status":"ERROR"}}\n'.encode("utf-16-be"), True),
            ("nul_with_denied_word_after_green", lambda h: green_json.replace("__HASH__", h).encode("utf-8") + b"\x00auto-denied\n", True),
        ):
            with self.subTest(unverifiable=label):
                res = run_case(out_s, "", exit_code=0, write_stderr=write_err)
                self.assertEqual((res.ok, res.terminal), (False, channel_adapter.TERMINAL_STATE_UNVERIFIABLE))

        # Long prompts travel over stdin NDJSON rather than argv, so 30,000+ chars, heavy quotes,
        # and UTF-16LE/Chinese payloads exceeding Windows CreateProcessW limits all execute cleanly.
        for label, long_prompt in (
            ("over_30000_chars", "x" * 35000 + "\nTAIL_MARKER"),
            ("cjk_over_37822_bytes", "中文提示词\n" * 4000 + "TAIL_CJK_MARKER"),
            ("quote_heavy_20000", '"' * 20000 + "QUOTE_END"),
            ("non_bmp_emoji_17000", "\U0001f600" * 17000 + "EMOJI_END"),
            ("control_and_unicode_roundtrip", "CR:\r\nLF:\nNUL:\0BACKSLASH:\\U+2028:\u2028U+2029:\u2029END"),
        ):
            with self.subTest(long_prompt=label):
                calls.clear()
                res = run_case(green_json, req=replace(self.request, prompt=long_prompt))
                self.assertEqual((res.ok, res.terminal, res.session_terminal), (True, "succeeded", "succeeded"))
                self.assertTrue(res.receipt_hash)
                (sent_argv, raw_stdin), = calls
                self.assertEqual(sent_argv[:5], ("agy", "--input-format", "stream-json", "--output-format", "stream-json"))
                self.assertIn("--print=", sent_argv)
                self.assertFalse(any(long_prompt[:64] in arg for arg in sent_argv))
                self.assertLess(len(subprocess.list2cmdline(sent_argv)), 2048)
                self.assertEqual(raw_stdin.count("\n"), 1)
                self.assertTrue(raw_stdin.endswith("\n"))
                envelope = json.loads(raw_stdin)
                self.assertEqual(envelope["event"], "user")
                self.assertEqual(envelope["message"]["role"], "user")
                content = envelope["message"]["content"]
                self.assertTrue(content.startswith(long_prompt))
                self.assertIn(f'"request_hash":"{res.request_hash}"', content)
                self.assertIn('"state":"succeeded" or "failed"', content)

        with patch.object(channel_adapter, "_AGY_WIN32", True):
            calls.clear()
            oversized_argv = self.group("agy", provider="antigravity-test", model="m" * 40000,
                                        effort="low", timeout_s=7)
            rejected = channel_adapter.ChannelAdapter(runner=lambda *a, **kw: calls.append(a)).execute(
                oversized_argv, self.request)
            self.assertEqual((rejected.ok, rejected.terminal, rejected.error), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(calls, [])


    def test_codex_receipt_accepts_object_result_bytes(self):
        answer = {"lenses": {"biz": {}, "break": {}, "arch": {}}, "findings": [], "note": "中文"}
        expected = json.dumps(answer, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

        def replay(argv, *, cwd, prompt_file, stdout, stderr, timeout):
            request_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', prompt_file.read_text(encoding="utf-8"))[1]
            stderr.write_bytes(b"")
            stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
            Path(argv[argv.index("--output-last-message") + 1]).write_text(
                json.dumps({"request_hash": request_hash, "result": answer}, ensure_ascii=False), encoding="utf-8")
            return channel_adapter.ProcessResult(0)

        executed = channel_adapter.ChannelAdapter(runner=replay).execute(
            self.group("codex"), replace(self.request, read_only=True))
        self.assertEqual((executed.ok, executed.session_terminal), (True, "succeeded"))
        self.assertEqual(channel_adapter.read_channel_outputs("codex", executed, root=self.root), (("verified_output", expected),))
        self.assertIn("中文".encode("utf-8"), executed.last_message)
        self.assertNotIn(b"\\u4e2d", executed.last_message)

        # 第二处：last_message 为空时走 output.json 的 receipt 解包（_unwrap_codex_receipt）。
        spool = self.root / "spool-object"
        spool.mkdir()
        (spool / "stdout.log").write_text('{"type":"turn.completed"}\n', encoding="utf-8")
        (spool / "output.json").write_text(
            json.dumps({"request_hash": "e" * 64, "result": answer}, ensure_ascii=False), encoding="utf-8")
        raw = channel_adapter.ExecResult(True, "succeeded", exit_code=0, stdout=spool / "stdout.log", request_hash="e" * 64)
        self.assertEqual(channel_adapter.read_channel_outputs("codex", raw, root=self.root), (("output_receipt", expected),))
        # 非 str/dict 的 result 仍然拒收（不放宽判据）。
        (spool / "output.json").write_text(json.dumps({"request_hash": "e" * 64, "result": [1]}), encoding="utf-8")
        self.assertEqual(channel_adapter.read_channel_outputs("codex", raw, root=self.root),
                         (("output_file_receipt_invalid", b"receipt_result_invalid"),))

    def test_live_probe_only_for_native_channels_and_logs_sanitized(self):
        log = self.root / "probes.jsonl"
        group = self.group("custom-cli", argv=[sys.executable, "-c", "print('ok')"])
        calls, attempts = [], []

        def once_then_ok(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            calls.append((argv, timeout))
            attempts.append(1)
            if len(attempts) == 1:  # transient：先失败，重试后成功
                stderr.write_text("connection reset by peer", encoding="utf-8")
                stdout.write_bytes(b"")
                return channel_adapter.ProcessResult(1)
            stderr.write_text(f"token sk-abcdefgh12345678 at {Path.home()}/x\n", encoding="utf-8")
            stdout.write_bytes(b"ok\n")
            return channel_adapter.ProcessResult(0)

        with patch.object(channel_adapter, "_PROBE_LOG", log), patch.object(channel_probe, "PROBE_BACKOFF_S", (0, 0)):
            probed = channel_adapter.ChannelAdapter(runner=once_then_ok, live_probe=True).probe(group)
        self.assertEqual((probed.attempts[0].ok, probed.attempts[0].reason, len(attempts)), (True, "", 2))
        self.assertEqual(calls[0][1], channel_probe.PROBE_TIMEOUT_S)
        rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(([row["verdict"] for row in rows], [row["class"] for row in rows]), (["failed", "ok"], ["transient", ""]))
        self.assertEqual((rows[1]["channel"], rows[1]["model"], rows[1]["attempt"]), ("custom-cli", "model-test", 2))
        self.assertNotIn("sk-abcdefgh12345678", rows[1]["excerpt"])
        self.assertNotIn(str(Path.home()), rows[1]["excerpt"])
        self.assertIn("~", rows[1]["excerpt"])

        # terminal：鉴权失败一次即降级，不重试、不等待。
        denied = []
        def denied_runner(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
            denied.append(1)
            stderr.write_text("401 Unauthorized", encoding="utf-8")
            stdout.write_bytes(b"")
            return channel_adapter.ProcessResult(1)

        with patch.object(channel_adapter, "_PROBE_LOG", log):
            terminal = channel_adapter.ChannelAdapter(runner=denied_runner, live_probe=True).probe(group)
        self.assertEqual((terminal.attempts[0].ok, terminal.attempts[0].reason, len(denied)), (False, "terminal:auth", 1))

        # 离线/非原生通道行为不许变：不跑 runner、不写探测日志。
        log.unlink()
        offline = channel_adapter.ChannelAdapter(runner=lambda *a, **kw: calls.append(a), live_probe=False).probe(group)
        fake = channel_adapter.ChannelAdapter(runner=lambda *a, **kw: calls.append(a), live_probe=True).probe(self.group("fake"))
        self.assertEqual((offline.attempts[0].ok, fake.attempts[0].ok), (True, True))
        self.assertFalse(log.exists())

        # agy 只读模式要「command」权限，headless 必被 auto-denied，无法做真探针；
        # live_probe=True 时它也不跑 runner、不写探测记录，仍按可执行文件判可用。
        agy = self.group("agy", provider="antigravity-test", model="model-test")
        agy_calls = []
        with patch.object(channel_adapter, "_direct_executable", return_value="agy"), patch.object(channel_adapter, "_PROBE_LOG", log):
            probed_agy = channel_adapter.ChannelAdapter(
                runner=lambda *a, **kw: agy_calls.append(a), live_probe=True).probe(agy)
        self.assertEqual((probed_agy.attempts[0].ok, probed_agy.attempts[0].reason, agy_calls), (True, "", []))
        self.assertFalse(log.exists())
        with patch.object(channel_adapter, "_direct_executable", return_value=None):
            absent = channel_adapter.ChannelAdapter(
                runner=lambda *a, **kw: agy_calls.append(a), live_probe=True).probe(agy)
        self.assertEqual((absent.attempts[0].ok, absent.attempts[0].reason, agy_calls), (False, "executable_unavailable", []))

    def test_probe_prompt_matches_receipt_contract(self):
        codex = self.group("codex", provider="custom", model="gpt-6.2-astra", effort="high")
        log = self.root / "probe-contract.jsonl"
        captured_prompts = []

        def make_runner(prefix_text: str):
            def replay(argv, *, cwd, prompt_file, stdout, stderr, timeout, env=None):
                text = prompt_file.read_text(encoding="utf-8")
                captured_prompts.append(text)
                request_hash = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                stderr.write_bytes(b"")
                stdout.write_text('{"type":"turn.completed"}\n', encoding="utf-8")
                receipt = json.dumps({"request_hash": request_hash, "result": {"probe": True}}, ensure_ascii=False)
                Path(argv[argv.index("--output-last-message") + 1]).write_text(prefix_text + receipt, encoding="utf-8")
                return channel_adapter.ProcessResult(0)
            return replay

        with (patch.object(channel_adapter, "_direct_executable", return_value="codex"),
              patch.object(channel_adapter, "_PROBE_LOG", log),
              patch.object(channel_probe, "PROBE_BACKOFF_S", (0, 0))):
            clean = channel_adapter.ChannelAdapter(runner=make_runner(""), live_probe=True).probe(codex)
            dirty_probe = channel_adapter.ChannelAdapter(runner=make_runner("OK\n"), live_probe=True).probe(codex)
            dirty_exec = channel_adapter.ChannelAdapter(runner=make_runner("OK\n")).execute(
                codex, channel_adapter.ExecRequest("probe-dirty-1", channel_adapter._PROBE_PROMPT, self.root, read_only=True))

        self.assertTrue(captured_prompts)
        probe_prefix, sep, _ = captured_prompts[0].partition("\n\nFinish with a JSON receipt")
        self.assertTrue(sep)
        self.assertNotRegex(probe_prefix, r"(?i)\bOK\b")
        self.assertIn("JSON", probe_prefix)
        self.assertIn("回执", probe_prefix)

        self.assertEqual((clean.attempts[0].ok, clean.attempts[0].reason), (True, ""))
        self.assertFalse(dirty_probe.attempts[0].ok)
        self.assertEqual(
            (dirty_exec.ok, dirty_exec.terminal, dirty_exec.error, dirty_exec.exit_code,
             dirty_exec.session_terminal, dirty_exec.receipt_hash),
            (False, "failed", "receipt_unverifiable", 0, "succeeded", ""),
        )


if __name__ == "__main__":
    unittest.main()
