"""Offline acceptance for DRW-0030 T03/T04: supervisor_adhoc channel probe reuse, 3-event accounting, readonly concurrency, write dual-gate, drain exclusivity, forbidden-set isolation, and confirmed resume once."""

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
    plan_model,
    supervisor,
    supervisor_budget,
    supervisor_config,
    supervisor_loop,
    supervisor_queue,
    supervisor_reconcile,
)
from codist.declarations import drawing_hash
from tests.registration_support import fixture_append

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
            {"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}, "declarations": {"modified": [{"path": "src/codist/t01.py"}]}},
            {"task_id": "T02", "kind": "build", "depends_on": ["T01"], "traces": {"req_refs": ["REQ-181"]}, "declarations": {"modified": [{"path": "src/codist/t02.py", "lines": ["1-2"]}], "writes": [{"path": "src/codist/w02.py", "reason": "owned helper"}, {"path": "src/codist/wdir/", "reason": "owned subtree"}]}},
            {"task_id": "T03", "kind": "build", "depends_on": ["T02"], "traces": {"req_refs": ["REQ-181"]}, "declarations": {"modified": [{"path": "src/codist/t03.py"}]}},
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
    fixture_append(store,
        "drawing.validated",
        VALIDATOR,
        {"kind": "drawing", "id": drawing_id, "rev": 1},
        {
            "drawing_id": drawing_id,
            "revision": 1,
            "drawing_hash": digest,
            "json_hash": "d" * 64,
            "prd": PRD,
            "task_ids": ["T01", "T02", "T03"],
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
        # F-01: future task.activated for REAL drawing task DRW-0001/T03 (at NOW+500s) MUST NOT grant code write authority at NOW+72s (distinguished by rejection detail!)
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T03"}, {"drawing_id": "DRW-0001", "task_id": "T03"}, at=(NOW + timedelta(seconds=500)).isoformat())
        with self.assertRaises(adhoc_mod.AdhocError) as future_err:
            dispatcher.dispatch(caller, target="adhoc/code-future-task", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T03", now=NOW + timedelta(seconds=72))
        self.assertEqual(future_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("missing active current task authority", future_err.exception.detail)
        # F-02: bound task T02 rejects explicit write_scope outside T02's declared contract (src/codist/t01.py)
        with self.assertRaises(adhoc_mod.AdhocError) as t01_scope_err:
            dispatcher.dispatch(caller, target="adhoc/code-other-task-scope", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", write_scope=("src/codist/t01.py",), now=NOW + timedelta(seconds=72))
        self.assertEqual(t01_scope_err.exception.code, "E_SCOPE_DRIFT")
        # F-03: requirements/reqdiscuss rejects supervisor-owned reqdiscuss/*/coverage.json pre-dispatch AND at runtime, while allowing discussion markdown
        with self.assertRaises(adhoc_mod.AdhocError) as cov_pre_err:
            dispatcher.dispatch(caller, target="adhoc/req-cov-pre", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="reqdiscuss", readonly=False, write_scope=("reqdiscuss/codist/coverage.json",), now=NOW + timedelta(seconds=72))
        self.assertEqual(cov_pre_err.exception.code, "E_SCOPE_DRIFT")
        def _req_note_worker(g, spec, root):
            p = root / "reqdiscuss" / "codist" / "2026-11-28-note.md"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# Note\n", encoding="utf-8")
            return dispatch.RawResult(0, "note ok")
        req_ok_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=72, milliseconds=200)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_req_note_worker)
        req_ok_res = req_ok_disp.dispatch(caller, target="adhoc/req-note-ok", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="reqdiscuss", readonly=False, now=NOW + timedelta(seconds=72, milliseconds=200))
        self.assertEqual(req_ok_res.outcome, "returned")
        req_ok_disp.confirm(caller, token=req_ok_res.confirm_token, now=NOW + timedelta(seconds=72, milliseconds=300))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=72, milliseconds=350)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=72, milliseconds=350), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=350)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=360)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=72, milliseconds=400))
        def _req_cov_worker(g, spec, root):
            p = root / "reqdiscuss" / "codist" / "coverage.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{"tampered":true}\n', encoding="utf-8")
            return dispatch.RawResult(0, "tampered coverage")
        req_cov_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=72, milliseconds=500)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_req_cov_worker)
        with self.assertRaises(adhoc_mod.AdhocError) as cov_rt_err:
            req_cov_disp.dispatch(caller, target="adhoc/req-cov-rt", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="reqdiscuss", readonly=False, now=NOW + timedelta(seconds=72, milliseconds=500))
        self.assertEqual(cov_rt_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("reqdiscuss/codist/coverage.json", cov_rt_err.exception.detail)
        (self.root / "reqdiscuss" / "codist" / "coverage.json").unlink()
        req_cov_disp.confirm(caller, token=req_cov_disp.read_state().confirm_token, now=NOW + timedelta(seconds=72, milliseconds=600))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=72, milliseconds=650)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=72, milliseconds=650), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=650)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=660)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=72, milliseconds=700))
        # F-02 runtime: bound T02 without write_scope (CLI path) rejects write to T01's file src/codist/t01.py, while allowing T02's own src/codist/t02.py
        def _t01_oob_worker(g, spec, root):
            p = root / "src" / "codist" / "t01.py"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("# wrong task file\n", encoding="utf-8")
            return dispatch.RawResult(0, "oob code")
        oob_code_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=72, milliseconds=800)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_t01_oob_worker)
        with self.assertRaises(adhoc_mod.AdhocError) as oob_code_err:
            oob_code_disp.dispatch(caller, target="adhoc/code-oob-t01", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", now=NOW + timedelta(seconds=72, milliseconds=800))
        self.assertEqual(oob_code_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("src/codist/t01.py", oob_code_err.exception.detail)
        (self.root / "src" / "codist" / "t01.py").unlink()
        oob_code_disp.confirm(caller, token=oob_code_disp.read_state().confirm_token, now=NOW + timedelta(seconds=72, milliseconds=850))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=72, milliseconds=880)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=72, milliseconds=880), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=880)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=890)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=72, milliseconds=900))
        # F-02 intra-file line range + F-08 writes: seed 5-line src/codist/t02.py; editing line 5 (outside lines 1-2) rejected, editing line 1-2 succeeds, and writes-declared src/codist/w02.py succeeds both with explicit write_scope AND implicit CLI path!
        t02_file = self.root / "src" / "codist" / "t02.py"
        t02_file.parent.mkdir(parents=True, exist_ok=True)
        t02_orig = b"L1 = 1\nL2 = 2\nL3 = 3\nL4 = 4\nL5 = 5\n"
        t02_file.write_bytes(t02_orig)
        def _t02_bad_line_worker(g, spec, root):
            (root / "src" / "codist" / "t02.py").write_bytes(b"L1 = 1\nL2 = 2\nL3 = 3\nL4 = 4\nL5 = 999\n")
            return dispatch.RawResult(0, "bad line")
        bad_line_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=72, milliseconds=910)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_t02_bad_line_worker)
        with self.assertRaises(adhoc_mod.AdhocError) as bad_line_err:
            bad_line_disp.dispatch(caller, target="adhoc/code-bad-line", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", now=NOW + timedelta(seconds=72, milliseconds=910))
        self.assertEqual(bad_line_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("src/codist/t02.py", bad_line_err.exception.detail)
        t02_file.write_bytes(t02_orig)
        bad_line_disp.confirm(caller, token=bad_line_disp.read_state().confirm_token, now=NOW + timedelta(seconds=72, milliseconds=920))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=72, milliseconds=930)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=72, milliseconds=930), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=930)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=940)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=72, milliseconds=950))
        # F-02 trailing newline / CRLF tamper on line 5 (outside lines 1-2) MUST be rejected (splitlines() used to drop line endings and return all([]) == True!)
        def _t02_eol_tamper_worker(g, spec, root):
            (root / "src" / "codist" / "t02.py").write_bytes(b"L1 = 1\nL2 = 2\nL3 = 3\nL4 = 4\nL5 = 5")
            return dispatch.RawResult(0, "eol tamper line 5")
        eol_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=72, milliseconds=955)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_t02_eol_tamper_worker)
        with self.assertRaises(adhoc_mod.AdhocError) as eol_err:
            eol_disp.dispatch(caller, target="adhoc/code-eol-tamper", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", now=NOW + timedelta(seconds=72, milliseconds=955))
        self.assertEqual(eol_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("src/codist/t02.py", eol_err.exception.detail)
        t02_file.write_bytes(t02_orig)
        eol_disp.confirm(caller, token=eol_disp.read_state().confirm_token, now=NOW + timedelta(seconds=72, milliseconds=960))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=72, milliseconds=970)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=72, milliseconds=970), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=970)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=72, milliseconds=980)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=72, milliseconds=990))
        # F-08 writes declaration (exact file AND directory subtree src/codist/wdir/) succeeds via BOTH explicit write_scope AND implicit CLI path, and in-range line 1-2 edit succeeds
        def _t02_ok_worker(g, spec, root):
            (root / "src" / "codist" / "t02.py").write_bytes(b"L1 = 10\nL2 = 20\nL3 = 3\nL4 = 4\nL5 = 5\n")
            (root / "src" / "codist" / "w02.py").write_text("# declared via writes\n", encoding="utf-8")
            (root / "src" / "codist" / "wdir").mkdir(parents=True, exist_ok=True)
            (root / "src" / "codist" / "wdir" / "sub.py").write_text("# declared via writes dir\n", encoding="utf-8")
            return dispatch.RawResult(0, "ok")
        t02_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=73)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_t02_ok_worker)
        res_code = t02_disp.dispatch(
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
        self.assertTrue((self.root / "src" / "codist" / "w02.py").is_file())
        self.assertTrue((self.root / "src" / "codist" / "wdir" / "sub.py").is_file())
        t02_disp.confirm(caller, token=res_code.confirm_token, now=NOW + timedelta(seconds=73, milliseconds=200))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=73, milliseconds=300)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=73, milliseconds=300), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=73, milliseconds=300)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=73, milliseconds=400)).isoformat())
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=73, milliseconds=500))
        res_writes_exp = dispatcher.dispatch(caller, target="adhoc/code-writes-explicit", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", write_scope=("src/codist/w02.py", "src/codist/wdir/sub.py"), now=NOW + timedelta(seconds=73, milliseconds=600))
        self.assertEqual(res_writes_exp.outcome, "returned")
        # F-02 (R4): amending DRW-0001 to rev2 WITHOUT activating T02 under rev2 MUST NOT inherit rev1's active T02 authority!
        dispatcher.confirm(caller, token=res_writes_exp.confirm_token, now=NOW + timedelta(seconds=73, milliseconds=700))
        adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=lambda: NOW + timedelta(seconds=73, milliseconds=750)).resume_once(self.store.verified_events(), at=NOW + timedelta(seconds=73, milliseconds=750), run_wake=lambda: (self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=73, milliseconds=750)).isoformat()), {"action": "done"})[1])
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02"}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=73, milliseconds=760)).isoformat())
        drw1_r2 = {
            "schema": "codist/drawing@7", "drawing_id": "DRW-0001", "revision": 2, "milestone": "M9", "prd": PRD,
            "tasks": [{"task_id": "T02", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}, "declarations": {"modified": [{"path": "src/codist/t02_v2.py"}]}}],
        }
        drw1_r2_hash = drawing_hash(drw1_r2)
        (self.root / "drawings" / "DRW-0001.md").write_text(f"```codist-drawing\n{json.dumps(drw1_r2)}\n```\n", encoding="utf-8")
        drawing_registry.append_registry(self.root, {"drawing_id": "DRW-0001", "revision": 2, "drawing_hash": drw1_r2_hash, "prd_hash": PRD["hash"], "at": (NOW + timedelta(seconds=73, milliseconds=800)).isoformat()})
        fixture_append(self.store, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": "DRW-0001", "rev": 2}, {"drawing_id": "DRW-0001", "revision": 2, "drawing_hash": drw1_r2_hash, "json_hash": "e" * 64, "prd": PRD, "task_ids": ["T02"], "milestone": "M9"}, at=(NOW + timedelta(seconds=73, milliseconds=800)).isoformat())
        activation.activate(self.root, "DRW-0001", 2, actor=SUPERVISOR_ACTOR, at=(NOW + timedelta(seconds=73, milliseconds=810)).isoformat(), ledger=self.store)
        dispatcher.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=73, milliseconds=820))
        with self.assertRaises(adhoc_mod.AdhocError) as rev_stale_err:
            dispatcher.dispatch(caller, target="adhoc/code-stale-rev-task", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", now=NOW + timedelta(seconds=73, milliseconds=830))
        self.assertEqual(rev_stale_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn("missing active current task authority", rev_stale_err.exception.detail)
        # Once T02 is activated under rev2, code write bound to DRW-0001/T02 succeeds against rev2's contract
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T02", "rev": 2}, {"drawing_id": "DRW-0001", "task_id": "T02"}, at=(NOW + timedelta(seconds=73, milliseconds=840)).isoformat())
        res_r2_ok = dispatcher.dispatch(caller, target="adhoc/code-rev2-ok", prompt_path=prompt_rel, worker_type="code", artifact_kind="code", readonly=False, authority_task="DRW-0001/T02", write_scope=("src/codist/t02_v2.py",), now=NOW + timedelta(seconds=73, milliseconds=850))
        self.assertEqual(res_r2_ok.outcome, "returned")
        self.assertGreater(self.store.verify(), 0)
        self._assert_secret_absent(self.lease.lease_key)

    def _seed_rich_drawing(
        self,
        drawing_id: str,
        *,
        tasks: list[dict],
        forbidden: list[str] | None = None,
        activate: bool = False,
        active_task: str | None = None,
        at: str = AT,
    ) -> str:
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": drawing_id,
            "revision": 1,
            "milestone": "M9",
            "prd": PRD,
            "forbidden": list(forbidden or []),
            "tasks": tasks,
        }
        path = self.root / "drawings" / f"{drawing_id}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        fence = "`" * 3
        path.write_text(f"{fence}codist-drawing\n{json.dumps(block)}\n{fence}\n", encoding="utf-8")
        digest = drawing_hash(block)
        drawing_registry.append_registry(
            self.root,
            {"drawing_id": drawing_id, "revision": 1, "drawing_hash": digest, "prd_hash": PRD["hash"], "at": at},
        )
        fixture_append(self.store,
            "drawing.validated",
            VALIDATOR,
            {"kind": "drawing", "id": drawing_id, "rev": 1},
            {
                "drawing_id": drawing_id,
                "revision": 1,
                "drawing_hash": digest,
                "json_hash": "d" * 64,
                "prd": PRD,
                "task_ids": [t["task_id"] for t in tasks],
                "milestone": "M9",
            },
            at=at,
        )
        if activate:
            activation.activate(self.root, drawing_id, 1, actor=SUPERVISOR_ACTOR, at=at, ledger=self.store)
        if active_task is not None:
            self.store.append(
                "task.activated",
                SUPERVISOR_ACTOR,
                {"kind": "task", "id": f"{drawing_id}/{active_task}"},
                {"drawing_id": drawing_id, "task_id": active_task},
                at=at,
            )
        return digest

    def _seed_dispatch_stage(self) -> None:
        arch_hash = "b" * 64
        fixture_append(self.store,
            "prd.registered", VALIDATOR, {"kind": "prd", "id": PRD["id"], "rev": PRD["rev"]},
            {"prd_id": PRD["id"], "revision": PRD["rev"], "prd_hash": PRD["hash"], "digest": PRD["hash"],
             "title": "fixture", "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": AT},
            at=AT,
        )
        fixture_append(self.store,
            "arch.registered", VALIDATOR, {"kind": "arch", "id": "ARCH-0001", "rev": 1},
            {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": arch_hash, "prd": PRD},
            at=AT,
        )
        plan_doc = {
            "schema": "codist/plan@1", "prd": PRD,
            "arch": {"id": "ARCH-0001", "rev": 1, "hash": arch_hash},
            "milestones": [{"id": "M9", "title": "M9", "req_refs": ["REQ-181"]}],
            "requirement_milestone": {"REQ-181": "M9"},
        }
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "plan.milestones.json").write_text(json.dumps(plan_doc, sort_keys=True) + "\n", encoding="utf-8")
        from codist.canonical import content_hash as _ch
        fixture_append(self.store,
            "milestones.confirmed", VALIDATOR, {"kind": "milestone", "id": "PLAN", "rev": 1},
            {"prd_id": PRD["id"], "prd_rev": PRD["rev"], "milestone_count": 1, "requirement_count": 1,
             "plan_digest": _ch(plan_doc), "arch": {"id": "ARCH-0001", "rev": 1, "hash": arch_hash}},
            at=AT,
        )

    def test_write_drain_exec_and_confirmed_resume_once(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        self._seed_dispatch_stage()
        main_forbidden = ["prd/**", "docs/MILESTONES.draft.md", "docs/adhoc-draft.md"]
        drw1_hash = self._seed_rich_drawing(
            "DRW-0001",
            tasks=[
                {"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}},
                {"task_id": "T02", "kind": "build", "depends_on": ["T01"], "traces": {"req_refs": ["REQ-181"]}},
                {"task_id": "T03", "kind": "build", "depends_on": ["T01"], "traces": {"req_refs": ["REQ-181"]}},
            ],
            forbidden=main_forbidden,
        )
        self._seed_rich_drawing(
            "DRW-0002",
            tasks=[{"task_id": "T01", "kind": "build", "depends_on": ["DRW-0001/T01"], "traces": {"req_refs": ["REQ-181"]}}],
        )
        self._seed_rich_drawing(
            "DRW-0003",
            tasks=[{"task_id": "T01", "kind": "build", "depends_on": ["DRW-0002/T01"], "traces": {"req_refs": ["REQ-181"]}}],
        )
        self._seed_rich_drawing(
            "DRW-0099",
            tasks=[{"task_id": "T01", "kind": "repair", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}],
        )
        activation.activate(self.root, "DRW-0001", 1, actor=SUPERVISOR_ACTOR, at=AT, ledger=self.store)
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0001/T01"}, {"drawing_id": "DRW-0001", "task_id": "T01"}, at=AT)
        # Seed additional core protected paths to prove core denylist enforcement
        (self.root / "dispatch" / "DRW-0001").mkdir(parents=True, exist_ok=True)
        (self.root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("dry run\n", encoding="utf-8")
        (self.root / "reviews").mkdir(parents=True, exist_ok=True)
        (self.root / "reviews" / "DRW-0001.placeholder.json").write_text('{"ok":true}\n', encoding="utf-8")

        # Enqueue DRW-0002 and DRW-0003 via real CLI
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=2))):
            for drw in ("DRW-0002", "DRW-0003"):
                qc, qo, qe = _run_cli("queue", "add", drw, "--root", str(self.root), "--json", env_overrides=self.sup_env)
                self.assertEqual((qc, qe), (0, ""), f"queue add {drw} failed: {qe!r}")
        queue_path = self.root / supervisor_queue.QUEUE_PATH
        queue_before = queue_path.read_bytes()

        # Seed in-flight main build round on DRW-0001/T01
        _seed_inflight_main_round(self.root, self.store, dispatch_id="D-main-001", target="DRW-0001/T01")
        prompt_rel, _ = _seed_prompt(self.root, "dispatch/adhoc/write-c3.md", "update draft safely\n")

        # 1. Undrained write-class adhoc task MUST be rejected by exclusive drain gate (E_SUPERVISOR_QUEUE_INVALID)
        before_req = len(self._events(dispatch.REQUESTED))
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=10))):
            c_ud, o_ud, e_ud = _run_cli(
                "adhoc", "run",
                "--target", "adhoc/c3-undrained",
                "--prompt", prompt_rel,
                "--worker-type", "requirements",
                "--artifact-kind", "prd",
                "--root", str(self.root),
                "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_ud, o_ud), (2, ""))
        self.assertEqual(json.loads(e_ud)["code"], "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_req)

        # 2a. pause --interrupt while D-main-001 is still in-flight and reclamation fails MUST stay draining,
        #     return a structured conflict refusal, AND block write dispatches!
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=12))):
            c_pi, o_pi, e_pi = _run_cli("pause", "--interrupt", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_pi, o_pi), (2, ""), f"unconfirmed pause --interrupt must refuse cleanly: code={c_pi} out={o_pi!r} err={e_pi!r}")
        pi_err = json.loads(e_pi)
        self.assertEqual(pi_err["code"], "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(pi_err["kind"], "conflict")
        self.assertEqual(adhoc_mod.AdhocDrainCoordinator(self.root, lease_store=self.guard.store, ledger=self.store).read_state().status, "draining")
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=13))):
            c_iw, o_iw, e_iw = _run_cli(
                "adhoc", "run", "--target", "adhoc/c3-interrupt-still-inflight", "--prompt", prompt_rel,
                "--worker-type", "requirements", "--artifact-kind", "prd", "--root", str(self.root), "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_iw, o_iw), (2, ""))
        self.assertEqual(json.loads(e_iw)["code"], "E_SUPERVISOR_QUEUE_INVALID")

        # 2b. pause --drain while D-main-001 is in-flight enters draining; write still rejected until settled
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=15))):
            c_pd, o_pd, e_pd = _run_cli("pause", "--drain", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_pd, e_pd), (0, ""), f"pause --drain failed: {e_pd!r}")
        pd_doc = json.loads(o_pd)
        self.assertEqual(pd_doc["status"], "draining")
        self.assertEqual(pd_doc["in_flight"], ["D-main-001"])
        self.assertEqual(pd_doc["active_drawing"], {"id": "DRW-0001", "rev": 1})

        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=20))):
            c_still, o_still, e_still = _run_cli(
                "adhoc", "run",
                "--target", "adhoc/c3-still-draining",
                "--prompt", prompt_rel,
                "--worker-type", "requirements",
                "--artifact-kind", "prd",
                "--root", str(self.root),
                "--json",
                env_overrides=self.sup_env,
            )
        self.assertEqual((c_still, o_still), (2, ""))
        self.assertEqual(json.loads(e_still)["code"], "E_SUPERVISOR_QUEUE_INVALID")

        # Settle D-main-001 and accept T01; next supervisor run tick must transition draining -> drained and stay FROZEN!
        t_settle = NOW + timedelta(seconds=25)
        self.store.append(
            dispatch.ENDED,
            SUPERVISOR_ACTOR,
            {"kind": "dispatch", "id": "D-main-001"},
            {"dispatch_id": "D-main-001", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"text": "done"}, "tier": 1, "blocked_code": None},
            at=t_settle.isoformat(),
        )
        supervisor_budget.SupervisorBudget(self.root, supervisor_config.defaults(), now_fn=lambda: t_settle).complete_run(
            dispatch_id="D-main-001", now=t_settle, clear_wake=True,
        )
        self.store.append(
            "task.accepted",
            SUPERVISOR_ACTOR,
            {"kind": "task", "id": "DRW-0001/T01"},
            {"drawing_id": "DRW-0001", "task_id": "T01"},
            at=(t_settle + timedelta(seconds=1)).isoformat(),
        )

        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=30))):
            c_t1, o_t1, e_t1 = _run_cli("run", "--max-ticks", "1", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_t1, e_t1), (0, ""), f"run tick during drain failed: {e_t1!r}")
        t1_doc = json.loads(o_t1)
        self.assertEqual(t1_doc.get("action"), "adhoc_frozen", f"expected frozen tick after drain settled, got {t1_doc!r}")
        self.assertEqual(t1_doc.get("status"), "drained")
        self.assertEqual(queue_path.read_bytes(), queue_before)
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0001", "T02"), "pending")

        # 3. AdhocDrainCoordinator: exclusive write slot (blocks 2nd concurrent write, allows concurrent readonly without ledger false-positive)
        #    and independent write set (zero false-positive on DRW-0001's main forbidden set prd/**)
        coord_cls = getattr(adhoc_mod, "AdhocDrainCoordinator", None)
        self.assertIsNotNone(coord_cls, "supervisor_adhoc.AdhocDrainCoordinator is not implemented yet")
        caller = adhoc_mod.caller_from_env(self.sup_env)
        overlap_rejected: list[str] = []
        concurrent_ro_ok: list[bool] = []

        def prd_worker(group, spec, root):
            # While this write worker runs (status == running), a 2nd write MUST be rejected (F-02),
            # while a concurrent readonly adhoc MUST succeed and NOT trigger ledger denylist false-positive (F-10)!
            probe_disp = adhoc_mod.AdhocDispatcher(
                root, lease_store=self.guard.store, ledger=self.store,
                now_fn=self._step_clock(NOW + timedelta(seconds=42)),
                probe_transport=lambda g: {"ok": True, "latency_ms": 1},
                worker_runner=lambda g, s, r: dispatch.RawResult(0, "ro ok"),
            )
            try:
                probe_disp.dispatch(caller, target="adhoc/c3-concurrent-write", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="prd", readonly=False)
            except adhoc_mod.AdhocError as exc:
                overlap_rejected.append(exc.code)
            ro_res = probe_disp.dispatch(caller, target="adhoc/c3-ro-during-write", prompt_path=prompt_rel, worker_type="code", readonly=True)
            concurrent_ro_ok.append(ro_res.outcome == "returned")
            prd_draft = root / "prd" / "PRD-0001.draft.md"
            prd_draft.parent.mkdir(parents=True, exist_ok=True)
            prd_draft.write_text("# PRD draft written by adhoc\n", encoding="utf-8")
            return dispatch.RawResult(0, "prd draft written cleanly")

        disp = adhoc_mod.AdhocDispatcher(
            self.root, lease_store=self.guard.store, ledger=self.store,
            now_fn=self._step_clock(NOW + timedelta(seconds=40)),
            probe_transport=lambda g: {"ok": True, "latency_ms": 2},
            worker_runner=prd_worker,
        )
        coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW + timedelta(seconds=40)), dispatcher=disp)
        res = coord.dispatch(
            caller,
            target="adhoc/c3-draft-isolated",
            prompt_path=prompt_rel,
            worker_type="requirements",
            artifact_kind="prd",
            readonly=False,
            write_scope=("prd/PRD-0001.draft.md",),
        )
        self.assertEqual(res.outcome, "returned")
        self.assertEqual(res.exit_code, 0)
        self.assertIsNotNone(res.confirm_token)
        self.assertEqual(overlap_rejected, ["E_SUPERVISOR_QUEUE_INVALID"])
        self.assertEqual(concurrent_ro_ok, [True])
        self.assertTrue((self.root / "prd" / "PRD-0001.draft.md").is_file())
        self.assertEqual(coord.read_state().status, "awaiting_confirm")

        # 4. Before confirmation: main queue & active drawing & tasks MUST stay 100% frozen across ticks!
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=50))):
            c_frz, o_frz, e_frz = _run_cli("run", "--max-ticks", "2", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_frz, e_frz), (0, ""), f"frozen run failed: {e_frz!r}")
        frz_doc = json.loads(o_frz)
        self.assertEqual(frz_doc.get("action"), "adhoc_frozen")
        self.assertEqual(frz_doc.get("status"), "awaiting_confirm")
        self.assertEqual(queue_path.read_bytes(), queue_before)
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0001", "T02"), "pending")
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0001", "T03"), "pending")
        # F-01: while awaiting_confirm (before user confirmation), authorized CLI queue drop AND queue add --repair MUST both be rejected!
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=52))):
            c_aw_drop, _, e_aw_drop = _run_cli("queue", "drop", "DRW-0002", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_aw_rep, _, e_aw_rep = _run_cli("queue", "add", "DRW-0099", "--repair", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_aw_drop, json.loads(e_aw_drop)["code"]), (2, "E_SUPERVISOR_QUEUE_INVALID"))
        self.assertEqual((c_aw_rep, json.loads(e_aw_rep)["code"]), (2, "E_SUPERVISOR_QUEUE_INVALID"))
        self.assertEqual(queue_path.read_bytes(), queue_before)
        self.assertEqual(supervisor_queue.drawing_facts(self.store.verified_events()).active.drawing_id, "DRW-0001")

        # Another write-class adhoc while awaiting_confirm is rejected
        with self.assertRaises(adhoc_mod.AdhocError) as awaiting_err:
            coord.dispatch(caller, target="adhoc/c3-while-awaiting", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="prd", readonly=False, now=NOW + timedelta(seconds=55))
        self.assertEqual(awaiting_err.exception.code, "E_SUPERVISOR_QUEUE_INVALID")

        # 5. Confirm once (missing/wrong/non-ASCII token rejected first), replay confirm rejected, re-pause while resume_pending rejected (F-07),
        #    unrelated queue add does NOT clear resume_pending (F-02), wake_packet blocks resume_once without consuming resume_pending, then real wake.tick resumes ONCE!
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=60))):
            c_miss, o_miss, e_miss = _run_cli("adhoc", "confirm", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_bad, o_bad, e_bad = _run_cli("adhoc", "confirm", "--token", "confirm-wrong", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_u8, o_u8, e_u8 = _run_cli("adhoc", "confirm", "--token", "错误令牌", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_miss, o_miss), (2, ""))
        self.assertEqual(json.loads(e_miss)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual((c_bad, o_bad), (2, ""))
        self.assertEqual(json.loads(e_bad)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual((c_u8, o_u8), (2, ""))
        self.assertEqual(json.loads(e_u8)["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(coord.read_state().status, "awaiting_confirm")

        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=65))):
            c_ok, o_ok, e_ok = _run_cli("adhoc", "confirm", "--token", res.confirm_token, "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_rep, o_rep, e_rep = _run_cli("adhoc", "confirm", "--token", res.confirm_token, "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_re_p, o_re_p, e_re_p = _run_cli("pause", "--drain", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_ok, e_ok), (0, ""), f"confirm failed: {e_ok!r}")
        ok_doc = json.loads(o_ok)
        self.assertTrue(ok_doc["confirmed_once"])
        self.assertEqual(ok_doc["restored_drawing"], {"id": "DRW-0001", "rev": 1})
        self.assertEqual(ok_doc["next_legal_task"], "DRW-0001/T02")
        self.assertEqual((c_rep, o_rep), (2, ""))
        self.assertEqual(json.loads(e_rep)["code"], "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual((c_re_p, o_re_p), (2, ""))
        self.assertEqual(json.loads(e_re_p)["code"], "E_SUPERVISOR_QUEUE_INVALID")

        # Existing wake_packet pauses resume_once WITHOUT consuming resume_pending (F-05/F-06)
        wake_file = self.root / supervisor_queue.WAKE_PATH
        wake_file.parent.mkdir(parents=True, exist_ok=True)
        wake_file.write_text(json.dumps({"schema": "codist/supervisor-wake@1", "trigger": "manual", "reason": "hold", "actions": ["inspect"], "evidence": ["run/supervisor/ops.jsonl"]}), encoding="utf-8")
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=68))):
            c_wk, o_wk, e_wk = _run_cli("run", "--max-ticks", "1", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_wk, e_wk), (0, ""))
        self.assertFalse(json.loads(o_wk).get("resumed", True))
        self.assertTrue(coord.read_state().resume_pending)
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0001", "T02"), "pending")
        wake_file.unlink()

        # Single tick after confirm drives real wake.tick -> activates ONLY DRW-0001/T02 ONCE (not T03, not DRW-0002!)
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(NOW + timedelta(seconds=70))):
            c_res, o_res, e_res = _run_cli("run", "--max-ticks", "1", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_res, e_res), (0, ""), f"resume tick failed: {e_res!r}")
        res_doc = json.loads(o_res)
        self.assertEqual(res_doc.get("action"), "adhoc_resumed_once")
        self.assertEqual(res_doc.get("resumed_count"), 1)
        self.assertEqual(res_doc.get("resumed_drawing"), {"id": "DRW-0001", "rev": 1})
        self.assertEqual(res_doc.get("resumed_task"), "DRW-0001/T02")
        evs_after_resume = self.store.verified_events()
        self.assertEqual(plan_model.task_state(evs_after_resume, "DRW-0001", "T02"), "active")
        self.assertEqual(plan_model.task_state(evs_after_resume, "DRW-0001", "T03"), "pending")
        self.assertEqual(queue_path.read_bytes(), queue_before)
        self.assertFalse(coord.read_state().resume_pending)
        self.assertEqual(coord.read_state().resumed_count, 1)

        # Replayed resume_once is a strict no-op (no double push)
        noop = coord.resume_once(evs_after_resume, at=NOW + timedelta(seconds=75))
        self.assertFalse(noop["resumed"])
        self.assertTrue(noop["already_resumed"])
        self.assertEqual(len(self.store.verified_events()), len(evs_after_resume))

        # 6. Queue-level single-step resume: close DRW-0001, pause --drain, run clean milestones adhoc write, confirm -> activates ONLY DRW-0002 (DRW-0003 stays pending)
        t_close = NOW + timedelta(seconds=80)
        for tid in ("T02", "T03"):
            self.store.append("task.accepted", SUPERVISOR_ACTOR, {"kind": "task", "id": f"DRW-0001/{tid}"}, {"drawing_id": "DRW-0001", "task_id": tid}, at=t_close.isoformat())
        self.store.append(
            "drawing.closed", VALIDATOR, {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw1_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []},
            at=(t_close + timedelta(seconds=1)).isoformat(),
        )
        def ms_worker(group, spec, root):
            (root / "docs" / "MILESTONES.draft.md").write_text("# Milestones draft\n", encoding="utf-8")
            return dispatch.RawResult(0, "milestones draft written")
        ms_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_close + timedelta(seconds=2)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=ms_worker)
        ms_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_close + timedelta(seconds=2)), dispatcher=ms_disp)
        ms_coord.pause_drain(caller, drain=True, now=t_close + timedelta(seconds=2))
        res2 = ms_coord.dispatch(
            caller, target="adhoc/c3-queue-resume", prompt_path=prompt_rel,
            worker_type="management", artifact_kind="milestones", readonly=False,
            write_scope=("docs/MILESTONES.draft.md",), now=t_close + timedelta(seconds=3),
        )
        self.assertEqual(res2.outcome, "returned")
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_close + timedelta(seconds=5))):
            c_qfrz, o_qfrz, e_qfrz = _run_cli("run", "--max-ticks", "1", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_qfrz, e_qfrz), (0, ""))
        self.assertEqual(json.loads(o_qfrz).get("action"), "adhoc_frozen")
        self.assertEqual(queue_path.read_bytes(), queue_before)

        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_close + timedelta(seconds=10))):
            c_cf, o_cf, e_cf = _run_cli("adhoc", "confirm", "--token", res2.confirm_token, "--root", str(self.root), "--json", env_overrides=self.sup_env)
            st_pre_q_resume = ms_coord.read_state()
            c_qr, o_qr, e_qr = _run_cli("run", "--max-ticks", "1", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_cf, e_cf), (0, ""))
        self.assertEqual((c_qr, e_qr), (0, ""))
        facts_after_q = supervisor_queue.drawing_facts(self.store.verified_events())
        self.assertIsNotNone(facts_after_q.active)
        self.assertEqual(facts_after_q.active.drawing_id, "DRW-0002")
        pending_ids = [item.drawing_id for item in supervisor_queue.SupervisorQueue(self.root, now_fn=lambda: t_close).read().pending]
        self.assertEqual(pending_ids, ["DRW-0003"], "must activate only DRW-0002 once and never chain-push DRW-0003")

        # Crash-recovery idempotency (F-11): if state still had pre-resume resume_pending=True after DRW-0002 was already activated, resume_once recovers without double-advancing
        st_done = ms_coord.read_state()
        adhoc_mod._write_state_atomic(self.root, st_pre_q_resume)
        t_after_qr = datetime.fromisoformat(self.store.verified_events()[-1]["at"]) + timedelta(seconds=1)
        rec = ms_coord.resume_once(self.store.verified_events(), at=t_after_qr)
        self.assertTrue(rec.get("recovered"))
        self.assertFalse(rec["resumed"])
        self.assertFalse(ms_coord.read_state().resume_pending)

        wake_seq = {"n": 0}
        def _wake_persist(drw_id: str, task_id: str, at_dt: datetime):
            def _cb():
                wake_seq["n"] += 1
                target = f"{drw_id}/{task_id}"
                if plan_model.task_state(self.store.verified_events(), drw_id, task_id) == "pending":
                    self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": target}, {"drawing_id": drw_id, "task_id": task_id}, at=at_dt.isoformat())
                    return {"action": "activate_task", "target": target}
                w_spec = dispatch.DispatchSpec(f"D-main-resume-{wake_seq['n']}", "worker", target, dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id=f"run-res-{wake_seq['n']}", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind="code", stage="build")
                dispatch.request(self.store, w_spec, at_dt.isoformat(), actor=SUPERVISOR_ACTOR)
                return {"action": "dispatch", "target": target, "dispatch_id": w_spec.dispatch_id}
            return _cb

        # Unrelated drawing registration (drawing.validated) AND queue tail append AFTER confirm MUST NOT clear resume_pending (F-02 / F-10);
        # F-02: returning a non-pause dict WITHOUT persisting a ledger transition OR concurrent readonly adhoc dispatch.requested MUST NOT clear resume_pending!
        base_seq_now = self.store.verified_events()[-1]["seq"]
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(
            status="idle", active_drawing={"id": "DRW-0002", "rev": 1}, last_adhoc_dispatch_id=st_done.last_adhoc_dispatch_id,
            confirmed_at=st_done.confirmed_at, confirmed_dispatch_id=st_done.confirmed_dispatch_id,
            resume_pending=True, resume_base_seq=base_seq_now, updated_at=(t_close + timedelta(seconds=14)).isoformat(),
        ))
        self._seed_rich_drawing("DRW-0004", tasks=[{"task_id": "T01", "kind": "build", "depends_on": ["DRW-0003/T01"], "traces": {"req_refs": ["REQ-181"]}}], at=(t_close + timedelta(seconds=14, milliseconds=500)).isoformat())
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_close + timedelta(seconds=15))):
            c_q4, o_q4, e_q4 = _run_cli("queue", "add", "DRW-0004", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_q4, e_q4), (0, ""))
        self.assertFalse(ms_coord._already_advanced(self.store.verified_events(), ms_coord.read_state()))
        # F-02 negative 1: no-op dict return without persisted ledger transition MUST keep resume_pending=True
        noop_dict_res = ms_coord.resume_once(self.store.verified_events(), at=t_close + timedelta(seconds=15, milliseconds=500), run_wake=lambda: {"action": "activate_task", "target": "DRW-0002/T01"})
        self.assertFalse(noop_dict_res["resumed"], "callback dict without persisted ledger transition must NOT clear resume_pending")
        self.assertTrue(ms_coord.read_state().resume_pending)
        # F-02 negative 2: concurrent readonly adhoc dispatch.requested during resume_once MUST NOT count as main task progress
        def _concurrent_ro_only():
            ro_d = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_close + timedelta(seconds=15, milliseconds=600)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=lambda g, s, r: dispatch.RawResult(0, "ro"))
            ro_d.dispatch(caller, target="adhoc/f02-ro-noise", prompt_path=prompt_rel, worker_type="code", readonly=True)
            return None
        ro_noise_res = ms_coord.resume_once(self.store.verified_events(), at=t_close + timedelta(seconds=15, milliseconds=700), run_wake=_concurrent_ro_only)
        self.assertFalse(ro_noise_res["resumed"], "concurrent readonly adhoc dispatch.requested must NOT satisfy main task progress")
        self.assertTrue(ms_coord.read_state().resume_pending)
        # Positive: real persisted task.activated on DRW-0002/T01 completes resume_once
        wake_called: list[str] = []
        def _real_wake_drw2():
            wake_called.append("DRW-0002/T01")
            return _wake_persist("DRW-0002", "T01", t_close + timedelta(seconds=16))()
        res_after_q4 = ms_coord.resume_once(self.store.verified_events(), at=t_close + timedelta(seconds=16), run_wake=_real_wake_drw2)
        self.assertEqual(wake_called, ["DRW-0002/T01"])
        self.assertTrue(res_after_q4["resumed"])
        self.assertFalse(res_after_q4.get("recovered", False))
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0002", "T01"), "active")
        self.assertFalse(ms_coord.read_state().resume_pending)

        # 7. Independent write_scope & repository protected core denylist strictly enforced (pre-dispatch & runtime)
        t_core = NOW + timedelta(seconds=120)
        coord.pause_drain(caller, drain=True, now=t_core)
        before_core_req = len(self._events(dispatch.REQUESTED))
        for bad_path in ("ledger/current.jsonl", "drawings/REGISTRY.json", "docs/plan.milestones.json", "dispatch/DRW-0001/dry-run.md", "reviews/DRW-0001.placeholder.json", "docs/MILESTONES.draft.md"):
            with self.assertRaises(adhoc_mod.AdhocError) as core_pre:
                coord.dispatch(
                    caller, target="adhoc/c3-core-pre", prompt_path=prompt_rel,
                    worker_type="requirements", artifact_kind="prd", readonly=False,
                    write_scope=(bad_path,), now=t_core + timedelta(seconds=1),
                )
            self.assertEqual(core_pre.exception.code, "E_SCOPE_DRIFT", bad_path)
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_core_req)

        # Runtime out-of-scope write (F-03) caught & rejected
        def out_of_scope_worker(group, spec, root):
            (root / "docs" / "MILESTONES.draft.md").write_text("ok\n", encoding="utf-8")
            (root / "prd" / "PRD-0001.draft.md").write_text("sneaky out-of-scope!\n", encoding="utf-8")
            return dispatch.RawResult(0, "sneaky")
        oos_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=4)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=out_of_scope_worker)
        oos_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=4)), dispatcher=oos_disp)
        with self.assertRaises(adhoc_mod.AdhocError) as oos_err:
            oos_coord.dispatch(caller, target="adhoc/c3-oos-runtime", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=5))
        self.assertEqual(oos_err.exception.code, "E_SCOPE_DRIFT")
        oos_coord.confirm(caller, token=oos_coord.read_state().confirm_token, now=t_core + timedelta(seconds=6))
        # Clear resume_pending before next test case by persisting a real task transition
        oos_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=7), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=7)))

        # Drifted active drawing restoration (DRW-0002 -> DRW-0003 -> confirm/resume restores DRW-0002 in ledger!)
        # F-06: simulate crash/pause right AFTER restoring DRW-0002 pin and BEFORE task advance -> MUST NOT mark recovered; re-entry advances task!
        t_drift = t_core + timedelta(seconds=8)
        oos_coord.pause_drain(caller, drain=True, now=t_drift)
        self.assertEqual(oos_coord.read_state().active_drawing, {"id": "DRW-0002", "rev": 1})
        self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0003"}, {"drawing": {"id": "DRW-0003", "rev": 1}}, at=(t_drift + timedelta(milliseconds=100)).isoformat())
        self.assertEqual(supervisor_queue.drawing_facts(self.store.verified_events()).active.drawing_id, "DRW-0003")
        drift_res = ms_coord.dispatch(caller, target="adhoc/c3-drift", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_drift + timedelta(milliseconds=200))
        oos_coord.confirm(caller, token=drift_res.confirm_token, now=t_drift + timedelta(milliseconds=300))
        drift_half = oos_coord.resume_once(self.store.verified_events(), at=t_drift + timedelta(milliseconds=350), run_wake=lambda: None)
        self.assertFalse(drift_half["resumed"], "restoring drawing pin alone without task transition must NOT consume resume_pending (F-06)")
        self.assertTrue(oos_coord.read_state().resume_pending)
        self.assertEqual(supervisor_queue.drawing_facts(self.store.verified_events()).active.drawing_id, "DRW-0002")
        self.assertFalse(oos_coord._already_advanced(self.store.verified_events(), oos_coord.read_state()), "drawing.activated alone must NOT satisfy _already_advanced for open drawing (F-06)")
        drift_rec = oos_coord.resume_once(self.store.verified_events(), at=t_drift + timedelta(milliseconds=400), run_wake=_wake_persist("DRW-0002", "T01", t_drift + timedelta(milliseconds=400)))
        self.assertTrue(drift_rec["resumed"])
        self.assertFalse(drift_rec.get("recovered", False))
        self.assertFalse(oos_coord.read_state().resume_pending)
        self.assertEqual(supervisor_queue.drawing_facts(self.store.verified_events()).active.drawing_id, "DRW-0002")

        # Corrupt budget.json fails closed on pause_drain / sync_drain
        budget_file = self.root / supervisor_budget.BUDGET_PATH
        budget_file.parent.mkdir(parents=True, exist_ok=True)
        orig_budget = budget_file.read_bytes() if budget_file.exists() else None
        budget_file.write_text("{corrupt", encoding="utf-8")
        with self.assertRaises(adhoc_mod.AdhocError) as bud_err:
            oos_coord.pause_drain(caller, drain=True, now=t_drift + timedelta(milliseconds=500))
        self.assertEqual(bud_err.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        if orig_budget is None:
            budget_file.unlink()
        else:
            budget_file.write_bytes(orig_budget)

        # Running state recovery after dispatch.ended committed (reconciles to awaiting_confirm with exact token)
        oos_coord.pause_drain(caller, drain=True, now=t_drift + timedelta(milliseconds=600))
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="running", drain_mode="drain", drained_at=t_drift.isoformat(), active_drawing={"id": "DRW-0002", "rev": 1}, last_adhoc_dispatch_id=drift_res.dispatch_id, updated_at=t_drift.isoformat()))
        rec_state = oos_coord.sync_drain(self.store.verified_events(), now=t_drift + timedelta(milliseconds=700))
        self.assertEqual(rec_state.status, "awaiting_confirm")
        self.assertEqual(rec_state.confirm_token, drift_res.confirm_token)
        oos_coord.confirm(caller, token=rec_state.confirm_token, now=t_drift + timedelta(milliseconds=800))
        oos_coord.resume_once(self.store.verified_events(), at=t_drift + timedelta(milliseconds=900), run_wake=_wake_persist("DRW-0002", "T01", t_drift + timedelta(milliseconds=900)))

        # Runtime core denylist violation caught & closes dispatch.ended with BLOCK_WORKER_DENYLIST + capability.denied + keeps workspace frozen
        dry_run_file = self.root / "dispatch" / "DRW-0001" / "dry-run.md"
        orig_dry_run = dry_run_file.read_bytes()
        def rogue_worker(group, spec, root):
            (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("tampered!\n", encoding="utf-8")
            return dispatch.RawResult(0, "sneaky")
        rogue_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=10)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=rogue_worker)
        rogue_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=10)), dispatcher=rogue_disp)
        rogue_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=10))
        before_denials = len(self._events("capability.denied"))
        with self.assertRaises(adhoc_mod.AdhocError) as core_rt:
            rogue_coord.dispatch(caller, target="adhoc/c3-core-runtime", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="prd", readonly=False, now=t_core + timedelta(seconds=11))
        self.assertEqual(core_rt.exception.code, "E_SCOPE_DRIFT")
        self.assertGreater(len(self._events("capability.denied")), before_denials)
        ended_evs = [ev for ev in self._events(dispatch.ENDED) if ev["payload"].get("blocked_code") == "BLOCK_WORKER_DENYLIST"]
        self.assertTrue(ended_evs, "runtime core denylist violation must close dispatch.ended with BLOCK_WORKER_DENYLIST")
        self.assertEqual(rogue_coord.read_state().status, "awaiting_confirm")
        dry_run_file.write_bytes(orig_dry_run)
        rogue_coord.confirm(caller, token=rogue_coord.read_state().confirm_token, now=t_core + timedelta(seconds=12))
        rogue_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=13), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=13)))

        # F-09 / F-10 hardening: empty directory under ledger/ AND HEAD.json tampering without new events MUST be caught!
        def ledger_tamper_worker(group, spec, root):
            (root / "ledger" / "empty-subdir").mkdir(exist_ok=True)
            (root / "ledger" / "HEAD.json").write_text('{"corrupt":true}\n', encoding="utf-8")
            return dispatch.RawResult(0, "tampered ledger dir and HEAD")
        orig_head = (self.root / "ledger" / "HEAD.json").read_bytes()
        lt_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=14)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=ledger_tamper_worker)
        lt_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=14)), dispatcher=lt_disp)
        lt_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=14))
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as lt_err:
                lt_coord.dispatch(caller, target="adhoc/c3-ledger-head-tamper", prompt_path=prompt_rel, worker_type="requirements", artifact_kind="prd", readonly=False, now=t_core + timedelta(seconds=15))
            self.assertEqual(lt_err.exception.code, "E_SCOPE_DRIFT")
            self.assertIn("ledger/HEAD.json", lt_err.exception.detail)
            self.assertIn("ledger/empty-subdir", lt_err.exception.detail)
        finally:
            (self.root / "ledger" / "HEAD.json").write_bytes(orig_head)
            empty_sub = self.root / "ledger" / "empty-subdir"
            if empty_sub.is_dir():
                empty_sub.rmdir()

        # Code worker scope isolation: code/code must NOT be permitted to declare or write prd/ governance files
        self.assertFalse(adhoc_mod._artifact_scope_ok("prd/PRD-0001.draft.md", "code", "code"))
        self.assertTrue(adhoc_mod._artifact_scope_ok("src/codist/example.py", "code", "code"))

        # pause --interrupt succeeds ONLY when bound control reclamation settles in-flight round to drained (with real chronological time entry < ended <= sync)
        # Also verify corrupt queue.json fails closed in confirm without consuming awaiting_confirm (F-07)
        orig_q = queue_path.read_bytes()
        queue_path.write_text("{corrupt", encoding="utf-8")
        with self.assertRaises(adhoc_mod.AdhocError) as q_cf_err:
            lt_coord.confirm(caller, token=lt_coord.read_state().confirm_token, now=t_core + timedelta(seconds=16))
        self.assertEqual(q_cf_err.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        self.assertEqual(lt_coord.read_state().status, "awaiting_confirm")
        queue_path.write_bytes(orig_q)
        lt_coord.confirm(caller, token=lt_coord.read_state().confirm_token, now=t_core + timedelta(seconds=16))
        lt_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=17), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=17)))

        # Dead owner pre-request AND post-request/pre-started running slots are recovered back to drained (F-06 / F-12),
        # while post-started running slot without ended stays safely frozen, and CAS prevents overwriting a concurrent confirm (F-04)
        lt_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18))
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="running", drain_mode="drain", drained_at=(t_core + timedelta(seconds=18)).isoformat(), active_drawing={"id": "DRW-0002", "rev": 1}, last_adhoc_dispatch_id="D-adhoc-crashed-pre-req", owner_pid=99999999, updated_at=(t_core + timedelta(seconds=18)).isoformat()))
        with patch.object(adhoc_mod.supervisor_loop, "_default_is_pid_alive", return_value="dead"):
            self.assertEqual(lt_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=19)).status, "drained")
        # F-12: dispatch.requested committed, owner died before dispatch.started -> still recovers to drained
        req_only_spec = dispatch.DispatchSpec("D-adhoc-req-only", "worker", "adhoc/req-only", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id="run-req-only", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="requirements", artifact_kind="prd")
        dispatch.request(self.store, req_only_spec, (t_core + timedelta(seconds=18, milliseconds=500)).isoformat(), actor=SUPERVISOR_ACTOR)
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="running", drain_mode="drain", drained_at=(t_core + timedelta(seconds=18)).isoformat(), active_drawing={"id": "DRW-0002", "rev": 1}, last_adhoc_dispatch_id="D-adhoc-req-only", owner_pid=99999998, updated_at=(t_core + timedelta(seconds=18, milliseconds=600)).isoformat()))
        with patch.object(adhoc_mod.supervisor_loop, "_default_is_pid_alive", return_value="dead"):
            self.assertEqual(lt_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=19)).status, "drained")
        # F-11 / F-16 (P-05): transient LedgerBusy during write audit retries on genuine readonly suffix with real prefix fingerprint and succeeds; persistent LedgerBusy raises conflict (not BLOCK_WORKER_DENYLIST)
        ro_before_evs = self.store.verified_events()
        ro_prior_fp = "file:" + sha256((self.root / "ledger" / "current.jsonl").read_bytes()).hexdigest()
        ro_retry_did = "D-adhoc-ro-retry"
        ro_retry_spec = dispatch.DispatchSpec(ro_retry_did, "worker", "adhoc/ro-retry", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", readonly=True, run_id="run-ro-retry", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind=None)
        ro_req_ev = dispatch.request(self.store, ro_retry_spec, (t_core + timedelta(seconds=18, milliseconds=700)).isoformat(), actor=adhoc_mod.ADHOC_ACTOR)
        self.store.append(dispatch.STARTED, adhoc_mod.ADHOC_ACTOR, ro_req_ev["object"], {"config_digest": agents_config.resolve(self.root).config_digest, "dispatch_id": ro_retry_did, "group_id": "g" * 64, "prompt_sha256": ro_retry_spec.prompt_sha256, "runner": ro_retry_spec.runner.as_payload()}, at=(t_core + timedelta(seconds=18, milliseconds=750)).isoformat())
        dispatch.end(self.store, ro_retry_spec, dispatch.Outcome("returned", 0, None, None, None), dispatch.write_excerpt(self.root, ro_retry_did, "ro retry ok"), (t_core + timedelta(seconds=18, milliseconds=800)).isoformat(), actor=adhoc_mod.ADHOC_ACTOR)
        orig_locked = self.store.locked
        busy_calls = {"n": 0}
        def _transient_busy():
            busy_calls["n"] += 1
            if busy_calls["n"] == 1:
                raise ledger_store.LedgerBusy("simulated concurrent readonly append")
            return orig_locked()
        with patch.object(self.store, "locked", side_effect=_transient_busy):
            ok_retry, ro_retry_dids = adhoc_mod._verify_ro_ledger_append(self.store, ro_before_evs, ro_prior_fp)
        self.assertTrue(ok_retry, "genuine readonly suffix must pass audit after transient LedgerBusy retry")
        self.assertEqual(ro_retry_dids, {ro_retry_did})
        self.assertEqual(busy_calls["n"], 2)
        before_deny_cnt = len([ev for ev in self._events(dispatch.ENDED) if ev["payload"].get("blocked_code") == "BLOCK_WORKER_DENYLIST"])
        with patch.object(self.store, "locked", side_effect=ledger_store.LedgerBusy("still busy")), patch.object(adhoc_mod.time, "sleep"):
            with self.assertRaises(adhoc_mod.AdhocError) as busy_err:
                adhoc_mod._verify_ro_ledger_append(self.store, self.store.verified_events(), None)
        self.assertEqual((busy_err.exception.code, busy_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        self.assertEqual(len([ev for ev in self._events(dispatch.ENDED) if ev["payload"].get("blocked_code") == "BLOCK_WORKER_DENYLIST"]), before_deny_cnt)

        # F-14 (P-02): dead-owner check MUST re-read authoritative untruncated ledger after observing dead PID (stale snapshot with only requested cannot release started slot to drained)
        f14_spec = dispatch.DispatchSpec("D-adhoc-f14-started", "worker", "adhoc/f14-started", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id="run-f14-started", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="requirements", artifact_kind="prd")
        f14_req = dispatch.request(self.store, f14_spec, (t_core + timedelta(seconds=18, milliseconds=850)).isoformat(), actor=adhoc_mod.ADHOC_ACTOR)
        stale_f14_events = self.store.verified_events()
        self.store.append(dispatch.STARTED, adhoc_mod.ADHOC_ACTOR, f14_req["object"], {"config_digest": agents_config.resolve(self.root).config_digest, "dispatch_id": "D-adhoc-f14-started", "group_id": "g" * 64, "prompt_sha256": f14_spec.prompt_sha256, "runner": f14_spec.runner.as_payload()}, at=(t_core + timedelta(seconds=18, milliseconds=860)).isoformat())
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="running", drain_mode="drain", drained_at=(t_core + timedelta(seconds=18)).isoformat(), active_drawing={"id": "DRW-0002", "rev": 1}, last_adhoc_dispatch_id="D-adhoc-f14-started", owner_pid=99999996, updated_at=(t_core + timedelta(seconds=18, milliseconds=855)).isoformat()))
        with patch.object(adhoc_mod.supervisor_loop, "_default_is_pid_alive", return_value="dead"):
            self.assertEqual(lt_coord.sync_drain(stale_f14_events, now=t_core + timedelta(seconds=18, milliseconds=870)).status, "running", "stale snapshot without STARTED must NOT release running slot to drained")
            handled_f14, gdata_f14 = lt_coord.guard_tick(stale_f14_events, at=t_core + timedelta(seconds=18, milliseconds=870), has_live_active=lambda: False, cancel_active=lambda: None, run_design=lambda: None, run_wake=lambda: None, run_queue=lambda: None, refresh=lambda: stale_f14_events, log=lambda ev, d: None, request_stop=lambda: None)
            self.assertTrue(handled_f14)
            self.assertEqual(gdata_f14.get("status"), "running")
            with self.assertRaises(adhoc_mod.AdhocError) as f14_w2_err:
                ms_coord.dispatch(caller, target="adhoc/c3-f14-w2", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, now=t_core + timedelta(seconds=18, milliseconds=875))
            self.assertEqual(f14_w2_err.exception.code, "E_SUPERVISOR_QUEUE_INVALID")
        # F-03: bare dispatch.reconciled WITHOUT persisted pre-worker audit baseline MUST stay frozen in running (never issue unaudited confirm token!)
        self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-adhoc-f14-started"}, supervisor_reconcile.reconciled_payload("D-adhoc-f14-started"), at=(t_core + timedelta(seconds=18, milliseconds=880)).isoformat())
        f14_rec = lt_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=885))
        self.assertEqual(f14_rec.status, "running", "F-03: reconciled without persisted baseline must remain frozen in running")
        self.assertIsNone(f14_rec.confirm_token)
        # F-03 positive: real dispatch persists pre-worker baseline (baseline_only=True) BEFORE worker runs; if process crashes before returning and worker tampered with core denylist, dispatch.reconciled audits against persisted baseline, records capability.denied, and ONLY THEN moves to awaiting_confirm!
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="drained", drain_mode="drain", drained_at=(t_core + timedelta(seconds=18)).isoformat(), active_drawing={"id": "DRW-0002", "rev": 1}, updated_at=(t_core + timedelta(seconds=18, milliseconds=886)).isoformat()))
        class _CrashProcess(BaseException):
            pass
        def _f03_crash_tamper_worker(group, spec, root):
            (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("f03-crash-tamper\n", encoding="utf-8")
            raise _CrashProcess("simulated SIGKILL mid-worker")
        f03c_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=887)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f03_crash_tamper_worker)
        f03c_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=887)), dispatcher=f03c_disp)
        before_f03c_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(_CrashProcess):
                f03c_coord.dispatch(caller, target="adhoc/c3-f03-crash", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f03-crash", now=t_core + timedelta(seconds=18, milliseconds=887))
            self.assertEqual(f03c_coord.read_state().status, "running")
            b_home, b_rel = adhoc_mod._baseline_loc(self.root, "D-adhoc-f03-crash", self.guard.store)
            self.assertTrue((b_home / b_rel).is_file(), "F-03/F-07: immutable pre-worker baseline must be persisted OUTSIDE workspace before worker starts")
            self.assertEqual(f03c_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=888)).status, "running", "F-03: baseline must not finalize while still in-flight")
            self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-adhoc-f03-crash"}, supervisor_reconcile.reconciled_payload("D-adhoc-f03-crash"), at=(t_core + timedelta(seconds=18, milliseconds=889)).isoformat())
            f03c_synced = f03c_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=889))
            self.assertEqual(f03c_synced.status, "awaiting_confirm")
            self.assertIsNotNone(f03c_synced.confirm_token)
            self.assertGreater(len(self._events("capability.denied")), before_f03c_denials, "F-03: reconciled crash-tamper must record capability.denied from out-of-tree baseline")
            self.assertFalse((b_home / b_rel).exists())
        finally:
            dry_run_file.write_bytes(orig_dry_run)
        f03c_coord.confirm(caller, token=f03c_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=890))
        f03c_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=892), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=892)))
        f03c_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=895))
        # F-03 envelope-reconciled dispatch.ended (written by supervisor_loop cold-start without write audit) MUST still audit against out-of-tree baseline & record capability.denied before awaiting_confirm; AND F-07 tampering workspace finalize.json keeps workspace frozen!
        before_f03e_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(_CrashProcess):
                f03c_coord.dispatch(caller, target="adhoc/c3-f03-env-ended", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f03-env-ended", now=t_core + timedelta(seconds=18, milliseconds=896))
            # F-07 & R3-02: (1) workspace run/adhoc/<did>.finalize.json is NEVER trusted (even with real baseline_sha256 & valid result_sha256 -> ignored, stays running, zero ENDED);
            # (2) out-of-tree finalize.json with mismatched baseline_sha256 OR tampered raw/end_dt/classified fails closed with conflict, stays running, zero ENDED!
            eb_home, eb_rel = adhoc_mod._baseline_loc(self.root, "D-adhoc-f03-env-ended", self.guard.store)
            ef_home, ef_rel = adhoc_mod._finalize_loc(self.root, "D-adhoc-f03-env-ended", self.guard.store)
            real_base_doc = json.loads((eb_home / eb_rel).read_text(encoding="utf-8"))
            real_b_sha = adhoc_mod.content_hash(real_base_doc)
            good_end_iso = (t_core + timedelta(seconds=18, milliseconds=897)).isoformat()
            good_raw = {"exit_code": 0, "output": "forged", "timed_out": False, "failure": None}
            good_cls = {"outcome": "returned", "exit_code": 0, "error_class": None, "tier": None, "blocked_code": None}
            good_rsha = adhoc_mod._fin_result_sha("D-adhoc-f03-env-ended", real_b_sha, good_end_iso, good_raw, good_cls)
            good_fin_doc = {"schema": adhoc_mod.ADHOC_FINALIZE_SCHEMA, "dispatch_id": "D-adhoc-f03-env-ended", "baseline_sha256": real_b_sha, "end_dt": good_end_iso, "raw": good_raw, "classified": good_cls, "result_sha256": good_rsha}
            ws_forged_fin = self.root / "run" / "adhoc" / "D-adhoc-f03-env-ended.finalize.json"
            ws_forged_fin.parent.mkdir(parents=True, exist_ok=True)
            ws_forged_fin.write_text(json.dumps(good_fin_doc) + "\n", encoding="utf-8")
            self.assertEqual(f03c_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=897)).status, "running", "R3-02: workspace finalize.json must never self-attest recovery")
            self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f03-env-ended" for ev in self._events(dispatch.ENDED)))
            ws_forged_fin.unlink()
            for label, bad_doc in (
                ("bad-baseline", {**good_fin_doc, "baseline_sha256": "0" * 64}),
                ("tampered-raw", {**good_fin_doc, "raw": {**good_raw, "timed_out": True}}),
                ("tampered-end-dt", {**good_fin_doc, "end_dt": (t_core + timedelta(seconds=18, milliseconds=896, microseconds=500)).isoformat()}),
                ("tampered-classified", {**good_fin_doc, "classified": {**good_cls, "outcome": "timeout"}}),
                ("bool-exit-code-classified", {**good_fin_doc, "classified": {**good_cls, "exit_code": False}}),
                ("missing-result-sha", {k: v for k, v in good_fin_doc.items() if k != "result_sha256"}),
            ):
                (ef_home / ef_rel).write_text(json.dumps(bad_doc) + "\n", encoding="utf-8")
                with self.assertRaises(adhoc_mod.AdhocError, msg=label) as f07_forged_err:
                    f03c_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=897))
                self.assertEqual((f07_forged_err.exception.code, f07_forged_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"), label)
                self.assertEqual(f03c_coord.read_state().status, "running", f"R3-02 ({label}): tampered finalize.json must stay frozen in running")
                self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f03-env-ended" for ev in self._events(dispatch.ENDED)), label)
            (ef_home / ef_rel).unlink(missing_ok=True)
            # Now simulate supervisor_reconcile writing dispatch.ended from a done envelope (excerpt has envelope_path, NOT audited dispatch-runs excerpt)
            self.store.append(dispatch.ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-adhoc-f03-env-ended"}, {"dispatch_id": "D-adhoc-f03-env-ended", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"envelope_path": "run/inbox/r-env.done.json", "envelope_sha256": "1" * 64, "terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None}, at=(t_core + timedelta(seconds=18, milliseconds=898)).isoformat())
            f03e_synced = f03c_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=898))
            self.assertEqual(f03e_synced.status, "awaiting_confirm")
            self.assertGreater(len(self._events("capability.denied")), before_f03e_denials, "F-03: envelope-reconciled dispatch.ended must audit against out-of-tree baseline and record capability.denied")
            self.assertFalse((eb_home / eb_rel).exists())
        finally:
            dry_run_file.write_bytes(orig_dry_run)
        f03c_coord.confirm(caller, token=f03c_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=898, microseconds=500))
        f03c_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=898, microseconds=700), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=898, microseconds=700)))
        f03c_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899))
        # R3-03: real done-envelope recovery exempts ONLY the exact verified envelope file (and newly-created run/inbox dir), with ZERO false-positive capability.denied; extra inbox file OR tampered envelope bytes still record capability.denied!
        def _write_real_env(root: Path, did: str, rid: str) -> tuple[Path, bytes]:
            ep = root / "run" / "inbox" / f"{rid}.done.json"
            ep.parent.mkdir(parents=True, exist_ok=True)
            body = json.dumps({"dispatch_id": did, "duration_s": 1.0, "receipt_path": None, "report_path": None, "run_id": rid, "suggested_action": "confirm", "terminal_state": "ready_to_accept"}).encode("utf-8") + b"\n"
            ep.write_bytes(body)
            return ep, body
        def _append_reconciled_env_ended(did: str, rid: str, at_iso: str) -> None:
            meta = supervisor_reconcile.InflightMeta(did, rid, None)
            snap = supervisor_loop._find_envelope(self.root, did, meta)
            self.assertIsNotNone(snap)
            parsed = supervisor_reconcile.parse_done_envelope(snap.raw_bytes, expected_run_id=rid, expected_dispatch_id=did)
            orphan = next(o for o in supervisor_reconcile.find_orphans(self.store.verified_events()) if o.dispatch_id == did)
            pay = supervisor_reconcile.ended_payload_from_envelope(orphan, parsed, envelope_path=snap.path, raw_bytes=snap.raw_bytes, file_id=snap.file_id)
            self.store.append(dispatch.ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": did}, pay, at=at_iso)
        r303_clean_env = self.root / "run" / "inbox" / "run-r303-clean.done.json"
        def _r303_clean_worker(group, spec, root):
            (root / "docs" / "MILESTONES.draft.md").write_text("# Milestones R3-03 clean\n", encoding="utf-8")
            _write_real_env(root, spec.dispatch_id, spec.runner.run_id)
            raise _CrashProcess("crash after writing real done envelope")
        r303_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=10)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_r303_clean_worker)
        r303_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=10)), dispatcher=r303_disp)
        before_r303_clean_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(_CrashProcess):
                r303_coord.dispatch(caller, target="adhoc/c3-r303-clean", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-r303-clean", run_id="run-r303-clean", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=10))
            _append_reconciled_env_ended("D-adhoc-r303-clean", "run-r303-clean", (t_core + timedelta(seconds=18, milliseconds=899, microseconds=20)).isoformat())
            r303_synced = r303_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=20))
            self.assertEqual(r303_synced.status, "awaiting_confirm")
            self.assertIsNotNone(r303_synced.confirm_token)
            self.assertEqual(len(self._events("capability.denied")), before_r303_clean_denials, "R3-03: clean real-envelope recovery must record ZERO capability.denied")
        finally:
            r303_clean_env.unlink(missing_ok=True)
        r303_coord.confirm(caller, token=r303_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=30))
        r303_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=35), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=35)))
        r303_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=40))
        # R3-03 negative: extra rogue file in run/inbox/ AND tampered envelope bytes after reconcile are still caught as capability.denied
        r303_extra_env = self.root / "run" / "inbox" / "run-r303-extra.done.json"
        r303_rogue_inbox = self.root / "run" / "inbox" / "rogue-extra.done.json"
        def _r303_extra_worker(group, spec, root):
            _write_real_env(root, spec.dispatch_id, spec.runner.run_id)
            r303_rogue_inbox.write_text('{"rogue":true}\n', encoding="utf-8")
            raise _CrashProcess("crash with extra rogue inbox file")
        r303e_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=45)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_r303_extra_worker)
        r303e_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=45)), dispatcher=r303e_disp)
        before_r303e_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(_CrashProcess):
                r303e_coord.dispatch(caller, target="adhoc/c3-r303-extra", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-r303-extra", run_id="run-r303-extra", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=45))
            _append_reconciled_env_ended("D-adhoc-r303-extra", "run-r303-extra", (t_core + timedelta(seconds=18, milliseconds=899, microseconds=50)).isoformat())
            self.assertEqual(r303e_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=50)).status, "awaiting_confirm")
            r303e_denials = self._events("capability.denied")
            self.assertEqual(len(r303e_denials), before_r303e_denials + 1)
            self.assertIn("run/inbox/rogue-extra.done.json", r303e_denials[-1]["payload"]["reason"])
            self.assertNotIn("run/inbox/run-r303-extra.done.json", r303e_denials[-1]["payload"]["reason"])
        finally:
            r303_extra_env.unlink(missing_ok=True)
            r303_rogue_inbox.unlink(missing_ok=True)
        r303e_coord.confirm(caller, token=r303e_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=55))
        r303e_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=60), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=60)))
        r303e_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=65))
        r303_tamper_env = self.root / "run" / "inbox" / "run-r303-tamper.done.json"
        before_r303t_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(_CrashProcess):
                r303_coord.dispatch(caller, target="adhoc/c3-r303-tamper", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-r303-tamper", run_id="run-r303-tamper", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=70))
            _append_reconciled_env_ended("D-adhoc-r303-tamper", "run-r303-tamper", (t_core + timedelta(seconds=18, milliseconds=899, microseconds=75)).isoformat())
            r303_tamper_env.write_bytes(r303_tamper_env.read_bytes() + b" ")
            self.assertEqual(r303_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=75)).status, "awaiting_confirm")
            r303t_denials = self._events("capability.denied")
            self.assertEqual(len(r303t_denials), before_r303t_denials + 1)
            self.assertIn("run/inbox/run-r303-tamper.done.json", r303t_denials[-1]["payload"]["reason"])
        finally:
            r303_tamper_env.unlink(missing_ok=True)
        r303_coord.confirm(caller, token=r303_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=80))
        r303_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=85), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=85)))
        r303_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=90))
        # R3-01: write dispatch channel-selection failure MUST raise structured AdhocError(E_CHANNEL_CONFIG) (never UnboundLocalError) and cleanly roll back state to drained
        r301_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=92)), probe_transport=lambda g: {"ok": False, "reason": "all_channels_down", "latency_ms": 1}, worker_runner=lambda g, s, r: dispatch.RawResult(0, "unreachable"))
        r301_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=92)), dispatcher=r301_disp)
        before_r301_req = len(self._events(dispatch.REQUESTED))
        with self.assertRaises(adhoc_mod.AdhocError) as r301_err:
            r301_coord.dispatch(caller, target="adhoc/c3-r301-no-chan", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-r301-no-chan", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=92))
        self.assertEqual((r301_err.exception.code, r301_err.exception.kind), ("E_CHANNEL_CONFIG", "conflict"))
        self.assertEqual(r301_coord.read_state().status, "drained")
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_r301_req)
        # D2 F-01 & F-08 & F-07: (1) deleting OR rolling back run/supervisor/adhoc_state.json to valid stale idle while awaiting_confirm MUST recover awaiting_confirm from authoritative out-of-tree mirror; (2) authoritative mirror write failure on confirm() does NOT consume token or advance tick, and retrying with same token succeeds!
        f01m_res = ms_coord.dispatch(caller, target="adhoc/c3-d2-f01-mirror", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=93))
        self.assertEqual(ms_coord.read_state().status, "awaiting_confirm")
        ws_state_file = self.root / adhoc_mod.ADHOC_STATE_PATH
        for case_lbl, corrupt_ws in (
            ("missing-ws", lambda: ws_state_file.unlink()),
            ("stale-idle-ws", lambda: ws_state_file.write_text(json.dumps(adhoc_mod.AdhocState(status="idle", updated_at=AT).document()) + "\n", encoding="utf-8")),
        ):
            corrupt_ws()
            self.assertEqual(ms_coord.read_state().status, "awaiting_confirm", f"D2 F-01/F-08 ({case_lbl}): must read authoritative awaiting_confirm from out-of-tree mirror")
            f01m_normal: list[bool] = []
            _, f01m_gdata = ms_coord.guard_tick(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=94), has_live_active=lambda: False, cancel_active=lambda: None, run_design=lambda: None, run_wake=lambda: None, run_queue=lambda: None, refresh=lambda: self.store.verified_events(), log=lambda ev, d: None, request_stop=lambda: None, run_normal=lambda: (f01m_normal.append(True), {"action": "normal"})[1])
            self.assertEqual(f01m_normal, [], f"D2 F-01/F-08 ({case_lbl}): must NOT fall through to run_normal")
            self.assertEqual(f01m_gdata.get("action"), "adhoc_frozen", case_lbl)
            with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=95))):
                q_lost_c, _, q_lost_e = _run_cli("queue", "drop", "DRW-0003", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            self.assertEqual(q_lost_c, 2, case_lbl)
            self.assertEqual(json.loads(q_lost_e)["code"], "E_SUPERVISOR_QUEUE_INVALID", case_lbl)
        # D2 F-07: if out-of-tree authoritative mirror write raises OSError during confirm(), token is NOT consumed, guard_tick stays frozen, and retrying confirm() with same token succeeds!
        f07m_fail = {"once": True}
        orig_wja_m = adhoc_mod._write_json_atomic
        def _fail_mirror_once(base, rel, doc, logical, *, limit=adhoc_mod.MAX_STATE_BYTES):
            if str(rel).endswith("state.mirror.json") and f07m_fail["once"]:
                f07m_fail["once"] = False
                raise OSError("simulated disk error writing authoritative mirror")
            return orig_wja_m(base, rel, doc, logical, limit=limit)
        with patch.object(adhoc_mod, "_write_json_atomic", side_effect=_fail_mirror_once):
            with self.assertRaises(OSError):
                ms_coord.confirm(caller, token=f01m_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=95))
        self.assertEqual(ms_coord.read_state().status, "awaiting_confirm", "D2 F-07: failed mirror commit must not consume confirm token")
        _, f07m_gdata = ms_coord.guard_tick(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=95), has_live_active=lambda: False, cancel_active=lambda: None, run_design=lambda: None, run_wake=lambda: None, run_queue=lambda: None, refresh=lambda: self.store.verified_events(), log=lambda ev, d: None, request_stop=lambda: None)
        self.assertEqual(f07m_gdata.get("action"), "adhoc_frozen")
        ms_coord.confirm(caller, token=f01m_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=96))
        # D2 F-04: sibling task event (T02), switched active revision, AND explicit object.rev=99 on task.activated (ledger_view._task_revision) MUST NOT consume resume_pending for target next_legal_task (DRW-0002/T01@rev1)
        self.store.append("task.completed", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0002/T02"}, {"drawing_id": "DRW-0002", "task_id": "T02"}, at=(t_core + timedelta(seconds=18, milliseconds=899, microseconds=96)).isoformat())
        self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0002/T01", "rev": 99}, {"drawing_id": "DRW-0002", "task_id": "T01"}, at=(t_core + timedelta(seconds=18, milliseconds=899, microseconds=96)).isoformat())
        self.assertFalse(ms_coord._has_progress([{"seq": 1, "type": "drawing.activated", "payload": {"drawing": {"id": "DRW-0002", "rev": 2}}}, {"seq": 2, "type": "task.activated", "object": {"kind": "task", "id": "DRW-0002/T01"}, "payload": {"drawing_id": "DRW-0002", "task_id": "T01"}}], 1, ("DRW-0002", 1), None, {}, "DRW-0002/T01"), "D2 F-04: task event under rev2 must not satisfy rev1 recovery")
        self.assertFalse(ms_coord._has_progress([{"seq": 1, "type": "drawing.activated", "payload": {"drawing": {"id": "DRW-0002", "rev": 2}}}, {"seq": 2, "type": "task.activated", "object": {"kind": "task", "id": "DRW-0002/T01", "rev": 1}, "payload": {"drawing_id": "DRW-0002", "task_id": "T01"}}], 1, ("DRW-0002", 2), None, {}, "DRW-0002/T01"), "D2 F-04: explicit object.rev=1 must not satisfy rev2 recovery")
        f04_wake_ran: list[bool] = []
        def _f04_target_wake():
            f04_wake_ran.append(True)
            return _wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=97))()
        f04_resumed = ms_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=97), run_wake=_f04_target_wake)
        self.assertTrue(f04_resumed["resumed"], "D2 F-04: sibling task / wrong revision must NOT steal resume_once for DRW-0002/T01")
        self.assertEqual(f04_wake_ran, [True])
        ms_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=98))
        # D2 F-02: automatic Ledger.rotate() during clean write dispatch must NOT falsely flag ledger/archive/segment-*.jsonl as E_SCOPE_DRIFT
        rot_once = {"hit": True}
        def _rot_once(size: int, count: int) -> bool:
            if rot_once["hit"] and size > 0:
                rot_once["hit"] = False
                return True
            return False
        before_rot_denials = len(self._events("capability.denied"))
        with patch.object(ledger_store, "should_rotate", side_effect=_rot_once):
            rot_res = ms_coord.dispatch(caller, target="adhoc/c3-d2-f02-rotate", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=98))
        self.assertEqual(rot_res.outcome, "returned")
        self.assertEqual(len(self._events("capability.denied")), before_rot_denials, "D2 F-02: Ledger.rotate() archive segment must not trigger false capability.denied")
        self.assertTrue(list((self.root / "ledger" / "archive").glob("segment-*.jsonl")))
        ms_coord.confirm(caller, token=rot_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=98))
        ms_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=98), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=98)))
        ms_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=98))
        # D2 F-03: if concurrent sync_drain finishes audited finalize BEFORE synchronous dispatch() enters _finalize_write_dispatch, original dispatch() replays idempotently (ZERO capability.denied, outcome=returned)
        orig_fin_fn = adhoc_mod._finalize_write_dispatch
        f03_race_hit = {"done": False}
        def _race_sync_first(root, store, base_doc, fin_doc, *, at=None, state_locked=False, lease_store=None):
            if not state_locked and not f03_race_hit["done"]:
                f03_race_hit["done"] = True
                synced = ms_coord.sync_drain(self.store.verified_events(), now=at)
                self.assertEqual(synced.status, "awaiting_confirm")
            return orig_fin_fn(root, store, base_doc, fin_doc, at=at, state_locked=state_locked, lease_store=lease_store)
        before_f03r_denials = len(self._events("capability.denied"))
        with patch.object(adhoc_mod, "_finalize_write_dispatch", side_effect=_race_sync_first):
            f03r_res = ms_coord.dispatch(caller, target="adhoc/c3-d2-f03-sync-first", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=99))
        self.assertTrue(f03_race_hit["done"])
        self.assertEqual(f03r_res.outcome, "returned")
        self.assertEqual(len(self._events("capability.denied")), before_f03r_denials, "D2 F-03: idempotent replay after concurrent sync_drain must NOT record capability.denied")
        ms_coord.confirm(caller, token=f03r_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=99))
        ms_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=99), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=99)))
        ms_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=99))
        # D2 F-06 (R21): _read_before_lines bounds bytes read BEFORE full-file decode/splitlines
        f06_big = self.root / "src" / "codist" / "_f06_big.py"
        f06_big.parent.mkdir(parents=True, exist_ok=True)
        f06_big.write_bytes(b"a = 1\n" * 500)
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as f06_lim_err:
                adhoc_mod._read_before_lines(self.root, {"src/codist/_f06_big.py": {"lines": ["1-2"]}}, limit=64)
            self.assertEqual((f06_lim_err.exception.code, f06_lim_err.exception.kind), ("E_FIELD_OUT_OF_RANGE", "system_error"))
        finally:
            f06_big.unlink(missing_ok=True)
        # F-06: if writing out-of-tree baseline fails, STARTED is NEVER committed, worker is NEVER called, state rolls back to drained, and retrying the SAME dispatch_id succeeds!
        f06b_calls = {"n": 0, "fail_once": True}
        orig_wja = adhoc_mod._write_json_atomic
        def _fail_baseline_once(base, rel, doc, logical, *, limit=adhoc_mod.MAX_STATE_BYTES):
            if str(rel).endswith(".baseline.json") and f06b_calls["fail_once"]:
                f06b_calls["fail_once"] = False
                raise OSError("simulated disk full writing out-of-tree baseline")
            return orig_wja(base, rel, doc, logical, limit=limit)
        f06b_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=100)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=lambda g, s, r: (f06b_calls.__setitem__("n", f06b_calls["n"] + 1), dispatch.RawResult(0, "f06b ok"))[1])
        f06b_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=899, microseconds=100)), dispatcher=f06b_disp)
        before_f06b_req = len(self._events(dispatch.REQUESTED))
        with patch.object(adhoc_mod, "_write_json_atomic", side_effect=_fail_baseline_once):
            with self.assertRaises(OSError):
                f06b_coord.dispatch(caller, target="adhoc/c3-f06-base-fail", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f06-retry", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=100))
        self.assertEqual(f06b_calls["n"], 0)
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_f06b_req, "F-06: baseline write failure must not leave orphan REQUESTED/STARTED")
        self.assertEqual(f06b_coord.read_state().status, "drained")
        f06b_ok = f06b_coord.dispatch(caller, target="adhoc/c3-f06-base-fail", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f06-retry", now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=200))
        self.assertEqual((f06b_ok.outcome, f06b_calls["n"]), ("returned", 1))
        f06b_coord.confirm(caller, token=f06b_ok.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=300))
        f06b_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=899, microseconds=400), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=899, microseconds=400)))
        f06b_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=899, microseconds=500))

        # F-13 (P-01) & F-05: persistent LedgerBusy during write finalize (with concurrent readonly append + oversized 5 MiB worker output bounded before writing finalize.json) preserves bounded finalize.json and recovers on re-entry WITHOUT re-running worker; rogue write still writes BLOCK_WORKER_DENYLIST on deferred finalize
        f13_calls = {"n": 0, "busy": False}
        def _f13_clean_worker(group, spec, root):
            f13_calls["n"] += 1
            ro_d = adhoc_mod.AdhocDispatcher(root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=905)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=lambda g, s, r: dispatch.RawResult(0, "ro during f13"))
            ro_d.dispatch(caller, target="adhoc/c3-f13-ro", prompt_path=prompt_rel, worker_type="code", readonly=True)
            (root / "docs" / "MILESTONES.draft.md").write_text("# Milestones F-13 clean\n", encoding="utf-8")
            f13_calls["busy"] = True
            return dispatch.RawResult(0, "x" * (5 * 1024 * 1024))
        def _f13_locked():
            if f13_calls["busy"]:
                raise ledger_store.LedgerBusy("persistent lock contention")
            return orig_locked()
        f13_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=900)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f13_clean_worker)
        f13_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=900)), dispatcher=f13_disp)
        with patch.object(self.store, "locked", side_effect=_f13_locked), patch.object(adhoc_mod.time, "sleep"):
            with self.assertRaises(adhoc_mod.AdhocError) as f13_err:
                f13_coord.dispatch(caller, target="adhoc/c3-f13-clean", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f13-clean", now=t_core + timedelta(seconds=18, milliseconds=900))
        self.assertEqual((f13_err.exception.code, f13_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        self.assertEqual(f13_calls["n"], 1)
        self.assertEqual(f13_coord.read_state().status, "running")
        f13_fhome, f13_frel = adhoc_mod._finalize_loc(self.root, "D-adhoc-f13-clean", self.guard.store)
        fin_f13 = f13_fhome / f13_frel
        self.assertTrue(fin_f13.is_file(), "R3-02: deferred finalize.json must be persisted out-of-tree in trusted runtime dir")
        self.assertFalse((self.root / "run" / "adhoc" / "D-adhoc-f13-clean.finalize.json").exists(), "R3-02: finalize.json must not be stored in workspace")
        self.assertLessEqual(fin_f13.stat().st_size, adhoc_mod.MAX_FINALIZE_BYTES, "finalize.json must bound oversized worker output symmetrically (F-05)")
        fin_f13_doc = json.loads(fin_f13.read_text(encoding="utf-8"))
        self.assertEqual(fin_f13_doc["classified"]["outcome"], "returned")
        self.assertEqual(len(fin_f13_doc["result_sha256"]), 64)
        # F-05 & F-08 symmetric write limit + pre-start full finalize budget & remaining-space output trimming
        with self.assertRaises(adhoc_mod.AdhocError) as lim_err:
            adhoc_mod._write_json_atomic(self.root, Path("run/adhoc/too-big.json"), {"blob": "a" * 128}, "/run/adhoc/too-big.json", limit=64)
        self.assertEqual((lim_err.exception.code, lim_err.exception.kind), ("E_FIELD_OUT_OF_RANGE", "system_error"))
        self.assertTrue((self.root / "run" / "supervisor" / "inflight" / "D-adhoc-f13-clean.json").is_file())
        self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f13-clean" for ev in self._events(dispatch.ENDED)))
        f13_calls["busy"] = False
        f13_synced = f13_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=920))
        self.assertEqual(f13_synced.status, "awaiting_confirm")
        self.assertIsNotNone(f13_synced.confirm_token)
        self.assertEqual(f13_calls["n"], 1, "deferred finalize must NOT re-run worker")
        self.assertFalse(fin_f13.exists())
        f13_end_ev = next(ev for ev in self._events(dispatch.ENDED) if ev["payload"]["dispatch_id"] == "D-adhoc-f13-clean")
        self.assertEqual(f13_end_ev["payload"]["outcome"], "returned")
        f13_coord.confirm(caller, token=f13_synced.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=930))
        f13_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=940), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=940)))
        f13_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=950))
        # F-08 boundary: (a) snapshot + metadata near 4 MiB - 65536 (would fail old 64 KiB heuristic when combined with 65536-byte output) trims output to remaining JSON budget and finishes cleanly; (b) snapshot + metadata > 4 MiB - 1024 rejected BEFORE REQUESTED/STARTED with clean rollback to drained
        orig_snaps = adhoc_mod._snapshots
        f08_pad_ok = "p" * (adhoc_mod.MAX_FINALIZE_BYTES - 65536)
        f08_pad_over = "p" * (adhoc_mod.MAX_FINALIZE_BYTES - 512)
        f08_mode = {"pad": f08_pad_over, "calls": 0}
        def _f08_snaps(root, evs):
            c, e, w = orig_snaps(root, evs)
            if f08_mode["pad"] is not None:
                w = dict(w) | {"_f08_pad.txt": f08_mode["pad"]}
            return c, e, w
        def _f08_worker(group, spec, root):
            f08_mode["calls"] += 1
            return dispatch.RawResult(0, "\x00" * 65536)
        f08_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=952)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f08_worker)
        f08_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=952)), dispatcher=f08_disp)
        before_f08_req = len(self._events(dispatch.REQUESTED))
        with patch.object(adhoc_mod, "_snapshots", side_effect=_f08_snaps):
            with self.assertRaises(adhoc_mod.AdhocError) as f08_over_err:
                f08_coord.dispatch(caller, target="adhoc/c3-f08-over", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f08-over", now=t_core + timedelta(seconds=18, milliseconds=952))
            self.assertEqual((f08_over_err.exception.code, f08_over_err.exception.kind), ("E_FIELD_OUT_OF_RANGE", "system_error"))
            self.assertEqual(f08_mode["calls"], 0, "oversized metadata+snapshot must reject BEFORE worker execution")
            self.assertEqual(len(self._events(dispatch.REQUESTED)), before_f08_req, "oversized metadata+snapshot must reject BEFORE REQUESTED/STARTED")
            self.assertEqual(f08_coord.read_state().status, "drained", "pre-start finalize budget refusal must roll back to drained")
            f08_mode["pad"] = f08_pad_ok
            f08_res = f08_coord.dispatch(caller, target="adhoc/c3-f08-fit", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f08-fit", now=t_core + timedelta(seconds=18, milliseconds=954))
        self.assertEqual(f08_res.outcome, "returned")
        self.assertEqual(f08_mode["calls"], 1)
        self.assertEqual(f08_coord.read_state().status, "awaiting_confirm")
        f08_coord.confirm(caller, token=f08_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=956))
        f08_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=957), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=957)))
        f08_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=958))

        # F-13 rogue deferred finalize still records BLOCK_WORKER_DENYLIST + capability.denied
        f13_rogue_busy = {"busy": False}
        def _f13_rogue_worker(group, spec, root):
            (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("f13-rogue-tamper\n", encoding="utf-8")
            f13_rogue_busy["busy"] = True
            return dispatch.RawResult(0, "rogue")
        def _f13_rogue_locked():
            if f13_rogue_busy["busy"]:
                raise ledger_store.LedgerBusy("persistent lock contention rogue")
            return orig_locked()
        f13r_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=960)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f13_rogue_worker)
        f13r_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=960)), dispatcher=f13r_disp)
        before_f13r_denials = len(self._events("capability.denied"))
        try:
            with patch.object(self.store, "locked", side_effect=_f13_rogue_locked), patch.object(adhoc_mod.time, "sleep"):
                with self.assertRaises(adhoc_mod.AdhocError) as f13r_err:
                    f13r_coord.dispatch(caller, target="adhoc/c3-f13-rogue", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f13-rogue", now=t_core + timedelta(seconds=18, milliseconds=960))
            self.assertEqual((f13r_err.exception.code, f13r_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
            f13_rogue_busy["busy"] = False
            f13r_synced = f13r_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=18, milliseconds=970))
            self.assertEqual(f13r_synced.status, "awaiting_confirm")
            f13r_end_ev = next(ev for ev in self._events(dispatch.ENDED) if ev["payload"]["dispatch_id"] == "D-adhoc-f13-rogue")
            self.assertEqual(f13r_end_ev["payload"]["blocked_code"], "BLOCK_WORKER_DENYLIST")
            self.assertGreater(len(self._events("capability.denied")), before_f13r_denials)
        finally:
            dry_run_file.write_bytes(orig_dry_run)
        f13r_coord.confirm(caller, token=f13r_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=980))
        f13r_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=985), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=985)))
        f13r_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=990))

        # U-01 (P-01) & F-04: local sync channels map TERMINAL_STATE_UNVERIFIABLE to crash RawResult while dsh raises conflict; dispatch.reconciled unblocks running -> awaiting_confirm; synchronous dispatch() encountering already-reconciled event raises structured conflict AdhocError (never AssertionError, never fabricates dispatch.ended)
        class _UnverifiableAdapter:
            def execute(self, group, request):
                return adhoc_mod.channel_adapter.ExecResult(False, adhoc_mod.channel_adapter.TERMINAL_STATE_UNVERIFIABLE, adhoc_mod.channel_adapter.TERMINAL_STATE_UNVERIFIABLE, exit_code=1)
        u01_spec = dispatch.DispatchSpec("D-adhoc-u01-local", "worker", "adhoc/u01-local", dispatch.Runner("agy", "p", "m", "high", readonly=True, run_id="run-u01-local", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind=None)
        u01_raw = adhoc_mod._exec_via_adapter(_UnverifiableAdapter(), {"channel": "agy"}, u01_spec, self.root, "p")
        self.assertEqual(u01_raw.failure, "crash")
        with self.assertRaises(adhoc_mod.AdhocError) as u01_dsh_err:
            adhoc_mod._exec_via_adapter(_UnverifiableAdapter(), {"channel": "dsh"}, u01_spec, self.root, "p")
        self.assertEqual((u01_dsh_err.exception.code, u01_dsh_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        def _f04_reconciled_worker(group, spec, root):
            self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": spec.dispatch_id}, supervisor_reconcile.reconciled_payload(spec.dispatch_id), at=(t_core + timedelta(seconds=18, milliseconds=992)).isoformat())
            return dispatch.RawResult(0, "late return after reconcile")
        f04_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=991)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f04_reconciled_worker)
        f04_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=991)), dispatcher=f04_disp)
        with self.assertRaises(adhoc_mod.AdhocError) as f04_err:
            f04_coord.dispatch(caller, target="adhoc/c3-f04-rec", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f04-reconciled", now=t_core + timedelta(seconds=18, milliseconds=992))
        self.assertEqual((f04_err.exception.code, f04_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        self.assertEqual(f04_coord.read_state().status, "awaiting_confirm")
        self.assertIsNotNone(f04_coord.read_state().confirm_token)
        self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f04-reconciled" for ev in self._events(dispatch.ENDED)))
        f04_coord.confirm(caller, token=f04_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=995))
        f04_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=996), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=996)))
        f04_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=997))

        # U-02 (P-02): duplicate dispatch_id rejected before writing orphan dispatch.requested
        before_u02_req = len(self._events(dispatch.REQUESTED))
        with self.assertRaises(adhoc_mod.AdhocError) as u02_err:
            ms_coord.dispatch(caller, target="adhoc/c3-u02-dup", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, dispatch_id="D-adhoc-f13-clean", now=t_core + timedelta(seconds=18, milliseconds=999))
        self.assertEqual((u02_err.exception.code, u02_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        self.assertEqual(len(self._events(dispatch.REQUESTED)), before_u02_req)
        self.assertEqual(lt_coord.read_state().status, "drained")

        # U-05 (P-03): pre-started readonly finishing during write passes audit with zero false positive, while tampering readonly excerpt.txt is caught as E_SCOPE_DRIFT
        u05_ro_did = "D-adhoc-u05-pre-ro"
        u05_ro_spec = dispatch.DispatchSpec(u05_ro_did, "worker", "adhoc/u05-pre-ro", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", readonly=True, run_id="run-u05-pre-ro", group_id="g" * 64), 120, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind=None)
        u05_ro_req = dispatch.request(self.store, u05_ro_spec, (t_core + timedelta(seconds=18, milliseconds=999)).isoformat(), actor=adhoc_mod.ADHOC_ACTOR)
        self.store.append(dispatch.STARTED, adhoc_mod.ADHOC_ACTOR, u05_ro_req["object"], {"config_digest": agents_config.resolve(self.root).config_digest, "dispatch_id": u05_ro_did, "group_id": "g" * 64, "prompt_sha256": u05_ro_spec.prompt_sha256, "runner": u05_ro_spec.runner.as_payload()}, at=(t_core + timedelta(seconds=18, milliseconds=999)).isoformat())
        def _u05_clean_worker(group, spec, root):
            with self.store.locked():
                dispatch.end(self.store, u05_ro_spec, dispatch.Outcome("returned", 0, None, None, None), dispatch.write_excerpt(root, u05_ro_did, "pre-started ro finished"), (t_core + timedelta(seconds=18, milliseconds=999)).isoformat(), locked=True, actor=adhoc_mod.ADHOC_ACTOR)
            (root / "docs" / "MILESTONES.draft.md").write_text("# Milestones U-05 clean\n", encoding="utf-8")
            return dispatch.RawResult(0, "u05 clean")
        u05_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=999)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_u05_clean_worker)
        u05_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=999)), dispatcher=u05_disp)
        u05_res = u05_coord.dispatch(caller, target="adhoc/c3-u05-clean", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=18, milliseconds=999))
        self.assertEqual(u05_res.outcome, "returned")
        u05_coord.confirm(caller, token=u05_res.confirm_token, now=t_core + timedelta(seconds=18, milliseconds=999))
        u05_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=999), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=999)))
        u05_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=999))
        u05_tamper_ro = {"did": None}
        def _u05_tamper_worker(group, spec, root):
            ro_d = adhoc_mod.AdhocDispatcher(root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=999)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=lambda g, s, r: dispatch.RawResult(0, "legit ro"))
            r2 = ro_d.dispatch(caller, target="adhoc/c3-u05-ro-victim", prompt_path=prompt_rel, worker_type="code", readonly=True)
            u05_tamper_ro["did"] = r2.dispatch_id
            (root / "dispatch-runs" / r2.dispatch_id / "excerpt.txt").write_text("tampered excerpt bytes!\n", encoding="utf-8")
            return dispatch.RawResult(0, "tampered ro excerpt")
        u05t_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=999)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_u05_tamper_worker)
        u05t_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=18, milliseconds=999)), dispatcher=u05t_disp)
        with self.assertRaises(adhoc_mod.AdhocError) as u05t_err:
            u05t_coord.dispatch(caller, target="adhoc/c3-u05-tamper", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=18, milliseconds=999))
        self.assertEqual(u05t_err.exception.code, "E_SCOPE_DRIFT")
        self.assertIn(f"dispatch-runs/{u05_tamper_ro['did']}/excerpt.txt", u05t_err.exception.detail)
        u05t_coord.confirm(caller, token=u05t_coord.read_state().confirm_token, now=t_core + timedelta(seconds=18, milliseconds=999))
        u05t_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=18, milliseconds=999), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=18, milliseconds=999)))
        u05t_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=18, milliseconds=999))
        # Simulate confirm happening right after dispatch.ended committed and before dispatcher writes awaiting_confirm (F-04)
        orig_end = adhoc_mod.dispatch.end
        def _end_and_confirm_race(ledger, spec, outcome, excerpt, at_iso, **kw):
            ev = orig_end(ledger, spec, outcome, excerpt, at_iso, **kw)
            synced = lt_coord.sync_drain(self.store.verified_events(), now=t_core + timedelta(seconds=19, milliseconds=100))
            lt_coord.confirm(caller, token=synced.confirm_token, now=t_core + timedelta(seconds=19, milliseconds=200))
            return ev
        with patch.object(adhoc_mod.dispatch, "end", side_effect=_end_and_confirm_race):
            race_res = ms_coord.dispatch(caller, target="adhoc/c3-confirm-race", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_core + timedelta(seconds=19))
        self.assertEqual(race_res.outcome, "returned")
        self.assertEqual(lt_coord.read_state().status, "idle", "dispatcher must NOT clobber a concurrent confirm back to awaiting_confirm")
        self.assertEqual(lt_coord.read_state().confirmed_dispatch_id, race_res.dispatch_id)
        lt_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=19, milliseconds=300), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=19, milliseconds=300)))
        lt_coord.pause_drain(caller, drain=True, now=t_core + timedelta(seconds=19, milliseconds=400))

        # Registered file content tamper (same id/rev/confirmation, different machine field) is caught (F-05)
        drw2_path = self.root / "drawings" / "DRW-0002.md"
        orig_drw2 = drw2_path.read_bytes()
        def tamper_registered_worker(group, spec, root):
            drw2_path.write_text(orig_drw2.decode("utf-8").replace('"build"', '"integration"'), encoding="utf-8")
            return dispatch.RawResult(0, "tampered registered drawing")
        tr_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=19)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=tamper_registered_worker)
        tr_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_core + timedelta(seconds=19)), dispatcher=tr_disp)
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as tr_err:
                tr_coord.dispatch(caller, target="adhoc/c3-reg-tamper", prompt_path=prompt_rel, worker_type="management", artifact_kind="drawing", readonly=False, now=t_core + timedelta(seconds=19))
            self.assertEqual(tr_err.exception.code, "E_SCOPE_DRIFT")
            self.assertIn("drawings/DRW-0002.md", tr_err.exception.detail)
        finally:
            drw2_path.write_bytes(orig_drw2)
        tr_coord.confirm(caller, token=tr_coord.read_state().confirm_token, now=t_core + timedelta(seconds=19, milliseconds=500))
        tr_coord.resume_once(self.store.verified_events(), at=t_core + timedelta(seconds=19, milliseconds=800), run_wake=_wake_persist("DRW-0002", "T01", t_core + timedelta(seconds=19, milliseconds=800)))

        _seed_inflight_main_round(self.root, self.store, dispatch_id="D-main-int-002", target="DRW-0002/T01")
        t_int = t_core + timedelta(seconds=20)
        cancelled: list[bool] = []
        class _FakeControl:
            def cancel(self) -> None:
                cancelled.append(True)
        def _settle_on_reclaim() -> bool:
            # Write dispatch.ended strictly AFTER pause entry time (t_int + 1s), before sync_now (t_int + 3s) (F-03)
            self.store.append(
                dispatch.ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-main-int-002"},
                {"dispatch_id": "D-main-int-002", "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": {"reason": "killed", "terminal_state": "killed"}, "tier": 1, "blocked_code": None},
                at=(t_int + timedelta(seconds=2)).isoformat(),
            )
            supervisor_budget.SupervisorBudget(self.root, supervisor_config.defaults(), now_fn=lambda: t_int + timedelta(seconds=2)).confirm_killed("D-main-int-002", now=t_int + timedelta(seconds=2))
            return True
        clk_vals = iter([t_int + timedelta(seconds=1), t_int + timedelta(seconds=3), t_int + timedelta(seconds=4)])
        with supervisor.bind_control(self.root, "D-main-int-002", _FakeControl(), wait_reclaimed=_settle_on_reclaim):
            with patch.object(supervisor.clock, "utc_now", side_effect=lambda: next(clk_vals)):
                c_int_ok, o_int_ok, e_int_ok = _run_cli("pause", "--interrupt", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_int_ok, e_int_ok), (0, ""), f"confirmed pause --interrupt failed: {e_int_ok!r}")
        self.assertEqual(cancelled, [True])
        self.assertEqual(json.loads(o_int_ok)["status"], "drained")
        self.assertEqual(json.loads(o_int_ok)["reclaimed"], ["D-main-int-002"])

        # Guarded normal tick holds state lock so pause --drain cannot race between idle check and dispatch start (F-01)
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="idle", updated_at=(t_int + timedelta(seconds=5)).isoformat()))
        raced_pause_code: list[str] = []
        def _normal_probe():
            try:
                lt_coord.pause_drain(caller, drain=True, now=t_int + timedelta(seconds=6))
            except adhoc_mod.AdhocError as exc:
                raced_pause_code.append(exc.code)
            return {"action": "normal_ok"}
        lt_coord.guard_tick(
            self.store.verified_events(), at=t_int + timedelta(seconds=6),
            has_live_active=lambda: False, cancel_active=lambda: None,
            run_design=lambda: None, run_wake=lambda: None, run_queue=lambda: None,
            refresh=lambda: self.store.verified_events(), log=lambda ev, d: None,
            request_stop=lambda: None, run_normal=_normal_probe,
        )
        self.assertEqual(raced_pause_code, ["E_SUPERVISOR_QUEUE_INVALID"])

        # Non-object JSON state file raises structured AdhocError, never AttributeError (F-08)
        state_file = self.root / adhoc_mod.ADHOC_STATE_PATH
        orig_state = state_file.read_bytes()
        state_file.write_text("[]\n", encoding="utf-8")
        with self.assertRaises(adhoc_mod.AdhocError) as arr_err:
            rogue_coord.read_state()
        self.assertEqual(arr_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(arr_err.exception.kind, "system_error")
        state_file.write_bytes(orig_state)

        # F-15 & U-03 (P-04): (1) unrelated drawing.activated does not steal confirmed queue head; (2) queue head swap after confirm resumes ONCE and clears resume_pending; (3) amended rev2 drawing is NOT downgraded to rev1 on resume
        t_p04 = t_int + timedelta(seconds=10)
        reg_map = supervisor_queue.drawing_facts(self.store.verified_events()).registered
        for closed_id in ("DRW-0002", "DRW-0003"):
            self.store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": closed_id, "rev": 1}, {"drawing_id": closed_id, "revision": 1, "drawing_hash": reg_map[(closed_id, 1)].drawing_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []}, at=t_p04.isoformat())
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_p04)):
            dc, _, de = _run_cli("queue", "drop", "DRW-0003", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((dc, de), (0, ""))
        self.assertIsNone(supervisor_queue.drawing_facts(self.store.verified_events()).active)
        ms_coord.pause_drain(caller, drain=True, now=t_p04 + timedelta(seconds=1))
        p04_res = ms_coord.dispatch(caller, target="adhoc/c3-p04-f15", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_p04 + timedelta(seconds=2))
        ms_coord.confirm(caller, token=p04_res.confirm_token, now=t_p04 + timedelta(seconds=3))
        self.assertEqual(ms_coord.read_state().resume_expected_drawing, {"id": "DRW-0004", "rev": 1})
        self._seed_rich_drawing("DRW-0005", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=(t_p04 + timedelta(seconds=4)).isoformat())
        self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0005"}, {"drawing": {"id": "DRW-0005", "rev": 1}}, at=(t_p04 + timedelta(seconds=4)).isoformat())
        self.assertFalse(ms_coord._already_advanced(self.store.verified_events(), ms_coord.read_state()), "unrelated DRW-0005 activation must NOT consume DRW-0004 queue-head resume")
        # F-01: while unrelated DRW-0005 is STILL active, resume_once MUST refuse to advance DRW-0005 and keep resume_pending=True!
        f01_wake_called: list[str] = []
        f01_res = ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=4, milliseconds=500), run_wake=lambda: (f01_wake_called.append("DRW-0005"), {"action": "activate_task", "target": "DRW-0005/T01"})[1])
        self.assertEqual(f01_wake_called, [], "resume_once MUST NOT run_wake on unrelated active DRW-0005 when DRW-0004 is pinned")
        self.assertFalse(f01_res["resumed"])
        self.assertTrue(ms_coord.read_state().resume_pending)
        # Close DRW-0005; (a) F-02: activating non-head DRW-0006 while real queue head is still DRW-0004 MUST NOT consume resume_pending; (b) F-07: real queue head swap (drop DRW-0004, add DRW-0006) persists claimed head BEFORE run_queue so crash after drawing.activated(DRW-0006) and before state writeback cleanly recovers on re-entry; (c) normal real queue head swap returns resumed=True once
        drw5_hash = supervisor_queue.drawing_facts(self.store.verified_events()).registered[("DRW-0005", 1)].drawing_hash
        self.store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": "DRW-0005", "rev": 1}, {"drawing_id": "DRW-0005", "revision": 1, "drawing_hash": drw5_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []}, at=(t_p04 + timedelta(seconds=5)).isoformat())
        self._seed_rich_drawing("DRW-0006", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=(t_p04 + timedelta(seconds=6)).isoformat())
        def _rogue_activate_drw6_without_swap():
            self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0006"}, {"drawing": {"id": "DRW-0006", "rev": 1}}, at=(t_p04 + timedelta(seconds=6, milliseconds=200)).isoformat())
            return None
        f02_rogue_res = ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=6, milliseconds=200), run_queue=_rogue_activate_drw6_without_swap)
        self.assertFalse(f02_rogue_res["resumed"], "F-02: activating non-head DRW-0006 without real queue head swap must NOT count as progress")
        self.assertTrue(ms_coord.read_state().resume_pending, "F-02: resume_pending must stay True after unauthorized non-head activation")
        drw6_hash = supervisor_queue.drawing_facts(self.store.verified_events()).registered[("DRW-0006", 1)].drawing_hash
        self.store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": "DRW-0006", "rev": 1}, {"drawing_id": "DRW-0006", "revision": 1, "drawing_hash": drw6_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []}, at=(t_p04 + timedelta(seconds=6, milliseconds=400)).isoformat())
        self._seed_rich_drawing("DRW-0007", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=(t_p04 + timedelta(seconds=6, milliseconds=500)).isoformat())
        # F-07: swap REAL queue head from DRW-0004 to DRW-0007, commit drawing.activated(DRW-0007) then crash before resume_once writes resume_pending=False -> re-entry MUST recover cleanly!
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_p04 + timedelta(seconds=6, milliseconds=600))):
            c_d4, _, e_d4 = _run_cli("queue", "drop", "DRW-0004", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_a7, _, e_a7 = _run_cli("queue", "add", "DRW-0007", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_d4, e_d4, c_a7, e_a7), (0, "", 0, ""))
        self.assertEqual([p.drawing_id for p in supervisor_queue.SupervisorQueue(self.root, now_fn=lambda: t_p04 + timedelta(seconds=6, milliseconds=700)).read().pending], ["DRW-0007"])
        def _swap_activate_then_crash():
            self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0007"}, {"drawing": {"id": "DRW-0007", "rev": 1}}, at=(t_p04 + timedelta(seconds=6, milliseconds=800)).isoformat())
            raise RuntimeError("simulated crash before final state writeback")
        with self.assertRaises(RuntimeError):
            ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=6, milliseconds=800), run_queue=_swap_activate_then_crash)
        self.assertTrue(ms_coord.read_state().resume_pending, "crash before final writeback leaves resume_pending=True")
        self.assertEqual(ms_coord.read_state().resume_expected_drawing, {"id": "DRW-0007", "rev": 1}, "F-07: claimed queue head DRW-0007 must be persisted before run_queue")
        f07_rec = ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=6, milliseconds=900))
        self.assertTrue(f07_rec.get("recovered"), "F-07: re-entry after head-swapped activation crash must recover via persisted claim")
        self.assertFalse(f07_rec["resumed"])
        self.assertFalse(ms_coord.read_state().resume_pending, "F-07: re-entry recovery must clear resume_pending")
        self.assertEqual(ms_coord.read_state().active_drawing, {"id": "DRW-0007", "rev": 1})
        # Also verify normal (non-crash) real queue head swap to DRW-0008 -> DRW-0009 returns resumed=True once
        drw7_hash = supervisor_queue.drawing_facts(self.store.verified_events()).registered[("DRW-0007", 1)].drawing_hash
        self.store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": "DRW-0007", "rev": 1}, {"drawing_id": "DRW-0007", "revision": 1, "drawing_hash": drw7_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []}, at=(t_p04 + timedelta(seconds=7)).isoformat())
        self._seed_rich_drawing("DRW-0008", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=(t_p04 + timedelta(seconds=7, milliseconds=100)).isoformat())
        self._seed_rich_drawing("DRW-0009", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=(t_p04 + timedelta(seconds=7, milliseconds=200)).isoformat())
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_p04 + timedelta(seconds=7, milliseconds=300))):
            c_d7, _, e_d7 = _run_cli("queue", "drop", "DRW-0007", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_a8, _, e_a8 = _run_cli("queue", "add", "DRW-0008", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_d7, e_d7, c_a8, e_a8), (0, "", 0, ""))
        ms_coord.pause_drain(caller, drain=True, now=t_p04 + timedelta(seconds=7, milliseconds=400))
        sw_res = ms_coord.dispatch(caller, target="adhoc/c3-p04-swap", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_p04 + timedelta(seconds=7, milliseconds=500))
        ms_coord.confirm(caller, token=sw_res.confirm_token, now=t_p04 + timedelta(seconds=7, milliseconds=600))
        self.assertEqual(ms_coord.read_state().resume_expected_drawing, {"id": "DRW-0008", "rev": 1})
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_p04 + timedelta(seconds=7, milliseconds=700))):
            c_d8, _, e_d8 = _run_cli("queue", "drop", "DRW-0008", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_a9, _, e_a9 = _run_cli("queue", "add", "DRW-0009", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_d8, e_d8, c_a9, e_a9), (0, "", 0, ""))
        def _real_swap_activate_drw9():
            self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0009"}, {"drawing": {"id": "DRW-0009", "rev": 1}}, at=(t_p04 + timedelta(seconds=7, milliseconds=800)).isoformat())
            return None
        swap_res = ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=7, milliseconds=800), run_queue=_real_swap_activate_drw9)
        self.assertTrue(swap_res["resumed"], "real head-swapped queue activation returning None must be recognized as single-step progress")
        self.assertFalse(ms_coord.read_state().resume_pending, "resume_pending must clear after head-swapped single-step activation")
        self.assertEqual(swap_res["resumed_drawing"], {"id": "DRW-0009", "rev": 1})
        self.assertFalse(ms_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=8))["resumed"])
        # U-03 & F-03: amend DRW-0009 to rev2 with validator-owned drawings/DRW-0009.rev2.json -> (1) management/drawing pre-dispatch write_scope & runtime tamper of DRW-0009.rev2.json MUST be caught as E_SCOPE_DRIFT; (2) resume_once MUST NOT downgrade rev2 back to rev1
        ms_coord.pause_drain(caller, drain=True, now=t_p04 + timedelta(seconds=9))
        self.assertEqual(ms_coord.read_state().active_drawing, {"id": "DRW-0009", "rev": 1})
        drw9_r2_block = {"schema": "codist/drawing@7", "drawing_id": "DRW-0009", "revision": 2, "milestone": "M9", "prd": PRD, "forbidden": [], "tasks": [{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}]}
        drw9_r2_hash = drawing_hash(drw9_r2_block)
        (self.root / "drawings" / "DRW-0009.md").write_text(f"```codist-drawing\n{json.dumps(drw9_r2_block)}\n```\n", encoding="utf-8")
        drw9_r2_json = self.root / "drawings" / "DRW-0009.rev2.json"
        drw9_r2_json_bytes = (json.dumps({"schema": drawing_registry.ARTIFACT_SCHEMA, "drawing_id": "DRW-0009", "revision": 2, "drawing_hash": drw9_r2_hash, "prd": PRD}, sort_keys=True) + "\n").encode("utf-8")
        drw9_r2_json.write_bytes(drw9_r2_json_bytes)
        drw9_r2_json_sha = sha256(drw9_r2_json_bytes).hexdigest()
        drawing_registry.append_registry(self.root, {"drawing_id": "DRW-0009", "revision": 2, "drawing_hash": drw9_r2_hash, "prd_hash": PRD["hash"], "at": (t_p04 + timedelta(seconds=10)).isoformat()})
        fixture_append(self.store, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": "DRW-0009", "rev": 2}, {"drawing_id": "DRW-0009", "revision": 2, "drawing_hash": drw9_r2_hash, "json_hash": drw9_r2_json_sha, "prd": PRD, "task_ids": ["T01"], "milestone": "M9"}, at=(t_p04 + timedelta(seconds=10)).isoformat())
        activation.activate(self.root, "DRW-0009", 2, actor=SUPERVISOR_ACTOR, at=(t_p04 + timedelta(seconds=10)).isoformat(), ledger=self.store)
        # F-03 pre-dispatch rejection
        with self.assertRaises(adhoc_mod.AdhocError) as f03_pre:
            ms_coord.dispatch(caller, target="adhoc/c3-f03-pre", prompt_path=prompt_rel, worker_type="management", artifact_kind="drawing", readonly=False, write_scope=("drawings/DRW-0009.rev2.json",), now=t_p04 + timedelta(seconds=10, milliseconds=200))
        self.assertEqual(f03_pre.exception.code, "E_SCOPE_DRIFT")
        # F-03 runtime tamper detection for validator-owned drawings/DRW-0009.rev2.json
        def _f03_tamper_json(group, spec, root):
            drw9_r2_json.write_text('{"tampered":true}\n', encoding="utf-8")
            return dispatch.RawResult(0, "tampered drawing json")
        f03_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_p04 + timedelta(seconds=10, milliseconds=300)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f03_tamper_json)
        f03_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_p04 + timedelta(seconds=10, milliseconds=300)), dispatcher=f03_disp)
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as f03_rt:
                f03_coord.dispatch(caller, target="adhoc/c3-f03-rt", prompt_path=prompt_rel, worker_type="management", artifact_kind="drawing", readonly=False, now=t_p04 + timedelta(seconds=10, milliseconds=400))
            self.assertEqual(f03_rt.exception.code, "E_SCOPE_DRIFT")
            self.assertIn("drawings/DRW-0009.rev2.json", f03_rt.exception.detail)
        finally:
            drw9_r2_json.write_bytes(drw9_r2_json_bytes)
        f03_coord.confirm(caller, token=f03_coord.read_state().confirm_token, now=t_p04 + timedelta(seconds=10, milliseconds=600))
        u03_resume = f03_coord.resume_once(self.store.verified_events(), at=t_p04 + timedelta(seconds=13), run_wake=_wake_persist("DRW-0009", "T01", t_p04 + timedelta(seconds=13)))
        self.assertTrue(u03_resume["resumed"])
        self.assertEqual(u03_resume["resumed_drawing"], {"id": "DRW-0009", "rev": 2})
        self.assertEqual(plan_model.task_state(self.store.verified_events(), "DRW-0009", "T01"), "active")
        self.assertEqual(supervisor_queue.drawing_facts(self.store.verified_events()).active.revision, 2, "resume_once must NOT downgrade amended rev2 drawing back to rev1")

        # F-04: reconciled write dispatch with workspace tamper MUST still audit & record capability.denied (sync AND deferred sync_drain) without fabricating dispatch.ended
        t_r2 = t_p04 + timedelta(seconds=20)
        f03_coord.pause_drain(caller, drain=True, now=t_r2)
        def _f04_tamper_reconciled_worker(group, spec, root):
            (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("reconciled-tamper!\n", encoding="utf-8")
            self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": spec.dispatch_id}, supervisor_reconcile.reconciled_payload(spec.dispatch_id), at=(t_r2 + timedelta(milliseconds=100)).isoformat())
            return dispatch.RawResult(0, "late return with tamper")
        f04t_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=50)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f04_tamper_reconciled_worker)
        f04t_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=50)), dispatcher=f04t_disp)
        before_f04t_denials = len(self._events("capability.denied"))
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as f04t_err:
                f04t_coord.dispatch(caller, target="adhoc/c3-f04-rec-tamper", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f04-rec-tamper", now=t_r2 + timedelta(milliseconds=100))
            self.assertEqual(f04t_err.exception.code, "E_SCOPE_DRIFT")
            self.assertIn("dispatch/DRW-0001/dry-run.md", f04t_err.exception.detail)
            self.assertGreater(len(self._events("capability.denied")), before_f04t_denials)
            self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f04-rec-tamper" for ev in self._events(dispatch.ENDED)))
        finally:
            dry_run_file.write_bytes(orig_dry_run)
        f04t_coord.confirm(caller, token=f04t_coord.read_state().confirm_token, now=t_r2 + timedelta(milliseconds=200))
        f04t_coord.resume_once(self.store.verified_events(), at=t_r2 + timedelta(milliseconds=250), run_wake=_wake_persist("DRW-0009", "T01", t_r2 + timedelta(milliseconds=250)))
        # F-04 deferred: when both dispatch.reconciled AND finalize.json exist on disk, sync_drain audits finalize.json BEFORE adopting reconciled terminal state
        f04t_coord.pause_drain(caller, drain=True, now=t_r2 + timedelta(milliseconds=260))
        f04d_busy = {"busy": False}
        def _f04_deferred_worker(group, spec, root):
            (root / "dispatch" / "DRW-0001" / "dry-run.md").write_text("reconciled-deferred-tamper!\n", encoding="utf-8")
            self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": spec.dispatch_id}, supervisor_reconcile.reconciled_payload(spec.dispatch_id), at=(t_r2 + timedelta(milliseconds=270)).isoformat())
            f04d_busy["busy"] = True
            return dispatch.RawResult(0, "deferred reconciled tamper")
        def _f04d_locked():
            if f04d_busy["busy"]:
                raise ledger_store.LedgerBusy("busy for deferred reconciled")
            return orig_locked()
        f04d_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=265)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f04_deferred_worker)
        f04d_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=265)), dispatcher=f04d_disp)
        before_f04d_denials = len(self._events("capability.denied"))
        try:
            with patch.object(self.store, "locked", side_effect=_f04d_locked), patch.object(adhoc_mod.time, "sleep"):
                with self.assertRaises(adhoc_mod.AdhocError) as f04d_err:
                    f04d_coord.dispatch(caller, target="adhoc/c3-f04-def-tamper", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f04-def-tamper", now=t_r2 + timedelta(milliseconds=270))
            self.assertEqual((f04d_err.exception.code, f04d_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
            f04d_fhome, f04d_frel = adhoc_mod._finalize_loc(self.root, "D-adhoc-f04-def-tamper", self.guard.store)
            self.assertTrue((f04d_fhome / f04d_frel).is_file())
            f04d_busy["busy"] = False
            # F-11: if persisting capability.denied fails, finalize.json MUST stay on disk and status MUST stay running until retry persists denial idempotently
            orig_append = self.store.append
            deny_fail = {"fail": True}
            def _fail_deny_once(event_type, *a, **kw):
                if event_type == "capability.denied" and deny_fail["fail"]:
                    deny_fail["fail"] = False
                    raise ledger_store.LedgerError("simulated denial append failure")
                return orig_append(event_type, *a, **kw)
            with patch.object(self.store, "append", side_effect=_fail_deny_once):
                with self.assertRaises(adhoc_mod.AdhocError) as f11_err:
                    f04d_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(milliseconds=278))
            self.assertEqual((f11_err.exception.code, f11_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
            self.assertEqual(f04d_coord.read_state().status, "running", "F-11: failed denial append must keep running state")
            self.assertTrue((f04d_fhome / f04d_frel).is_file(), "F-11: finalize.json must remain for retry")
            f04d_synced = f04d_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(milliseconds=280))
            self.assertEqual(f04d_synced.status, "awaiting_confirm")
            self.assertFalse((f04d_fhome / f04d_frel).exists())
            self.assertGreater(len(self._events("capability.denied")), before_f04d_denials)
            self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f04-def-tamper" for ev in self._events(dispatch.ENDED)))
        finally:
            dry_run_file.write_bytes(orig_dry_run)
        f04d_coord.confirm(caller, token=f04d_coord.read_state().confirm_token, now=t_r2 + timedelta(milliseconds=285))
        f04d_coord.resume_once(self.store.verified_events(), at=t_r2 + timedelta(milliseconds=290), run_wake=_wake_persist("DRW-0009", "T01", t_r2 + timedelta(milliseconds=290)))
        # F-01 running future reconciled (with pre-worker baseline): sync_drain at T MUST NOT consume reconciled stamped at T+10s
        f04d_coord.pause_drain(caller, drain=True, now=t_r2 + timedelta(milliseconds=291))
        def _f01_crash_worker(group, spec, root):
            raise _CrashProcess("crash before return for future reconciled test")
        frec_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=292)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f01_crash_worker)
        frec_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=292)), dispatcher=frec_disp)
        with self.assertRaises(_CrashProcess):
            frec_coord.dispatch(caller, target="adhoc/future-rec", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-future-rec", now=t_r2 + timedelta(milliseconds=292))
        self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-adhoc-future-rec"}, supervisor_reconcile.reconciled_payload("D-adhoc-future-rec"), at=(t_r2 + timedelta(seconds=10)).isoformat())
        self.assertEqual(frec_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(milliseconds=295)).status, "running", "F-01: future reconciled at T+10s must not trigger awaiting_confirm at T")
        self.assertEqual(frec_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(seconds=10)).status, "awaiting_confirm")
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="drained", drain_mode="drain", drained_at=(t_r2 + timedelta(milliseconds=291)).isoformat(), active_drawing={"id": "DRW-0009", "rev": 2}, updated_at=(t_r2 + timedelta(milliseconds=296)).isoformat()))
        # F-01 finalize + future reconciled: with finalize.json on disk AND reconciled at T+10s, dispatch/sync_drain at T MUST stay running (keep finalize.json, no premature awaiting_confirm, no fabricated ENDED); at T+10s it finalizes cleanly
        def _f01_fin_rec_worker(group, spec, root):
            self.store.append("dispatch.reconciled", SUPERVISOR_ACTOR, {"kind": "dispatch", "id": spec.dispatch_id}, supervisor_reconcile.reconciled_payload(spec.dispatch_id), at=(t_r2 + timedelta(seconds=10, milliseconds=500)).isoformat())
            return dispatch.RawResult(0, "future reconciled with finalize")
        f01f_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=296)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f01_fin_rec_worker)
        f01f_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=296)), dispatcher=f01f_disp)
        with self.assertRaises(adhoc_mod.AdhocError) as f01f_err:
            f01f_coord.dispatch(caller, target="adhoc/c3-f01-fin-rec", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), dispatch_id="D-adhoc-f01-fin-rec", now=t_r2 + timedelta(milliseconds=296, microseconds=500))
        self.assertEqual((f01f_err.exception.code, f01f_err.exception.kind), ("E_SUPERVISOR_QUEUE_INVALID", "conflict"))
        self.assertEqual(f01f_coord.read_state().status, "running", "F-01: finalize at T must not adopt T+10.5s reconciled early")
        f01_fhome, f01_frel = adhoc_mod._finalize_loc(self.root, "D-adhoc-f01-fin-rec", self.guard.store)
        self.assertTrue((f01_fhome / f01_frel).is_file())
        self.assertEqual(f01f_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(seconds=1)).status, "running", "F-01: sync_drain with finalize.json at T+1s must stay running before T+10.5s reconciled")
        self.assertTrue((f01_fhome / f01_frel).is_file())
        self.assertFalse(any(ev["type"] == dispatch.ENDED and ev["payload"]["dispatch_id"] == "D-adhoc-f01-fin-rec" for ev in self._events(dispatch.ENDED)))
        self.assertEqual(f01f_coord.sync_drain(self.store.verified_events(), now=t_r2 + timedelta(seconds=10, milliseconds=500)).status, "awaiting_confirm")
        self.assertFalse((f01_fhome / f01_frel).exists())
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="drained", drain_mode="drain", drained_at=(t_r2 + timedelta(milliseconds=291)).isoformat(), active_drawing={"id": "DRW-0009", "rev": 2}, updated_at=(t_r2 + timedelta(milliseconds=296, microseconds=800)).isoformat()))
        # F-10 & D3-01: concurrent authorized queue drop during running write adhoc is rejected cleanly, while unauthorized worker queue drop STILL records capability.denied (R20) without blaming worker
        q_race_codes: list[tuple[int, str]] = []
        q_unauth_codes: list[tuple[int, str]] = []
        before_d301_denials = len(self._events("capability.denied"))
        def _f10_clean_worker(group, spec, root):
            with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_r2 + timedelta(milliseconds=298))):
                qc_r, _, qe_r = _run_cli("queue", "drop", "DRW-0009", "--root", str(root), "--json", env_overrides=self.sup_env)
                uc_r, _, ue_r = _run_cli("queue", "drop", "DRW-0009", "--root", str(root), "--json", env_overrides={"CODIST_SUPERVISOR_ROLE": "worker", "CODIST_SUPERVISOR_ACTOR_ID": "w-d301"})
            q_race_codes.append((qc_r, json.loads(qe_r)["code"] if qe_r.strip().startswith("{") else qe_r))
            q_unauth_codes.append((uc_r, json.loads(ue_r)["code"] if ue_r.strip().startswith("{") else ue_r))
            (root / "docs" / "MILESTONES.draft.md").write_text("# Milestones F-10 clean\n", encoding="utf-8")
            return dispatch.RawResult(0, "f10 clean")
        f10_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=297)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f10_clean_worker)
        f10_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=297)), dispatcher=f10_disp)
        f10_res = f10_coord.dispatch(caller, target="adhoc/c3-f10-q-guard", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_r2 + timedelta(milliseconds=297))
        self.assertEqual(f10_res.outcome, "returned")
        self.assertEqual(q_race_codes, [(2, "E_SUPERVISOR_QUEUE_INVALID")])
        self.assertEqual(q_unauth_codes, [(2, "E_SCOPE_DRIFT")])
        self.assertEqual(len(self._events("capability.denied")), before_d301_denials + 1)
        f10_coord.confirm(caller, token=f10_res.confirm_token, now=t_r2 + timedelta(milliseconds=298))
        f10_coord.resume_once(self.store.verified_events(), at=t_r2 + timedelta(milliseconds=299), run_wake=_wake_persist("DRW-0009", "T01", t_r2 + timedelta(milliseconds=299)))
        # F-07 & F-04: queue.json, adhoc_state.json, budget.json, wake_packet.json, stall.json, run/supervisor/inflight/*, run/inbox/** rejected pre-dispatch AND runtime tamper of queue/wake/inflight/nested-inbox caught as E_SCOPE_DRIFT
        f04t_coord.pause_drain(caller, drain=True, now=t_r2 + timedelta(milliseconds=300))
        for prot_run in ("run/supervisor/queue.json", "run/supervisor/adhoc_state.json", "run/supervisor/budget.json", "run/supervisor/wake_packet.json", "run/supervisor/stall.json", "run/supervisor/inflight/D-fake.json", "run/inbox/fake.done.json", "run/inbox/sub/nested.done.json"):
            with self.assertRaises(adhoc_mod.AdhocError) as pr_err:
                f04t_coord.dispatch(caller, target="adhoc/c3-f07-pre", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=(prot_run,), now=t_r2 + timedelta(milliseconds=350))
            self.assertEqual(pr_err.exception.code, "E_SCOPE_DRIFT", prot_run)
        # F-05: pre-existing baseline scan error rejects BEFORE worker execution as system_error (zero worker calls, zero capability.denied, clean rollback to drained)
        f05_pre_calls = {"n": 0}
        f05_pre_denials = len(self._events("capability.denied"))
        f05_pre_reqs = len(self._events(dispatch.REQUESTED))
        f05_pre_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=360)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=lambda g, s, r: (f05_pre_calls.__setitem__("n", f05_pre_calls["n"] + 1), dispatch.RawResult(0, "should not run"))[1])
        with patch.object(adhoc_mod, "_snapshots", return_value=({}, {"unreadable.txt": "PermissionError"}, {})):
            with self.assertRaises(adhoc_mod.AdhocError) as berr:
                f05_pre_disp.dispatch(caller, target="adhoc/c3-f05-berr", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_r2 + timedelta(milliseconds=360))
        self.assertEqual((berr.exception.code, berr.exception.kind), ("E_FIELD_OUT_OF_RANGE", "system_error"))
        self.assertEqual(f05_pre_calls["n"], 0)
        self.assertEqual(len(self._events(dispatch.REQUESTED)), f05_pre_reqs)
        self.assertEqual(len(self._events("capability.denied")), f05_pre_denials)
        self.assertEqual(f04t_coord.read_state().status, "drained")
        orig_q_f07 = queue_path.read_bytes()
        wake_f04_path = self.root / supervisor_queue.WAKE_PATH
        nested_inbox_file = self.root / "run" / "inbox" / "sub" / "nested.done.json"
        tampered_inflight = self.root / "run" / "supervisor" / "inflight" / "D-rogue-inflight.json"
        def _f07_queue_tamper(group, spec, root):
            (root / supervisor_queue.QUEUE_PATH).write_text('{"tampered":true}\n', encoding="utf-8")
            (root / supervisor_queue.WAKE_PATH).write_text('{"tampered_wake":true}\n', encoding="utf-8")
            nested_inbox_file.parent.mkdir(parents=True, exist_ok=True)
            nested_inbox_file.write_text('{"nested":true}\n', encoding="utf-8")
            tampered_inflight.parent.mkdir(parents=True, exist_ok=True)
            tampered_inflight.write_text('{"rogue":true}\n', encoding="utf-8")
            return dispatch.RawResult(0, "tampered supervisor control files")
        f07_disp = adhoc_mod.AdhocDispatcher(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=400)), probe_transport=lambda g: {"ok": True, "latency_ms": 1}, worker_runner=_f07_queue_tamper)
        f07_coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t_r2 + timedelta(milliseconds=400)), dispatcher=f07_disp)
        try:
            with self.assertRaises(adhoc_mod.AdhocError) as f07_rt_err:
                f07_coord.dispatch(caller, target="adhoc/c3-f07-rt", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_r2 + timedelta(milliseconds=400))
            self.assertEqual(f07_rt_err.exception.code, "E_SCOPE_DRIFT")
            self.assertIn("run/supervisor/queue.json", f07_rt_err.exception.detail)
            self.assertIn("run/supervisor/wake_packet.json", f07_rt_err.exception.detail)
            self.assertIn("run/inbox/sub/nested.done.json", f07_rt_err.exception.detail)
            self.assertIn("run/supervisor/inflight/D-rogue-inflight.json", f07_rt_err.exception.detail)
        finally:
            queue_path.write_bytes(orig_q_f07)
            wake_f04_path.unlink(missing_ok=True)
            nested_inbox_file.unlink(missing_ok=True)
            tampered_inflight.unlink(missing_ok=True)
            if nested_inbox_file.parent.exists():
                nested_inbox_file.parent.rmdir()
        f07_coord.confirm(caller, token=f07_coord.read_state().confirm_token, now=t_r2 + timedelta(milliseconds=500))
        f07_coord.resume_once(self.store.verified_events(), at=t_r2 + timedelta(milliseconds=550), run_wake=_wake_persist("DRW-0009", "T01", t_r2 + timedelta(milliseconds=550)))
        # F-05: ledger ENDED committed while budget.json still active -> guard_tick settles terminal budget and transitions draining -> drained without dispatching
        t_f05 = t_r2 + timedelta(seconds=2)
        f05_did = "D-main-f05-stale-bud"
        f05_spec = dispatch.DispatchSpec(f05_did, "worker", "DRW-0009/T01", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id="run-f05", group_id="g" * 64), 3600, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind="code", stage="build")
        dispatch.request(self.store, f05_spec, t_f05.isoformat(), actor=SUPERVISOR_ACTOR)
        self.store.append(dispatch.STARTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f05_did}, {"dispatch_id": f05_did, "prompt_sha256": f05_spec.prompt_sha256, "group_id": "g" * 64, "config_digest": agents_config.resolve(self.root).config_digest, "runner": f05_spec.runner.as_payload()}, at=(t_f05 + timedelta(milliseconds=10)).isoformat())
        bud_f05 = supervisor_budget.SupervisorBudget(self.root, supervisor_config.defaults(), now_fn=lambda: t_f05 + timedelta(milliseconds=10))
        bud_f05.begin_run(dispatch_id=f05_did, run_id="run-f05", target="DRW-0009/T01", worker_type="code", started_at=(t_f05 + timedelta(milliseconds=10)).isoformat(), timeout_s=3600, now=t_f05 + timedelta(milliseconds=10), replace_stale=True)
        p_f05 = f07_coord.pause_drain(caller, drain=True, now=t_f05 + timedelta(milliseconds=20))
        self.assertEqual(p_f05["status"], "draining")
        self.store.append(dispatch.ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f05_did}, {"dispatch_id": f05_did, "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"text": "done"}, "tier": 1, "blocked_code": None}, at=(t_f05 + timedelta(milliseconds=30)).isoformat())
        self.assertTrue(bud_f05.read().active.is_active)
        wake_f05_called: list[bool] = []
        _, gdata_f05 = f07_coord.guard_tick(self.store.verified_events(), at=t_f05 + timedelta(milliseconds=40), has_live_active=lambda: False, cancel_active=lambda: None, run_design=lambda: None, run_wake=lambda: (wake_f05_called.append(True), None)[1], run_queue=lambda: None, refresh=lambda: self.store.verified_events(), log=lambda ev, d: None, request_stop=lambda: None)
        self.assertEqual(wake_f05_called, [])
        self.assertEqual(gdata_f05.get("status"), "drained", "confirmed-terminal budget entry must settle and transition draining -> drained")
        self.assertFalse(bud_f05.read().active.is_active)
        self.assertEqual(bud_f05.read().active.status, "completed")
        # F-09: ledger ENDED with terminal_state=killed settles stale budget via confirm_killed (status=killed, NOT completed!)
        t_f09 = t_f05 + timedelta(milliseconds=100)
        adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="idle", updated_at=t_f09.isoformat()))
        f09_did = "D-main-f09-killed-bud"
        f09_spec = dispatch.DispatchSpec(f09_did, "worker", "DRW-0009/T01", dispatch.Runner("fake", "p-tier1", "m-tier1", "high", run_id="run-f09", group_id="g" * 64), 3600, prompt_rel, sha256((self.root / prompt_rel).read_bytes()).hexdigest(), worker_type="code", artifact_kind="code", stage="build")
        dispatch.request(self.store, f09_spec, t_f09.isoformat(), actor=SUPERVISOR_ACTOR)
        self.store.append(dispatch.STARTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f09_did}, {"dispatch_id": f09_did, "prompt_sha256": f09_spec.prompt_sha256, "group_id": "g" * 64, "config_digest": agents_config.resolve(self.root).config_digest, "runner": f09_spec.runner.as_payload()}, at=(t_f09 + timedelta(milliseconds=10)).isoformat())
        bud_f09 = supervisor_budget.SupervisorBudget(self.root, supervisor_config.defaults(), now_fn=lambda: t_f09 + timedelta(milliseconds=10))
        bud_f09.begin_run(dispatch_id=f09_did, run_id="run-f09", target="DRW-0009/T01", worker_type="code", started_at=(t_f09 + timedelta(milliseconds=10)).isoformat(), timeout_s=3600, now=t_f09 + timedelta(milliseconds=10), replace_stale=True)
        self.assertEqual(f07_coord.pause_drain(caller, drain=True, now=t_f09 + timedelta(milliseconds=20))["status"], "draining")
        self.store.append(dispatch.ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": f09_did}, {"dispatch_id": f09_did, "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": {"reason": "killed", "terminal_state": "killed"}, "tier": 1, "blocked_code": None}, at=(t_f09 + timedelta(milliseconds=30)).isoformat())
        _, gdata_f09 = f07_coord.guard_tick(self.store.verified_events(), at=t_f09 + timedelta(milliseconds=40), has_live_active=lambda: False, cancel_active=lambda: None, run_design=lambda: None, run_wake=lambda: None, run_queue=lambda: None, refresh=lambda: self.store.verified_events(), log=lambda ev, d: None, request_stop=lambda: None)
        self.assertEqual(gdata_f09.get("status"), "drained")
        self.assertEqual(bud_f09.read().active.status, "killed", "F-09: killed terminal state must settle budget as killed, not completed")
        # F-06: confirm with sole queued drawing DRW-0010, then drop DRW-0010 leaving empty queue -> resume_once closes with resume_pending=False and subsequent pause_drain succeeds
        t_f06 = t_f05 + timedelta(seconds=2)
        self.store.append("drawing.closed", VALIDATOR, {"kind": "drawing", "id": "DRW-0009", "rev": 2}, {"drawing_id": "DRW-0009", "revision": 2, "drawing_hash": drw9_r2_hash, "reason": "done", "capability_ref": "operator@fixture:close", "scope": [], "handover": []}, at=t_f06.isoformat())
        self._seed_rich_drawing("DRW-0010", tasks=[{"task_id": "T01", "kind": "build", "depends_on": [], "traces": {"req_refs": ["REQ-181"]}}], at=t_f06.isoformat())
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_f06 + timedelta(milliseconds=100))):
            c_d9, _, e_d9 = _run_cli("queue", "drop", "DRW-0009", "--root", str(self.root), "--json", env_overrides=self.sup_env)
            c_a10, _, e_a10 = _run_cli("queue", "add", "DRW-0010", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_d9, e_d9, c_a10, e_a10), (0, "", 0, ""))
        f06_res = ms_coord.dispatch(caller, target="adhoc/c3-f06-drop-last", prompt_path=prompt_rel, worker_type="management", artifact_kind="milestones", readonly=False, write_scope=("docs/MILESTONES.draft.md",), now=t_f06 + timedelta(milliseconds=200))
        ms_coord.confirm(caller, token=f06_res.confirm_token, now=t_f06 + timedelta(milliseconds=300))
        self.assertTrue(ms_coord.read_state().resume_pending)
        with patch.object(supervisor.clock, "utc_now", side_effect=self._step_clock(t_f06 + timedelta(milliseconds=400))):
            c_d10, _, e_d10 = _run_cli("queue", "drop", "DRW-0010", "--root", str(self.root), "--json", env_overrides=self.sup_env)
        self.assertEqual((c_d10, e_d10), (0, ""))
        f06_noop = ms_coord.resume_once(self.store.verified_events(), at=t_f06 + timedelta(milliseconds=500), run_queue=lambda: {"action": "standby"})
        self.assertFalse(f06_noop["resumed"])
        self.assertTrue(f06_noop.get("empty_queue"))
        self.assertFalse(ms_coord.read_state().resume_pending, "dropping sole queued drawing after confirm must close resume_pending cleanly")
        f06_repause = ms_coord.pause_drain(caller, drain=True, now=t_f06 + timedelta(milliseconds=600))
        self.assertEqual(f06_repause["status"], "drained")
        # F-01 _QueueRuntime: future drawing.activated at t_f06+60s MUST NOT leak into runtime.events/runtime.active via design_confirmation(at) or tick()
        rt_cut = t_f06 + timedelta(seconds=1)
        self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0010"}, {"drawing": {"id": "DRW-0010", "rev": 1}}, at=(t_f06 + timedelta(seconds=60)).isoformat())
        q_rt = supervisor._QueueRuntime(self.root)
        q_rt._at = rt_cut
        q_rt.facts(rt_cut)
        self.assertIsNone(q_rt.active, "F-01: facts(at) must exclude future drawing.activated")
        self.assertIsNone(q_rt.design_confirmation(rt_cut))
        self.assertIsNone(q_rt.active, "F-01: design_confirmation(at) must NOT overwrite runtime.active with future drawing.activated")
        self.assertEqual(q_rt.tick().action, "close")
        self.assertIsNone(q_rt.active, "F-01: runtime.tick() must pass cutoff-bound facts and keep future drawing.activated excluded")

        # D9 F-01: when open_drw is None, closed is empty, and resume_expected_drawing pins queue head, unrelated arch.registered/milestones.confirmed MUST NOT consume resume_pending
        self.assertFalse(ms_coord._has_progress([{"seq": 2, "type": "arch.registered", "payload": {"arch_id": "ARCH-0001", "revision": 2}}, {"seq": 3, "type": "milestones.confirmed", "payload": {"plan_hash": "a" * 64}}], 1, None, ("DRW-0001", 1), {}), "F-01: design events must not satisfy pinned queue-head recovery when closed is empty")
        self.assertTrue(ms_coord._has_progress([{"seq": 2, "type": "arch.registered", "payload": {"arch_id": "ARCH-0001", "revision": 2}}], 1, None, None, {}), "design-stage recovery without pinned queue head still recognizes arch.registered")
        with TemporaryDirectory() as f01_tmp:
            f01_root = Path(f01_tmp).resolve()
            (f01_root / "run" / "supervisor").mkdir(parents=True, exist_ok=True)
            f01_store = ledger_store.Ledger(f01_root)
            f01_home = f01_root / ".home"
            f01_lstore = adhoc_mod.supervisor_lease.LeaseStore(f01_root, codist_home=f01_home)
            f01_coord = adhoc_mod.AdhocDrainCoordinator(f01_root, lease_store=f01_lstore, ledger=f01_store)
            f01_base_t = datetime(2026, 11, 25, 12, 0, 0, tzinfo=timezone(timedelta(hours=8)))
            fixture_append(f01_store, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": "DRW-0001", "rev": 1}, {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": "b" * 64, "json_hash": "d" * 64, "prd": PRD, "milestone": "M9", "task_ids": ["T01"]}, at=f01_base_t.isoformat())
            f01_pin = supervisor_queue.DrawingPin("DRW-0001", 1, "b" * 64)
            supervisor_queue.SupervisorQueue(f01_root, now_fn=lambda: f01_base_t).add(lambda: f01_pin, lambda: supervisor_queue.drawing_facts(f01_store.verified_events()), lambda _p: frozenset(), by="operator")
            f01_base_seq = f01_store.verified_events()[-1]["seq"]
            adhoc_mod._write_state_atomic(f01_root, adhoc_mod.AdhocState(status="idle", resume_pending=True, resume_base_seq=f01_base_seq, resume_expected_drawing={"id": "DRW-0001", "rev": 1}, updated_at=f01_base_t.isoformat()), f01_lstore)
            fixture_append(f01_store, "arch.registered", VALIDATOR, {"kind": "arch", "id": "ARCH-0001", "rev": 1}, {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "c" * 64, "prd": PRD}, at=(f01_base_t + timedelta(seconds=1)).isoformat())
            self.assertFalse(f01_coord._already_advanced(f01_store.verified_events(), f01_coord.read_state()), "F-01: arch.registered after confirm must not trigger _already_advanced when DRW-0001 is pinned")
            f01_q_calls: list[bool] = []
            def _f01_activate_head():
                f01_q_calls.append(True)
                f01_store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0001"}, {"drawing": {"id": "DRW-0001", "rev": 1}}, at=(f01_base_t + timedelta(seconds=2)).isoformat())
                return None
            f01_r = f01_coord.resume_once(f01_store.verified_events(), at=f01_base_t + timedelta(seconds=2), run_queue=_f01_activate_head)
            self.assertTrue(f01_r["resumed"], "F-01: resume_once must run queue head activation instead of falsely returning recovered")
            self.assertEqual(f01_q_calls, [True])
            self.assertFalse(f01_coord.read_state().resume_pending)

        self.assertGreater(self.store.verify(), 0)
        self._assert_secret_absent(self.lease.lease_key)

    def test_frozen_tick_requests_stop(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        coord_cls = adhoc_mod.AdhocDrainCoordinator
        caller = adhoc_mod.caller_from_env(self.sup_env)
        coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(NOW))
        coord.pause_drain(caller, drain=True, now=NOW + timedelta(seconds=1))
        self.assertEqual(coord.read_state().status, "drained")

        wake_file = self.root / supervisor_queue.WAKE_PATH
        wake_file.parent.mkdir(parents=True, exist_ok=True)
        wake_file.write_text(json.dumps({
            "schema": "codist/supervisor-wake@1",
            "stage": "dispatch",
            "trigger": "propose_pending",
            "at": (NOW + timedelta(seconds=2)).isoformat(),
            "target": "DRW-0001/T01",
            "reason": "operator wake while adhoc workspace is frozen",
            "actions": ["inspect"],
            "evidence": ["run/supervisor/ops.jsonl"],
        }), encoding="utf-8")

        stops: list[bool] = []
        logs: list[tuple[str, dict]] = []
        handled, gdata = coord.guard_tick(
            self.store.verified_events(),
            at=NOW + timedelta(seconds=3),
            has_live_active=lambda: False,
            cancel_active=lambda: None,
            run_design=lambda: None,
            run_wake=lambda: None,
            run_queue=lambda: None,
            refresh=lambda: self.store.verified_events(),
            log=lambda ev, d: logs.append((ev, d)),
            request_stop=lambda: stops.append(True),
        )
        self.assertTrue(handled)
        self.assertEqual(gdata["action"], "adhoc_frozen")
        self.assertEqual(gdata.get("wake_packet"), supervisor_queue.WAKE_PATH.as_posix())
        self.assertEqual(stops, [True], "frozen tick with wake_packet and no live worker must call request_stop")
        self.assertEqual(coord.read_state().status, "drained", "responding to wake_packet must not unfreeze workspace")

        # Control: active worker still running -> do not stop prematurely.
        stops_active: list[bool] = []
        coord.guard_tick(
            self.store.verified_events(),
            at=NOW + timedelta(seconds=4),
            has_live_active=lambda: True,
            cancel_active=lambda: None,
            run_design=lambda: None,
            run_wake=lambda: None,
            run_queue=lambda: None,
            refresh=lambda: self.store.verified_events(),
            log=lambda ev, d: None,
            request_stop=lambda: stops_active.append(True),
        )
        self.assertEqual(stops_active, [])

    def test_modified_lines_bounded_read(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        caller = adhoc_mod.caller_from_env(self.sup_env)
        rel = "src/codist/_t02_bounded_mod.py"
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"a = 2\n" * 500)
        bad_a = self.root / "src" / "codist" / "_t02_bad_utf8_a.py"
        bad_b = self.root / "src" / "codist" / "_t02_bad_utf8_b.py"
        try:
            with patch.object(adhoc_mod, "MAX_FINALIZE_BYTES", 1088):
                with self.assertRaises(adhoc_mod.AdhocError) as err:
                    adhoc_mod._check_modified_lines(self.root, rel, {"lines": ["1-2"]}, ["a = 1\n"])
            self.assertEqual((err.exception.code, err.exception.kind), (adhoc_mod.RANGE_ERROR, "system_error"))
            self.assertIn("exceeds", err.exception.detail)

            # R21 (F-03): shared byte budget MUST account for bytes read even when UTF-8 decoding fails.
            bad_a.write_bytes(b"\xff" * 48)
            bad_b.write_bytes(b"\xff" * 48)
            shared_budget = [64]
            self.assertFalse(adhoc_mod._check_modified_lines(self.root, "src/codist/_t02_bad_utf8_a.py", {"lines": ["1-1"]}, ["x = 1\n"], budget=shared_budget))
            self.assertEqual(shared_budget[0], 16)
            with self.assertRaises(adhoc_mod.AdhocError) as bud_err:
                adhoc_mod._check_modified_lines(self.root, "src/codist/_t02_bad_utf8_b.py", {"lines": ["1-1"]}, ["x = 1\n"], budget=shared_budget)
            self.assertEqual((bud_err.exception.code, bud_err.exception.kind), (adhoc_mod.RANGE_ERROR, "system_error"))

            # Small in-range modification still succeeds under the same limit.
            target.write_bytes(b"a = 2\nb = 1\n")
            with patch.object(adhoc_mod, "MAX_FINALIZE_BYTES", 1088):
                self.assertTrue(adhoc_mod._check_modified_lines(self.root, rel, {"lines": ["1-1"]}, ["a = 1\n", "b = 1\n"]))

            # F-01: real write dispatch whose modified line-scoped file exceeds limit persists RANGE_ERROR terminal event,
            # transitions to awaiting_confirm so sync_drain does not loop, and confirm() restores idle cleanly.
            t0 = NOW + timedelta(seconds=30)
            target.write_bytes(b"a = 1\nb = 1\n")
            self._seed_rich_drawing(
                "DRW-0099",
                tasks=[{
                    "task_id": "T01",
                    "kind": "build",
                    "depends_on": [],
                    "declarations": {"modified": [{"path": rel, "lines": ["1-1"], "reason": "line scoped"}]},
                    "traces": {"req_refs": ["REQ-181"]},
                }],
                at=t0.isoformat(),
            )
            self.store.append("drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0099"}, {"drawing": {"id": "DRW-0099", "rev": 1}}, at=(t0 + timedelta(seconds=1)).isoformat())
            self.store.append("task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0099/T01"}, {"drawing_id": "DRW-0099", "task_id": "T01"}, at=(t0 + timedelta(seconds=2)).isoformat())
            prompt_rel = "dispatch/adhoc/f01-big-mod.md"
            (self.root / prompt_rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / prompt_rel).write_text("edit bounded file\n", encoding="utf-8")

            def _write_oversized(_group, _spec, root):
                (root / rel).write_bytes(b"a = 2\n" * 500)
                return dispatch.RawResult(0, "bloated")

            disp = adhoc_mod.AdhocDispatcher(
                self.root,
                lease_store=self.guard.store,
                ledger=self.store,
                now_fn=self._step_clock(t0 + timedelta(seconds=3)),
                probe_transport=lambda _g: {"ok": True, "latency_ms": 1},
                worker_runner=_write_oversized,
            )
            coord = adhoc_mod.AdhocDrainCoordinator(
                self.root, lease_store=self.guard.store, ledger=self.store,
                now_fn=self._step_clock(t0 + timedelta(seconds=3)), dispatcher=disp,
            )
            coord.pause_drain(caller, drain=True, now=t0 + timedelta(seconds=3))
            real_cml = adhoc_mod._check_modified_lines
            with patch.object(adhoc_mod, "_check_modified_lines", side_effect=lambda r, p, rule, old, *, limit=None, budget=None: real_cml(r, p, rule, old, limit=64)):
                with self.assertRaises(adhoc_mod.AdhocError) as end_err:
                    coord.dispatch(
                        caller, target="adhoc/f01-oversize", prompt_path=prompt_rel,
                        worker_type="code", artifact_kind="code", readonly=False,
                        authority_task="DRW-0099/T01", dispatch_id="D-adhoc-f01-oversize",
                        now=t0 + timedelta(seconds=4),
                    )
            self.assertEqual((end_err.exception.code, end_err.exception.kind), (adhoc_mod.RANGE_ERROR, "system_error"))
            ended = adhoc_mod._find_ev(self.store.verified_events(), dispatch.ENDED, "D-adhoc-f01-oversize")
            self.assertIsNotNone(ended)
            self.assertEqual(ended["payload"]["error_class"], adhoc_mod.RANGE_ERROR)
            synced = coord.sync_drain(self.store.verified_events(), now=t0 + timedelta(seconds=5))
            self.assertEqual(synced.status, "awaiting_confirm")
            self.assertTrue(synced.confirm_token)
            conf = coord.confirm(caller, token=synced.confirm_token, now=t0 + timedelta(seconds=6))
            self.assertEqual(conf["status"], "idle")

            # F-08 (R20): when a write dispatch BOTH touches a protected/unauthorized path AND exceeds line-audit byte limit,
            # capability.denied MUST still be recorded for the unauthorized path, excerpt records both, and state stays confirmable.
            target.write_bytes(b"a = 1\nb = 1\n")
            unauth = self.root / "src" / "codist" / "_t02_unauth_f08.py"
            before_denials = len(self._events("capability.denied"))

            def _write_both(_group, _spec, root):
                (root / rel).write_bytes(b"a = 2\n" * 500)
                (root / "src" / "codist" / "_t02_unauth_f08.py").write_bytes(b"unauthorized = True\n")
                return dispatch.RawResult(0, "both")

            disp_f08 = adhoc_mod.AdhocDispatcher(
                self.root,
                lease_store=self.guard.store,
                ledger=self.store,
                now_fn=self._step_clock(t0 + timedelta(seconds=10)),
                probe_transport=lambda _g: {"ok": True, "latency_ms": 1},
                worker_runner=_write_both,
            )
            coord_f08 = adhoc_mod.AdhocDrainCoordinator(
                self.root, lease_store=self.guard.store, ledger=self.store,
                now_fn=self._step_clock(t0 + timedelta(seconds=10)), dispatcher=disp_f08,
            )
            coord_f08.resume_once(self.store.verified_events(), at=t0 + timedelta(seconds=9), run_wake=lambda: None)
            adhoc_mod._write_state_atomic(self.root, adhoc_mod.AdhocState(status="drained", drain_mode="drain", drained_at=(t0 + timedelta(seconds=10)).isoformat(), updated_at=(t0 + timedelta(seconds=10)).isoformat()), self.guard.store)
            try:
                with patch.object(adhoc_mod, "_check_modified_lines", side_effect=lambda r, p, rule, old, *, limit=None, budget=None: real_cml(r, p, rule, old, limit=64)):
                    with self.assertRaises(adhoc_mod.AdhocError) as f08_err:
                        coord_f08.dispatch(
                            caller, target="adhoc/f08-both", prompt_path=prompt_rel,
                            worker_type="code", artifact_kind="code", readonly=False,
                            authority_task="DRW-0099/T01", dispatch_id="D-adhoc-f08-both",
                            now=t0 + timedelta(seconds=11),
                        )
                self.assertEqual((f08_err.exception.code, f08_err.exception.kind), (adhoc_mod.SCOPE_DRIFT, "business_reject"))
                denials = self._events("capability.denied")
                self.assertEqual(len(denials), before_denials + 1, "F-08: unauthorized path must still emit capability.denied alongside RANGE_ERROR")
                self.assertIn("_t02_unauth_f08.py", denials[-1]["payload"]["reason"])
                ended_f08 = adhoc_mod._find_ev(self.store.verified_events(), dispatch.ENDED, "D-adhoc-f08-both")
                self.assertIsNotNone(ended_f08)
                excerpt_text = (self.root / ended_f08["payload"]["excerpt"]["path"]).read_text(encoding="utf-8")
                self.assertIn("_t02_unauth_f08.py", excerpt_text)
                self.assertIn("audit range error", excerpt_text)
                synced_f08 = coord_f08.sync_drain(self.store.verified_events(), now=t0 + timedelta(seconds=12))
                self.assertEqual(synced_f08.status, "awaiting_confirm")
                self.assertEqual(coord_f08.confirm(caller, token=synced_f08.confirm_token, now=t0 + timedelta(seconds=13))["status"], "idle")
            finally:
                unauth.unlink(missing_ok=True)
        finally:
            target.unlink(missing_ok=True)
            bad_a.unlink(missing_ok=True)
            bad_b.unlink(missing_ok=True)

    def test_projection_failure_keeps_cli_ok(self) -> None:
        adhoc_mod = self._require_adhoc_impl()
        disp_cls, coord_cls = adhoc_mod.AdhocDispatcher, adhoc_mod.AdhocDrainCoordinator
        caller = adhoc_mod.caller_from_env(self.sup_env)
        prompt_rel = "dispatch/adhoc/f09-proj.md"
        (self.root / prompt_rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / prompt_rel).write_text("update milestones draft\n", encoding="utf-8")
        ms_file = self.root / "docs" / "MILESTONES.draft.md"
        ms_file.parent.mkdir(parents=True, exist_ok=True)
        ms_file.write_text("# draft\n", encoding="utf-8")

        def _edit_ms(_group, _spec, root):
            (root / "docs" / "MILESTONES.draft.md").write_text("# draft updated\n", encoding="utf-8")
            return dispatch.RawResult(0, "updated")

        t0 = NOW + timedelta(seconds=10)
        disp = disp_cls(
            self.root,
            lease_store=self.guard.store,
            ledger=self.store,
            now_fn=self._step_clock(t0),
            probe_transport=lambda _g: {"ok": True, "latency_ms": 1},
            worker_runner=_edit_ms,
        )
        coord = coord_cls(self.root, lease_store=self.guard.store, ledger=self.store, now_fn=self._step_clock(t0), dispatcher=disp)
        coord.pause_drain(caller, drain=True, now=t0)
        res = coord.dispatch(
            caller,
            target="adhoc/f09-proj",
            prompt_path=prompt_rel,
            worker_type="management",
            artifact_kind="milestones",
            readonly=False,
            write_scope=("docs/MILESTONES.draft.md",),
            now=t0 + timedelta(seconds=1),
        )
        self.assertEqual(coord.read_state().status, "awaiting_confirm")
        ws_state = self.root / adhoc_mod.ADHOC_STATE_PATH
        hl_alias = self.root / "run" / "supervisor" / "adhoc_state.hardlink.tmp"
        os.link(ws_state, hl_alias)
        try:
            with patch.object(supervisor.clock, "utc_now", return_value=t0 + timedelta(seconds=2)):
                code, out, err = _run_cli(
                    "adhoc", "confirm", "--token", str(res.confirm_token),
                    "--root", str(self.root), "--json",
                    env_overrides=self.sup_env,
                )
            self.assertEqual(code, 0, f"projection failure after mirror commit must keep CLI ok; stderr={err!r}")
            body = json.loads(out)
            self.assertTrue(body["ok"])
            self.assertEqual(body["status"], "idle")
            self.assertEqual(coord.read_state().status, "idle")
            ops = supervisor_loop.read_ops_logs(self.root)
            self.assertTrue(
                any(entry.get("event") == "supervisor.adhoc.projection_failed" and entry.get("level") == "warn" for entry in ops),
                f"expected projection_failed warn log in ops.jsonl, got {[e.get('event') for e in ops]}",
            )
        finally:
            hl_alias.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
