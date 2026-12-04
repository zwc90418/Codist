"""Offline acceptance for DRW-0039/T01: fail-closed supervisor CLI lease guard."""

from __future__ import annotations

import inspect
import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import (
    drawing_registry,
    ledger_store,
    supervisor,
    supervisor_budget,
    supervisor_config,
    supervisor_lease,
    supervisor_queue,
)
from codist.declarations import drawing_hash
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 5, 40, 0, tzinfo=SHANGHAI)
AT = NOW.isoformat()
VALIDATOR = {"role": "validator", "id": "fixture-validator"}
PRD = {"id": "PRD-0001", "rev": 43, "hash": "a" * 64}
DISPATCH_EVENT_TYPES = frozenset({
    "dispatch.requested",
    "dispatch.started",
    "dispatch.ended",
    "dispatch.deferred",
})


def _seed_project(root: Path) -> ledger_store.Ledger:
    root.mkdir(parents=True, exist_ok=True)
    store = ledger_store.Ledger(root)
    block = {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0001",
        "revision": 1,
        "milestone": "M9",
        "prd": PRD,
        "tasks": [{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-173"]}}],
    }
    path = root / "drawings" / "DRW-0001.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    fence = "`" * 3
    path.write_text(f"{fence}codist-drawing\n{json.dumps(block)}\n{fence}\n", encoding="utf-8")
    digest = drawing_hash(block)
    drawing_registry.append_registry(
        root,
        {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": digest, "prd_hash": PRD["hash"], "at": AT},
    )
    fixture_append(store,
        "drawing.validated",
        VALIDATOR,
        {"kind": "drawing", "id": "DRW-0001", "rev": 1},
        {
            "drawing_id": "DRW-0001",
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
        dispatch_id="D-guard-01",
        run_id="R-guard-01",
        target="DRW-0001/T01",
        worker_type="code",
        started_at=AT,
        timeout_s=3600,
        now=NOW,
    )
    decision = budget.evaluate(now=NOW + timedelta(seconds=cfg.budget_for("code") + 5))
    assert decision.action == "wake", decision


class FailClosed(unittest.TestCase):
    def setUp(self) -> None:
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.home = base / "codist_home"
        self.root = base / "project"
        self.store = _seed_project(self.root)
        _seed_awaiting_budget(self.root)
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        for key in supervisor_lease.ENV_KEYS:
            os.environ.pop(key, None)

    def _run_cli(self, *argv: str, env_overrides: dict[str, str] | None = None) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        ctx = patch.dict(os.environ, env_overrides, clear=False) if env_overrides is not None else None
        if ctx is not None:
            ctx.start()
        try:
            with patch.object(supervisor.clock, "utc_now", return_value=NOW):
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main(list(argv))
        finally:
            if ctx is not None:
                ctx.stop()
        return code, stdout.getvalue(), stderr.getvalue()

    def _events(self, *types: str) -> list[dict]:
        wanted = set(types)
        return [e for e in self.store.verified_events() if e["type"] in wanted]

    def test_unleased_queue_cli_rejected(self) -> None:
        queue_path = self.root / supervisor_queue.QUEUE_PATH
        budget_path = self.root / supervisor_budget.BUDGET_PATH
        budget_before = budget_path.read_bytes()

        # No lease file exists and no CODIST_SUPERVISOR_* environment variables are set.
        self.assertFalse(self.home.exists())
        for key in supervisor_lease.ENV_KEYS:
            self.assertNotIn(key, os.environ)

        # 1. queue add must fail closed (non-zero, rejected, capability.denied recorded, zero dispatch facts).
        code_add, out_add, err_add = self._run_cli("queue", "add", "DRW-0001", "--root", str(self.root), "--json")
        self.assertEqual(code_add, 2, f"unleased queue add must fail closed, got code={code_add} out={out_add!r} err={err_add!r}")
        self.assertEqual(out_add, "")
        add_payload = json.loads(err_add)
        self.assertFalse(add_payload["ok"])
        self.assertEqual(add_payload["code"], "E_SCOPE_DRIFT")
        self.assertEqual(add_payload["kind"], "business_reject")
        self.assertFalse(queue_path.exists())

        # 2. queue drop must fail closed as well.
        code_drop, out_drop, err_drop = self._run_cli("queue", "drop", "DRW-0001", "--root", str(self.root), "--json")
        self.assertEqual((code_drop, out_drop), (2, ""))
        self.assertEqual(json.loads(err_drop)["code"], "E_SCOPE_DRIFT")
        self.assertFalse(queue_path.exists())

        # 3. intervene must fail closed and leave budget untouched.
        code_int, out_int, err_int = self._run_cli(
            "intervene",
            "--action",
            "extend",
            "--extra-seconds",
            "30",
            "--dispatch-id",
            "D-guard-01",
            "--wake-id",
            "D-guard-01:w1",
            "--idempotency-key",
            "ik-unleased-1",
            "--root",
            str(self.root),
            "--json",
        )
        self.assertEqual((code_int, out_int), (2, ""))
        self.assertIn("E_SCOPE_DRIFT", err_int)
        self.assertEqual(budget_path.read_bytes(), budget_before)

        # 4. No allow_unleased bypass parameter exists on SupervisorLeaseGuard.authorize_cli.
        params = inspect.signature(supervisor.SupervisorLeaseGuard.authorize_cli).parameters
        self.assertNotIn("allow_unleased", params)
        guard = supervisor.SupervisorLeaseGuard(self.root, codist_home=self.home, now_fn=lambda: NOW)
        with self.assertRaises(TypeError):
            guard.authorize_cli("queue.add", env={}, now=NOW, allow_unleased=True)  # type: ignore[call-arg]
        with self.assertRaises(supervisor_lease.LeaseError) as direct_err:
            guard.authorize_cli("queue.add", env={}, now=NOW)
        self.assertEqual(direct_err.exception.code, "E_SCOPE_DRIFT")

        # 5. Rejection path appends capability.denied and writes zero dispatch facts / zero lease.json.
        denials = self._events("capability.denied")
        self.assertEqual(len(denials), 4)
        self.assertEqual(
            [ev["payload"]["attempted_type"] for ev in denials],
            ["supervisor.queue.add", "supervisor.queue.drop", "supervisor.intervene", "supervisor.queue.add"],
        )
        for ev in denials:
            self.assertEqual(ev["payload"]["actor_role"], "unknown")
            self.assertEqual(ev["payload"]["actor_id"], "anonymous")
        self.assertEqual(self._events(*DISPATCH_EVENT_TYPES), [])
        self.assertEqual([p for p in self.root.rglob("*") if p.name.casefold() == "lease.json"], [])
        self.assertGreater(self.store.verify(), 0)

    def test_invalid_codist_home_and_corrupt_lease_report_field_out_of_range(self) -> None:
        # Empty CODIST_HOME with caller env triggers E_FIELD_OUT_OF_RANGE on the real CLI guard path.
        caller_env = {
            "CODIST_HOME": "",
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": "sup-bad-home",
            "CODIST_SUPERVISOR_EPOCH": "1",
            "CODIST_SUPERVISOR_LEASE_KEY": "k_" + "a" * 32,
        }
        code_empty, out_empty, err_empty = self._run_cli(
            "queue", "add", "DRW-0001", "--root", str(self.root), "--json", env_overrides=caller_env,
        )
        self.assertEqual((code_empty, out_empty), (2, ""))
        self.assertEqual(json.loads(err_empty)["code"], "E_FIELD_OUT_OF_RANGE")

        # In-repo CODIST_HOME also fails closed with E_FIELD_OUT_OF_RANGE.
        in_repo_env = {**caller_env, "CODIST_HOME": str(self.root / ".codist")}
        code_in, out_in, err_in = self._run_cli(
            "queue", "add", "DRW-0001", "--root", str(self.root), "--json", env_overrides=in_repo_env,
        )
        self.assertEqual((code_in, out_in), (2, ""))
        self.assertEqual(json.loads(err_in)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertFalse((self.root / supervisor_queue.QUEUE_PATH).exists())
        self.assertEqual(self._events(*DISPATCH_EVENT_TYPES), [])

    def test_explicitly_bound_lease_succeeds_without_bypass(self) -> None:
        guard = supervisor.SupervisorLeaseGuard(self.root, codist_home=self.home, now_fn=lambda: NOW)
        lease = guard.bind("sup-explicit-01", supervisor_pid=54321, now=NOW)
        valid_env = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": lease.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(lease.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": lease.lease_key,
        }
        c_add, o_add, e_add = self._run_cli("queue", "add", "DRW-0001", "--root", str(self.root), "--json", env_overrides=valid_env)
        self.assertEqual((c_add, e_add), (0, ""))
        self.assertTrue(json.loads(o_add)["ok"])

        c_drop, o_drop, e_drop = self._run_cli("queue", "drop", "DRW-0001", "--root", str(self.root), "--json", env_overrides=valid_env)
        self.assertEqual((c_drop, e_drop), (0, ""))
        self.assertEqual(json.loads(o_drop)["pending"], [])

        c_int, o_int, e_int = self._run_cli(
            "intervene",
            "--action",
            "extend",
            "--extra-seconds",
            "30",
            "--dispatch-id",
            "D-guard-01",
            "--wake-id",
            "D-guard-01:w1",
            "--idempotency-key",
            "ik-leased-1",
            "--root",
            str(self.root),
            "--json",
            env_overrides=valid_env,
        )
        self.assertEqual((c_int, e_int), (0, ""))
        self.assertTrue(json.loads(o_int)["ok"])
        self.assertEqual([p for p in self.root.rglob("*") if p.name.casefold() == "lease.json"], [])
        for path in self.root.rglob("*"):
            if path.is_file():
                self.assertNotIn(lease.lease_key.encode("utf-8"), path.read_bytes())


if __name__ == "__main__":
    unittest.main()
