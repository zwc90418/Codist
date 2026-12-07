"""Offline acceptance for the supervisor config section and the T01 CLI skeleton."""

from __future__ import annotations

import io
import json
import os
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import agents_config, channel_adapter, codes, config, supervisor_lease
from codist.drawing_codes import terminal_rows

DOC = Path(__file__).resolve().parents[1] / "docs" / "DRAWING-CODES.md"
ROW = re.compile(r"^\| `([EW]_[A-Z0-9_]+)` \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|$")
NEW_CODES = (
    "E_SUPERVISOR_ALREADY_RUNNING",
    "E_SUPERVISOR_QUEUE_INVALID",
    "E_SUPERVISOR_QUEUE_CYCLE",
    "E_SUPERVISOR_WAKE_INVALID",
    "E_SUPERVISOR_BUDGET_ACTION",
)


class Config(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    @staticmethod
    def write_json(path: Path, data: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def cli(self, *argv: str, stdin: str | None = None) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            if stdin is None:
                code = config.main(list(argv))
            else:
                with patch("sys.stdin", io.StringIO(stdin)):
                    code = config.main(list(argv))
        return code, stdout.getvalue(), stderr.getvalue()

    def snapshot(self) -> dict[str, tuple[bool, bytes]]:
        return {path.relative_to(self.root).as_posix(): (path.is_dir(), path.read_bytes() if path.is_file() else b"")
                for path in self.root.rglob("*")}

    def test_supervisor_section_roundtrip_and_worker_type_axis(self) -> None:
        global_data = {
            "max_self_review_rounds": 4,
            "supervisor": {
                "task_budget_s": {"default": 900, "management": 1200},
                "max_duty_dispatches": 7,
                "on_breaker": "continue",
                "stall_timeout_s": 240,
                "tick_s": 3,
                "heartbeat_s": 6,
            },
        }
        self.write_json(self.home / "agents.json", global_data)
        try:
            resolved = agents_config.resolve(self.root)
        except agents_config.ConfigError as exc:
            self.fail(f"supervisor section rejected: {exc}")
        supervisor = resolved.supervisor
        self.assertTrue(supervisor.present)
        self.assertEqual(dict(supervisor.task_budget_s), {
            "default": 900, "requirements": 900, "arch": 900,
            "management": 1200, "code": 900,
        })
        self.assertEqual(supervisor.budget_for("management"), 1200)
        self.assertEqual(supervisor.budget_for("code"), 900)
        self.assertEqual(supervisor.max_duty_dispatches, 7)
        self.assertEqual(supervisor.on_breaker, "continue")
        self.assertEqual((supervisor.stall_timeout_s, supervisor.tick_s, supervisor.heartbeat_s), (240, 3, 6))

        code, output, error = self.cli("read", "--root", str(self.root))
        self.assertEqual((code, error), (0, ""))
        view = json.loads(output)
        self.assertEqual(view["supervisor"], supervisor.view())
        self.assertEqual(view["max_self_review_rounds"], 4)
        self.assertEqual(view["config_digest"], resolved.config_digest)
        code, output, error = self.cli("validate", "--root", str(self.root))
        self.assertEqual((code, error), (0, ""))
        self.assertTrue(json.loads(output)["ok"])

        code, output, error = self.cli(
            "write", "--scope", "global", "--root", str(self.root), stdin=json.dumps(global_data),
        )
        self.assertEqual((code, error), (0, ""))
        self.assertTrue(json.loads(output)["ok"])
        self.assertEqual(json.loads((self.home / "agents.json").read_text(encoding="utf-8")), global_data)

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {
            "task_budget_s": {"management": 1500, "code": 600},
            "max_duty_dispatches": 9,
        }})
        merged = agents_config.resolve(self.root).supervisor
        self.assertEqual(dict(merged.task_budget_s), {
            "default": 900, "requirements": 900, "arch": 900,
            "management": 1500, "code": 600,
        })
        self.assertEqual(merged.max_duty_dispatches, 9)
        self.assertEqual(merged.on_breaker, "continue")
        self.assertEqual((merged.stall_timeout_s, merged.tick_s, merged.heartbeat_s), (240, 3, 6))
        self.assertEqual(merged.budget_for("management"), 1500)
        self.assertEqual(merged.budget_for("code"), 600)
        self.assertEqual(set(merged.task_budget_s) - {"default"}, set(agents_config.WORKER_TYPES))
        from codist import supervisor_config
        self.assertEqual(set(supervisor_config.WORKER_TYPES), set(agents_config.WORKER_TYPES))
        for stage in ("milestones", "drawing"):
            self.assertEqual(merged.budget_for("management"), 1500, stage)
            self.assertNotIn(stage, merged.task_budget_s)

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {"max_duty_dispatches": None}})
        unlimited = agents_config.resolve(self.root).supervisor
        self.assertIsNone(unlimited.max_duty_dispatches)
        self.assertEqual(unlimited.on_breaker, "continue")
        self.assertEqual(unlimited.budget_for("management"), 1200)

        from datetime import datetime, timezone
        from codist import supervisor_budget
        fixed_now = datetime(2026, 11, 25, 10, 0, 0, tzinfo=timezone.utc)
        for stage in ("milestones", "drawing"):
            stage_root = self.root / f"stage-{stage}"
            stage_root.mkdir()
            budget = supervisor_budget.SupervisorBudget(stage_root, merged, now_fn=lambda: fixed_now)
            run_state = budget.begin_run(
                dispatch_id=f"D-{stage}", run_id=f"R-{stage}", target="DRW-0001/T01",
                worker_type="management", started_at=fixed_now.isoformat(), timeout_s=3600,
            )
            self.assertEqual(run_state.base_budget_s, 1500, stage)
            self.assertEqual(run_state.effective_budget_s, 1500, stage)
            self.assertEqual(budget.read().duty.max_duty_dispatches, 9)
            self.assertEqual(budget.read().duty.on_breaker, "continue")
        code_root = self.root / "stage-code"
        code_root.mkdir()
        code_budget = supervisor_budget.SupervisorBudget(code_root, merged, now_fn=lambda: fixed_now)
        code_state = code_budget.begin_run(
            dispatch_id="D-code", run_id="R-code", target="DRW-0001/T02",
            worker_type="code", started_at=fixed_now.isoformat(), timeout_s=3600,
        )
        self.assertEqual(code_state.base_budget_s, 600)
        unlim_root = self.root / "stage-unlimited"
        unlim_root.mkdir()
        unlimited_budget = supervisor_budget.SupervisorBudget(unlim_root, unlimited, now_fn=lambda: fixed_now)
        self.assertIsNone(unlimited_budget.read().duty.max_duty_dispatches)

        self.write_json(self.root / ".codist" / "agents.json", {})
        self.write_json(self.home / "agents.json", {"max_self_review_rounds": 4})
        old = agents_config.resolve(self.root)
        old_digest = old.config_digest
        self.assertEqual(old_digest, "22b00b7b31865e11df0182b888becf81695c798d65a8b83b56426d2746161313")
        self.assertFalse(old.supervisor.present)
        self.assertEqual(dict(old.supervisor.task_budget_s), {
            "default": 1800, "requirements": 1800, "arch": 1800,
            "management": 1800, "code": 1800,
        })
        self.assertEqual((old.supervisor.max_duty_dispatches, old.supervisor.on_breaker,
                          old.supervisor.stall_timeout_s, old.supervisor.tick_s, old.supervisor.heartbeat_s),
                         (None, "pause", 300, 2, 5))
        self.write_json(self.home / "agents.json", global_data)
        self.assertNotEqual(agents_config.resolve(self.root).config_digest, old_digest)
        self.write_json(self.home / "agents.json", {"max_self_review_rounds": 4})
        self.assertEqual(agents_config.resolve(self.root).config_digest, old_digest)
        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {}})
        empty = agents_config.resolve(self.root)
        self.assertTrue(empty.supervisor.present)
        self.assertEqual(empty.supervisor.view(), old.supervisor.view())
        self.assertNotEqual(empty.config_digest, old_digest)
        self.write_json(self.root / ".codist" / "agents.json", {})
        self.assertEqual(agents_config.resolve(self.root).config_digest, old_digest)

    def test_supervisor_section_roundtrip(self) -> None:
        return self.test_supervisor_section_roundtrip_and_worker_type_axis()

    def test_invalid_supervisor_section_rejected(self) -> None:
        config_file = self.home / "agents.json"
        bad = (
            {"task_budget_s": 0},
            {"task_budget_s": -1},
            {"task_budget_s": {"default": 0}},
            {"task_budget_s": {"management": -1}},
            {"task_budget_s": {"bogus": 10}},
            {"max_duty_dispatches": 0},
            {"on_breaker": "halt"},
            {"stall_timeout_s": 0},
            {"tick_s": 0},
            {"heartbeat_s": 0},
            {"unknown_key": 1},
        )
        for section in bad:
            with self.subTest(section=section):
                self.write_json(config_file, {"supervisor": section})
                before = (config_file.read_bytes(), config_file.stat().st_mtime_ns)
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertTrue(rejected.exception.path.startswith("global/supervisor"), rejected.exception)
                self.assertEqual((config_file.read_bytes(), config_file.stat().st_mtime_ns), before)
                code, output, error = self.cli("validate", "--root", str(self.root))
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_FIELD_OUT_OF_RANGE:"), error)
                code, output, error = self.cli(
                    "write", "--scope", "global", "--root", str(self.root),
                    stdin=json.dumps({"supervisor": section}),
                )
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_FIELD_OUT_OF_RANGE:"), error)
                self.assertEqual((config_file.read_bytes(), config_file.stat().st_mtime_ns), before)

        for section in ({"task_budget_s": True}, {"task_budget_s": "3"},
                        {"task_budget_s": 2.5}, {"task_budget_s": []},
                        {"max_duty_dispatches": "7"}, {"stall_timeout_s": True}):
            with self.subTest(section=section):
                self.write_json(config_file, {"supervisor": section})
                with self.assertRaises(agents_config.ConfigError) as rejected:
                    agents_config.resolve(self.root)
                self.assertEqual(rejected.exception.code, "E_TYPE_MISMATCH")
                code, output, error = self.cli("validate", "--root", str(self.root))
                self.assertEqual((code, output), (2, ""))
                self.assertTrue(error.startswith("E_TYPE_MISMATCH:"), error)


class SupervisorCli(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in (*supervisor_lease.ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.write_json(self.home / "agents.json", {"supervisor": {
            "task_budget_s": 900, "max_duty_dispatches": 3, "on_breaker": "pause",
        }})

    @staticmethod
    def write_json(path: Path, data: object) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def snapshot(self) -> dict[str, tuple[bool, bytes]]:
        return {path.relative_to(self.root).as_posix(): (path.is_dir(), path.read_bytes() if path.is_file() else b"")
                for path in self.root.rglob("*")}

    def test_unknown_subcommand_rejected(self) -> None:
        from codist import supervisor

        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.root)
        before = self.snapshot()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["bogus"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("E_FIELD_OUT_OF_RANGE", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root)])
        self.assertEqual(code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["supervisor"], agents_config.resolve(self.root).supervisor.view())
        self.assertEqual(payload["supervisor"]["task_budget_s"]["default"], 900)
        self.assertEqual(payload["supervisor"]["max_duty_dispatches"], 3)
        self.assertEqual(payload["config_digest"], agents_config.resolve(self.root).config_digest)
        self.assertEqual(self.snapshot(), before)

        for command in ("queue", "wait", "intervene"):
            with self.subTest(command=command):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main([command, "--root", str(self.root)] if command == "wait" else [command])
                self.assertEqual(code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("--timeout-s" if command == "wait" else "not implemented", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--root"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        for bad_argv in (["check-config", "--he"], ["run", "--he"]):
            with self.subTest(argv=bad_argv):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main(bad_argv)
                self.assertEqual(code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("E_FIELD_OUT_OF_RANGE", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)

        from codist import doctor
        parser = doctor._capture_parser("codist.supervisor", ["check-config", "--json"])
        self.assertIsNotNone(parser)
        assert parser is not None
        _known, extras = parser.parse_known_args(["check-config", "--json"])
        self.assertEqual(extras, [])
        help_parser = doctor._capture_parser("codist.supervisor", ["--help"])
        self.assertIsNotNone(help_parser)
        for argv in (["--help"], ["check-config", "--help"]):
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = supervisor.main(argv)
            self.assertEqual(code, 0)
            self.assertTrue(stdout.getvalue().strip())
            self.assertEqual(stderr.getvalue(), "")

        self.write_json(self.home / "agents.json", {"supervisor": {"on_breaker": "halt"}})
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root)])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        document = DOC.read_text(encoding="utf-8")
        rows = {match.group(1): match.groups()[1:]
                for line in document.splitlines() if (match := ROW.match(line))}
        for name in NEW_CODES:
            with self.subTest(code=name):
                spec = codes.OTHER_CODES[name]
                self.assertEqual(spec["group"], "9.9 机器督导")
                self.assertEqual(spec["owner"], "T01")
                self.assertTrue(spec["fix"].strip())
                self.assertEqual(rows[name], (spec["group"], spec["fix"], spec["owner"]))
                self.assertEqual(terminal_rows()[name], spec)

    def test_check_config_uses_project_root_from_nested_directory(self) -> None:
        from codist import supervisor

        (self.root / ".git").mkdir()
        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {
            "task_budget_s": {"management": 1500, "code": 600}, "max_duty_dispatches": 5,
        }})
        nested = self.root / "nested" / "launch"
        nested.mkdir(parents=True)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(nested)
        expected = agents_config.resolve(self.root).supervisor.view()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json"])
        self.assertEqual(code, 0, stderr.getvalue())
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["supervisor"], expected)
        self.assertEqual(payload["supervisor"]["task_budget_s"]["default"], 900)
        self.assertEqual(payload["supervisor"]["task_budget_s"]["management"], 1500)
        self.assertEqual(payload["supervisor"]["max_duty_dispatches"], 5)
        self.assertEqual(payload["config_digest"], agents_config.resolve(self.root).config_digest)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = config.main(["read"])
        self.assertEqual(code, 0, stderr.getvalue())
        self.assertEqual(json.loads(stdout.getvalue())["supervisor"], expected)

        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json", "--root", str(self.root / "missing")])
        self.assertEqual(code, 2)
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())

        self.write_json(self.root / ".codist" / "agents.json", {"supervisor": {"on_breaker": "halt"}})
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["check-config", "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(stdout.getvalue(), "")
        self.assertTrue(stderr.getvalue().startswith("E_FIELD_OUT_OF_RANGE:"), stderr.getvalue())


class SoftBudget(unittest.TestCase):
    _WORKER_SCRIPT = (
        "import os, sys, time\n"
        "from pathlib import Path\n"
        "ready, release, done = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])\n"
        "ready.write_text(str(os.getpid()), encoding='utf-8')\n"
        "while not release.exists():\n"
        "    time.sleep(0.02)\n"
        "done.write_text('finished', encoding='utf-8')\n"
    )

    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in (*supervisor_lease.ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.home.mkdir(parents=True, exist_ok=True)
        (self.home / "agents.json").write_text(
            json.dumps({"supervisor": {"task_budget_s": {"default": 60, "code": 60}}}),
            encoding="utf-8",
        )
        self._leases: dict[Path, dict[str, str]] = {}

    def _lease_env(self, root: Path) -> dict[str, str]:
        from datetime import datetime, timezone
        from codist import supervisor

        key = root.resolve()
        if key not in self._leases:
            now = datetime(2026, 11, 25, 10, 0, 0, tzinfo=timezone.utc)
            lease = supervisor.SupervisorLeaseGuard(key, codist_home=self.home, now_fn=lambda: now).bind(
                f"budget-soft-{len(self._leases) + 1}", now=now,
            )
            self._leases[key] = {
                "CODIST_SUPERVISOR_ROLE": "supervisor",
                "CODIST_SUPERVISOR_SESSION_ID": lease.session_id,
                "CODIST_SUPERVISOR_EPOCH": str(lease.epoch),
                "CODIST_SUPERVISOR_LEASE_KEY": lease.lease_key,
            }
        return self._leases[key]

    def _spawn_worker(self, name: str, *, timeout: int = 30):
        import sys
        from concurrent.futures import ThreadPoolExecutor
        from codist import process_tree

        work_dir = self.root / "run" / f"proc-{name}"
        work_dir.mkdir(parents=True, exist_ok=True)
        script = work_dir / "worker_stub.py"
        script.write_text(self._WORKER_SCRIPT, encoding="utf-8")
        prompt_file = work_dir / "prompt.txt"
        prompt_file.write_bytes(b"offline")
        ready, release, done = work_dir / "ready.pid", work_dir / "release.flag", work_dir / "done.flag"
        control = process_tree.TreeControl()
        pool = self.enterContext(ThreadPoolExecutor(max_workers=1))
        future = pool.submit(
            control.runner,
            (sys.executable, str(script), str(ready), str(release), str(done)),
            cwd=self.root, prompt_file=prompt_file,
            stdout=work_dir / "stdout.log", stderr=work_dir / "stderr.log", timeout=timeout,
        )
        self.addCleanup(control.cancel)
        import time
        deadline = time.monotonic() + 5.0
        while not ready.exists() or not ready.read_text(encoding="utf-8").strip():
            self.assertLess(time.monotonic(), deadline, "worker stub failed to start")
            self.assertFalse(future.done(), "worker stub exited prematurely")
            time.sleep(0.02)
        pid = int(ready.read_text(encoding="utf-8").strip())
        return control, future, pid, release, done

    def _intervene_cli(self, *argv: str) -> tuple[int, str, str]:
        from codist import supervisor

        target_root = self.root
        for idx, token in enumerate(argv[:-1]):
            if token == "--root":
                target_root = Path(argv[idx + 1])
                break
        lease_env = self._lease_env(target_root) if target_root.is_dir() else {}
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, lease_env), redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(["intervene", *argv])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_kill_and_extend(self) -> None:
        from dataclasses import asdict
        from datetime import datetime, timedelta, timezone
        from codist import process_tree, supervisor, supervisor_budget, supervisor_loop, supervisor_wake, worker_status

        t0 = datetime(2026, 11, 25, 10, 0, 0, tzinfo=timezone.utc)
        now = [t0]
        cfg = agents_config.resolve(self.root).supervisor
        budget = supervisor_budget.SupervisorBudget(self.root, cfg, now_fn=lambda: now[0])

        # --- Part A: reach task_budget_s -> worker stays alive -> wake packet -> intervene --action kill ---
        run_id_a, did_a = "run-kill-01", "D-kill-01"
        run_dir_a = self.root / "run" / run_id_a
        tracker_a = worker_status.WorkerRunStatus(
            run_dir_a, run_id=run_id_a, task_id="DRW-0025/T06", worker_type="code",
            channel="local", model="fake", now=lambda: now[0],
        )
        tracker_a.set_phase(worker_status.Phase.EXECUTION, self_review_round=1)
        tracker_a.append(b"step-1: analyzing\nstep-2: thinking loop without edits\n")

        control_a, future_a, pid_a, _release_a, _done_a = self._spawn_worker("kill")
        budget.begin_run(
            dispatch_id=did_a, run_id=run_id_a, target="DRW-0025/T06",
            worker_type="code", started_at=t0.isoformat(), timeout_s=300, grace_s=60, now=t0,
        )
        with supervisor.bind_control(self.root, did_a, control_a, wait_reclaimed=lambda: future_a.result(timeout=5)):
            now[0] = t0 + timedelta(seconds=59)
            early = budget.evaluate(now=now[0])
            self.assertEqual((early.action, early.reclaim), ("continue", False))

            now[0] = t0 + timedelta(seconds=60)
            live_status_a = asdict(worker_status.read_status(run_dir_a))
            live_stream_a = (run_dir_a / "stream.log").read_bytes()
            hit = budget.evaluate(
                now=now[0], status_snapshot=live_status_a, stream_bytes=live_stream_a,
                evidence_paths=(f"run/{run_id_a}/status.json", f"run/{run_id_a}/stream.log"),
            )
            self.assertEqual((hit.action, hit.reclaim), ("wake", False))
            self.assertIsNotNone(hit.state.wake_id)
            # AC-202/c2 critical invariant: reaching task_budget_s MUST NOT kill the worker process.
            self.assertFalse(control_a.cancelled.is_set())
            self.assertFalse(future_a.done())
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid_a), "alive")

            packet = supervisor_wake.wait(self.root, timeout_s=1)
            self.assertIsNotNone(packet)
            assert packet is not None
            self.assertEqual(packet["trigger"], "soft_budget")
            self.assertEqual(packet["actions"], ["kill", "extend"])
            self.assertEqual(packet["dispatch_id"], did_a)
            self.assertEqual(packet["wake_id"], hit.state.wake_id)
            self.assertEqual(packet["status"]["phase"], "execution")
            self.assertEqual(packet["status"]["self_review_round"], 1)
            self.assertGreater(packet["status"]["stream_bytes"], 0)
            self.assertIn("thinking loop without edits", packet["stream_tail"])
            self.assertEqual(packet["evidence"], [f"run/{run_id_a}/status.json", f"run/{run_id_a}/stream.log"])

            code, out, err = self._intervene_cli(
                "--action", "kill", "--dispatch-id", did_a, "--wake-id", str(hit.state.wake_id),
                "--idempotency-key", "idem-kill-1", "--root", str(self.root), "--json",
            )
            self.assertEqual((code, err), (0, ""))
            payload = json.loads(out)
            self.assertTrue(payload["ok"])
            self.assertEqual(payload["action"], "kill")
            self.assertTrue(payload["reclaim"])
            self.assertTrue(payload["reclaimed_live"])
            self.assertEqual(payload["status"], "killed")
            self.assertTrue(control_a.cancelled.is_set())
            proc_res = future_a.result(timeout=5)
            self.assertTrue(proc_res.timed_out)
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid_a), "dead")
            # Terminal killed state must NOT be overwritten by complete_run.
            with self.assertRaises(supervisor_budget.BudgetError) as term_err:
                budget.complete_run(dispatch_id=did_a, now=now[0])
            self.assertEqual(term_err.exception.code, "E_SUPERVISOR_BUDGET_ACTION")

        # --- Part B: reach task_budget_s -> worker stays alive -> intervene --action extend -> runs to exit 0 ---
        t1 = t0 + timedelta(minutes=10)
        now[0] = t1
        run_id_b, did_b = "run-extend-02", "D-extend-02"
        run_dir_b = self.root / "run" / run_id_b
        tracker_b = worker_status.WorkerRunStatus(
            run_dir_b, run_id=run_id_b, task_id="DRW-0025/T06", worker_type="code",
            channel="local", model="fake", now=lambda: now[0],
        )
        tracker_b.set_phase(worker_status.Phase.EXECUTION, self_review_round=0)
        tracker_b.append(b"x" * 5000 + b"\nfinal-line: writing tests\n")

        control_b, future_b, pid_b, release_b, done_b = self._spawn_worker("extend")
        budget.begin_run(
            dispatch_id=did_b, run_id=run_id_b, target="DRW-0025/T06",
            worker_type="code", started_at=t1.isoformat(), timeout_s=300, grace_s=60, now=t1,
        )
        with supervisor.bind_control(self.root, did_b, control_b, wait_reclaimed=lambda: future_b.result(timeout=5)):
            now[0] = t1 + timedelta(seconds=60)
            live_status_b = asdict(worker_status.read_status(run_dir_b))
            live_stream_b = (run_dir_b / "stream.log").read_bytes()
            hit_b = budget.evaluate(
                now=now[0], status_snapshot=live_status_b, stream_bytes=live_stream_b,
                evidence_paths=(f"run/{run_id_b}/status.json", f"run/{run_id_b}/stream.log"),
            )
            self.assertEqual((hit_b.action, hit_b.reclaim), ("wake", False))
            self.assertTrue(hit_b.wake_packet is not None and hit_b.wake_packet["stream_tail_truncated"])
            self.assertIn("final-line: writing tests", hit_b.wake_packet["stream_tail"])
            # AC-202/c2 critical invariant: process stays alive at soft budget watermark.
            self.assertFalse(control_b.cancelled.is_set())
            self.assertFalse(future_b.done())
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid_b), "alive")

            code, out, err = self._intervene_cli(
                "--action", "extend", "--extra-seconds", "45", "--dispatch-id", did_b,
                "--wake-id", str(hit_b.state.wake_id), "--idempotency-key", "idem-ext-1",
                "--root", str(self.root), "--json",
            )
            self.assertEqual((code, err), (0, ""))
            payload_b = json.loads(out)
            self.assertTrue(payload_b["ok"])
            self.assertEqual(payload_b["action"], "extend")
            self.assertFalse(payload_b["reclaim"])
            self.assertEqual((payload_b["base_budget_s"], payload_b["extra_seconds"], payload_b["effective_budget_s"]), (60, 45, 105))
            self.assertEqual(payload_b["extensions"], 1)
            self.assertEqual(payload_b["status"], "running")
            self.assertFalse((self.root / supervisor_budget.WAKE_PATH).exists())
            self.assertFalse(control_b.cancelled.is_set())
            self.assertFalse(future_b.done())
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid_b), "alive")

            # Replaying the same extend idempotency-key must NOT double-add extra_seconds.
            code_dup, out_dup, err_dup = self._intervene_cli(
                "--action", "extend", "--extra-seconds", "45", "--dispatch-id", did_b,
                "--wake-id", str(hit_b.state.wake_id), "--idempotency-key", "idem-ext-1",
                "--root", str(self.root), "--json",
            )
            self.assertEqual((code_dup, err_dup), (0, ""))
            dup_payload = json.loads(out_dup)
            self.assertTrue(dup_payload["replayed"])
            self.assertEqual(dup_payload["effective_budget_s"], 105)

            now[0] = t1 + timedelta(seconds=104)
            still_ok = budget.evaluate(now=now[0])
            self.assertEqual((still_ok.action, still_ok.reclaim), ("continue", False))

            now[0] = t1 + timedelta(seconds=105)
            hit_again = budget.evaluate(now=now[0], status_snapshot=live_status_b, stream_bytes=b"wrapping up\n")
            self.assertEqual((hit_again.action, hit_again.reclaim), ("wake", False))
            self.assertFalse(control_b.cancelled.is_set())
            self.assertFalse(future_b.done())

            code, out, err = self._intervene_cli(
                "--action", "extend", "--extra-seconds", "30", "--dispatch-id", did_b,
                "--wake-id", str(hit_again.state.wake_id), "--idempotency-key", "idem-ext-2",
                "--root", str(self.root), "--json",
            )
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(json.loads(out)["effective_budget_s"], 135)
            now[0] = t1 + timedelta(seconds=120)
            self.assertEqual(budget.evaluate(now=now[0]).action, "continue")

            release_b.write_text("go", encoding="utf-8")
            proc_res_b = future_b.result(timeout=5)
            self.assertEqual((proc_res_b.exit_code, proc_res_b.timed_out), (0, False))
            self.assertTrue(done_b.is_file())
            completed = budget.complete_run(dispatch_id=did_b, now=now[0])
            self.assertEqual(completed.status, "completed")

        # --- Part C: unbound/independent CLI & bound-without-waiter kill must NOT falsely report ok ---
        t2 = t0 + timedelta(minutes=20)
        now[0] = t2
        control_c, future_c, pid_c, _rel_c, _done_c = self._spawn_worker("kill-unbound")
        budget.begin_run(
            dispatch_id="D-unbound-kill", run_id="R-unbound-kill", target="DRW-0025/T06",
            worker_type="code", started_at=t2.isoformat(), timeout_s=300, grace_s=60, now=t2,
        )
        now[0] = t2 + timedelta(seconds=60)
        wake_c = budget.evaluate(now=now[0])
        self.assertEqual(wake_c.action, "wake")
        # Even if bound WITHOUT wait_reclaimed or with wait_reclaimed returning False/None/TimeoutError (P1-5),
        # cancel() alone must NOT falsely confirm killed.
        for bad_waiter in (None, lambda: False, lambda: None, lambda: (_ for _ in ()).throw(TimeoutError())):
            with supervisor.bind_control(self.root, "D-unbound-kill", process_tree.TreeControl(), wait_reclaimed=bad_waiter):
                code_u, out_u, err_u = self._intervene_cli(
                    "--action", "kill", "--dispatch-id", "D-unbound-kill",
                    "--wake-id", str(wake_c.state.wake_id), "--idempotency-key", "idem-kill-u1",
                    "--wait-timeout-s", "1", "--root", str(self.root),
                )
            self.assertEqual((code_u, out_u), (2, ""))
            self.assertTrue(err_u.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err_u)
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid_c), "alive")
            self.assertNotEqual(budget.read().active.status, "killed")
        # P1-6: while pending_action=="kill", extend MUST be rejected and MUST NOT clear pending_action!
        code_ext_while_kill, _, err_ext_while_kill = self._intervene_cli(
            "--action", "extend", "--extra-seconds", "30", "--dispatch-id", "D-unbound-kill",
            "--wake-id", str(wake_c.state.wake_id), "--idempotency-key", "idem-ext-blocked",
            "--root", str(self.root),
        )
        self.assertEqual(code_ext_while_kill, 2)
        self.assertTrue(err_ext_while_kill.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err_ext_while_kill)
        self.assertEqual(budget.read().active.pending_action, "kill")
        # Coordinator observes kill_pending -> cancels tree -> confirms killed.
        seen_kill = budget.evaluate(now=now[0])
        self.assertEqual((seen_kill.action, seen_kill.reclaim), ("kill_pending", True))
        control_c.cancel()
        self.assertTrue(future_c.result(timeout=5).timed_out)
        self.assertEqual(budget.confirm_killed("D-unbound-kill", now=now[0]).status, "killed")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid_c), "dead")

        ops_events = [row for row in supervisor_loop.read_ops_logs(self.root) if row["event"] == "supervisor.budget.intervene"]
        self.assertEqual([row["data"]["action"] for row in ops_events], ["kill", "extend", "extend", "extend"])

    def test_unreachable_safety_net_three_states(self) -> None:
        from datetime import datetime, timedelta, timezone
        from codist import supervisor_budget, supervisor_loop

        t0 = datetime(2026, 11, 25, 11, 0, 0, tzinfo=timezone.utc)
        now = [t0]

        # State 1: grace elapsed (35s >= 30s) BUT timeout_s NOT reached (95s < 180s) -> DO NOT reclaim.
        root1 = self.root / "case-grace-only"
        root1.mkdir()
        (self.home / "agents.json").write_text(json.dumps({"supervisor": {"task_budget_s": 60}}), encoding="utf-8")
        budget1 = supervisor_budget.SupervisorBudget(root1, agents_config.resolve(root1).supervisor, now_fn=lambda: now[0])
        control1, future1, pid1, _rel1, _done1 = self._spawn_worker("grace-only")
        budget1.begin_run(
            dispatch_id="D-grace", run_id="R-grace", target="DRW-0025/T06",
            worker_type="code", started_at=t0.isoformat(), timeout_s=180, grace_s=30, now=t0,
        )
        now[0] = t0 + timedelta(seconds=60)
        d_wake1 = budget1.evaluate(now=now[0])
        self.assertEqual((d_wake1.action, d_wake1.reclaim), ("wake", False))
        self.assertFalse(control1.cancelled.is_set())
        self.assertFalse(future1.done())

        for elapsed in (95, 179):
            now[0] = t0 + timedelta(seconds=elapsed)
            d = budget1.evaluate(now=now[0])
            self.assertEqual((d.action, d.reclaim, d.reason), ("awaiting", False, "grace_elapsed_before_timeout"))
            self.assertFalse(control1.cancelled.is_set())
            self.assertFalse(future1.done())
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid1), "alive")

        # State 3 (from State 1): once timeout_s=180 ALSO reached while grace elapsed -> reclaim!
        now[0] = t0 + timedelta(seconds=180)
        d_reclaim1 = budget1.evaluate(now=now[0])
        self.assertEqual((d_reclaim1.action, d_reclaim1.reclaim, d_reclaim1.state.status), ("reclaim_unreachable", True, "reclaimed_unreachable"))
        control1.cancel()
        self.assertTrue(future1.result(timeout=5).timed_out)
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid1), "dead")

        # State 2: timeout_s reached (125s >= 120s) BUT grace NOT elapsed (25s < 60s) -> DO NOT reclaim.
        root2 = self.root / "case-timeout-only"
        root2.mkdir()
        (self.home / "agents.json").write_text(json.dumps({"supervisor": {"task_budget_s": 100}}), encoding="utf-8")
        budget2 = supervisor_budget.SupervisorBudget(root2, agents_config.resolve(root2).supervisor, now_fn=lambda: now[0])
        control2, future2, pid2, _rel2, _done2 = self._spawn_worker("timeout-only")
        now[0] = t0
        budget2.begin_run(
            dispatch_id="D-timeout", run_id="R-timeout", target="DRW-0025/T06",
            worker_type="code", started_at=t0.isoformat(), timeout_s=120, grace_s=60, now=t0,
        )
        now[0] = t0 + timedelta(seconds=100)
        d_wake2 = budget2.evaluate(now=now[0])
        self.assertEqual((d_wake2.action, d_wake2.reclaim), ("wake", False))
        self.assertFalse(control2.cancelled.is_set())
        self.assertFalse(future2.done())

        for elapsed in (125, 159):
            now[0] = t0 + timedelta(seconds=elapsed)
            d = budget2.evaluate(now=now[0])
            self.assertEqual((d.action, d.reclaim, d.reason), ("awaiting", False, "timeout_reached_within_grace"))
            self.assertFalse(control2.cancelled.is_set())
            self.assertFalse(future2.done())
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid2), "alive")

        # State 3 (from State 2): BOTH timeout_s=120 AND grace_s=60 reached (t0+160s) with no response -> reclaim!
        now[0] = t0 + timedelta(seconds=160)
        d_reclaim2 = budget2.evaluate(now=now[0])
        self.assertEqual((d_reclaim2.action, d_reclaim2.reclaim, d_reclaim2.state.status), ("reclaim_unreachable", True, "reclaimed_unreachable"))
        control2.cancel()
        self.assertTrue(future2.result(timeout=5).timed_out)
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid2), "dead")

    def test_invalid_intervene_action_rejected(self) -> None:
        from datetime import datetime, timedelta, timezone
        from codist import process_tree, supervisor, supervisor_budget, supervisor_loop

        t0 = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone.utc)
        cfg = agents_config.resolve(self.root).supervisor
        budget = supervisor_budget.SupervisorBudget(self.root, cfg, now_fn=lambda: t0)
        budget.begin_run(
            dispatch_id="D-active-01", run_id="R-active-01", target="DRW-0025/T06",
            worker_type="code", started_at=t0.isoformat(), timeout_s=300, grace_s=60, now=t0,
        )
        # Intervene on ordinary running run (before soft_budget wake) must be rejected.
        code_r, out_r, err_r = self._intervene_cli(
            "--action", "extend", "--extra-seconds", "10", "--dispatch-id", "D-active-01",
            "--wake-id", "D-active-01:w1", "--idempotency-key", "k-early", "--root", str(self.root),
        )
        self.assertEqual((code_r, out_r), (2, ""))
        self.assertTrue(err_r.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err_r)

        # Unrelated wake_packet.json must NOT be overwritten and must NOT start grace timer.
        wake_file = self.root / supervisor_budget.WAKE_PATH
        unrelated = json.dumps({"schema": "codist/supervisor-wake@1", "trigger": "risk_note", "reason": "keep", "actions": ["inspect"], "evidence": ["ops"]}).encode("utf-8")
        wake_file.write_bytes(unrelated)
        with self.assertRaises(supervisor_budget.BudgetError) as conflict_err:
            budget.evaluate(now=t0 + timedelta(seconds=60))
        self.assertEqual(conflict_err.exception.code, "E_SUPERVISOR_BUDGET_ACTION")
        self.assertEqual(wake_file.read_bytes(), unrelated)
        snap_pending = budget.read().active
        self.assertIsNotNone(snap_pending)
        assert snap_pending is not None
        self.assertEqual(snap_pending.status, "wake_pending")
        self.assertIsNone(snap_pending.wake_requested_at)
        # P1-3: confirm_wake_published must verify matching wake_packet.json exists on disk!
        with self.assertRaises(supervisor_budget.BudgetError) as unpub_err:
            budget.confirm_wake_published(str(snap_pending.wake_id), now=t0 + timedelta(seconds=60))
        self.assertEqual(unpub_err.exception.code, "E_SUPERVISOR_BUDGET_ACTION")
        # P1-4: write_wake refuses to overwrite unrelated packet; wait() rejects duplicate JSON keys!
        with self.assertRaises(supervisor_budget.BudgetError):
            budget.write_wake({"schema": "codist/supervisor-wake@1", "trigger": "other", "reason": "r", "actions": ["a"], "evidence": ["e"]})
        wake_file.write_bytes(b'{"schema":"codist/supervisor-wake@1","trigger":"x","trigger":"y","reason":"r","actions":["a"],"evidence":["e"]}')
        from codist import supervisor_wake
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as dup_key_err:
            supervisor_wake.wait(self.root, timeout_s=1)
        self.assertEqual(dup_key_err.exception.code, supervisor_wake.WAKE_INVALID)
        wake_file.unlink()
        # Next evaluate retries publication and transitions to awaiting_intervention cleanly.
        wake_ok = budget.evaluate(now=t0 + timedelta(seconds=60))
        self.assertEqual(wake_ok.action, "wake")
        active_wid = str(wake_ok.state.wake_id)

        control = process_tree.TreeControl()
        budget_file = self.root / supervisor_budget.BUDGET_PATH
        before = budget_file.read_bytes()

        ids = ("--dispatch-id", "D-active-01", "--wake-id", active_wid, "--idempotency-key", "k-bad")
        bad_argvs = (
            [],
            ["--action", "bogus", *ids, "--root", str(self.root)],
            ["--action", "pause", *ids, "--root", str(self.root)],
            ["--action", "", *ids, "--root", str(self.root)],
            ["--action", "extend", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "0", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "-5", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "abc", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "1.5", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "100000000000000", *ids, "--root", str(self.root)],
            ["--action", "extend", "--extra-seconds", "9" * 5000, *ids, "--root", str(self.root)],
            ["--action", "kill", "--extra-seconds", "10", *ids, "--root", str(self.root)],
            ["--action", "kill", "--extra-seconds", "0", *ids, "--root", str(self.root)],
            # P1-6: missing required identity / idempotency bindings rejected before mutating state
            ["--action", "kill", "--wake-id", active_wid, "--idempotency-key", "k-1", "--root", str(self.root)],
            ["--action", "kill", "--dispatch-id", "D-active-01", "--idempotency-key", "k-1", "--root", str(self.root)],
            ["--action", "kill", "--dispatch-id", "D-active-01", "--wake-id", active_wid, "--root", str(self.root)],
            # P2-3: 400-digit wait-timeout-s rejected BEFORE writing pending_action="kill"!
            ["--action", "kill", *ids, "--wait-timeout-s", "9" * 400, "--root", str(self.root)],
        )
        with supervisor.bind_control(self.root, "D-active-01", control):
            for argv in bad_argvs:
                with self.subTest(argv=argv):
                    code, out, err = self._intervene_cli(*argv)
                    self.assertEqual((code, out), (2, ""))
                    self.assertTrue(err.startswith("E_FIELD_OUT_OF_RANGE:"), err)
                    self.assertEqual(budget_file.read_bytes(), before)
                    self.assertFalse(control.cancelled.is_set())

            for bad_ids in (
                ("--dispatch-id", "D-wrong", "--wake-id", active_wid, "--idempotency-key", "k-w1"),
                ("--dispatch-id", "D-active-01", "--wake-id", "D-active-01:w999", "--idempotency-key", "k-w2"),
            ):
                code, out, err = self._intervene_cli("--action", "kill", *bad_ids, "--root", str(self.root))
                self.assertEqual((code, out), (2, ""))
                self.assertTrue(err.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err)
                self.assertEqual(budget_file.read_bytes(), before)
                self.assertFalse(control.cancelled.is_set())

        # P2-1: handle-bound deletion does NOT delete a concurrently replaced different wake packet!
        with supervisor_budget._pin_dir(self.root, create=True) as pinned:
            assert pinned is not None
            def replace_during_check(raw: bytes) -> bool:
                # Simulate concurrent atomic replacement with an unrelated wake packet while old handle is open.
                supervisor_budget._write_pinned(pinned, "wake_packet.json", {"schema": "codist/supervisor-wake@1", "trigger": "risk_note", "reason": "concurrent", "actions": ["inspect"], "evidence": ["ops"]}, "/run/supervisor/wake_packet.json")
                return supervisor_budget._wake_matches(json.loads(raw.decode("utf-8")), "D-active-01", active_wid)
            supervisor_budget._unlink_if_matches(pinned, "wake_packet.json", "/run/supervisor/wake_packet.json", replace_during_check)
        self.assertTrue(wake_file.is_file())
        self.assertEqual(json.loads(wake_file.read_bytes())["trigger"], "risk_note")
        wake_file.unlink()
        # Restore original wake packet and verify P2-2 crash recovery of pending_clear_wake_id.
        budget.write_wake(wake_ok.wake_packet)
        self.assertTrue(wake_file.is_file())
        with patch.object(supervisor_budget, "_clear_matching_wake", side_effect=OSError("simulated crash before unlink")):
            with self.assertRaises(OSError):
                budget.complete_run(dispatch_id="D-active-01", now=t0 + timedelta(seconds=61))
        self.assertTrue(wake_file.is_file())
        self.assertEqual(budget.read().active.status, "completed")
        self.assertEqual(budget.read().active.pending_clear_wake_id, active_wid)
        # Replaying complete_run (or flush_pending_clear) finishes deleting the matching wake packet!
        self.assertEqual(budget.complete_run(dispatch_id="D-active-01", now=t0 + timedelta(seconds=62)).status, "completed")
        self.assertFalse(wake_file.exists())
        self.assertIsNone(budget.read().active.pending_clear_wake_id)

        for bad_extra in (True, False, 0, -3, 2.5, "0"):
            with self.subTest(bad_extra=bad_extra):
                with self.assertRaises(supervisor_budget.BudgetError) as ctx:
                    supervisor_budget.validate_intervene_args("extend", bad_extra)
                self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")

        idle_root = self.root / "idle"
        idle_root.mkdir()
        code, out, err = self._intervene_cli("--action", "kill", "--dispatch-id", "D-none", "--wake-id", "D-none:w1", "--idempotency-key", "k-none", "--root", str(idle_root))
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err)

        corrupt_root = self.root / "corrupt"
        (corrupt_root / "run" / "supervisor").mkdir(parents=True)
        (corrupt_root / supervisor_budget.BUDGET_PATH).write_text("{not-json", encoding="utf-8")
        code, out, err = self._intervene_cli("--action", "kill", "--dispatch-id", "D-bad", "--wake-id", "D-bad:w1", "--idempotency-key", "k-bad", "--root", str(corrupt_root))
        self.assertEqual((code, out), (2, ""))
        self.assertTrue(err.startswith("E_SUPERVISOR_BUDGET_ACTION:"), err)


class Breaker(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home = base / "home"
        self.root = base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in (*supervisor_lease.ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(channel_adapter._default, "_live_probe", False))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.home.mkdir(parents=True, exist_ok=True)

    def test_pause_and_continue(self) -> None:
        from datetime import datetime, timedelta, timezone
        from codist import supervisor_budget

        t0 = datetime(2026, 11, 25, 13, 0, 0, tzinfo=timezone.utc)
        now = [t0]

        # --- Case 1: on_breaker=pause -> drain in-flight without killing -> write brief -> pause ---
        pause_root = self.root / "pause-mode"
        pause_root.mkdir()
        (self.home / "agents.json").write_text(
            json.dumps({"supervisor": {"max_duty_dispatches": 2, "on_breaker": "pause"}}),
            encoding="utf-8",
        )
        pause_budget = supervisor_budget.SupervisorBudget(
            pause_root, agents_config.resolve(pause_root).supervisor, now_fn=lambda: now[0],
        )
        d1 = pause_budget.record_dispatch(in_flight=True, now=now[0])
        self.assertEqual((d1.action, d1.allow_next_dispatch, d1.tripped, d1.state.dispatches), ("continue", True, False, 1))
        self.assertEqual(pause_budget.on_inflight_settled(now=now[0]).action, "continue")

        now[0] = t0 + timedelta(minutes=1)
        d2 = pause_budget.record_dispatch(in_flight=True, now=now[0], summary={"completed_tasks": 2})
        self.assertEqual((d2.action, d2.allow_next_dispatch, d2.tripped), ("drain_and_pause", False, True))
        self.assertEqual((d2.state.status, d2.state.dispatches, d2.state.breaker_trips), ("draining_to_pause", 2, 1))
        self.assertIsNotNone(d2.brief)
        assert d2.brief is not None
        self.assertTrue(d2.brief["in_flight_draining"])
        self.assertFalse(pause_budget.can_dispatch())

        with self.assertRaises(supervisor_budget.BudgetError) as rejected:
            pause_budget.record_dispatch(in_flight=True, now=now[0])
        self.assertEqual(rejected.exception.code, "E_SUPERVISOR_BUDGET_ACTION")

        now[0] = t0 + timedelta(minutes=2)
        settled = pause_budget.on_inflight_settled(now=now[0], summary={"completed_tasks": 2})
        self.assertEqual((settled.action, settled.allow_next_dispatch, settled.state.status), ("pause", False, "paused"))
        self.assertEqual(settled.state.breaker_trips, 1)
        self.assertIsNotNone(settled.brief)
        assert settled.brief is not None
        self.assertEqual((settled.brief["mode"], settled.brief["in_flight_draining"]), ("pause", False))
        md = supervisor_budget.render_breaker_brief(settled.brief)
        self.assertLessEqual(len(md.splitlines()), 30)
        self.assertNotIn(str(pause_root), md)

        reloaded = supervisor_budget.SupervisorBudget(
            pause_root, agents_config.resolve(pause_root).supervisor, now_fn=lambda: now[0],
        ).read()
        self.assertEqual((reloaded.duty.status, reloaded.duty.dispatches, reloaded.duty.breaker_trips), ("paused", 2, 1))
        resumed = pause_budget.resume_duty(now=now[0])
        self.assertEqual((resumed.status, resumed.dispatches), ("running", 0))
        self.assertTrue(pause_budget.can_dispatch())

        # --- Case 2: on_breaker=continue -> write brief, reset counter to 0, continue without repeated tripping ---
        cont_root = self.root / "continue-mode"
        cont_root.mkdir()
        (self.home / "agents.json").write_text(
            json.dumps({"supervisor": {"max_duty_dispatches": 2, "on_breaker": "continue"}}),
            encoding="utf-8",
        )
        cont_budget = supervisor_budget.SupervisorBudget(
            cont_root, agents_config.resolve(cont_root).supervisor, now_fn=lambda: now[0],
        )
        c1 = cont_budget.record_dispatch(in_flight=True, now=now[0])
        self.assertEqual((c1.action, c1.allow_next_dispatch, c1.tripped, c1.state.dispatches), ("continue", True, False, 1))

        now[0] = t0 + timedelta(minutes=3)
        c2 = cont_budget.record_dispatch(in_flight=True, now=now[0], summary={"completed_tasks": 2})
        self.assertEqual((c2.action, c2.allow_next_dispatch, c2.tripped), ("reset_and_continue", True, True))
        self.assertEqual((c2.state.status, c2.state.dispatches, c2.state.breaker_trips), ("running", 0, 1))
        self.assertIsNotNone(c2.brief)
        assert c2.brief is not None
        self.assertEqual((c2.brief["mode"], c2.brief["dispatches"], c2.brief["reset_to"]), ("continue", 2, 0))
        self.assertTrue(cont_budget.can_dispatch())
        self.assertEqual(cont_budget.on_inflight_settled(now=now[0]).action, "continue")

        # Next dispatch starts from 0 -> 1, must NOT trip again immediately!
        now[0] = t0 + timedelta(minutes=4)
        c3 = cont_budget.record_dispatch(in_flight=True, now=now[0])
        self.assertEqual((c3.action, c3.tripped, c3.state.dispatches, c3.state.breaker_trips), ("continue", False, 1, 1))
        now[0] = t0 + timedelta(minutes=5)
        c4 = cont_budget.record_dispatch(in_flight=True, now=now[0])
        self.assertEqual((c4.action, c4.tripped, c4.state.dispatches, c4.state.breaker_trips), ("reset_and_continue", True, 0, 2))

        # --- Case 3: max_duty_dispatches=None -> unlimited, never trips ---
        unlim_root = self.root / "unlimited-mode"
        unlim_root.mkdir()
        (self.home / "agents.json").write_text(
            json.dumps({"supervisor": {"max_duty_dispatches": None, "on_breaker": "pause"}}),
            encoding="utf-8",
        )
        unlim_budget = supervisor_budget.SupervisorBudget(
            unlim_root, agents_config.resolve(unlim_root).supervisor, now_fn=lambda: now[0],
        )
        for idx in range(1, 6):
            dec = unlim_budget.record_dispatch(in_flight=False, now=now[0])
            self.assertEqual((dec.action, dec.allow_next_dispatch, dec.tripped, dec.state.dispatches), ("continue", True, False, idx))

    def test_daemon_duty_breaker_pause_and_continue(self) -> None:
        from datetime import timedelta
        from codist import channel_adapter, supervisor_budget, supervisor_loop, supervisor_wake
        from tests import test_supervisor_wake as wake_tests

        def make_three_task_fixture():
            fx = wake_tests.DirectDispatch()
            self.addCleanup(fx.doCleanups)
            fx.setUp()
            write_doc = fx.fixture.document

            def document(relative, fence, block):
                if fence == "codist-drawing":
                    first, second, *_ = block["tasks"]
                    first["steps"] = [{"run": wake_tests.GATE}]
                    second.update(traces=first["traces"], declarations=first["declarations"], steps=[{"run": wake_tests.GATE}])
                    third = json.loads(json.dumps(second))
                    third["task_id"] = "T03"
                    third["title"] = "Third task"
                    third["depends_on"] = ["T02"]
                    block["tasks"] = [first, second, third]
                return write_doc(relative, fence, block)

            with patch.object(fx.fixture, "document", side_effect=document):
                fx.fixture.code_fixture()
            fx.root, fx.store, fx.now = fx.fixture.root, fx.fixture.ledger, wake_tests.NOW
            fx.configure_review()
            return fx

        def publish_for_current(fx, group, request):
            did = next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines() if line.startswith("Dispatch ID: "))
            req = next(row for row in reversed(fx.events("dispatch.requested")) if row["payload"]["dispatch_id"] == did)
            target = req["payload"]["target"]
            old_target = wake_tests.TARGET
            with patch.object(wake_tests, "TARGET", target):
                return fx.publish_fake_review(group, request)

        # --- Subtest A: on_breaker=pause (max_duty_dispatches=1) ---
        fx_pause = make_three_task_fixture()
        cfg_data = json.loads(fx_pause.fixture.home.joinpath("agents.json").read_bytes())
        fx_pause.fixture.put("isolated-home/agents.json", cfg_data | {"supervisor": {"max_duty_dispatches": 1, "on_breaker": "pause"}})
        fx_pause.service()
        with patch.object(channel_adapter, "execute", side_effect=lambda g, r: publish_for_current(fx_pause, g, r)):
            self.assertEqual(fx_pause.tick()["action"], "dispatch")
            duty_draining = fx_pause.wake.budget.read().duty
            self.assertEqual((duty_draining.status, duty_draining.dispatches, duty_draining.breaker_trips), ("draining_to_pause", 1, 1))
            brief_file = fx_pause.root / supervisor_budget.BRIEF_PATH
            self.assertTrue(brief_file.is_file())
            self.assertIn("收尾中", brief_file.read_text(encoding="utf-8"))
            self.assertFalse(fx_pause.wake.active.control.cancelled.is_set())
            fx_pause.wake.active.future.result(timeout=10)
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(fx_pause.tick()["action"], action)
            duty_paused = fx_pause.wake.budget.read().duty
            self.assertEqual((duty_paused.status, duty_paused.dispatches, duty_paused.breaker_trips), ("paused", 1, 1))
            self.assertIn("已收尾", brief_file.read_text(encoding="utf-8"))
            self.assertFalse(fx_pause.wake.budget.can_dispatch())
            paused_res = fx_pause.tick()
            self.assertEqual((paused_res["action"], paused_res["trigger"]), ("wake", "duty_breaker"))
            self.assertIsNotNone(fx_pause.wake.loop._stop_cause)
            wake_pkt = fx_pause.pull()
            self.assertEqual(wake_pkt["trigger"], "duty_breaker")
            self.assertIn(supervisor_budget.BRIEF_PATH.as_posix(), wake_pkt["evidence"])
            self.assertEqual(len(fx_pause.events("dispatch.requested")), 1)
            ops = [row["event"] for row in supervisor_loop.read_ops_logs(fx_pause.root)]
            self.assertIn("supervisor.duty.breaker_tripped", ops)
            self.assertIn("supervisor.duty.breaker_paused", ops)
            # After operator resumes duty and clears wake packet, T02 activates and dispatches cleanly.
            fx_pause.wake.budget.resume_duty(now=fx_pause.now + timedelta(seconds=1))
            (fx_pause.root / supervisor_wake.WAKE_PATH).unlink()
            fx_pause.wake.loop._stop_cause = None
            self.assertEqual(fx_pause.tick()["action"], "activate_task")
            self.assertEqual(fx_pause.tick()["action"], "dispatch")
            fx_pause.wake.active.future.result(timeout=10)
            self.assertEqual(len(fx_pause.events("dispatch.requested")), 2)

        # --- Subtest B: on_breaker=continue (max_duty_dispatches=2) across 3 tasks ---
        fx_cont = make_three_task_fixture()
        cfg_data2 = json.loads(fx_cont.fixture.home.joinpath("agents.json").read_bytes())
        fx_cont.fixture.put("isolated-home/agents.json", cfg_data2 | {"supervisor": {"max_duty_dispatches": 2, "on_breaker": "continue"}})
        fx_cont.service()
        with patch.object(channel_adapter, "execute", side_effect=lambda g, r: publish_for_current(fx_cont, g, r)):
            # Task 1: dispatches -> 1 (not tripped)
            self.assertEqual(fx_cont.tick()["action"], "dispatch")
            fx_cont.wake.active.future.result(timeout=10)
            self.assertEqual((fx_cont.wake.budget.read().duty.dispatches, fx_cont.wake.budget.read().duty.breaker_trips), (1, 0))
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(fx_cont.tick()["action"], action)
            # Task 2: dispatches -> hits 2 -> write brief, reset to 0, continue without wake_packet
            self.assertEqual(fx_cont.tick()["action"], "activate_task")
            self.assertEqual(fx_cont.tick()["action"], "dispatch")
            fx_cont.wake.active.future.result(timeout=10)
            duty2 = fx_cont.wake.budget.read().duty
            self.assertEqual((duty2.status, duty2.dispatches, duty2.breaker_trips), ("running", 0, 1))
            self.assertFalse((fx_cont.root / supervisor_wake.WAKE_PATH).exists())
            brief_cont = fx_cont.root / supervisor_budget.BRIEF_PATH
            self.assertTrue(brief_cont.is_file())
            self.assertIn("计数重置：0", brief_cont.read_text(encoding="utf-8"))
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(fx_cont.tick()["action"], action)
            # Task 3: dispatches -> 1 (NOT re-tripped!), no wake_packet
            self.assertEqual(fx_cont.tick()["action"], "activate_task")
            self.assertEqual(fx_cont.tick()["action"], "dispatch")
            fx_cont.wake.active.future.result(timeout=10)
            duty3 = fx_cont.wake.budget.read().duty
            self.assertEqual((duty3.status, duty3.dispatches, duty3.breaker_trips), ("running", 1, 1))
            self.assertFalse((fx_cont.root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(len(fx_cont.events("dispatch.requested")), 3)
            self.assertIn("supervisor.duty.breaker_continued", [row["event"] for row in supervisor_loop.read_ops_logs(fx_cont.root)])


class DaemonClosedLoop(unittest.TestCase):
    _LIVE_STUB = (
        "import os, sys, time\n"
        "from pathlib import Path\n"
        "ready, release, msg = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]\n"
        "ready.write_text(str(os.getpid()), encoding='utf-8')\n"
        "print(msg, flush=True)\n"
        "while not release.exists():\n"
        "    time.sleep(0.02)\n"
        "print('worker-exiting-cleanly', flush=True)\n"
    )

    def setUp(self) -> None:
        self.enterContext(patch.dict(os.environ, {}, clear=False))
        for key in (*supervisor_lease.ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(channel_adapter._default, "_live_probe", False))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def _setup_live_daemon(self, *, task_budget_s, timeout_s: int, grace_s: int, stall_timeout_s: int = 300, msg: str = "step-1: working past soft budget"):
        import sys
        from codist import agents_config, supervisor_loop, supervisor_wake, worker
        from codist import next as next_route
        from tests import test_supervisor_wake as wake_tests

        fx = wake_tests.DirectDispatch()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        fx.configure_review()
        stub_dir = fx.root / "run" / "stub"
        stub_dir.mkdir(parents=True, exist_ok=True)
        script = stub_dir / "live_worker.py"
        script.write_text(self._LIVE_STUB, encoding="utf-8")
        ready, release = stub_dir / "ready.pid", stub_dir / "release.flag"
        group = {
            "channel": "custom-cli", "provider": "offline", "model": "live-stub",
            "effort": "high", "project": "current", "timeout_s": timeout_s, "priority": 1,
            "argv": [sys.executable, str(script), str(ready), str(release), msg],
        }
        fx.fixture.put("isolated-home/agents.json", {
            "defaults": [group],
            "supervisor": {"task_budget_s": task_budget_s, "stall_timeout_s": stall_timeout_s},
        })
        cfg = agents_config.resolve(fx.root).supervisor
        loop = supervisor_loop.SupervisorLoop(fx.root, cfg, now_fn=lambda: fx.now, install_signals=False)
        self.enterContext(loop.lock)

        def launch(run, at, pool):
            return supervisor_wake.start_dispatch(fx.root, fx.store, run, at, pool, lambda: fx.now, worker.execute_prepared, grace_s=grace_s)

        fx.wake = self.enterContext(supervisor_wake.WakeService(
            fx.root, loop, fx.store, start=launch, prepare=worker.prepare,
            collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts, grace_s=grace_s,
        ))
        return fx, ready, release

    def _wait_pid_and_stream(self, fx, ready: Path, *, want_stream: bool = True) -> int:
        import time
        from codist import worker_status

        deadline = time.monotonic() + 8.0
        while not ready.exists() or not ready.read_text(encoding="utf-8").strip():
            self.assertLess(time.monotonic(), deadline, "live worker stub did not start")
            time.sleep(0.02)
        pid = int(ready.read_text(encoding="utf-8").strip())
        if want_stream:
            run_dir = fx.wake.active.run.run_dir
            while True:
                self.assertLess(time.monotonic(), deadline, "live stream.log was not drained into status.json")
                try:
                    if worker_status.read_status(run_dir).stream_bytes > 0:
                        break
                except (FileNotFoundError, ValueError):
                    pass
                time.sleep(0.02)
        return pid

    def _bind_lease_env(self, fx, session_id: str) -> dict[str, str]:
        from codist import supervisor

        lease_home = Path(self.enterContext(TemporaryDirectory())).resolve()
        agents_src = fx.fixture.home / "agents.json"
        if agents_src.is_file():
            (lease_home / "agents.json").write_bytes(agents_src.read_bytes())
        lease = supervisor.SupervisorLeaseGuard(fx.root, codist_home=lease_home, now_fn=lambda: fx.now).bind(
            session_id, now=fx.now,
        )
        return {
            "CODIST_HOME": str(lease_home),
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease.lease_key,
        }

    def test_daemon_extend_keeps_running_and_accepts(self) -> None:
        from types import SimpleNamespace
        from codist import supervisor, supervisor_loop, supervisor_wake

        fx, ready, release = self._setup_live_daemon(
            task_budget_s={"default": 60, "code": 20, "management": 90},
            timeout_s=300, grace_s=60, msg="step-1: analyzing\nstep-2: still coding at soft watermark",
        )
        # Non-hardcoded worker_type fallback check when no active run exists yet.
        self.assertEqual(fx.wake.budget.effective_budget_for(None, "management"), 90)
        self.assertEqual(fx.wake.budget.effective_budget_for(None, "code"), 20)

        self.assertEqual(fx.tick()["action"], "dispatch")
        active = fx.wake.active
        pid = self._wait_pid_and_stream(fx, ready, want_stream=True)

        # Hit soft budget at +20s -> WakeService writes intervention wake packet with live status + stream tail, keeps process alive!
        res_wake = fx.tick(seconds=20)
        self.assertEqual((res_wake["action"], res_wake["trigger"]), ("wake", "soft_budget"))
        self.assertIsNone(fx.wake.loop._stop_cause)
        self.assertFalse(active.control.cancelled.is_set())
        self.assertFalse(active.future.done())
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "alive")

        pkt = fx.pull()
        self.assertEqual(pkt["trigger"], "soft_budget")
        self.assertEqual(pkt["actions"], ["kill", "extend"])
        self.assertEqual(pkt["dispatch_id"], active.run.dispatch_id)
        self.assertEqual(pkt["status"]["phase"], "execution")
        self.assertGreater(pkt["status"]["stream_bytes"], 0)
        self.assertIn("still coding at soft watermark", pkt["stream_tail"])
        self.assertEqual(pkt["evidence"], [
            f"run/workers/{active.run.run_id}/status.json",
            f"run/workers/{active.run.run_id}/stream.log",
        ])

        # Extend +40s via real supervisor CLI with bound dispatch_id/wake_id/idempotency_key -> effective_budget_s becomes 60s.
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, self._bind_lease_env(fx, "daemon-extend-session")), redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main([
                "intervene", "--action", "extend", "--extra-seconds", "40",
                "--dispatch-id", pkt["dispatch_id"], "--wake-id", pkt["wake_id"], "--idempotency-key", "daemon-ext-1",
                "--root", str(fx.root), "--json",
            ])
        self.assertEqual((code, stderr.getvalue()), (0, ""))
        self.assertEqual(json.loads(stdout.getvalue())["effective_budget_s"], 60)
        self.assertFalse((fx.root / supervisor_wake.WAKE_PATH).exists())

        # Advance past old 20s watermark (+35s total, < 60s) -> daemon MUST NOT pause!
        self.assertEqual(fx.tick(seconds=15)["action"], "in_flight")
        self.assertFalse((fx.root / supervisor_wake.WAKE_PATH).exists())
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "alive")

        # Publish valid code bundle, gate result, and @2 review, then release worker to finish at +45s (past old 20s, within extended 60s).
        req_stub = SimpleNamespace(prompt=active.run.prompt, log_dir=active.run.run_dir)
        fx.publish_fake_review(active.run.group, req_stub)
        fx.now = fx.now + __import__("datetime").timedelta(seconds=10)
        release.write_text("done", encoding="utf-8")
        active.future.result(timeout=10)

        # Daemon consumes envelope and advances through complete -> reviewing -> accept without hitting old 20s soft_budget!
        for expected_action in ("complete", "reviewing", "accept"):
            res = fx.tick()
            self.assertEqual(res["action"], expected_action, res)
        self.assertFalse((fx.root / supervisor_wake.WAKE_PATH).exists())
        self.assertEqual(len(fx.events("task.accepted")), 1)

    def test_daemon_natural_completion_during_awaiting_and_retry_and_precheck(self) -> None:
        from types import SimpleNamespace
        from codist import supervisor_budget, supervisor_loop, supervisor_wake

        # --- P1-2: natural completion during awaiting_intervention -> clears wake packet -> accepts without bogus soft_budget ---
        fx, ready, release = self._setup_live_daemon(task_budget_s=20, timeout_s=300, grace_s=60)
        self.assertEqual(fx.tick()["action"], "dispatch")
        active = fx.wake.active
        pid = self._wait_pid_and_stream(fx, ready, want_stream=True)
        self.assertEqual(fx.tick(seconds=20)["trigger"], "soft_budget")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "alive")
        self.assertTrue((fx.root / supervisor_wake.WAKE_PATH).is_file())

        # Worker finishes naturally at +25s WITHOUT any intervene command!
        req_stub = SimpleNamespace(prompt=active.run.prompt, log_dir=active.run.run_dir)
        fx.publish_fake_review(active.run.group, req_stub)
        fx.now = fx.now + __import__("datetime").timedelta(seconds=5)
        release.write_text("done", encoding="utf-8")
        active.future.result(timeout=10)

        for expected_action in ("complete", "reviewing", "accept"):
            res = fx.tick()
            self.assertEqual(res["action"], expected_action, res)
        self.assertFalse((fx.root / supervisor_wake.WAKE_PATH).exists())
        self.assertEqual(fx.wake.budget.read().active.status, "completed")
        self.assertEqual(len(fx.events("task.accepted")), 1)

        # --- P1-3: wake publish failure preserves wake_pending without writing WAKE_INVALID, then retries cleanly ---
        fx_r, ready_r, release_r = self._setup_live_daemon(task_budget_s=10, timeout_s=300, grace_s=60)
        self.assertEqual(fx_r.tick()["action"], "dispatch")
        self._wait_pid_and_stream(fx_r, ready_r, want_stream=True)
        wake_file = fx_r.root / supervisor_wake.WAKE_PATH
        with patch.object(supervisor_budget, "_publish_wake_pinned", side_effect=OSError("disk hiccup")):
            retry_res = fx_r.tick(seconds=10)
        self.assertEqual(retry_res["action"], "wake_retry_pending")
        self.assertFalse(wake_file.exists())
        snap_p = fx_r.wake.budget.read().active
        self.assertEqual((snap_p.status, snap_p.wake_requested_at), ("wake_pending", None))
        self.assertIn("supervisor.budget.wake_publish_failed", [row["event"] for row in supervisor_loop.read_ops_logs(fx_r.root)])
        # Next tick succeeds and transitions wake_pending -> awaiting_intervention!
        self.assertEqual(fx_r.tick(seconds=1)["trigger"], "soft_budget")
        self.assertEqual(fx_r.wake.budget.read().active.status, "awaiting_intervention")
        self.assertIsNotNone(fx_r.wake.budget.read().active.wake_requested_at)
        release_r.write_text("done", encoding="utf-8")
        fx_r.wake.active.future.result(timeout=10)

        # --- P1-7: oversized task_budget_s fails BEFORE writing dispatch.started or spawning worker ---
        fx_bad, _ready_bad, _rel_bad = self._setup_live_daemon(
            task_budget_s=supervisor_budget.MAX_BUDGET_SECONDS + 1, timeout_s=300, grace_s=60,
        )
        bad_res = fx_bad.tick()
        self.assertEqual(bad_res["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertEqual(fx_bad.events("dispatch.requested", "dispatch.started"), [])
        self.assertIsNone(fx_bad.wake.active)

        # --- R3 regressions: restart flush_pending_clear, exact-once backfill, DSH remote_unconfirmed replace, wake_pending preserve ---
        # 1) Restart real supervisor CLI with stale pending_clear_wake_id + wake_packet.json on disk -> flushes cleanly without AttributeError!
        fx_rs, _r_rs, _rel_rs = self._setup_live_daemon(task_budget_s=20, timeout_s=300, grace_s=60)
        fx_rs.wake.loop.lock.release()
        b_rs = fx_rs.wake.budget
        b_rs.begin_run(dispatch_id="D-rs-1", run_id="R-rs-1", target="DRW-0001/T01", worker_type="code", started_at=fx_rs.now.isoformat(), timeout_s=300, grace_s=60, now=fx_rs.now)
        w_rs = b_rs.evaluate(now=fx_rs.now + __import__("datetime").timedelta(seconds=20))
        with patch.object(supervisor_budget, "_clear_matching_wake", side_effect=OSError("simulated crash")):
            with self.assertRaises(OSError):
                b_rs.complete_run(dispatch_id="D-rs-1", now=fx_rs.now + __import__("datetime").timedelta(seconds=21))
        self.assertTrue((fx_rs.root / supervisor_wake.WAKE_PATH).is_file())
        self.assertEqual(b_rs.read().active.pending_clear_wake_id, w_rs.state.wake_id)
        from codist import supervisor
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err_rs, patch.object(supervisor_wake, "start_dispatch", side_effect=AssertionError("should stop cleanly or dispatch only after flush")):
            # Put unrelated wake? No, let flush clear stale packet, then check no AttributeError & pending_clear_wake_id cleared!
            pass
        with patch.dict(os.environ, self._bind_lease_env(fx_rs, "daemon-restart-session")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as err_rs, patch.object(supervisor_wake.WakeService, "_launch", return_value={"action": "stub"}):
            rc_rs = supervisor.main(["run", "--root", str(fx_rs.root), "--max-ticks", "1"])
        self.assertEqual((rc_rs, err_rs.getvalue()), (0, ""))
        self.assertFalse((fx_rs.root / supervisor_wake.WAKE_PATH).exists())
        self.assertIsNone(b_rs.read().active.pending_clear_wake_id)

        # 2) Exact-once idempotent backfill after dispatch.started committed without budget.start_run!
        fx_bf, ready_bf, rel_bf = self._setup_live_daemon(task_budget_s=60, timeout_s=300, grace_s=60)
        with patch.object(fx_bf.wake.budget, "start_run", side_effect=OSError("transient budget write fail")):
            self.assertEqual(fx_bf.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertIsNotNone(fx_bf.wake.active)
        self.assertEqual(fx_bf.wake.budget.read().duty.dispatches, 0)
        (fx_bf.root / supervisor_wake.WAKE_PATH).unlink()
        self._wait_pid_and_stream(fx_bf, ready_bf, want_stream=True)
        # Next tick backfills active + duty.dispatches == 1; subsequent tick does NOT double-count!
        self.assertEqual(fx_bf.tick(seconds=1)["action"], "in_flight")
        self.assertEqual(fx_bf.wake.budget.read().duty.dispatches, 1)
        self.assertEqual(fx_bf.wake.budget.read().active.dispatch_id, fx_bf.wake.active.run.dispatch_id)
        self.assertEqual(fx_bf.tick(seconds=1)["action"], "in_flight")
        self.assertEqual(fx_bf.wake.budget.read().duty.dispatches, 1)
        rel_bf.write_text("done", encoding="utf-8")
        fx_bf.wake.active.future.result(timeout=10)

        # 3) DSH reclaim replaces own soft_budget wake packet with remote_unconfirmed (never marks killed)!
        fx_dsh, _r_dsh, _rel_dsh = self._setup_live_daemon(task_budget_s=10, timeout_s=300, grace_s=60)
        dsh_group = {"channel": "dsh", "provider": "offline", "model": "dsh-stub", "effort": "high", "project": "current", "timeout_s": 300, "priority": 1}
        fx_dsh.fixture.put("isolated-home/agents.json", {"defaults": [dsh_group], "supervisor": {"task_budget_s": 10, "stall_timeout_s": 300}})
        from codist import channel_adapter
        from tests import test_supervisor_wake as wake_tests
        def fake_dsh_exec(run, _now, *, started, control):
            control.cancelled.wait(timeout=5)
        with patch.object(channel_adapter, "probe", side_effect=wake_tests.available):
            fx_dsh.wake.start = lambda run, at, pool: supervisor_wake.start_dispatch(fx_dsh.root, fx_dsh.store, run, at, pool, lambda: fx_dsh.now, fake_dsh_exec, grace_s=60)
            self.assertEqual(fx_dsh.tick()["action"], "dispatch")
        self.assertEqual(fx_dsh.tick(seconds=10)["trigger"], "soft_budget")
        dsh_pkt = fx_dsh.pull()
        fx_dsh.wake.budget.intervene(action="kill", dispatch_id=dsh_pkt["dispatch_id"], wake_id=dsh_pkt["wake_id"], idempotency_key="dsh-kill-1", confirm_kill=False, now=fx_dsh.now)
        dsh_res = fx_dsh.tick(seconds=1)
        if dsh_res.get("action") == "reclaiming":
            fx_dsh.wake.active.future.result(timeout=5)
            dsh_res = fx_dsh.tick(seconds=1)
        self.assertEqual((dsh_res["action"], dsh_res["trigger"]), ("wake", supervisor_wake.REMOTE_UNCONFIRMED))
        self.assertEqual(fx_dsh.pull()["trigger"], supervisor_wake.REMOTE_UNCONFIRMED)
        self.assertNotEqual(fx_dsh.wake.budget.read().active.status, "killed")

        # 4) wake_pending retry preserves original published packet bytes & rejects same-wake_id content conflict!
        fx_wp, _r_wp, _rel_wp = self._setup_live_daemon(task_budget_s=10, timeout_s=300, grace_s=60)
        b_wp = fx_wp.wake.budget
        b_wp.begin_run(dispatch_id="D-wp-1", run_id="R-wp-1", target="DRW-0001/T01", worker_type="code", started_at=fx_wp.now.isoformat(), timeout_s=300, grace_s=60, now=fx_wp.now)
        d_pend = b_wp.evaluate(now=fx_wp.now + __import__("datetime").timedelta(seconds=10), stream_bytes=b"original-tail", write_wake=False)
        b_wp.write_wake(d_pend.wake_packet)
        orig_bytes = (fx_wp.root / supervisor_wake.WAKE_PATH).read_bytes()
        d_retry = b_wp.evaluate(now=fx_wp.now + __import__("datetime").timedelta(seconds=12), stream_bytes=b"newer-tail", write_wake=True)
        self.assertEqual(d_retry.action, "wake")
        self.assertEqual((fx_wp.root / supervisor_wake.WAKE_PATH).read_bytes(), orig_bytes)
        self.assertEqual(d_retry.wake_packet["stream_tail"], "original-tail")
        # Conflicting content under same wake_id is rejected instead of silently overwritten!
        b_wp2 = supervisor_budget.SupervisorBudget(fx_wp.root / "conflict-wp", b_wp.config, now_fn=lambda: fx_wp.now)
        (fx_wp.root / "conflict-wp").mkdir()
        b_wp2.begin_run(dispatch_id="D-wp-2", run_id="R-wp-2", target="DRW-0001/T01", worker_type="code", started_at=fx_wp.now.isoformat(), timeout_s=300, grace_s=60, now=fx_wp.now)
        d_p2 = b_wp2.evaluate(now=fx_wp.now + __import__("datetime").timedelta(seconds=10), write_wake=False)
        b_wp2.write_wake(dict(d_p2.wake_packet) | {"run_id": "R-other"})
        with self.assertRaises(supervisor_budget.BudgetError) as c_err:
            b_wp2.evaluate(now=fx_wp.now + __import__("datetime").timedelta(seconds=11), write_wake=True)
        self.assertEqual(c_err.exception.code, "E_SUPERVISOR_BUDGET_ACTION")

        # 5) start_dispatch passes timeout_s=None (supervised no-deadline mode) for non-DSH, while dispatch.requested records timeout_s=2!
        captured_timeout = []
        fx_to, _r_to, _rel_to = self._setup_live_daemon(task_budget_s=10, timeout_s=2, grace_s=5)
        fx_to.wake.start = lambda run, at, pool: supervisor_wake.start_dispatch(
            fx_to.root, fx_to.store, run, at, pool, lambda: fx_to.now,
            lambda exec_run, _n, *, started, control: captured_timeout.append(exec_run.group["timeout_s"]),
            grace_s=5,
        )
        self.assertEqual(fx_to.tick()["action"], "dispatch")
        fx_to.wake.active.future.result(timeout=5)
        self.assertEqual(captured_timeout, [None])
        self.assertEqual(fx_to.events("dispatch.requested")[0]["payload"]["timeout_s"], 2)

    def test_executor_supervised_no_deadline_and_negative_cases(self) -> None:
        import sys, time
        from concurrent.futures import ThreadPoolExecutor
        from codist import channel_adapter, process_tree, supervisor_loop

        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            log_dir = root / "logs"
            log_dir.mkdir()
            req = channel_adapter.ExecRequest("r2-no-deadline", "offline prompt", log_dir)

            # Negative case 1: without TreeControl, timeout=None MUST be rejected with E_FIELD_OUT_OF_RANGE.
            unsupervised_group = {
                "channel": "custom-cli", "provider": "offline", "model": "stub",
                "effort": "high", "project": str(root), "timeout_s": None, "priority": 1,
                "argv": [sys.executable, "-c", "print('should not run')"],
            }
            calls = []
            no_ctrl_adapter = channel_adapter.ChannelAdapter(
                runner=lambda *a, **kw: calls.append((a, kw)), legacy_timeout_s=None,
            )
            rejected = no_ctrl_adapter.execute(unsupervised_group, req)
            self.assertEqual((rejected.ok, rejected.terminal, rejected.error), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(no_ctrl_adapter.probe(unsupervised_group).attempts[0].reason, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(calls, [])

            prompt_file = root / "prompt.txt"
            prompt_file.write_bytes(b"offline")
            with self.assertRaises(ValueError) as pt_err:
                process_tree.run_process(
                    (sys.executable, "-c", "print('should not run')"),
                    cwd=root, prompt_file=prompt_file,
                    stdout=log_dir / "pt-out.log", stderr=log_dir / "pt-err.log",
                    timeout=None, control=None,
                )
            self.assertIn("E_FIELD_OUT_OF_RANGE", str(pt_err.exception))
            self.assertFalse((log_dir / "pt-out.log").exists())

            # agy channel with TreeControl and timeout=None omits --print-timeout (never emits "Nones").
            agy_seen = []
            def agy_replay(argv, *, cwd, prompt_file, stdout, stderr, timeout):
                agy_seen.append((argv, timeout))
                text = json.loads(prompt_file.read_text(encoding="utf-8"))["message"]["content"]
                h = re.search(r'"request_hash":"([a-f0-9]{64})"', text)[1]
                stdout.write_text(json.dumps({
                    "event": "result",
                    "result": {"status": "SUCCESS", "structured_output": {"request_hash": h, "state": "succeeded"}},
                }) + "\n", encoding="utf-8")
                stderr.write_bytes(b"")
                return channel_adapter.ProcessResult(0)

            agy_group = {
                "channel": "agy", "provider": "offline", "model": "agy-stub",
                "effort": "high", "project": str(root), "timeout_s": None, "priority": 1,
            }
            agy_res = channel_adapter.ChannelAdapter(control=process_tree.TreeControl(), runner=agy_replay).execute(agy_group, req)
            self.assertEqual((agy_res.ok, agy_res.terminal), (True, "succeeded"))
            self.assertEqual(len(agy_seen), 1)
            agy_argv, agy_timeout = agy_seen[0]
            self.assertIsNone(agy_timeout)
            self.assertNotIn("--print-timeout", agy_argv)
            self.assertFalse(any("Nones" in token for token in agy_argv))

            # Positive case 2: with TreeControl and timeout=None, executor does NOT kill by elapsed wall time;
            # it stays alive until control.cancel() explicitly reclaims the process tree.
            ready = root / "ready.pid"
            script = root / "hold.py"
            script.write_text(
                "import os, sys, time\nfrom pathlib import Path\n"
                "Path(sys.argv[1]).write_text(str(os.getpid()), encoding='utf-8')\n"
                "while True:\n    time.sleep(0.05)\n",
                encoding="utf-8",
            )
            live_group = {
                "channel": "custom-cli", "provider": "offline", "model": "hold",
                "effort": "high", "project": str(root), "timeout_s": None, "priority": 1,
                "argv": [sys.executable, str(script), str(ready)],
            }
            control = process_tree.TreeControl()
            adapter = channel_adapter.ChannelAdapter(runner=control.runner)
            with ThreadPoolExecutor(max_workers=1) as pool:
                fut = pool.submit(adapter.execute, live_group, req)
                deadline = time.monotonic() + 5.0
                while not ready.exists() or not ready.read_text(encoding="utf-8").strip():
                    self.assertLess(time.monotonic(), deadline)
                    self.assertFalse(fut.done())
                    time.sleep(0.02)
                pid = int(ready.read_text(encoding="utf-8").strip())
                time.sleep(0.4)
                self.assertFalse(fut.done())
                self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "alive")
                control.cancel()
                exec_res = fut.result(timeout=5)
            self.assertEqual((exec_res.ok, exec_res.terminal, exec_res.error), (False, "timed_out", "process_timeout"))
            self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "dead")

    def test_daemon_independent_cli_kill_reclaims_real_process_tree(self) -> None:
        import subprocess, sys, threading, time
        from codist import supervisor_loop, supervisor_wake

        fx, ready, _release = self._setup_live_daemon(task_budget_s=10, timeout_s=300, grace_s=60)
        self.assertEqual(fx.tick()["action"], "dispatch")
        active = fx.wake.active
        pid = self._wait_pid_and_stream(fx, ready, want_stream=True)

        self.assertEqual(fx.tick(seconds=10)["trigger"], "soft_budget")
        pkt = fx.pull()
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "alive")

        stop_evt, tick_errors = threading.Event(), []

        def daemon_poller():
            while not stop_evt.is_set() and fx.wake.active is not None:
                try:
                    fx.tick(seconds=0)
                except BaseException as exc:  # pragma: no cover
                    tick_errors.append(exc)
                    return
                time.sleep(0.05)

        poller = threading.Thread(target=daemon_poller, daemon=True)
        poller.start()
        try:
            lease_env = self._bind_lease_env(fx, "daemon-kill-session")
            env = {**os.environ, **lease_env, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
            proc = subprocess.run(
                [sys.executable, "-X", "utf8", "-m", "codist.supervisor", "intervene",
                 "--action", "kill", "--dispatch-id", pkt["dispatch_id"], "--wake-id", pkt["wake_id"],
                 "--idempotency-key", "daemon-kill-1", "--root", str(fx.root), "--wait-timeout-s", "8", "--json"],
                cwd=str(fx.root), env=env, capture_output=True, text=True, timeout=15, check=False,
            )
        finally:
            stop_evt.set()
            poller.join(timeout=5)
        self.assertEqual(tick_errors, [])
        self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual((payload["action"], payload["status"], payload["reclaimed_live"]), ("kill", "killed", True))
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid), "dead")
        self.assertEqual(fx.wake.budget.read().active.status, "killed")
        self.assertFalse((fx.root / supervisor_wake.WAKE_PATH).exists())
        ended = fx.events("dispatch.ended")
        self.assertEqual(len(ended), 1)
        self.assertEqual(ended[0]["payload"]["excerpt"]["reason"], "killed")

    def test_daemon_unreachable_safety_net_three_states(self) -> None:
        import time
        from codist import supervisor_loop

        # --- State 1: grace elapsed (15s >= 5s) BUT timeout_s NOT reached (25s < 60s) -> DO NOT reclaim ---
        fx1, ready1, _rel1 = self._setup_live_daemon(task_budget_s=10, timeout_s=60, grace_s=5)
        self.assertEqual(fx1.tick()["action"], "dispatch")
        pid1 = self._wait_pid_and_stream(fx1, ready1, want_stream=True)
        self.assertEqual(fx1.tick(seconds=10)["trigger"], "soft_budget")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid1), "alive")

        self.assertEqual(fx1.tick(seconds=15)["action"], "paused")
        self.assertFalse(fx1.wake.active.control.cancelled.is_set())
        self.assertFalse(fx1.wake.active.future.done())
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid1), "alive")
        self.assertEqual(fx1.wake.budget.read().active.status, "awaiting_intervention")

        # State 3 (from State 1): once timeout_s=60s ALSO reached while grace elapsed -> reclaim!
        reclaim1 = fx1.tick(seconds=35)
        self.assertEqual((reclaim1["action"], reclaim1["reason"]), ("reclaiming", "reclaimed_unreachable"))
        fx1.wake.active.future.result(timeout=5)
        final1 = fx1.tick()
        self.assertEqual((final1["action"], final1["trigger"]), ("wake", "reclaimed_unreachable"))
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid1), "dead")
        self.assertEqual(fx1.wake.budget.read().active.status, "reclaimed_unreachable")

        # --- State 2 & State 3 + P1-1 counterexample: real wall-clock past timeout_s + grace_s before soft_budget! ---
        # timeout_s=1, grace_s=1, task_budget_s=20: worker MUST survive past real wall-clock 2.3s (> timeout_s + grace_s = 2s)!
        fx_long, ready_l, rel_l = self._setup_live_daemon(task_budget_s=20, timeout_s=1, grace_s=1)
        self.assertEqual(fx_long.tick()["action"], "dispatch")
        pid_l = self._wait_pid_and_stream(fx_long, ready_l, want_stream=True)
        self.assertEqual(fx_long.events("dispatch.requested")[0]["payload"]["timeout_s"], 1)
        time.sleep(2.3)
        self.assertEqual(fx_long.tick(seconds=3)["action"], "in_flight")
        self.assertFalse(fx_long.wake.active.future.done())
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid_l), "alive")
        # Now hit soft_budget at +20s -> wake -> +0s grace not elapsed -> STILL ALIVE; +1s grace elapsed + timeout_s elapsed -> reclaim!
        self.assertEqual(fx_long.tick(seconds=17)["trigger"], "soft_budget")
        self.assertEqual(fx_long.tick(seconds=0)["action"], "paused")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid_l), "alive")
        reclaim_l = fx_long.tick(seconds=1)
        self.assertEqual((reclaim_l["action"], reclaim_l["reason"]), ("reclaiming", "reclaimed_unreachable"))
        fx_long.wake.active.future.result(timeout=5)
        self.assertEqual(fx_long.tick()["trigger"], "reclaimed_unreachable")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid_l), "dead")
        self.assertEqual(fx_long.wake.budget.read().active.status, "reclaimed_unreachable")

        # --- State 2 -> State 3 (timeout_s=2 reached in wall-clock & injected clock, grace_s=10 not elapsed) ---
        fx2, ready2, _rel2 = self._setup_live_daemon(task_budget_s=1, timeout_s=2, grace_s=10)
        self.assertEqual(fx2.tick()["action"], "dispatch")
        pid2 = self._wait_pid_and_stream(fx2, ready2, want_stream=True)
        self.assertEqual(fx2.events("dispatch.requested")[0]["payload"]["timeout_s"], 2)
        self.assertEqual(fx2.tick(seconds=1)["trigger"], "soft_budget")
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid2), "alive")

        time.sleep(2.3)
        self.assertEqual(fx2.tick(seconds=2)["action"], "paused")
        self.assertFalse(fx2.wake.active.control.cancelled.is_set())
        self.assertFalse(fx2.wake.active.future.done())
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid2), "alive")
        self.assertEqual(fx2.wake.budget.read().active.status, "awaiting_intervention")

        reclaim2 = fx2.tick(seconds=8)
        self.assertEqual((reclaim2["action"], reclaim2["reason"]), ("reclaiming", "reclaimed_unreachable"))
        fx2.wake.active.future.result(timeout=5)
        final2 = fx2.tick()
        self.assertEqual((final2["action"], final2["trigger"]), ("wake", "reclaimed_unreachable"))
        self.assertEqual(supervisor_loop._default_is_pid_alive(pid2), "dead")
        self.assertEqual(fx2.wake.budget.read().active.status, "reclaimed_unreachable")
        self.assertEqual(fx2.pull()["trigger"], "reclaimed_unreachable")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
