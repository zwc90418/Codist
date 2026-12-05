"""Offline acceptance for DRW-0030 T01: out-of-repo supervisor_lease, role/epoch guard, and single-session isolation."""

from __future__ import annotations

import importlib
import importlib.util
import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import drawing_registry, ledger_store, supervisor, supervisor_budget, supervisor_config, supervisor_queue
from codist.declarations import drawing_hash
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 4, 30, 0, tzinfo=SHANGHAI)
AT = NOW.isoformat()
VALIDATOR = {"role": "validator", "id": "fixture-validator"}
PRD = {"id": "PRD-0001", "rev": 40, "hash": "a" * 64}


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


def _seed_project(root: Path) -> ledger_store.Ledger:
    root.mkdir(parents=True, exist_ok=True)
    store = ledger_store.Ledger(root)
    for owner in ("DRW-0001", "DRW-0002", "DRW-0003"):
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": owner,
            "revision": 1,
            "milestone": "M9",
            "prd": PRD,
            "tasks": [{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-180"]}}],
        }
        path = root / "drawings" / f"{owner}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        fence = "`" * 3
        path.write_text(f"{fence}codist-drawing\n{json.dumps(block)}\n{fence}\n", encoding="utf-8")
        digest = drawing_hash(block)
        drawing_registry.append_registry(
            root,
            {"drawing_id": owner, "revision": 1, "drawing_hash": digest, "prd_hash": PRD["hash"], "at": AT},
        )
        fixture_append(store,
            "drawing.validated",
            VALIDATOR,
            {"kind": "drawing", "id": owner, "rev": 1},
            {
                "drawing_id": owner,
                "revision": 1,
                "drawing_hash": digest,
                "json_hash": "d" * 64,
                "prd": PRD,
                "task_ids": ["T01"],
                "milestone": "M9",
            },
            at=AT,
        )
    return store


def _seed_awaiting_budget(root: Path) -> None:
    cfg = supervisor_config.defaults()
    budget = supervisor_budget.SupervisorBudget(root, cfg, now_fn=lambda: NOW)
    budget.begin_run(
        dispatch_id="D-lease-01",
        run_id="R-lease-01",
        target="DRW-0001/T01",
        worker_type="code",
        started_at=AT,
        timeout_s=3600,
        now=NOW,
    )
    later = NOW + timedelta(seconds=cfg.budget_for("code") + 5)
    decision = budget.evaluate(now=later)
    assert decision.action == "wake", decision


class Lease(unittest.TestCase):
    def setUp(self) -> None:
        tmp = self.enterContext(TemporaryDirectory())
        self.base = Path(tmp).resolve()
        self.home = self.base / "codist_home"
        self.project_a = self.base / "project_alpha"
        self.project_b = self.base / "project_beta"
        self.store_a = _seed_project(self.project_a)
        _seed_awaiting_budget(self.project_a)
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        for key in (
            "CODIST_SUPERVISOR_ROLE",
            "CODIST_SUPERVISOR_SESSION_ID",
            "CODIST_SUPERVISOR_EPOCH",
            "CODIST_SUPERVISOR_LEASE_KEY",
            "CODIST_SUPERVISOR_ACTOR_ID",
        ):
            os.environ.pop(key, None)

    def _require_impl(self):
        spec = importlib.util.find_spec("codist.supervisor_lease")
        self.assertIsNotNone(spec, "codist.supervisor_lease is not implemented yet")
        guard_cls = getattr(supervisor, "SupervisorLeaseGuard", None)
        self.assertIsNotNone(guard_cls, "supervisor.SupervisorLeaseGuard is not implemented yet")
        lease_mod = importlib.import_module("codist.supervisor_lease")
        return lease_mod, guard_cls

    def _denials(self, store: ledger_store.Ledger) -> list[dict]:
        return [e for e in store.verified_events() if e["type"] == "capability.denied"]

    def _assert_no_lease_in_worktree(self, root: Path) -> None:
        found = [p for p in root.rglob("*") if p.name.casefold() == "lease.json"]
        self.assertEqual(found, [], f"lease.json must never exist in worktree: {found}")

    def _assert_secret_absent(self, root: Path, *secrets: str) -> None:
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            raw = path.read_bytes()
            for secret in secrets:
                self.assertNotIn(secret.encode("utf-8"), raw, f"lease_key leaked into {path}")

    def test_denied_for_worker_and_stale_epoch(self) -> None:
        # First probe the real CLI with a worker identity before lease module check
        pre_code, _, pre_err = _run_cli(
            "queue", "add", "DRW-0001", "--root", str(self.project_a), "--json",
            env_overrides={"CODIST_SUPERVISOR_ROLE": "worker", "CODIST_SUPERVISOR_ACTOR_ID": "worker-probe"},
        )
        self.assertEqual(pre_code, 2, f"Worker queue add must be rejected, got code={pre_code} err={pre_err!r}")
        self.assertIn("E_SCOPE_DRIFT", pre_err)
        self.assertGreaterEqual(len(self._denials(self.store_a)), 1)

        lease_mod, guard_cls = self._require_impl()
        keys = iter(["k1_" + "a" * 32, "k2_" + "b" * 32])
        guard = guard_cls(self.project_a, now_fn=lambda: NOW, key_fn=lambda: next(keys))

        # Bind epoch 1 lease strictly outside worktree
        lease1 = guard.bind("sup-sess-01", supervisor_pid=43210, now=NOW)
        self.assertEqual(lease1.supervisor_pid, 43210)
        self.assertEqual(lease1.session_id, "sup-sess-01")
        self.assertEqual(lease1.epoch, 1)
        self.assertEqual(lease1.lease_key, "k1_" + "a" * 32)
        self.assertTrue(guard.store.path.is_file())
        self.assertTrue(guard.store.path.resolve().is_relative_to((self.home / "runtime").resolve()))
        self._assert_no_lease_in_worktree(self.project_a)

        disk1 = json.loads(guard.store.path.read_text(encoding="utf-8"))
        for field in ("supervisor_pid", "session_id", "epoch", "lease_key"):
            self.assertIn(field, disk1)
        self.assertEqual(disk1["epoch"], 1)
        self.assertNotIn("lease_key", lease1.public_view())
        self.assertNotIn(lease1.lease_key, repr(lease1))

        # Valid active supervisor session succeeds via real CLI and guard
        valid_env1 = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease1.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease1.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease1.lease_key,
        }
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, out, err = _run_cli("queue", "add", "DRW-0001", "--root", str(self.project_a), "--json", env_overrides=valid_env1)
        self.assertEqual((code, err), (0, ""), f"active supervisor queue add failed: {err}")
        self.assertTrue(json.loads(out)["ok"])

        lease1_bytes = guard.store.path.read_bytes()
        queue_bytes = (self.project_a / supervisor_queue.QUEUE_PATH).read_bytes()
        budget_bytes = (self.project_a / supervisor_budget.BUDGET_PATH).read_bytes()

        # Worker & Reviewer & missing/forged key callers: 100% denied across 换图(queue), 交接(handover), 裁决(intervene/adjudicate)
        bad_identities = [
            ("worker", "worker-01", {"CODIST_SUPERVISOR_ROLE": "worker", "CODIST_SUPERVISOR_ACTOR_ID": "worker-01"}),
            ("worker", "worker-stolen-key", {
                "CODIST_SUPERVISOR_ROLE": "worker",
                "CODIST_SUPERVISOR_SESSION_ID": lease1.session_id,
                "CODIST_SUPERVISOR_EPOCH": "1",
                "CODIST_SUPERVISOR_LEASE_KEY": lease1.lease_key,
                "CODIST_SUPERVISOR_ACTOR_ID": "worker-stolen-key",
            }),
            ("reviewer", "reviewer-01", {"CODIST_SUPERVISOR_ROLE": "reviewer", "CODIST_SUPERVISOR_ACTOR_ID": "reviewer-01"}),
            ("unknown", "anonymous", {}),
            ("supervisor", "sup-forged", {
                "CODIST_SUPERVISOR_ROLE": "supervisor",
                "CODIST_SUPERVISOR_SESSION_ID": lease1.session_id,
                "CODIST_SUPERVISOR_EPOCH": "1",
                "CODIST_SUPERVISOR_LEASE_KEY": "wrong_" + "f" * 32,
                "CODIST_SUPERVISOR_ACTOR_ID": "sup-forged",
            }),
        ]

        for expected_role, expected_actor, env in bad_identities:
            with self.subTest(role=expected_role, actor=expected_actor):
                before_denials = len(self._denials(self.store_a))
                # 1. 换图/排队 via real CLI
                with patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    c_q, o_q, e_q = _run_cli("queue", "add", "DRW-0002", "--root", str(self.project_a), "--json", env_overrides=env)
                self.assertEqual((c_q, o_q), (2, ""))
                q_err = json.loads(e_q)
                self.assertEqual(q_err["code"], "E_SCOPE_DRIFT")
                self.assertNotIn(lease1.lease_key, e_q)

                # 2. 裁决(intervene) via real CLI
                with patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    c_i, o_i, e_i = _run_cli(
                        "intervene", "--action", "extend", "--extra-seconds", "60",
                        "--dispatch-id", "D-lease-01", "--wake-id", "D-lease-01:w1", "--idempotency-key", f"ik-{expected_actor}",
                        "--root", str(self.project_a), "--json",
                        env_overrides=env,
                    )
                self.assertEqual((c_i, o_i), (2, ""))
                self.assertIn("E_SCOPE_DRIFT", e_i)
                self.assertNotIn(lease1.lease_key, e_i)

                # 3. 交接(handover) & 裁决(adjudicate) via SupervisorLeaseGuard
                caller = lease_mod.caller_from_env(env)
                for cmd in ("handover", "adjudicate"):
                    with self.assertRaises(lease_mod.LeaseError) as caught:
                        guard.authorize(cmd, caller, now=NOW)
                    self.assertEqual(caught.exception.code, "E_SCOPE_DRIFT")
                    self.assertNotIn(lease1.lease_key, str(caught.exception))

                denials = self._denials(self.store_a)
                self.assertEqual(len(denials), before_denials + 4)
                for ev in denials[-4:]:
                    self.assertEqual(ev["actor"]["role"], "validator")
                    self.assertEqual(ev["payload"]["actor_role"], expected_role)
                    self.assertNotIn(lease1.lease_key, json.dumps(ev))

        # Lease, queue, and budget remain completely untouched by denied calls
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual((self.project_a / supervisor_queue.QUEUE_PATH).read_bytes(), queue_bytes)
        self.assertEqual((self.project_a / supervisor_budget.BUDGET_PATH).read_bytes(), budget_bytes)

        # Rotate lease to epoch 2 -> stale epoch 1 must be 100% rejected across 换图, 交接, 裁决
        t2 = NOW + timedelta(minutes=1)
        lease2 = guard.rotate("sup-sess-02", expected_epoch=1, now=t2)
        self.assertEqual((lease2.epoch, lease2.session_id, lease2.supervisor_pid), (2, "sup-sess-02", 43210))
        self.assertNotEqual(lease2.lease_key, lease1.lease_key)
        lease2_bytes = guard.store.path.read_bytes()

        before_stale = len(self._denials(self.store_a))
        with patch.object(supervisor.clock, "utc_now", return_value=t2):
            c_q, o_q, e_q = _run_cli("queue", "drop", "DRW-0001", "--root", str(self.project_a), "--json", env_overrides=valid_env1)
            c_i, o_i, e_i = _run_cli(
                "intervene", "--action", "extend", "--extra-seconds", "60",
                "--dispatch-id", "D-lease-01", "--wake-id", "D-lease-01:w1", "--idempotency-key", "ik-stale-epoch",
                "--root", str(self.project_a), "--json",
                env_overrides=valid_env1,
            )
        self.assertEqual((c_q, o_q, json.loads(e_q)["code"]), (2, "", "E_SCOPE_DRIFT"))
        self.assertEqual((c_i, o_i), (2, ""))
        self.assertIn("E_SCOPE_DRIFT", e_i)

        stale_caller = lease_mod.caller_from_env(valid_env1)
        for cmd in ("handover", "adjudicate"):
            with self.assertRaises(lease_mod.LeaseError) as caught:
                guard.authorize(cmd, stale_caller, now=t2)
            self.assertEqual(caught.exception.code, "E_SCOPE_DRIFT")

        denials_after_stale = self._denials(self.store_a)
        self.assertEqual(len(denials_after_stale), before_stale + 4)
        self.assertEqual(guard.store.path.read_bytes(), lease2_bytes)

        # Active epoch 2 supervisor succeeds on queue & intervene & guard commands
        valid_env2 = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease2.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease2.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease2.lease_key,
        }
        with patch.object(supervisor.clock, "utc_now", return_value=t2):
            c_ok, o_ok, e_ok = _run_cli("queue", "add", "DRW-0002", "--root", str(self.project_a), "--json", env_overrides=valid_env2)
            self.assertEqual((c_ok, e_ok), (0, ""))
            self.assertTrue(json.loads(o_ok)["ok"])
            c_ext, o_ext, e_ext = _run_cli(
                "intervene", "--action", "extend", "--extra-seconds", "120",
                "--dispatch-id", "D-lease-01", "--wake-id", "D-lease-01:w1", "--idempotency-key", "ik-epoch2",
                "--root", str(self.project_a), "--json",
                env_overrides=valid_env2,
            )
            self.assertEqual((c_ext, e_ext), (0, ""))
            self.assertTrue(json.loads(o_ext)["ok"])
        self.assertEqual(guard.authorize("handover", lease_mod.caller_from_env(valid_env2), now=t2).epoch, 2)
        self.assertEqual(guard.authorize("adjudicate", lease_mod.caller_from_env(valid_env2), now=t2).epoch, 2)

        # Ledger chain integrity, zero lease.json in worktree, zero lease_key leakage
        self.assertGreater(self.store_a.verify(), 0)
        self._assert_no_lease_in_worktree(self.project_a)
        self._assert_secret_absent(self.project_a, lease1.lease_key, lease2.lease_key)

    def test_same_session_second_project_rejected(self) -> None:
        lease_mod, guard_cls = self._require_impl()
        store_b = _seed_project(self.project_b)
        keys_a = iter(["ka1_" + "1" * 32])
        keys_b = iter(["kb1_" + "2" * 32, "kb2_" + "3" * 32])
        guard_a = guard_cls(self.project_a, now_fn=lambda: NOW, key_fn=lambda: next(keys_a))
        guard_b = guard_cls(self.project_b, now_fn=lambda: NOW, key_fn=lambda: next(keys_b))

        # Bind shared session to project A
        lease_a = guard_a.bind("sup-sess-shared", supervisor_pid=51001, now=NOW)
        self.assertEqual((lease_a.session_id, lease_a.epoch), ("sup-sess-shared", 1))
        self.assertTrue(guard_a.store.path.is_file())
        self.assertTrue(guard_a.store.path.resolve().is_relative_to((self.home / "runtime").resolve()))
        lease_a_bytes = guard_a.store.path.read_bytes()

        # Attempt to bind the exact same session_id to project B -> rejected with E_FIELD_OUT_OF_RANGE
        before_b_denials = len(self._denials(store_b))
        with self.assertRaises(lease_mod.LeaseError) as caught:
            guard_b.bind("sup-sess-shared", supervisor_pid=51002, now=NOW)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(caught.exception.kind, "business_reject")
        self.assertNotIn(lease_a.lease_key, str(caught.exception))

        # Project A lease.json is byte-for-byte unchanged; project B has no lease.json; capability.denied recorded
        self.assertEqual(guard_a.store.path.read_bytes(), lease_a_bytes)
        self.assertFalse(guard_b.store.path.exists())
        denials_b = self._denials(store_b)
        self.assertEqual(len(denials_b), before_b_denials + 1)
        self.assertEqual(denials_b[-1]["actor"]["role"], "validator")
        self.assertEqual(denials_b[-1]["payload"]["attempted_type"], "supervisor.lease.bind")
        self.assertEqual(denials_b[-1]["payload"]["actor_id"], "sup-sess-shared")

        # Distinct session binds cleanly to project B
        lease_b = guard_b.bind("sup-sess-beta", supervisor_pid=51002, now=NOW)
        self.assertEqual((lease_b.session_id, lease_b.epoch), ("sup-sess-beta", 1))
        lease_b_bytes = guard_b.store.path.read_bytes()

        # Rotating project B into project A's active session is ALSO rejected; both leases unchanged byte-for-byte
        with self.assertRaises(lease_mod.LeaseError) as rot_caught:
            guard_b.rotate("sup-sess-shared", expected_epoch=1, now=NOW + timedelta(seconds=10))
        self.assertEqual(rot_caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(guard_a.store.path.read_bytes(), lease_a_bytes)
        self.assertEqual(guard_b.store.path.read_bytes(), lease_b_bytes)
        self.assertEqual(len(self._denials(store_b)), before_b_denials + 2)

        # Both projects remain isolated and independently authorized with their own leases
        self.assertEqual(
            guard_a.authorize(
                "queue.add",
                lease_mod.CallerIdentity("supervisor", lease_a.session_id, lease_a.epoch, lease_a.lease_key),
                now=NOW,
            ).project_id,
            guard_a.store.project_id,
        )
        self.assertEqual(
            guard_b.authorize(
                "queue.add",
                lease_mod.CallerIdentity("supervisor", lease_b.session_id, lease_b.epoch, lease_b.lease_key),
                now=NOW,
            ).project_id,
            guard_b.store.project_id,
        )
        # Cross-project credential replay fails
        with self.assertRaises(lease_mod.LeaseError) as cross_caught:
            guard_b.authorize(
                "queue.add",
                lease_mod.CallerIdentity("supervisor", lease_a.session_id, lease_a.epoch, lease_a.lease_key),
                now=NOW,
            )
        self.assertEqual(cross_caught.exception.code, "E_SCOPE_DRIFT")

        # Ledger valid, zero lease.json in either worktree, zero lease_key leakage
        self.assertGreater(self.store_a.verify(), 0)
        self.assertGreater(store_b.verify(), 0)
        self._assert_no_lease_in_worktree(self.project_a)
        self._assert_no_lease_in_worktree(self.project_b)
        self._assert_secret_absent(self.project_a, lease_a.lease_key, lease_b.lease_key)
        self._assert_secret_absent(self.project_b, lease_a.lease_key, lease_b.lease_key)

    def test_in_repo_codist_home_symlink_and_corrupt_lease_rejected(self) -> None:
        import subprocess
        import threading

        lease_mod, guard_cls = self._require_impl()
        # 1. CODIST_HOME inside worktree must be rejected on bind/read
        in_repo_guard = guard_cls(self.project_a, codist_home=self.project_a / ".codist", now_fn=lambda: NOW)
        with self.assertRaises(lease_mod.LeaseError) as caught:
            in_repo_guard.bind("sup-in-repo", now=NOW)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_no_lease_in_worktree(self.project_a)

        # 2. Naive datetime rejected (injected timezone-aware clock required)
        guard_a = guard_cls(self.project_a, now_fn=lambda: NOW)
        with self.assertRaises(lease_mod.LeaseError) as naive_caught:
            guard_a.bind("sup-naive", now=datetime(2026, 11, 28, 4, 30, 0))
        self.assertEqual(naive_caught.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 3. Worker attempting bind rejected with E_SCOPE_DRIFT + capability.denied
        before_d = len(self._denials(self.store_a))
        with self.assertRaises(lease_mod.LeaseError) as worker_bind:
            guard_a.bind("sup-from-worker", actor_role="worker", now=NOW)
        self.assertEqual(worker_bind.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(len(self._denials(self.store_a)), before_d + 1)

        # 3b. Direct authorize_cli on an unleased fresh project fails closed by default (F-01 guard default)
        with self.assertRaises(lease_mod.LeaseError) as unleased_err:
            guard_a.authorize_cli("queue.add", env={}, now=NOW)
        self.assertEqual(unleased_err.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(len(self._denials(self.store_a)), before_d + 2)

        # 3c. Re-binding over an existing active lease is rejected; rotate requires expected_epoch unless takeover=True (F-02)
        lease1 = guard_a.bind("sup-corrupt-check", now=NOW)
        lease1_raw = guard_a.store.path.read_bytes()
        with self.assertRaises(lease_mod.LeaseError) as rebind_err:
            guard_a.bind("sup-hijack", now=NOW)
        self.assertEqual((rebind_err.exception.code, rebind_err.exception.kind), ("E_SCOPE_DRIFT", "conflict"))
        self.assertEqual(guard_a.store.path.read_bytes(), lease1_raw)
        with self.assertRaises(lease_mod.LeaseError) as no_epoch_rot:
            guard_a.rotate("sup-no-epoch", now=NOW)
        self.assertEqual(no_epoch_rot.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(guard_a.store.path.read_bytes(), lease1_raw)
        with self.assertRaises(lease_mod.LeaseError) as bad_key_rot:
            guard_a.rotate("sup-bad-key", expected_epoch=1, current_lease_key="wrong_" + "0" * 32, now=NOW)
        self.assertEqual(bad_key_rot.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(guard_a.store.path.read_bytes(), lease1_raw)
        self.assertEqual(len(self._denials(self.store_a)), before_d + 5)

        # 4. Corrupt & duplicate-key lease.json fail-closed
        for bad_raw in (b"{not-json", b'{"schema":1,"schema":2}', b'{"schema":"codist/supervisor-lease@99"}'):
            guard_a.store.path.write_bytes(bad_raw)
            with self.assertRaises(lease_mod.LeaseError) as bad_err:
                guard_a.authorize(
                    "queue.add",
                    lease_mod.CallerIdentity("supervisor", lease1.session_id, lease1.epoch, lease1.lease_key),
                    now=NOW,
                )
            self.assertEqual(bad_err.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 5. Directory link / junction on runtime dir rejected
        link_home = self.base / "link_home"
        link_home.mkdir()
        real_target = self.base / "real_target"
        real_target.mkdir()
        rt_link = link_home / "runtime"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(rt_link), str(real_target)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.symlink(real_target, rt_link)
        link_guard = guard_cls(self.project_a, codist_home=link_home, now_fn=lambda: NOW)
        with self.assertRaises(lease_mod.LeaseError) as link_err:
            link_guard.bind("sup-link", now=NOW)
        self.assertEqual(link_err.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 6. Concurrent same-session bind race across two projects: exactly one wins, one fails with E_FIELD_OUT_OF_RANGE
        race_home = self.base / "race_home"
        p1, p2 = self.base / "race_p1", self.base / "race_p2"
        _seed_project(p1)
        _seed_project(p2)
        g1, g2 = guard_cls(p1, codist_home=race_home, now_fn=lambda: NOW), guard_cls(p2, codist_home=race_home, now_fn=lambda: NOW)
        barrier = threading.Barrier(2)
        outcomes: list[tuple[str, str]] = []
        lock = threading.Lock()

        def worker(label: str, g) -> None:
            barrier.wait()
            try:
                g.bind("sup-race-session", now=NOW)
                res = (label, "ok")
            except lease_mod.LeaseError as exc:
                res = (label, exc.code)
            with lock:
                outcomes.append(res)

        t1, t2 = threading.Thread(target=worker, args=("p1", g1)), threading.Thread(target=worker, args=("p2", g2))
        t1.start(); t2.start(); t1.join(); t2.join()
        codes_seen = sorted(code for _, code in outcomes)
        self.assertEqual(codes_seen, ["E_FIELD_OUT_OF_RANGE", "ok"], outcomes)


def _seed_handover_project(root: Path) -> ledger_store.Ledger:
    store = _seed_project(root)
    store.append(
        "drawing.activated",
        {"role": "supervisor", "id": "sup-sess-01"},
        {"kind": "drawing", "id": "DRW-0001", "rev": 1},
        {"drawing": {"id": "DRW-0001", "rev": 1}},
        at=(NOW + timedelta(seconds=1)).isoformat(),
    )
    store.append(
        "task.activated",
        {"role": "supervisor", "id": "sup-sess-01"},
        {"kind": "task", "id": "DRW-0001/T01", "rev": 1},
        {"task_id": "T01", "drawing_id": "DRW-0001"},
        at=(NOW + timedelta(seconds=2)).isoformat(),
    )
    store.append(
        "operator.override",
        {"role": "supervisor", "id": "sup-sess-01"},
        {"kind": "drawing", "id": "DRW-0001", "rev": 1},
        {
            "capability_ref": "operator@2026-11-28:prior-decision#1",
            "reason": "前任督导确认先完成 T01 再推进 T02",
            "scope": {"drawing_id": "DRW-0001", "revision": 1},
        },
        at=(NOW + timedelta(seconds=3)).isoformat(),
    )
    return store


def _seed_dangling_state(root: Path, store: ledger_store.Ledger) -> tuple[str, str, int]:
    t4 = (NOW + timedelta(seconds=4)).isoformat()
    t5 = (NOW + timedelta(seconds=5)).isoformat()
    t6 = (NOW + timedelta(seconds=6)).isoformat()
    t7 = (NOW + timedelta(seconds=7)).isoformat()
    dispatch_id = "D-handover-inflight-01"
    store.append(
        "dispatch.requested",
        {"role": "supervisor", "id": "sup-sess-01"},
        {"kind": "dispatch", "id": dispatch_id},
        {
            "dispatch_id": dispatch_id,
            "kind": "worker",
            "target": "DRW-0001/T01",
            "runner": {"channel": "codex", "provider": "p", "model": "m", "effort": "high", "run_id": "r-ho-1"},
            "timeout_s": 600,
            "prompt": {"path": "run/workers/r-ho-1/prompt.txt", "sha256": "b" * 64},
            "fingerprint": "c" * 64,
            "task_id": "T01",
        },
        at=t4,
    )
    store.append(
        "dispatch.started",
        {"role": "supervisor", "id": "sup-sess-01"},
        {"kind": "dispatch", "id": dispatch_id},
        {"dispatch_id": dispatch_id, "prompt_sha256": "b" * 64},
        at=t5,
    )
    proposal_id = "P-handover-01"
    store.append(
        "proposal.raised",
        {"role": "worker", "id": "worker-01"},
        {"kind": "proposal", "id": proposal_id},
        {"proposal_id": proposal_id, "kind": "continue", "reason": "请求确认边界策略", "drawing_id": "DRW-0001", "task_id": "T01"},
        at=t6,
    )
    note_ev = store.append(
        "note.recorded",
        {"role": "worker", "id": "worker-01"},
        {"kind": "note", "id": "N-risk-01"},
        {"note_id": "N-risk-01", "kind": "risk", "affects_current": True, "text": "存在未决风险需督导确认"},
        at=t7,
    )
    wake_path = root / "run" / "supervisor" / "wake_packet.json"
    wake_path.parent.mkdir(parents=True, exist_ok=True)
    wake_path.write_text(
        json.dumps(
            {
                "schema": "codist/supervisor-wake@1",
                "trigger": "propose_pending",
                "at": t7,
                "target": "DRW-0001/T01",
                "reason": "待处理提案唤醒包未清",
                "actions": ["inspect", "continue"],
                "evidence": ["run/supervisor/ops.jsonl"],
            },
            ensure_ascii=False,
            sort_keys=True,
        ) + "\n",
        encoding="utf-8",
    )
    return dispatch_id, proposal_id, int(note_ev["seq"])


class Handover(unittest.TestCase):
    def setUp(self) -> None:
        tmp = self.enterContext(TemporaryDirectory())
        self.base = Path(tmp).resolve()
        self.home = self.base / "codist_home"
        self.root = self.base / "project_handover"
        self.store = _seed_handover_project(self.root)
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        for key in (
            "CODIST_SUPERVISOR_ROLE",
            "CODIST_SUPERVISOR_SESSION_ID",
            "CODIST_SUPERVISOR_EPOCH",
            "CODIST_SUPERVISOR_LEASE_KEY",
            "CODIST_SUPERVISOR_ACTOR_ID",
        ):
            os.environ.pop(key, None)

    def _require_handover_impl(self):
        spec = importlib.util.find_spec("codist.supervisor_handover")
        self.assertIsNotNone(spec, "codist.supervisor_handover is not implemented yet")
        return importlib.import_module("codist.supervisor_handover")

    def _events(self, *types: str) -> list[dict]:
        wanted = set(types)
        events = self.store.verified_events()
        return [ev for ev in events if ev["type"] in wanted] if wanted else events

    def _assert_no_lease_in_worktree(self) -> None:
        found = [p for p in self.root.rglob("*") if p.name.casefold() == "lease.json"]
        self.assertEqual(found, [], f"lease.json must never exist in worktree: {found}")

    def _assert_secret_absent(self, *secrets: str) -> None:
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            raw = path.read_bytes()
            for secret in secrets:
                self.assertNotIn(secret.encode("utf-8"), raw, f"lease_key leaked into {path}")

    def test_warm_check_refuses_then_succeeds_with_legacy_view_compat(self) -> None:
        keys = iter(["hw1_" + "a" * 32, "hw2_" + "b" * 32])
        guard = supervisor.SupervisorLeaseGuard(self.root, now_fn=lambda: NOW, key_fn=lambda: next(keys))
        lease1 = guard.bind("sup-sess-01", supervisor_pid=61001, now=NOW)
        env1 = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease1.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease1.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease1.lease_key,
        }
        dispatch_id, proposal_id, note_seq = _seed_dangling_state(self.root, self.store)
        lease1_bytes = guard.store.path.read_bytes()

        # 1. Warm --check while dangling items exist must refuse with E_FIELD_MISSING
        t_check = NOW + timedelta(seconds=20)
        with patch.object(supervisor.clock, "utc_now", return_value=t_check):
            code, out, err = _run_cli(
                "handover", "--check", "--to-session", "sup-sess-02", "--reason", "值班督导温交接",
                "--root", str(self.root), "--json",
                env_overrides=env1,
            )
        self.assertEqual((code, out), (2, ""), f"warm --check with dangling items must fail cleanly: code={code} out={out!r} err={err!r}")
        self.assertIn("E_FIELD_MISSING", err, f"expected E_FIELD_MISSING for dangling warm check, got: {err!r}")
        err_doc = json.loads(err)
        self.assertEqual(err_doc["code"], "E_FIELD_MISSING")
        dangling_kinds = {item["kind"] for item in err_doc["dangling"]}
        self.assertTrue(
            {"in_flight_dispatch", "pending_proposal", "open_risk_note", "uncleared_wake_packet"} <= dangling_kinds,
            err_doc,
        )
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual(self._events("supervisor.handover"), [])

        # 2. Direct warm handover without --check while dangling items remain must ALSO refuse
        with patch.object(supervisor.clock, "utc_now", return_value=t_check):
            c_dir, o_dir, e_dir = _run_cli(
                "handover", "--to-session", "sup-sess-02", "--reason", "值班督导温交接",
                "--root", str(self.root), "--json",
                env_overrides=env1,
            )
        self.assertEqual((c_dir, o_dir), (2, ""))
        self.assertEqual(json.loads(e_dir)["code"], "E_FIELD_MISSING")
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual(self._events("supervisor.handover"), [])

        # 3. Clear all dangling items cleanly via ledger and remove wake_packet
        t_clear = NOW + timedelta(seconds=30)
        self.store.append(
            "dispatch.ended",
            {"role": "supervisor", "id": "sup-sess-01"},
            {"kind": "dispatch", "id": dispatch_id},
            {
                "dispatch_id": dispatch_id,
                "outcome": "returned",
                "exit_code": 0,
                "error_class": None,
                "excerpt": {"summary": "done"},
                "tier": None,
                "blocked_code": None,
                "task_id": "T01",
            },
            at=t_clear.isoformat(),
        )
        self.store.append(
            "proposal.decided",
            {"role": "supervisor", "id": "sup-sess-01"},
            {"kind": "proposal", "id": proposal_id},
            {"proposal_id": proposal_id, "decision": "continue", "reason": "边界策略已确认继续推进"},
            at=(t_clear + timedelta(seconds=1)).isoformat(),
        )
        self.store.append(
            "note.closed",
            {"role": "supervisor", "id": "sup-sess-01"},
            {"kind": "note", "id": "N-risk-01"},
            {"note_seq": note_seq, "disposition": "resolved", "reason": "风险已核查闭环"},
            at=(t_clear + timedelta(seconds=2)).isoformat(),
        )
        (self.root / "run" / "supervisor" / "wake_packet.json").unlink()

        # 3b. Missing required fields (--to-session / --reason) still refused with E_FIELD_MISSING
        t_miss = NOW + timedelta(seconds=35)
        with patch.object(supervisor.clock, "utc_now", return_value=t_miss):
            c_m, o_m, e_m = _run_cli("handover", "--check", "--root", str(self.root), "--json", env_overrides=env1)
        self.assertEqual((c_m, o_m), (2, ""))
        m_doc = json.loads(e_m)
        self.assertEqual(m_doc["code"], "E_FIELD_MISSING")
        self.assertTrue({"to_session", "reason"} <= set(m_doc["missing"]), m_doc)

        # 4. Warm --check passes cleanly without mutating lease or ledger
        t_ok = NOW + timedelta(seconds=40)
        with patch.object(supervisor.clock, "utc_now", return_value=t_ok):
            c_chk, o_chk, e_chk = _run_cli(
                "handover", "--check", "--to-session", "sup-sess-02", "--reason", "值班督导温交接",
                "--root", str(self.root), "--json",
                env_overrides=env1,
            )
        self.assertEqual((c_chk, e_chk), (0, ""), f"cleared warm --check failed: {e_chk!r}")
        chk_doc = json.loads(o_chk)
        self.assertTrue(chk_doc["ok"])
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual(self._events("supervisor.handover"), [])

        # 5. Execute warm handover -> rotates lease to epoch 2, writes supervisor.handover, loop uninterrupted
        t_ho = NOW + timedelta(seconds=50)
        with patch.object(supervisor.clock, "utc_now", return_value=t_ho):
            c_ho, o_ho, e_ho = _run_cli(
                "handover", "--to-session", "sup-sess-02", "--reason", "值班督导温交接",
                "--root", str(self.root), "--json",
                env_overrides=env1,
            )
        self.assertEqual((c_ho, e_ho), (0, ""), f"warm handover failed: {e_ho!r}")
        ho_doc = json.loads(o_ho)
        self.assertTrue(ho_doc["ok"])
        self.assertEqual(ho_doc["mode"], "warm")
        self.assertEqual(ho_doc["epoch"], 2)
        self.assertNotIn(lease1.lease_key, o_ho)

        lease2 = guard.store.read()
        self.assertIsNotNone(lease2)
        assert lease2 is not None
        self.assertEqual((lease2.session_id, lease2.epoch), ("sup-sess-02", 2))
        self.assertNotEqual(lease2.lease_key, lease1.lease_key)
        self.assertNotIn(lease2.lease_key, o_ho)

        # 6. Verify ledger event + dual read views (new view & legacy view) + zero loop.stopped/started
        ho_events = self._events("supervisor.handover")
        self.assertEqual(len(ho_events), 1)
        ho_ev = ho_events[0]
        self.assertEqual(ho_ev["actor"]["role"], "validator")
        payload = ho_ev["payload"]
        self.assertEqual(payload["from_session"], "sup-sess-01")
        self.assertEqual(payload["to_session"], "sup-sess-02")
        self.assertEqual(payload["epoch"], 2)
        self.assertEqual(payload["mode"], "warm")
        self.assertEqual(payload["reason"], "值班督导温交接")
        self.assertEqual(self._events("loop.stopped", "loop.started"), [])

        handover_mod = self._require_handover_impl()
        all_events = self.store.verified_events()
        new_view = handover_mod.HandoverPolicy.read_view(ho_ev, events=all_events)
        legacy_view = handover_mod.HandoverPolicy.read_legacy_view(ho_ev, events=all_events)
        self.assertEqual(new_view["from_session"], payload["from_session"])
        self.assertEqual(new_view["to_session"], payload["to_session"])
        self.assertEqual(new_view["epoch"], 2)
        self.assertEqual(new_view["mode"], "warm")
        self.assertEqual(new_view["reason"], payload["reason"])
        self.assertEqual(legacy_view["from"], payload["from_session"])
        self.assertEqual(legacy_view["to"], payload["to_session"])
        self.assertEqual(legacy_view["reason"], payload["reason"])
        judgment_reasons = [item["reason"] for item in legacy_view["judgments"]]
        self.assertIn("前任督导确认先完成 T01 再推进 T02", judgment_reasons)
        self.assertIn("边界策略已确认继续推进", judgment_reasons)
        self.assertEqual(legacy_view["summary"]["active_drawing"], "DRW-0001")

        # 7. Stale epoch 1 subsequent commands are 100% rejected with capability.denied
        before_denials = len(self._events("capability.denied"))
        t_stale = NOW + timedelta(seconds=60)
        with patch.object(supervisor.clock, "utc_now", return_value=t_stale):
            c_q, _, e_q = _run_cli("queue", "add", "DRW-0002", "--root", str(self.root), "--json", env_overrides=env1)
            c_h2, _, e_h2 = _run_cli(
                "handover", "--to-session", "sup-sess-03", "--reason", "旧会话越权交接",
                "--root", str(self.root), "--json", env_overrides=env1,
            )
        self.assertEqual(c_q, 2)
        self.assertEqual(json.loads(e_q)["code"], "E_SCOPE_DRIFT")
        self.assertEqual(c_h2, 2)
        self.assertEqual(json.loads(e_h2)["code"], "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events("capability.denied")), before_denials + 2)

        # 8. New epoch 2 supervisor succeeds cleanly
        env2 = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease2.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease2.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease2.lease_key,
        }
        with patch.object(supervisor.clock, "utc_now", return_value=t_stale):
            c_ok2, o_ok2, e_ok2 = _run_cli("queue", "add", "DRW-0002", "--root", str(self.root), "--json", env_overrides=env2)
        self.assertEqual((c_ok2, e_ok2), (0, ""))
        self.assertTrue(json.loads(o_ok2)["ok"])

        self.assertGreater(self.store.verify(), 0)
        self._assert_no_lease_in_worktree()
        self._assert_secret_absent(lease1.lease_key, lease2.lease_key)

    def test_cold_takeover_requires_auth_then_succeeds(self) -> None:
        keys = iter(["ht1_" + "c" * 32, "ht2_" + "d" * 32])
        guard = supervisor.SupervisorLeaseGuard(self.root, now_fn=lambda: NOW, key_fn=lambda: next(keys))
        lease1 = guard.bind("sup-sess-lost", supervisor_pid=62001, now=NOW)
        env_lost = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease1.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease1.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease1.lease_key,
        }
        _seed_dangling_state(self.root, self.store)
        lease1_bytes = guard.store.path.read_bytes()

        # 1. Worker / Reviewer attempting --takeover even WITH capability_ref is rejected with E_SCOPE_DRIFT + capability.denied
        t_bad = NOW + timedelta(seconds=20)
        before_worker = len(self._events("capability.denied"))
        for bad_role, bad_actor in (("worker", "worker-takeover"), ("reviewer", "reviewer-takeover")):
            with patch.object(supervisor.clock, "utc_now", return_value=t_bad):
                c_w, o_w, e_w = _run_cli(
                    "handover", "--takeover", "--to-session", "sup-sess-hijack",
                    "--reason", "越权冷接管", "--capability-ref", "operator@2026-11-28:takeover#bad",
                    "--root", str(self.root), "--json",
                    env_overrides={"CODIST_SUPERVISOR_ROLE": bad_role, "CODIST_SUPERVISOR_ACTOR_ID": bad_actor},
                )
            self.assertEqual((c_w, o_w), (2, ""))
            self.assertEqual(json.loads(e_w)["code"], "E_SCOPE_DRIFT")
            self.assertNotIn(lease1.lease_key, e_w)
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual(len(self._events("capability.denied")), before_worker + 2)
        self.assertEqual(self._events("supervisor.handover"), [])

        # 2. Unauthorized --takeover (missing capability_ref) is rejected with E_FIELD_MISSING, lease unchanged, capability.denied logged
        before_unauth = len(self._events("capability.denied"))
        t_unauth = NOW + timedelta(seconds=25)
        with patch.object(supervisor.clock, "utc_now", return_value=t_unauth):
            c_noauth, o_noauth, e_noauth = _run_cli(
                "handover", "--takeover", "--to-session", "sup-sess-new", "--reason", "旧督导失联冷接管",
                "--root", str(self.root), "--json",
            )
        self.assertEqual((c_noauth, o_noauth), (2, ""), f"unauthorized --takeover must fail: code={c_noauth} out={o_noauth!r} err={e_noauth!r}")
        noauth_doc = json.loads(e_noauth)
        self.assertEqual(noauth_doc["code"], "E_FIELD_MISSING")
        self.assertIn("capability_ref", noauth_doc["missing"])
        self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
        self.assertEqual(self._events("supervisor.handover"), [])
        denials_after = self._events("capability.denied")
        self.assertEqual(len(denials_after), before_unauth + 1)
        self.assertEqual(denials_after[-1]["actor"]["role"], "validator")
        self.assertEqual(denials_after[-1]["payload"]["attempted_type"], "supervisor.handover.takeover")
        self.assertNotIn(lease1.lease_key, json.dumps(denials_after[-1]))

        # 2b. Malformed capability_ref is ALSO rejected with E_FIELD_MISSING + capability.denied, lease unchanged
        for bad_cap in ("not-an-operator", "operator@missing-reason", "operator@2026-11-28:", "operator@bad space:reason"):
            before_mal = len(self._events("capability.denied"))
            with patch.object(supervisor.clock, "utc_now", return_value=t_unauth):
                c_m, o_m, e_m = _run_cli(
                    "handover", "--takeover", "--to-session", "sup-sess-new", "--reason", "旧督导失联冷接管",
                    "--capability-ref", bad_cap, "--root", str(self.root), "--json",
                )
            self.assertEqual((c_m, o_m), (2, ""), bad_cap)
            self.assertEqual(json.loads(e_m)["code"], "E_FIELD_MISSING", bad_cap)
            self.assertEqual(guard.store.path.read_bytes(), lease1_bytes)
            self.assertEqual(len(self._events("capability.denied")), before_mal + 1)

        # 3. Authorized --takeover succeeds despite unresolved dangling items (no deadlock!), emits reconciliation snapshot
        cap_ref = "operator@2026-11-28:cold-takeover#1"
        t_take = NOW + timedelta(seconds=40)
        with patch.object(supervisor.clock, "utc_now", return_value=t_take):
            c_ok, o_ok, e_ok = _run_cli(
                "handover", "--takeover", "--to-session", "sup-sess-new",
                "--reason", "旧督导崩溃失联授权冷接管", "--capability-ref", cap_ref,
                "--root", str(self.root), "--json",
            )
        self.assertEqual((c_ok, e_ok), (0, ""), f"authorized --takeover failed: {e_ok!r}")
        ok_doc = json.loads(o_ok)
        self.assertTrue(ok_doc["ok"])
        self.assertEqual(ok_doc["mode"], "takeover")
        self.assertEqual(ok_doc["epoch"], 2)
        self.assertEqual(ok_doc["capability_ref"], cap_ref)
        self.assertNotIn(lease1.lease_key, o_ok)

        lease2 = guard.store.read()
        self.assertIsNotNone(lease2)
        assert lease2 is not None
        self.assertEqual((lease2.session_id, lease2.epoch), ("sup-sess-new", 2))
        self.assertNotEqual(lease2.lease_key, lease1.lease_key)
        self.assertNotIn(lease2.lease_key, o_ok)

        # 4. Verify ledger supervisor.handover{mode="takeover"}, reconciliation statement, dual views, zero loop.stopped/started
        ho_events = self._events("supervisor.handover")
        self.assertEqual(len(ho_events), 1)
        ho_ev = ho_events[0]
        payload = ho_ev["payload"]
        self.assertEqual(payload["from_session"], "sup-sess-lost")
        self.assertEqual(payload["to_session"], "sup-sess-new")
        self.assertEqual(payload["epoch"], 2)
        self.assertEqual(payload["mode"], "takeover")
        self.assertEqual(payload["reason"], "旧督导崩溃失联授权冷接管")
        self.assertEqual(payload["capability_ref"], cap_ref)
        snap = payload["snapshot"]
        self.assertIsInstance(snap, dict)
        self.assertEqual(snap["mode"], "takeover")
        self.assertGreaterEqual(snap["dangling_count"], 4)
        snap_kinds = {item["kind"] for item in snap["dangling"]}
        self.assertTrue(
            {"in_flight_dispatch", "pending_proposal", "open_risk_note", "uncleared_wake_packet"} <= snap_kinds,
            snap,
        )
        self.assertEqual(len(snap["input_hash"]), 64)
        self.assertEqual(self._events("loop.stopped", "loop.started"), [])

        handover_mod = self._require_handover_impl()
        all_events = self.store.verified_events()
        legacy = handover_mod.HandoverPolicy.read_legacy_view(ho_ev, events=all_events)
        new_view = handover_mod.HandoverPolicy.read_view(ho_ev, events=all_events)
        self.assertEqual((legacy["from"], legacy["to"], legacy["reason"]), (payload["from_session"], payload["to_session"], payload["reason"]))
        self.assertEqual(new_view["capability_ref"], cap_ref)
        self.assertIn("前任督导确认先完成 T01 再推进 T02", [j["reason"] for j in legacy["judgments"]])

        # Determinism: same events + injected clock produce identical canonical payload and input_hash
        pre_events = [ev for ev in all_events if ev["type"] != "supervisor.handover"]
        wake_doc = json.loads((self.root / "run" / "supervisor" / "wake_packet.json").read_text(encoding="utf-8"))
        plan_a = handover_mod.HandoverPolicy.plan_takeover(
            pre_events, from_session="sup-sess-lost", to_session="sup-sess-new",
            reason="旧督导崩溃失联授权冷接管", current_epoch=1, capability_ref=cap_ref,
            now=t_take, wake_packet=wake_doc,
        )
        plan_b = handover_mod.HandoverPolicy.plan_takeover(
            pre_events, from_session="sup-sess-lost", to_session="sup-sess-new",
            reason="旧督导崩溃失联授权冷接管", current_epoch=1, capability_ref=cap_ref,
            now=t_take, wake_packet=wake_doc,
        )
        self.assertEqual(plan_a.statement.input_hash, plan_b.statement.input_hash)
        self.assertEqual(plan_a.payload, plan_b.payload)

        # 5. Stale lost epoch 1 is immediately rejected; new epoch 2 succeeds
        t_after = NOW + timedelta(seconds=50)
        with patch.object(supervisor.clock, "utc_now", return_value=t_after):
            c_old, _, e_old = _run_cli("queue", "add", "DRW-0002", "--root", str(self.root), "--json", env_overrides=env_lost)
            c_old_tk, _, e_old_tk = _run_cli(
                "handover", "--takeover", "--to-session", "sup-sess-stale-take",
                "--reason", "旧代数冷接管", "--capability-ref", cap_ref,
                "--root", str(self.root), "--json", env_overrides=env_lost,
            )
        self.assertEqual((c_old, json.loads(e_old)["code"]), (2, "E_SCOPE_DRIFT"))
        self.assertEqual((c_old_tk, json.loads(e_old_tk)["code"]), (2, "E_SCOPE_DRIFT"))

        env_new = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease2.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease2.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease2.lease_key,
        }
        with patch.object(supervisor.clock, "utc_now", return_value=t_after):
            c_new, o_new, e_new = _run_cli("queue", "add", "DRW-0002", "--root", str(self.root), "--json", env_overrides=env_new)
        self.assertEqual((c_new, e_new), (0, ""))
        self.assertTrue(json.loads(o_new)["ok"])

        self.assertGreater(self.store.verify(), 0)
        self._assert_no_lease_in_worktree()
        self._assert_secret_absent(lease1.lease_key, lease2.lease_key)

    def test_handover_boundaries_disputes_and_bounded_snapshot(self) -> None:
        handover_mod = self._require_handover_impl()
        policy = handover_mod.HandoverPolicy
        # 1. Naive clock and same-session transfer rejected with E_FIELD_OUT_OF_RANGE
        with self.assertRaises(handover_mod.HandoverError) as naive_err:
            policy.check_warm([], from_session="s1", to_session="s2", reason="r", current_epoch=1, now=datetime(2026, 11, 28, 5, 0, 0))
        self.assertEqual((naive_err.exception.code, naive_err.exception.kind), ("E_FIELD_OUT_OF_RANGE", "input_error"))
        with self.assertRaises(handover_mod.HandoverError) as same_err:
            policy.check_warm([], from_session="s1", to_session="s1", reason="r", current_epoch=1, now=NOW)
        self.assertEqual(same_err.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 2. Combined --check and --takeover rejected by CLI
        c_both, o_both, e_both = _run_cli("handover", "--check", "--takeover", "--root", str(self.root), "--json")
        self.assertEqual((c_both, o_both, json.loads(e_both)["code"]), (2, "", "E_FIELD_OUT_OF_RANGE"))

        # 3. Open dispute blocks warm check and clears after finding.adjudicated
        t1 = NOW + timedelta(seconds=10)
        self.store.append(
            "finding.disputed", {"role": "worker", "id": "w1"}, {"kind": "review", "id": "code:D-1"},
            {"fid": "F-01", "reason": "请求复核", "review_id": "code:D-1"}, at=t1.isoformat(),
        )
        res_open = policy.check_warm(
            self.store.verified_events(), from_session="s1", to_session="s2", reason="温交接", current_epoch=1, now=t1 + timedelta(seconds=1),
        )
        self.assertFalse(res_open.ok)
        self.assertEqual([d.kind for d in res_open.dangling], ["open_dispute"])
        self.store.append(
            "finding.adjudicated", {"role": "reviewer", "id": "r1"}, {"kind": "review", "id": "code:D-1"},
            {"fid": "F-01", "verdict": "upheld", "reason": "维持原判", "review_id": "code:D-1"}, at=(t1 + timedelta(seconds=2)).isoformat(),
        )
        res_closed = policy.check_warm(
            self.store.verified_events(), from_session="s1", to_session="s2", reason="温交接", current_epoch=1, now=t1 + timedelta(seconds=3),
        )
        self.assertTrue(res_closed.ok)

        # 4. Large dangling & judgment history still stays within ledger MAX_PAYLOAD_BYTES and works with events=None read views
        synthetic = [
            {
                "seq": idx + 1, "type": "proposal.raised", "at": NOW.isoformat(),
                "actor": {"role": "worker", "id": "w"}, "object": {"kind": "proposal", "id": f"P-{idx:03d}"},
                "payload": {"proposal_id": f"P-{idx:03d}", "kind": "continue", "reason": "详细理由" * 20},
            }
            for idx in range(30)
        ]
        plan = policy.plan_takeover(
            synthetic, from_session="s-old", to_session="s-new", reason="超长悬空冷接管",
            current_epoch=1, capability_ref="operator@2026-11-28:big#1", now=NOW + timedelta(seconds=5),
        )
        self.assertTrue(plan.payload["snapshot"]["truncated"])
        self.assertEqual(plan.payload["snapshot"]["dangling_count"], 30)
        ev = self.store.append("supervisor.handover", {"role": "validator", "id": "codist.supervisor"}, {"kind": "system", "id": "supervisor"}, plan.payload, at=plan.at)
        legacy_no_events = policy.read_legacy_view(ev)
        self.assertEqual((legacy_no_events["from"], legacy_no_events["to"], legacy_no_events["reason"]), ("s-old", "s-new", "超长悬空冷接管"))
        self.assertEqual(legacy_no_events["summary"]["dangling_count"], 30)

        # 5. Cold takeover targeting another project's active session is rejected without modifying either lease
        other = self.base / "project_other"
        _seed_project(other)
        guard_other = supervisor.SupervisorLeaseGuard(other, now_fn=lambda: NOW)
        other_lease = guard_other.bind("sup-sess-other-active", supervisor_pid=77001, now=NOW)
        other_bytes = guard_other.store.path.read_bytes()
        guard_self = supervisor.SupervisorLeaseGuard(self.root, now_fn=lambda: NOW)
        self_lease = guard_self.bind("sup-sess-self-lost", supervisor_pid=77002, now=NOW)
        self_bytes = guard_self.store.path.read_bytes()
        before_ho = len(self._events("supervisor.handover"))
        with patch.object(supervisor.clock, "utc_now", return_value=NOW + timedelta(seconds=15)):
            c_col, o_col, e_col = _run_cli(
                "handover", "--takeover", "--to-session", other_lease.session_id,
                "--reason", "跨项目混绑冷接管", "--capability-ref", "operator@2026-11-28:collision#1",
                "--root", str(self.root), "--json",
            )
        self.assertEqual((c_col, o_col, json.loads(e_col)["code"]), (2, "", "E_FIELD_OUT_OF_RANGE"))
        self.assertEqual(guard_other.store.path.read_bytes(), other_bytes)
        self.assertEqual(guard_self.store.path.read_bytes(), self_bytes)
        self.assertEqual(len(self._events("supervisor.handover")), before_ho)


if __name__ == "__main__":
    unittest.main()
