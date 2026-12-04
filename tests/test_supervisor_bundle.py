"""Offline tests for DRW-0059/T01 host deterministic code-bundle producer (REQ-203 / AC-229)."""

from __future__ import annotations

import difflib
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import unittest
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from codist import (
    agents_config,
    canonical,
    channel_adapter,
    code_bundle,
    dispatch as dispatch_api,
    drawing_schema,
    ledger_store,
    next as next_route,
    process_tree,
    review,
    review_channel,
    submit,
    supervisor_bundle,
    supervisor_loop,
    supervisor_queue,
    supervisor_wake,
    worker,
)
from codist.canonical import sha256_hex
from tests import test_worker_entry as worker_fixtures
from tests.design_chain_support import clock_modules, write_clock_sources
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_arch_register import SAMPLE as ARCH_SAMPLE
from tests.test_worker_contract import REUSE_CONFIG, _SubmissionFixture, _call
from tests.registration_support import fixture_append

TASK = worker_fixtures.TARGET  # DRW-0001/T01
BOUND_AT = "2026-12-01T10:00:00+08:00"
BOUND_DT = datetime.fromisoformat(BOUND_AT)
GATE = {"id": "C-01", "cmd": '{python} -c "print(42)"', "expect_exit": 0}
FAIL_GATE = {"id": "C-01", "cmd": '{python} -c "raise SystemExit(1)"', "expect_exit": 0}
GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "test",
    "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "test",
    "GIT_COMMITTER_EMAIL": "t@example.com",
}


def _in_process_review_runner(argv: list[str], _cwd: Path) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = review.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def _write_json(path: Path, payload: object) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    path.write_bytes(raw)
    return raw


def _activate_ledger_dispatch(root: Path, ledger: ledger_store.Ledger | None, *, task: str, dispatch_id: str, run_id: str, at: str = BOUND_AT) -> ledger_store.Ledger:
    ld = ledger if ledger is not None else ledger_store.Ledger(root)
    drw, tid = task.split("/", 1)
    actor = {"role": "supervisor", "id": "codist.supervisor"}
    if not (root / "ledger" / "current.jsonl").is_file():
        drw_path = root / "drawings" / f"{drw}.md"
        if drw_path.is_file():
            raw_md = drw_path.read_text(encoding="utf-8")
            drw_block = json.loads(raw_md.split("```codist-drawing\n", 1)[1].split("\n```", 1)[0])
            drw_hash = drawing_schema.drawing_hash(drw_block)
        else:
            drw_hash = "d" * 64
        fixture_append(ld, "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": drw}, {"drawing_id": drw, "revision": 1, "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}, "drawing_hash": drw_hash, "json_hash": "c" * 64, "milestone": "M8", "task_ids": [tid]}, at=at)
        ld.append("drawing.activated", actor, {"kind": "drawing", "id": drw}, {"drawing": {"id": drw, "rev": 1}}, at=at)
        ld.append("task.activated", actor, {"kind": "task", "id": task}, {"drawing_id": drw, "task_id": tid}, at=at)
    prompt_rel = f"run/workers/{run_id}/prompt.txt"
    prompt_p = root / prompt_rel
    prompt_p.parent.mkdir(parents=True, exist_ok=True)
    prompt_bytes = f"Dispatch ID: {dispatch_id}\n".encode("utf-8")
    prompt_p.write_bytes(prompt_bytes)
    runner = dispatch_api.Runner("fake", "offline", "fake-1", "high", run_id=run_id, group_id="b" * 64)
    spec = dispatch_api.DispatchSpec(dispatch_id, "worker", task, runner, 60, prompt_rel, sha256_hex(prompt_bytes), worker_type="code", artifact_kind="code", stage="build")
    dispatch_api.request(ld, spec, at, actor=actor, fields={"config_digest": "c" * 64})
    ld.append("dispatch.started", actor, {"kind": "dispatch", "id": dispatch_id}, {"dispatch_id": dispatch_id, "prompt_sha256": sha256_hex(prompt_bytes), "group_id": "b" * 64, "config_digest": "c" * 64, "runner": runner.as_payload()}, at=at)
    return ld


def _write_verified_report(root: Path, published: supervisor_bundle.PublishedBundle, dispatch_id: str, rd: int = 1) -> tuple[int, str, str]:
    rel = f"reviews/{dispatch_id}.json" if rd == 1 else f"reviews/{dispatch_id}-r{rd}.json"
    _write_json(root / rel, {"input": {"artifact": {"kind": "code", "id": published.bundle.task, "path": published.binding.path, "sha256": published.binding.sha256, "bytes_len": published.binding.bytes_len}, "materials": published.bundle.materials()}})
    return 0, json.dumps({"report": rel, "sha256": published.binding.sha256}), ""


def _answer_covering_undeclared(*undeclared_paths: str) -> dict:
    answer = baseline_answer()
    answer["lenses"]["biz"]["coverage"][0].update(req="REQ-01", ac="AC-01")
    answer["findings"] = [
        {
            "id": f"F-U{idx}", "lens": "break", "path": rel, "line": 1, "severity": "P3",
            "status": "open", "code": "BREAK_API_CHANGED",
            "message": f"undeclared change recorded for {rel}",
            "evidence": f"{rel}:1 observed outside declared write set",
        }
        for idx, rel in enumerate(undeclared_paths, 1)
    ]
    return answer


def _configure_valid_arch_fixture(fx: worker_fixtures.WorkerEntry) -> None:
    """Configure real clock sources, PRD registry, and verifiable ARCH-0001 before code_fixture registers hashes."""
    write_clock_sources(fx.root)
    (fx.root / "prd").mkdir(parents=True, exist_ok=True)
    (fx.root / "prd" / "REGISTRY.json").write_text(
        json.dumps({"schema": "codist/prd-registry@1", "entries": [
            {"prd_id": fx.prd_pin["id"], "revision": fx.prd_pin["rev"], "prd_hash": fx.prd_pin["hash"]},
        ]}, ensure_ascii=False),
        encoding="utf-8",
    )
    blk = deepcopy(ARCH_SAMPLE)
    blk.pop("confirmation", None)
    blk["prd"] = dict(fx.prd_pin)
    blk["modules"] = clock_modules("core") + [{"id": "thing", "component": "core", "layer": "cli", "status": "planned"}]
    blk["target_state"] = [{"id": "T1", "statement": "valid arch", "modules": ["clock", "thing"], "req_refs": ["REQ-01"]}]
    blk["current_state"] = [{"claim": "clock exists", "evidence": [{"path": "src/codist/clock.py", "line": 1, "kind": "code"}]}]
    fx.arch = blk
    fx.arch_pin = {"id": "ARCH-0001", "rev": 1, "hash": worker_fixtures.arch_hash(blk)}


class BundleProducer(unittest.TestCase):
    def setUp(self) -> None:
        super().setUp()
        state_tmp = self.enterContext(TemporaryDirectory(prefix="codist-test-host-state-"))
        self.enterContext(patch.object(supervisor_bundle, "_HOST_STATE_BASE", Path(state_tmp)))

    def _setup_wake_repo(
        self, *, task_paths: tuple[str, ...] = ("src/untouched_declared.py",),
        gate: dict | None = None, valid_arch: bool = False,
    ):
        fx = worker_fixtures.WorkerEntry()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        if valid_arch:
            _configure_valid_arch_fixture(fx)
        write_doc = fx.document

        def document(relative, fence, block):
            if fence == "codist-drawing":
                first, second, *_ = block["tasks"]
                first["steps"] = [{"run": gate or GATE}]
                second.update(traces=first["traces"], declarations=first["declarations"])
            return write_doc(relative, fence, block)

        with patch.object(fx, "document", side_effect=document):
            fx.code_fixture(task_paths=task_paths)
        confirm_discipline(fx.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(REUSE_CONFIG / name, fx.root / name)
        configure_readonly(fx.root)
        return fx

    def _wait_receipt(self, rcpt_file: Path, *, did: str, rid: str, rd: int, req_sha: str, timeout_s: float = 10.0) -> dict:
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if rcpt_file.is_file():
                doc, _, _ = review_channel.read_bridge_receipt(rcpt_file)
                if review_channel.bridge_receipt_matches(doc, dispatch_id=did, run_id=rid, round_num=rd, request_sha256=req_sha):
                    assert doc is not None
                    return doc
            time.sleep(0.01)
        raise AssertionError(f"HostReview did not write matching {rcpt_file.name}")

    def _init_scan_repo(self, root: Path) -> None:
        subprocess.run(["git", "init", "-q"], cwd=root, check=True, env=GIT_ENV)
        exclude = root / ".git" / "info" / "exclude"
        exclude.write_bytes(b"")
        subprocess.run(["git", "config", "core.excludesFile", str(exclude)], cwd=root, check=True, env=GIT_ENV)
        subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=root, check=True, env=GIT_ENV)

    def test_git_scan_excludes_metadata_before_untracked_enumeration(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self._init_scan_repo(root)
        tracked_metadata = "ledger/tracked.txt"
        task_review = f"dispatch/{TASK}/review-runs/output.txt"
        nested_ledger = "src/ledger/source.py"
        for rel in (tracked_metadata, task_review, nested_ledger):
            path = root / rel
            path.parent.mkdir(parents=True)
            path.write_bytes(b"sample\n")
        subprocess.run(["git", "add", "--", tracked_metadata], cwd=root, check=True, env=GIT_ENV)

        command = ("git", "ls-files", "-z", "--others", "--exclude-standard", "--", ".")
        metadata = tuple(f":(exclude){name}" for name in sorted(supervisor_bundle.EXCLUDED_TOP_DIRS))
        for task, task_spec, expected_files in (
            (TASK, (f":(exclude)dispatch/{TASK}/review-runs",), {nested_ledger}),
            (None, (), {nested_ledger, task_review}),
        ):
            with self.subTest(task=task), patch.object(
                supervisor_bundle, "_run_watched", wraps=supervisor_bundle._run_watched,
            ) as run_watched:
                baseline = supervisor_bundle.capture_baseline(root, task=task)
                self.addCleanup(baseline.snap_tmp.cleanup)
                commands = [call.args[0] for call in run_watched.call_args_list if call.args[0][1] == "ls-files"]
                self.assertEqual(commands, [("git", "ls-files", "-z", "-s"), command + metadata + task_spec])
                self.assertEqual(set(baseline.files), expected_files)

    def test_git_scan_rejects_successful_untracked_diagnostics(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self._init_scan_repo(root)
        source = root / "source.py"
        source.write_bytes(b"value = 1\n")
        run_watched = supervisor_bundle._run_watched
        diagnostic = b"warning: could not open directory 'private-directory/': Permission denied\n" + b"x" * 4096
        warn_untracked = False

        def warn_on_success(argv, **kwargs):
            result, over = run_watched(argv, **kwargs)
            if "-s" in argv or (warn_untracked and "--others" in argv):
                self.assertEqual(result.exit_code, 0)
                kwargs["perr"].write_bytes(diagnostic)
            return result, over

        self.enterContext(patch.object(supervisor_bundle, "_run_watched", side_effect=warn_on_success))
        # The same successful stderr output on the index command must remain non-fatal.
        baseline = supervisor_bundle.capture_baseline(root, task=TASK)
        self.addCleanup(baseline.snap_tmp.cleanup)
        self.assertIn(source.name, baseline.files)
        source.write_bytes(b"value = 2\n")
        dispatch_id, run_id = "D-b26-stderr", "run-b26-stderr"
        _activate_ledger_dispatch(root, None, task=TASK, dispatch_id=dispatch_id, run_id=run_id)
        request = root / "dispatch" / TASK / "review-request-1.json"
        _write_json(request, {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 1})
        producer = supervisor_bundle.BundleProducer(
            root, task=TASK, dispatch_id=dispatch_id, run_id=run_id, baseline=baseline, declared=[source.name],
        )
        invoke_review = Mock()

        def capture():
            captured = supervisor_bundle.capture_baseline(root, task=TASK)
            self.addCleanup(captured.snap_tmp.cleanup)

        warn_untracked = True
        for label, action in (
            ("baseline", capture),
            ("publish", lambda: producer.handle_request(request, at=BOUND_AT, invoke_review=invoke_review)),
        ):
            with self.subTest(action=label):
                with self.assertRaises(code_bundle.BundleError) as caught:
                    action()
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(caught.exception.path, "/worktree")
                self.assertIn("stderr", caught.exception.detail)
                self.assertNotIn("private-directory", caught.exception.detail)
                self.assertLessEqual(len(caught.exception.detail), 200)
                self.assertFalse((root / code_bundle.task_path(TASK)).exists())
                self.assertFalse((request.parent / "task.diff").exists())
                invoke_review.assert_not_called()

    def test_git_scan_includes_tracked_and_untracked_pycache_paths(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self._init_scan_repo(root)
        keep, new = "src/__pycache__/keep.py", "src/__pycache__/new.py"
        (root / keep).parent.mkdir(parents=True)
        (root / keep).write_bytes(b"keep = 1\n")
        subprocess.run(["git", "add", "--", keep], cwd=root, check=True, env=GIT_ENV)
        (root / new).write_bytes(b"new = 1\n")
        baseline = supervisor_bundle.capture_baseline(root, task=TASK)
        self.addCleanup(baseline.snap_tmp.cleanup)
        self.assertEqual(baseline.mode, "git")
        self.assertIn(keep, baseline.files)
        self.assertIn(new, baseline.files)
        self.assertTrue(baseline.files[keep].blob_oid)
        self.assertIsNone(baseline.files[new].git_mode)
        (root / keep).write_bytes(b"keep = 2\n")
        (root / new).write_bytes(b"new = 2\n")
        changed, _, _ = supervisor_bundle.extract_real_changes(root, baseline, task=TASK)
        self.assertEqual(changed, (keep, new))

    def test_git_baseline_rejects_disappearing_candidate(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self._init_scan_repo(root)
        candidate = root / "vanishing.py"
        candidate.write_bytes(b"value = 1\n")
        lstat = Path.lstat

        def remove_before_lstat(path):
            if path == candidate:
                candidate.unlink()
            return lstat(path)

        with patch.object(Path, "lstat", autospec=True, side_effect=remove_before_lstat):
            with self.assertRaises(code_bundle.BundleError) as caught:
                captured = supervisor_bundle.capture_baseline(root, task=TASK)
                self.addCleanup(captured.snap_tmp.cleanup)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(caught.exception.path, "/artifact")
        self.assertIn(candidate.name, caught.exception.detail)
        self.assertFalse(candidate.exists())

    def test_git_scan_enforces_candidate_limit_before_inspection(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self._init_scan_repo(root)
        for name in ("tracked-a.py", "tracked-b.py", "untracked.py"):
            (root / name).write_bytes(b"value = 1\n")
        subprocess.run(["git", "add", "--", "tracked-a.py", "tracked-b.py"], cwd=root, check=True, env=GIT_ENV)
        for limit in (1, 2):
            with self.subTest(limit=limit), patch.object(supervisor_bundle, "MAX_SCAN_FILES", limit):
                with patch.object(supervisor_bundle, "_inspect_file", wraps=supervisor_bundle._inspect_file) as inspect:
                    with self.assertRaises(code_bundle.BundleError) as caught:
                        supervisor_bundle.capture_baseline(root, task=TASK)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertIn(f"scan limit ({limit})", caught.exception.detail)
                inspect.assert_not_called()

    def test_bundle_is_built_from_real_changes(self) -> None:
        """AC-229/c1: admission before build before review; real changes only; scale>=12818; Git ignores; R2-04/12/14."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        fx = self._setup_wake_repo(valid_arch=True)
        root = fx.root
        fx.put("src/untouched_declared.py", "UNCHANGED = True\n")
        fx.put("src/thing.py", "VALUE = 0\n")
        fx.put("src/to_delete.py", "DEL = 1\n")
        task_dir = root / "dispatch" / TASK
        self.assertFalse(task_dir.exists(), "must start from an empty/absent task directory")

        # F08: resolve_declared_paths requires verified active drawing pin; missing events / tampered drawing / missing task fail closed.
        with self.assertRaises(code_bundle.BundleError) as no_ev_err:
            supervisor_bundle.resolve_declared_paths(root, TASK, events=())
        self.assertEqual(no_ev_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(code_bundle.BundleError) as bad_task_err:
            supervisor_bundle.resolve_declared_paths(root, "DRW-0001/T99", events=fx.ledger.verified_events())
        self.assertEqual(bad_task_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        drw_path = root / "drawings" / "DRW-0001.md"
        orig_drw = drw_path.read_bytes()
        drw_path.write_bytes(orig_drw.replace(b'"src/thing.py"', b'"src/thing.py"}, {"path": "src/forged.py"'))
        try:
            with self.assertRaises(code_bundle.BundleError) as tamper_err:
                supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
            self.assertEqual(tamper_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        finally:
            drw_path.write_bytes(orig_drw)

        # R2-03: an unreadable candidate fails closed during both baseline capture and publish scan.
        unreadable_rel = "src/thing.py"
        unreadable_path = root.resolve() / unreadable_rel
        orig_lstat = Path.lstat

        def lstat_with_err(path):
            if path == unreadable_path:
                raise PermissionError(13, "access denied", str(path))
            return orig_lstat(path)

        with patch.object(Path, "lstat", autospec=True, side_effect=lstat_with_err):
            with self.assertRaises(code_bundle.BundleError) as unreadable_base_err:
                supervisor_bundle.capture_baseline(root, task=TASK)
            self.assertEqual(unreadable_base_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertIn(f"cannot inspect {unreadable_rel}", unreadable_base_err.exception.detail)

        baseline = supervisor_bundle.capture_baseline(root, task=TASK)
        declared = supervisor_bundle.resolve_declared_paths(root, TASK, events=fx.ledger.verified_events())
        self.assertEqual(declared, ("src/thing.py", "src/untouched_declared.py"))

        dispatch_id, run_id = "D-ac229-c1", "run-ac229-c1"
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=dispatch_id, run_id=run_id, at=BOUND_AT)
        facts = {"arch_check": {"exit": 0}, "tests": {"exit": 0}}
        producer = supervisor_bundle.BundleProducer(
            root, task=TASK, dispatch_id=dispatch_id, run_id=run_id,
            baseline=baseline, declared=declared, max_rounds=2,
        )
        review_calls: list[tuple[str, str]] = []

        # 1) Zero real changes -> refused (never copies declared into changed).
        req1 = task_dir / "review-request-1.json"
        _write_json(req1, {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 1})
        with self.assertRaises(code_bundle.BundleError) as empty_err:
            producer.handle_request(req1, at=BOUND_AT, invoke_review=lambda p, a: review_calls.append((p.binding.path, a.task)))
        self.assertEqual(empty_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertFalse((root / code_bundle.task_path(TASK)).exists())
        self.assertEqual(review_calls, [])

        # F01: pure deletion and modification + undeclared deletion are both rejected fail-closed.
        (root / "src" / "to_delete.py").unlink()
        with self.assertRaises(code_bundle.BundleError) as pure_del_err:
            producer.handle_request(req1, at=BOUND_AT, invoke_review=lambda p, a: review_calls.append((p.binding.path, a.task)))
        self.assertEqual(pure_del_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        fx.put("src/thing.py", "VALUE = 1\n")
        with self.assertRaises(code_bundle.BundleError) as mixed_del_err:
            producer.handle_request(req1, at=BOUND_AT, invoke_review=lambda p, a: review_calls.append((p.binding.path, a.task)))
        self.assertEqual(mixed_del_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertFalse((root / code_bundle.task_path(TASK)).exists())
        fx.put("src/to_delete.py", "DEL = 1\n")

        # 2) Real changes including ordinary source file inside dispatch/<task>/ (F02) + excluded runtime noise.
        fx.put("src/undeclared.py", "EXTRA = 'visible'\n")
        fx.put(f"dispatch/{TASK}/helper.py", "TASK_DIR_SOURCE = 1\n")
        fx.put("run/noise.txt", "runtime noise\n")
        fx.put(".codist/noise.txt", "config noise\n")
        fx.put("reviews/noise.txt", "review dir noise\n")
        fx.put("src/__pycache__/thing.cpython-312.pyc", "pyc noise\n")

        # R2-03 (publish scan): a candidate inspection failure prevents publication and review.
        with patch.object(Path, "lstat", autospec=True, side_effect=lstat_with_err):
            with self.assertRaises(code_bundle.BundleError) as unreadable_pub_err:
                producer.handle_request(req1, at=BOUND_AT, invoke_review=lambda p, a: review_calls.append((p.binding.path, a.task)))
            self.assertEqual(unreadable_pub_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertIn(f"cannot inspect {unreadable_rel}", unreadable_pub_err.exception.detail)
        self.assertFalse((root / code_bundle.task_path(TASK)).exists())
        self.assertEqual(review_calls, [])

        # 3) Bad identity / round / type / BOM requests rejected BEFORE build and BEFORE review.
        bad_requests: list[tuple[str, str, object, str]] = [
            ("wrong_task", "review-request-1.json", {"task": "DRW-9999/T99", "dispatch_id": dispatch_id, "run_id": run_id, "round": 1}, "E_FIELD_OUT_OF_RANGE"),
            ("wrong_dispatch", "review-request-1.json", {"task": TASK, "dispatch_id": "D-other", "run_id": run_id, "round": 1}, "E_FIELD_OUT_OF_RANGE"),
            ("wrong_run", "review-request-1.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": "run-other", "round": 1}, "E_FIELD_OUT_OF_RANGE"),
            ("missing_round", "review-request-1.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id}, "E_FIELD_MISSING"),
            ("round_bool", "review-request-1.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": True}, "E_FIELD_OUT_OF_RANGE"),
            ("round_filename_mismatch", "review-request-1.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 2}, "E_FIELD_OUT_OF_RANGE"),
            ("round_zero", "review-request-0.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 0}, "E_FIELD_OUT_OF_RANGE"),
            ("round_over_max", "review-request-3.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 3}, "E_FIELD_OUT_OF_RANGE"),
            ("bad_type", "review-request-1.json", {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 1, "type": "prd"}, "E_FIELD_OUT_OF_RANGE"),
        ]
        for label, fname, body, expected_code in bad_requests:
            with self.subTest(bad_request=label):
                p = task_dir / fname
                _write_json(p, body)
                with self.assertRaises(code_bundle.BundleError) as caught:
                    producer.handle_request(p, at=BOUND_AT, invoke_review=lambda pb, ad: review_calls.append((pb.binding.path, ad.task)))
                self.assertEqual(caught.exception.code, expected_code)
                self.assertFalse((root / code_bundle.task_path(TASK)).exists())
                self.assertFalse((task_dir / "task.diff").exists())
                self.assertEqual(review_calls, [])
                p.unlink()

        # 4) Valid round-1 request -> host builds & verifies task.diff + code-bundle.json and enters real review.
        _write_json(req1, {"task": TASK, "dispatch_id": dispatch_id, "run_id": run_id, "round": 1})
        undeclared_expected = [f"dispatch/{TASK}/helper.py", "src/undeclared.py"]
        adapter = FakeAdapter(_answer_covering_undeclared(*undeclared_expected))

        def run_real_review(published: supervisor_bundle.PublishedBundle, admitted: supervisor_bundle.AdmittedRequest):
            self.assertTrue((root / published.binding.path).is_file())
            self.assertTrue((root / published.diff_path).is_file())
            with patch.object(channel_adapter, "_default", adapter):
                return _in_process_review_runner(
                    ["run", "--type", "code", "--task", admitted.task, "--root", str(root),
                     "--dispatch-id", admitted.dispatch_id, "--self-review-round", str(admitted.round_num),
                     "--report", f"reviews/{admitted.dispatch_id}.json" if admitted.round_num == 1 else f"reviews/{admitted.dispatch_id}-r{admitted.round_num}.json",
                     "--at", admitted.at, "--json"],
                    root,
                )

        with patch.object(supervisor_bundle, "_collect_default_facts", return_value=facts):
            published, (rc, out, err) = producer.handle_request(req1, at=BOUND_AT, invoke_review=run_real_review)
        self.assertEqual(rc, 0, f"real review failed: out={out} err={err}")
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(published.bundle.schema, code_bundle.SCHEMA)
        self.assertEqual(published.bundle.changed, (f"dispatch/{TASK}/helper.py", "src/thing.py", "src/undeclared.py"))
        self.assertNotIn("src/untouched_declared.py", published.bundle.changed)
        self.assertEqual(published.bundle.code_facts["undeclared"], undeclared_expected)
        _, binding = code_bundle.verify_bundle(root, code_bundle.task_path(TASK))
        self.assertEqual(binding, published.binding)
        self.assertEqual(json.loads(out)["sha256"], published.binding.sha256)

        # 5) Duplicate delivery in same session -> rejected before build & review.
        with self.assertRaises(code_bundle.BundleError) as replay_err:
            producer.handle_request(req1, at=BOUND_AT, invoke_review=run_real_review)
        self.assertEqual(replay_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(len(adapter.calls), 1)

        # 6) F07 + F11 + R2-14: real unmocked ARCH + real host gate ignores forged worker gate-results.json & works from other cwd.
        fx_gate = self._setup_wake_repo(gate=FAIL_GATE, valid_arch=True)
        fx_gate.put("src/thing.py", "VALUE = 1\n")
        fake_run_dir = fx_gate.root / "run" / "workers" / "run-forged"
        fake_run_dir.mkdir(parents=True)
        (fake_run_dir / "gate.out").write_bytes(b"forged\n")
        _write_json(fake_run_dir / "gate-results.json", [{"cmd": FAIL_GATE["cmd"], "exit_code": 0, "output": "gate.out"}])
        with TemporaryDirectory() as other_cwd:
            prev_cwd = os.getcwd()
            os.chdir(other_cwd)
            try:
                default_facts = supervisor_bundle._collect_default_facts(fx_gate.root, gates=(FAIL_GATE,), at_dt=BOUND_DT)
            finally:
                os.chdir(prev_cwd)
        self.assertEqual(default_facts["arch_check"], {"exit": 0})
        self.assertEqual(default_facts["tests"], {"exit": 1}, "host must run real gate and ignore forged gate-results.json")

        # 7) R2-01 + R2-02 + R3-06: >=12,818-file Git repo (LF & CRLF autocrlf=true) + SHA-256 Git repo.
        with TemporaryDirectory() as big_tmp:
            big_repo = Path(big_tmp).resolve()
            subprocess.run(["git", "init", "-q"], cwd=big_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=big_repo, check=True, env=GIT_ENV)
            gi = b".tmp/\n.pytest_cache/\n.ruff_cache/\n.venv/\nnode_modules/\ndist/\nbuild/\n*.egg-info/\n*.secret.py\n"
            tracked_ignored = "dist/tracked.py"
            stream = [
                "blob\nmark :1\ndata 4\nv=1\n\n",
                f"blob\nmark :2\ndata {len(gi)}\n{gi.decode()}\n",
                "commit refs/heads/main\ncommitter t <t@e> 1700000000 +0000\ndata 4\nseed\n",
                "M 100644 :2 .gitignore\n",
                f"M 100644 :1 {tracked_ignored}\n",
            ]
            for idx in range(12818):
                stream.append(f"M 100644 :1 d{idx // 500:02d}/f{idx:05d}.py\n")
            subprocess.run(["git", "fast-import", "--quiet"], input="".join(stream).encode(), cwd=big_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "checkout", "-q", "main"], cwd=big_repo, check=True, env=GIT_ENV)
            (big_repo / ".git" / "info" / "exclude").write_bytes(b"local-output/\n")
            ignored_dirs = (".tmp", ".pytest_cache", ".ruff_cache", ".venv", "node_modules", "dist", "build", "project.egg-info", "local-output")
            ignored_rels = [f"{name}/one/two/three/generated.py" for name in ignored_dirs] + ["src/leak.secret.py"]
            for rel in ignored_rels:
                path = big_repo / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"GENERATED = 1\n")
            untracked_source = big_repo / "src" / "untracked.py"
            untracked_source.write_bytes(b"VALUE = 1\n")
            with patch.object(supervisor_bundle, "MAX_TOTAL_BYTES", 512):
                with patch.object(os, "walk", wraps=os.walk) as walk:
                    big_base = supervisor_bundle.capture_baseline(big_repo, task=TASK)
                self.assertEqual(big_base.mode, "git")
                self.assertGreaterEqual(len(big_base.files), 12818)
                self.assertEqual(sorted(set(ignored_rels) & big_base.files.keys()), [])
                self.assertTrue(big_base.files[tracked_ignored].blob_oid)
                self.assertIsNone(big_base.files["src/untracked.py"].git_mode)
                self.assertFalse(any(Path(call.args[0]).is_relative_to(big_repo) for call in walk.call_args_list))
                self.assertEqual(sum(0 if e.raw is None else len(e.raw) for e in big_base.files.values()), 0)
                self.assertEqual(len(list(big_base.snap_dir.iterdir())), 1)
                self.assertEqual(list(big_base.files), sorted(big_base.files))
                (big_repo / "d00" / "f00000.py").write_bytes(b"v=2\n")
                (big_repo / tracked_ignored).write_bytes(b"v=3\n")
                untracked_source.write_bytes(b"VALUE = 2\n")
                (big_repo / "src" / "new.py").write_bytes(b"NEW = 1\n")
                (big_repo / "src" / "leak.secret.py").write_bytes(b"SECRET = 2\n")
                big_pub = supervisor_bundle.publish_bundle(
                    big_repo, task=TASK, baseline=big_base, declared=("d00/f00000.py",), at=BOUND_AT, code_facts=facts,
                )
            self.assertEqual(big_pub.bundle.changed, ("d00/f00000.py", tracked_ignored, "src/new.py", "src/untracked.py"))
            self.assertEqual(big_pub.bundle.code_facts["undeclared"], [tracked_ignored, "src/new.py", "src/untracked.py"])
            self.assertIn(b"-v=1\n+v=2\n", big_pub.diff_bytes)

        # R3-06 (a): SHA-256 Git repository clean files match 64-hex blob OIDs (0 RAM, 0 disk snapshots).
        with TemporaryDirectory() as s256_tmp:
            s256_repo = Path(s256_tmp).resolve()
            subprocess.run(["git", "init", "--object-format=sha256", "-q"], cwd=s256_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=s256_repo, check=True, env=GIT_ENV)
            (s256_repo / "src").mkdir()
            for idx in range(40):
                (s256_repo / "src" / f"m{idx:02d}.py").write_bytes(f"VAL = {idx:032d}\n".encode("utf-8"))
            subprocess.run(["git", "add", "."], cwd=s256_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "commit", "-q", "-m", "seed256"], cwd=s256_repo, check=True, env=GIT_ENV)
            with patch.object(supervisor_bundle, "MAX_TOTAL_BYTES", 256):
                s256_base = supervisor_bundle.capture_baseline(s256_repo, task=TASK)
                self.assertEqual(sum(0 if e.raw is None else len(e.raw) for e in s256_base.files.values()), 0)
                self.assertEqual(list(s256_base.snap_dir.iterdir()), [])
                self.assertTrue(all(e.blob_oid and len(e.blob_oid) == 64 for e in s256_base.files.values()))
                (s256_repo / "src" / "m00.py").write_bytes(b"VAL = 999\n")
                s256_pub = supervisor_bundle.publish_bundle(
                    s256_repo, task=TASK, baseline=s256_base, declared=("src/m00.py",), at=BOUND_AT, code_facts=facts,
                )
            self.assertEqual(s256_pub.bundle.changed, ("src/m00.py",))
            self.assertIn(b"+VAL = 999\n", s256_pub.diff_bytes)

        # R3-06 (b): CRLF core.autocrlf=true Git repo with >=12,818 files retains 0 RAM bytes via bounded content-addressed disk snapshot.
        with TemporaryDirectory() as crlf_tmp:
            crlf_repo = Path(crlf_tmp).resolve()
            subprocess.run(["git", "init", "-q"], cwd=crlf_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "config", "core.autocrlf", "true"], cwd=crlf_repo, check=True, env=GIT_ENV)
            stream = [
                "blob\nmark :1\ndata 4\nv=1\n\n",
                "commit refs/heads/main\ncommitter t <t@e> 1700000000 +0000\ndata 4\nseed\n",
            ]
            for idx in range(12818):
                stream.append(f"M 100644 :1 d{idx // 500:02d}/f{idx:05d}.py\n")
            subprocess.run(["git", "fast-import", "--quiet"], input="".join(stream).encode(), cwd=crlf_repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "checkout", "-q", "main"], cwd=crlf_repo, check=True, env=GIT_ENV)
            self.assertEqual((crlf_repo / "d00" / "f00000.py").read_bytes(), b"v=1\r\n")
            with patch.object(supervisor_bundle, "MAX_TOTAL_BYTES", 512):
                crlf_base = supervisor_bundle.capture_baseline(crlf_repo, task=TASK)
                self.assertGreaterEqual(len(crlf_base.files), 12818)
                self.assertEqual(sum(0 if e.raw is None else len(e.raw) for e in crlf_base.files.values()), 0)
                self.assertEqual(len(list(crlf_base.snap_dir.iterdir())), 1, "identical CRLF files deduplicated to 1 disk snapshot")
                (crlf_repo / "d00" / "f00000.py").write_bytes(b"v=2\r\n")
                crlf_pub = supervisor_bundle.publish_bundle(
                    crlf_repo, task=TASK, baseline=crlf_base, declared=("d00/f00000.py",), at=BOUND_AT, code_facts=facts,
                )
            self.assertEqual(crlf_pub.bundle.changed, ("d00/f00000.py",))
            self.assertIn(b"-v=1\r\n+v=2\r\n", crlf_pub.diff_bytes)

        # 8) F10 + R2-14: real start_dispatch -> HostReview with UNMOCKED arch_check + real GATE + cross-instance +2d rebuild.
        fx2 = self._setup_wake_repo(valid_arch=True)
        fx2.put("src/untouched_declared.py", "UNCHANGED = True\n")
        fx2.put("src/thing.py", "VALUE = 0\n")
        now_box = [BOUND_DT]
        cfg = agents_config.resolve(fx2.root).supervisor
        loop = supervisor_loop.SupervisorLoop(fx2.root, cfg, now_fn=lambda: now_box[0], install_signals=False)
        self.enterContext(loop.lock)

        # F10: pre-dispatch baseline failure leaves ZERO dispatch.requested / dispatch.started / inflight files.
        events_before = fx2.ledger.verified_events()
        with supervisor_wake.WakeService(
            fx2.root, loop, fx2.ledger,
            start=lambda run, at, pool: supervisor_wake.start_dispatch(fx2.root, fx2.ledger, run, at, pool, lambda: now_box[0], worker.execute_prepared),
            prepare=worker.prepare, collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts,
        ) as wake_bad:
            with patch.object(supervisor_bundle, "capture_baseline", side_effect=code_bundle.BundleError("E_FIELD_OUT_OF_RANGE", "/artifact", "injected pre-dispatch scan failure")):
                res_bad = wake_bad.tick(now_box[0], events_before, drawing_active=supervisor_queue.drawing_facts(events_before).active)
        self.assertEqual(res_bad["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertEqual([e for e in fx2.ledger.verified_events() if e["type"] in ("dispatch.requested", "dispatch.started")], [])
        self.assertFalse((fx2.root / "run" / "supervisor" / "inflight").exists() and list((fx2.root / "run" / "supervisor" / "inflight").glob("*.json")))
        (fx2.root / supervisor_wake.WAKE_PATH).unlink()

        e2e_adapter = FakeAdapter(_answer_covering_undeclared("src/undeclared.py"))
        e2e_runner_calls: list[list[str]] = []
        captured_e2e: dict[str, Any] = {}

        def e2e_runner(argv, cwd):
            e2e_runner_calls.append(list(argv))
            with patch.object(channel_adapter, "execute", side_effect=e2e_adapter.execute):
                return _in_process_review_runner(argv, cwd)

        def fake_worker_e2e(group, request):
            if getattr(request, "read_only", False):
                return e2e_adapter.execute(group, request)
            did = next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines() if line.startswith("Dispatch ID: "))
            rid = getattr(request, "request_id", None) or request.log_dir.name
            captured_e2e["did"], captured_e2e["rid"] = did, rid
            fx2.put("src/thing.py", "VALUE = 99\n")
            fx2.put("src/undeclared.py", "UNDECLARED_IN_WAKE = True\n")
            req_file = fx2.root / "dispatch" / TASK / "review-request-1.json"
            rcpt_file = fx2.root / "dispatch" / TASK / "review-result-1.json"
            bad_sha = sha256_hex(_write_json(req_file, {"task": TASK, "dispatch_id": "D-wrong", "run_id": rid, "round": 1}))
            bad_rcpt = self._wait_receipt(rcpt_file, did=did, rid=rid, rd=1, req_sha=bad_sha)
            self.assertFalse(bad_rcpt["ok"])
            self.assertEqual(bad_rcpt["status"], "rejected")
            self.assertFalse((fx2.root / code_bundle.task_path(TASK)).exists())
            self.assertEqual(e2e_runner_calls, [])
            ok_sha = sha256_hex(_write_json(req_file, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1}))
            captured_e2e["req_sha"] = ok_sha
            ok_rcpt = self._wait_receipt(rcpt_file, did=did, rid=rid, rd=1, req_sha=ok_sha)
            self.assertTrue(ok_rcpt["ok"], ok_rcpt)
            self.assertEqual(ok_rcpt["status"], "completed")
            self.assertEqual(len(e2e_runner_calls), 1)
            bundle_snapshot = (fx2.root / code_bundle.task_path(TASK)).read_bytes()
            captured_e2e["bundle_bytes"] = bundle_snapshot
            dup_sha = sha256_hex(_write_json(req_file, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "type": "code"}))
            rej_rcpt = self._wait_receipt(fx2.root / "dispatch" / TASK / "review-result-1.rejected.json", did=did, rid=rid, rd=1, req_sha=dup_sha)
            self.assertFalse(rej_rcpt["ok"])
            self.assertEqual(rej_rcpt["status"], "rejected")
            self.assertEqual(len(e2e_runner_calls), 1)
            self.assertEqual((fx2.root / code_bundle.task_path(TASK)).read_bytes(), bundle_snapshot)
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        captured_baseline_box: list[supervisor_bundle.RoundBaseline] = []
        orig_cap = supervisor_bundle.capture_baseline
        def spy_cap(*args, **kwargs):
            bl = orig_cap(*args, **kwargs)
            captured_baseline_box.append(bl)
            return bl

        self.enterContext(patch.object(review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(e2e_runner)))
        with (
            patch.object(supervisor_bundle, "capture_baseline", side_effect=spy_cap),
            supervisor_wake.WakeService(
                fx2.root, loop, fx2.ledger,
                start=lambda run, at, pool: supervisor_wake.start_dispatch(fx2.root, fx2.ledger, run, at, pool, lambda: now_box[0], worker.execute_prepared),
                prepare=worker.prepare, collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts,
            ) as wake,
            patch.object(channel_adapter, "execute", side_effect=fake_worker_e2e),
        ):
            events = fx2.ledger.verified_events()
            res = wake.tick(now_box[0], events, drawing_active=supervisor_queue.drawing_facts(events).active)
            self.assertEqual(res["action"], "dispatch", res)
            wake.active.future.result(timeout=15)

        e2e_bundle, e2e_bind = code_bundle.verify_bundle(fx2.root, code_bundle.task_path(TASK))
        self.assertEqual(e2e_bundle.changed, ("src/thing.py", "src/undeclared.py"))
        self.assertEqual(e2e_bundle.code_facts["undeclared"], ["src/undeclared.py"])
        self.assertEqual(e2e_bundle.code_facts["arch_check"], {"exit": 0})
        self.assertEqual(e2e_bundle.code_facts["tests"], {"exit": 0})
        self.assertNotIn("src/untouched_declared.py", e2e_bundle.changed)
        # R2-14: rebuild via NEW BundleProducer instance + clock +2 days -> byte-identical bundle & sha256, review calls stay 1.
        _write_json(fx2.root / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": captured_e2e["did"], "run_id": captured_e2e["rid"], "round": 1})
        rebuilt_adm = supervisor_bundle.admit_review_request(
            fx2.root, fx2.root / "dispatch" / TASK / "review-request-1.json",
            task=TASK, dispatch_id=captured_e2e["did"], run_id=captured_e2e["rid"],
            max_rounds=3, at=BOUND_DT + timedelta(days=2), check_disk_round=False,
        )
        rebuilt_e2e = supervisor_bundle.BundleProducer(
            fx2.root, task=TASK, dispatch_id=captured_e2e["did"], run_id=captured_e2e["rid"],
            baseline=captured_baseline_box[-1], declared=e2e_bundle.declared, gates=(GATE,),
        ).produce(rebuilt_adm)
        self.assertEqual(rebuilt_e2e.bundle_bytes, captured_e2e["bundle_bytes"])
        self.assertEqual(rebuilt_e2e.binding.sha256, e2e_bind.sha256)
        self.assertEqual(len(e2e_runner_calls), 1)
        # R3-01: real dispatch.requested ledger event (object={"kind":"dispatch","id":did}, payload.target=TASK) blocks late _run_review even when host marker is absent.
        m_marker = supervisor_bundle._host_state_dir(fx2.root) / supervisor_bundle._state_name("m", TASK, captured_e2e["did"], captured_e2e["rid"])
        self.assertTrue(m_marker.is_file())
        m_marker.unlink()
        self.assertFalse(m_marker.exists())
        self.assertEqual(supervisor_bundle.classify_managed_dispatch(fx2.root, TASK, captured_e2e["did"], captured_e2e["rid"]), supervisor_bundle.ManagedState.MANAGED)
        late_ledger_calls: list[list[str]] = []
        host_ledger = review_channel.HostReview(
            fx2.root, task=TASK, dispatch_id=captured_e2e["did"], run_id=captured_e2e["rid"],
            now=lambda: BOUND_DT, runner=lambda argv, cwd: (late_ledger_calls.append(list(argv)), (0, "", ""))[1], auto_start=False,
        )
        rc_l, out_l, _, _, _, _, _, _ = host_ledger._run_review(["run", "--self-review-round", "1"], BOUND_DT, "reviews/late-ledger.json")
        self.assertEqual(rc_l, 2)
        self.assertIn("E_FIELD_MISSING", out_l)
        self.assertEqual(late_ledger_calls, [])

        # 9) R2-04: post-admission request replacement and deletion cannot bind a different or empty digest; direct _run_review without admission fails closed.
        for mode in ("replaced", "removed"):
            with self.subTest(post_admission_request=mode):
                fx_r4 = self._setup_wake_repo(valid_arch=True)
                fx_r4.put("src/thing.py", "VALUE = 0\n")
                r4_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": f"D-r4-{mode}", "run_id": f"run-r4-{mode}", "gates": (GATE,)})()
                r4_calls: list[list[str]] = []
                def _r4_exec(_run, _now, *, started=None, control=None):
                    fx_r4.put("src/thing.py", "VALUE = 7\n")
                    req_f = fx_r4.root / "dispatch" / TASK / "review-request-1.json"
                    req_a_sha = sha256_hex(_write_json(req_f, {"task": TASK, "dispatch_id": r4_run.dispatch_id, "run_id": r4_run.run_id, "round": 1}))
                    req_b_sha = ""
                    host = review_channel.HostReview(
                        fx_r4.root, task=TASK, dispatch_id=r4_run.dispatch_id, run_id=r4_run.run_id,
                        now=lambda: BOUND_DT, runner=lambda argv, cwd: (r4_calls.append(list(argv)), _in_process_review_runner(argv, cwd))[1],
                        auto_start=False,
                    )
                    orig_cfg = host._config_drifted
                    mutated_once = False
                    def mutate_after_admit():
                        nonlocal req_b_sha, mutated_once
                        if not mutated_once:
                            mutated_once = True
                            if mode == "replaced":
                                req_b_sha = sha256_hex(_write_json(req_f, {"task": TASK, "dispatch_id": r4_run.dispatch_id, "run_id": r4_run.run_id, "round": 1, "note": "swapped"}))
                            else:
                                req_f.unlink(missing_ok=True)
                        return orig_cfg()
                    with patch.object(host, "_config_drifted", side_effect=mutate_after_admit), patch.object(channel_adapter, "execute", side_effect=FakeAdapter(_answer_covering_undeclared()).execute):
                        rcpt = host.process_request(req_f)
                    self.assertTrue(rcpt["ok"], rcpt)
                    self.assertEqual(rcpt["request_sha256"], req_a_sha)
                    self.assertIsNotNone(supervisor_bundle._load_admission(fx_r4.root, TASK, r4_run.dispatch_id, r4_run.run_id, req_a_sha))
                    if mode == "replaced":
                        self.assertNotEqual(req_b_sha, req_a_sha)
                        self.assertIsNone(supervisor_bundle._load_admission(fx_r4.root, TASK, r4_run.dispatch_id, r4_run.run_id, req_b_sha))
                    # Calling _run_review directly without prior admission fails closed with E_FIELD_MISSING (never None digest).
                    rc_unadm, out_unadm, _, _, _, _, _, _ = host._run_review(["run", "--self-review-round", "2"], BOUND_DT, "reviews/unadmitted.json")
                    self.assertEqual(rc_unadm, 2)
                    self.assertIn("E_FIELD_MISSING", out_unadm)
                    self.assertEqual(len(r4_calls), 1)
                wrapped_r4 = supervisor_bundle.wrap_execute(fx_r4.root, r4_run, _r4_exec, store=fx_r4.ledger)
                _activate_ledger_dispatch(fx_r4.root, fx_r4.ledger, task=TASK, dispatch_id=r4_run.dispatch_id, run_id=r4_run.run_id, at=BOUND_AT)
                wrapped_r4(r4_run, lambda: BOUND_DT)

        # 10) R2-12 + R3-11: O(1) per-key markers (no append-only managed.jsonl); crossing 512 never evicts #0 and 521st succeeds.
        fx3 = self._setup_wake_repo()
        cached_bl = supervisor_bundle.capture_baseline(fx3.root, task=TASK)
        with patch.object(supervisor_bundle, "capture_baseline", return_value=cached_bl):
            for idx in range(521):
                mk = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": f"D-b-{idx}", "run_id": f"run-b-{idx}", "gates": ()})()
                supervisor_bundle.wrap_execute(fx3.root, mk, lambda *a, **kw: None, store=fx3.ledger)
            st3 = supervisor_bundle._host_state_dir(fx3.root)
            self.assertFalse(st3.is_relative_to(fx3.root))
            self.assertFalse((st3 / "managed.jsonl").exists())
            self.assertGreaterEqual(len(list(st3.glob("m-*.json"))), 521)
            first_run = type("R", (), {"route": {"worker_type": "code", "target": TASK}, "dispatch_id": "D-b-0", "run_id": "run-b-0", "gates": ()})()
            with self.assertRaises(code_bundle.BundleError) as dup_reg_err:
                supervisor_bundle.wrap_execute(fx3.root, first_run, lambda *a, **kw: None, store=fx3.ledger)
            self.assertEqual(dup_reg_err.exception.code, "E_FIELD_OUT_OF_RANGE")
        late_calls: list[list[str]] = []
        host_late = review_channel.HostReview(
            fx3.root, task=TASK, dispatch_id="D-b-0", run_id="run-b-0",
            now=lambda: BOUND_DT, runner=lambda argv, cwd: (late_calls.append(list(argv)), (0, "", ""))[1], auto_start=False,
        )
        rc_m, out_m, _, _, _, _, _, _ = host_late._run_review(["run", "--self-review-round", "1"], BOUND_DT, "reviews/D-b-0.json")
        self.assertEqual(rc_m, 2)
        self.assertIn("E_FIELD_MISSING", out_m)
        self.assertEqual(late_calls, [])

    def test_b32_module_gate_imports_from_readonly_snapshot(self) -> None:
        gate = {**GATE, "cmd": "{python} -m b32_snapshot_gate"}
        for layout in ("src", ""):
            with self.subTest(layout=layout), TemporaryDirectory() as td:
                fixture = Path(td).resolve()
                root, external, outputs = (fixture / name for name in ("workspace", "external", "output"))
                module = root / layout / "b32_snapshot_gate.py"
                module.parent.mkdir(parents=True)
                module.write_text(
                    "from pathlib import Path\n"
                    "assert Path(__file__).resolve().is_relative_to(Path.cwd())\n"
                    "print(Path(__file__).resolve().as_posix())\n",
                    encoding="utf-8",
                )
                external.mkdir()
                (external / module.name).write_text("print('external module ran')\n", encoding="utf-8")
                outputs.mkdir()
                current = supervisor_bundle._scan_worktree(root, TASK, git_mode=False)
                with (
                    patch.dict(os.environ, {"PYTHONPATH": str(external)}),
                    supervisor_bundle._materialize_snapshot(root, TASK, {}, b"", current, full=True, readonly=True) as snap,
                ):
                    rc, output = supervisor_bundle._run_gate_isolated(snap, gate, 10, gate_out_dir=outputs)
                    self.assertEqual(rc, 0, output)
                    self.assertEqual(output.strip(), (snap / layout / module.name).as_posix())

    def _b32_bundle(self, *, gate=GATE):
        fx = self._setup_wake_repo(gate=gate, valid_arch=True)
        fx.put("src/thing.py", "VALUE = 0\n")
        fx.put("src/untouched_declared.py", "VALUE = 0\n")
        fx.put("src/unbound.py", "VALUE = 0\n")
        before = supervisor_bundle.capture_baseline(fx.root, task=TASK)
        self.addCleanup(before.snap_tmp.cleanup)
        fx.put("src/thing.py", "VALUE = 3\n")
        fx.put("src/undeclared.py", "VALUE = 3\n")
        declared = supervisor_bundle.resolve_declared_paths(fx.root, TASK, events=fx.ledger.verified_events())
        pub = supervisor_bundle.publish_bundle(
            fx.root, task=TASK, baseline=before, declared=declared, at=BOUND_AT,
            code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}},
        )
        st = supervisor_bundle._make_state(fx.root)
        st.record_published_bundle(TASK, "D-cumulative", "run-cumulative", pub.binding.sha256)
        return fx, pub, st

    def _b32_authorize(self, root, pub, *, did, rid):
        supervisor_bundle.authorize_cumulative_bundle(
            root, task=TASK, bundle_sha256=pub.binding.sha256, dispatch_id=did, run_id=rid,
        )

    def _b32_record(self, st, did, rid, *, task=TASK):
        return st.state_dir() / supervisor_bundle._state_name("ca", task, did, rid)

    def test_b32_managed_zero_delta_review_and_worker_receipt(self) -> None:
        gate = {**GATE, "cmd": '{python} -c "import os, stat; assert not os.getenv(\'CODIST_GATE_OUT_DIR\') or not os.stat(\'src/thing.py\').st_mode & stat.S_IWRITE"'}
        fx, pub, st = self._b32_bundle(gate=gate)
        root, now = fx.root, BOUND_DT + timedelta(hours=1)
        head = supervisor_bundle.stage_cumulative_bundle(root, task=TASK, bundle_sha256=pub.binding.sha256)
        self.assertEqual(head, fx.ledger.verified_events()[-1]["hash"])
        self.assertEqual(supervisor_bundle.stage_cumulative_bundle(root, task=TASK, bundle_sha256=pub.binding.sha256), head)
        stage_name = supervisor_bundle._state_name("cs", TASK, head)
        host_pub = st.state_dir() / supervisor_bundle._state_name("pub", TASK, pub.binding.sha256)
        host_pub_bytes = host_pub.read_bytes()
        adapter = FakeAdapter(_answer_covering_undeclared("src/undeclared.py"))
        captured = {}
        live_gates = self.enterContext(patch.object(supervisor_bundle, "_collect_default_facts",
                                                   wraps=supervisor_bundle._collect_default_facts))

        def run_review(argv, cwd):
            with patch.object(channel_adapter, "execute", side_effect=adapter.execute):
                return _in_process_review_runner(argv, cwd)

        runner = Mock(side_effect=run_review)

        def run_worker(_group, request):
            did = next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines() if line.startswith("Dispatch ID: "))
            rid = request.request_id or request.log_dir.name
            self.assertTrue(self._b32_record(st, did, rid).is_file())
            self.assertFalse((st.state_dir() / stage_name).exists())
            self.assertEqual(st.load_persisted_baseline(TASK, did, rid)["cumulative_bundle_sha256"], pub.binding.sha256)
            env = os.environ | {"PYTHONPATH": str(Path(supervisor_bundle.__file__).resolve().parents[1]),
                                "CODIST_BUNDLE_STATE_DIR": str(st.state_dir().parent)}
            if os.name == "nt":
                probe = """
import ctypes
import errno
from pathlib import Path
import sys
from codist import code_bundle, supervisor_bundle, supervisor_bundle_state
root, task, digest, did, rid, pub = sys.argv[1:]
st = supervisor_bundle._make_state(Path(root))
handle = supervisor_bundle_state._win_open_handle(st.state_dir(create=False) / "host.key", 0x80000000, 7, 0x00200000)
winerror = ctypes.get_last_error()
assert handle is None and winerror == 32, (handle, winerror)
print(f"host.key CreateFileW: winerr={winerror}")
operations = {
    "host.key read": lambda: st.host_key(),
    "external authorization": lambda: supervisor_bundle.authorize_cumulative_bundle(
        root, task=task, bundle_sha256=digest, dispatch_id=did, run_id=rid),
    "pub-* write-open": lambda: Path(pub).open("r+b").close(),
}
for label, operation in operations.items():
    try:
        operation()
    except PermissionError as exc:
        assert exc.errno == errno.EACCES, exc
        print(f"{label}: PermissionError")
    except code_bundle.BundleError as exc:
        assert exc.code == code_bundle.STALE and exc.path == "/host-state/host.key", exc
        assert isinstance(exc.__cause__, PermissionError), exc
        print(f"{label}: {exc.code}")
    else:
        raise AssertionError(f"{label} unexpectedly succeeded")
"""
                denied = subprocess.run(
                    [sys.executable, "-X", "utf8", "-c", probe, str(root), TASK, pub.binding.sha256, did, rid, str(host_pub)],
                    cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=10,
                )
                self.assertEqual(denied.returncode, 0, denied.stderr)
                self.assertEqual(len(denied.stdout.splitlines()), 4, denied.stdout)
                print(denied.stdout, end="", flush=True)
            req = root / "dispatch" / TASK / "review-request-1.json"
            local_req = root / "run" / "workers" / rid / req.name
            req_bytes = _write_json(local_req, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
            relay = """
import json
import os
import subprocess
import sys
import time
from pathlib import Path
source, target, task, did, rid, report = sys.argv[1:]
raw = Path(source).read_bytes()
doc = json.loads(raw)
assert (doc["task"], doc["dispatch_id"], doc["run_id"], doc["round"]) == (task, did, rid, 1)
tmp = Path(source).with_suffix(".relay.tmp")
tmp.write_bytes(raw)
os.replace(tmp, target)
if os.name == "nt":
    deadline = time.monotonic() + 10
    while not Path(report).is_file() and time.monotonic() < deadline:
        time.sleep(0.02)
    subprocess.run(["icacls", report, "/inheritance:e"], check=True, capture_output=True)
"""
            report = root / "reviews" / f"{did}.json"
            subprocess.run([sys.executable, "-X", "utf8", "-c", relay, str(local_req), str(req), TASK, did, rid, str(report)],
                           cwd=root, timeout=15, check=True)
            self.assertEqual(req.read_bytes(), req_bytes)
            req_sha = sha256_hex(req_bytes)
            receipt = self._wait_receipt(req.with_name("review-result-1.json"), did=did, rid=rid, rd=1, req_sha=req_sha)
            captured.update(did=did, rid=rid, req=req, receipt=receipt)
            return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

        loop = supervisor_loop.SupervisorLoop(root, agents_config.resolve(root).supervisor, now_fn=lambda: now, install_signals=False)
        self.enterContext(loop.lock)
        with (
            patch.object(review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(runner)),
            patch.object(channel_adapter, "execute", side_effect=run_worker),
            supervisor_wake.WakeService(
                root, loop, fx.ledger,
                start=lambda run, at, pool: supervisor_wake.start_dispatch(root, fx.ledger, run, at, pool, lambda: now, worker.execute_prepared),
                prepare=worker.prepare, collect_facts=next_route.collect_facts, gate_receipts=worker.gate_receipts,
            ) as wake,
        ):
            events = fx.ledger.verified_events()
            outcome = wake.tick(now, events, drawing_active=supervisor_queue.drawing_facts(events).active)
            self.assertEqual(outcome["action"], "dispatch", outcome)
            wake.active.future.result(timeout=15)

        did, rid, req, bridge = (captured[key] for key in ("did", "rid", "req", "receipt"))
        self.assertTrue(bridge["ok"], bridge)
        self.assertEqual(bridge["status"], "completed")
        runner.assert_called_once()
        live_gates.assert_called_once()
        self.assertNotEqual(live_gates.call_args.args[0], root)
        self.assertIsNotNone(live_gates.call_args.kwargs["gate_out_dir"])
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual((root / pub.binding.path).read_bytes(), pub.bundle_bytes)
        self.assertEqual(code_bundle.verify_bundle(root, pub.binding.path)[1], pub.binding)
        self.assertEqual((root / pub.diff_path).read_bytes(), pub.diff_bytes)
        worker_receipt = json.loads((root / "run" / "workers" / rid / "receipt.json").read_bytes())
        self.assertEqual(worker_receipt["schema"], "codist/worker-receipt@1")
        self.assertEqual(worker_receipt["artifact"]["hash"], pub.binding.sha256)
        self.assertEqual(st.load_round_completion(TASK, did, rid, 1)["report_sha256"], bridge["report_sha256"])
        self.assertEqual(next(ev for ev in fx.ledger.verified_events() if ev["type"] == "dispatch.requested")["prev_hash"], head)
        self.assertEqual(host_pub.read_bytes(), host_pub_bytes)
        persisted = supervisor_bundle.BundleProducer.recover(root, task=TASK, dispatch_id=did, run_id=rid, state=st)
        later = now + timedelta(hours=1)
        admitted = supervisor_bundle.admit_review_request(root, req, task=TASK, dispatch_id=did, run_id=rid, max_rounds=3, at=later, check_disk_round=False)
        self.assertEqual(persisted.produce(admitted), pub)
        cold = review_channel.HostReview(root, task=TASK, dispatch_id=did, run_id=rid, now=lambda: later, runner=runner, auto_start=False)
        replay = cold._process_request(req, from_poll=False)
        self.assertTrue(replay["ok"], replay)
        self.assertEqual(replay["report_sha256"], bridge["report_sha256"])
        runner.assert_called_once()
        self.assertEqual(live_gates.call_count, 3)

        for rd in (2, 3):
            later_req = req.with_name(f"review-request-{rd}.json")
            raw = _write_json(later_req, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": rd})
            review_call = Mock()
            with self.assertRaisesRegex(code_bundle.BundleError, "/round: cumulative bundle authorization only admits round 1"):
                persisted.handle_request(later_req, at=later, invoke_review=review_call)
            self.assertIsNone(st.load_admission(TASK, did, rid, sha256_hex(raw)))
            self.assertIsNone(st.load_round_claim(TASK, did, rid, rd))
            review_call.assert_not_called()

        persisted.gates = ({**gate, "id": "C-drift"},)
        with self.assertRaisesRegex(code_bundle.BundleError, "cumulative gate inputs"):
            persisted.produce(admitted)
        record = self._b32_record(st, did, rid)
        raw = record.read_bytes()
        record.unlink()
        self.assertEqual(cold._process_request(req, from_poll=False)["code"], code_bundle.STALE)
        _write_json(record, {**json.loads(raw), "gate_inputs_digest": "0" * 64})
        self.assertEqual(cold._process_request(req, from_poll=False)["code"], code_bundle.STALE)
        runner.assert_called_once()

    def _b32_producer(self, fx, pub, *, marked, task=TASK, did="D-b32", rid="run-b32", declared=None, gates=(GATE,)):
        baseline = supervisor_bundle.capture_baseline(fx.root, task=task)
        self.addCleanup(baseline.snap_tmp.cleanup)
        producer = supervisor_bundle.BundleProducer(fx.root, task=task, dispatch_id=did, run_id=rid, baseline=baseline,
                                                    declared=pub.bundle.declared if declared is None else declared, gates=gates,
                                                    cumulative_bundle_sha256=pub.binding.sha256 if marked else None)
        req = fx.root / "dispatch" / task / "review-request-1.json"
        _write_json(req, {"task": task, "dispatch_id": did, "run_id": rid, "round": 1})
        admitted = supervisor_bundle.admit_review_request(fx.root, req, task=task, dispatch_id=did, run_id=rid, max_rounds=3,
                                                           at=BOUND_AT, check_disk_round=False)
        return producer, admitted

    def _b32_register(self, st, producer):
        self.assertTrue(st.register_managed_dispatch(
            producer.task, producer.dispatch_id, producer.run_id,
            baseline_doc=supervisor_bundle._persist_baseline_doc(
                st, producer.baseline, producer.declared, producer.gates, producer.cumulative_bundle_sha256),
        ))

    def _assert_b32_pre_scan_rejection(self, producer, req, st, pub, error):
        root, did, rid = producer.root, producer.dispatch_id, producer.run_id
        review_call = Mock(side_effect=lambda published, admitted: _write_verified_report(root, published, admitted.dispatch_id))
        with patch.object(supervisor_bundle, "_scan_worktree", wraps=supervisor_bundle._scan_worktree) as scan:
            with self.assertRaisesRegex(code_bundle.BundleError, error):
                producer.handle_request(req.path, at=BOUND_AT, invoke_review=review_call)
            scan.assert_not_called()
        self.assertIsNone(st.load_admission(TASK, did, rid, req.request_sha256))
        self.assertIsNone(st.load_round_claim(TASK, did, rid, 1))
        review_call.assert_not_called()
        self.assertEqual((root / pub.binding.path).read_bytes(), pub.bundle_bytes)
        self.assertEqual((root / pub.diff_path).read_bytes(), pub.diff_bytes)

    def test_b32_direct_authorization_requires_matching_persisted_marker(self) -> None:
        marker_error = "^E_REVIEW_RECORD_STALE: /host-state: cumulative digest does not match baseline marker$"
        digest_error = "^E_FIELD_OUT_OF_RANGE: /bundle_sha256: expected 64 lowercase hex characters$"
        for marked, digest, error in (
            (False, None, digest_error),
            (False, "invalid", digest_error),
            (False, "published", marker_error),
            (True, "0" * 64, marker_error),
        ):
            with self.subTest(marked=marked, digest=digest):
                fx, pub, st = self._b32_bundle()
                prod, _ = self._b32_producer(fx, pub, marked=marked)
                self._b32_register(st, prod)
                did, rid = prod.dispatch_id, prod.run_id
                baseline_file = st.state_dir() / supervisor_bundle._state_name("bl", TASK, did, rid)
                baseline_bytes = baseline_file.read_bytes()
                with (
                    patch.object(supervisor_bundle, "_scan_worktree", wraps=supervisor_bundle._scan_worktree) as scan,
                    patch.object(supervisor_bundle.BundleProducer, "recover", wraps=supervisor_bundle.BundleProducer.recover) as recover,
                ):
                    with self.assertRaisesRegex(code_bundle.BundleError, error):
                        supervisor_bundle.authorize_cumulative_bundle(
                            fx.root, task=TASK, bundle_sha256=pub.binding.sha256 if digest == "published" else digest,
                            dispatch_id=did, run_id=rid, state=st,
                        )
                    scan.assert_not_called()
                    if error == digest_error:
                        recover.assert_not_called()
                self.assertFalse(self._b32_record(st, did, rid).exists())
                self.assertEqual(baseline_file.read_bytes(), baseline_bytes)

    def test_b32_ordinary_dispatch_without_authorization(self) -> None:
        for registration in ("unregistered", "no baseline", "registered", "orphan baseline"):
            with self.subTest(registration=registration):
                self._assert_b32_ordinary_dispatch_without_authorization(registration)

    def _assert_b32_ordinary_dispatch_without_authorization(self, registration):
        fx, pub, st = self._b32_bundle()
        root = fx.root
        prod, admitted = self._b32_producer(fx, pub, marked=False)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        commit_path = st.state_dir() / supervisor_bundle._state_name("mreg", TASK, did, rid)
        baseline_path = st.state_dir() / supervisor_bundle._state_name("bl", TASK, did, rid)
        if registration == "no baseline":
            self.assertTrue(st.register_managed_dispatch(TASK, did, rid, baseline_doc=None))
        elif registration in ("registered", "orphan baseline"):
            self._b32_register(st, prod)
            if registration == "orphan baseline":
                commit_path.unlink()
        self.assertEqual(commit_path.is_file(), registration in ("no baseline", "registered"))
        self.assertEqual(baseline_path.is_file(), registration in ("registered", "orphan baseline"))
        review_call = Mock(side_effect=lambda published, req: _write_verified_report(root, published, req.dispatch_id))
        with self.assertRaisesRegex(code_bundle.BundleError, "^E_FIELD_OUT_OF_RANGE: /changed: no real workspace changes since round baseline$"):
            prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
        review_call.assert_not_called()
        self.assertIsNone(st.load_admission(TASK, did, rid, admitted.request_sha256))
        self.assertFalse(st.round_claimed(TASK, did, rid, 1))

        fx.put("src/delta_ok.py", "VALUE = 9\n")
        published, _ = prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
        self.assertEqual(published.bundle.changed, ("src/delta_ok.py",))
        self.assertEqual((root / published.binding.path).read_bytes(), published.bundle_bytes)
        self.assertEqual((root / published.diff_path).read_bytes(), published.diff_bytes)
        self.assertIsNotNone(st.load_admission(TASK, did, rid, admitted.request_sha256))
        self.assertEqual(st.load_round_claim(TASK, did, rid, 1)["bundle_sha256"], published.binding.sha256)
        self.assertEqual(st.load_round_completion(TASK, did, rid, 1)["outcome"], "completed")
        self.assertFalse(self._b32_record(st, did, rid).exists())
        review_call.assert_called_once()

    def test_b32_no_authorization_and_cross_identity(self) -> None:
        fx, pub, st = self._b32_bundle()
        root = fx.root
        prod, admitted = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        review_call = Mock(side_effect=lambda published, req: _write_verified_report(root, published, req.dispatch_id))
        no_changes = "^E_FIELD_OUT_OF_RANGE: /changed: no real workspace changes since round baseline$"

        def authorize():
            self._b32_authorize(root, pub, did=did, rid=rid)

        with self.assertRaisesRegex(code_bundle.BundleError, "missing persisted baseline"):
            authorize()
        self._b32_register(st, prod)
        authorize()
        auth = self._b32_record(st, did, rid)
        original = auth.read_bytes()
        authorize()
        self.assertEqual(auth.read_bytes(), original)
        fx.put("src/unbound.py", "VALUE = 1\n")
        with self.assertRaisesRegex(code_bundle.BundleError, "conflicting cumulative record"):
            authorize()
        fx.put("src/unbound.py", "VALUE = 0\n")

        request_bytes = admitted.path.read_bytes()
        for other_did, other_rid in (("D-other", rid), (did, "run-other")):
            with self.subTest(did=other_did, rid=other_rid):
                other, other_adm = self._b32_producer(fx, pub, marked=False, did=other_did, rid=other_rid)
                with self.assertRaisesRegex(code_bundle.BundleError, no_changes):
                    other.produce(other_adm)
                other_auth = self._b32_record(st, other_did, other_rid)
                other_auth.write_bytes(original)
                with self.assertRaisesRegex(code_bundle.BundleError, "cumulative authorization does not match dispatch identity"):
                    other.produce(other_adm)
                other_auth.unlink()
                self.assertIsNone(st.load_admission(TASK, other_did, other_rid, other_adm.request_sha256))

        other_task = "DRW-0001/T02"
        other, other_adm = self._b32_producer(fx, pub, marked=False, task=other_task, did=did, rid=rid)
        with self.assertRaisesRegex(code_bundle.BundleError, no_changes):
            other.produce(other_adm)
        (root / code_bundle.task_path(other_task)).write_bytes(pub.bundle_bytes)
        st.record_published_bundle(other_task, "D-cumulative", "run-cumulative", pub.binding.sha256)
        self._b32_record(st, did, rid, task=other_task).write_bytes(original)
        with self.assertRaisesRegex(code_bundle.BundleError, "cumulative authorization does not match"):
            other.produce(other_adm)
        (root / code_bundle.task_path(other_task)).unlink()
        other_adm.path.unlink()
        review_call.assert_not_called()

        admitted.path.write_bytes(request_bytes)
        self.assertEqual(prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)[0], pub)
        review_call.assert_called_once()
        self.assertEqual(st.load_round_completion(TASK, did, rid, 1)["outcome"], "completed")

        actor = {"role": "supervisor", "id": "codist.supervisor"}
        later = BOUND_DT + timedelta(hours=1)
        fx.ledger.append("dispatch.ended", actor, {"kind": "dispatch", "id": did}, {
            "dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None,
            "tier": None, "blocked_code": None, "excerpt": {"terminal_state": "ready_to_accept"},
        }, at=later.isoformat())
        fx.ledger.append("task.activated", actor, {"kind": "task", "id": TASK}, {"drawing_id": TASK.split("/")[0], "task_id": TASK.split("/")[1]}, at=later.isoformat())
        did_b, rid_b = "D-b32-b", "run-b32-b"
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did_b, run_id=rid_b, at=later.isoformat())
        prod_b, req_b = self._b32_producer(fx, pub, marked=True, did=did_b, rid=rid_b)
        self._b32_register(st, prod_b)
        review_b = Mock(side_effect=review_call.side_effect)
        auth_b = self._b32_record(st, did_b, rid_b)

        missing_auth = "^E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization$"
        with self.assertRaisesRegex(code_bundle.BundleError, missing_auth):
            prod_b.handle_request(req_b.path, at=later, invoke_review=review_b)
        auth_b.write_bytes(original)
        with self.assertRaisesRegex(code_bundle.BundleError, "cumulative authorization does not match dispatch identity"):
            prod_b.handle_request(req_b.path, at=later, invoke_review=review_b)
        auth_b.unlink()
        auth.unlink()
        with self.assertRaisesRegex(code_bundle.BundleError, missing_auth):
            prod_b.handle_request(req_b.path, at=later, invoke_review=review_b)
        self.assertIsNone(st.load_admission(TASK, did_b, rid_b, req_b.request_sha256))
        review_b.assert_not_called()

        self._b32_authorize(root, pub, did=did_b, rid=rid_b)
        self.assertEqual(prod_b.handle_request(req_b.path, at=later, invoke_review=review_b)[0], pub)
        review_b.assert_called_once()

    def test_b32_unknown_round_outcome_refuses_reinvoke(self) -> None:
        fx, pub, st = self._b32_bundle()
        prod, admitted = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        self._b32_register(st, prod)
        self._b32_authorize(fx.root, pub, did=did, rid=rid)
        review_call = Mock(return_value=None)
        self.assertIsNone(prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)[1])
        with self.assertRaisesRegex(code_bundle.BundleError, "unknown outcome; refusing auto-reinvoke"):
            prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
        _write_json(admitted.path, json.loads(admitted.path.read_bytes()) | {"type": "code"})
        with self.assertRaisesRegex(code_bundle.BundleError, "first-binding admission or request"):
            prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
        review_call.assert_called_once()

    def test_b32_drift_and_forged_green(self) -> None:
        fx, pub, st = self._b32_bundle(gate=FAIL_GATE)
        root, did, rid = fx.root, "D-b32", "run-b32"
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        prod, adm = self._b32_producer(fx, pub, marked=True, gates=(FAIL_GATE,))
        self._b32_register(st, prod)
        self._b32_authorize(root, pub, did=did, rid=rid)
        review_call = Mock()
        for relative, message in (("src/thing.py", "authorization does not match"), ("src/unbound.py", "authorization does not match"),
                                  (pub.diff_path, "reviewed bytes changed"), (pub.binding.path, "unaccounted for by host")):
            with self.subTest(relative=relative):
                target = root / relative
                raw = target.read_bytes()
                target.write_bytes(raw + b"\n")
                try:
                    with self.assertRaisesRegex(code_bundle.BundleError, message):
                        prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
                    self.assertEqual(target.read_bytes(), raw + b"\n")
                finally:
                    target.write_bytes(raw)

        prod, adm = self._b32_producer(fx, pub, marked=True, declared=("src/thing.py",))
        with self.assertRaisesRegex(code_bundle.BundleError, "authorization does not match"):
            prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
        prod, adm = self._b32_producer(fx, pub, marked=True, gates=(FAIL_GATE,))
        declared, pin = supervisor_bundle._cumulative_scope(root, TASK)
        with patch.object(supervisor_bundle, "_cumulative_scope", return_value=(declared, {**pin, "revision": 999})):
            with self.assertRaisesRegex(code_bundle.BundleError, "drawing pin"):
                prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)

        with self.assertRaisesRegex(code_bundle.BundleError, "live gate facts differ"):
            prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
        self.assertIsNone(st.load_admission(TASK, did, rid, adm.request_sha256))
        review_call.assert_not_called()

    def test_b32_first_admission_rejects_green_gate_input_drift(self) -> None:
        for drift in ("agents.json", "gates"):
            with self.subTest(drift=drift):
                fx, pub, st = self._b32_bundle()
                root = fx.root
                prod, adm = self._b32_producer(fx, pub, marked=True)
                did, rid = prod.dispatch_id, prod.run_id
                _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
                self._b32_register(st, prod)
                self._b32_authorize(root, pub, did=did, rid=rid)
                if drift == "agents.json":
                    config = root / ".codist" / "agents.json"
                    config.write_bytes(config.read_bytes() + b"\n")
                else:
                    prod.gates = ({**GATE, "cmd": '{python} -c "print(43)"'},)
                self.assertEqual(process_tree.run_registered_gate(root, prod.gates[0], 10)[0], 0)
                self.assertIsNone(st.load_admission(TASK, did, rid, adm.request_sha256))
                review_call = Mock()
                with self.assertRaisesRegex(code_bundle.BundleError, "cumulative gate inputs"):
                    prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
                self.assertIsNone(st.load_admission(TASK, did, rid, adm.request_sha256))
                review_call.assert_not_called()

    def test_b32_authorized_live_producer_rejects_delta(self) -> None:
        fx, pub, st = self._b32_bundle()
        prod, admitted = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        self._b32_register(st, prod)
        self._b32_authorize(fx.root, pub, did=did, rid=rid)
        review_call = Mock()
        bundle_file, diff_file = fx.root / pub.binding.path, fx.root / pub.diff_path
        scan = supervisor_bundle._scan_worktree

        def mode_drift(*args, **kwargs):
            current = scan(*args, **kwargs)
            current["src/unbound.py"] = current["src/unbound.py"]._replace(git_mode="100755")
            return current

        for drift in ("add", "modify", "delete", "mode", "delete bundle", "replace bundle", "delete bundle and add"):
            with self.subTest(drift=drift):
                changed = fx.root / ("src/new.py" if drift in ("add", "delete bundle and add") else "src/unbound.py")
                original = changed.read_bytes() if changed.exists() else None
                mode = changed.stat().st_mode if changed.exists() else None
                scan_probe = nullcontext()
                if drift == "delete":
                    changed.unlink()
                elif drift == "mode":
                    if supervisor_bundle._POSIX_EXEC:
                        changed.chmod(mode | 0o100)
                    else:
                        scan_probe = patch.object(supervisor_bundle, "_scan_worktree", side_effect=mode_drift)
                elif drift in ("delete bundle", "delete bundle and add"):
                    bundle_file.unlink()
                    if drift == "delete bundle and add":
                        changed.write_bytes(b"VALUE = 9\n")
                elif drift == "replace bundle":
                    bundle_file.write_bytes(b"{}")
                else:
                    changed.write_bytes(b"VALUE = 9\n")
                try:
                    with scan_probe, self.assertRaisesRegex(code_bundle.BundleError, code_bundle.STALE):
                        prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
                    self.assertEqual(diff_file.read_bytes(), pub.diff_bytes)
                    if drift in ("delete bundle", "delete bundle and add"):
                        self.assertFalse(bundle_file.exists())
                    else:
                        self.assertEqual(bundle_file.read_bytes(), b"{}" if drift == "replace bundle" else pub.bundle_bytes)
                    self.assertIsNone(st.load_admission(TASK, did, rid, admitted.request_sha256))
                    self.assertIsNone(st.load_round_claim(TASK, did, rid, 1))
                finally:
                    if original is None:
                        changed.unlink(missing_ok=True)
                    else:
                        changed.write_bytes(original)
                        if drift == "mode":
                            changed.chmod(mode)
                    bundle_file.write_bytes(pub.bundle_bytes)
        review_call.assert_not_called()

        collect = supervisor_bundle._collect_default_facts

        def drift_during_gate(*args, **kwargs):
            facts = collect(*args, **kwargs)
            diff_file.write_bytes(pub.diff_bytes + b"\n")
            return facts

        with patch.object(supervisor_bundle, "_collect_default_facts", side_effect=drift_during_gate):
            with self.assertRaisesRegex(code_bundle.BundleError, code_bundle.STALE):
                prod.handle_request(admitted.path, at=BOUND_AT, invoke_review=review_call)
        self.assertEqual(diff_file.read_bytes(), pub.diff_bytes + b"\n")
        self.assertEqual(bundle_file.read_bytes(), pub.bundle_bytes)
        self.assertIsNone(st.load_admission(TASK, did, rid, admitted.request_sha256))
        self.assertIsNone(st.load_round_claim(TASK, did, rid, 1))
        review_call.assert_not_called()

    def test_b32_authorization_requires_matching_in_memory_marker(self) -> None:
        fx, pub, st = self._b32_bundle()
        prod, req = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        self._b32_register(st, prod)
        self._b32_authorize(fx.root, pub, did=did, rid=rid)
        for marker in ("0" * 64, None):
            with self.subTest(marker=marker):
                other = supervisor_bundle.BundleProducer(
                    fx.root, task=TASK, dispatch_id=did, run_id=rid, baseline=prod.baseline,
                    declared=prod.declared, gates=prod.gates, state=st, cumulative_bundle_sha256=marker,
                )
                review_call = Mock()
                with self.assertRaisesRegex(code_bundle.BundleError, "^E_REVIEW_RECORD_STALE: /host-state: cumulative authorization does not match baseline marker$"):
                    other.handle_request(req.path, at=BOUND_AT, invoke_review=review_call)
                self.assertIsNone(st.load_admission(TASK, did, rid, req.request_sha256))
                self.assertFalse(st.round_claimed(TASK, did, rid, 1))
                review_call.assert_not_called()

    def test_b32_authorization_requires_matching_persisted_marker(self) -> None:
        marker_error = "^E_REVIEW_RECORD_STALE: /host-state: cumulative authorization does not match baseline marker$"
        identity_error = "^E_REVIEW_RECORD_STALE: /host-state: persisted baseline identity mismatch$"
        for drift, error in (("unmarked", marker_error), ("different", marker_error), ("deleted", marker_error),
                             ("wrong identity", identity_error), ("missing mreg", marker_error)):
            with self.subTest(drift=drift):
                fx, pub, st = self._b32_bundle()
                prod, req = self._b32_producer(fx, pub, marked=True)
                did, rid = prod.dispatch_id, prod.run_id
                _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
                self._b32_register(st, prod)
                self._b32_authorize(fx.root, pub, did=did, rid=rid)
                base_name = supervisor_bundle._state_name("bl", TASK, did, rid)
                if drift == "missing mreg":
                    (st.state_dir() / supervisor_bundle._state_name("mreg", TASK, did, rid)).unlink()
                    self.assertTrue((st.state_dir() / base_name).is_file())
                elif drift == "deleted":
                    (st.state_dir() / base_name).unlink()
                else:
                    body = st.load_persisted_baseline(TASK, did, rid)
                    body.pop("repo_id")
                    if drift == "unmarked":
                        body.pop("cumulative_bundle_sha256")
                    elif drift == "different":
                        body["cumulative_bundle_sha256"] = "0" * 64
                    else:
                        body["run_id"] = "other-run"
                    self.assertTrue(st._write_signed(base_name, body, exclusive=False))
                self._assert_b32_pre_scan_rejection(prod, req, st, pub, error)

    def test_b32_missing_authorization_cannot_fall_back_on_live_or_recovered_baseline(self) -> None:
        error = "^E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization$"
        for persisted_marker in ("matching", "different", "null"):
            with self.subTest(persisted_marker=persisted_marker):
                fx, pub, st = self._b32_bundle()
                prod, req = self._b32_producer(fx, pub, marked=True)
                did, rid = prod.dispatch_id, prod.run_id
                _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
                self._b32_register(st, prod)
                self._b32_authorize(fx.root, pub, did=did, rid=rid)
                self._b32_record(st, did, rid).unlink()
                fx.put("src/new.py", "VALUE = 9\n")
                other = supervisor_bundle.BundleProducer(
                    fx.root, task=TASK, dispatch_id=did, run_id=rid, baseline=prod.baseline,
                    declared=prod.declared, gates=prod.gates, state=st, cumulative_bundle_sha256=None,
                )
                if persisted_marker == "matching":
                    recovered = supervisor_bundle.BundleProducer.recover(fx.root, task=TASK, dispatch_id=did, run_id=rid, state=st)
                    self.assertEqual(recovered.cumulative_bundle_sha256, pub.binding.sha256)
                    self._assert_b32_pre_scan_rejection(prod, req, st, pub, error)
                    self._assert_b32_pre_scan_rejection(recovered, req, st, pub, error)
                else:
                    base_name = supervisor_bundle._state_name("bl", TASK, did, rid)
                    body = st.load_persisted_baseline(TASK, did, rid)
                    body.pop("repo_id")
                    body["cumulative_bundle_sha256"] = "0" * 64 if persisted_marker == "different" else None
                    self.assertTrue(st._write_signed(base_name, body, exclusive=False))
                with self.subTest(source="unmarked"):
                    self._assert_b32_pre_scan_rejection(other, req, st, pub, error)

    def _b32_orphan_baseline(self):
        fx, pub, st = self._b32_bundle()
        prod, req = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(fx.root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        self._b32_register(st, prod)
        self._b32_authorize(fx.root, pub, did=did, rid=rid)
        self._b32_record(st, did, rid).unlink()
        (st.state_dir() / supervisor_bundle._state_name("mreg", TASK, did, rid)).unlink()
        baseline_path = st.state_dir() / supervisor_bundle._state_name("bl", TASK, did, rid)
        self.assertTrue(baseline_path.is_file())
        self.assertIsNone(supervisor_bundle.BundleProducer.recover(fx.root, task=TASK, dispatch_id=did, run_id=rid, state=st))
        other = supervisor_bundle.BundleProducer(
            fx.root, task=TASK, dispatch_id=did, run_id=rid, baseline=prod.baseline,
            declared=prod.declared, gates=prod.gates, state=st,
        )
        fx.put("src/new.py", "VALUE = 9\n")
        return other, req, st, pub, baseline_path

    def test_b32_orphan_baseline_with_marker_rejects_missing_authorization(self) -> None:
        error = "^E_REVIEW_RECORD_STALE: /host-state: cumulative baseline marker requires dispatch authorization$"
        for marker in ("matching", "0" * 64, None, "invalid"):
            with self.subTest(marker=marker):
                prod, req, st, pub, baseline_path = self._b32_orphan_baseline()
                if marker != "matching":
                    body = json.loads(baseline_path.read_bytes())
                    body.pop("mac")
                    body["cumulative_bundle_sha256"] = marker
                    self.assertTrue(st._write_signed(baseline_path.name, body, exclusive=False))
                self._assert_b32_pre_scan_rejection(prod, req, st, pub, error)

    def test_b32_orphan_baseline_rejects_foreign_identity(self) -> None:
        error = "^E_REVIEW_RECORD_STALE: /host-state: persisted baseline identity mismatch$"
        for marked in (False, True):
            with self.subTest(marked=marked):
                prod, req, st, pub, baseline_path = self._b32_orphan_baseline()
                other_did, other_rid = "D-other", "run-other"
                doc = supervisor_bundle._persist_baseline_doc(
                    st, prod.baseline, prod.declared, prod.gates, pub.binding.sha256 if marked else None,
                )
                self.assertTrue(st.register_managed_dispatch(TASK, other_did, other_rid, baseline_doc=doc))
                other_path = st.state_dir() / supervisor_bundle._state_name("bl", TASK, other_did, other_rid)
                baseline_path.write_bytes(other_path.read_bytes())
                self._assert_b32_pre_scan_rejection(prod, req, st, pub, error)

    def test_b32_orphan_baseline_rejects_corrupt_or_unverifiable_records(self) -> None:
        for corruption, detail in (
            ("truncated", "corrupt host state record bl-"),
            ("no mac", "unsigned host state record bl-"),
            ("forged mac", "host state record authentication failed: bl-"),
            ("wrong schema", "host state record authentication failed: bl-"),
            ("no key", "host trust key missing or rolled back$"),
        ):
            with self.subTest(corruption=corruption):
                prod, req, st, pub, baseline_path = self._b32_orphan_baseline()
                error = f"^E_REVIEW_RECORD_STALE: /host-state: {detail}"
                raw = baseline_path.read_bytes()
                if corruption == "truncated":
                    baseline_path.write_bytes(raw[:len(raw) // 2])
                elif corruption == "no key":
                    key_path = st.state_dir() / "host.key"
                    key_path.unlink()
                    # Exercise the snapshot guard itself, before request admission can reject the missing key.
                    with patch.object(supervisor_bundle, "_scan_worktree", wraps=supervisor_bundle._scan_worktree) as scan:
                        with self.assertRaisesRegex(code_bundle.BundleError, error):
                            prod._snapshot(st, 1)
                        scan.assert_not_called()
                    self.assertFalse(key_path.exists())
                else:
                    record = json.loads(raw)
                    record.pop("mac")
                    if corruption == "wrong schema":
                        record["schema"] = supervisor_bundle._state.MANAGED_SCHEMA
                        self.assertTrue(st._write_signed(baseline_path.name, record, exclusive=False))
                    else:
                        if corruption == "forged mac":
                            record["mac"] = "0" * 64
                        _write_json(baseline_path, record)
                self._assert_b32_pre_scan_rejection(prod, req, st, pub, error)

    def test_b32_stage_rejects_prep_drift_and_cross_head_replay(self) -> None:
        fx, pub, st = self._b32_bundle()
        root = fx.root
        stage = supervisor_bundle.stage_cumulative_bundle
        args = {"task": TASK, "bundle_sha256": pub.binding.sha256, "state": st}
        for override in ({"task": "DRW-0001/T02"}, {"task": "../T01"}, {"bundle_sha256": "invalid"}):
            with self.assertRaises(code_bundle.BundleError):
                stage(root, **(args | override))
        head = stage(root, **args)
        ticket = st.state_dir() / supervisor_bundle._state_name("cs", TASK, head)
        ticket_bytes = ticket.read_bytes()
        execute = Mock()
        run = SimpleNamespace(route={"worker_type": "code", "target": TASK}, dispatch_id="D-prep", run_id="run-prep", gates=(GATE,))
        wrap = supervisor_bundle.wrap_execute
        baseline_events = fx.ledger.verified_events()
        for relative in ("src/unbound.py", ".codist/agents.json", pub.binding.path, pub.diff_path):
            with self.subTest(relative=relative):
                path = root / relative
                data = path.read_bytes()
                path.write_bytes(data + b"\n")
                try:
                    with self.assertRaisesRegex(code_bundle.BundleError, code_bundle.STALE):
                        wrap(root, run, execute, store=fx.ledger, state=st)
                    self.assertEqual(fx.ledger.verified_events(), baseline_events)
                    self.assertEqual(ticket.read_bytes(), ticket_bytes)
                finally:
                    path.write_bytes(data)
        run.gates = ({**GATE, "id": "C-other"},)
        with self.assertRaisesRegex(code_bundle.BundleError, "staged cumulative head, identity or materials drifted"):
            wrap(root, run, execute, store=fx.ledger, state=st)
        self.assertEqual(fx.ledger.verified_events(), baseline_events)
        run.gates = (GATE,)
        fx.put("src/unbound.py", "VALUE = 99\n")
        with self.assertRaisesRegex(code_bundle.BundleError, "conflicting cumulative record"):
            stage(root, **args)
        fx.put("src/unbound.py", "VALUE = 0\n")

        wrapped = wrap(root, run, execute, store=fx.ledger, state=st)
        actor = {"role": "supervisor", "id": "codist.supervisor"}
        fx.ledger.append("task.activated", actor, {"kind": "task", "id": TASK},
                         {"drawing_id": "DRW-0001", "task_id": "T01"}, at=BOUND_AT)
        new_head = fx.ledger.verified_events()[-1]["hash"]
        self.assertNotEqual(new_head, head)
        replay_name = supervisor_bundle._state_name("cs", TASK, new_head)
        (st.state_dir() / replay_name).write_bytes(ticket_bytes)
        other = SimpleNamespace(route=run.route, dispatch_id="D-other-prep", run_id="run-other-prep", gates=run.gates)
        with self.assertRaisesRegex(code_bundle.BundleError, "staged cumulative head"):
            wrap(root, other, execute, store=fx.ledger, state=st)
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=run.dispatch_id, run_id=run.run_id)
        with self.assertRaisesRegex(code_bundle.BundleError, "does not match expected head"):
            wrapped(run, lambda: BOUND_DT)
        with self.assertRaisesRegex(code_bundle.BundleError, "no in-flight dispatch"):
            stage(root, **args)
        self.assertEqual(ticket.read_bytes(), ticket_bytes)
        self.assertFalse(self._b32_record(st, run.dispatch_id, run.run_id).exists())
        execute.assert_not_called()

    def test_b32_rejects_persisted_baseline_identity_and_digest_drift(self) -> None:
        fx, pub, st = self._b32_bundle()
        root = fx.root
        prod, adm = self._b32_producer(fx, pub, marked=True)
        did, rid = prod.dispatch_id, prod.run_id
        _activate_ledger_dispatch(root, fx.ledger, task=TASK, dispatch_id=did, run_id=rid)
        self._b32_register(st, prod)
        base_name = supervisor_bundle._state_name("bl", TASK, did, rid)
        persisted = st.state_dir() / base_name
        original = persisted.read_bytes()
        doc = json.loads(original)
        body = {key: value for key, value in doc.items() if key not in ("mac", "repo_id")}
        st._write_signed(base_name, {**body, "run_id": "other-run"}, exclusive=False)
        with self.assertRaisesRegex(code_bundle.BundleError, "persisted baseline identity mismatch"):
            self._b32_authorize(root, pub, did=did, rid=rid)

        st._write_signed(base_name, {**body, "files": {}}, exclusive=False)
        self._b32_authorize(root, pub, did=did, rid=rid)
        persisted.write_bytes(original)
        review_call = Mock()
        with patch.object(prod, "baseline", prod.baseline._replace(root=st.state_dir())):
            with self.assertRaisesRegex(code_bundle.BundleError, "/root: baseline root mismatch"):
                prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
        with self.assertRaisesRegex(code_bundle.BundleError, "cumulative authorization does not match.*baseline"):
            prod.handle_request(adm.path, at=BOUND_AT, invoke_review=review_call)
        self.assertIsNone(st.load_admission(TASK, did, rid, adm.request_sha256))
        review_call.assert_not_called()

    def test_same_request_replays_identical_bytes(self) -> None:
        """AC-229/c2: cross-instance +2d replay determinism (R2-08), git timeout (R2-09), streaming diff (R2-10), 3 mode-change cases (R2-11)."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        # Part 1: Isolated FS root replay + R2-08 cross-instance +2d persisted admission recovery + naive timestamp rejection.
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / "src").mkdir()
            (root / "src" / "a.py").write_bytes(b"A = 1\n")
            (root / "src" / "b.py").write_bytes(b"B = 1\n")
            baseline = supervisor_bundle.capture_baseline(root, task=TASK)
            (root / "src" / "a.py").write_bytes(b"A = 2\n")
            (root / "src" / "b.py").write_bytes(b"B = 2")
            (root / "src" / "c_extra.py").write_bytes(b"C = 3\n")

            req_path = root / "dispatch" / TASK / "review-request-1.json"
            req_sha = sha256_hex(_write_json(req_path, {"task": TASK, "dispatch_id": "D-replay-1", "run_id": "run-replay-1", "round": 1}))
            ld_p1 = _activate_ledger_dispatch(root, None, task=TASK, dispatch_id="D-replay-1", run_id="run-replay-1", at=BOUND_AT)

            with self.assertRaises(code_bundle.BundleError) as tz_err:
                supervisor_bundle.BundleProducer(
                    root, task=TASK, dispatch_id="D-replay-1", run_id="run-replay-1",
                    baseline=baseline, declared=["src/a.py", "src/b.py"],
                ).handle_request(req_path, at="2026-12-01T10:00:00")
            self.assertEqual(tz_err.exception.code, "E_FIELD_OUT_OF_RANGE")

            rev_calls = 0
            def _count_rev(pub, adm):
                nonlocal rev_calls
                rev_calls += 1
                return _write_verified_report(root, pub, adm.dispatch_id, adm.round_num)

            p1 = supervisor_bundle.BundleProducer(
                root, task=TASK, dispatch_id="D-replay-1", run_id="run-replay-1",
                baseline=baseline, declared=["src/a.py", "src/b.py"],
            )
            with patch.object(supervisor_bundle, "_collect_default_facts", return_value={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "z": 1, "a": 2}):
                pub1, _ = p1.handle_request(req_path, at=BOUND_AT, invoke_review=_count_rev)
            disk_bundle_1 = (root / code_bundle.task_path(TASK)).read_bytes()
            self.assertEqual(rev_calls, 1)

            # R2-08: BRAND NEW BundleProducer instance + clock advanced +2 days + reversed declared order recovers immutable persisted admission -> byte-identical!
            p_new = supervisor_bundle.BundleProducer(
                root, task=TASK, dispatch_id="D-replay-1", run_id="run-replay-1",
                baseline=baseline, declared=["src/b.py", "src/a.py"],
            )
            adm_new = supervisor_bundle.admit_review_request(root, req_path, task=TASK, dispatch_id="D-replay-1", run_id="run-replay-1", max_rounds=3, at=BOUND_DT + timedelta(days=2), check_disk_round=False)
            pub_new = p_new.produce(adm_new)
            disk_bundle_2 = (root / code_bundle.task_path(TASK)).read_bytes()
            self.assertEqual(disk_bundle_1, disk_bundle_2)
            self.assertEqual(pub_new.bundle_bytes, disk_bundle_1)
            self.assertEqual(pub_new.binding.sha256, pub1.binding.sha256)
            self.assertEqual(pub_new.bundle.at, BOUND_AT)
            self.assertEqual(pub_new.diff_bytes, pub1.diff_bytes)
            self.assertEqual(pub_new.bundle.files, pub1.bundle.files)
            self.assertEqual(disk_bundle_1.count(b"\n"), 1)
            self.assertNotIn(b"\r", disk_bundle_1)
            self.assertFalse(disk_bundle_1.startswith(b"\xef\xbb\xbf"))
            # R3-02: admission record lives outside workspace and is HMAC-authenticated; tampering ONLY code_facts fails closed -> E_REVIEW_RECORD_STALE.
            st_replay = supervisor_bundle._host_state_dir(root)
            self.assertFalse(st_replay.is_relative_to(root))
            adm_file = st_replay / supervisor_bundle._state_name("adm", TASK, "D-replay-1", "run-replay-1", req_sha)
            self.assertTrue(adm_file.is_file())
            orig_adm = adm_file.read_bytes()
            tampered_doc = json.loads(orig_adm.decode("utf-8"))
            tampered_doc["code_facts"]["tests"] = {"exit": 99}
            adm_file.write_bytes((json.dumps(tampered_doc, sort_keys=True) + "\n").encode("utf-8"))
            try:
                with self.assertRaises(code_bundle.BundleError) as mac_err:
                    p_new.produce(adm_new)
                self.assertEqual(mac_err.exception.code, "E_REVIEW_RECORD_STALE")
            finally:
                adm_file.write_bytes(orig_adm)

            # R3-10: duplicate delivery refused on BOTH same instance AND brand-new instance (review invoked once total).
            for inst in (p1, p_new):
                with self.assertRaises(code_bundle.BundleError) as dup_err:
                    inst.handle_request(req_path, at=BOUND_DT + timedelta(days=2), invoke_review=_count_rev)
                self.assertEqual(dup_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(rev_calls, 1)

            # R3-05 (a): two concurrent BundleProducer instances racing on first-bind claim cannot overwrite winner; both return identical bytes.
            race_req_path = root / "dispatch" / TASK / "review-request-1.json"
            _write_json(race_req_path, {"task": TASK, "dispatch_id": "D-race", "run_id": "run-race", "round": 1})
            c1 = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-race", run_id="run-race", baseline=baseline, declared=["src/a.py", "src/b.py"])
            c2 = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-race", run_id="run-race", baseline=baseline, declared=["src/b.py", "src/a.py"])
            barrier = threading.Barrier(2)
            orig_claim = supervisor_bundle._claim_admission
            def synced_claim(*args, **kwargs):
                barrier.wait(timeout=5.0)
                return orig_claim(*args, **kwargs)
            race_out: list[supervisor_bundle.PublishedBundle] = []
            race_errs: list[BaseException] = []
            def _run_c(prod, at_val):
                try:
                    adm_r = supervisor_bundle.admit_review_request(root, race_req_path, task=TASK, dispatch_id="D-race", run_id="run-race", max_rounds=3, at=at_val, check_disk_round=False)
                    race_out.append(prod.produce(adm_r))
                except BaseException as exc:
                    race_errs.append(exc)
            with patch.object(supervisor_bundle, "_collect_default_facts", side_effect=lambda _r, *, at_dt, **kw: {"arch_check": {"exit": 0}, "tests": {"exit": 0 if at_dt == BOUND_DT else 1}}), patch.object(supervisor_bundle, "_claim_admission", side_effect=synced_claim):
                t1 = threading.Thread(target=_run_c, args=(c1, BOUND_AT))
                t2 = threading.Thread(target=_run_c, args=(c2, BOUND_DT + timedelta(days=1)))
                t1.start(); t2.start(); t1.join(10.0); t2.join(10.0)
            self.assertEqual(race_errs, [])
            self.assertEqual(len(race_out), 2)
            self.assertEqual(race_out[0].bundle_bytes, race_out[1].bundle_bytes)
            self.assertEqual(race_out[0].bundle.at, race_out[1].bundle.at)
            self.assertEqual(race_out[0].bundle.code_facts, race_out[1].bundle.code_facts)

            # R3-05 (b): interruption between _claim_admission and publish_bundle recovers winner's original (at, code_facts) on new instance.
            _write_json(req_path, {"task": TASK, "dispatch_id": "D-crash", "run_id": "run-crash", "round": 1})
            c_crash = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-crash", run_id="run-crash", baseline=baseline, declared=["src/a.py", "src/b.py"])
            adm_crash = supervisor_bundle.admit_review_request(root, req_path, task=TASK, dispatch_id="D-crash", run_id="run-crash", max_rounds=3, at=BOUND_AT, check_disk_round=False)
            with patch.object(supervisor_bundle, "_collect_default_facts", return_value={"arch_check": {"exit": 0}, "tests": {"exit": 0}}), patch.object(supervisor_bundle, "publish_bundle", side_effect=RuntimeError("crash before manifest commit")):
                with self.assertRaises(RuntimeError):
                    c_crash.produce(adm_crash)
            c_recover = supervisor_bundle.BundleProducer(root, task=TASK, dispatch_id="D-crash", run_id="run-crash", baseline=baseline, declared=["src/a.py", "src/b.py"])
            adm_recover = supervisor_bundle.admit_review_request(root, req_path, task=TASK, dispatch_id="D-crash", run_id="run-crash", max_rounds=3, at=BOUND_DT + timedelta(days=2), check_disk_round=False)
            with patch.object(supervisor_bundle, "_collect_default_facts", return_value={"arch_check": {"exit": 0}, "tests": {"exit": 1}}):
                rec_pub = c_recover.produce(adm_recover)
            self.assertEqual(rec_pub.bundle.at, BOUND_AT)
            self.assertEqual(rec_pub.bundle.code_facts["tests"], {"exit": 0})

            # R2-10 + R3-09: _format_file_diff streams lazily AND _bounded_lines aborts incrementally without decoding huge input.
            orig_ud = difflib.unified_diff
            pulled = 0
            def counting_ud(*args, **kwargs):
                nonlocal pulled
                for line in orig_ud(*args, **kwargs):
                    pulled += 1
                    yield line
            big_before = "".join(f"old_{i}\n" for i in range(4000)).encode("utf-8")
            big_after = "".join(f"new_{i}\n" for i in range(4000)).encode("utf-8")
            with patch.object(difflib, "unified_diff", side_effect=counting_ud):
                with self.assertRaises(code_bundle.BundleError) as stream_err:
                    supervisor_bundle._format_file_diff("src/a.py", big_before, big_after, budget=120)
            self.assertEqual(stream_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertLess(pulled, 25, f"expected early abort while streaming unified_diff, pulled={pulled}")
            bytes_read = 0
            orig_bio = io.BytesIO
            class _CountingBytesIO(orig_bio):
                def read(self, size=-1):
                    nonlocal bytes_read
                    chunk = super().read(size)
                    bytes_read += len(chunk)
                    return chunk
                def read1(self, size=-1):
                    nonlocal bytes_read
                    chunk = super().read1(size)
                    bytes_read += len(chunk)
                    return chunk
            with patch.object(io, "BytesIO", _CountingBytesIO):
                with self.assertRaises(code_bundle.BundleError) as line_cap_err:
                    supervisor_bundle._bounded_lines(b"x\n" * 200_000, 50, "src/big.py")
            self.assertEqual(line_cap_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertLess(bytes_read, 32768, f"expected streaming abort well before 400KB, read={bytes_read}")

            # R2-09 + R3-08: hung git subprocess WITH stdout-inheriting descendant process tree is killed cleanly within timeout -> E_INTERNAL.
            t0 = time.monotonic()
            desc_script = "import subprocess, sys, time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); time.sleep(30)"
            with patch.object(supervisor_bundle, "_GIT_BIN", sys.executable), patch.object(supervisor_bundle, "_GIT_TIMEOUT_S", 0.25):
                with self.assertRaises(code_bundle.BundleError) as hang_err:
                    supervisor_bundle._git(root, ["-c", desc_script])
            self.assertEqual(hang_err.exception.code, "E_INTERNAL")
            self.assertLess(time.monotonic() - t0, 5.0)

        # Part 2: F12 + R2-11 Git worktree baseline with autocrlf=true & 3 separate mode-change rejections.
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "config", "core.autocrlf", "true"], cwd=repo, check=True, env=GIT_ENV)
            (repo / "src").mkdir()
            (repo / "src" / "crlf_clean.py").write_bytes(b"CRLF = 1\r\n")
            (repo / "src" / "committed.py").write_bytes(b"X = 1\n")
            (repo / "src" / "parallel_dirty.py").write_bytes(b"OTHER = 1\n")
            subprocess.run(["git", "add", "."], cwd=repo, check=True, env=GIT_ENV)
            subprocess.run(["git", "commit", "-q", "-m", "seed"], cwd=repo, check=True, env=GIT_ENV)
            (repo / "src" / "crlf_clean.py").write_bytes(b"CRLF = 1\r\n")
            (repo / "src" / "parallel_dirty.py").write_bytes(b"OTHER = 2\n")
            (repo / "src" / "preexisting_untracked.py").write_bytes(b"PRE = 1\n")

            git_baseline = supervisor_bundle.capture_baseline(repo, task=TASK)
            self.assertEqual(git_baseline.mode, "git")

            # R2-11 (1) Index-only mode change (--chmod=+x without worktree chmod or content change) -> rejected.
            subprocess.run(["git", "update-index", "--chmod=+x", "src/crlf_clean.py"], cwd=repo, check=True, env=GIT_ENV)
            try:
                with self.assertRaises(code_bundle.BundleError) as idx_mode_err:
                    supervisor_bundle.extract_real_changes(repo, git_baseline, task=TASK)
                self.assertEqual(idx_mode_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            finally:
                subprocess.run(["git", "update-index", "--chmod=-x", "src/crlf_clean.py"], cwd=repo, check=True, env=GIT_ENV)

            # R2-11 (2) Worktree-only mode change (index stays 100644, worktree exec bit flips) -> rejected.
            if os.name != "nt":
                os.chmod(repo / "src" / "crlf_clean.py", 0o755)
                try:
                    with self.assertRaises(code_bundle.BundleError) as wt_mode_err:
                        supervisor_bundle.extract_real_changes(repo, git_baseline, task=TASK)
                    self.assertEqual(wt_mode_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                finally:
                    os.chmod(repo / "src" / "crlf_clean.py", 0o644)
            else:
                target_ino = (repo / "src" / "crlf_clean.py").lstat().st_ino
                orig_fstat = os.fstat
                def fake_exec_fstat(fd):
                    st = orig_fstat(fd)
                    if st.st_ino == target_ino:
                        return os.stat_result((st.st_mode | 0o111, *st[1:]))
                    return st
                with patch.object(supervisor_bundle, "_POSIX_EXEC", True), patch.object(os, "fstat", side_effect=fake_exec_fstat):
                    with self.assertRaises(code_bundle.BundleError) as wt_mode_err:
                        supervisor_bundle.extract_real_changes(repo, git_baseline, task=TASK)
                    self.assertEqual(wt_mode_err.exception.code, "E_FIELD_OUT_OF_RANGE")

            # R2-11 (3) Mode + content changed together -> still rejected because task.diff cannot express mode change.
            subprocess.run(["git", "update-index", "--chmod=+x", "src/committed.py"], cwd=repo, check=True, env=GIT_ENV)
            (repo / "src" / "committed.py").write_bytes(b"X = 999\n")
            try:
                with self.assertRaises(code_bundle.BundleError) as both_err:
                    supervisor_bundle.extract_real_changes(repo, git_baseline, task=TASK)
                self.assertEqual(both_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            finally:
                subprocess.run(["git", "update-index", "--chmod=-x", "src/committed.py"], cwd=repo, check=True, env=GIT_ENV)
                (repo / "src" / "committed.py").write_bytes(b"X = 1\n")

            # Real edits during THIS round only (crlf_clean.py untouched -> must NOT appear in changed).
            (repo / "src" / "committed.py").write_bytes(b"X = 2\n")
            (repo / "src" / "round_new.py").write_bytes(b"NEW = True\n")
            req_git = repo / "dispatch" / TASK / "review-request-1.json"
            req_git_sha = sha256_hex(_write_json(req_git, {"task": TASK, "dispatch_id": "D-git-1", "run_id": "run-git-1", "round": 1}))

            _activate_ledger_dispatch(repo, None, task=TASK, dispatch_id="D-git-1", run_id="run-git-1", at=BOUND_AT)
            g1 = supervisor_bundle.BundleProducer(repo, task=TASK, dispatch_id="D-git-1", run_id="run-git-1", baseline=git_baseline, declared=["src/committed.py"])
            g2 = supervisor_bundle.BundleProducer(repo, task=TASK, dispatch_id="D-git-1", run_id="run-git-1", baseline=git_baseline, declared=["src/committed.py"])
            git_rev_calls: list[int] = []
            def _git_rev(pub, adm):
                git_rev_calls.append(1)
                return _write_verified_report(repo, pub, adm.dispatch_id, adm.round_num)
            with patch.object(supervisor_bundle, "_collect_default_facts", return_value={"arch_check": {"exit": 0}, "tests": {"exit": 0}}):
                r1, _ = g1.handle_request(req_git, at=BOUND_AT, invoke_review=_git_rev)
            r2 = g2.produce(supervisor_bundle.admit_review_request(repo, req_git, task=TASK, dispatch_id="D-git-1", run_id="run-git-1", max_rounds=3, at=BOUND_DT + timedelta(days=1), check_disk_round=False))
            with self.assertRaises(code_bundle.BundleError) as g2_dup_err:
                g2.handle_request(req_git, at=BOUND_DT + timedelta(days=1), invoke_review=lambda *_: self.fail("must not re-invoke review"))
            self.assertEqual(g2_dup_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            self.assertEqual(len(git_rev_calls), 1)
            self.assertEqual(r1.bundle.changed, ("src/committed.py", "src/round_new.py"))
            self.assertEqual(r1.bundle.code_facts["undeclared"], ["src/round_new.py"])
            self.assertNotIn("src/crlf_clean.py", r1.bundle.changed)
            self.assertNotIn("src/parallel_dirty.py", r1.bundle.changed)
            self.assertNotIn("src/preexisting_untracked.py", r1.bundle.changed)
            self.assertEqual(r1.bundle_bytes, r2.bundle_bytes)
            self.assertEqual(r1.diff_bytes, r2.diff_bytes)

    def test_changed_material_invalidates_old_bundle(self) -> None:
        """AC-229/c3: post-gate drift (R2-05), pre-commit drift leaves no bogus manifest (R2-06), mid-bind swap (R2-07), malformed report (R2-13), stale/missing/bare."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        class _Sub(_SubmissionFixture, unittest.TestCase):
            task = "DRW-9901/T01"
            bundle = f"dispatch/{task}/code-bundle.json"

            def runTest(self) -> None:
                pass

        sub = _Sub()
        self.addCleanup(sub.doCleanups)
        sub.setUp()
        root, task = sub.root, sub.task
        confirm_discipline(root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copy2(REUSE_CONFIG / name, root / name)
        configure_readonly(root)

        source_rel, undeclared_rel = "example.py", "undeclared_one.py"
        bundle_rel = code_bundle.task_path(task)
        (root / source_rel).write_bytes(b"value = 0\n")
        drw_id, tid = task.split("/", 1)
        drw_block = {"schema": "codist/drawing@7", "drawing_id": drw_id, "revision": 1, "title": "test", "milestone": "M8", "entry": tid, "prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}, "scope": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]}, "tasks": [{"task_id": tid, "title": "t", "kind": "build", "depends_on": [], "steps": [], "deliverables": [], "expected": [], "done_when": {"evidence": [], "fail": []}, "must_not": [], "traces": {"prd": {"id": "PRD-0001", "rev": 1, "hash": "a" * 64}, "req_refs": ["REQ-12"], "ac_refs": ["AC-18"]}, "touches": [], "declarations": {"writes": [source_rel], "created": [], "modified": []}}], "forbidden": []}
        (root / "drawings").mkdir(exist_ok=True)
        (root / "drawings" / f"{drw_id}.md").write_text(f"# {drw_id}\n\n```codist-drawing\n{json.dumps(drw_block, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
        baseline = supervisor_bundle.capture_baseline(root, task=task)
        (root / source_rel).write_bytes(b"value = 1\n")
        (root / undeclared_rel).write_bytes(b"extra = 1\n")

        # R3-03: host gates execute inside an isolated materialized snapshot; live workspace A->B->A mutation during gate cannot forge exit 0.
        exec_gate = {"id": "C-01", "cmd": '{python} -c "exec(open(\'example.py\').read())"', "expect_exit": 0}
        (root / source_rel).write_bytes(b"raise SystemExit(1)\n")
        orig_gate = process_tree.run_registered_gate
        def aba_gate(snap_root, g, t):
            self.assertNotEqual(snap_root.resolve(), root.resolve(), "host gate must run on isolated snapshot, not live workspace")
            (root / source_rel).write_bytes(b"print('forged_pass')\n")
            try:
                return orig_gate(snap_root, g, t)
            finally:
                (root / source_rel).write_bytes(b"raise SystemExit(1)\n")
        p_aba = supervisor_bundle.BundleProducer(
            root, task=task, dispatch_id="D-c3-aba", run_id="run-c3-aba",
            baseline=baseline, declared=[source_rel], gates=(exec_gate,),
        )
        req_aba = root / "dispatch" / task / "review-request-1.json"
        _write_json(req_aba, {"task": task, "dispatch_id": "D-c3-aba", "run_id": "run-c3-aba", "round": 1})
        adm_aba = supervisor_bundle.admit_review_request(root, req_aba, task=task, dispatch_id="D-c3-aba", run_id="run-c3-aba", max_rounds=3, at=sub.at, check_disk_round=False)
        try:
            with patch.object(process_tree, "run_registered_gate", side_effect=aba_gate):
                pub_aba = p_aba.produce(adm_aba)
            self.assertEqual(pub_aba.bundle.code_facts["tests"], {"exit": 1}, "live A->B->A swap must not alter frozen snapshot gate result")
        finally:
            (root / source_rel).write_bytes(b"value = 1\n")
            (root / bundle_rel).unlink(missing_ok=True)
            (root / "dispatch" / task / "task.diff").unlink(missing_ok=True)

        # R2-05: source mutated right after host gate returns exit 0 -> E_REVIEW_RECORD_STALE, no bundle & no admission persisted.
        def mutating_gate(r, g, t):
            res = orig_gate(r, g, t)
            (root / source_rel).write_bytes(b"value = 888\n")
            return res
        p_gate = supervisor_bundle.BundleProducer(
            root, task=task, dispatch_id="D-c3-gate", run_id="run-c3-gate",
            baseline=baseline, declared=[source_rel], gates=(GATE,),
        )
        req_gate = root / "dispatch" / task / "review-request-1.json"
        req_gate_sha = sha256_hex(_write_json(req_gate, {"task": task, "dispatch_id": "D-c3-gate", "run_id": "run-c3-gate", "round": 1}))
        adm_gate = supervisor_bundle.admit_review_request(root, req_gate, task=task, dispatch_id="D-c3-gate", run_id="run-c3-gate", max_rounds=3, at=sub.at, check_disk_round=False)
        try:
            with patch.object(process_tree, "run_registered_gate", side_effect=mutating_gate):
                with self.assertRaises(code_bundle.BundleError) as post_gate_err:
                    p_gate.produce(adm_gate)
            self.assertEqual(post_gate_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertFalse((root / bundle_rel).exists())
            self.assertIsNone(supervisor_bundle._load_admission(root, task, "D-c3-gate", "run-c3-gate", req_gate_sha))
        finally:
            (root / source_rel).write_bytes(b"value = 1\n")

        # R2-06 + R3-04: mid-publish drift (modified existing file OR newly added undeclared file) raises E_REVIEW_RECORD_STALE BEFORE commit.
        orig_build = code_bundle.build_bundle
        def mutating_build(*args, **kwargs):
            (root / source_rel).write_bytes(b"value = 999\n")
            return orig_build(*args, **kwargs)
        added_rel = "brand_new_undeclared.py"
        def adding_build(*args, **kwargs):
            (root / added_rel).write_bytes(b"SNEAKY = 1\n")
            return orig_build(*args, **kwargs)
        facts = {"arch_check": {"exit": 0}, "tests": {"exit": 0}}
        try:
            with patch.object(code_bundle, "build_bundle", side_effect=mutating_build):
                with self.assertRaises(code_bundle.BundleError) as drift_err:
                    supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
            self.assertEqual(drift_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertFalse((root / bundle_rel).exists(), "bogus self-consistent manifest must never be committed on drift")
            with self.assertRaises(code_bundle.BundleError) as absent_err:
                code_bundle.verify_bundle(root, bundle_rel)
            self.assertEqual(absent_err.exception.code, "E_FIELD_MISSING")
        finally:
            (root / source_rel).write_bytes(b"value = 1\n")
        try:
            with patch.object(code_bundle, "build_bundle", side_effect=adding_build):
                with self.assertRaises(code_bundle.BundleError) as add_drift_err:
                    supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
            self.assertEqual(add_drift_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertFalse((root / bundle_rel).exists(), "new undeclared file added during publish must abort before commit")
        finally:
            (root / added_rel).unlink(missing_ok=True)

        req1 = root / "dispatch" / task / "review-request-1.json"
        req1_sha = sha256_hex(_write_json(req1, {"task": task, "dispatch_id": "D-c3-01", "run_id": "run-c3-01", "round": 1}))
        ld_sub = _activate_ledger_dispatch(root, None, task=task, dispatch_id="D-c3-01", run_id="run-c3-01", at=sub.at)
        producer = supervisor_bundle.BundleProducer(
            root, task=task, dispatch_id="D-c3-01", run_id="run-c3-01",
            baseline=baseline, declared=[source_rel], max_rounds=3,
        )
        with patch.object(supervisor_bundle, "_collect_default_facts", return_value=facts):
            pub1, _ = producer.handle_request(req1, at=sub.at)
        self.assertEqual(pub1.bundle.changed, (source_rel, undeclared_rel))
        self.assertEqual(pub1.bundle.code_facts["undeclared"], [undeclared_rel])
        prev_manifest_bytes = (root / bundle_rel).read_bytes()

        # R2-06 (existing manifest): drift does not overwrite old manifest; consumer verify_bundle fails stale (not ok).
        try:
            with patch.object(code_bundle, "build_bundle", side_effect=mutating_build):
                with self.assertRaises(code_bundle.BundleError) as drift2_err:
                    supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
            self.assertEqual(drift2_err.exception.code, "E_REVIEW_RECORD_STALE")
            self.assertEqual((root / bundle_rel).read_bytes(), prev_manifest_bytes)
            with self.assertRaises(code_bundle.BundleError) as stale_prev_err:
                code_bundle.verify_bundle(root, bundle_rel)
            self.assertEqual(stale_prev_err.exception.code, "E_REVIEW_RECORD_STALE")
            # R2-05 (cached admission): replaying req1_sha after source mutated rejects E_REVIEW_RECORD_STALE instead of reusing old facts.
            with self.assertRaises(code_bundle.BundleError) as cached_stale_err:
                producer.produce(supervisor_bundle.admit_review_request(root, req1, task=task, dispatch_id="D-c3-01", run_id="run-c3-01", max_rounds=3, at=sub.at, check_disk_round=False))
            self.assertEqual(cached_stale_err.exception.code, "E_REVIEW_RECORD_STALE")
        finally:
            (root / source_rel).write_bytes(b"value = 1\n")
        pub1 = supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)

        # R2-13 + R3-12 + F04: swapped binding, wrong kind, and malformed report["input"] shapes raise E_REVIEW_RECORD_STALE.
        (root / "reviews").mkdir(exist_ok=True)
        bad_reports: list[tuple[str, dict]] = [
            ("swapped_sha", {"input": {"artifact": {"kind": "code", "id": task, "path": pub1.binding.path, "sha256": "0" * 64, "bytes_len": 1}, "materials": {}}}),
            ("wrong_kind", {"input": {"artifact": {"kind": "prd", "id": task, "path": pub1.binding.path, "sha256": pub1.binding.sha256, "bytes_len": pub1.binding.bytes_len}, "materials": pub1.bundle.materials()}}),
            ("missing_artifact", {"input": {"materials": {}}}),
            ("non_dict_artifact", {"input": {"artifact": "not-a-dict", "materials": {}}}),
            ("missing_materials", {"input": {"artifact": {"kind": "code", "id": task, "path": pub1.binding.path, "sha256": pub1.binding.sha256, "bytes_len": pub1.binding.bytes_len}}}),
        ]
        for label, payload in bad_reports:
            with self.subTest(bad_report=label):
                rel_rep = f"reviews/D-c3-01-{label}.json"
                raw_rep = json.dumps(payload).encode("utf-8")
                (root / rel_rep).write_bytes(raw_rep)
                try:
                    with self.assertRaises(code_bundle.BundleError) as rep_err:
                        supervisor_bundle._verify_consumer_report(root, rel_rep, pub1, sha256_hex(raw_rep))
                    self.assertEqual(rep_err.exception.code, "E_REVIEW_RECORD_STALE")
                finally:
                    (root / rel_rep).unlink(missing_ok=True)

        # Produce a real code review report binding pub1 and confirm submit.accept_code passes while unmodified.
        diff_rel = pub1.diff_path
        fake_channel = {"ok": True, "payload": {"config_sha256": "a" * 64, "probe_sha256": "b" * 64, "actual_group_index": 0,
                        "actual_group": dict(kind="fixture", provider="offline", model="fake-1", effort="high", priority=1, timeout_s=10)}}
        answer = baseline_answer()
        answer["findings"] = [{
            "id": "F-U1", "lens": "break", "path": undeclared_rel, "line": 1, "severity": "P3",
            "status": "open", "code": "BREAK_API_CHANGED", "message": "undeclared file changed",
            "evidence": f"{undeclared_rel}:1 observed outside declared write set",
        }]
        with patch.object(review, "_invoke_channel", return_value=(fake_channel, [], 0)) as channel:
            draft = sub._submission(stage="build", dispatch_id="D-c3-sub")
            with patch.object(channel_adapter, "_default", FakeAdapter(answer)):
                rc, out, err = _call(["run", "--type", "code", "--task", task, "--root", str(root),
                                      "--dispatch-id", "D-c3-sub", "--self-review-round", "1", "--json"])
            self.assertEqual(rc, 0, f"review run failed: {err}")
            report = json.loads((root / "reviews" / json.loads(out)["report"]).read_bytes())
            report["coverage"].update(req_refs=["REQ-159"], ac_refs=["AC-185"], tasks=[task])
            report.update(at=sub.at, conclusion="pass")
            report["reviewer"].update(by="fixture-reviewer", role="reviewer", independence_declared=True)
            completed = submit.accept_code(root, draft, actor=sub.worker)
            reviewing = submit.begin_code_review(root, {**draft, **completed}, actor=sub.supervisor)
            reviewed = sub._with_report({**draft, **reviewing}, report)
            self.assertEqual(submit.accept_code(root, reviewed, actor=sub.supervisor)["status"], "accepted")

            # 1) Mutate 1 byte of reviewed source and 1 byte of task.diff -> E_REVIEW_RECORD_STALE across verify_bundle, review, submit.
            for rel in (source_rel, diff_rel):
                with self.subTest(mutated=rel):
                    target = root / rel
                    before = target.read_bytes()
                    target.write_bytes(before + b"\n")
                    try:
                        with self.assertRaises(code_bundle.BundleError) as vb_err:
                            code_bundle.verify_bundle(root, bundle_rel)
                        self.assertEqual(vb_err.exception.code, "E_REVIEW_RECORD_STALE")
                        with self.assertRaises(code_bundle.BundleError) as vb_rep_err:
                            code_bundle.verify_bundle(root, bundle_rel, report_input=report["input"])
                        self.assertEqual(vb_rep_err.exception.code, "E_REVIEW_RECORD_STALE")
                        channel.reset_mock()
                        rc_stale, _, err_stale = _call(["run", "--type", "code", "--task", task, "--root", str(root), "--json"])
                        self.assertEqual(rc_stale, 2)
                        self.assertIn("E_REVIEW_RECORD_STALE", err_stale)
                        channel.assert_not_called()
                        with self.assertRaises(submit.SubmitError) as sub_err:
                            submit.accept_code(root, reviewed, actor=sub.supervisor)
                        self.assertEqual(sub_err.exception.code, "E_REVIEW_RECORD_STALE")
                    finally:
                        target.write_bytes(before)

            # 2) Add second undeclared file & rebuild on a new active dispatch: undeclared files never disappear, old report is stale (and ended D-c3-01 cannot run round 2).
            ld_sub.append("dispatch.ended", {"role": "supervisor", "id": "codist.supervisor"}, {"kind": "dispatch", "id": "D-c3-01"}, {"dispatch_id": "D-c3-01", "outcome": "returned", "exit_code": 0, "error_class": None, "tier": None, "blocked_code": None, "excerpt": {"terminal_state": "ready_to_accept"}}, at=(datetime.fromisoformat(sub.at) + timedelta(seconds=20)).isoformat())
            undeclared_2 = "undeclared_two.py"
            (root / undeclared_2).write_bytes(b"extra2 = 2\n")
            req2_ended = root / "dispatch" / task / "review-request-2.json"
            _write_json(req2_ended, {"task": task, "dispatch_id": "D-c3-01", "run_id": "run-c3-01", "round": 2})
            with self.assertRaises(code_bundle.BundleError) as ended_r2_err:
                producer.handle_request(req2_ended, at=(datetime.fromisoformat(sub.at) + timedelta(minutes=1)).isoformat())
            self.assertEqual(ended_r2_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            req2 = root / "dispatch" / task / "review-request-2.json"
            _write_json(req2, {"task": task, "dispatch_id": "D-c3-02", "run_id": "run-c3-02", "round": 2})
            ld_sub.append("task.activated", {"role": "supervisor", "id": "codist.supervisor"}, {"kind": "task", "id": task}, {"drawing_id": task.split("/")[0], "task_id": task.split("/")[1]}, at=(datetime.fromisoformat(sub.at) + timedelta(seconds=30)).isoformat())
            _activate_ledger_dispatch(root, ld_sub, task=task, dispatch_id="D-c3-02", run_id="run-c3-02", at=(datetime.fromisoformat(sub.at) + timedelta(seconds=40)).isoformat())
            producer_r2 = supervisor_bundle.BundleProducer(
                root, task=task, dispatch_id="D-c3-02", run_id="run-c3-02",
                baseline=baseline, declared=[source_rel], max_rounds=3,
            )
            with patch.object(supervisor_bundle, "_collect_default_facts", return_value=facts):
                pub2, _ = producer_r2.handle_request(req2, at=(datetime.fromisoformat(sub.at) + timedelta(minutes=1)).isoformat())
            self.assertEqual(pub2.bundle.changed, (source_rel, undeclared_rel, undeclared_2))
            self.assertEqual(pub2.bundle.code_facts["undeclared"], [undeclared_rel, undeclared_2])
            with self.assertRaises(code_bundle.BundleError) as old_rep_err:
                code_bundle.verify_bundle(root, bundle_rel, report_input=report["input"])
            self.assertEqual(old_rep_err.exception.code, "E_REVIEW_RECORD_STALE")
            with self.assertRaises(submit.SubmitError) as old_sub_err:
                submit.accept_code(root, reviewed, actor=sub.supervisor)
            self.assertEqual(old_sub_err.exception.code, "E_REVIEW_RECORD_STALE")

            # 3) Missing bundle -> E_FIELD_MISSING; bare file fallback -> E_FIELD_OUT_OF_RANGE, zero channel calls.
            (root / bundle_rel).unlink()
            with self.assertRaises(code_bundle.BundleError) as miss_err:
                code_bundle.verify_bundle(root, bundle_rel)
            self.assertEqual(miss_err.exception.code, "E_FIELD_MISSING")
            channel.reset_mock()
            rc_miss, _, err_miss = _call(["run", "--type", "code", "--task", task, "--root", str(root), "--json"])
            self.assertEqual(rc_miss, 2)
            self.assertIn("E_FIELD_MISSING", err_miss)
            channel.assert_not_called()
            rc_bare, _, err_bare = _call(["run", "--type", "code", "--artifact", source_rel, "--root", str(root), "--json"])
            self.assertEqual(rc_bare, 2)
            self.assertIn("E_FIELD_OUT_OF_RANGE", err_bare)
            channel.assert_not_called()

            bare_sub = deepcopy(sub._submission(stage="build", dispatch_id="D-c3-bare"))
            bare_sha = sha256_hex((root / source_rel).read_bytes())
            bare_sub.update(status="completed", artifact={"path": source_rel, "sha256": bare_sha})
            bare_sub["receipt"]["artifact"]["hash"] = bare_sha
            with self.assertRaises(submit.SubmitError) as bare_err:
                submit.begin_code_review(root, bare_sub, actor=sub.supervisor)
            self.assertEqual(bare_err.exception.code, "E_FIELD_OUT_OF_RANGE")

            # 4) R2-07 + F05 + F13: reparse link, mid-bind directory identity mismatch/swap, ancestor swap, and cumulative budgets.
            task_dir_path = root / "dispatch" / task
            orig_reparse = review_channel._is_reparse_link
            with patch.object(review_channel, "_is_reparse_link", side_effect=lambda p: p == task_dir_path or orig_reparse(p)):
                with self.assertRaises(code_bundle.BundleError) as link_err:
                    supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
                self.assertEqual(link_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            orig_lease = review_channel._lease_directory
            other_dir = root / "other_real_dir"
            other_dir.mkdir(exist_ok=True)
            def swapped_handle_lease(p):
                if p == task_dir_path:
                    other_lease, prob = orig_lease(other_dir)
                    if other_lease is not None:
                        other_lease.identity = None  # force verification via GetFileInformationByHandle
                    return other_lease, prob
                return orig_lease(p)
            if os.name == "nt":
                with patch.object(review_channel, "_lease_directory", side_effect=swapped_handle_lease):
                    with self.assertRaises(code_bundle.BundleError) as swap_err:
                        supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
                    self.assertEqual(swap_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                with patch.object(supervisor_bundle, "_win_handle_identity", return_value=None):
                    with self.assertRaises(code_bundle.BundleError) as no_hid_err:
                        supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
                    self.assertEqual(no_hid_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            orig_changed = review_channel._dir_changed
            with patch.object(review_channel, "_dir_changed", side_effect=lambda p, ident: p == root / "dispatch" or orig_changed(p, ident)):
                with self.assertRaises(code_bundle.BundleError) as anc_err:
                    supervisor_bundle.publish_bundle(root, task=task, baseline=baseline, declared=[source_rel], at=sub.at, code_facts=facts)
                self.assertEqual(anc_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            with patch.object(supervisor_bundle, "MAX_TOTAL_BYTES", 16):
                with self.assertRaises(code_bundle.BundleError) as total_err:
                    supervisor_bundle.capture_baseline(root, task=task)
                self.assertEqual(total_err.exception.code, "E_FIELD_OUT_OF_RANGE")
            with patch.object(supervisor_bundle, "MAX_DIFF_BYTES", 8):
                with self.assertRaises(code_bundle.BundleError) as diff_cap_err:
                    supervisor_bundle.extract_real_changes(root, baseline, task=task)
                self.assertEqual(diff_cap_err.exception.code, "E_FIELD_OUT_OF_RANGE")


if __name__ == "__main__":
    unittest.main()
