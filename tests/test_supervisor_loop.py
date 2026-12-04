"""Offline acceptance for supervisor_loop: single-instance lock, tick loop, heartbeat, rotation, logs."""

from __future__ import annotations

import errno, inspect, io, json, os, signal, subprocess, sys, time, unittest, uuid
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import drawing_schema, ledger_core, ledger_shapes, ledger_store, ledger_view, supervisor, supervisor_config, supervisor_lease, supervisor_loop, supervisor_reconcile, worker_notifier, worker_runtime
from codist.canonical import canonical_bytes, sha256_hex
from tests.support import DSH_ENV_KEYS, assert_no_live_dsh, scrub_dsh_env
from tests.registration_support import fixture_append

ROOT_SRC = Path(__file__).resolve().parents[1] / "src"
SHANGHAI = timezone(timedelta(hours=8))


def _subprocess_env(home: Path) -> dict[str, str]:
    env = scrub_dsh_env(os.environ.copy())
    for key in supervisor_lease.ENV_KEYS:
        env.pop(key, None)
    env["CODIST_HOME"] = str(home)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{ROOT_SRC}{os.pathsep}{existing}" if existing else str(ROOT_SRC)
    env["PYTHONUTF8"] = "1"
    return env


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def _stop_gracefully(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    proc.send_signal(signal.CTRL_BREAK_EVENT if os.name == "nt" else signal.SIGTERM)


def _run_cli(*argv: str) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = supervisor.main(list(argv))
    return code, stdout.getvalue(), stderr.getvalue()


def _make_dir_link(link_path: Path, target: Path) -> None:
    if os.name == "nt":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link_path), str(target)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        os.symlink(target, link_path)


class _FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.current = self.current + timedelta(seconds=seconds)


class SingleInstance(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home, self.root = base / "home", base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        _write_json(self.home / "agents.json", {"supervisor": {"tick_s": 60, "heartbeat_s": 60}})

    def _spawn_supervisor(self, *args: str) -> subprocess.Popen[str]:
        kwargs: dict[str, object] = {
            "stdout": subprocess.PIPE, "stderr": subprocess.PIPE, "text": True,
            "encoding": "utf-8", "env": _subprocess_env(self.home), "cwd": str(self.root),
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        return subprocess.Popen([sys.executable, "-m", "codist.supervisor", *args], **kwargs)  # type: ignore[arg-type]

    def _wait_ready(self, proc: subprocess.Popen[str], timeout_s: float = 5.0) -> None:
        lock_file = self.root / "run" / "supervisor" / "supervisor.lock"
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                out, err = proc.communicate(timeout=2)
                self.fail(f"supervisor run exited early (code={proc.returncode}): stdout={out!r} stderr={err!r}")
            try:
                lock_meta = json.loads(lock_file.read_text(encoding="utf-8"))
                hb_meta = supervisor_loop.read_heartbeat(self.root)
                entries = supervisor_loop.read_ops_logs(self.root)
            except (OSError, ValueError, supervisor_loop.SupervisorLoopError):
                time.sleep(0.02)
                continue
            started_idx = max(
                (i for i, e in enumerate(entries)
                 if e.get("event") == "supervisor.started" and (e.get("data") or {}).get("pid") == proc.pid),
                default=-1,
            )
            has_tick = started_idx >= 0 and any(e.get("event") == "supervisor.tick" for e in entries[started_idx + 1:])
            if (hb_meta is not None and lock_meta.get("pid") == proc.pid
                    and hb_meta.get("pid") == proc.pid and hb_meta.get("tick", 0) >= 1 and has_tick):
                return
            time.sleep(0.02)
        _stop_gracefully(proc)
        out, err = proc.communicate(timeout=5)
        self.fail(f"timed out waiting for supervisor pid={proc.pid} readiness: stdout={out!r} stderr={err!r}")

    def test_second_instance_rejected(self) -> None:
        proc1 = self._spawn_supervisor("run", "--root", str(self.root))
        try:
            self._wait_ready(proc1)
            run_dir = self.root / "run" / "supervisor"
            tracked = (run_dir / "supervisor.lock", run_dir / "heartbeat.json", run_dir / "ops.jsonl")
            before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in tracked}
            self.assertFalse((self.root / "ledger").exists())

            proc2 = self._spawn_supervisor("run", "--root", str(self.root), "--max-ticks", "1")
            out2, err2 = proc2.communicate(timeout=5)
            self.assertNotEqual(proc2.returncode, 0)
            self.assertEqual(out2, "")
            self.assertIn("E_SCOPE_DRIFT", err2)

            after = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in tracked}
            self.assertEqual(after, before, "second instance must not mutate in-flight supervisor files")
            self.assertIsNone(proc1.poll(), "first instance must stay alive after second instance is rejected")

            _stop_gracefully(proc1)
            out1, err1 = proc1.communicate(timeout=5)
            self.assertEqual(proc1.returncode, 0, f"graceful stop failed: stdout={out1!r} stderr={err1!r}")
            self.assertEqual(err1, "")
        finally:
            if proc1.poll() is None:
                proc1.kill()
            proc1.communicate(timeout=5)

        proc3 = self._spawn_supervisor("run", "--root", str(self.root), "--max-ticks", "1", "--json")
        out3, err3 = proc3.communicate(timeout=5)
        self.assertEqual((proc3.returncode, err3), (0, ""))
        self.assertEqual((json.loads(out3)["ok"], json.loads(out3)["ticks"]), (True, 1))

        proc4 = self._spawn_supervisor("run", "--root", str(self.root))
        try:
            self._wait_ready(proc4)
            self.assertEqual(json.loads((run_dir / "supervisor.lock").read_text(encoding="utf-8"))["pid"], proc4.pid)
            proc4.kill()
        finally:
            if proc4.poll() is None:
                proc4.kill()
            proc4.communicate(timeout=5)

        proc5 = self._spawn_supervisor("run", "--root", str(self.root), "--max-ticks", "1", "--json")
        out5, err5 = proc5.communicate(timeout=5)
        self.assertEqual((proc5.returncode, err5), (0, ""))
        self.assertTrue(json.loads(out5)["ok"])

    def test_graceful_signal_oneshot_stop_and_lock_system_error(self) -> None:
        fake = _FakeClock(datetime(2026, 11, 25, 10, 0, 0, tzinfo=SHANGHAI))
        cfg = supervisor_config.defaults()
        steps: list[str] = []
        loop_box: list[supervisor_loop.SupervisorLoop] = []

        def on_tick(tick: int, _at: datetime) -> None:
            self.assertIsNotNone(loop_box[0].lock.pinned)
            steps.append(f"start:{tick}")
            loop_box[0].request_stop(int(signal.SIGTERM))
            steps.append(f"end:{tick}")

        loop = supervisor_loop.SupervisorLoop(
            self.root, cfg, now_fn=fake.now, sleep_fn=fake.sleep, on_tick=on_tick, install_signals=False,
        )
        loop_box.append(loop)
        summary = loop.run()
        self.assertIsNone(loop.lock.pinned)
        self.assertEqual((summary.ticks, summary.heartbeat_writes, summary.stopped_by), (1, 1, "signal"))
        self.assertEqual((steps, fake.sleeps), (["start:1", "end:1"], []))

        # One-shot stop_check returning True only once during wait must stop immediately without extra tick,
        # and a subsequent signal must not overwrite the latched first stop cause.
        calls = 0

        def one_shot_stop() -> bool:
            nonlocal calls
            calls += 1
            return calls == 3  # False before tick 1, False after tick 1, True once during _wait_next_tick

        loop2 = supervisor_loop.SupervisorLoop(
            self.root, cfg, now_fn=fake.now, stop_check=one_shot_stop, install_signals=False,
        )
        orig_stop_reason = loop2._stop_reason

        def stop_then_signal(mt: int | None) -> str | None:
            res = orig_stop_reason(mt)
            if res == "stop_check":
                loop2.request_stop(int(signal.SIGTERM))
            return res

        with patch.object(loop2, "_stop_reason", side_effect=stop_then_signal):
            summary2 = loop2.run(max_ticks=5)
        self.assertEqual((summary2.ticks, summary2.stopped_by), (1, "stop_check"))

        # POSIX root->run identity drift ONLY (other edges unchanged) must fail verify_live with E_INTERNAL.
        lock = supervisor_loop.SupervisorLock(self.root, now_fn=fake.now)
        lock._fd, lock.pinned = 99, (self.root / "run" / "supervisor", 10, 11, 12)
        st_run = os.stat_result((0o040700, 101, 1, 1, 0, 0, 0, 0, 0, 0))
        st_sup = os.stat_result((0o040700, 102, 1, 1, 0, 0, 0, 0, 0, 0))
        st_lk = os.stat_result((0o100600, 103, 1, 1, 0, 0, 0, 0, 0, 0))
        st_run_new = os.stat_result((0o040700, 201, 1, 1, 0, 0, 0, 0, 0, 0))
        fstat_map = {11: st_run, 10: st_sup, 99: st_lk}
        stat_map = {"run": st_run_new, "supervisor": st_sup, "supervisor.lock": st_lk}
        with (patch("codist.supervisor_loop.os.fstat", side_effect=lambda fd: fstat_map[fd]),
              patch("codist.supervisor_loop.os.stat", side_effect=lambda name, **kw: stat_map[name])):
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as drifted:
                lock.verify_live()
        self.assertEqual(drifted.exception.code, "E_INTERNAL")
        self.assertIn("run", drifted.exception.message)
        lock._fd = lock.pinned = None

        with patch("codist.supervisor_loop._flock_op", side_effect=OSError(errno.ENOLCK, "no locks available")):
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as raised:
                supervisor_loop.SupervisorLock(self.root, now_fn=fake.now).acquire()
        self.assertEqual(raised.exception.code, "E_INTERNAL")

    def test_subprocess_env_scrubs_dsh_vars(self) -> None:
        with patch.dict(os.environ, {
            "DSH_WEB_URL": "http://127.0.0.1:1",
            "DSH_HOME": str(self.home),
            "DSH_SESSION_ID": "offline-leaked-session",
        }):
            env = _subprocess_env(self.home)
        for key in DSH_ENV_KEYS:
            self.assertNotIn(key, env)
        assert_no_live_dsh(env)
        self.assertEqual(env["CODIST_HOME"], str(self.home))


class Telemetry(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home, self.root = base / "home", base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def test_idle_zero_ledger_heartbeat_throttle_rotation_and_logs_filter(self) -> None:
        ledger_dir = self.root / "ledger"
        ledger_dir.mkdir()
        (ledger_dir / "current.jsonl").write_bytes(b"")
        ledger_before = {p.relative_to(ledger_dir).as_posix(): p.read_bytes() for p in ledger_dir.rglob("*") if p.is_file()}

        fake = _FakeClock(datetime(2026, 11, 25, 10, 0, 0, tzinfo=SHANGHAI))
        cfg = supervisor_config.defaults()
        append_calls: list[object] = []
        hb_rotates: list[tuple[str, str]] = []
        real_rotate = supervisor_loop._rotate_file

        def spy_rotate(pinned, src_name: str, dst_name: str, logical: str) -> None:
            if dst_name == "heartbeat.json":
                hb_rotates.append((src_name, dst_name))
            real_rotate(pinned, src_name, dst_name, logical)

        loop = supervisor_loop.SupervisorLoop(
            self.root, cfg, now_fn=fake.now, sleep_fn=fake.sleep, ops_max_bytes=512, install_signals=False,
        )
        with (
            patch.object(ledger_store.Ledger, "append", side_effect=lambda *a, **kw: append_calls.append((a, kw))),
            patch("codist.supervisor_loop._rotate_file", side_effect=spy_rotate),
        ):
            summary = loop.run(max_ticks=12)

        self.assertEqual(append_calls, [], "idle ticks must never append to ledger")
        self.assertEqual(
            {p.relative_to(ledger_dir).as_posix(): p.read_bytes() for p in ledger_dir.rglob("*") if p.is_file()},
            ledger_before,
        )
        self.assertEqual((summary.ticks, summary.stopped_by, summary.heartbeat_writes), (12, "max_ticks", 4))
        self.assertEqual(fake.sleeps, [2.0] * 11)
        self.assertEqual(len(hb_rotates), 4)

        run_dir = self.root / "run" / "supervisor"
        hb_path = run_dir / "heartbeat.json"
        self.assertEqual(list(run_dir.glob("*.tmp")), [])
        hb_raw = hb_path.read_bytes()
        hb_data = json.loads(hb_raw.decode("utf-8"))
        self.assertEqual(hb_raw, canonical_bytes(hb_data) + b"\n")
        self.assertEqual((hb_data["schema"], hb_data["tick"], hb_data["updated_at"]),
                         ("codist/supervisor-heartbeat@1", 10, "2026-11-25T10:00:18.000+08:00"))

        ops_path, backup_path = run_dir / "ops.jsonl", run_dir / "ops.jsonl.1"
        self._assert_heartbeat_and_rotation_boundaries(fake, cfg, loop, ops_path, backup_path, real_rotate)

        loop.ops_log.append("error", "probe.failed", at=datetime(2026, 11, 25, 10, 0, 30, tzinfo=SHANGHAI), data={"group": "g1"})
        code, out, err = _run_cli("logs", "--root", str(self.root), "--level", "warn")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual([json.loads(line)["event"] for line in out.splitlines()][-1], "probe.slow")

        code, out, err = _run_cli("logs", "--root", str(self.root), "--since", "2026-11-25T02:00:25Z", "--json")
        self.assertEqual((code, err), (0, ""))
        since_payload = json.loads(out)
        self.assertEqual((since_payload["ok"], since_payload["count"]), (True, 2))
        self.assertEqual([e["event"] for e in since_payload["entries"]], ["probe.slow", "probe.failed"])

        code, out, err = _run_cli("logs", "--root", str(self.root), "--tail", "3")
        self.assertEqual((code, err), (0, ""))
        tail_entries = [json.loads(line) for line in out.splitlines()]
        self.assertEqual((len(tail_entries), [e["event"] for e in tail_entries[-2:]]), (3, ["probe.slow", "probe.failed"]))

        # Streaming reverse tail on >200 KiB file without reading entire file.
        big_root = self.root / "big"
        big_ops = big_root / "run" / "supervisor" / "ops.jsonl"
        big_ops.parent.mkdir(parents=True)
        base_time = datetime(2026, 11, 25, 11, 0, 0, tzinfo=SHANGHAI)
        with big_ops.open("wb") as handle:
            for idx in range(900):
                rec = {"at": (base_time + timedelta(seconds=idx)).isoformat(timespec="milliseconds"),
                       "data": {"idx": idx, "pad": "x" * 200}, "event": "stream.entry", "level": "info"}
                handle.write(canonical_bytes(rec) + b"\n")
        self.assertGreater(big_ops.stat().st_size, 200_000)
        chunks: list[int] = []
        orig_iter = supervisor_loop._iter_handle_lines_reverse

        def spy_iter(handle, chunk_size: int = supervisor_loop._TAIL_CHUNK_BYTES):
            chunks.append(chunk_size)
            yield from orig_iter(handle, chunk_size=chunk_size)

        with patch("codist.supervisor_loop._iter_handle_lines_reverse", side_effect=spy_iter):
            streamed = supervisor_loop.read_ops_logs(big_root, tail=2, level="info", chunk_size=4096)
        self.assertEqual((chunks, [e["data"]["idx"] for e in streamed]), ([4096], [898, 899]))

    def _assert_heartbeat_and_rotation_boundaries(
        self, fake: _FakeClock, cfg: supervisor_config.SupervisorConfig,
        loop: supervisor_loop.SupervisorLoop, ops_path: Path, backup_path: Path, real_rotate,
    ) -> None:
        fail_once = {"hit": False}

        def flaky_hb(pinned, src_name: str, dst_name: str, logical: str) -> None:
            if dst_name == "heartbeat.json" and not fail_once["hit"]:
                fail_once["hit"] = True
                raise supervisor_loop._HeartbeatSharingConflict("sharing violation")
            real_rotate(pinned, src_name, dst_name, logical)

        with patch("codist.supervisor_loop._rotate_file", side_effect=flaky_hb):
            resilient = supervisor_loop.SupervisorLoop(
                self.root, cfg, now_fn=fake.now, sleep_fn=fake.sleep, ops_max_bytes=512, install_signals=False,
            ).run(max_ticks=2)
        self.assertEqual((resilient.ticks, resilient.heartbeat_writes), (2, 1))
        self.assertIsNotNone(supervisor_loop.read_heartbeat(self.root))

        # Permanent PermissionError scoped strictly to heartbeat temp-file exclusive creation must raise E_INTERNAL.
        real_os_open = os.open
        hit_hb_tmp = {"count": 0}
        excl_flags = os.O_CREAT | os.O_EXCL

        def deny_hb_tmp(path, flags, *args, **kwargs):
            name = Path(os.fspath(path)).name
            if (flags & excl_flags) == excl_flags and name.startswith(".heartbeat.json.") and name.endswith(".tmp"):
                hit_hb_tmp["count"] += 1
                raise PermissionError(13, "dir read-only")
            return real_os_open(path, flags, *args, **kwargs)

        with patch("codist.supervisor_loop.os.open", side_effect=deny_hb_tmp):
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as perm_err:
                supervisor_loop.SupervisorLoop(
                    self.root, cfg, now_fn=fake.now, sleep_fn=fake.sleep, ops_max_bytes=512, install_signals=False,
                ).run(max_ticks=1)
        self.assertEqual(
            (hit_hb_tmp["count"], perm_err.exception.code, perm_err.exception.path),
            (1, "E_INTERNAL", "/run/supervisor/heartbeat.json"),
        )

        self.assertTrue(ops_path.is_file() and backup_path.is_file())
        self.assertLessEqual(ops_path.stat().st_size, 512)
        self.assertLessEqual(backup_path.stat().st_size, 512)
        for log_file in (backup_path, ops_path):
            for raw_line in log_file.read_text(encoding="utf-8").splitlines():
                self.assertEqual(raw_line, canonical_bytes(json.loads(raw_line)).decode("utf-8"))

        with supervisor_loop._pin_dir(self.root, create=False) as pinned:
            assert pinned is not None
            fd_cur = supervisor_loop._open_file_fd(pinned, "ops.jsonl", "read", "/run/supervisor/ops.jsonl")
            fd_bak = supervisor_loop._open_file_fd(pinned, "ops.jsonl.1", "read", "/run/supervisor/ops.jsonl.1")
            with os.fdopen(fd_cur, "rb"), os.fdopen(fd_bak, "rb"):
                for step in range(8):
                    loop.ops_log.append(
                        "debug", "concurrent.write",
                        at=datetime(2026, 11, 25, 10, 0, 23, tzinfo=SHANGHAI) + timedelta(milliseconds=step),
                        data={"step": step, "pad": "p" * 40},
                    )
        self.assertLessEqual(ops_path.stat().st_size, 512)
        self.assertLessEqual(backup_path.stat().st_size, 512)

        orig_open = supervisor_loop._open_file_fd
        rotated_mid_read = {"done": False}

        def rotate_between_opens(pinned, name: str, mode: str, logical: str) -> int:
            fd = orig_open(pinned, name, mode, logical)
            if name == "ops.jsonl" and mode == "read" and not rotated_mid_read["done"]:
                rotated_mid_read["done"] = True
                supervisor_loop._rotate_file(pinned, "ops.jsonl", "ops.jsonl.1", "/run/supervisor/ops.jsonl.1")
                loop.ops_log.append("info", "post.rotate", at=datetime(2026, 11, 25, 10, 0, 24, tzinfo=SHANGHAI))
            return fd

        with patch("codist.supervisor_loop._open_file_fd", side_effect=rotate_between_opens):
            deduped = supervisor_loop.read_ops_logs(self.root)
        serialized = [canonical_bytes(e) for e in deduped]
        self.assertEqual(len(serialized), len(set(serialized)), "cross-rotation read returned duplicate entries")

        # Pre-existing oversized ops.jsonl: shrink migration read between .1 publish and ops.jsonl publish has zero dupes.
        mig_root = self.root / "migrate"
        mig_root.mkdir()
        big_log = supervisor_loop.OpsLog(mig_root, max_bytes=4096)
        for idx in range(15):
            big_log.append("info", "old.entry", at=datetime(2026, 11, 25, 10, 0, idx, tzinfo=SHANGHAI), data={"i": idx, "p": "a" * 40})
        mid_entries: list[dict[str, object]] = []
        orig_atomic = supervisor_loop._write_atomic_pinned

        def read_after_backup_publish(pinned, filename: str, data: bytes, logical: str, **kw) -> None:
            orig_atomic(pinned, filename, data, logical, **kw)
            if filename == "ops.jsonl.1" and not mid_entries:
                mid_entries.extend(supervisor_loop.read_ops_logs(mig_root))

        with patch("codist.supervisor_loop._write_atomic_pinned", side_effect=read_after_backup_publish):
            supervisor_loop.OpsLog(mig_root, max_bytes=512).append("info", "new.entry", at=datetime(2026, 11, 25, 10, 1, 0, tzinfo=SHANGHAI))
        self.assertTrue(mid_entries)
        mid_bytes = [canonical_bytes(e) for e in mid_entries]
        self.assertEqual(len(mid_bytes), len(set(mid_bytes)), "shrink migration mid-publish read produced duplicates")
        self.assertLessEqual((mig_root / "run" / "supervisor" / "ops.jsonl").stat().st_size, 512)
        self.assertLessEqual((mig_root / "run" / "supervisor" / "ops.jsonl.1").stat().st_size, 512)

        # Backup-only oversized .1: small append trims .1 so both files stay <= 512.
        bak_root = self.root / "bak_only"
        bak_dir = bak_root / "run" / "supervisor"
        bak_dir.mkdir(parents=True)
        (bak_dir / "ops.jsonl").write_bytes(canonical_bytes({"at": "2026-11-25T10:00:10.000+08:00", "event": "cur", "level": "info"}) + b"\n")
        (bak_dir / "ops.jsonl.1").write_bytes(b"".join(
            canonical_bytes({"at": f"2026-11-25T10:00:{i:02d}.000+08:00", "data": {"p": "b" * 60}, "event": "old", "level": "info"}) + b"\n"
            for i in range(12)
        ))
        supervisor_loop.OpsLog(bak_root, max_bytes=512).append("info", "small.add", at=datetime(2026, 11, 25, 10, 0, 11, tzinfo=SHANGHAI))
        self.assertLessEqual((bak_dir / "ops.jsonl").stat().st_size, 512)
        self.assertLessEqual((bak_dir / "ops.jsonl.1").stat().st_size, 512)

        # Bounded tail read: a 50 KiB single line without newline reads at most max_bytes + 1 bytes and returns b"".
        huge_root = self.root / "huge_line"
        huge_dir = huge_root / "run" / "supervisor"
        huge_dir.mkdir(parents=True)
        (huge_dir / "ops.jsonl").write_bytes(b"a" * 50_000)
        bytes_read: list[int] = []
        orig_fdopen = os.fdopen

        class _CountingReader:
            def __init__(self, inner) -> None: self._inner = inner
            def seek(self, *a): return self._inner.seek(*a)
            def read(self, n=-1):
                data = self._inner.read(n)
                bytes_read.append(len(data))
                return data
            def __enter__(self): return self
            def __exit__(self, *a): self._inner.close()

        with supervisor_loop._pin_dir(huge_root, create=False) as hp:
            assert hp is not None
            with patch("codist.supervisor_loop.os.fdopen", side_effect=lambda fd, mode: _CountingReader(orig_fdopen(fd, mode))):
                trimmed = supervisor_loop._tail_bytes_fitting(hp, "ops.jsonl", 512, "/run/supervisor/ops.jsonl")
        self.assertEqual(trimmed, b"")
        self.assertLessEqual(sum(bytes_read), 513)

        oversized = loop.ops_log.append("warn", "probe.slow", at=datetime(2026, 11, 25, 10, 0, 25, tzinfo=SHANGHAI), data={"blob": "z" * 1000})
        self.assertTrue(oversized.get("truncated"))
        self.assertLessEqual(ops_path.stat().st_size, 512)
        self.assertLessEqual(backup_path.stat().st_size, 512)
        snap = (ops_path.read_bytes(), backup_path.read_bytes())
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as too_small:
            supervisor_loop.OpsLog(self.root, max_bytes=16).append("info", "tiny", at=datetime(2026, 11, 25, 10, 0, 26, tzinfo=SHANGHAI))
        self.assertEqual((too_small.exception.code, (ops_path.read_bytes(), backup_path.read_bytes())), ("E_FIELD_OUT_OF_RANGE", snap))


class LoopAndLogs(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home, self.root = base / "home", base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in supervisor_lease.ENV_KEYS:
            os.environ.pop(key, None)
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def test_invalid_logs_filter_rejected(self) -> None:
        ops = supervisor_loop.OpsLog(self.root)
        ops.append("info", "supervisor.started", at=datetime(2026, 11, 25, 10, 0, 0, tzinfo=SHANGHAI))
        ops_path = self.root / "run" / "supervisor" / "ops.jsonl"
        before = (ops_path.read_bytes(), ops_path.stat().st_mtime_ns)
        huge_digits = "9" * 5000

        bad_argvs = (
            ["logs", "--root", str(self.root), "--level", "bogus"],
            ["logs", "--root", str(self.root), "--level", "INFO"],
            ["logs", "--root", str(self.root), "--level", ""],
            ["logs", "--root", str(self.root), "--tail", "0"],
            ["logs", "--root", str(self.root), "--tail", "-3"],
            ["logs", "--root", str(self.root), "--tail", "abc"],
            ["logs", "--root", str(self.root), "--tail", huge_digits],
            ["logs", "--root", str(self.root), "--since", "2026-11-25"],
            ["logs", "--root", str(self.root), "--since", "2026-11-25T10:00:00"],
            ["logs", "--root", str(self.root), "--since", "not-a-timestamp"],
            ["logs", "--root", str(self.root), "--he"],
            ["logs", "--root", str(self.root), "--unknown-flag"],
            ["run", "--root", str(self.root), "--max-ticks", "0"],
            ["run", "--root", str(self.root), "--max-ticks", "-1"],
            ["run", "--root", str(self.root), "--max-ticks", "abc"],
            ["run", "--root", str(self.root), "--max-ticks", huge_digits],
        )
        for argv in bad_argvs:
            with self.subTest(argv=argv):
                code, out, err = _run_cli(*argv)
                self.assertEqual((code, out), (2, ""), f"argv={argv} stderr={err!r}")
                self.assertIn("E_FIELD_OUT_OF_RANGE", err)
                self.assertEqual((ops_path.read_bytes(), ops_path.stat().st_mtime_ns), before)

        # Root identity drift after pinning must be rejected on both logs and run.
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as drifted_logs:
            supervisor_loop.read_ops_logs(self.root, expected_root_id=(0, 0))
        self.assertEqual(drifted_logs.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as drifted_run:
            supervisor_loop.SupervisorLoop(self.root, supervisor_config.defaults(), expected_root_id=(0, 0), install_signals=False).run(max_ticks=1)
        self.assertEqual(drifted_run.exception.code, "E_FIELD_OUT_OF_RANGE")

        # Linked --root entry itself must be rejected before resolve() with target untouched.
        real_target = self.root / "real_target"
        real_target.mkdir()
        root_link = self.root / "root_link"
        _make_dir_link(root_link, real_target)
        for argv in (["logs", "--root", str(root_link)], ["run", "--root", str(root_link), "--max-ticks", "1"]):
            code, out, err = _run_cli(*argv)
            self.assertEqual((code, out), (2, ""))
            self.assertIn("E_FIELD_OUT_OF_RANGE", err)
        self.assertFalse((real_target / "run").exists())

        # Linked ancestor run/supervisor must be rejected on both logs and run.
        linked_root, outside = self.root / "linked_project", self.root / "outside_dir"
        (linked_root / "run").mkdir(parents=True)
        outside.mkdir()
        _make_dir_link(linked_root / "run" / "supervisor", outside)
        for argv in (["logs", "--root", str(linked_root)], ["run", "--root", str(linked_root), "--max-ticks", "1"]):
            code, out, err = _run_cli(*argv)
            self.assertEqual((code, out), (2, ""))
            self.assertIn("E_FIELD_OUT_OF_RANGE", err)

        # Hard-linked lock or ops file must be rejected without truncating/mutating victim bytes.
        hl_root = self.root / "hl_project"
        (hl_root / "run" / "supervisor").mkdir(parents=True)
        victim = hl_root / "victim.txt"
        victim.write_bytes(b"precious-data")
        os.link(victim, hl_root / "run" / "supervisor" / "supervisor.lock")
        code, out, err = _run_cli("run", "--root", str(hl_root), "--max-ticks", "1")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("E_FIELD_OUT_OF_RANGE", err)
        self.assertEqual(victim.read_bytes(), b"precious-data")

        os.link(victim, hl_root / "run" / "supervisor" / "ops.jsonl")
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as hl_ops:
            supervisor_loop.OpsLog(hl_root).append("info", "x", at=datetime(2026, 11, 25, 10, 0, 0, tzinfo=SHANGHAI))
        self.assertEqual(hl_ops.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(victim.read_bytes(), b"precious-data")


class Reconcile(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.home, self.root = base / "home", base / "project"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        for key in supervisor_lease.ENV_KEYS:
            os.environ.pop(key, None)
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.actor = {"role": "supervisor", "id": "codist.supervisor"}

    def _seed_orphan(
        self, dispatch_id: str, *, task_id: str = "T03", drawing_id: str = "DRW-0025",
        requested_at: str = "2026-11-25T10:00:00+08:00", started_at: str = "2026-11-25T10:00:01+08:00",
    ) -> ledger_store.Ledger:
        store = ledger_store.Ledger(self.root)
        obj = {"kind": "dispatch", "id": dispatch_id}
        store.append(
            ledger_core.DISPATCH_REQUESTED, self.actor, obj,
            {
                "dispatch_id": dispatch_id, "kind": "worker", "target": f"{drawing_id}/{task_id}",
                "runner": {"channel": "local", "vendor": "offline", "model": "fixture"},
                "timeout_s": 120, "prompt": {"path": "dispatch/prompt.md", "sha256": "a" * 64},
                "fingerprint": "b" * 64, "stage": "build", "task_id": task_id,
            },
            at=requested_at,
        )
        store.append(
            ledger_core.DISPATCH_STARTED, self.actor, obj,
            {"dispatch_id": dispatch_id, "prompt_sha256": "a" * 64},
            at=started_at,
        )
        return store

    def test_orphan_with_envelope(self) -> None:
        store = self._seed_orphan("D-0001")
        envelope = worker_notifier.DoneEnvelope(
            run_id="d-0001",
            terminal_state=worker_notifier.TerminalState.READY_TO_ACCEPT,
            duration_s=12.5,
            receipt_path="dispatch/DRW-0025/T03/receipt.md",
            report_path="dispatch/DRW-0025/T03/codex-r1.json",
            suggested_action="accept_task",
        )
        env_path = worker_notifier.deliver(self.root / "run", envelope)
        env_sha = sha256_hex(env_path.read_bytes())

        # Delayed cold start (10 minutes later > 120s round limit) must still recover exact 12.5s duration without false timeout.
        fake = _FakeClock(datetime(2026, 11, 25, 10, 10, 0, tzinfo=SHANGHAI))
        loop = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
        )
        summary = loop.run(max_ticks=1)
        self.assertEqual(summary.ticks, 1)

        events = store.verified_events()
        started = [e for e in events if e["type"] == ledger_core.DISPATCH_STARTED and e["payload"]["dispatch_id"] == "D-0001"][0]
        ended = [e for e in events if e["type"] == ledger_core.DISPATCH_ENDED]
        self.assertEqual(len(ended), 1, "cold-start reconcile must append dispatch.ended for complete envelope")
        payload = ended[0]["payload"]
        self.assertEqual(payload["dispatch_id"], "D-0001")
        self.assertEqual(payload["outcome"], "returned")
        self.assertEqual(payload["exit_code"], 0)
        self.assertIsNone(payload["error_class"])
        self.assertIsNone(payload["tier"])
        self.assertIsNone(payload["blocked_code"])
        self.assertEqual(payload["receipt"], "dispatch/DRW-0025/T03/receipt.md")
        self.assertEqual(payload["review"], "dispatch/DRW-0025/T03/codex-r1.json")
        self.assertEqual(payload["task_id"], "T03")
        self.assertEqual(payload["excerpt"]["envelope_sha256"], env_sha)
        self.assertEqual(payload["excerpt"]["terminal_state"], "ready_to_accept")
        self.assertEqual(ended[0]["at"], "2026-11-25T10:00:13.500000+08:00")
        budget = worker_runtime.round_budget(started, ended[0], worker_type="code")
        self.assertEqual((budget.duration_s, budget.timed_out), (12.5, False))

        # Second cold start must be strictly idempotent (no duplicate dispatch.ended).
        fake2 = _FakeClock(datetime(2026, 11, 25, 10, 12, 0, tzinfo=SHANGHAI))
        loop2 = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake2.now, sleep_fn=fake2.sleep, install_signals=False,
        )
        summary2 = loop2.run(max_ticks=1)
        self.assertEqual(summary2.reconcile, supervisor_reconcile.ReconcileSummary(0, 0, 0, 0, ()))
        self.assertEqual(len(store.verified_events()), len(events))
        self.assertEqual(store.verify(), len(events))

        # Producer-layout UUID run under .codist/runs/<uuid>/inbox/<uuid>.done.json + sub-millisecond duration (R2-7).
        self._seed_orphan(
            "D-0002", requested_at="2026-11-25T10:13:00+08:00", started_at="2026-11-25T10:13:01+08:00",
        )
        worker_run_id = uuid.uuid4().hex
        worker_run_dir = self.root / ".codist" / "runs" / worker_run_id
        supervisor_loop.write_inflight_meta(
            self.root, "D-0002", run_id=worker_run_id, pid=54321, inbox_dir=f".codist/runs/{worker_run_id}/inbox",
        )
        worker_notifier.deliver(
            worker_run_dir,
            worker_notifier.DoneEnvelope(worker_run_id, worker_notifier.TerminalState.READY_TO_ACCEPT, 120.0005, None, None, "accept"),
        )
        fake3 = _FakeClock(datetime(2026, 11, 25, 10, 20, 0, tzinfo=SHANGHAI))
        supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake3.now, sleep_fn=fake3.sleep, install_signals=False,
        ).run(max_ticks=1)
        all_ev = store.verified_events()
        started2 = [e for e in all_ev if e["type"] == ledger_core.DISPATCH_STARTED and e["payload"]["dispatch_id"] == "D-0002"][0]
        ended2 = [e for e in all_ev if e["type"] == ledger_core.DISPATCH_ENDED and e["payload"]["dispatch_id"] == "D-0002"]
        self.assertEqual(len(ended2), 1)
        self.assertEqual(ended2[0]["at"], "2026-11-25T10:15:01.000500+08:00")
        budget2 = worker_runtime.round_budget(started2, ended2[0], worker_type="code")
        self.assertEqual((budget2.duration_s, budget2.timed_out), (120.0005, True))
        # Re-run cold start on worker layout is strictly idempotent.
        before_count = len(all_ev)
        supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake3.now, sleep_fn=fake3.sleep, install_signals=False,
        ).run(max_ticks=1)
        self.assertEqual(len(store.verified_events()), before_count)

        # Race window (R2-2 + R3-1): envelope published while clock advances during PID probe must use post-scan clock upper bound and record ended (NOT reconciled/rejected).
        self._seed_orphan("D-RACE", requested_at="2026-11-25T10:21:00+08:00", started_at="2026-11-25T10:21:01+08:00")
        supervisor_loop.write_inflight_meta(self.root, "D-RACE", run_id="run-race", pid=666001)
        fake4 = _FakeClock(datetime(2026, 11, 25, 10, 21, 3, tzinfo=SHANGHAI))

        def publish_then_die(_pid: int) -> str:
            worker_notifier.deliver(
                self.root / "run",
                worker_notifier.DoneEnvelope("run-race", worker_notifier.TerminalState.READY_TO_ACCEPT, 4.0, None, None, "accept"),
            )
            fake4.sleep(3.0)  # Clock advances to 10:21:06 (> ended_at 10:21:05 > initial start_at 10:21:03).
            return "dead"

        race_sum = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake4.now, sleep_fn=fake4.sleep,
            install_signals=False, is_pid_alive=publish_then_die,
            diff_provider=lambda _root: (_ for _ in ()).throw(AssertionError("must not diff raced envelope")),
        ).run(max_ticks=1)
        self.assertEqual(race_sum.reconcile, supervisor_reconcile.ReconcileSummary(1, 1, 0, 0, ()))
        race_events = [e for e in store.verified_events() if e.get("payload", {}).get("dispatch_id") == "D-RACE"]
        self.assertEqual([e["type"] for e in race_events], [ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED, ledger_core.DISPATCH_ENDED])
        self.assertEqual(race_events[-1]["at"], "2026-11-25T10:21:05+08:00")

    def _seed_ended_failure(
        self, dispatch_id: str, *, task_id: str = "T03", drawing_id: str = "DRW-0025",
        at_base: str = "2026-11-25T09:50",
    ) -> ledger_store.Ledger:
        store = self._seed_orphan(
            dispatch_id, task_id=task_id, drawing_id=drawing_id,
            requested_at=f"{at_base}:00+08:00", started_at=f"{at_base}:01+08:00",
        )
        store.append(
            ledger_core.DISPATCH_ENDED, self.actor, {"kind": "dispatch", "id": dispatch_id},
            {
                "dispatch_id": dispatch_id, "outcome": "timeout", "exit_code": None,
                "error_class": None, "excerpt": {"note": "prior timeout"}, "tier": 1,
                "blocked_code": None, "task_id": task_id,
            },
            at=f"{at_base}:30+08:00",
        )
        return store

    def test_orphan_dead_process_reconciled_without_ended_or_backoff(self) -> None:
        # Use a real temp git repo with untracked text + binary files to exercise the default read-only worktree diff.
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        store = self._seed_ended_failure("D-0001")
        before_fold = supervisor_reconcile.SupervisorReconcile.fold(store.verified_events())
        self.assertEqual(before_fold.attempts_by_task["DRW-0025/T03"], 1)
        self.assertEqual(before_fold.backoff_tier_by_task["DRW-0025/T03"], 1)

        self._seed_orphan("D-0002", requested_at="2026-11-25T10:00:00+08:00", started_at="2026-11-25T10:00:01+08:00")
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="run-dead-02", pid=424242)
        dirty_file = self.root / "new_worker_file.py"
        dirty_file.write_text("print('uncommitted worker draft')\n", encoding="utf-8")
        binary_file = self.root / "asset.bin"
        binary_file.write_bytes(b"\x00\x01\x02\xffAB")
        probed: list[int] = []

        def fake_dead_probe(pid: int) -> bool:
            probed.append(pid)
            return False

        fake = _FakeClock(datetime(2026, 11, 25, 10, 1, 0, tzinfo=SHANGHAI))
        summary = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
            install_signals=False, is_pid_alive=fake_dead_probe,
        ).run(max_ticks=1)

        self.assertEqual(probed, [424242])
        self.assertEqual(
            summary.reconcile,
            supervisor_reconcile.ReconcileSummary(1, 0, 1, 0, ("run/supervisor/patches/D-0002.patch",)),
        )
        events = store.verified_events()
        d2_events = [e for e in events if e.get("payload", {}).get("dispatch_id") == "D-0002"]
        self.assertEqual([e["type"] for e in d2_events], [
            ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED, ledger_core.DISPATCH_RECONCILED,
        ])
        self.assertEqual(d2_events[-1]["payload"], {"dispatch_id": "D-0002", "reason": "supervisor_interrupted"})
        self.assertEqual(d2_events[-1]["object"], {"kind": "dispatch", "id": "D-0002"})
        self.assertEqual(ledger_shapes.DISPATCH_OUTCOMES, frozenset({"returned", "timeout", "error"}))

        after_fold = supervisor_reconcile.SupervisorReconcile.fold(events)
        self.assertEqual(after_fold.in_flight, ())
        self.assertEqual(after_fold.reconciled_ids, frozenset({"D-0002"}))
        self.assertEqual(after_fold.attempts_by_task["DRW-0025/T03"], before_fold.attempts_by_task["DRW-0025/T03"])
        self.assertEqual(after_fold.backoff_tier_by_task["DRW-0025/T03"], before_fold.backoff_tier_by_task["DRW-0025/T03"])

        patch_path = self.root / "run" / "supervisor" / "patches" / "D-0002.patch"
        patch_bytes = patch_path.read_bytes()
        self.assertIn(b"new_worker_file.py", patch_bytes)
        self.assertIn(b"uncommitted worker draft", patch_bytes)
        self.assertIn(b"asset.bin", patch_bytes)
        self.assertIn(b"GIT binary patch", patch_bytes)
        self.assertEqual(dirty_file.read_text(encoding="utf-8"), "print('uncommitted worker draft')\n")
        self.assertEqual(binary_file.read_bytes(), b"\x00\x01\x02\xffAB")

        ops = supervisor_loop.read_ops_logs(self.root, level="warn")
        rec_logs = [e for e in ops if e.get("event") == "supervisor.reconciled"]
        self.assertEqual(len(rec_logs), 1)
        self.assertEqual(rec_logs[0]["data"]["patch_path"], "run/supervisor/patches/D-0002.patch")
        self.assertEqual(rec_logs[0]["data"]["patch_sha256"], sha256_hex(patch_bytes))

        # Second cold start must be idempotent.
        supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
            install_signals=False, is_pid_alive=fake_dead_probe,
        ).run(max_ticks=1)
        self.assertEqual(len(store.verified_events()), len(events))

        # Cancelling staged vs unstaged change (R2-6): HEAD=A, staged=B, worktree=A must still archive staged B separately!
        git_env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e")
        tracked = self.root / "tracked.txt"
        tracked.write_text("VERSION_A\n", encoding="utf-8")
        subprocess.run(["git", "add", "tracked.txt"], cwd=self.root, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "base"], cwd=self.root, env=git_env, check=True)
        dirty_file.unlink(); binary_file.unlink()
        tracked.write_text("VERSION_B\n", encoding="utf-8")
        subprocess.run(["git", "add", "tracked.txt"], cwd=self.root, check=True)
        tracked.write_text("VERSION_A\n", encoding="utf-8")
        self._seed_orphan("D-CANCEL", requested_at="2026-11-25T10:01:10+08:00", started_at="2026-11-25T10:01:11+08:00")
        supervisor_loop.write_inflight_meta(self.root, "D-CANCEL", run_id="run-cancel", pid=424243)
        supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=lambda: datetime(2026, 11, 25, 10, 1, 30, tzinfo=SHANGHAI),
            sleep_fn=fake.sleep, install_signals=False, is_pid_alive=fake_dead_probe,
        ).run(max_ticks=1)
        cancel_patch = (self.root / "run" / "supervisor" / "patches" / "D-CANCEL.patch").read_bytes()
        self.assertIn(b"# codist-reconcile-section: staged\n", cancel_patch)
        self.assertIn(b"+VERSION_B", cancel_patch)
        self.assertIn(b"# codist-reconcile-section: unstaged\n", cancel_patch)
        self.assertIn(b"-VERSION_B", cancel_patch)

        # Subdirectory project inside a parent Git worktree (R2-5, no direct subproj/.git) still captures untracked diff.
        subproj = self.root / "subproj"
        subproj.mkdir()
        (subproj / "sub_untracked.py").write_text("x = 1\n", encoding="utf-8")
        sub_store = ledger_store.Ledger(subproj)
        sub_obj = {"kind": "dispatch", "id": "D-SUB"}
        sub_store.append(ledger_core.DISPATCH_REQUESTED, self.actor, sub_obj, {
            "dispatch_id": "D-SUB", "kind": "worker", "target": "DRW-0025/T03",
            "runner": {"channel": "local", "vendor": "offline", "model": "fixture"},
            "timeout_s": 120, "prompt": {"path": "dispatch/prompt.md", "sha256": "a" * 64},
            "fingerprint": "b" * 64, "stage": "build", "task_id": "T03",
        }, at="2026-11-25T10:01:40+08:00")
        sub_store.append(ledger_core.DISPATCH_STARTED, self.actor, sub_obj, {"dispatch_id": "D-SUB", "prompt_sha256": "a" * 64}, at="2026-11-25T10:01:41+08:00")
        supervisor_loop.write_inflight_meta(subproj, "D-SUB", run_id="run-sub", pid=424244)
        supervisor_loop.SupervisorLoop(
            subproj, supervisor_config.defaults(), now_fn=lambda: datetime(2026, 11, 25, 10, 1, 50, tzinfo=SHANGHAI),
            sleep_fn=fake.sleep, install_signals=False, is_pid_alive=fake_dead_probe,
        ).run(max_ticks=1)
        self.assertIn(b"sub_untracked.py", (subproj / "run" / "supervisor" / "patches" / "D-SUB.patch").read_bytes())

        # Broken .git file pointing to a nonexistent gitdir (R3-4) must fail-closed E_INTERNAL and NOT write dispatch.reconciled.
        broken_wt = self.root.parent / "broken_wt"
        broken_wt.mkdir()
        (broken_wt / ".git").write_text("gitdir: /nonexistent/codist-missing-gitdir\n", encoding="utf-8")
        broken_store = ledger_store.Ledger(broken_wt)
        broken_obj = {"kind": "dispatch", "id": "D-BROKEN"}
        broken_store.append(ledger_core.DISPATCH_REQUESTED, self.actor, broken_obj, {
            "dispatch_id": "D-BROKEN", "kind": "worker", "target": "DRW-0025/T03",
            "runner": {"channel": "local", "vendor": "offline", "model": "fixture"},
            "timeout_s": 120, "prompt": {"path": "dispatch/prompt.md", "sha256": "a" * 64},
            "fingerprint": "b" * 64, "stage": "build", "task_id": "T03",
        }, at="2026-11-25T10:01:51+08:00")
        broken_store.append(ledger_core.DISPATCH_STARTED, self.actor, broken_obj, {"dispatch_id": "D-BROKEN", "prompt_sha256": "a" * 64}, at="2026-11-25T10:01:52+08:00")
        supervisor_loop.write_inflight_meta(broken_wt, "D-BROKEN", run_id="run-broken", pid=424245)
        broken_before = (broken_wt / "ledger" / "current.jsonl").read_bytes()
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as broken_err:
            supervisor_loop.SupervisorLoop(
                broken_wt, supervisor_config.defaults(), now_fn=lambda: datetime(2026, 11, 25, 10, 1, 55, tzinfo=SHANGHAI),
                sleep_fn=fake.sleep, install_signals=False, is_pid_alive=fake_dead_probe,
            ).run(max_ticks=1)
        self.assertEqual(broken_err.exception.code, "E_INTERNAL")
        self.assertEqual((broken_wt / "ledger" / "current.jsonl").read_bytes(), broken_before)

        # Git diff capture failure must fail closed (E_INTERNAL) and NOT settle dispatch.reconciled.
        self._seed_orphan("D-0009", requested_at="2026-11-25T10:02:00+08:00", started_at="2026-11-25T10:02:01+08:00")
        supervisor_loop.write_inflight_meta(self.root, "D-0009", run_id="run-dead-09", pid=424249)
        before_fail_bytes = (self.root / "ledger" / "current.jsonl").read_bytes()
        with patch("codist.supervisor_loop.subprocess.run", side_effect=OSError("git unavailable")):
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as diff_err:
                supervisor_loop.SupervisorLoop(
                    self.root, supervisor_config.defaults(), now_fn=lambda: datetime(2026, 11, 25, 10, 3, 0, tzinfo=SHANGHAI),
                    sleep_fn=fake.sleep, install_signals=False, is_pid_alive=fake_dead_probe,
                ).run(max_ticks=1)
        self.assertEqual(diff_err.exception.code, "E_INTERNAL")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), before_fail_bytes)

        # Non-whitelisted reason in dispatch.reconciled must fail-closed.
        for bad_reason in ("timeout", "crash", "", 123):
            with self.assertRaises(ledger_core.PayloadSchemaError):
                ledger_core.validate_payload(ledger_core.DISPATCH_RECONCILED, {"dispatch_id": "D-9999", "reason": bad_reason})

    def test_corrupt_envelope_rejected(self) -> None:
        bad_payloads = (
            ("truncated", b'{"run_id": "d-0001", "terminal_state":'),
            ("wrong_duration_type", json.dumps({
                "run_id": "d-0001", "terminal_state": "ready_to_accept", "duration_s": "twelve",
                "receipt_path": None, "report_path": None, "suggested_action": "accept",
            }).encode("utf-8")),
            ("bool_duration", json.dumps({
                "run_id": "d-0001", "terminal_state": "ready_to_accept", "duration_s": True,
                "receipt_path": None, "report_path": None, "suggested_action": "accept",
            }).encode("utf-8")),
            ("missing_key", json.dumps({
                "run_id": "d-0001", "terminal_state": "ready_to_accept", "duration_s": 1.0,
                "receipt_path": None, "report_path": None,
            }).encode("utf-8")),
            ("extra_key", json.dumps({
                "run_id": "d-0001", "terminal_state": "ready_to_accept", "duration_s": 1.0,
                "receipt_path": None, "report_path": None, "suggested_action": "accept", "extra": 1,
            }).encode("utf-8")),
            ("run_id_mismatch", json.dumps({
                "run_id": "other-run", "terminal_state": "ready_to_accept", "duration_s": 1.0,
                "receipt_path": None, "report_path": None, "suggested_action": "accept",
            }).encode("utf-8")),
        )
        store = self._seed_orphan("D-0001")
        inbox = self.root / "run" / "inbox"
        inbox.mkdir(parents=True, exist_ok=True)
        ledger_before = (self.root / "ledger" / "current.jsonl").read_bytes()
        fake = _FakeClock(datetime(2026, 11, 25, 10, 1, 0, tzinfo=SHANGHAI))

        for label, raw in bad_payloads:
            with self.subTest(case=label):
                (inbox / "d-0001.done.json").write_bytes(raw)
                with self.assertRaises(supervisor_loop.SupervisorLoopError) as raised:
                    supervisor_loop.SupervisorLoop(
                        self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
                    ).run(max_ticks=1)
                self.assertEqual(raised.exception.code, "E_TYPE_MISMATCH")
                self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_before)

        # CLI path also fails closed with exit 2 and E_TYPE_MISMATCH on stderr without polluting ledger.
        (inbox / "d-0001.done.json").write_bytes(b"{broken")
        code, out, err = _run_cli("run", "--root", str(self.root), "--max-ticks", "1")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("E_TYPE_MISMATCH", err)
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_before)
        self.assertEqual(store.verify(), 2)

        # Multi-orphan atomicity: orphan 1 valid + orphan 2 truncated / lone surrogate / 310-digit int (R2-8) must write neither and leave HEAD unchanged.
        self._seed_orphan("D-0002", requested_at="2026-11-25T10:00:05+08:00", started_at="2026-11-25T10:00:06+08:00")
        ledger_two_before = (self.root / "ledger" / "current.jsonl").read_bytes()
        head_two_before = (self.root / "ledger" / "HEAD.json").read_bytes()
        (inbox / "d-0001.done.json").unlink()
        worker_notifier.deliver(
            self.root / "run",
            worker_notifier.DoneEnvelope("d-0001", worker_notifier.TerminalState.READY_TO_ACCEPT, 5.0, None, None, "accept"),
        )
        huge_int = "1" + "0" * 310
        for bad_second in (
            b'{"run_id":"d-0002"',
            b'{"duration_s":1.0,"receipt_path":null,"report_path":null,"run_id":"d-0002","suggested_action":"\\ud800","terminal_state":"ready_to_accept"}',
            f'{{"duration_s":{huge_int},"receipt_path":null,"report_path":null,"run_id":"d-0002","suggested_action":"accept","terminal_state":"ready_to_accept"}}'.encode("utf-8"),
        ):
            (inbox / "d-0002.done.json").write_bytes(bad_second)
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as multi_err:
                supervisor_loop.SupervisorLoop(
                    self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
                ).run(max_ticks=1)
            self.assertEqual(multi_err.exception.code, "E_TYPE_MISMATCH")
            self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_two_before)
            self.assertEqual((self.root / "ledger" / "HEAD.json").read_bytes(), head_two_before)

        # Duplicate envelope ownership (R2-3): two dispatches claiming the same inbox envelope must reject entire batch.
        (inbox / "d-0002.done.json").unlink()
        worker_notifier.deliver(
            self.root / "run",
            worker_notifier.DoneEnvelope("shared-run", worker_notifier.TerminalState.READY_TO_ACCEPT, 2.0, None, None, "accept"),
        )
        supervisor_loop.write_inflight_meta(self.root, "D-0001", run_id="shared-run", pid=111)
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="shared-run", pid=222)
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as dup_err:
            supervisor_loop.SupervisorLoop(
                self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
            ).run(max_ticks=1)
        self.assertEqual(dup_err.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_two_before)
        self.assertEqual((self.root / "ledger" / "HEAD.json").read_bytes(), head_two_before)

        # Physical hardlink aliasing across different inbox dirs (R3-2) rejected atomically; distinct case-only files accepted.
        inbox_a, inbox_b = self.root / "run" / "inbox_a", self.root / "run" / "inbox_b"
        inbox_a.mkdir(parents=True, exist_ok=True); inbox_b.mkdir(parents=True, exist_ok=True)
        link_src = inbox_a / "dup-link.done.json"
        link_src.write_bytes(canonical_bytes({
            "run_id": "dup-link", "terminal_state": "ready_to_accept", "duration_s": 2.0,
            "receipt_path": None, "report_path": None, "suggested_action": "accept",
        }))
        os.link(link_src, inbox_b / "dup-link.done.json")
        supervisor_loop.write_inflight_meta(self.root, "D-0001", run_id="dup-link", pid=111, inbox_dir="run/inbox_a")
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="dup-link", pid=222, inbox_dir="run/inbox_b")
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as link_err:
            supervisor_loop.SupervisorLoop(
                self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
            ).run(max_ticks=1)
        self.assertEqual(link_err.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_two_before)
        self.assertEqual((self.root / "ledger" / "HEAD.json").read_bytes(), head_two_before)

        distinct_case_env = canonical_bytes({
            "run_id": "same-run", "terminal_state": "ready_to_accept", "duration_s": 2.0,
            "receipt_path": None, "report_path": None, "suggested_action": "accept",
        })
        case_actions = supervisor_reconcile.SupervisorReconcile().plan(
            store.verified_events(),
            envelopes={
                "D-0001": supervisor_reconcile.EnvelopeSnapshot("same-run", "run/InboxCase/same-run.done.json", distinct_case_env, file_id=(1, 101)),
                "D-0002": supervisor_reconcile.EnvelopeSnapshot("same-run", "run/inboxcase/same-run.done.json", distinct_case_env, file_id=(1, 102)),
            },
            reconcile_at="2026-11-25T10:01:00+08:00",
            inflight={
                "D-0001": supervisor_reconcile.InflightMeta("D-0001", run_id="same-run", inbox_dir="run/InboxCase"),
                "D-0002": supervisor_reconcile.InflightMeta("D-0002", run_id="same-run", inbox_dir="run/inboxcase"),
            },
        )
        self.assertEqual([(a.dispatch_id, a.kind) for a in case_actions], [("D-0001", "record_ended"), ("D-0002", "record_ended")])

        # Trailing dot in token rejected directly (R3-6).
        with self.assertRaises(supervisor_reconcile.ReconcileError) as dot_tok:
            supervisor_reconcile.validate_safe_token("trailing.", "/run_id")
        self.assertEqual(dot_tok.exception.code, "E_TYPE_MISMATCH")

        # Windows drive/reserved segment in inbox_dir (R2-4) rejected on both write and read without reading outside root.
        self.home.mkdir(parents=True, exist_ok=True)
        outside_env = self.home / "outside.done.json"
        outside_env.write_bytes(canonical_bytes({
            "run_id": "outside", "terminal_state": "ready_to_accept", "duration_s": 1.0,
            "receipt_path": None, "report_path": None, "suggested_action": "accept",
        }))
        for bad_inbox in ("run/C:/escape", f"run/{self.home.as_posix()}", "run/D:rel", "run/CON/inbox", "run/dot./inbox"):
            with self.assertRaises(supervisor_reconcile.ReconcileError) as bad_dir_err:
                supervisor_reconcile.validate_rel_posix_dir(bad_inbox, "/inbox_dir")
            self.assertEqual(bad_dir_err.exception.code, "E_TYPE_MISMATCH")
        _write_json(
            self.root / "run" / "supervisor" / "inflight" / "D-0001.json",
            {"dispatch_id": "D-0001", "run_id": "outside", "inbox_dir": f"run/{self.home.as_posix()}"},
        )
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as win_path_err:
            supervisor_loop.SupervisorLoop(
                self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
            ).run(max_ticks=1)
        self.assertEqual(win_path_err.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_two_before)

        # Cross-ID isolation (R1-3): dispatch A expecting run_id="D-B" (missing) must NEVER borrow dispatch D-B's envelope (run_id="c").
        cross_events = store.verified_events()
        env_c = canonical_bytes({
            "run_id": "c", "terminal_state": "ready_to_accept", "duration_s": 2.0,
            "receipt_path": None, "report_path": None, "suggested_action": "accept",
        })
        actions_cross = supervisor_reconcile.SupervisorReconcile().plan(
            cross_events,
            envelopes={"D-0002": supervisor_reconcile.EnvelopeSnapshot("c", "run/inbox/c.done.json", env_c)},
            reconcile_at="2026-11-25T10:01:00+08:00",
            inflight={
                "D-0001": supervisor_reconcile.InflightMeta("D-0001", run_id="D-0002", pid=111),
                "D-0002": supervisor_reconcile.InflightMeta("D-0002", run_id="c", pid=222),
            },
            process_states={"D-0001": "alive", "D-0002": "dead"},
        )
        self.assertEqual([(a.dispatch_id, a.kind) for a in actions_cross], [("D-0001", "keep_running"), ("D-0002", "record_ended")])
        with self.assertRaises(supervisor_reconcile.ReconcileError) as wrong_snap:
            supervisor_reconcile.SupervisorReconcile().plan(
                cross_events,
                envelopes={"D-0001": supervisor_reconcile.EnvelopeSnapshot("c", "run/inbox/c.done.json", env_c)},
                reconcile_at="2026-11-25T10:01:00+08:00",
                inflight={"D-0001": supervisor_reconcile.InflightMeta("D-0001", run_id="D-0002", pid=111)},
            )
        self.assertEqual(wrong_snap.exception.code, "E_TYPE_MISMATCH")

        # Cross-restart duplicate claim (R3-3): D-0001 settles with shared-run on restart 1; restart 2 where D-0002 points to the same envelope must reject atomically.
        supervisor_loop.write_inflight_meta(self.root, "D-0001", run_id="shared-run", pid=111)
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="still-running", pid=222)
        first_sum = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
            install_signals=False, is_pid_alive=lambda _pid: "alive",
        ).run(max_ticks=1)
        self.assertEqual(first_sum.reconcile, supervisor_reconcile.ReconcileSummary(2, 1, 0, 1, ()))
        after_first_ledger = (self.root / "ledger" / "current.jsonl").read_bytes()
        after_first_head = (self.root / "ledger" / "HEAD.json").read_bytes()
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="shared-run", pid=222)
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as cross_restart_err:
            supervisor_loop.SupervisorLoop(
                self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
                install_signals=False, is_pid_alive=lambda _pid: "alive",
            ).run(max_ticks=1)
        self.assertEqual(cross_restart_err.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), after_first_ledger)
        self.assertEqual((self.root / "ledger" / "HEAD.json").read_bytes(), after_first_head)

        # Cross-restart hardlink re-claim of D-0001's historical envelope at a different path (R4-1) must also reject atomically.
        inbox_relink = self.root / "run" / "inbox_relink"
        inbox_relink.mkdir(parents=True, exist_ok=True)
        os.link(inbox / "shared-run.done.json", inbox_relink / "shared-run.done.json")
        supervisor_loop.write_inflight_meta(self.root, "D-0002", run_id="shared-run", pid=222, inbox_dir="run/inbox_relink")
        with self.assertRaises(supervisor_loop.SupervisorLoopError) as relink_err:
            supervisor_loop.SupervisorLoop(
                self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
                install_signals=False, is_pid_alive=lambda _pid: "alive",
            ).run(max_ticks=1)
        self.assertEqual(relink_err.exception.code, "E_TYPE_MISMATCH")
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), after_first_ledger)
        self.assertEqual((self.root / "ledger" / "HEAD.json").read_bytes(), after_first_head)

        # Historical inode reuse (R4-1): same historical file_id reused by a brand-new envelope (different path, run_id, sha256) must NOT be falsely rejected!
        hist_events = store.verified_events()
        d1_ended = [e for e in hist_events if e["type"] == ledger_core.DISPATCH_ENDED and e["payload"]["dispatch_id"] == "D-0001"][0]
        reused_fid = tuple(d1_ended["payload"]["excerpt"]["envelope_file_id"])
        fresh_env = canonical_bytes({
            "run_id": "fresh-after-unlink", "terminal_state": "ready_to_accept", "duration_s": 3.0,
            "receipt_path": None, "report_path": None, "suggested_action": "accept",
        })
        reused_actions = supervisor_reconcile.SupervisorReconcile().plan(
            hist_events,
            envelopes={"D-0002": supervisor_reconcile.EnvelopeSnapshot("fresh-after-unlink", "run/inbox/fresh-after-unlink.done.json", fresh_env, file_id=reused_fid)},
            reconcile_at="2026-11-25T10:01:00+08:00",
            inflight={"D-0002": supervisor_reconcile.InflightMeta("D-0002", run_id="fresh-after-unlink", pid=222)},
        )
        self.assertEqual([(a.dispatch_id, a.kind) for a in reused_actions], [("D-0002", "record_ended")])

    def test_orphan_alive_process_not_settled_or_redispatched(self) -> None:
        store = self._seed_orphan("D-0003")
        supervisor_loop.write_inflight_meta(self.root, "D-0003", run_id="run-live-03", pid=999003)
        # Also seed an orphan with NO inflight/PID metadata (unknown) and one whose PID probe fails (R2-1 -> unknown).
        self._seed_orphan("D-0004", requested_at="2026-11-25T10:00:05+08:00", started_at="2026-11-25T10:00:06+08:00")
        self._seed_orphan("D-0006", requested_at="2026-11-25T10:00:07+08:00", started_at="2026-11-25T10:00:08+08:00")
        supervisor_loop.write_inflight_meta(self.root, "D-0006", run_id="run-probe-err", pid=999006)
        ledger_before = (self.root / "ledger" / "current.jsonl").read_bytes()
        probed: list[int] = []

        def fake_alive_probe(pid: int) -> str:
            probed.append(pid)
            if pid == 999006:
                raise OSError("transient process query failure")
            return "alive" if pid == 999003 else "dead"

        fake = _FakeClock(datetime(2026, 11, 25, 10, 1, 0, tzinfo=SHANGHAI))
        summary = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
            install_signals=False, is_pid_alive=fake_alive_probe,
            diff_provider=lambda _root: (_ for _ in ()).throw(AssertionError("must not diff alive/unknown process")),
        ).run(max_ticks=1)

        self.assertEqual(probed, [999003, 999006])
        self.assertEqual(summary.reconcile, supervisor_reconcile.ReconcileSummary(3, 0, 0, 3, ()))
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_before)
        self.assertFalse((self.root / "run" / "supervisor" / "patches").exists())
        folded = supervisor_reconcile.SupervisorReconcile.fold(store.verified_events())
        self.assertEqual([o.dispatch_id for o in folded.in_flight], ["D-0003", "D-0004", "D-0006"])
        self.assertEqual((folded.ended_ids, folded.reconciled_ids), (frozenset(), frozenset()))
        kept_reasons = {e["data"]["dispatch_id"]: e["data"]["reason"] for e in supervisor_loop.read_ops_logs(self.root) if e.get("event") == "supervisor.reconcile_kept"}
        self.assertEqual(kept_reasons, {"D-0003": "process_alive", "D-0004": "process_unknown", "D-0006": "process_unknown"})

        # Once natural terminal envelope arrives later for D-0003, next cold start settles D-0003 while D-0004/D-0006 stay kept.
        worker_notifier.deliver(
            self.root / "run",
            worker_notifier.DoneEnvelope("run-live-03", worker_notifier.TerminalState.READY_TO_ACCEPT, 22.0, None, None, "accept"),
        )
        fake2 = _FakeClock(datetime(2026, 11, 25, 10, 2, 0, tzinfo=SHANGHAI))
        summary2 = supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake2.now, sleep_fn=fake2.sleep,
            install_signals=False, is_pid_alive=fake_alive_probe,
        ).run(max_ticks=1)
        self.assertEqual(summary2.reconcile, supervisor_reconcile.ReconcileSummary(3, 1, 0, 2, ()))
        self.assertEqual([o.dispatch_id for o in supervisor_reconcile.SupervisorReconcile.fold(store.verified_events()).in_flight], ["D-0004", "D-0006"])
        # Direct OS probe boundary (R2-1 + R3-5): invalid/out-of-range PID or OS query error returns "unknown", never "dead".
        from unittest import mock
        self.assertEqual(supervisor_loop._default_is_pid_alive(0), "unknown")
        self.assertEqual(supervisor_loop._default_is_pid_alive((1 << 32) + 999999), "unknown")
        self.assertEqual(supervisor_loop._default_is_pid_alive(1 << 64), "unknown")
        self.assertEqual(supervisor_loop._default_is_pid_alive(os.getpid()), "alive")
        if os.name == "nt":
            with mock.patch.object(supervisor_loop._k32, "OpenProcess", return_value=0), mock.patch.object(supervisor_loop.ctypes, "get_last_error", return_value=8):
                self.assertEqual(supervisor_loop._default_is_pid_alive(999999), "unknown")
            with mock.patch.object(supervisor_loop._k32, "OpenProcess", return_value=1), mock.patch.object(supervisor_loop._k32, "GetExitCodeProcess", return_value=0), mock.patch.object(supervisor_loop._k32, "CloseHandle", return_value=1):
                self.assertEqual(supervisor_loop._default_is_pid_alive(999999), "unknown")
        else:
            import errno
            with mock.patch.object(supervisor_loop.os, "kill", side_effect=OSError(errno.EINVAL, "einval")):
                self.assertEqual(supervisor_loop._default_is_pid_alive(999999), "unknown")
        # End-to-end default probe with out-of-range PID (R3-5): must keep running (process_unknown), no diff, no ledger write.
        big_root = self.root.parent / "big_pid_root"
        big_root.mkdir()
        big_store = ledger_store.Ledger(big_root)
        big_obj = {"kind": "dispatch", "id": "D-BIGPID"}
        big_store.append(ledger_core.DISPATCH_REQUESTED, self.actor, big_obj, {
            "dispatch_id": "D-BIGPID", "kind": "worker", "target": "DRW-0025/T03",
            "runner": {"channel": "local", "vendor": "offline", "model": "fixture"},
            "timeout_s": 120, "prompt": {"path": "dispatch/prompt.md", "sha256": "a" * 64},
            "fingerprint": "b" * 64, "stage": "build", "task_id": "T03",
        }, at="2026-11-25T10:02:10+08:00")
        big_store.append(ledger_core.DISPATCH_STARTED, self.actor, big_obj, {"dispatch_id": "D-BIGPID", "prompt_sha256": "a" * 64}, at="2026-11-25T10:02:11+08:00")
        supervisor_loop.write_inflight_meta(big_root, "D-BIGPID", run_id="run-bigpid", pid=(1 << 32) + 999999)
        big_before = (big_root / "ledger" / "current.jsonl").read_bytes()
        big_sum = supervisor_loop.SupervisorLoop(
            big_root, supervisor_config.defaults(), now_fn=lambda: datetime(2026, 11, 25, 10, 2, 20, tzinfo=SHANGHAI),
            sleep_fn=fake.sleep, install_signals=False,
            diff_provider=lambda _root: (_ for _ in ()).throw(AssertionError("must not diff out-of-range PID")),
        ).run(max_ticks=1)
        self.assertEqual(big_sum.reconcile, supervisor_reconcile.ReconcileSummary(1, 0, 0, 1, ()))
        self.assertEqual((big_root / "ledger" / "current.jsonl").read_bytes(), big_before)

    def test_reconciled_event_preserves_attempts_backoff_and_history_replay(self) -> None:
        store = ledger_store.Ledger(self.root)
        drawing = {
            "schema": "codist/drawing@7", "drawing_id": "DRW-0025", "revision": 1, "milestone": "M9",
            "prd": {"id": "PRD-0001", "rev": 40, "hash": "a" * 64},
            "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 36, "hash": "b" * 64}},
            "tasks": [{"task_id": "T03", "title": "supervisor_reconcile", "traces": {"ac_refs": ["AC-198"]}}],
            "forbidden": ["ledger/**"],
        }
        drw_path = self.root / "drawings" / "DRW-0025.md"
        drw_path.parent.mkdir(parents=True, exist_ok=True)
        fence = "`" * 3
        drw_path.write_text(f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8")
        fixture_append(store,
            "prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": 40},
            {
                "prd_id": "PRD-0001", "revision": 40, "prd_hash": "a" * 64, "digest": "c" * 64,
                "title": "codist", "req_count": 1, "ac_count": 1,
                "confirmed_by": "operator", "confirmed_at": "2026-11-25T08:00:00+08:00",
            },
            at="2026-11-25T08:00:00+08:00",
        )
        fixture_append(store,
            "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": "DRW-0025", "rev": 1},
            {
                "drawing_id": "DRW-0025", "revision": 1, "prd": drawing["prd"],
                "drawing_hash": drawing_schema.drawing_hash(drawing), "json_hash": "d" * 64,
                "task_ids": ["T03"], "milestone": "M9",
            },
            at="2026-11-25T08:05:00+08:00",
        )
        store.append(
            ledger_core.DRAWING_ACTIVATED, self.actor, {"kind": "drawing", "id": "DRW-0025", "rev": 1},
            {"drawing": {"id": "DRW-0025", "rev": 1}}, at="2026-11-25T08:06:00+08:00",
        )
        store.append(
            "task.activated", self.actor, {"kind": "task", "id": "DRW-0025/T03"},
            {"task_id": "T03", "drawing_id": "DRW-0025"}, at="2026-11-25T08:07:00+08:00",
        )
        self._seed_ended_failure("D-HIST-1", at_base="2026-11-25T09:00")

        view_now = datetime(2026, 11, 25, 11, 0, 0, tzinfo=SHANGHAI)
        l1_before = ledger_view.build_tier(self.root, 1, now=view_now)
        l2_before = ledger_view.build_tier(self.root, 2, now=view_now)
        fold_before = supervisor_reconcile.SupervisorReconcile.fold(store.verified_events())
        self.assertEqual(json.loads(l1_before)["current_task"]["attempt"], 1)
        self.assertEqual((fold_before.attempts_by_task["DRW-0025/T03"], fold_before.backoff_tier_by_task["DRW-0025/T03"]), (1, 1))

        # Interrupted dispatch D-INT-2 reconciled without dispatch.ended.
        self._seed_orphan("D-INT-2", requested_at="2026-11-25T10:00:00+08:00", started_at="2026-11-25T10:00:01+08:00")
        _write_json(self.root / "run" / "supervisor" / "inflight" / "D-INT-2.json", {"dispatch_id": "D-INT-2", "pid": 888002})
        fake = _FakeClock(datetime(2026, 11, 25, 10, 10, 0, tzinfo=SHANGHAI))
        supervisor_loop.SupervisorLoop(
            self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep,
            install_signals=False, is_pid_alive=lambda _pid: False, diff_provider=lambda _root: b"",
        ).run(max_ticks=1)

        events = store.verified_events()
        self.assertEqual([e for e in events if e["type"] == ledger_core.DISPATCH_ENDED and e["payload"]["dispatch_id"] == "D-INT-2"], [])
        self.assertEqual(len([e for e in events if e["type"] == ledger_core.DISPATCH_RECONCILED and e["payload"]["dispatch_id"] == "D-INT-2"]), 1)
        fold_after = supervisor_reconcile.SupervisorReconcile.fold(events)
        self.assertEqual(fold_after.in_flight, ())
        self.assertEqual(fold_after.attempts_by_task, fold_before.attempts_by_task)
        self.assertEqual(fold_after.backoff_tier_by_task, fold_before.backoff_tier_by_task)

        # Full ledger verify CLI (both --full and --schema) must exit 0 on the mixed ledger.
        for mode in ("--full", "--schema"):
            proc = subprocess.run(
                [sys.executable, "-m", "codist.ledger", "verify", mode, "--root", str(self.root)],
                capture_output=True, text=True, encoding="utf-8", env=_subprocess_env(self.home), check=False, timeout=30,
            )
            self.assertEqual(proc.returncode, 0, f"ledger verify {mode} failed: {proc.stdout}{proc.stderr}")

        # Delete HEAD.json cache and rebuild L1/L2 views; verify exact parity with pre-interruption state.
        head_file = self.root / "ledger" / "HEAD.json"
        if head_file.exists():
            head_file.unlink()
        self.assertEqual(ledger_view.build_tier(self.root, 1, now=view_now), l1_before)
        self.assertEqual(ledger_view.build_tier(self.root, 2, now=view_now), l2_before)
        self.assertEqual(ledger_store.recover(self.root), len(events))
        self.assertEqual(store.verify(), len(events))

    def test_domain_purity_lifecycle_guards_and_lock_before_reconcile(self) -> None:
        store = self._seed_orphan("D-0005")
        events = store.verified_events()
        # Domain reconcile accepts only pure data (no is_pid_alive callback, zero file IO).
        self.assertNotIn("is_pid_alive", inspect.signature(supervisor_reconcile.SupervisorReconcile.plan).parameters)
        with patch("builtins.open", side_effect=AssertionError("domain must not perform file IO")):
            actions = supervisor_reconcile.SupervisorReconcile().plan(
                events, envelopes={}, reconcile_at="2026-11-25T10:05:00+08:00", process_states={"D-0005": "dead"},
            )
            actions_unknown = supervisor_reconcile.SupervisorReconcile().plan(
                events, envelopes={}, reconcile_at="2026-11-25T10:05:00+08:00",
            )
        self.assertEqual((len(actions), actions[0].kind), (1, "record_reconciled"))
        self.assertEqual((len(actions_unknown), actions_unknown[0].kind, actions_unknown[0].reason), (1, "keep_running", "process_unknown"))

        # Holding the single-instance lock must reject second instance before reconcile touches ledger.
        ledger_before = (self.root / "ledger" / "current.jsonl").read_bytes()
        fake = _FakeClock(datetime(2026, 11, 25, 10, 5, 0, tzinfo=SHANGHAI))
        with supervisor_loop.SupervisorLock(self.root, now_fn=fake.now):
            with self.assertRaises(supervisor_loop.SupervisorAlreadyRunningError):
                supervisor_loop.SupervisorLoop(
                    self.root, supervisor_config.defaults(), now_fn=fake.now, sleep_fn=fake.sleep, install_signals=False,
                ).run(max_ticks=1)
        self.assertEqual((self.root / "ledger" / "current.jsonl").read_bytes(), ledger_before)

        # Lifecycle & capability guards on dispatch.reconciled.
        with self.assertRaises(ledger_core.CapabilityError):
            store.append(
                ledger_core.DISPATCH_RECONCILED, {"role": "worker", "id": "w1"},
                {"kind": "dispatch", "id": "D-0005"}, {"dispatch_id": "D-0005", "reason": "supervisor_interrupted"},
                at="2026-11-25T10:05:00+08:00",
            )
        with self.assertRaises(ledger_core.DispatchLifecycleError):
            store.append(
                ledger_core.DISPATCH_RECONCILED, self.actor,
                {"kind": "dispatch", "id": "D-NO-START"}, {"dispatch_id": "D-NO-START", "reason": "supervisor_interrupted"},
                at="2026-11-25T10:05:00+08:00",
            )
        store.append(
            ledger_core.DISPATCH_RECONCILED, self.actor,
            {"kind": "dispatch", "id": "D-0005"}, {"dispatch_id": "D-0005", "reason": "supervisor_interrupted"},
            at="2026-11-25T10:05:00+08:00",
        )
        with self.assertRaises(ledger_core.DispatchLifecycleError):
            store.append(
                ledger_core.DISPATCH_RECONCILED, self.actor,
                {"kind": "dispatch", "id": "D-0005"}, {"dispatch_id": "D-0005", "reason": "supervisor_interrupted"},
                at="2026-11-25T10:06:00+08:00",
            )
        with self.assertRaises(ledger_core.DispatchLifecycleError):
            store.append(
                ledger_core.DISPATCH_ENDED, self.actor,
                {"kind": "dispatch", "id": "D-0005"},
                {"dispatch_id": "D-0005", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {}, "tier": None, "blocked_code": None},
                at="2026-11-25T10:06:00+08:00",
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
