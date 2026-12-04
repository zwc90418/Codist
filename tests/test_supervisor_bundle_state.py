"""Offline tests for DRW-0059/T04 host admission credentials, material keys, and shared round claim."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import (
    agents_config,
    channel_adapter,
    code_bundle,
    dispatch as dispatch_api,
    next as next_route,
    review,
    review_channel,
    supervisor_bundle,
    supervisor_bundle_state as bundle_state,
    supervisor_loop,
    supervisor_queue,
    supervisor_wake,
    worker,
)
from codist.canonical import sha256_hex
from tests import test_supervisor_bundle as bundle_tests
from tests import test_worker_entry as worker_fixtures
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_worker_contract import REUSE_CONFIG

TASK = bundle_tests.TASK  # DRW-0001/T01
BOUND_AT = bundle_tests.BOUND_AT
BOUND_DT = bundle_tests.BOUND_DT
GATE = bundle_tests.GATE
FAIL_GATE = bundle_tests.FAIL_GATE


def _write_json(path: Path, payload: object) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _append_dispatch_requested(
    fx: worker_fixtures.WorkerEntry,
    *,
    dispatch_id: str,
    run_id: str,
    target: str = TASK,
    worker_type: str = "code",
    kind: str = "worker",
) -> dict:
    prompt_rel = f"run/workers/{run_id}/prompt.txt"
    prompt_bytes = f"Dispatch ID: {dispatch_id}\n".encode("utf-8")
    fx.put(prompt_rel, prompt_bytes.decode("utf-8"))
    runner = dispatch_api.Runner("fake", "offline", "fake-1", "high", run_id=run_id, group_id="g" * 64)
    spec = dispatch_api.DispatchSpec(
        dispatch_id, kind, target, runner, 60, prompt_rel, sha256_hex(prompt_bytes),
        worker_type=worker_type, artifact_kind="code", stage="build",
    )
    return dispatch_api.request(
        fx.ledger, spec, BOUND_AT,
        actor={"role": "supervisor", "id": "codist.supervisor"},
        fields={"config_digest": "c" * 64},
    )


def _append_dispatch_started(fx: worker_fixtures.WorkerEntry, *, dispatch_id: str, run_id: str) -> dict:
    runner = dispatch_api.Runner("fake", "offline", "fake-1", "high", run_id=run_id, group_id="g" * 64)
    return fx.ledger.append(
        "dispatch.started", {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "dispatch", "id": dispatch_id},
        {"dispatch_id": dispatch_id, "prompt_sha256": "a" * 64, "group_id": "g" * 64, "config_digest": "c" * 64, "runner": runner.as_payload()},
        at=BOUND_AT,
    )


def _append_dispatch_ended(fx: worker_fixtures.WorkerEntry, *, dispatch_id: str) -> dict:
    return fx.ledger.append(
        "dispatch.ended", {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "dispatch", "id": dispatch_id},
        {"dispatch_id": dispatch_id, "outcome": "returned", "exit_code": 0, "error_class": None, "tier": None, "blocked_code": None, "excerpt": {"terminal_state": "ready_to_accept"}},
        at=BOUND_AT,
    )


def _append_dispatch_reconciled(fx: worker_fixtures.WorkerEntry, *, dispatch_id: str) -> dict:
    return fx.ledger.append(
        "dispatch.reconciled", {"role": "supervisor", "id": "codist.supervisor"},
        {"kind": "dispatch", "id": dispatch_id},
        {"dispatch_id": dispatch_id, "reason": "supervisor_interrupted"},
        at=BOUND_AT,
    )


def _activate_dispatch(fx: worker_fixtures.WorkerEntry, *, dispatch_id: str, run_id: str, target: str = TASK) -> None:
    _append_dispatch_requested(fx, dispatch_id=dispatch_id, run_id=run_id, target=target)
    _append_dispatch_started(fx, dispatch_id=dispatch_id, run_id=run_id)


def _write_verified_report(root: Path, published: supervisor_bundle.PublishedBundle, dispatch_id: str, rd: int = 1) -> tuple[str, str]:
    rel = f"reviews/{dispatch_id}.json" if rd == 1 else f"reviews/{dispatch_id}-r{rd}.json"
    doc = {
        "input": {
            "artifact": {
                "kind": "code",
                "id": published.bundle.task,
                "path": published.binding.path,
                "sha256": published.binding.sha256,
                "bytes_len": published.binding.bytes_len,
            },
            "materials": published.bundle.materials(),
        }
    }
    raw = _write_json(root / rel, doc)
    return rel, sha256_hex(raw)


class BundleState(unittest.TestCase):
    def test_host_key_read_holds_state_lock(self) -> None:
        st = bundle_state.HostBundleState(Path(self.enterContext(TemporaryDirectory())),
                                           base=Path(self.enterContext(TemporaryDirectory())))
        original_read = bundle_state.read_pinned_file
        lock_held = []

        def read(*args, **kwargs):
            if args[4] == "host.key":
                acquired = bundle_state._STATE_LOCK.acquire(blocking=False)
                lock_held.append(not acquired)
                if acquired:
                    bundle_state._STATE_LOCK.release()
            return original_read(*args, **kwargs)

        with patch.object(bundle_state, "read_pinned_file", side_effect=read):
            with st.lock_key_for_child():
                self.assertEqual(len(st.host_key()), 32)
        self.assertEqual(lock_held, [True])

    def setUp(self) -> None:
        super().setUp()
        self.state_tmp = Path(self.enterContext(TemporaryDirectory(prefix="codist-t04-state-"))).resolve()
        self.enterContext(patch.object(bundle_state, "_HOST_STATE_BASE", self.state_tmp))
        self.enterContext(patch.object(supervisor_bundle, "_HOST_STATE_BASE", self.state_tmp))
        self.addCleanup(self._reset_inproc_state)

    def _reset_inproc_state(self) -> None:
        with bundle_state._STATE_LOCK:
            bundle_state._KNOWN_KEY_FPS.clear()
            bundle_state._ADMITTED_KEYS.clear()

    def _setup_repo(self, *, gate: dict | None = None, valid_arch: bool = True) -> worker_fixtures.WorkerEntry:
        fx = worker_fixtures.WorkerEntry()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        if valid_arch:
            bundle_tests._configure_valid_arch_fixture(fx)
        write_doc = fx.document

        def document(relative, fence, block):
            if fence == "codist-drawing":
                first, second, *_ = block["tasks"]
                first["steps"] = [{"run": gate or GATE}]
                second.update(traces=first["traces"], declarations=first["declarations"])
            return write_doc(relative, fence, block)

        with patch.object(fx, "document", side_effect=document):
            fx.code_fixture(task_paths=("src/untouched_declared.py",))
        confirm_discipline(fx.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(REUSE_CONFIG / name, fx.root / name)
        configure_readonly(fx.root)
        return fx

    def _make_admitted(self, root: Path, *, did: str, rid: str, rd: int = 1, at: str = BOUND_AT, st: bundle_state.HostBundleState | None = None):
        req_path = root / "dispatch" / TASK / f"review-request-{rd}.json"
        if not req_path.is_file():
            _write_json(req_path, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": rd})
        return supervisor_bundle.admit_review_request(
            root, req_path, task=TASK, dispatch_id=did, run_id=rid,
            max_rounds=3, at=at, check_disk_round=False, state=st,
        )

    def test_known_dispatch_wrong_run_never_falls_back(self) -> None:
        """C-12: three-state managed classification never falls back on wrong run/task, missing/corrupt ledger."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        supervisor_bundle.ensure_host_review_hook()
        fx = self._setup_repo()
        root = fx.root
        did, rid = "D-c12-managed", "run-c12-managed"
        _append_dispatch_requested(fx, dispatch_id=did, run_id=rid)
        st = bundle_state.HostBundleState(root, base=self.state_tmp)

        self.assertEqual(st.classify_managed_dispatch(TASK, did, rid), bundle_state.ManagedState.MANAGED)
        self.assertEqual(st.classify_managed_dispatch(TASK, did, "run-c12-wrong"), bundle_state.ManagedState.CONFLICT)
        self.assertEqual(st.classify_managed_dispatch("DRW-0001/T02", did, rid), bundle_state.ManagedState.CONFLICT)
        self.assertEqual(st.classify_managed_dispatch(TASK, "D-c12-wrong", rid), bundle_state.ManagedState.CONFLICT)
        self.assertEqual(st.classify_managed_dispatch(TASK, "D-c12-unmanaged", "run-c12-unmanaged"), bundle_state.ManagedState.UNMANAGED)

        runner_calls: list[list[str]] = []
        def spy_runner(argv, cwd):
            runner_calls.append(list(argv))
            return 0, "", ""

        # Wrong run on known managed dispatch -> rejected, 0 review runner calls.
        req_wrong_run = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_wrong_run, {"task": TASK, "dispatch_id": did, "run_id": "run-c12-wrong", "round": 1})
        host_wrong_run = review_channel.HostReview(
            root, task=TASK, dispatch_id=did, run_id="run-c12-wrong",
            now=lambda: BOUND_DT, runner=spy_runner, auto_start=False,
        )
        rcpt = host_wrong_run.process_request(req_wrong_run)
        self.assertFalse(rcpt["ok"])
        self.assertEqual(rcpt["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])

        # Wrong task on known managed dispatch -> rejected, 0 review runner calls.
        req_wrong_task = root / "dispatch" / "DRW-0001" / "T02" / "review-request-1.json"
        _write_json(req_wrong_task, {"task": "DRW-0001/T02", "dispatch_id": did, "run_id": rid, "round": 1})
        host_wrong_task = review_channel.HostReview(
            root, task="DRW-0001/T02", dispatch_id=did, run_id=rid,
            now=lambda: BOUND_DT, runner=spy_runner, auto_start=False,
        )
        rcpt_t = host_wrong_task.process_request(req_wrong_task)
        self.assertFalse(rcpt_t["ok"])
        self.assertEqual(rcpt_t["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])

        # Tampered/unverifiable ledger -> CONFLICT, 0 review runner calls.
        cur_seg = root / "ledger" / "current.jsonl"
        orig_ledger = cur_seg.read_bytes()
        cur_seg.write_bytes(orig_ledger + b"{corrupt-json\n")
        try:
            self.assertEqual(st.classify_managed_dispatch(TASK, "D-c12-unmanaged", "run-c12-unmanaged"), bundle_state.ManagedState.CONFLICT)
            req_corrupt = root / "dispatch" / TASK / "review-request-2.json"
            _write_json(req_corrupt, {"task": TASK, "dispatch_id": "D-c12-unmanaged", "run_id": "run-c12-unmanaged", "round": 2})
            host_corrupt = review_channel.HostReview(
                root, task=TASK, dispatch_id="D-c12-unmanaged", run_id="run-c12-unmanaged",
                now=lambda: BOUND_DT, runner=spy_runner, auto_start=False,
            )
            rcpt_c = host_corrupt.process_request(req_corrupt)
            self.assertFalse(rcpt_c["ok"])
            self.assertEqual(runner_calls, [])
        finally:
            cur_seg.write_bytes(orig_ledger)

        # Missing ledger directory -> CONFLICT (missing evidence), never falls back to orig_run.
        with TemporaryDirectory(prefix="codist-no-ledger-") as no_ld_tmp:
            no_ld_root = Path(no_ld_tmp).resolve()
            confirm_discipline(no_ld_root)
            for name in ("reviewers.json", "review-reuse.json"):
                shutil.copyfile(REUSE_CONFIG / name, no_ld_root / name)
            configure_readonly(no_ld_root)
            st_no_ld = bundle_state.HostBundleState(no_ld_root, base=self.state_tmp)
            self.assertEqual(st_no_ld.classify_managed_dispatch(TASK, "D-nold", "run-nold"), bundle_state.ManagedState.CONFLICT)
            req_nold = no_ld_root / "dispatch" / TASK / "review-request-1.json"
            _write_json(req_nold, {"task": TASK, "dispatch_id": "D-nold", "run_id": "run-nold", "round": 1})
            host_nold = review_channel.HostReview(
                no_ld_root, task=TASK, dispatch_id="D-nold", run_id="run-nold",
                now=lambda: BOUND_DT, runner=spy_runner, auto_start=False,
            )
            rcpt_nold = host_nold.process_request(req_nold)
            self.assertFalse(rcpt_nold["ok"])
            self.assertEqual(rcpt_nold["code"], "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(runner_calls, [])
            # F01: missing ledger even WITH host marker still classifies as CONFLICT (0 calls).
            st_no_ld.register_managed_dispatch(TASK, "D-nold", "run-nold")
            self.assertEqual(st_no_ld.classify_managed_dispatch(TASK, "D-nold", "run-nold"), bundle_state.ManagedState.CONFLICT)

        # F01: truncated ledger against HEAD.json -> CONFLICT, 0 calls.
        orig_ledger2 = cur_seg.read_bytes()
        lines = orig_ledger2.splitlines(keepends=True)
        cur_seg.write_bytes(b"".join(lines[:-1]))
        try:
            self.assertEqual(st.classify_managed_dispatch(TASK, "D-c12-unmanaged", "run-c12-unmanaged"), bundle_state.ManagedState.CONFLICT)
        finally:
            cur_seg.write_bytes(orig_ledger2)

        # F02: unstarted (requested without started), missing dispatch, ended, reconciled, superseded, missing ledger, and ended-during-build all fail closed with 0 review calls.
        fx.put("src/thing.py", "VALUE = 12\n")
        bl12 = supervisor_bundle.capture_baseline(root, task=TASK)
        fx.put("src/thing.py", "VALUE = 13\n")
        decl12 = supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
        # Missing dispatch in valid ledger -> E_FIELD_OUT_OF_RANGE, 0 calls (both handle_request and production bridge _wrapped_run).
        p_missing = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-c12-missing", run_id="run-c12-missing", baseline=bl12, declared=decl12, gates=(GATE,), state=st)
        req_missing = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_missing, {"task": TASK, "dispatch_id": "D-c12-missing", "run_id": "run-c12-missing", "round": 1})
        with self.assertRaises(code_bundle.BundleError) as miss_d_err:
            p_missing.handle_request(req_missing, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(miss_d_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])
        # Also via production bridge (_wrapped_run) with registered producer but NO dispatch.requested/started in ledger -> E_FIELD_OUT_OF_RANGE, 0 calls!
        miss_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": "D-c12-bridge-miss", "run_id": "run-c12-bridge-miss", "gates": (GATE,)})()
        def _miss_bridge_exec(_run, _now, *, started=None, control=None):
            req_bm = root / "dispatch" / TASK / "review-request-1.json"
            _write_json(req_bm, {"task": TASK, "dispatch_id": "D-c12-bridge-miss", "run_id": "run-c12-bridge-miss", "round": 1})
            host_bm = review_channel.HostReview(root, task=TASK, dispatch_id="D-c12-bridge-miss", run_id="run-c12-bridge-miss", now=lambda: BOUND_DT, runner=spy_runner, auto_start=False)
            rcpt_bm = host_bm.process_request(req_bm)
            self.assertFalse(rcpt_bm["ok"], rcpt_bm)
            self.assertEqual(rcpt_bm["code"], "E_FIELD_OUT_OF_RANGE", rcpt_bm)
        supervisor_bundle.wrap_execute(root, miss_run, _miss_bridge_exec, store=fx.ledger, state=st)(miss_run, lambda: BOUND_DT)
        self.assertEqual(runner_calls, [])
        # Missing ledger directory in handle_request -> E_FIELD_OUT_OF_RANGE, 0 calls.
        with TemporaryDirectory(prefix="codist-f02-nold-") as nold_tmp:
            nr = Path(nold_tmp).resolve()
            (nr / "src").mkdir()
            (nr / "src" / "a.py").write_bytes(b"A = 1\n")
            bl_nr = supervisor_bundle.capture_baseline(nr, task=TASK)
            (nr / "src" / "a.py").write_bytes(b"A = 2\n")
            req_nr = nr / "dispatch" / TASK / "review-request-1.json"
            _write_json(req_nr, {"task": TASK, "dispatch_id": "D-f02-nold", "run_id": "run-f02-nold", "round": 1})
            p_nr = supervisor_bundle.BundleProducer(nr, task=TASK, dispatch_id="D-f02-nold", run_id="run-f02-nold", baseline=bl_nr, declared=("src/a.py",), state=bundle_state.HostBundleState(nr, base=self.state_tmp))
            with self.assertRaises(code_bundle.BundleError) as nold_hr_err:
                p_nr.handle_request(req_nr, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
            self.assertEqual(nold_hr_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(runner_calls, [])
        p_unstarted = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=bl12, declared=decl12, gates=(GATE,), state=st)
        req_unstarted = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_unstarted, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        with self.assertRaises(code_bundle.BundleError) as unstarted_err:
            p_unstarted.handle_request(req_unstarted, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(unstarted_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])
        _append_dispatch_started(fx, dispatch_id=did, run_id=rid)
        _append_dispatch_ended(fx, dispatch_id=did)
        with self.assertRaises(code_bundle.BundleError) as ended_err:
            p_unstarted.handle_request(req_unstarted, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(ended_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])
        # Reconciled dispatch -> E_FIELD_OUT_OF_RANGE, 0 calls.
        _activate_dispatch(fx, dispatch_id="D-c12-rec", run_id="run-c12-rec")
        _append_dispatch_reconciled(fx, dispatch_id="D-c12-rec")
        p_rec = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-c12-rec", run_id="run-c12-rec", baseline=bl12, declared=decl12, gates=(GATE,), state=st)
        _write_json(req_unstarted, {"task": TASK, "dispatch_id": "D-c12-rec", "run_id": "run-c12-rec", "round": 1})
        with self.assertRaises(code_bundle.BundleError) as rec_err:
            p_rec.handle_request(req_unstarted, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(rec_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])
        # Dispatch ended DURING bundle build (between initial check and claim) -> E_FIELD_OUT_OF_RANGE, 0 calls, no rd-* created!
        _activate_dispatch(fx, dispatch_id="D-c12-midend", run_id="run-c12-midend")
        p_mid = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-c12-midend", run_id="run-c12-midend", baseline=bl12, declared=decl12, gates=(GATE,), state=st)
        _write_json(req_unstarted, {"task": TASK, "dispatch_id": "D-c12-midend", "run_id": "run-c12-midend", "round": 1})
        orig_facts = supervisor_bundle._collect_default_facts
        ended_once = False
        def _end_during_build(*args, **kwargs):
            nonlocal ended_once
            res_f = orig_facts(*args, **kwargs)
            if not ended_once:
                ended_once = True
                _append_dispatch_ended(fx, dispatch_id="D-c12-midend")
            return res_f
        with patch.object(supervisor_bundle, "_collect_default_facts", side_effect=_end_during_build):
            with self.assertRaises(code_bundle.BundleError) as mid_err:
                p_mid.handle_request(req_unstarted, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(mid_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])
        self.assertIsNone(st.load_round_claim(TASK, "D-c12-midend", "run-c12-midend", 1))
        # Superseded attempt (not current resident attempt) -> E_FIELD_OUT_OF_RANGE, 0 calls.
        _activate_dispatch(fx, dispatch_id="D-c12-old", run_id="run-c12-old")
        _activate_dispatch(fx, dispatch_id="D-c12-new", run_id="run-c12-new")
        p_old = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-c12-old", run_id="run-c12-old", baseline=bl12, declared=decl12, gates=(GATE,), state=st)
        _write_json(req_unstarted, {"task": TASK, "dispatch_id": "D-c12-old", "run_id": "run-c12-old", "round": 1})
        with self.assertRaises(code_bundle.BundleError) as sup_err:
            p_old.handle_request(req_unstarted, at=BOUND_AT, invoke_review=lambda *_: runner_calls.append(["bad"]))
        self.assertEqual(sup_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(runner_calls, [])

    def test_cold_managed_bridge_without_producer_calls_no_review(self) -> None:
        """C-13: cold managed bridge without active producer/baseline fails closed E_FIELD_MISSING, 0 calls, no admission."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        fx = self._setup_repo()
        root = fx.root
        did, rid = "D-c13-cold", "run-c13-cold"
        _append_dispatch_requested(fx, dispatch_id=did, run_id=rid)
        fx.put("src/thing.py", "VALUE = 42\n")

        # Simulate cold supervisor start: WakeService installs hook, but no start_dispatch/producer exists.
        cfg = agents_config.resolve(root).supervisor
        loop = supervisor_loop.SupervisorLoop(root, cfg, now_fn=lambda: BOUND_DT, install_signals=False)
        self.enterContext(loop.lock)
        with supervisor_wake.WakeService(
            root, loop, fx.ledger,
            start=lambda *a, **kw: None, prepare=worker.prepare,
            collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts,
        ):
            pass

        runner_calls: list[list[str]] = []
        req1 = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        cold_host = review_channel.HostReview(
            root, task=TASK, dispatch_id=did, run_id=rid,
            now=lambda: BOUND_DT,
            runner=lambda argv, cwd: (runner_calls.append(list(argv)), (0, "", ""))[1],
            auto_start=False,
        )
        rcpt = cold_host.process_request(req1)
        self.assertFalse(rcpt["ok"])
        self.assertEqual(rcpt["code"], "E_FIELD_MISSING", rcpt)
        self.assertEqual(runner_calls, [])
        st = bundle_state.HostBundleState(root, base=self.state_tmp)
        st_dir = st.state_dir(create=False)
        self.assertEqual(list(st_dir.glob("adm-*.json")) if st_dir.is_dir() else [], [])
        self.assertEqual(list(st_dir.glob("rd-*.json")) if st_dir.is_dir() else [], [])
        self.assertFalse((root / code_bundle.task_path(TASK)).exists())

    def test_missing_or_rolled_back_first_binding_fails_closed(self) -> None:
        """C-14: missing/rolled-back first binding fails closed E_REVIEW_RECORD_STALE; worker cannot read key or forge facts."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        fx = self._setup_repo(gate=FAIL_GATE, valid_arch=True)
        root = fx.root
        fx.put("src/thing.py", "VALUE = 0\n")
        baseline = supervisor_bundle.capture_baseline(root, task=TASK)
        declared = supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
        fx.put("src/thing.py", "VALUE = 1\n")

        # 1) Worker-supplied code_facts in request JSON + forged run/workers gate-results.json NEVER become host facts.
        did, rid = "D-c14-1", "run-c14-1"
        _activate_dispatch(fx, dispatch_id=did, run_id=rid)
        forged_dir = root / "run" / "workers" / rid
        forged_dir.mkdir(parents=True, exist_ok=True)
        (forged_dir / "gate.out").write_bytes(b"forged ok\n")
        _write_json(forged_dir / "gate-results.json", [{"cmd": FAIL_GATE["cmd"], "exit_code": 0, "output": "gate.out"}])
        req1 = root / "dispatch" / TASK / "review-request-1.json"
        req1_sha = sha256_hex(_write_json(req1, {
            "task": TASK, "dispatch_id": did, "run_id": rid, "round": 1,
            "code_facts": {"arch_check": {"exit": 0}, "tests": {"exit": 0}},
        }))
        st = bundle_state.HostBundleState(root, base=self.state_tmp)
        # F05: production entrypoints reject caller-supplied facts_provider!
        with self.assertRaises(TypeError):
            supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline, declared=declared, facts_provider=lambda *_: {"tests": {"exit": 0}}, state=st)  # type: ignore[call-arg]
        with self.assertRaises(TypeError):
            supervisor_bundle.BundleProducer.recover(root, task=TASK, dispatch_id=did, run_id=rid, state=st, facts_provider=lambda *_: {"tests": {"exit": 0}})  # type: ignore[call-arg]
        with self.assertRaises(TypeError):
            supervisor_bundle.wrap_execute(root, object(), lambda *a, **k: None, store=fx.ledger, facts_provider=lambda *_: {"tests": {"exit": 0}})  # type: ignore[call-arg]
        producer = supervisor_bundle.BundleProducer(
            root, task=TASK, dispatch_id=did, run_id=rid,
            baseline=baseline, declared=declared, gates=(FAIL_GATE,), state=st,
        )
        # Production produce() strictly rejects caller-supplied code_facts, bare strings, forged/mutated AdmittedRequest (F05), and foreign HostBundleState.root.
        with self.assertRaises(TypeError):
            producer.produce(at=BOUND_AT, code_facts={"tests": {"exit": 0}}, request_sha256=req1_sha)  # type: ignore[call-arg]
        with self.assertRaises(code_bundle.BundleError) as bare_err:
            producer.produce("not-an-admitted-request")  # type: ignore[arg-type]
        self.assertEqual(bare_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        forged_adm = supervisor_bundle.AdmittedRequest(req1, TASK, did, rid, 1, "code", req1_sha, BOUND_AT)
        with self.assertRaises(code_bundle.BundleError) as forged_err:
            producer.produce(forged_adm)
        self.assertEqual(forged_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        valid_adm = self._make_admitted(root, did=did, rid=rid, st=st)
        for bad_adm in (
            valid_adm._replace(request_sha256="f" * 64),
            valid_adm._replace(at=(BOUND_DT + timedelta(hours=1)).isoformat()),
            valid_adm._replace(host_token="0" * 64),
        ):
            with self.assertRaises(code_bundle.BundleError) as mut_err:
                producer.produce(bad_adm)
            self.assertEqual(mut_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        foreign_st = bundle_state.HostBundleState(self.state_tmp, base=self.state_tmp)
        p_foreign = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline, declared=declared, gates=(FAIL_GATE,), state=foreign_st)
        with self.assertRaises(code_bundle.BundleError) as foreign_err:
            p_foreign.produce(valid_adm)
        self.assertEqual(foreign_err.exception.code, "E_FIELD_OUT_OF_RANGE")

        review_calls: list[int] = []
        def _c14_review(pub, _adm):
            review_calls.append(1)
            rep_rel, _ = _write_verified_report(root, pub, did, rd=1)
            return 0, json.dumps({"report": rep_rel, "sha256": pub.binding.sha256}), ""
        pub1, _ = producer.handle_request(req1, at=BOUND_AT, invoke_review=_c14_review)
        self.assertEqual(len(review_calls), 1)
        self.assertEqual(pub1.bundle.code_facts["tests"], {"exit": 1}, "forged worker facts must never become host facts")
        orig_bundle_bytes = (root / code_bundle.task_path(TASK)).read_bytes()
        orig_bundle_sha = sha256_hex(orig_bundle_bytes)
        st_dir = st.state_dir(create=False)
        adm_path = st_dir / bundle_state.state_name("adm", TASK, did, rid, req1_sha)
        self.assertTrue(adm_path.is_file())
        self.assertIsNotNone(st.load_round_completion(TASK, did, rid, 1))

        # 2) Worker/gate child process under lock_key_for_child cannot read host.key, rename st_dir, or replace/unlink adm-*.json.
        with st.lock_key_for_child(allow_create=False, protected_files=(adm_path.name,)):
            child_env = bundle_state.sanitized_child_env({**os.environ, "CODIST_BUNDLE_STATE_DIR": str(self.state_tmp), "CODIST_HOST_KEY": "secret"})
            probe = (
                "import os, sys; from pathlib import Path\n"
                "st_dir, key_p, adm_p = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])\n"
                "assert 'CODIST_BUNDLE_STATE_DIR' not in os.environ and 'CODIST_HOST_KEY' not in os.environ\n"
                "if os.name == 'nt':\n"
                "    for fn in (lambda: key_p.read_bytes(), lambda: adm_p.write_bytes(b'{}'), lambda: adm_p.unlink(), lambda: os.rename(st_dir, st_dir.with_name(st_dir.name + '.moved'))):\n"
                "        try: fn()\n"
                "        except PermissionError: pass\n"
                "        else: raise SystemExit(10)\n"
                "    print('ISOLATED_OK')\n"
                "else:\n"
                "    print('POSIX_ISOLATION_UNPROVEN')\n"
            )
            res = subprocess.run([sys.executable, "-X", "utf8", "-c", probe, str(st_dir), str(st_dir / "host.key"), str(adm_path)], capture_output=True, text=True, env=child_env, check=False)
            self.assertEqual(res.returncode, 0, f"child isolation failed: out={res.stdout} err={res.stderr}")
            if os.name == "nt":
                self.assertIn("ISOLATED_OK", res.stdout)
            else:
                self.assertIn("POSIX_ISOLATION_UNPROVEN", res.stdout)
                self.assertNotIn("ISOLATED_OK", res.stdout)

        # 3) Delete first-binding admission record -> replay fails closed E_REVIEW_RECORD_STALE (never treated as first time).
        adm_backup = adm_path.read_bytes()
        adm_path.unlink()
        self.assertFalse(adm_path.exists())
        adm_obj = self._make_admitted(root, did=did, rid=rid, st=st)
        with self.assertRaises(code_bundle.BundleError) as missing_adm_err:
            producer.produce(adm_obj)
        self.assertEqual(missing_adm_err.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertFalse(adm_path.exists(), "missing first-binding must NOT be recreated")
        self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bundle_bytes)
        self.assertEqual(sha256_hex((root / code_bundle.task_path(TASK)).read_bytes()), orig_bundle_sha)
        self.assertEqual(len(review_calls), 1)
        adm_path.write_bytes(adm_backup)

        # 3b) F04: (i) orphan rdc-* without rd-* via BOTH public handle_request and produce -> STALE (never ordinary duplicate E_FIELD_OUT_OF_RANGE), 0 calls.
        rd_path = st_dir / bundle_state.state_name("rd", TASK, did, rid, "1")
        rdc_path = st_dir / bundle_state.state_name("rdc", TASK, did, rid, "1")
        rd_backup, rdc_backup = rd_path.read_bytes(), rdc_path.read_bytes()
        rd_path.unlink()
        try:
            fresh_p = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline, declared=declared, gates=(FAIL_GATE,), state=st)
            for inst in (producer, fresh_p):
                with self.assertRaises(code_bundle.BundleError) as hr_orphan_err:
                    inst.handle_request(req1, at=BOUND_AT, invoke_review=_c14_review)
                self.assertEqual(hr_orphan_err.exception.code, "E_REVIEW_RECORD_STALE")
            with self.assertRaises(code_bundle.BundleError) as prod_orphan_err:
                fresh_p.produce(adm_obj)
            self.assertEqual(prod_orphan_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual(len(review_calls), 1)
            # (ii) F04: adm + real report remain while rd, rdc, and workspace receipt are ALL deleted -> STALE, 0 new calls!
            rdc_path.unlink()
            (root / "dispatch" / TASK / "review-result-1.json").unlink(missing_ok=True)
            with self.assertRaises(code_bundle.BundleError) as rep_only_hr:
                fresh_p.handle_request(req1, at=BOUND_AT, invoke_review=_c14_review)
            self.assertEqual(rep_only_hr.exception.code, "E_REVIEW_RECORD_STALE")
            with self.assertRaises(code_bundle.BundleError) as rep_only_prod:
                fresh_p.produce(adm_obj)
            self.assertEqual(rep_only_prod.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual(len(review_calls), 1)
        finally:
            rd_path.write_bytes(rd_backup)
            rdc_path.write_bytes(rdc_backup)

        # 3c) F13: interrupted wrap_execute registration (partial md-* without mreg-*) allows consistent wrap_execute retry, rejects committed/conflicting, and recover() requires mreg-*.
        reg_did, reg_rid = "D-c14-reg", "run-c14-reg"
        self.assertTrue(st._write_signed(bundle_state.state_name("md", reg_did), {"schema": bundle_state.MANAGED_SCHEMA, "task": TASK, "dispatch_id": reg_did, "run_id": reg_rid}, exclusive=True, allow_create_key=True))
        self.assertIsNone(supervisor_bundle.BundleProducer.recover(root, task=TASK, dispatch_id=reg_did, run_id=reg_rid, state=st))
        reg_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": reg_did, "run_id": reg_rid, "gates": ()})()
        supervisor_bundle.wrap_execute(root, reg_run, lambda *a, **k: None, store=fx.ledger, state=st)
        mreg_path = st_dir / bundle_state.state_name("mreg", TASK, reg_did, reg_rid)
        self.assertTrue(mreg_path.is_file(), "wrap_execute retry must commit mreg-*")
        self.assertIsNotNone(supervisor_bundle.BundleProducer.recover(root, task=TASK, dispatch_id=reg_did, run_id=reg_rid, state=st))
        with self.assertRaises(code_bundle.BundleError) as dup_wrap_err:
            supervisor_bundle.wrap_execute(root, reg_run, lambda *a, **k: None, store=fx.ledger, state=st)
        self.assertEqual(dup_wrap_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        bad_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": reg_did, "run_id": "run-c14-other", "gates": ()})()
        with self.assertRaises(code_bundle.BundleError) as conf_wrap_err:
            supervisor_bundle.wrap_execute(root, bad_run, lambda *a, **k: None, store=fx.ledger, state=st)
        self.assertEqual(conf_wrap_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        mreg_path.unlink()
        self.assertIsNone(supervisor_bundle.BundleProducer.recover(root, task=TASK, dispatch_id=reg_did, run_id=reg_rid, state=st), "recover must require mreg-*")

        # 4) Roll back / delete entire host state directory + clear in-process caches (cold restart) -> fails closed E_REVIEW_RECORD_STALE.
        shutil.rmtree(st_dir)
        self.assertFalse(st_dir.exists())
        self._reset_inproc_state()
        cold_producer = supervisor_bundle.BundleProducer(
            root, task=TASK, dispatch_id=did, run_id=rid,
            baseline=baseline, declared=declared, gates=(FAIL_GATE,), state=bundle_state.HostBundleState(root, base=self.state_tmp),
        )
        with self.assertRaises(code_bundle.BundleError) as rollback_err:
            cold_producer.produce(adm_obj)
        self.assertEqual(rollback_err.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertFalse(st_dir.exists(), "rolled-back host state dir must not be silently re-initialized")
        self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bundle_bytes)
        self.assertEqual(len(review_calls), 1)

    def test_same_diff_different_baseline_or_drawing_pin_is_stale(self) -> None:
        """C-15: material key binds baseline, snapshot, drawing pin, gate inputs; reverted material is stale; no cross-dispatch reuse."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        fx = self._setup_repo(gate=GATE, valid_arch=True)
        root = fx.root
        fx.put("src/untouched_declared.py", "UNCHANGED = 1\n")
        fx.put("src/thing.py", "VALUE = 0\n")
        baseline_a = supervisor_bundle.capture_baseline(root, task=TASK)
        declared = supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
        fx.put("src/thing.py", "VALUE = 1\n")

        did, rid = "D-c15-1", "run-c15-1"
        _activate_dispatch(fx, dispatch_id=did, run_id=rid)
        req1 = root / "dispatch" / TASK / "review-request-1.json"
        req1_sha = sha256_hex(_write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1}))
        st = bundle_state.HostBundleState(root, base=self.state_tmp)
        p_a = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline_a, declared=declared, gates=(GATE,), state=st)
        calls: list[int] = []
        def _c15_rev(pub, _adm):
            calls.append(1)
            rep_rel, _ = _write_verified_report(root, pub, did, rd=1)
            return 0, json.dumps({"report": rep_rel, "sha256": pub.binding.sha256}), ""
        pub1, _ = p_a.handle_request(req1, at=BOUND_AT, invoke_review=_c15_rev)
        self.assertEqual(len(calls), 1)
        orig_bytes = (root / code_bundle.task_path(TASK)).read_bytes()
        orig_sha = pub1.binding.sha256
        adm1 = self._make_admitted(root, did=did, rid=rid, at=(BOUND_DT + timedelta(days=1)).isoformat(), st=st)

        # Positive control: unrelated protocol ledger event (note.recorded) does NOT invalidate replay!
        fx.ledger.append(
            "note.recorded", {"role": "worker", "id": "codist.note"},
            {"kind": "note", "id": "noise-c15"},
            {"note_id": "noise-c15", "kind": "review", "affects_current": False, "text": "unrelated protocol noise"},
            at=BOUND_AT,
        )
        pub_ok = p_a.produce(adm1)
        self.assertEqual(pub_ok.bundle_bytes, orig_bytes)
        self.assertEqual(pub_ok.binding.sha256, orig_sha)

        # (a) Same diff on src/thing.py, DIFFERENT baseline (untouched file differs) -> E_REVIEW_RECORD_STALE.
        fx.put("src/thing.py", "VALUE = 0\n")
        fx.put("src/untouched_declared.py", "UNCHANGED = 2\n")
        baseline_b = supervisor_bundle.capture_baseline(root, task=TASK)
        fx.put("src/thing.py", "VALUE = 1\n")
        p_b = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline_b, declared=declared, gates=(GATE,), state=st)
        try:
            with self.assertRaises(code_bundle.BundleError) as bl_err:
                p_b.produce(adm1)
            self.assertEqual(bl_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
            self.assertEqual(len(calls), 1)
        finally:
            fx.put("src/untouched_declared.py", "UNCHANGED = 1\n")

        # (b) Changed gate inputs: .codist/agents.json modified -> E_REVIEW_RECORD_STALE.
        agents_path = root / ".codist" / "agents.json"
        orig_agents = agents_path.read_bytes()
        agents_path.write_bytes(orig_agents + b" ")
        try:
            with self.assertRaises(code_bundle.BundleError) as cfg_err:
                p_a.produce(adm1)
            self.assertEqual(cfg_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
            self.assertEqual(len(calls), 1)
        finally:
            agents_path.write_bytes(orig_agents)

        # (c) Changed gate definition -> E_REVIEW_RECORD_STALE.
        alt_gate = {"id": "C-01", "cmd": '{python} -c "print(99)"', "expect_exit": 0}
        p_alt_gate = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline_a, declared=declared, gates=(alt_gate,), state=st)
        with self.assertRaises(code_bundle.BundleError) as gd_err:
            p_alt_gate.produce(adm1)
        self.assertEqual(gd_err.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
        self.assertEqual(len(calls), 1)

        # (d) Reverted material (back to baseline -> 0 changes): old request MUST raise E_REVIEW_RECORD_STALE (not no-changes).
        fx.put("src/thing.py", "VALUE = 0\n")
        try:
            with self.assertRaises(code_bundle.BundleError) as rev_err:
                p_a.produce(adm1)
            self.assertEqual(rev_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
            self.assertEqual(len(calls), 1)
        finally:
            fx.put("src/thing.py", "VALUE = 1\n")

        # (e) Same diff, DIFFERENT drawing pin (mocked pin change + real drawing.activated ledger event) -> E_REVIEW_RECORD_STALE.
        fake_pin = {"drawing_id": "DRW-0001", "revision": 2, "drawing_hash": "f" * 64}
        with patch.object(bundle_state, "drawing_pin_info", return_value=fake_pin):
            with self.assertRaises(code_bundle.BundleError) as pin_err:
                p_a.produce(adm1)
        self.assertEqual(pin_err.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
        self.assertEqual(len(calls), 1)
        # Real gate-relevant ledger event (drawing.activated) invalidates gate_inputs_digest -> E_REVIEW_RECORD_STALE.
        fx.add("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}}, "drawing", "DRW-0001")
        with self.assertRaises(code_bundle.BundleError) as ledger_gate_err:
            p_a.produce(adm1)
        self.assertEqual(ledger_gate_err.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
        self.assertEqual(len(calls), 1)

        # (f) Admission record cannot cross dispatch_id or run_id (even if signed file is copied under same host key).
        st_dir = st.state_dir(create=False)
        src_adm = st_dir / bundle_state.state_name("adm", TASK, did, rid, req1_sha)
        dst_adm = st_dir / bundle_state.state_name("adm", TASK, "D-other-15", "run-other-15", req1_sha)
        shutil.copyfile(src_adm, dst_adm)
        try:
            p_other = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-other-15", run_id="run-other-15", baseline=baseline_a, declared=declared, gates=(GATE,), state=st)
            req_other = root / "dispatch" / TASK / "review-request-2.json"
            _write_json(req_other, {"task": TASK, "dispatch_id": "D-other-15", "run_id": "run-other-15", "round": 2})
            adm_other = supervisor_bundle.admit_review_request(root, req_other, task=TASK, dispatch_id="D-other-15", run_id="run-other-15", max_rounds=3, at=BOUND_AT, check_disk_round=False, state=st)
            # Copy signed admission directly under adm_other's request_sha256 to prove cross-dispatch MAC/identity still fails closed!
            dst_adm2 = st_dir / bundle_state.state_name("adm", TASK, "D-other-15", "run-other-15", adm_other.request_sha256)
            shutil.copyfile(src_adm, dst_adm2)
            try:
                with self.assertRaises(code_bundle.BundleError) as cross_err:
                    p_other.produce(adm_other)
                self.assertEqual(cross_err.exception.code, "E_REVIEW_RECORD_STALE")
                self.assertEqual((root / code_bundle.task_path(TASK)).read_bytes(), orig_bytes)
                self.assertEqual(len(calls), 1)
            finally:
                dst_adm2.unlink(missing_ok=True)
                req_other.unlink(missing_ok=True)
        finally:
            dst_adm.unlink(missing_ok=True)

    def test_real_bridge_restart_rebuilds_without_second_review(self) -> None:
        """C-16: cold bridge restart rebuilds identical bytes with 0 second review calls; changed request or crash -> STALE."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        fx = self._setup_repo(gate=GATE, valid_arch=True)
        root = fx.root
        fx.put("src/untouched_declared.py", "UNCHANGED = True\n")
        fx.put("src/thing.py", "VALUE = 0\n")

        now_box = [BOUND_DT]
        cfg = agents_config.resolve(root).supervisor
        loop = supervisor_loop.SupervisorLoop(root, cfg, now_fn=lambda: now_box[0], install_signals=False)
        self.enterContext(loop.lock)

        adapter = FakeAdapter(bundle_tests._answer_covering_undeclared("src/undeclared.py"))
        runner_calls: list[list[str]] = []
        captured: dict[str, object] = {}

        def e2e_runner(argv, cwd):
            runner_calls.append(list(argv))
            with patch.object(channel_adapter, "execute", side_effect=adapter.execute):
                return bundle_tests._in_process_review_runner(argv, cwd)

        def fake_worker(group, request):
            if getattr(request, "read_only", False):
                return adapter.execute(group, request)
            did = next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines() if line.startswith("Dispatch ID: "))
            rid = getattr(request, "request_id", None) or request.log_dir.name
            captured["did"], captured["rid"] = did, rid
            fx.put("src/thing.py", "VALUE = 77\n")
            fx.put("src/undeclared.py", "EXTRA_C16 = 1\n")
            req_f = root / "dispatch" / TASK / "review-request-1.json"
            rcpt_f = root / "dispatch" / TASK / "review-result-1.json"
            req_sha = sha256_hex(_write_json(req_f, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1}))
            captured["req_sha"] = req_sha
            deadline = datetime.now().timestamp() + 15.0
            rcpt = None
            while datetime.now().timestamp() < deadline:
                if rcpt_f.is_file():
                    doc, _, _ = review_channel.read_bridge_receipt(rcpt_f)
                    if review_channel.bridge_receipt_matches(doc, dispatch_id=did, run_id=rid, round_num=1, request_sha256=req_sha):
                        rcpt = doc
                        break
            assert rcpt is not None and rcpt["ok"], rcpt
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        self.enterContext(patch.object(review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(e2e_runner)))
        with (
            supervisor_wake.WakeService(
                root, loop, fx.ledger,
                start=lambda run, at, pool: supervisor_wake.start_dispatch(root, fx.ledger, run, at, pool, lambda: now_box[0], worker.execute_prepared),
                prepare=worker.prepare, collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts,
            ) as wake,
            patch.object(channel_adapter, "execute", side_effect=fake_worker),
        ):
            events = fx.ledger.verified_events()
            res = wake.tick(now_box[0], events, drawing_active=supervisor_queue.drawing_facts(events).active)
            self.assertEqual(res["action"], "dispatch", res)
            wake.active.future.result(timeout=20)

        did, rid = str(captured["did"]), str(captured["rid"])
        self.assertEqual(len(runner_calls), 1)
        bundle_path = root / code_bundle.task_path(TASK)
        diff_path = root / "dispatch" / TASK / "task.diff"
        orig_bundle_bytes = bundle_path.read_bytes()
        orig_diff_bytes = diff_path.read_bytes()
        orig_bundle_sha = sha256_hex(orig_bundle_bytes)

        # F11: Cold restart in a BRAND NEW Python subprocess WITH preserved review-result-1.json (and deleted task.diff/code-bundle.json) using NORMAL poll_once() -> rebuilds both byte-identical with 0 calls!
        bundle_path.unlink()
        diff_path.unlink()
        restart_script = (
            "import json, sys; from datetime import datetime, timedelta; from pathlib import Path\n"
            "from codist import review_channel, supervisor_bundle\n"
            "supervisor_bundle.ensure_host_review_hook()\n"
            "root, task, did, rid = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]\n"
            "calls = []\n"
            "host = review_channel.HostReview(root, task=task, dispatch_id=did, run_id=rid, "
            "now=lambda: datetime.fromisoformat(sys.argv[5]) + timedelta(days=2), "
            "runner=lambda argv, cwd: (calls.append(list(argv)), (0, '', ''))[1], auto_start=False)\n"
            "r1 = host.poll_once()\n"
            "r2 = host.poll_once()\n"
            "print(json.dumps({'r1_len': len(r1), 'r2_len': len(r2), 'ok': bool(r1 and r1[0]['ok']), 'status': r1[0]['status'] if r1 else '', 'calls': len(calls), 'report': r1[0].get('report') if r1 else ''}))\n"
        )
        sub_env = {**os.environ, "CODIST_BUNDLE_STATE_DIR": str(self.state_tmp)}
        sub_res = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", restart_script, str(root), TASK, did, rid, BOUND_AT],
            cwd=Path(__file__).resolve().parents[1], env=sub_env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(sub_res.returncode, 0, f"cold restart subprocess failed: out={sub_res.stdout} err={sub_res.stderr}")
        parsed = json.loads(sub_res.stdout.strip().splitlines()[-1])
        self.assertTrue(parsed["ok"], parsed)
        self.assertEqual(parsed["r1_len"], 1)
        self.assertEqual(parsed["r2_len"], 0)
        self.assertEqual(parsed["status"], "completed")
        self.assertEqual(parsed["calls"], 0, "cold bridge restart via poll_once must NOT invoke review a second time")
        self.assertEqual(bundle_path.read_bytes(), orig_bundle_bytes)
        self.assertEqual(diff_path.read_bytes(), orig_diff_bytes)
        self.assertEqual(sha256_hex(bundle_path.read_bytes()), orig_bundle_sha)

        # Same round with CHANGED request bytes on cold bridge (fresh subprocess, zero in-process HostReview state) -> E_REVIEW_RECORD_STALE, 0 calls, old bundle unchanged.
        (root / "dispatch" / TASK / "review-result-1.json").unlink(missing_ok=True)
        (root / "dispatch" / TASK / ".bridge-state.json").unlink(missing_ok=True)
        req_f = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_f, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "extra": "changed-bytes"})
        changed_script = (
            "import json, sys; from datetime import datetime, timedelta; from pathlib import Path\n"
            "from codist import review_channel, supervisor_bundle\n"
            "supervisor_bundle.ensure_host_review_hook()\n"
            "root, task, did, rid = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]\n"
            "calls = []\n"
            "host = review_channel.HostReview(root, task=task, dispatch_id=did, run_id=rid, "
            "now=lambda: datetime.fromisoformat(sys.argv[5]) + timedelta(days=2), "
            "runner=lambda argv, cwd: (calls.append(list(argv)), (0, '', ''))[1], auto_start=False)\n"
            "rcpt = host.process_request(root / 'dispatch' / task / 'review-request-1.json')\n"
            "print(json.dumps({'ok': rcpt['ok'], 'code': rcpt['code'], 'calls': len(calls)}))\n"
        )
        chg_res = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", changed_script, str(root), TASK, did, rid, BOUND_AT],
            cwd=Path(__file__).resolve().parents[1], env=sub_env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(chg_res.returncode, 0, f"cold changed-request subprocess failed: out={chg_res.stdout} err={chg_res.stderr}")
        parsed_chg = json.loads(chg_res.stdout.strip().splitlines()[-1])
        self.assertFalse(parsed_chg["ok"], parsed_chg)
        self.assertEqual(parsed_chg["code"], "E_REVIEW_RECORD_STALE", parsed_chg)
        self.assertEqual(parsed_chg["calls"], 0)
        self.assertEqual(bundle_path.read_bytes(), orig_bundle_bytes)
        self.assertEqual(sha256_hex(bundle_path.read_bytes()), orig_bundle_sha)

        # Crash AFTER launch claim (rd-* written, rdc-* missing) -> retry refuses auto-reinvoke with E_REVIEW_RECORD_STALE, 0 second calls.
        fx_crash = self._setup_repo(gate=GATE, valid_arch=True)
        croot = fx_crash.root
        fx_crash.put("src/thing.py", "VALUE = 0\n")
        bl_c = supervisor_bundle.capture_baseline(croot, task=TASK)
        decl_c = supervisor_bundle.resolve_declared_paths(croot, TASK, events=fx_crash.ledger.verified_events())
        st_c = bundle_state.HostBundleState(croot, base=self.state_tmp)
        did_c, rid_c = "D-c16-crash", "run-c16-crash"
        _append_dispatch_requested(fx_crash, dispatch_id=did_c, run_id=rid_c)
        _append_dispatch_started(fx_crash, dispatch_id=did_c, run_id=rid_c)
        st_c.register_managed_dispatch(TASK, did_c, rid_c, baseline_doc=supervisor_bundle._persist_baseline_doc(st_c, bl_c, decl_c, (GATE,)))
        fx_crash.put("src/thing.py", "VALUE = 5\n")
        req_c = croot / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_c, {"task": TASK, "dispatch_id": did_c, "run_id": rid_c, "round": 1})
        p_crash = supervisor_bundle.BundleProducer(croot, task=TASK, dispatch_id=did_c, run_id=rid_c, baseline=bl_c, declared=decl_c, gates=(GATE,), state=st_c)
        crash_calls: list[int] = []
        def crashing_review(_pub, _adm):
            crash_calls.append(1)
            raise RuntimeError("simulated crash during review channel call")
        with self.assertRaises(RuntimeError):
            p_crash.handle_request(req_c, at=BOUND_AT, invoke_review=crashing_review)
        self.assertEqual(len(crash_calls), 1)
        crash_bundle_bytes = (croot / code_bundle.task_path(TASK)).read_bytes()
        # Retry via BOTH handle_request AND cold production bridge HostReview -> E_REVIEW_RECORD_STALE, 0 additional calls!
        with self.assertRaises(code_bundle.BundleError) as hr_crash_err:
            p_crash.handle_request(req_c, at=BOUND_DT + timedelta(minutes=5), invoke_review=lambda *_: crash_calls.append(2))
        self.assertEqual(hr_crash_err.exception.code, "E_REVIEW_RECORD_STALE")
        bridge_retry_calls: list[list[str]] = []
        cold_crash_host = review_channel.HostReview(
            croot, task=TASK, dispatch_id=did_c, run_id=rid_c,
            now=lambda: BOUND_DT + timedelta(minutes=5),
            runner=lambda argv, cwd: (bridge_retry_calls.append(list(argv)), (0, "", ""))[1],
            auto_start=False,
        )
        rcpt_crash = cold_crash_host.process_request(req_c)
        self.assertFalse(rcpt_crash["ok"])
        self.assertEqual(rcpt_crash["code"], "E_REVIEW_RECORD_STALE", rcpt_crash)
        self.assertEqual(len(crash_calls), 1)
        self.assertEqual(bridge_retry_calls, [])
        self.assertEqual((croot / code_bundle.task_path(TASK)).read_bytes(), crash_bundle_bytes)

        # F10 + F12: (a) invoke_review=None writes built_only; (b) produce vs handle_request race on same round rejects loser STALE; (c) F12 never writes completed on None/empty/no-report/bad-report/bridge-config-drift.
        did_b, rid_b = "D-c16-built", "run-c16-built"
        _activate_dispatch(fx_crash, dispatch_id=did_b, run_id=rid_b)
        p_built = supervisor_bundle.BundleProducer(croot, task=TASK, dispatch_id=did_b, run_id=rid_b, baseline=bl_c, declared=decl_c, gates=(GATE,), state=st_c)
        req_b = croot / "dispatch" / TASK / "review-request-2.json"
        _write_json(req_b, {"task": TASK, "dispatch_id": did_b, "run_id": rid_b, "round": 2})
        p_built.handle_request(req_b, at=BOUND_AT, invoke_review=None)
        comp_b = st_c.load_round_completion(TASK, did_b, rid_b, 2)
        self.assertIsNotNone(comp_b)
        self.assertEqual(comp_b["outcome"], "built_only")

        # F10: produce() racing against handle_request() on same round with DIFFERENT request bytes (after rb-* bound, before rd-* written) -> loser STALE, winner manifest unchanged, total review calls 1!
        did_race, rid_race = "D-c16-rb-race", "run-c16-rb-race"
        _activate_dispatch(fx_crash, dispatch_id=did_race, run_id=rid_race)
        p_race = supervisor_bundle.BundleProducer(croot, task=TASK, dispatch_id=did_race, run_id=rid_race, baseline=bl_c, declared=decl_c, gates=(GATE,), state=st_c)
        req_race = croot / "dispatch" / TASK / "review-request-1.json"
        _write_json(req_race, {"task": TASK, "dispatch_id": did_race, "run_id": rid_race, "round": 1, "note": "loser"})
        loser_adm = supervisor_bundle.admit_review_request(croot, req_race, task=TASK, dispatch_id=did_race, run_id=rid_race, max_rounds=3, at=BOUND_AT, check_disk_round=False, state=st_c)
        _write_json(req_race, {"task": TASK, "dispatch_id": did_race, "run_id": rid_race, "round": 1, "note": "winner"})
        loser_caught: list[str] = []
        race_calls: list[int] = []
        orig_claim_adm = supervisor_bundle._claim_admission
        raced_once = False
        def _race_produce_before_rd(*args, **kwargs):
            nonlocal raced_once
            out_w = orig_claim_adm(*args, **kwargs)
            if not raced_once:
                raced_once = True
                self.assertIsNone(st_c.load_round_claim(TASK, did_race, rid_race, 1), "must race BEFORE rd-* exists")
                try:
                    p_race.produce(loser_adm)
                except code_bundle.BundleError as exc:
                    loser_caught.append(exc.code)
            return out_w
        def _race_rev(pub, _adm):
            race_calls.append(1)
            rep_rel, _ = _write_verified_report(croot, pub, did_race, rd=1)
            return 0, json.dumps({"report": rep_rel, "sha256": pub.binding.sha256}), ""
        with patch.object(supervisor_bundle, "_claim_admission", side_effect=_race_produce_before_rd):
            pub_win, _ = p_race.handle_request(req_race, at=BOUND_AT, invoke_review=_race_rev)
        self.assertEqual(loser_caught, ["E_REVIEW_RECORD_STALE"])
        self.assertEqual(len(race_calls), 1)
        self.assertEqual((croot / code_bundle.task_path(TASK)).read_bytes(), pub_win.bundle_bytes)

        # F12: None / exit 0 empty / exit 0 no-report / exit 0 bad-report-BundleError NEVER write rdc-* completed (only claim remains).
        for idx, (label, cb, expect_err) in enumerate((
            ("none", lambda *_: None, False),
            ("empty_out", lambda *_: (0, "", ""), False),
            ("no_report_json", lambda *_: (0, json.dumps({"ok": True}), ""), False),
            ("bad_report_bundle_err", lambda pub, adm: (
                _write_json(croot / f"reviews/{adm.dispatch_id}.json", {"input": {"artifact": {"kind": "code", "id": TASK, "path": pub.binding.path, "sha256": "0" * 64, "bytes_len": 1}, "materials": {}}}),
                (0, json.dumps({"report": f"reviews/{adm.dispatch_id}.json"}), ""),
            )[1], True),
        ), start=1):
            with self.subTest(f12_case=label):
                d_f12, r_f12 = f"D-c16-f12-{idx}", f"run-c16-f12-{idx}"
                _activate_dispatch(fx_crash, dispatch_id=d_f12, run_id=r_f12)
                p_f12 = supervisor_bundle.BundleProducer(croot, task=TASK, dispatch_id=d_f12, run_id=r_f12, baseline=bl_c, declared=decl_c, gates=(GATE,), state=st_c)
                req_f12 = croot / "dispatch" / TASK / "review-request-1.json"
                _write_json(req_f12, {"task": TASK, "dispatch_id": d_f12, "run_id": r_f12, "round": 1})
                if expect_err:
                    with self.assertRaises(code_bundle.BundleError) as b_err:
                        p_f12.handle_request(req_f12, at=BOUND_AT, invoke_review=cb)
                    self.assertEqual(b_err.exception.code, "E_REVIEW_RECORD_STALE")
                else:
                    p_f12.handle_request(req_f12, at=BOUND_AT, invoke_review=cb)
                self.assertIsNotNone(st_c.load_round_claim(TASK, d_f12, r_f12, 1), "claim rd-* must exist")
                self.assertIsNone(st_c.load_round_completion(TASK, d_f12, r_f12, 1), f"F12: {label} must NOT write rdc-* completed")

        # F12 (bridge): when outer HostReview fails final receipt / config drift check after runner exit 0, rdc-* is NOT written!
        fx_b12 = self._setup_repo(gate=GATE, valid_arch=True)
        b12_root = fx_b12.root
        fx_b12.put("src/thing.py", "VALUE = 0\n")
        d_b12, r_b12 = "D-c16-b12", "run-c16-b12"
        b12_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": d_b12, "run_id": r_b12, "gates": (GATE,)})()
        st_b12 = bundle_state.HostBundleState(b12_root, base=self.state_tmp)
        def _b12_exec(_run, _now, *, started=None, control=None):
            fx_b12.put("src/thing.py", "VALUE = 9\n")
            req_b12 = b12_root / "dispatch" / TASK / "review-request-1.json"
            _write_json(req_b12, {"task": TASK, "dispatch_id": d_b12, "run_id": r_b12, "round": 1})
            host_b12 = review_channel.HostReview(
                b12_root, task=TASK, dispatch_id=d_b12, run_id=r_b12,
                now=lambda: BOUND_DT,
                runner=lambda argv, cwd: bundle_tests._in_process_review_runner(argv, cwd),
                auto_start=False,
            )
            cfg_calls = [0]
            orig_drift = host_b12._config_drifted
            def _drift_after_run():
                cfg_calls[0] += 1
                return True if cfg_calls[0] >= 2 else orig_drift()
            with patch.object(host_b12, "_config_drifted", side_effect=_drift_after_run), patch.object(channel_adapter, "execute", side_effect=FakeAdapter(bundle_tests._answer_covering_undeclared()).execute):
                rcpt_b12 = host_b12.process_request(req_b12)
            self.assertFalse(rcpt_b12["ok"], rcpt_b12)
            self.assertIsNotNone(st_b12.load_round_claim(TASK, d_b12, r_b12, 1))
            self.assertIsNone(st_b12.load_round_completion(TASK, d_b12, r_b12, 1), "outer config drift must prevent rdc-* completed")
        wrapped_b12 = supervisor_bundle.wrap_execute(b12_root, b12_run, _b12_exec, store=fx_b12.ledger, state=st_b12)
        _activate_dispatch(fx_b12, dispatch_id=d_b12, run_id=r_b12)
        wrapped_b12(b12_run, lambda: BOUND_DT)

    def test_gate_input_is_read_only_with_separate_output(self) -> None:
        """C-17: gate runs on read-only copy with separate writable output dir; pre-commit new path and pre-consumer swap never reach review."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        supervisor_bundle.ensure_host_review_hook()
        fx = self._setup_repo(valid_arch=True)
        root = fx.root
        fx.put("src/thing.py", "VALUE = 0\n")
        baseline = supervisor_bundle.capture_baseline(root, task=TASK)
        declared = supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
        fx.put("src/thing.py", "VALUE = 10\n")

        # 1) Real {python} gate proves snapshot cwd is read-only (read ok; write/create/unlink denied) and TEMP/CODIST_GATE_OUT_DIR is separate & writable.
        ro_probe_code = (
            "import os; from pathlib import Path; "
            "cwd = Path.cwd().resolve(); "
            "assert (cwd / 'src' / 'thing.py').read_text(encoding='utf-8').strip() == 'VALUE = 10'; "
            "out_dir = Path(os.environ['CODIST_GATE_OUT_DIR']).resolve(); "
            "assert out_dir != cwd and not out_dir.is_relative_to(cwd); "
            "assert Path(os.environ['TEMP']).resolve() == out_dir; "
            "assert 'CODIST_BUNDLE_STATE_DIR' not in os.environ and 'CODIST_HOST_KEY' not in os.environ; "
            "(out_dir / 'gate-artifact.txt').write_text('ok', encoding='utf-8'); "
            "ops = (lambda: (cwd / 'src' / 'thing.py').write_bytes(b'MUTATED'), lambda: (cwd / 'injected.py').write_bytes(b'X'), lambda: (cwd / 'src' / 'thing.py').unlink()); "
            "failed = 0\n"
            "for op in ops:\n"
            "    try: op()\n"
            "    except PermissionError: failed += 1\n"
            "assert failed == 3"
        )
        ro_gate = {"id": "C-17", "cmd": f'{{python}} -c "{ro_probe_code}"', "expect_exit": 0}
        did, rid = "D-c17-ro", "run-c17-ro"
        _activate_dispatch(fx, dispatch_id=did, run_id=rid)
        st = bundle_state.HostBundleState(root, base=self.state_tmp)
        req1 = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        p_ro = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did, run_id=rid, baseline=baseline, declared=declared, gates=(ro_gate,), state=st)
        ro_calls: list[int] = []
        pub_ro, _ = p_ro.handle_request(req1, at=BOUND_AT, invoke_review=lambda *_: ro_calls.append(1))
        self.assertEqual(pub_ro.bundle.code_facts["tests"], {"exit": 0}, "read-only gate probe must pass with exit 0")
        self.assertEqual(len(ro_calls), 1)
        (root / code_bundle.task_path(TASK)).unlink()
        (root / "dispatch" / TASK / "task.diff").unlink()

        # 2) New undeclared path added immediately before manifest commit (after task.diff written) -> E_REVIEW_RECORD_STALE, manifest NOT committed, 0 channel calls.
        sneaky = root / "src" / "sneaky_commit_race.py"
        orig_write_pinned = supervisor_bundle._write_pinned_file
        injected = False
        def inject_after_diff(target_dir, lease, chain, logical_prefix, filename, data, *, exclusive=False):
            nonlocal injected
            res = orig_write_pinned(target_dir, lease, chain, logical_prefix, filename, data, exclusive=exclusive)
            if filename == supervisor_bundle.DIFF_FILENAME and not injected:
                injected = True
                sneaky.write_bytes(b"SNEAKY = True\n")
            return res
        did2, rid2 = "D-c17-commit", "run-c17-commit"
        _activate_dispatch(fx, dispatch_id=did2, run_id=rid2)
        req2 = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(req2, {"task": TASK, "dispatch_id": did2, "run_id": rid2, "round": 1})
        p_commit = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id=did2, run_id=rid2, baseline=baseline, declared=declared, gates=(GATE,), state=st)
        commit_calls: list[int] = []
        try:
            with patch.object(supervisor_bundle, "_write_pinned_file", side_effect=inject_after_diff):
                with self.assertRaises(code_bundle.BundleError) as commit_err:
                    p_commit.handle_request(req2, at=BOUND_AT, invoke_review=lambda *_: commit_calls.append(1))
            self.assertEqual(commit_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertFalse((root / code_bundle.task_path(TASK)).exists(), "manifest must not be committed after pre-commit new path")
            self.assertEqual(commit_calls, [])
        finally:
            sneaky.unlink(missing_ok=True)
            (root / "dispatch" / TASK / "task.diff").unlink(missing_ok=True)

        # 2b) F08: genuinely different new diff vs old diff -> (i) post-diff drift rolls BOTH back; (ii) pre-write multi-hardlink manifest rejects before touching diff; (iii) mid-publish multi-hardlink manifest restores diff even if manifest restore fails and reports manifest rollback failure explicitly!
        supervisor_bundle.publish_bundle(root, task=TASK, baseline=baseline, declared=declared, at=BOUND_AT, code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}})
        diff_file, bnd_file = root / "dispatch" / TASK / "task.diff", root / code_bundle.task_path(TASK)
        prev_diff_b, prev_bnd_b = diff_file.read_bytes(), bnd_file.read_bytes()
        fx.put("src/thing.py", "VALUE = 11_CHANGED_DIFF\n")
        extra_link = root / "dispatch" / TASK / "extra-manifest-hardlink.json"
        injected = False
        try:
            # (i) Post-diff drift with DIFFERENT diff rolls both back byte-for-byte.
            with patch.object(supervisor_bundle, "_write_pinned_file", side_effect=inject_after_diff):
                with self.assertRaises(code_bundle.BundleError) as rb_pub_err:
                    supervisor_bundle.publish_bundle(root, task=TASK, baseline=baseline, declared=declared, at=BOUND_AT, code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 1}})
            self.assertEqual(rb_pub_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual(diff_file.read_bytes(), prev_diff_b)
            self.assertEqual(bnd_file.read_bytes(), prev_bnd_b)
            sneaky.unlink(missing_ok=True)
            # (ii) Multi-hardlink old manifest BEFORE publish -> rejected before writing task.diff, both files untouched.
            os.link(bnd_file, extra_link)
            try:
                with self.assertRaises(code_bundle.BundleError) as hl_pre_err:
                    supervisor_bundle.publish_bundle(root, task=TASK, baseline=baseline, declared=declared, at=BOUND_AT, code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}})
                self.assertEqual(hl_pre_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(diff_file.read_bytes(), prev_diff_b)
                self.assertEqual(bnd_file.read_bytes(), prev_bnd_b)
            finally:
                extra_link.unlink(missing_ok=True)
            # (iii) Manifest becomes multi-hardlinked RIGHT AFTER new (different) task.diff is written -> manifest replace & manifest restore fail, YET task.diff MUST still be restored byte-for-byte AND error reports code-bundle.json rollback failure!
            linked_once = False
            def link_manifest_after_diff(target_dir, lease, chain, logical_prefix, filename, data, *, exclusive=False):
                nonlocal linked_once
                res_w = orig_write_pinned(target_dir, lease, chain, logical_prefix, filename, data, exclusive=exclusive)
                if filename == supervisor_bundle.DIFF_FILENAME and not linked_once:
                    linked_once = True
                    os.link(bnd_file, extra_link)
                return res_w
            with patch.object(supervisor_bundle, "_write_pinned_file", side_effect=link_manifest_after_diff):
                with self.assertRaises(code_bundle.BundleError) as hl_mid_err:
                    supervisor_bundle.publish_bundle(root, task=TASK, baseline=baseline, declared=declared, at=BOUND_AT, code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}})
            self.assertIn("rollback_failed", hl_mid_err.exception.detail)
            self.assertIn(supervisor_bundle.BUNDLE_FILENAME, hl_mid_err.exception.detail)
            self.assertEqual(diff_file.read_bytes(), prev_diff_b, "task.diff MUST still be restored even when manifest restore fails")
            self.assertEqual(bnd_file.read_bytes(), prev_bnd_b)
        finally:
            extra_link.unlink(missing_ok=True)
            sneaky.unlink(missing_ok=True)
            fx.put("src/thing.py", "VALUE = 10\n")
            bnd_file.unlink(missing_ok=True)
            diff_file.unlink(missing_ok=True)

        # 2c) F14: gate writing past MAX_GATE_OUT_BYTES is rejected BOTH when lingering AND when exiting immediately!
        for noisy_cmd in (
            '{python} -c "import time; print(\'X\' * 4096, flush=True); time.sleep(0.5)"',
            '{python} -c "print(\'Y\' * 4096)"',
        ):
            noisy_gate = {"id": "C-17-NOISY", "cmd": noisy_cmd, "expect_exit": 0}
            with patch.object(supervisor_bundle, "MAX_GATE_OUT_BYTES", 256):
                with TemporaryDirectory(prefix="codist-noisy-gate-") as gtd:
                    g_rc, g_out = supervisor_bundle._run_gate_isolated(root, noisy_gate, 10, gate_out_dir=Path(gtd))
            self.assertEqual(g_rc, 2)
            self.assertIn("exceeded byte budget", g_out)

        # 3) Manifest swapped on disk right before consumer (orig_run) -> rejected E_REVIEW_RECORD_STALE BEFORE channel call (0 calls).
        fx_swap = self._setup_repo(gate=GATE, valid_arch=True)
        sroot = fx_swap.root
        fx_swap.put("src/thing.py", "VALUE = 0\n")
        did_s, rid_s = "D-c17-swap", "run-c17-swap"
        swap_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": did_s, "run_id": rid_s, "gates": (GATE,)})()
        swap_calls: list[list[str]] = []
        def _swap_exec(_run, _now, *, started=None, control=None):
            fx_swap.put("src/thing.py", "VALUE = 33\n")
            req_s = sroot / "dispatch" / TASK / "review-request-1.json"
            _write_json(req_s, {"task": TASK, "dispatch_id": did_s, "run_id": rid_s, "round": 1})
            host_s = review_channel.HostReview(
                sroot, task=TASK, dispatch_id=did_s, run_id=rid_s,
                now=lambda: BOUND_DT,
                runner=lambda argv, cwd: (swap_calls.append(list(argv)), (0, "", ""))[1],
                auto_start=False,
            )
            orig_prod = supervisor_bundle.BundleProducer._produce_with_key
            def swap_after_produce(self_p, adm):
                pub, mkey, wfp = orig_prod(self_p, adm)
                # Swap code-bundle.json on disk with a different valid-looking self-consistent bundle right before consumer check!
                alt = code_bundle.build_bundle(
                    sroot, *TASK.split("/"), pub.bundle.changed, pub.bundle.declared,
                    {"diff_path": pub.diff_path, "arch_check": {"exit": 0}, "tests": {"exit": 0}, "swapped": True},
                    BOUND_AT,
                )
                (sroot / pub.binding.path).write_bytes(alt.to_bytes())
                return pub, mkey, wfp
            with patch.object(supervisor_bundle.BundleProducer, "_produce_with_key", autospec=True, side_effect=swap_after_produce):
                rcpt_s = host_s.process_request(req_s)
            self.assertFalse(rcpt_s["ok"])
            self.assertEqual(rcpt_s["code"], "E_REVIEW_RECORD_STALE", rcpt_s)
            self.assertEqual(swap_calls, [], "swapped manifest must reject before channel invocation")
        wrapped_s = supervisor_bundle.wrap_execute(sroot, swap_run, _swap_exec, store=fx_swap.ledger)
        _activate_dispatch(fx_swap, dispatch_id=did_s, run_id=rid_s)
        wrapped_s(swap_run, lambda: BOUND_DT)


if __name__ == "__main__":
    unittest.main()
