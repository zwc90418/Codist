"""Offline acceptance for supervisor_loop: single-instance lock, tick loop, heartbeat, rotation, logs."""

from __future__ import annotations

import errno, io, json, os, signal, subprocess, sys, time, unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import ledger_store, supervisor, supervisor_config, supervisor_loop
from codist.canonical import canonical_bytes

ROOT_SRC = Path(__file__).resolve().parents[1] / "src"
SHANGHAI = timezone(timedelta(hours=8))


def _subprocess_env(home: Path) -> dict[str, str]:
    env = os.environ.copy()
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
            self.assertIn("E_SUPERVISOR_ALREADY_RUNNING", err2)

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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
