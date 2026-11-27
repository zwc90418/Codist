"""Offline acceptance for DRW-0040 T01: unconditional supervisor run lease guard."""

from __future__ import annotations

import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import channel_adapter, ledger_core, ledger_store, supervisor, supervisor_lease, supervisor_loop
from tests.support import DSH_ENV_KEYS

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 7, 16, 0, tzinfo=SHANGHAI)


def _run_cli(*argv: str, env_overrides: dict[str, str] | None = None) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    ctx = patch.dict(os.environ, env_overrides, clear=False) if env_overrides is not None else None
    if ctx is not None:
        ctx.start()
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = supervisor.main(list(argv))
    finally:
        if ctx is not None:
            ctx.stop()
    return code, stdout.getvalue(), stderr.getvalue()


class RunGuard(unittest.TestCase):
    def setUp(self) -> None:
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.base = base
        self.home = base / "codist_home"
        self.root = base / "project"
        self.root.mkdir()
        self.store = ledger_store.Ledger(self.root)
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}, clear=False))
        for key in (*supervisor_lease.ENV_KEYS, *DSH_ENV_KEYS, "CODIST_LIVE_PROBE"):
            os.environ.pop(key, None)
        self.enterContext(patch.object(channel_adapter._default, "_live_probe", False))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def _assert_no_lease_in_worktree(self) -> None:
        found = [p for p in self.root.rglob("*") if p.name.casefold() == "lease.json"]
        self.assertEqual(found, [], f"lease.json must never exist in worktree: {found}")

    def _events(self, *types: str) -> list[dict]:
        if not (self.root / "ledger").exists() or ledger_store.empty_skeleton(self.root):
            return []
        events = self.store.verified_events()
        return [ev for ev in events if ev["type"] in types] if types else events

    def test_foreign_live_lease_refused(self) -> None:
        guard = supervisor.SupervisorLeaseGuard(
            self.root,
            codist_home=self.home,
            now_fn=lambda: NOW,
            key_fn=lambda: "foreign_" + "a" * 32,
            ledger=self.store,
        )
        foreign = guard.bind("sup-foreign-live", supervisor_pid=os.getpid(), now=NOW)
        foreign_bytes = guard.store.path.read_bytes()

        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, out, err = _run_cli("run", "--root", str(self.root), "--max-ticks", "1")

        self.assertEqual(code, 2, f"unauthenticated run with foreign active lease must be refused: out={out!r} err={err!r}")
        self.assertEqual(out, "")
        self.assertIn("E_SCOPE_DRIFT", err)
        self.assertNotIn(foreign.lease_key, err)
        self.assertEqual(guard.store.path.read_bytes(), foreign_bytes)
        self.assertFalse((self.root / "run" / "supervisor").exists())
        self.assertEqual(self._events(ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED), [])
        denials = self._events("capability.denied")
        self.assertEqual(len(denials), 1)
        self.assertEqual(denials[0]["payload"]["attempted_type"], "supervisor.run")
        self.assertEqual(denials[0]["payload"]["actor_role"], "unknown")
        self.assertNotIn(foreign.lease_key, json.dumps(denials[0]))
        self._assert_no_lease_in_worktree()

        # Non-bootstrap foreign lease with a dead PID must ALSO be refused (never treated as dead bootstrap).
        dead_root = self.base / "dead_foreign_project"
        dead_root.mkdir()
        dead_store = ledger_store.Ledger(dead_root)
        dead_guard = supervisor.SupervisorLeaseGuard(
            dead_root,
            codist_home=self.home,
            now_fn=lambda: NOW,
            key_fn=lambda: "deadforeign_" + "b" * 32,
            ledger=dead_store,
        )
        dead_foreign = dead_guard.bind("sup-foreign-session", supervisor_pid=999999, now=NOW)
        dead_bytes = dead_guard.store.path.read_bytes()
        with (
            patch.object(supervisor.clock, "utc_now", return_value=NOW),
            patch.object(supervisor_loop, "_default_is_pid_alive", return_value="dead"),
        ):
            d_code, d_out, d_err = _run_cli("run", "--root", str(dead_root), "--max-ticks", "1")
        self.assertEqual((d_code, d_out), (2, ""))
        self.assertIn("E_SCOPE_DRIFT", d_err)
        self.assertNotIn(dead_foreign.lease_key, d_err)
        self.assertEqual(dead_guard.store.path.read_bytes(), dead_bytes)
        self.assertEqual(
            [e for e in dead_store.verified_events() if e["type"] in (ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED)],
            [],
        )

    def test_in_repo_codist_home_rejected_without_bypass(self) -> None:
        in_repo_home = self.root / ".codist"
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, out, err = _run_cli(
                "run", "--root", str(self.root), "--max-ticks", "1",
                env_overrides={"CODIST_HOME": str(in_repo_home)},
            )
        self.assertEqual((code, out), (2, ""), f"in-repo CODIST_HOME must not bypass run guard: out={out!r} err={err!r}")
        self.assertIn("E_FIELD_OUT_OF_RANGE", err)
        self.assertFalse((self.root / "run" / "supervisor").exists())
        self.assertEqual(self._events(ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED), [])
        self._assert_no_lease_in_worktree()

    def test_bootstrap_recovery_and_authorized_run_lifecycle(self) -> None:
        guard = supervisor.SupervisorLeaseGuard(self.root, codist_home=self.home, now_fn=lambda: NOW, ledger=self.store)

        # 1. Unleased project without credentials -> bootstraps out-of-repo lease, logs verifiable fact, releases on exit.
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, out, err = _run_cli("run", "--root", str(self.root), "--max-ticks", "1", "--json")
        self.assertEqual((code, err), (0, ""), f"unleased bootstrap run failed: out={out!r} err={err!r}")
        self.assertTrue(json.loads(out)["ok"])
        self.assertFalse(guard.store.path.exists(), "bootstrap lease must be released on clean exit")
        boot_logs = [e for e in supervisor_loop.read_ops_logs(self.root) if e.get("event") == "supervisor.lease.bootstrapped"]
        self.assertEqual(len(boot_logs), 1)
        self.assertEqual(boot_logs[0]["data"]["epoch"], 1)
        self.assertEqual(boot_logs[0]["data"]["recovered"], False)
        self.assertEqual(boot_logs[0]["data"]["supervisor_pid"], os.getpid())
        self.assertTrue(boot_logs[0]["data"]["session_id"].startswith("bootstrap:"))
        self.assertNotIn("lease_key", boot_logs[0]["data"])
        self._assert_no_lease_in_worktree()

        # 2. Dead bootstrap lease left after hard kill -> recovered atomically via rotate (epoch 2) and released on exit.
        stale = guard.bind("bootstrap:424242:deadbeef", supervisor_pid=424242, now=NOW)
        t2 = NOW + timedelta(seconds=10)
        with (
            patch.object(supervisor.clock, "utc_now", return_value=t2),
            patch.object(supervisor_loop, "_default_is_pid_alive", return_value="dead"),
        ):
            r_code, r_out, r_err = _run_cli("run", "--root", str(self.root), "--max-ticks", "1", "--json")
        self.assertEqual((r_code, r_err), (0, ""), f"dead bootstrap recovery failed: out={r_out!r} err={r_err!r}")
        self.assertTrue(json.loads(r_out)["ok"])
        self.assertFalse(guard.store.path.exists())
        boot_logs_after = [e for e in supervisor_loop.read_ops_logs(self.root) if e.get("event") == "supervisor.lease.bootstrapped"]
        self.assertEqual(len(boot_logs_after), 2)
        self.assertEqual(boot_logs_after[-1]["data"]["epoch"], stale.epoch + 1)
        self.assertEqual(boot_logs_after[-1]["data"]["recovered"], True)
        self.assertNotIn(stale.lease_key, json.dumps(boot_logs_after[-1]))

        # 3. Authenticated supervisor caller -> authorized without bootstrap, external lease preserved on exit.
        t3 = NOW + timedelta(seconds=20)
        ext = guard.bind("sup-auth-session", supervisor_pid=os.getpid(), now=t3)
        ext_bytes = guard.store.path.read_bytes()
        valid_env = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": ext.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(ext.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": ext.lease_key,
        }
        with patch.object(supervisor.clock, "utc_now", return_value=t3):
            a_code, a_out, a_err = _run_cli(
                "run", "--root", str(self.root), "--max-ticks", "1", "--json", env_overrides=valid_env,
            )
        self.assertEqual((a_code, a_err), (0, ""), f"authorized supervisor run failed: out={a_out!r} err={a_err!r}")
        self.assertTrue(json.loads(a_out)["ok"])
        self.assertEqual(guard.store.path.read_bytes(), ext_bytes, "external lease must remain intact after run exit")
        self.assertEqual(
            len([e for e in supervisor_loop.read_ops_logs(self.root) if e.get("event") == "supervisor.lease.bootstrapped"]),
            2,
        )

        # 4. Worker credentials -> refused with E_SCOPE_DRIFT even when credentials are supplied.
        with patch.object(supervisor.clock, "utc_now", return_value=t3):
            w_code, w_out, w_err = _run_cli(
                "run", "--root", str(self.root), "--max-ticks", "1",
                env_overrides={"CODIST_SUPERVISOR_ROLE": "worker", "CODIST_SUPERVISOR_ACTOR_ID": "w-01"},
            )
        self.assertEqual((w_code, w_out), (2, ""))
        self.assertIn("E_SCOPE_DRIFT", w_err)
        self.assertEqual(guard.store.path.read_bytes(), ext_bytes)
        self._assert_no_lease_in_worktree()


if __name__ == "__main__":
    unittest.main()
