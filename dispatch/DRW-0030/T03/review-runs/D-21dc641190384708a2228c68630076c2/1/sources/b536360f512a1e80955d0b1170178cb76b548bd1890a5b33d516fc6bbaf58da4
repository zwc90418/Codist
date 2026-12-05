"""Offline acceptance for DRW-0030 T03: supervisor_adhoc channel probe reuse, 3-event accounting, readonly concurrency, and write dual-gate."""

from __future__ import annotations

import importlib
import importlib.util
import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import (
    activation,
    agents_config,
    dispatch,
    drawing_registry,
    ledger_store,
    supervisor,
    supervisor_budget,
    supervisor_config,
    supervisor_loop,
    supervisor_queue,
    supervisor_reconcile,
)
from codist.declarations import drawing_hash

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 8, 0, 0, tzinfo=SHANGHAI)
AT = NOW.isoformat()
VALIDATOR = {"role": "validator", "id": "fixture-validator"}
SUPERVISOR_ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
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


def _seed_agents(root: Path, groups: list[dict] | None = None) -> None:
    cfg_dir = root / ".codist"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    default_groups = groups or [
        {
            "channel": "fake",
            "provider": "p-tier1",
            "model": "m-tier1",
            "effort": "high",
            "project": "current",
            "timeout_s": 120,
            "priority": 1,
        },
        {
            "channel": "fake",
            "provider": "p-tier2",
            "model": "m-tier2",
            "effort": "high",
            "project": "current",
            "timeout_s": 120,
            "priority": 2,
        },
        {
            "channel": "fake",
            "provider": "p-tier3",
            "model": "m-tier3",
            "effort": "medium",
            "project": "current",
            "timeout_s": 120,
            "priority": 3,
        },
    ]
    data = {
        "defaults": default_groups,
        "worker": {
            "code": default_groups,
            "requirements": default_groups,
            "arch": default_groups,
            "management": default_groups,
        },
    }
    (cfg_dir / "agents.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _seed_drawing(root: Path, store: ledger_store.Ledger, drawing_id: str = "DRW-0001", *, activate: bool = False, active_task: str | None = None) -> None:
    block = {
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": 1,
        "milestone": "M9",
        "prd": PRD,
        "tasks": [
            {"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}},
            {"task_id": "T02", "kind": "build", "depends_on": ["T01"], "traces": {"req_refs": ["REQ-181"]}},
        ],
    }
    path = root / "drawings" / f"{drawing_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    fence = "`" * 3
    path.write_text(f"{fence}codist-drawing\n{json.dumps(block)}\n{fence}\n", encoding="utf-8")
    digest = drawing_hash(block)
    drawing_registry.append_registry(
        root,
        {"drawing_id": drawing_id, "revision": 1, "drawing_hash": digest, "prd_hash": PRD["hash"], "at": AT},
    )
    store.append(
        "drawing.validated",
        VALIDATOR,
        {"kind": "drawing", "id": drawing_id, "rev": 1},
        {
            "drawing_id": drawing_id,
            "revision": 1,
            "drawing_hash": digest,
            "json_hash": "d" * 64,
            "prd": PRD,
            "task_ids": ["T01", "T02"],
            "milestone": "M9",
        },
        at=AT,
    )
    if activate:
        activation.activate(root, drawing_id, 1, actor=SUPERVISOR_ACTOR, at=AT, ledger=store)
    if active_task is not None:
        store.append(
            "task.activated",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": f"{drawing_id}/{active_task}"},
            {"drawing_id": drawing_id, "task_id": active_task},
            at=AT,
        )


def _seed_prompt(root: Path, rel: str = "dispatch/adhoc/p1.md", body: str = "adhoc task prompt\n") -> tuple[str, str]:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = body.encode("utf-8")
    path.write_bytes(raw)
    return rel, sha256(raw).hexdigest()


def _seed_inflight_main_round(root: Path, store: ledger_store.Ledger, *, dispatch_id: str = "D-main-001", target: str = "DRW-0001/T01") -> tuple[Path, Path]:
    rel, digest = _seed_prompt(root, "dispatch/DRW-0001/T01/prompt.md", "main build prompt\n")
    runner = dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id="run-main-001", group_id="g" * 64)
    spec = dispatch.DispatchSpec(
        dispatch_id,
        "worker",
        target,
        runner,
        3600,
        rel,
        digest,
        worker_type="code",
        artifact_kind="code",
        stage="build",
    )
    dispatch.request(store, spec, AT, actor=SUPERVISOR_ACTOR)
    store.append(
        dispatch.STARTED,
        SUPERVISOR_ACTOR,
        {"kind": "dispatch", "id": dispatch_id},
        {
            "dispatch_id": dispatch_id,
            "prompt_sha256": digest,
            "group_id": "g" * 64,
            "config_digest": agents_config.resolve(root).config_digest,
            "runner": runner.as_payload(),
        },
        at=(NOW + timedelta(seconds=1)).isoformat(),
    )
    cfg = supervisor_config.defaults()
    budget = supervisor_budget.SupervisorBudget(root, cfg, now_fn=lambda: NOW)
    budget.begin_run(
        dispatch_id=dispatch_id,
        run_id="run-main-001",
        target=target,
        worker_type="code",
        started_at=(NOW + timedelta(seconds=1)).isoformat(),
        timeout_s=3600,
        now=NOW + timedelta(seconds=1),
    )
    inflight_path = supervisor_loop.write_inflight_meta(root, dispatch_id, run_id="run-main-001", pid=os.getpid())
    return budget.path, inflight_path


class Adhoc(unittest.TestCase):
    def setUp(self) -> None:
        tmp = self.enterContext(TemporaryDirectory())
        self.base = Path(tmp).resolve()
        self.home = self.base / "codist_home"
        self.root = self.base / "project"
        self.root.mkdir(parents=True, exist_ok=True)
        self.store = ledger_store.Ledger(self.root)
        _seed_agents(self.root)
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
        keys = iter(["ak1_" + "a" * 32, "ak2_" + "b" * 32])
        self.guard = supervisor.SupervisorLeaseGuard(self.root, now_fn=lambda: NOW, key_fn=lambda: next(keys))
        self.lease = self.guard.bind("sup-adhoc-01", supervisor_pid=51001, now=NOW)
        self.sup_env = {
            "CODIST_SUPERVISOR_ROLE": "supervisor",
            "CODIST_SUPERVISOR_SESSION_ID": self.lease.session_id,
            "CODIST_SUPERVISOR_EPOCH": str(self.lease.epoch),
            "CODIST_SUPERVISOR_LEASE_KEY": self.lease.lease_key,
        }

    def _require_adhoc_impl(self):
        spec = importlib.util.find_spec("codist.supervisor_adhoc")
        self.assertIsNotNone(spec, "codist.supervisor_adhoc is not implemented yet")
        return importlib.import_module("codist.supervisor_adhoc")

    def _events(self, *types: str) -> list[dict]:
        events = self.store.verified_events()
        return [ev for ev in events if ev["type"] in types] if types else events

    def _step_clock(self, start: datetime = NOW):
        cur = [start]

        def tick() -> datetime:
            cur[0] = cur[0] + timedelta(seconds=1)
            return cur[0]

        return tick

    def _assert_secret_absent(self, *secrets: str) -> None:
        for path in self.root.rglob("*"):
            if not path.is_file():
                continue
            raw = path.read_bytes()
            for secret in secrets:
                self.assertNotIn(secret.encode("utf-8"), raw, f"lease_key leaked into {path}")

    def test_reuses_best_channel_and_events(self) -> None:
        prompt_rel, prompt_sha = _seed_prompt(self.root, "dispatch/adhoc/audit.md", "audit repo state\n")
        resolved = agents_config.resolve(self.root)

        # 1. Drive real CLI entrypoint first (red probe fails with AssertionError before implementation)
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW)):
            cli_code, cli_out, cli_err = _run_cli(
                "adhoc", "run",
                "--target", "adhoc/cli-smoke",
                "--prompt", prompt_rel,
                "--worker-type", "code",
                "--readonly",
                "--root", str(self.root),
                "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((cli_code, cli_err), (0, ""), f"adhoc CLI failed: code={cli_code} out={cli_out!r} err={cli_err!r}")
        cli_doc = json.loads(cli_out)
        self.assertTrue(cli_doc["ok"])
        self.assertEqual(cli_doc["target"], "adhoc/cli-smoke")
        self.assertEqual(cli_doc["config_digest"], resolved.config_digest)
        self.assertEqual(cli_doc["prompt_sha256"], prompt_sha)
        self.assertEqual(cli_doc["selected_group"]["priority"], 1)
        self.assertNotIn(self.lease.lease_key, cli_out)

        # Verify 3 ledger events from CLI run
        cli_did = cli_doc["dispatch_id"]
        cli_evs = [ev for ev in self._events(dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED) if ev["payload"]["dispatch_id"] == cli_did]
        self.assertEqual([ev["type"] for ev in cli_evs], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        self.assertEqual(cli_evs[0]["payload"]["target"], "adhoc/cli-smoke")
        self.assertEqual(cli_evs[0]["payload"]["prompt"], {"path": prompt_rel, "sha256": prompt_sha})
        self.assertEqual(cli_evs[0]["payload"]["config_digest"], resolved.config_digest)
        self.assertEqual(cli_evs[1]["payload"]["prompt_sha256"], prompt_sha)
        self.assertEqual(cli_evs[1]["payload"]["group_id"], cli_doc["group_id"])
        self.assertEqual(cli_evs[1]["payload"]["config_digest"], resolved.config_digest)
        self.assertEqual(cli_evs[1]["payload"]["runner"]["model"], "m-tier1")
        self.assertEqual(cli_evs[2]["payload"]["outcome"], "returned")

        # 2. Multi-priority probe selection: priority 1 fails, priority 2 succeeds, priority 3 NOT probed
        adhoc_mod = self._require_adhoc_impl()
        probed_priorities: list[int] = []
        executed: list[tuple[dict, dispatch.DispatchSpec]] = []

        def fake_probe(group):
            probed_priorities.append(group["priority"])
            if group["priority"] == 1:
                return {"ok": False, "reason": "provider_overload", "latency_ms": 12}
            return {"ok": True, "latency_ms": 5}

        def fake_worker(group, spec, root):
            executed.append((dict(group), spec))
            return dispatch.RawResult(0, f"ran on {group['model']}")

        dispatcher = adhoc_mod.AdhocDispatcher(
            self.root,
            lease_store=self.guard.store,
            ledger=self.store,
            now_fn=self._step_clock(NOW + timedelta(seconds=20)),
            probe_transport=fake_probe,
            worker_runner=fake_worker,
        )
        caller = adhoc_mod.caller_from_env(self.sup_env)
        res = dispatcher.dispatch(
            caller,
            target="adhoc/probe-pick-p2",
            prompt_path=prompt_rel,
            worker_type="code",
            readonly=True,
        )
        self.assertEqual(probed_priorities, [1, 2], "must probe in priority order and stop at first ok group")
        self.assertEqual(len(executed), 1)
        self.assertEqual(executed[0][0]["priority"], 2)
        self.assertEqual(executed[0][0]["model"], "m-tier2")
        self.assertEqual(res.selected_group["priority"], 2)
        self.assertEqual(res.selected_group["model"], "m-tier2")
        self.assertEqual(res.config_digest, resolved.config_digest)
        self.assertEqual(res.prompt_path, prompt_rel)
        self.assertEqual(res.prompt_sha256, prompt_sha)
        self.assertEqual(res.outcome, "returned")

        # Verify all 3 events in ledger with matching group_id, runner, prompt sha256, config_digest, fingerprint
        evs = [ev for ev in self._events(dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED) if ev["payload"]["dispatch_id"] == res.dispatch_id]
        self.assertEqual([ev["type"] for ev in evs], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
        req_p, st_p, end_p = evs[0]["payload"], evs[1]["payload"], evs[2]["payload"]
        self.assertEqual(req_p["target"], "adhoc/probe-pick-p2")
        self.assertEqual(req_p["runner"]["vendor"], "p-tier2")
        self.assertEqual(req_p["runner"]["model"], "m-tier2")
        self.assertEqual(req_p["runner"]["group_id"], res.group_id)
        self.assertEqual(req_p["prompt"], {"path": prompt_rel, "sha256": prompt_sha})
        self.assertEqual(req_p["config_digest"], resolved.config_digest)
        self.assertEqual(len(req_p["fingerprint"]), 64)
        self.assertEqual(st_p["group_id"], res.group_id)
        self.assertEqual(st_p["config_digest"], resolved.config_digest)
        self.assertEqual(st_p["prompt_sha256"], prompt_sha)
        self.assertEqual(st_p["runner"]["model"], "m-tier2")
        self.assertEqual(end_p["outcome"], "returned")
        self.assertEqual(end_p["exit_code"], 0)
        self.assertLessEqual(evs[0]["at"], evs[1]["at"])
        self.assertLessEqual(evs[1]["at"], evs[2]["at"])

        # 3. Target validation & lease rejection & anti-bypass write zero dispatch.requested
        before_req = len(self._events(dispatch.REQUESTED))
        for bad_target in ("", "adhoc/", "adhoc/../x", "adhoc/a/b", "DRW-0001/T01", "adhoc/CON"):
            with self.assertRaises(adhoc_mod.AdhocError) as caught:
                dispatcher.dispatch(caller, target=bad_target, prompt_path=prompt_rel, readonly=True)
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE", bad_target)

        # Off-ledger & supervisor direct write forbidden
        before_denials = len(self._events("capability.denied"))
        with self.assertRaises(adhoc_mod.AdhocError) as off_err:
            dispatcher.dispatch(caller, target="adhoc/off-ledger", prompt_path=prompt_rel, readonly=True, record_ledger=False)
        self.assertEqual(off_err.exception.code, "E_SCOPE_DRIFT")
        with self.assertRaises(adhoc_mod.AdhocError) as direct_err:
            dispatcher.dispatch(caller, target="adhoc/sup-direct", prompt_path=prompt_rel, readonly=True, executor="supervisor")
        self.assertEqual(direct_err.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events("capability.denied")), before_denials + 2)

        # Worker caller rejected via CLI with E_SCOPE_DRIFT + capability.denied
        w_code, w_out, w_err = _run_cli(
            "adhoc", "run", "--target", "adhoc/worker-bad", "--prompt", prompt_rel, "--readonly",
            "--root", str(self.root), "--json",
            env_overrides={"CODIST_SUPERVISOR_ROLE": "worker", "CODIST_SUPERVISOR_ACTOR_ID": "w-01"},
        )
        self.assertEqual((w_code, w_out), (2, ""))
        self.assertEqual(json.loads(w_err)["code"], "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)
        self.assertGreater(self.store.verify(), 0)
        self._assert_secret_absent(self.lease.lease_key)

    def test_readonly_concurrent(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        _seed_drawing(self.root, self.store, "DRW-0001", activate=True, active_task="T01")
        budget_path, inflight_path = _seed_inflight_main_round(self.root, self.store, dispatch_id="D-main-001", target="DRW-0001/T01")
        budget_before = budget_path.read_bytes()
        inflight_before = inflight_path.read_bytes()

        # Verify main build round is indeed in-flight
        folded_before = supervisor_reconcile.fold_dispatch_states(self.store.verified_events())
        self.assertEqual([item.dispatch_id for item in folded_before.in_flight], ["D-main-001"])

        prompt_rel, prompt_sha = _seed_prompt(self.root, "dispatch/adhoc/ro-inspect.md", "inspect logs readonly\n")
        observed_readonly: list[bool] = []

        def fake_worker(group, spec, root):
            observed_readonly.append(spec.runner.readonly)
            return dispatch.RawResult(0, "readonly ok")

        # 1. Readonly adhoc passes immediately via AdhocDispatcher even while main build round is in-flight
        dispatcher = adhoc_mod.AdhocDispatcher(
            self.root,
            lease_store=self.guard.store,
            ledger=self.store,
            now_fn=self._step_clock(NOW + timedelta(seconds=10)),
            probe_transport=lambda g: {"ok": True, "latency_ms": 1},
            worker_runner=fake_worker,
        )
        caller = adhoc_mod.caller_from_env(self.sup_env)
        res = dispatcher.dispatch(
            caller,
            target="adhoc/ro-concurrent",
            prompt_path=prompt_rel,
            worker_type="code",
            readonly=True,
        )
        self.assertTrue(res.readonly)
        self.assertEqual(observed_readonly, [True])
        self.assertEqual(res.outcome, "returned")

        # 2. Also succeeds via real CLI while main build round is still in-flight
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=30))):
            c_ro, o_ro, e_ro = _run_cli(
                "adhoc", "run",
                "--target", "adhoc/ro-cli-concurrent",
                "--prompt", prompt_rel,
                "--worker-type", "code",
                "--readonly",
                "--root", str(self.root),
                "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_ro, e_ro), (0, ""), f"readonly concurrent CLI failed: {e_ro!r}")
        cli_doc = json.loads(o_ro)
        self.assertTrue(cli_doc["ok"])
        self.assertTrue(cli_doc["readonly"])

        # 3. Verify 3 events recorded for both readonly adhoc runs and main in-flight round completely untouched
        for did in (res.dispatch_id, cli_doc["dispatch_id"]):
            evs = [ev for ev in self._events(dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED) if ev["payload"]["dispatch_id"] == did]
            self.assertEqual([ev["type"] for ev in evs], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])
            self.assertEqual(evs[0]["payload"]["prompt"], {"path": prompt_rel, "sha256": prompt_sha})

        folded_after = supervisor_reconcile.fold_dispatch_states(self.store.verified_events())
        self.assertEqual([item.dispatch_id for item in folded_after.in_flight], ["D-main-001"])
        self.assertEqual(budget_path.read_bytes(), budget_before)
        self.assertEqual(inflight_path.read_bytes(), inflight_before)
        self.assertGreater(self.store.verify(), 0)
        self._assert_secret_absent(self.lease.lease_key)

    def test_drained_without_write_authority_rejected(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        prompt_rel, _ = _seed_prompt(self.root, "dispatch/adhoc/write.md", "attempt write task\n")
        caller = adhoc_mod.caller_from_env(self.sup_env)
        dispatcher = adhoc_mod.AdhocDispatcher(
            self.root,
            lease_store=self.guard.store,
            ledger=self.store,
            now_fn=self._step_clock(NOW + timedelta(seconds=10)),
            probe_transport=lambda g: {"ok": True, "latency_ms": 1},
            worker_runner=lambda g, spec, root: dispatch.RawResult(0, "ok"),
        )

        # 1. Before drain: write-class task (even with valid non-code draft authority) is rejected by drain gate
        before_req = len(self._events(dispatch.REQUESTED))
        with self.assertRaises(adhoc_mod.AdhocError) as undrained:
            dispatcher.dispatch(
                caller,
                target="adhoc/draft-before-drain",
                prompt_path=prompt_rel,
                worker_type="requirements",
                artifact_kind="prd",
                readonly=False,
            )
        self.assertEqual(undrained.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)

        # 2. Drain workspace via real CLI `pause --drain` (no active drawing / no current task) -> acquires workspace exclusive
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=20))):
            c_p, o_p, e_p = _run_cli(
                "pause", "--drain", "--root", str(self.root), "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_p, e_p), (0, ""), f"pause --drain failed: {e_p!r}")
        p_doc = json.loads(o_p)
        self.assertTrue(p_doc["ok"])
        self.assertEqual(p_doc["status"], "drained")

        # 3. AC-207/c4 & W-05: Drained (exclusive!) WITHOUT active current task -> unplanned code write MUST be rejected (E_SCOPE_DRIFT), zero dispatch.requested!
        before_denials = len(self._events("capability.denied"))
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=30))):
            c_unp, o_unp, e_unp = _run_cli(
                "adhoc", "run",
                "--target", "adhoc/unplanned-code",
                "--prompt", prompt_rel,
                "--worker-type", "code",
                "--artifact-kind", "code",
                "--root", str(self.root),
                "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_unp, o_unp), (2, ""))
        self.assertEqual(json.loads(e_unp)["code"], "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)
        self.assertEqual(len(self._events("capability.denied")), before_denials + 1)

        # 4. Drawing activated, T01 already accepted (not current!) -> unplanned code write STILL rejected with E_SCOPE_DRIFT
        _seed_drawing(self.root, self.store, "DRW-0001", activate=True, active_task="T01")
        self.store.append(
            "task.accepted",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": "DRW-0001/T01"},
            {"drawing_id": "DRW-0001", "task_id": "T01"},
            at=(NOW + timedelta(seconds=35)).isoformat(),
        )
        with self.assertRaises(adhoc_mod.AdhocError) as accepted_err:
            dispatcher.dispatch(
                caller,
                target="adhoc/code-after-accept",
                prompt_path=prompt_rel,
                worker_type="code",
                artifact_kind="code",
                readonly=False,
                authority_task="DRW-0001/T01",
                now=NOW + timedelta(seconds=36),
            )
        self.assertEqual(accepted_err.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)

        # 5. Mismatched worker_type -> artifact_kind (REQ-140) and missing artifact_kind rejected with E_SCOPE_DRIFT
        for wt, ak in (("requirements", "code"), ("arch", "prd"), ("management", "code"), ("code", None)):
            with self.assertRaises(adhoc_mod.AdhocError) as mismatch_err:
                dispatcher.dispatch(
                    caller,
                    target="adhoc/bad-authority",
                    prompt_path=prompt_rel,
                    worker_type=wt,
                    artifact_kind=ak,
                    readonly=False,
                    now=NOW + timedelta(seconds=37),
                )
            self.assertEqual(mismatch_err.exception.code, "E_SCOPE_DRIFT", (wt, ak))
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)

        # 6. Anti-bypass while drained: off-ledger and supervisor self-write rejected with E_SCOPE_DRIFT
        with self.assertRaises(adhoc_mod.AdhocError) as off_err:
            dispatcher.dispatch(
                caller,
                target="adhoc/off-ledger-write",
                prompt_path=prompt_rel,
                worker_type="requirements",
                artifact_kind="prd",
                readonly=False,
                record_ledger=False,
                now=NOW + timedelta(seconds=38),
            )
        self.assertEqual(off_err.exception.code, "E_SCOPE_DRIFT")
        with self.assertRaises(adhoc_mod.AdhocError) as self_err:
            dispatcher.dispatch(
                caller,
                target="adhoc/sup-write",
                prompt_path=prompt_rel,
                worker_type="requirements",
                artifact_kind="prd",
                readonly=False,
                executor="supervisor",
                now=NOW + timedelta(seconds=39),
            )
        self.assertEqual(self_err.exception.code, "E_SCOPE_DRIFT")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)

        # 7. Positive contrast: drained + valid non-code draft authority (requirements -> prd) succeeds & awaits single confirmation
        res_draft = dispatcher.dispatch(
            caller,
            target="adhoc/prd-draft-fix",
            prompt_path=prompt_rel,
            worker_type="requirements",
            artifact_kind="prd",
            readonly=False,
            now=NOW + timedelta(seconds=40),
        )
        self.assertEqual(res_draft.outcome, "returned")
        self.assertIsNotNone(res_draft.confirm_token)
        evs = [ev for ev in self._events(dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED) if ev["payload"]["dispatch_id"] == res_draft.dispatch_id]
        self.assertEqual([ev["type"] for ev in evs], [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED])

        # Confirm via CLI succeeds once, second confirm is rejected (idempotent / no double resume)
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=60))):
            c_cf1, o_cf1, e_cf1 = _run_cli(
                "adhoc", "confirm", "--token", res_draft.confirm_token,
                "--root", str(self.root), "--json",
                env_overrides=self.sup_env,
            )
            c_cf2, o_cf2, e_cf2 = _run_cli(
                "adhoc", "confirm", "--token", res_draft.confirm_token,
                "--root", str(self.root), "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_cf1, e_cf1), (0, ""), f"first confirm failed: {e_cf1!r}")
        self.assertTrue(json.loads(o_cf1)["confirmed_once"])
        self.assertEqual((c_cf2, o_cf2), (2, ""))
        self.assertEqual(json.loads(e_cf2)["code"], "E_SUPERVISOR_QUEUE_INVALID")

        # 8. Positive contrast: drained + active current task (DRW-0001/T02) allows code write when explicitly bound
        self.store.append(
            "task.activated",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": "DRW-0001/T02"},
            {"drawing_id": "DRW-0001", "task_id": "T02"},
            at=(NOW + timedelta(seconds=70)).isoformat(),
        )
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=71))
        # Wrong task binding still rejected
        with self.assertRaises(adhoc_mod.AdhocError) as wrong_bind:
            dispatcher.dispatch(
                caller,
                target="adhoc/code-wrong-bind",
                prompt_path=prompt_rel,
                worker_type="code",
                artifact_kind="code",
                readonly=False,
                authority_task="DRW-0001/T01",
                now=NOW + timedelta(seconds=72),
            )
        self.assertEqual(wrong_bind.exception.code, "E_SCOPE_DRIFT")
        # Matching active current task succeeds
        res_code = dispatcher.dispatch(
            caller,
            target="adhoc/code-valid-current",
            prompt_path=prompt_rel,
            worker_type="code",
            artifact_kind="code",
            readonly=False,
            authority_task="DRW-0001/T02",
            now=NOW + timedelta(seconds=73),
        )
        self.assertEqual(res_code.outcome, "returned")
        self.assertGreater(self.store.verify(), 0)
        self._assert_secret_absent(self.lease.lease_key)


if __name__ == "__main__":
    unittest.main()
