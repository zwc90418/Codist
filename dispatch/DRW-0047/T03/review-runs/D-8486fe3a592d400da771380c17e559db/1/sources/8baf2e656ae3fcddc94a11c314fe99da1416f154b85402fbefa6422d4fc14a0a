"""Offline tests for DRW-0045/T01 host-executed review bridge (REQ-182 / AC-208)."""

from __future__ import annotations

import contextlib
import ctypes
import hashlib
import io
import json
import os
import subprocess
import sys
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from difflib import diff_bytes, unified_diff
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from codist import agents_config, channel_adapter, code_bundle, review, review_channel, review_report, review_schema, worker, worker_prompt
from tests.review_fakes import FakeAdapter, baseline_answer, confirm_discipline

SEED_AT = "2026-11-29T01:00:00+08:00"
TASK = "DRW-0045/T01"
DISPATCH_ID = "D-bridge-001"
RUN_ID = "run-bridge-001"


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _valid_stub_report(cwd: Path, task: str, dispatch_id: str, round_num: int) -> dict:
    resolved = agents_config.resolve(cwd, include_legacy=False)
    cfg_sha = resolved.config_digest
    grp = resolved.review["code"][0]
    b_rel = f"dispatch/{task}/code-bundle.json"
    b_raw = (cwd / b_rel).read_bytes()
    bundle_obj = json.loads(b_raw.decode("utf-8"))
    files_map = {item["path"]: item["sha256"] for item in bundle_obj["files"]}
    diff_sha = files_map[bundle_obj["code_facts"]["diff_path"]]
    materials = {"diff": diff_sha, **{f"file:{p}": s for p, s in files_map.items()}}
    ch_proof = {"group_index": 0, "provider": grp["provider"], "model": grp["model"], "read_only": "declared"}

    def _materialize(rd: int, *, write_public: bool) -> tuple[dict, bytes, bytes]:
        run_base = f"dispatch/{task}/review-runs/{dispatch_id}/{rd}"
        run_dir = cwd / run_base
        rep_rel = f"reviews/{dispatch_id}.json" if rd == 1 else f"reviews/{dispatch_id}-r{rd}.json"
        cand_path, ans_rel = run_dir / "candidate.json", f"{run_base}/lens-answer.json"
        ans_path = cwd / ans_rel
        if write_public and cand_path.is_file() and ans_path.is_file() and (cwd / rep_rel).is_file():
            raw = cand_path.read_bytes()
            return json.loads(raw.decode("utf-8")), raw, ans_path.read_bytes()
        prior_entry: dict | None = None
        if rd > 1:
            _, prev_raw, prev_ans = _materialize(rd - 1, write_public=True)
            prior_entry = {
                "path": f"dispatch/{task}/review-runs/{dispatch_id}/{rd - 1}/candidate.json",
                "report_sha256": hashlib.sha256(prev_raw).hexdigest(),
                "answer_sha256": hashlib.sha256(prev_ans).hexdigest(),
            }
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "code-bundle.json").write_bytes(b_raw)
        src_dir = run_dir / "sources"
        src_dir.mkdir(parents=True, exist_ok=True)
        for ch_path in bundle_obj["changed"]:
            (src_dir / files_map[ch_path]).write_bytes((cwd / ch_path).read_bytes())
        ans_obj = baseline_answer()
        ans_raw = json.dumps(ans_obj, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ans_path.write_bytes(ans_raw)
        inp: dict = {
            "artifact": {
                "kind": "code", "id": task, "rev": 1,
                "label": b_rel,
                "sha256": hashlib.sha256(b_raw).hexdigest(), "bytes_len": len(b_raw),
                "path": b_rel,
            },
            "lens_answer": {"path": ans_rel, "sha256": hashlib.sha256(ans_raw).hexdigest(), "bytes_len": len(ans_raw)},
            "pins": [],
            "rubric": review_schema.RUBRIC,
            "run_report": rep_rel,
            "materials": dict(materials),
        }
        lenses_obj: dict = {
            "dispatch_id": dispatch_id, "round": rd, "answer": ans_obj, "channel": dict(ch_proof),
            "trace_coverage": "verified" if rd == 1 else "out-of-scope",
            "verdict": {"arch": "accepted", "biz": "accepted", "break": "accepted"},
        }
        if prior_entry is not None:
            inp["prior"] = prior_entry
            lenses_obj["prior_report_sha256"] = prior_entry["report_sha256"]
            lenses_obj["delta_diff_sha256"] = diff_sha
        doc = {
            "schema": review_schema.SCHEMA,
            "type": "code",
            "mode": "baseline" if rd == 1 else "delta",
            "stage": "已完工",
            "input": inp,
            "coverage": {"anchors": [], "req_refs": ["REQ-182"], "ac_refs": ["AC-208"], "tasks": [task]},
            "findings": list(ans_obj["findings"]),
            "exits": [],
            "conclusion": "pass",
            "reviewer": {"by": "codist.review", "role": "reviewer", "independence_declared": True, "channel": dict(ch_proof)},
            "rubric": {
                "run_channel": {"probe": {"actual_group_index": 0, "actual_group": {"kind": grp["channel"], "provider": grp["provider"], "model": grp["model"]}, "config_sha256": cfg_sha}},
                "lenses": lenses_obj,
            },
            "at": SEED_AT,
            "brief": f"stub code review round {rd}",
        }
        doc_raw = json.dumps(doc, ensure_ascii=False).encode("utf-8")
        cand_path.write_bytes(doc_raw)
        if write_public:
            pub = cwd / rep_rel
            pub.parent.mkdir(parents=True, exist_ok=True)
            pub.write_bytes(doc_raw)
        return doc, doc_raw, ans_raw

    doc, _, _ = _materialize(round_num, write_public=False)
    return doc


def _build_task_bundle(root: Path, task: str = TASK, content: bytes = b"value = 1\n") -> tuple[Path, Path]:
    source = root / "example.py"
    source.write_bytes(content)
    manifest = root / code_bundle.task_path(task)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    diff_file = manifest.with_name("task.diff")
    diff_file.write_bytes(b"".join(diff_bytes(
        unified_diff, [], source.read_bytes().splitlines(keepends=True),
        fromfile=b"/dev/null", tofile=b"b/example.py",
    )))
    drawing_id, task_id = task.split("/")
    bundle = code_bundle.build_bundle(
        root, drawing_id, task_id, ["example.py"], ["example.py"],
        {"diff_path": diff_file.relative_to(root).as_posix(), "arch_check": {"exit": 0}, "tests": {"exit": 0}},
        SEED_AT,
    )
    manifest.write_bytes(bundle.to_bytes())
    return manifest, diff_file


def _in_process_review_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = review.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetExitCodeProcess.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.CloseHandle.restype = wintypes.BOOL
        handle = k32.OpenProcess(0x1000, False, pid)
        if not handle:
            err = ctypes.get_last_error()
            if err == 87:  # ERROR_INVALID_PARAMETER: PID no longer exists
                return False
            raise OSError(err, f"OpenProcess({pid}) failed with WinError {err}")
        try:
            code = wintypes.DWORD(0)
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)):
                err = ctypes.get_last_error()
                raise OSError(err, f"GetExitCodeProcess({pid}) failed with WinError {err}")
            return code.value == 259
        finally:
            k32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def _wait_for_pids(marker: Path, expected: int = 2, deadline_s: float = 15.0) -> list[int]:
    end = time.monotonic() + deadline_s
    while time.monotonic() < end:
        if marker.is_file():
            lines = [line.strip() for line in marker.read_text(encoding="utf-8").splitlines() if line.strip()]
            if len(lines) >= expected:
                return [int(line) for line in lines[:expected]]
        time.sleep(0.05)
    raise AssertionError(f"timed out waiting for {expected} pids in {marker}")


def _wait_dead(pids: list[int], deadline_s: float = 5.0) -> None:
    end = time.monotonic() + deadline_s
    while time.monotonic() < end:
        if not any(_pid_alive(pid) for pid in pids):
            return
        time.sleep(0.05)
    alive = [pid for pid in pids if _pid_alive(pid)]
    raise AssertionError(f"orphan process(es) still alive: {alive}")


class _FakeClock:
    def __init__(self, start: datetime) -> None:
        self._now = start
        self._lock = threading.Lock()

    def __call__(self) -> datetime:
        with self._lock:
            return self._now

    def advance(self, seconds: float) -> datetime:
        with self._lock:
            self._now = self._now + timedelta(seconds=seconds)
            return self._now


class HostReview(unittest.TestCase):
    def setUp(self) -> None:
        temporary = self.enterContext(TemporaryDirectory())
        base = Path(temporary).resolve()
        self.codist_home = base / "codist-home"
        self.root = base / "repo"
        self.root.mkdir()
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.clock = _FakeClock(datetime.fromisoformat(SEED_AT))

    def _seed_fake_repo(self, *, model: str = "configured-fake", max_rounds: int = 3) -> Path:
        confirm_discipline(self.root)
        _write_json(self.root / ".codist" / "agents.json", {
            "review": [{
                "channel": "fake",
                "provider": "offline-host",
                "model": model,
                "effort": "high",
                "priority": 1,
                "timeout_s": 10,
                "read_only": True,
            }],
            "max_self_review_rounds": max_rounds,
        })
        _build_task_bundle(self.root, TASK)
        return self.root / "dispatch" / TASK

    def _request_path(self, suffix: object = 1) -> Path:
        return self.root / "dispatch" / TASK / f"review-request-{suffix}.json"

    def _receipt_path(self, suffix: object = 1) -> Path:
        return self.root / "dispatch" / TASK / f"review-result-{suffix}.json"

    def test_bad_binding_rejected(self) -> None:
        """AC-208/c1: missing fields, mismatched binding, round > limit, bad type, duplicate round -> E_FIELD_OUT_OF_RANGE, zero launches."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(max_rounds=2)
        adapter = FakeAdapter(baseline_answer())
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
            max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        base_req = {"task": TASK, "dispatch_id": DISPATCH_ID, "run_id": RUN_ID, "round": 1}

        bad_cases: list[tuple[str, object, object]] = [
            ("missing_task", 1, {k: v for k, v in base_req.items() if k != "task"}),
            ("missing_dispatch_id", 1, {k: v for k, v in base_req.items() if k != "dispatch_id"}),
            ("missing_run_id", 1, {k: v for k, v in base_req.items() if k != "run_id"}),
            ("missing_round", 1, {k: v for k, v in base_req.items() if k != "round"}),
            ("wrong_run_id", 1, {**base_req, "run_id": "run-other"}),
            ("wrong_task", 1, {**base_req, "task": "DRW-9999/T99"}),
            ("wrong_dispatch_id", 1, {**base_req, "dispatch_id": "D-other"}),
            ("round_over_limit", 3, {**base_req, "round": 3}),
            ("round_zero", 0, {**base_req, "round": 0}),
            ("round_bool", 1, {**base_req, "round": True}),
            ("round_filename_mismatch", 1, {**base_req, "round": 2}),
            ("bad_type", 1, {**base_req, "type": "custom"}),
            ("non_dict", 1, ["not", "an", "object"]),
        ]
        with patch.object(channel_adapter, "_default", adapter):
            for name, suffix, payload in bad_cases:
                with self.subTest(case=name):
                    req = self._request_path(suffix)
                    _write_json(req, payload)
                    receipt = host.process_request(req)
                    self.assertFalse(receipt["ok"])
                    self.assertEqual(receipt["status"], "rejected")
                    self.assertEqual(receipt["code"], "E_FIELD_OUT_OF_RANGE")
                    self.assertIsNone(receipt["report"])
                    self.assertEqual(host.launch_count, 0)
                    self.assertEqual(adapter.calls, [])
                    self.assertFalse((self.root / "reviews").exists() and list((self.root / "reviews").glob("*.json")))
                    saved = json.loads(self._receipt_path(suffix).read_bytes())
                    self.assertEqual(saved, receipt)
                    self.assertEqual(receipt["bound_run_id"], RUN_ID)
                    self.assertEqual(receipt["bound_dispatch_id"], DISPATCH_ID)
                    self.assertTrue(len(receipt["request_sha256"]) == 64)
                    if name == "wrong_run_id":
                        self.assertEqual(receipt["run_id"], "run-other")
                    req.unlink()
                    self._receipt_path(suffix).unlink()

            # Oversized (>64 KiB) request is rejected once with matching round + streamed request_sha256, then deduplicated (F-07 & F-12).
            oversized = self._request_path(1)
            oversized_bytes = b"{" + b" " * 70000 + b"}"
            oversized.write_bytes(oversized_bytes)
            first_over = host.poll_once()
            self.assertEqual(len(first_over), 1)
            self.assertEqual((first_over[0]["ok"], first_over[0]["status"], first_over[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(first_over[0]["round"], 1)
            self.assertEqual(first_over[0]["bound_dispatch_id"], DISPATCH_ID)
            self.assertEqual(first_over[0]["bound_run_id"], RUN_ID)
            self.assertEqual(first_over[0]["request_sha256"], hashlib.sha256(oversized_bytes).hexdigest())
            self.assertEqual(host.launch_count, 0)
            self.assertEqual(host.poll_once(), [])
            oversized.unlink()
            self._receipt_path(1).unlink()

            # Lone unicode surrogate in unknown key is cleanly rejected without crashing or leaking handles (F-02).
            surr = self._request_path(1)
            surr.write_bytes(
                ('{"task":"' + TASK + '","dispatch_id":"' + DISPATCH_ID + '","run_id":"' + RUN_ID + '","round":1,"bad\\ud800":1}').encode("utf-8")
            )
            surr_res = host.process_request(surr)
            self.assertEqual((surr_res["ok"], surr_res["status"], surr_res["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertTrue(self._receipt_path(1).is_file())
            surr.unlink()
            self._receipt_path(1).unlink()

            # Pre-existing stale request from a prior run does not clobber review-result-1.json on new session startup (F-05).
            stale_req = self._request_path(1)
            old_rcpt = self._receipt_path(1)
            _write_json(stale_req, {**base_req, "run_id": "run-previous", "dispatch_id": "D-previous"})
            _write_json(old_rcpt, {"sentinel": "keep-prior-receipt"})
            fresh_host = review_channel.HostReview(
                self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
                max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
            )
            self.assertEqual(fresh_host.poll_once(), [])
            self.assertEqual(json.loads(old_rcpt.read_bytes()), {"sentinel": "keep-prior-receipt"})
            stale_req.unlink()
            old_rcpt.unlink()

            # Pre-existing request missing run_id is NOT treated as a stale foreign run; first poll must reject it (F-14).
            _write_json(stale_req, {"task": TASK, "dispatch_id": DISPATCH_ID, "round": 1})
            missing_host = review_channel.HostReview(
                self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
                max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
            )
            missing_res = missing_host.poll_once()
            self.assertEqual(len(missing_res), 1)
            self.assertEqual((missing_res[0]["ok"], missing_res[0]["status"], missing_res[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(missing_host.launch_count, 0)
            stale_req.unlink()
            old_rcpt.unlink()

            # UTF-8 BOM and malformed JSON are also rejected with E_FIELD_OUT_OF_RANGE and zero launches.
            for name, raw in (("bom", b"\xef\xbb\xbf" + json.dumps(base_req).encode("utf-8")), ("broken_json", b"{bad")):
                with self.subTest(case=name):
                    req = self._request_path(1)
                    req.write_bytes(raw)
                    receipt = host.process_request(req)
                    self.assertEqual((receipt["ok"], receipt["status"], receipt["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                    self.assertEqual(host.launch_count, 0)
                    req.unlink()
                    self._receipt_path(1).unlink()

            # Valid request omitting `type` defaults to `code` and succeeds once.
            req1 = self._request_path(1)
            _write_json(req1, base_req)
            first = host.poll_once()
            self.assertEqual(len(first), 1)
            self.assertTrue(first[0]["ok"], first[0])
            self.assertEqual(first[0]["type"], "code")
            self.assertEqual(first[0]["report"], f"reviews/{DISPATCH_ID}.json")
            self.assertEqual(host.launch_count, 1)
            report_file = self.root / "reviews" / f"{DISPATCH_ID}.json"
            original_report = report_file.read_bytes()

            # Untouched request on subsequent poll is a no-op (not re-executed, not rejected).
            self.assertEqual(host.poll_once(), [])
            self.assertEqual(host.launch_count, 1)

            # Duplicate delivery of round 1 (rewritten request + poll_once AND direct process_request) -> rejected, zero new launches.
            _write_json(req1, {**base_req, "type": "code"})
            dup_poll = host.poll_once()
            self.assertEqual(len(dup_poll), 1)
            self.assertEqual((dup_poll[0]["ok"], dup_poll[0]["status"], dup_poll[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(host.launch_count, 1)
            self.assertEqual(len(adapter.calls), 1)
            self.assertEqual(report_file.read_bytes(), original_report)

            dup_direct = host.process_request(req1)
            self.assertEqual((dup_direct["ok"], dup_direct["status"], dup_direct["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(host.launch_count, 1)
            self.assertEqual(report_file.read_bytes(), original_report)

    def test_group_choice_ignored(self) -> None:
        """AC-208/c2: unauthorized group/model/rubric/report fields are ignored and recorded in ignored_fields."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="host-configured-model")
        adapter = FakeAdapter(baseline_answer())
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        req1 = self._request_path(1)
        _write_json(req1, {
            "task": TASK,
            "dispatch_id": DISPATCH_ID,
            "run_id": RUN_ID,
            "round": 1,
            "group": "worker-picked-group",
            "channel": "codex",
            "provider": "worker-provider",
            "model": "worker-picked-model",
            "rubric": "worker-custom-rubric",
            "report": "reviews/hijacked.json",
            "report_path": "reviews/hijacked-2.json",
        })
        with patch.object(channel_adapter, "_default", adapter):
            receipts = host.poll_once()

        self.assertEqual(len(receipts), 1)
        receipt = receipts[0]
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(receipt["status"], "completed")
        self.assertEqual(receipt["report"], f"reviews/{DISPATCH_ID}.json")
        self.assertEqual(
            receipt["ignored_fields"],
            ["channel", "group", "model", "provider", "report", "report_path", "rubric"],
        )
        self.assertEqual(len(adapter.calls), 1)
        self.assertEqual(adapter.calls[0][0]["model"], "host-configured-model")
        self.assertFalse((self.root / "reviews" / "hijacked.json").exists())
        self.assertFalse((self.root / "reviews" / "hijacked-2.json").exists())

        report_path = self.root / "reviews" / f"{DISPATCH_ID}.json"
        self.assertTrue(report_path.is_file())
        doc = json.loads(report_path.read_bytes())
        self.assertEqual(doc["reviewer"]["channel"]["model"], "host-configured-model")
        self.assertEqual(doc["rubric"]["run_channel"]["probe"]["actual_group"]["model"], "host-configured-model")
        self.assertEqual(doc["input"]["rubric"], review_schema.RUBRIC)

        check_rc, _, check_err = _in_process_review_runner(["check", "--type", "code", "--root", str(self.root)], self.root)
        self.assertEqual(check_rc, 0, check_err)

    def test_timeout_and_no_orphan(self) -> None:
        """AC-208/c3: hard timeout (default 900s via injected clock) produces distinguishable receipt and kills process tree; session exit leaves no orphans."""
        confirm_discipline(self.root)
        _build_task_bundle(self.root, TASK)
        marker_timeout = self.root.parent / "pids-timeout.txt"
        marker_exit = self.root.parent / "pids-exit.txt"
        sleeper_script = self.root.parent / "offline_sleeper.py"
        sleeper_script.write_text(
            "import os, subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            "with open(sys.argv[1], 'w', encoding='utf-8') as fh:\n"
            "    fh.write(f'{os.getpid()}\\n{child.pid}\\n')\n"
            "    fh.flush()\n"
            "time.sleep(60)\n",
            encoding="utf-8",
        )

        # Part 1: Hard timeout with default 900s driven solely by injected clock.
        _write_json(self.root / ".codist" / "agents.json", {
            "review": [{
                "channel": "custom-cli",
                "provider": "offline-hang",
                "model": "hang-1",
                "effort": "high",
                "priority": 1,
                "timeout_s": 120,
                "read_only": True,
                "argv": [sys.executable, str(sleeper_script), str(marker_timeout)],
            }],
            "max_self_review_rounds": 3,
        })
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
            now=self.clock, poll_interval_s=0.02, auto_start=False,
        )
        self.assertEqual(host.timeout_s, 900)
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": DISPATCH_ID, "run_id": RUN_ID, "round": 1})
        box: list[dict] = []
        worker_thread = threading.Thread(target=lambda: box.extend(host.poll_once()), daemon=True)
        worker_thread.start()
        pids_timeout = _wait_for_pids(marker_timeout)
        self.assertTrue(all(_pid_alive(pid) for pid in pids_timeout), f"expected live timeout pids: {pids_timeout}")
        self.clock.advance(901)
        worker_thread.join(timeout=10)
        self.assertFalse(worker_thread.is_alive(), "timeout did not terminate review run")
        self.assertEqual(len(box), 1)
        receipt = box[0]
        self.assertFalse(receipt["ok"])
        self.assertEqual(receipt["status"], "timed_out")
        self.assertEqual(receipt["reason"], "timeout")
        self.assertEqual(receipt["error_kind"], "system_fault")
        self.assertIsNone(receipt["report"])
        self.assertEqual(json.loads(self._receipt_path(1).read_bytes()), receipt)
        self.assertFalse((self.root / "reviews" / f"{DISPATCH_ID}.json").exists())
        _wait_dead(pids_timeout)

        # Part 2: Exiting HostReview context manager kills active review subprocess and its descendants.
        _write_json(self.root / ".codist" / "agents.json", {
            "review": [{
                "channel": "custom-cli",
                "provider": "offline-hang",
                "model": "hang-2",
                "effort": "high",
                "priority": 1,
                "timeout_s": 120,
                "read_only": True,
                "argv": [sys.executable, str(sleeper_script), str(marker_exit)],
            }],
            "max_self_review_rounds": 3,
        })
        self._request_path(1).unlink()
        self._receipt_path(1).unlink()
        with review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-bridge-exit", run_id="run-bridge-exit",
            now=self.clock, poll_interval_s=0.02,
        ):
            _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-bridge-exit", "run_id": "run-bridge-exit", "round": 1})
            pids_exit = _wait_for_pids(marker_exit)
            self.assertTrue(all(_pid_alive(pid) for pid in pids_exit), f"expected live exit pids: {pids_exit}")
        _wait_dead(pids_exit)
        self.assertFalse((self.root / "reviews" / "D-bridge-exit.json").exists())

        # Part 3: Process finishing right after crossing the deadline is still timed_out, never completed (F-03).
        _write_json(self.root / ".codist" / "agents.json", {
            "review": [{
                "channel": "fake", "provider": "offline", "model": "late-1",
                "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
            }],
            "max_self_review_rounds": 3,
        })
        self._request_path(1).unlink(missing_ok=True)
        self._receipt_path(1).unlink(missing_ok=True)
        late_clock = _FakeClock(datetime.fromisoformat(SEED_AT))
        adapter = FakeAdapter(baseline_answer())

        def late_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            res = _in_process_review_runner(argv, cwd)
            late_clock.advance(905)
            return res

        late_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-bridge-late", run_id="run-bridge-late",
            now=late_clock, runner=late_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-bridge-late", "run_id": "run-bridge-late", "round": 1})
        with patch.object(channel_adapter, "_default", adapter):
            late_res = late_host.poll_once()
        self.assertEqual(len(late_res), 1)
        self.assertFalse(late_res[0]["ok"])
        self.assertEqual(late_res[0]["status"], "timed_out")
        self.assertEqual(late_res[0]["reason"], "timeout")
        self.assertIsNone(late_res[0]["report"])
        # F-13: even if review.main wrote the report before deadline check, worker._round_report MUST reject it for release.
        self.assertTrue((self.root / "reviews" / "D-bridge-late.json").is_file())
        late_prepared = worker.PreparedRun(
            root=self.root, run_dir=self.root / "run" / "workers" / "run-bridge-late", run_id="run-bridge-late",
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest="0" * 64, l1_bytes=0, gates=(), dispatch_id="D-bridge-late", head_hash=None,
        )
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, "D-bridge-late", "run-bridge-late", "reviews/D-bridge-late.json"))
        self.assertIsNone(worker._round_report(late_prepared))

    def test_offline_fake_channel(self) -> None:
        """AC-208/c4: fake channel runs offline (socket blocked) across multi-round and worker.execute_prepared lifecycle."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="fake-offline-v1", max_rounds=3)
        adapter = FakeAdapter(baseline_answer())

        # Round 1 -> reviews/<dispatch>.json, Round 2 -> reviews/<dispatch>-r2.json.
        with patch.object(channel_adapter, "_default", adapter):
            host = review_channel.HostReview(
                self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
                now=self.clock, runner=_in_process_review_runner, auto_start=False,
            )
            _write_json(self._request_path(1), {"task": TASK, "dispatch_id": DISPATCH_ID, "run_id": RUN_ID, "round": 1})
            r1 = host.poll_once()
            self.assertEqual(len(r1), 1)
            self.assertTrue(r1[0]["ok"], r1[0])
            self.assertEqual(r1[0]["report"], f"reviews/{DISPATCH_ID}.json")
            self.assertTrue((self.root / "reviews" / f"{DISPATCH_ID}.json").is_file())

            # Update source + bundle for round 2 delta review.
            self.clock.advance(60)
            _build_task_bundle(self.root, TASK, content=b"value = 2\n")
            delta_answer = baseline_answer()
            delta_answer["lenses"]["biz"]["coverage"] = []
            adapter.answer = delta_answer
            _write_json(self._request_path(2), {"task": TASK, "dispatch_id": DISPATCH_ID, "run_id": RUN_ID, "round": 2})
            r2 = host.poll_once()
            self.assertEqual(len(r2), 1)
            self.assertTrue(r2[0]["ok"], r2[0])
            self.assertEqual(r2[0]["report"], f"reviews/{DISPATCH_ID}-r2.json")
            self.assertTrue((self.root / "reviews" / f"{DISPATCH_ID}-r2.json").is_file())

        # End-to-end through worker.execute_prepared: zero requests -> zero review launches; with request -> host executes.
        for with_request in (False, True):
            with self.subTest(worker_with_request=with_request):
                with TemporaryDirectory() as tmp:
                    repo = Path(tmp).resolve()
                    confirm_discipline(repo)
                    _write_json(repo / ".codist" / "agents.json", {
                        "review": [{
                            "channel": "fake", "provider": "offline", "model": "rev-m",
                            "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                        }],
                        "worker": {"code": [{
                            "channel": "fake", "provider": "offline", "model": "wrk-m",
                            "effort": "high", "priority": 1, "timeout_s": 10,
                        }]},
                        "max_self_review_rounds": 3,
                    })
                    _build_task_bundle(repo, TASK)
                    did, rid = "D-exec-01", "run-exec-01"
                    run_dir = repo / "run" / "workers" / rid
                    prepared = worker.PreparedRun(
                        root=repo, run_dir=run_dir, run_id=rid,
                        route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                        prompt="offline test prompt",
                        group={"channel": "fake", "provider": "offline", "model": "wrk-m", "effort": "high", "priority": 1, "timeout_s": 10},
                        config_digest=agents_config.resolve(repo).config_digest, l1_bytes=64, gates=(), dispatch_id=did, head_hash=None,
                    )
                    review_adapter = FakeAdapter(baseline_answer())
                    runner_calls: list[list[str]] = []

                    def counting_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                        runner_calls.append(list(argv))
                        return _in_process_review_runner(argv, cwd)

                    def fake_worker_execute(group, request):
                        if request.read_only:
                            return review_adapter.execute(group, request)
                        if with_request:
                            req = repo / "dispatch" / TASK / "review-request-1.json"
                            rcpt = repo / "dispatch" / TASK / "review-result-1.json"
                            _write_json(req, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                            end = time.monotonic() + 5.0
                            while not rcpt.is_file() and time.monotonic() < end:
                                time.sleep(0.01)
                            if not rcpt.is_file():
                                raise AssertionError("host bridge did not write review-result-1.json during worker execution")
                        return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

                    with (
                        patch.object(review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(counting_runner)),
                        patch.object(channel_adapter, "execute", side_effect=fake_worker_execute),
                        patch.object(channel_adapter, "_default", review_adapter),
                    ):
                        outcome = worker.execute_prepared(prepared, self.clock)
                    self.assertEqual(outcome["terminal_state"], "ready_to_accept")
                    if with_request:
                        self.assertEqual(len(runner_calls), 1)
                        self.assertTrue((repo / "reviews" / f"{did}.json").is_file())
                        rcpt_data = json.loads((repo / "dispatch" / TASK / "review-result-1.json").read_bytes())
                        self.assertTrue(rcpt_data["ok"])
                        self.assertEqual((rcpt_data["dispatch_id"], rcpt_data["run_id"]), (did, rid))
                    else:
                        self.assertEqual(runner_calls, [])
                        self.assertFalse((repo / "reviews" / f"{did}.json").exists())

        # F-04 (AC-208/c4): real isolated subprocess boundary with `channel: "fake"` review group (no _DEFAULT_RUNNER override) completes offline and verifies report hash.
        with self.subTest(worker_real_subprocess=True):
            with TemporaryDirectory() as tmp:
                base_s = Path(tmp).resolve()
                repo = base_s / "repo"
                repo.mkdir()
                fake_ans_file = base_s / "host-fake-answer.json"
                fake_ans_file.write_text(json.dumps(baseline_answer(), ensure_ascii=False), encoding="utf-8")
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{
                        "channel": "fake", "provider": "offline-fake", "model": "fake-subproc-v1",
                        "effort": "high", "priority": 1, "timeout_s": 30, "read_only": True,
                    }],
                    "worker": {"code": [{
                        "channel": "fake", "provider": "offline", "model": "wrk-m",
                        "effort": "high", "priority": 1, "timeout_s": 10,
                    }]},
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                did_s, rid_s = "D-subproc-01", "run-subproc-01"
                run_dir_s = repo / "run" / "workers" / rid_s
                prepared_s = worker.PreparedRun(
                    root=repo, run_dir=run_dir_s, run_id=rid_s,
                    route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                    prompt="offline subprocess prompt",
                    group={"channel": "fake", "provider": "offline", "model": "wrk-m", "effort": "high", "priority": 1, "timeout_s": 10},
                    config_digest=agents_config.resolve(repo).config_digest, l1_bytes=64, gates=(), dispatch_id=did_s, head_hash=None,
                    exec_config_digests=review_channel.exec_config_digests(repo),
                )

                def worker_only_execute(group, request):
                    req = repo / "dispatch" / TASK / "review-request-1.json"
                    rcpt = repo / "dispatch" / TASK / "review-result-1.json"
                    _write_json(req, {"task": TASK, "dispatch_id": did_s, "run_id": rid_s, "round": 1})
                    req_sha = hashlib.sha256(req.read_bytes()).hexdigest()
                    end = time.monotonic() + 20.0
                    while time.monotonic() < end:
                        if rcpt.is_file():
                            doc, _, _ = review_channel.read_bridge_receipt(rcpt)
                            if review_channel.bridge_receipt_matches(doc, dispatch_id=did_s, run_id=rid_s, round_num=1, request_sha256=req_sha):
                                break
                        time.sleep(0.05)
                    return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

                with (
                    patch.object(review_channel.HostReview, "_FAKE_ANSWER_FILE", fake_ans_file),
                    patch.object(channel_adapter, "execute", side_effect=worker_only_execute),
                ):
                    out_s = worker.execute_prepared(prepared_s, self.clock)
                self.assertEqual(out_s["terminal_state"], "ready_to_accept")
                rcpt_s = json.loads((repo / "dispatch" / TASK / "review-result-1.json").read_bytes())
                self.assertTrue(rcpt_s["ok"], rcpt_s)
                self.assertEqual(rcpt_s["status"], "completed")
                self.assertEqual(rcpt_s["report"], f"reviews/{did_s}.json")
                rep_file = repo / "reviews" / f"{did_s}.json"
                self.assertTrue(rep_file.is_file())
                self.assertEqual(rcpt_s["report_sha256"], hashlib.sha256(rep_file.read_bytes()).hexdigest())
                rep_doc = json.loads(rep_file.read_bytes())
                self.assertEqual(rep_doc["reviewer"]["channel"]["model"], "fake-subproc-v1")
                self.assertEqual(rep_doc["rubric"]["run_channel"]["probe"]["actual_group"]["kind"], "fake")
                self.assertEqual(rep_doc["input"]["rubric"], review_schema.RUBRIC)
                self.assertTrue(review_channel.bridge_report_allowed(repo, TASK, did_s, rid_s, f"reviews/{did_s}.json"))
                matched_s = worker._round_report(prepared_s)
                self.assertIsNotNone(matched_s)
                self.assertEqual(matched_s[0], f"reviews/{did_s}.json")

        # Unbound run (dispatch_id=None) yields a no-op context manager from real HostReview.for_run (F-08).
        unbound = worker.PreparedRun(
            root=self.root, run_dir=self.root / "r", run_id="r0",
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest="0" * 64, l1_bytes=0, gates=(), dispatch_id=None, head_hash=None,
        )
        self.assertNotIsInstance(review_channel.HostReview.for_run(unbound, now=self.clock), review_channel.HostReview)

    def test_no_request_zero_calls(self) -> None:
        """No review-request files -> zero launches and zero artifacts created."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo()
        with review_channel.HostReview(
            self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
            now=self.clock, poll_interval_s=0.01,
        ) as host:
            time.sleep(0.05)
        self.assertEqual(host.launch_count, 0)
        self.assertFalse((self.root / "reviews" / f"{DISPATCH_ID}.json").exists())
        self.assertFalse(self._receipt_path(1).exists())

    def test_prompt_no_inline_review(self) -> None:
        """W-04 & F-04: worker prompt uses request -> wait for receipt -> read report only when completed."""
        route = {"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"}
        prompt = worker_prompt.render_worker_prompt(
            route, b'{"self_review":{"limit":3,"rounds":0}}', None, {"current_task": {"task_id": "T01"}},
            dispatch_id=DISPATCH_ID, run_id=RUN_ID, rel_run_dir=f"run/workers/{RUN_ID}", gates=(),
        )
        self.assertNotIn("Use review run with", prompt)
        self.assertIn(f"dispatch/{TASK}/review-request-<round>.json", prompt)
        self.assertIn(f"dispatch/{TASK}/review-result-<round>.json", prompt)
        self.assertIn(f"dispatch/{TASK}/review-result-<round>.rejected.json", prompt)
        self.assertIn(f"reviews/{DISPATCH_ID}.json", prompt)
        self.assertIn("status!=completed", prompt)
        self.assertIn("status==completed", prompt)
        self.assertIn("request_sha256", prompt)
        for token in ("task", "dispatch_id", "run_id", "round", "propose_pending", "terminal.json"):
            self.assertIn(token, prompt)

    def test_hardening_isolation_retry_and_error_classification(self) -> None:
        """Covers F-01 (isolated -I code source), F-02 (receipt retry without re-launch), F-09 (JSON error mapping), F-10 (bounded read)."""
        # F-01: trap src/codist/review.py inside repo + poisoned PYTHONPATH must NEVER be imported by isolated host subprocess.
        trap = self.root / "src" / "codist" / "review.py"
        trap.parent.mkdir(parents=True, exist_ok=True)
        (self.root / "src" / "codist" / "__init__.py").write_text("", encoding="utf-8")
        trap.write_text("raise SystemExit(99)\n", encoding="utf-8")
        confirm_discipline(self.root)
        _write_json(self.root / ".codist" / "agents.json", {"max_self_review_rounds": 3})
        _build_task_bundle(self.root, TASK)
        with patch.dict(os.environ, {"PYTHONPATH": str(self.root / "src")}):
            iso_host = review_channel.HostReview(self.root, task=TASK, dispatch_id="D-iso-01", run_id="run-iso-01", now=self.clock, auto_start=False)
            self.addCleanup(iso_host.close)
            _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-iso-01", "run_id": "run-iso-01", "round": 1})
            res = iso_host.poll_once()
        # F-01 + F-15: real codist.review ran (not trap exit 99!) and structured JSON finding maps without fabricating no_channel.
        self.assertEqual(len(res), 1)
        self.assertNotEqual(res[0]["exit_code"], 99)
        self.assertEqual(res[0]["status"], "failed")
        self.assertEqual(res[0]["code"], "E_FIELD_MISSING")
        self.assertEqual(res[0]["reason"], "input_incomplete")
        self.assertEqual(res[0]["error_kind"], "input_error")
        self._request_path(1).unlink()
        self._receipt_path(1).unlink()

        # F-02: transient receipt write failure retries publish on next poll without launching review a second time.
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="retry-model")
        adapter = FakeAdapter(baseline_answer())
        retry_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-retry-01", run_id="run-retry-01",
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-retry-01", "run_id": "run-retry-01", "round": 1})
        orig_replace = os.replace
        failed_once = [False]

        def flaky_replace(src, dst, *a, **kw):
            if not failed_once[0]:
                failed_once[0] = True
                raise OSError("transient replace failure")
            return orig_replace(src, dst, *a, **kw)

        with patch.object(channel_adapter, "_default", adapter), patch("os.replace", side_effect=flaky_replace):
            first = retry_host.poll_once()
            self.assertEqual(len(first), 1)
            self.assertTrue(first[0]["ok"])
            self.assertEqual(retry_host.launch_count, 1)
            self.assertFalse(self._receipt_path(1).exists())
            # Next poll flushes pending receipt without re-launching review.
            self.assertEqual(retry_host.poll_once(), [])
            self.assertEqual(retry_host.launch_count, 1)
            self.assertTrue(self._receipt_path(1).is_file())
            self.assertEqual(json.loads(self._receipt_path(1).read_bytes()), first[0])

        # F-09: input validation failure (rc=2, missing code-bundle.json) maps to input_error/input_incomplete, not aborted.
        (self.root / code_bundle.task_path(TASK)).unlink()
        err_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-err-01", run_id="run-err-01",
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-err-01", "run_id": "run-err-01", "round": 1})
        err_res = err_host.poll_once()
        self.assertEqual(len(err_res), 1)
        self.assertEqual(err_res[0]["status"], "failed")
        self.assertEqual(err_res[0]["error_kind"], "input_error")
        self.assertEqual(err_res[0]["reason"], "input_incomplete")
        self.assertNotEqual(err_res[0]["reason"], "aborted")

        # F-01 + F-11 self-hosting snapshot: extracts committed HEAD (ignoring dirty tree) AND preserves scripts/dispatch_session.py.
        repo_root = Path(review_channel.__file__).resolve().parents[2]
        snap_root, snap_tmp = review_channel._snapshot_code_dir(repo_root)
        self.assertIsNotNone(snap_tmp)
        try:
            self.assertFalse(snap_root.is_relative_to(repo_root))
            self.assertTrue((snap_root / "codist" / "review.py").is_file())
            self.assertTrue((snap_root / "codist" / "channel_adapter.py").resolve().parents[2].joinpath("scripts", "dispatch_session.py").is_file())
        finally:
            if snap_tmp is not None:
                snap_tmp.cleanup()
        self.assertFalse(snap_root.exists())

        # Committed HEAD archive vs dirty working tree isolation (zero git writes; F-01 + F-11).
        import tarfile

        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:") as tar:
            for arcname, content in (("src/codist/review.py", b"# committed-head\n"), ("scripts/dispatch_session.py", b"# committed-dsh\n")):
                info = tarfile.TarInfo(arcname)
                info.size = len(content)
                tar.addfile(info, io.BytesIO(content))
        dirty_root = self.root / "selfhost"
        (dirty_root / "src" / "codist").mkdir(parents=True)
        (dirty_root / "src" / "codist" / "review.py").write_text("# dirty-worker-code\n", encoding="utf-8")
        fake_ok = SimpleNamespace(stdout=io.BytesIO(buf.getvalue()), poll=lambda: 0, wait=lambda **kw: 0)
        with patch.object(review_channel.subprocess, "Popen", return_value=fake_ok):
            sroot, stmp = review_channel._snapshot_code_dir(dirty_root, pkg_dir=dirty_root / "src" / "codist")
        self.assertIsNotNone(stmp)
        try:
            self.assertEqual((sroot / "codist" / "review.py").read_text(encoding="utf-8"), "# committed-head\n")
            self.assertEqual((sroot.parent / "scripts" / "dispatch_session.py").read_text(encoding="utf-8"), "# committed-dsh\n")
        finally:
            if stmp is not None:
                stmp.cleanup()
        # Self-hosted workspace without committed git HEAD fails closed (F-01).
        fake_fail = SimpleNamespace(stdout=io.BytesIO(), poll=lambda: 128, wait=lambda **kw: 128)
        with patch.object(review_channel.subprocess, "Popen", return_value=fake_fail):
            with self.assertRaises(OSError):
                review_channel._snapshot_code_dir(dirty_root, pkg_dir=dirty_root / "src" / "codist")

        # F-10: _read_bounded strictly caps read bytes to limit.
        big = self.root / "big.log"
        big.write_bytes(b"a" * 200000)
        self.assertEqual(len(review_channel._read_bounded(big, limit=65536)), 65536)

    def test_f12_unreadable_request_correlation(self) -> None:
        """F-12: >1 MiB file, directory entry, and unreadable regular file emit verifiable rejected receipt with request_sha256=None and cross-run isolation."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(max_rounds=2)
        adapter = FakeAdapter(baseline_answer())
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID,
            max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )

        def _assert_unreadable_receipt(receipt: dict, expected_round: int) -> None:
            self.assertEqual((receipt["ok"], receipt["status"], receipt["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(receipt["reason"], "request_unreadable")
            self.assertEqual(receipt["round"], expected_round)
            self.assertEqual((receipt["bound_dispatch_id"], receipt["bound_run_id"]), (DISPATCH_ID, RUN_ID))
            self.assertIsNone(receipt["request_sha256"])
            self.assertEqual(host.launch_count, 0)
            self.assertTrue(review_channel.bridge_receipt_matches(
                receipt, dispatch_id=DISPATCH_ID, run_id=RUN_ID, round_num=expected_round, request_sha256=None,
            ))
            # Cross-run isolation & wrong-round rejection preserved.
            self.assertFalse(review_channel.bridge_receipt_matches(
                receipt, dispatch_id=DISPATCH_ID, run_id="run-other", round_num=expected_round, request_sha256=None,
            ))
            self.assertFalse(review_channel.bridge_receipt_matches(
                receipt, dispatch_id=DISPATCH_ID, run_id=RUN_ID, round_num=expected_round + 1, request_sha256=None,
            ))
            self.assertFalse(review_channel.bridge_receipt_matches(
                {**receipt, "status": "completed"}, dispatch_id=DISPATCH_ID, run_id=RUN_ID, round_num=expected_round, request_sha256=None,
            ))

        with patch.object(channel_adapter, "_default", adapter):
            # 1) Regular file exceeding the 1 MiB hash cap.
            huge = self._request_path(1)
            huge.write_bytes(b"{" + b" " * (1024 * 1024 + 128) + b"}")
            res_huge = host.poll_once()
            self.assertEqual(len(res_huge), 1)
            _assert_unreadable_receipt(res_huge[0], 1)
            self.assertEqual(host.poll_once(), [])
            huge.unlink()
            self._receipt_path(1).unlink()

            # 2) Directory entry at review-request-1.json.
            req_dir = self._request_path(1)
            req_dir.mkdir()
            res_dir = host.poll_once()
            self.assertEqual(len(res_dir), 1)
            _assert_unreadable_receipt(res_dir[0], 1)
            self.assertEqual(host.poll_once(), [])
            req_dir.rmdir()
            self._receipt_path(1).unlink()

            # 3) Unreadable regular file (OS-level non-shared handle on Windows; chmod 000 on POSIX).
            unreadable = self._request_path(1)
            unreadable.write_bytes(b'{"task":"x"}\n')
            if os.name == "nt":
                from ctypes import wintypes
                k32 = ctypes.WinDLL("kernel32", use_last_error=True)
                k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
                k32.CreateFileW.restype = wintypes.HANDLE
                k32.CloseHandle.argtypes = [wintypes.HANDLE]
                k32.CloseHandle.restype = wintypes.BOOL
                lock_h = k32.CreateFileW(str(unreadable), 0xC0000000, 0, None, 3, 0, None)
                self.assertNotEqual(lock_h, ctypes.c_void_p(-1).value)
                try:
                    res_unr = host.poll_once()
                finally:
                    k32.CloseHandle(lock_h)
            else:
                os.chmod(unreadable, 0)
                try:
                    res_unr = host.poll_once()
                finally:
                    os.chmod(unreadable, 0o600)
            self.assertEqual(len(res_unr), 1)
            _assert_unreadable_receipt(res_unr[0], 1)
            unreadable.unlink()
            self._receipt_path(1).unlink()

        # Worker prompt documents the explicit unreadable-request rejection branch.
        route = {"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"}
        prompt = worker_prompt.render_worker_prompt(
            route, b'{"self_review":{"limit":3,"rounds":0}}', None, {"current_task": {"task_id": "T01"}},
            dispatch_id=DISPATCH_ID, run_id=RUN_ID, rel_run_dir=f"run/workers/{RUN_ID}", gates=(),
        )
        self.assertIn("request_unreadable", prompt)
        self.assertIn("request_sha256==null", prompt)

    def test_f13_bridge_completed_required_for_closure(self) -> None:
        """F-13: bridge-enabled runs require host-confirmed completed receipt; late report + pending-only receipt or post-timeout report are rejected; direct path is explicit."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="late-mem")
        late_clock = _FakeClock(datetime.fromisoformat(SEED_AT))
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-late-mem", "run-late-mem"

        def late_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            res = _in_process_review_runner(argv, cwd)
            late_clock.advance(905)
            return res

        late_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=late_clock, runner=late_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        # Report lands before timeout, AND os.replace fails so timed_out receipt lives only in memory (not on disk).
        with patch.object(channel_adapter, "_default", adapter), patch("os.replace", side_effect=OSError("disk busy")):
            res = late_host.poll_once()
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]["status"], "timed_out")
            self.assertFalse(self._receipt_path(1).exists())
            self.assertTrue((self.root / "reviews" / f"{did}.json").is_file())
            late_host.close()
        self.assertFalse(self._receipt_path(1).exists())

        prepared = worker.PreparedRun(
            root=self.root, run_dir=self.root / "run" / "workers" / rid, run_id=rid,
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest="0" * 64, l1_bytes=0, gates=(), dispatch_id=did, head_hash=None,
        )
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
        self.assertIsNone(worker._round_report(prepared))

        # A new report appearing after timeout (round 2 or non-canonical filename) must also be rejected.
        raw_report = (self.root / "reviews" / f"{did}.json").read_bytes()
        (self.root / "reviews" / f"{did}-r2.json").write_bytes(raw_report)
        (self.root / "reviews" / "RV-code-0123456789ab.json").write_bytes(raw_report)
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}-r2.json"))
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, "reviews/RV-code-0123456789ab.json"))
        self.assertIsNone(worker._round_report(prepared))

        # Completed receipt held only in memory (replace failed once) is blocked until close() flushes it to disk.
        self._request_path(1).unlink(missing_ok=True)
        self._receipt_path(1).unlink(missing_ok=True)
        did2, rid2 = "D-flush-ok", "run-flush-ok"
        ok_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did2, run_id=rid2,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did2, "run_id": rid2, "round": 1})
        with patch.object(channel_adapter, "_default", adapter), patch("os.replace", side_effect=OSError("transient")):
            ok_res = ok_host.poll_once()
        self.assertTrue(ok_res[0]["ok"])
        self.assertFalse(self._receipt_path(1).exists())
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did2, rid2, f"reviews/{did2}.json"))
        ok_host.close()
        self.assertTrue(self._receipt_path(1).is_file())
        self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did2, rid2, f"reviews/{did2}.json"))

        # Explicit require_bridge=True rejects missing receipt; explicit require_bridge=False allows legacy direct path.
        self.assertFalse(review_channel.bridge_report_allowed(
            self.root, TASK, "D-unknown", "run-unknown", "reviews/D-unknown.json", require_bridge=True,
        ))
        self.assertTrue(review_channel.bridge_report_allowed(
            self.root, TASK, "D-unknown", "run-unknown", "reviews/D-unknown.json", require_bridge=False,
        ))

    def test_f16_receipt_size_contract(self) -> None:
        """F-16: writer bounds serialized receipt <= BRIDGE_MAX_RECEIPT_BYTES even for near-limit unknown keys; reader enforces same cap with distinguishable rejection."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="size-contract")
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-f16-01", "run-f16-01"
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        big_key = "k" * 64500
        req_obj = {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, big_key: 1}
        req_raw = json.dumps(req_obj, separators=(",", ":")).encode("utf-8")
        self.assertLessEqual(len(req_raw), review_channel._BRIDGE_MAX_REQ_BYTES)
        self._request_path(1).write_bytes(req_raw)
        with patch.object(channel_adapter, "_default", adapter):
            receipts = host.poll_once()
        self.assertEqual(len(receipts), 1)
        rcpt = receipts[0]
        self.assertTrue(rcpt["ok"], rcpt)
        self.assertEqual(rcpt["status"], "completed")
        self.assertTrue(rcpt.get("ignored_fields_truncated"))
        rcpt_file = self._receipt_path(1)
        self.assertLessEqual(rcpt_file.stat().st_size, review_channel.BRIDGE_MAX_RECEIPT_BYTES)
        parsed, err_code, err_reason = review_channel.read_bridge_receipt(rcpt_file)
        self.assertEqual((err_code, err_reason), ("", ""))
        self.assertEqual(parsed, rcpt)
        self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
        prepared = worker.PreparedRun(
            root=self.root, run_dir=self.root / "run" / "workers" / rid, run_id=rid,
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest="0" * 64, l1_bytes=0, gates=(), dispatch_id=did, head_hash=None,
        )
        matched = worker._round_report(prepared)
        self.assertIsNotNone(matched)
        self.assertEqual(matched[0], f"reviews/{did}.json")

        # Oversized receipt returns explicit E_FIELD_OUT_OF_RANGE / receipt_too_large (not JSONDecodeError/malformed).
        oversized_rcpt = self.root / "dispatch" / TASK / "review-result-9.json"
        oversized_rcpt.write_bytes(b"{" + b" " * (review_channel.BRIDGE_MAX_RECEIPT_BYTES + 16) + b"}")
        bad_parsed, bad_code, bad_reason = review_channel.read_bridge_receipt(oversized_rcpt)
        self.assertIsNone(bad_parsed)
        self.assertEqual((bad_code, bad_reason), ("E_FIELD_OUT_OF_RANGE", "receipt_too_large"))

    def test_f17_duplicate_preserves_completed_round(self) -> None:
        """F-17: duplicate delivery after completed round returns rejected receipt without revoking closure eligibility."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="dup-keep")
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-f17-01", "run-f17-01"
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        req1 = self._request_path(1)
        _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        with patch.object(channel_adapter, "_default", adapter):
            first = host.poll_once()
            self.assertEqual(len(first), 1)
            self.assertTrue(first[0]["ok"])
            prepared = worker.PreparedRun(
                root=self.root, run_dir=self.root / "run" / "workers" / rid, run_id=rid,
                route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                prompt="", group=None, config_digest="0" * 64, l1_bytes=0, gates=(), dispatch_id=did, head_hash=None,
            )
            self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
            # Rewrite round 1 request to trigger duplicate delivery rejection.
            _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "type": "code"})
            dup_sha = hashlib.sha256(req1.read_bytes()).hexdigest()
            dup = host.poll_once()
            self.assertEqual(len(dup), 1)
            self.assertEqual((dup[0]["ok"], dup[0]["status"], dup[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
            self.assertEqual(host.launch_count, 1)
            # F-01: duplicate rejection receipt is persisted at review-result-1.rejected.json and matches the duplicate request hash.
            rej_path = self.root / "dispatch" / TASK / "review-result-1.rejected.json"
            self.assertTrue(rej_path.is_file())
            rej_doc = json.loads(rej_path.read_bytes())
            self.assertEqual(rej_doc, dup[0])
            self.assertTrue(review_channel.bridge_receipt_matches(
                rej_doc, dispatch_id=did, run_id=rid, round_num=1, request_sha256=dup_sha,
            ))
            # Round 1 completed receipt and closure eligibility MUST remain intact.
            self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
            matched = worker._round_report(prepared)
            self.assertIsNotNone(matched)
            self.assertEqual(matched[0], f"reviews/{did}.json")
            self.assertEqual(json.loads(self._receipt_path(1).read_bytes())["status"], "completed")

    def test_f18_pinned_handle_read_and_hash(self) -> None:
        """F-18 (R20) & F-08: request read/size-check/hash bind to a single handle opened from the pinned task dir; real swap attempted on all platforms and directory junction rejected."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="pinned-read")
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-f18-01", "run-f18-01"
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        # 1) No path-reopening _stream_sha256 helper; oversized 70 KiB read opens once and hashes the bound fd even when os.replace is attempted mid-read.
        self.assertFalse(hasattr(review_channel, "_stream_sha256"))
        orig_bytes = b"{" + b"A" * 70000 + b"}"
        swapped_bytes = b"{" + b"B" * 70000 + b"}"
        req1 = self._request_path(1)
        req1.write_bytes(orig_bytes)
        swapped_path = self.root / "dispatch" / TASK / "swap-src.bin"
        swapped_path.write_bytes(swapped_bytes)
        orig_fdopen = os.fdopen
        orig_open_reg = review_channel._open_regular_fd
        open_calls = [0]
        swap_outcome: list[str] = []

        def counting_open(*a, **kw):
            open_calls[0] += 1
            return orig_open_reg(*a, **kw)

        class _SwapOnFirstRead:
            def __init__(self, inner):
                self._inner = inner
            def read(self, n=-1):
                chunk = self._inner.read(n)
                if not swap_outcome and chunk:
                    try:
                        os.replace(swapped_path, req1)
                        swap_outcome.append("replaced")
                    except OSError:
                        swap_outcome.append("blocked_by_os")
                return chunk
            def __enter__(self):
                return self
            def __exit__(self, *a):
                return self._inner.__exit__(*a)

        with (
            patch.object(review_channel, "_open_regular_fd", side_effect=counting_open),
            patch.object(review_channel.os, "fdopen", side_effect=lambda fd, mode="r", *a, **kw: _SwapOnFirstRead(orig_fdopen(fd, mode, *a, **kw)) if "r" in mode else orig_fdopen(fd, mode, *a, **kw)),
        ):
            receipt = host.process_request(req1)
        self.assertEqual(open_calls[0], 1, "oversized request must be opened exactly once via pinned handle")
        self.assertEqual(len(swap_outcome), 1)
        self.assertIn(swap_outcome[0], ("replaced", "blocked_by_os"))
        if swap_outcome[0] == "replaced":
            self.assertEqual(req1.read_bytes(), swapped_bytes)
        else:
            self.assertEqual(os.name, "nt")
            self.assertEqual(req1.read_bytes(), orig_bytes)
        self.assertEqual((receipt["ok"], receipt["status"], receipt["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
        self.assertEqual(receipt["request_sha256"], hashlib.sha256(orig_bytes).hexdigest())
        self.assertNotEqual(receipt["request_sha256"], hashlib.sha256(swapped_bytes).hexdigest())
        req1.unlink(missing_ok=True)
        swapped_path.unlink(missing_ok=True)
        self._receipt_path(1).unlink(missing_ok=True)

        # 2) Directory symlink / NTFS junction in task_dir must be rejected without reading or launching review.
        ext_dir = self.root.parent / "escaped-task-dir"
        ext_dir.mkdir(exist_ok=True)
        _write_json(ext_dir / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        link_task_dir = self.root / "dispatch" / "DRW-0045" / "T99"
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link_task_dir), str(ext_dir)], check=True, capture_output=True)
        else:
            os.symlink(ext_dir, link_task_dir, target_is_directory=True)
        try:
            # HostReview for a symlink/junction task_dir must refuse to launch or read requests from the linked target.
            with patch.object(channel_adapter, "_default", adapter):
                try:
                    link_host = review_channel.HostReview(
                        self.root, task="DRW-0045/T99", dispatch_id="D-link", run_id="run-link",
                        now=self.clock, runner=_in_process_review_runner, auto_start=False,
                    )
                except ValueError:
                    link_host = None
                if link_host is not None:
                    self.assertEqual(link_host.poll_once(), [])
                    res = link_host.process_request(link_task_dir / "review-request-1.json")
                    self.assertEqual((res["ok"], res["status"], res["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                    self.assertEqual(res["reason"], "request_unreadable")
                    self.assertIsNone(res["request_sha256"])
                    self.assertEqual(link_host.launch_count, 0)
                    self.assertFalse((ext_dir / "review-result-1.json").exists())
        finally:
            if os.name == "nt":
                subprocess.run(["cmd", "/c", "rmdir", str(link_task_dir)], check=False, capture_output=True)
            else:
                link_task_dir.unlink(missing_ok=True)

    def test_f02_f03_f04_config_digest_report_hash_and_latest_round(self) -> None:
        """F-02 (config drift), F-03 (report_sha256 byte binding), F-04 (later round failure/timeout invalidates earlier round closure)."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="pinned-v1", max_rounds=3)
        adapter = FakeAdapter(baseline_answer())

        # F-02: mutating .codist/agents.json after HostReview pins config_digest rejects execution with config_drift and zero launches.
        did_cfg, rid_cfg = "D-cfg-drift", "run-cfg-drift"
        cfg_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did_cfg, run_id=rid_cfg,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
            config_digest=agents_config.resolve(self.root).config_digest,
        )
        _write_json(self.root / ".codist" / "agents.json", {
            "review": [{
                "channel": "fake", "provider": "offline-host", "model": "drifted-model",
                "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
            }],
            "max_self_review_rounds": 3,
        })
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did_cfg, "run_id": rid_cfg, "round": 1})
        with patch.object(channel_adapter, "_default", adapter):
            drift_res = cfg_host.poll_once()
        self.assertEqual(len(drift_res), 1)
        self.assertEqual((drift_res[0]["ok"], drift_res[0]["status"], drift_res[0]["code"], drift_res[0]["reason"]),
                         (False, "failed", "E_FIELD_OUT_OF_RANGE", "config_drift"))
        self.assertEqual(cfg_host.launch_count, 0)
        self.assertFalse((self.root / "reviews" / f"{did_cfg}.json").exists())
        self._request_path(1).unlink()
        self._receipt_path(1).unlink()

        # Restore config for F-03 & F-04.
        self._seed_fake_repo(model="pinned-v1", max_rounds=3)
        did, rid = "D-r1-r2", "run-r1-r2"
        late_clock = _FakeClock(datetime.fromisoformat(SEED_AT))
        round_calls = [0]

        def two_round_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            round_calls[0] += 1
            if round_calls[0] == 1:
                return _in_process_review_runner(argv, cwd)
            late_clock.advance(905)
            return 1, "", "simulated hang timeout"

        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=late_clock, runner=two_round_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
        with patch.object(channel_adapter, "_default", adapter):
            r1 = host.poll_once()
        self.assertTrue(r1[0]["ok"], r1[0])
        report_file = self.root / "reviews" / f"{did}.json"
        orig_report = report_file.read_bytes()
        self.assertEqual(r1[0]["report_sha256"], hashlib.sha256(orig_report).hexdigest())
        prepared = worker.PreparedRun(
            root=self.root, run_dir=self.root / "run" / "workers" / rid, run_id=rid,
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest=agents_config.resolve(self.root).config_digest, l1_bytes=0, gates=(), dispatch_id=did, head_hash=None,
        )
        self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
        self.assertIsNotNone(worker._round_report(prepared))

        # F-03: tampering with published report bytes invalidates both bridge_report_allowed and worker._round_report.
        report_file.write_bytes(orig_report + b" ")
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
        self.assertIsNone(worker._round_report(prepared))
        report_file.write_bytes(orig_report)
        self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))

        # F-04: round 2 times out (no round-2 report written) -> closure MUST NOT fall back to round 1's earlier completed report.
        _write_json(self._request_path(2), {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 2})
        with patch.object(channel_adapter, "_default", adapter):
            r2 = host.poll_once()
        self.assertEqual(r2[0]["status"], "timed_out")
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json"))
        self.assertIsNone(worker._round_report(prepared))

    def test_f05_f06_f07_no_channel_lazy_snapshot_and_resource_bounds(self) -> None:
        """F-05 (no_channel preserves producer reason), F-06 (lazy snapshot failure delivers terminal/receipt), F-07 (R21 bounded scan/session/cache)."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="failing-probe", max_rounds=2)

        # F-05: all review channels fail probe -> business_reject / no_channel (NOT input_error / input_incomplete).
        def fail_probe(group):
            return channel_adapter.ProbeResult(
                groups=(group,),
                attempts=(channel_adapter.ProbeAttempt(group_id="g1", name="group-1", ok=False, latency_ms=1, reason="offline_down"),),
                actual_index=None,
            )

        did_nc, rid_nc = "D-nochan-01", "run-nochan-01"
        nc_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did_nc, run_id=rid_nc,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did_nc, "run_id": rid_nc, "round": 1})
        with patch.object(channel_adapter, "probe", side_effect=fail_probe):
            nc_res = nc_host.poll_once()
        self.assertEqual(len(nc_res), 1)
        self.assertEqual((nc_res[0]["status"], nc_res[0]["code"], nc_res[0]["error_kind"], nc_res[0]["reason"]),
                         ("failed", "E_FIELD_MISSING", "business_reject", "no_channel"))
        self._request_path(1).unlink()
        self._receipt_path(1).unlink()

        # F-06: self-hosted snapshot failure does NOT crash worker.execute_prepared when no request is sent, and yields snapshot_unavailable receipt when a request IS sent.
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {
                "review": [{"channel": "fake", "provider": "offline", "model": "rev", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                "worker": {"code": [{"channel": "fake", "provider": "offline", "model": "wrk", "effort": "high", "priority": 1, "timeout_s": 10}]},
                "max_self_review_rounds": 2,
            })
            _build_task_bundle(repo, TASK)
            run_dir = repo / "run" / "workers" / "run-snap-fail"
            prepared = worker.PreparedRun(
                root=repo, run_dir=run_dir, run_id="run-snap-fail",
                route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                prompt="snap fail test",
                group={"channel": "fake", "provider": "offline", "model": "wrk", "effort": "high", "priority": 1, "timeout_s": 10},
                config_digest=agents_config.resolve(repo).config_digest, l1_bytes=32, gates=(), dispatch_id="D-snap-fail", head_hash=None,
            )
            with (
                patch.object(review_channel, "_snapshot_code_dir", side_effect=OSError("git archive unavailable")),
                patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(True, "succeeded", exit_code=0)),
            ):
                outcome = worker.execute_prepared(prepared, self.clock)
            self.assertEqual(outcome["terminal_state"], "ready_to_accept")
            self.assertTrue((run_dir / "inbox" / "run-snap-fail.done.json").is_file())

            # With a review request, snapshot failure produces a distinguishable receipt and zero subprocess launches.
            snap_host = review_channel.HostReview(
                repo, task=TASK, dispatch_id="D-snap-req", run_id="run-snap-req",
                now=self.clock, auto_start=False,
            )
            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-snap-req", "run_id": "run-snap-req", "round": 1})
            with patch.object(review_channel, "_snapshot_code_dir", side_effect=OSError("git archive unavailable")):
                sres = snap_host.poll_once()
            self.assertEqual(len(sres), 1)
            self.assertEqual((sres[0]["ok"], sres[0]["status"], sres[0]["code"], sres[0]["error_kind"], sres[0]["reason"]),
                             (False, "failed", "E_INTERNAL", "system_fault", "snapshot_unavailable"))
            self.assertEqual(snap_host.launch_count, 0)

        # F-07 (R21): directory flood is bounded per poll and per session with observable overflow_dropped and bounded caches.
        did_lim, rid_lim = "D-limit-01", "run-limit-01"
        lim_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did_lim, run_id=rid_lim,
            max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        for idx in range(lim_host.max_session_requests + 10):
            _write_json(self.root / "dispatch" / TASK / f"review-request-bad{idx:03d}.json", {"bad": idx})
        first_batch = lim_host.poll_once()
        second_batch = lim_host.poll_once()
        self.assertLessEqual(len(first_batch), lim_host.max_scan_per_poll)
        self.assertEqual(len(first_batch) + len(second_batch), lim_host.max_session_requests)
        self.assertGreater(lim_host.overflow_dropped, 0)
        self.assertEqual(lim_host.launch_count, 0)
        self.assertLessEqual(len(lim_host._seen_files), review_channel._BRIDGE_MAX_SEEN_FILES)
        self.assertLessEqual(len(lim_host._pending_receipts), review_channel._BRIDGE_MAX_PENDING_RECEIPTS)

    def test_r2_f02_f04_f06_f07_f09_f10_f11_hardening(self) -> None:
        """Round-2 delta fixes: F-02 argv drift, F-04 disk-only recovery, F-06 init ConfigError, F-07 non-matching scan cap & no starvation, F-09 archive TimeoutExpired, F-10 probe=null, F-11 publisher digest mismatch."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        # F-02: mutating argv while keeping public config_digest identical MUST still trigger config_drift with zero launches.
        confirm_discipline(self.root)
        _build_task_bundle(self.root, TASK)
        base_group = {"channel": "custom-cli", "provider": "offline-cli", "model": "cli-m1", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True, "argv": [sys.executable, "-c", "print(1)"]}
        _write_json(self.root / ".codist" / "agents.json", {"review": [base_group], "max_self_review_rounds": 3})
        pub_before = agents_config.resolve(self.root).config_digest
        argv_host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-argv-drift", run_id="run-argv-drift",
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        _write_json(self.root / ".codist" / "agents.json", {"review": [{**base_group, "argv": [sys.executable, "-c", "print(2)"]}], "max_self_review_rounds": 3})
        self.assertEqual(agents_config.resolve(self.root).config_digest, pub_before)
        _write_json(self._request_path(1), {"task": TASK, "dispatch_id": "D-argv-drift", "run_id": "run-argv-drift", "round": 1})
        argv_res = argv_host.poll_once()
        self.assertEqual((argv_res[0]["ok"], argv_res[0]["status"], argv_res[0]["reason"]), (False, "failed", "config_drift"))
        self.assertEqual(argv_host.launch_count, 0)
        self._request_path(1).unlink()
        self._receipt_path(1).unlink()

        # F-04: disk-only recovery (cleared _RUN_STATES) with 100 decoy result files still rejects round 1 after round 2 timed out, and incomplete scan fails closed.
        self._seed_fake_repo(model="disk-only", max_rounds=3)
        adapter = FakeAdapter(baseline_answer())
        did4, rid4 = "D-disk-r1r2", "run-disk-r1r2"
        late_clk = _FakeClock(datetime.fromisoformat(SEED_AT))
        calls4 = [0]

        def r1_ok_r2_to(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            calls4[0] += 1
            if calls4[0] == 1:
                return _in_process_review_runner(argv, cwd)
            late_clk.advance(905)
            return 1, "", "timeout"

        host4 = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did4, run_id=rid4,
            now=late_clk, runner=r1_ok_r2_to, auto_start=False,
        )
        with patch.object(channel_adapter, "_default", adapter):
            _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did4, "run_id": rid4, "round": 1})
            self.assertTrue(host4.poll_once()[0]["ok"])
            _write_json(self._request_path(2), {"task": TASK, "dispatch_id": did4, "run_id": rid4, "round": 2})
            self.assertEqual(host4.poll_once()[0]["status"], "timed_out")
        for idx in range(100):
            _write_json(self.root / "dispatch" / TASK / f"review-result-000decoy{idx:03d}.json", {"decoy": idx})
        # Clear in-memory state to exercise pure disk-only recovery.
        with review_channel.HostReview._RUN_STATES_LOCK:
            review_channel.HostReview._RUN_STATES.clear()
        prep4 = worker.PreparedRun(
            root=self.root, run_dir=self.root / "run" / "workers" / rid4, run_id=rid4,
            route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
            prompt="", group=None, config_digest=agents_config.resolve(self.root).config_digest, l1_bytes=0, gates=(), dispatch_id=did4, head_hash=None,
        )
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did4, rid4, f"reviews/{did4}.json"))
        self.assertIsNone(worker._round_report(prep4))
        # Even if .bridge-state.json AND review-result-2.json were removed while >128 files exist, incomplete disk scan fails closed.
        (self.root / "dispatch" / TASK / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)
        self._receipt_path(2).unlink(missing_ok=True)
        for idx in range(40):
            (self.root / "dispatch" / TASK / f"junk-{idx:03d}.txt").write_text("x", encoding="utf-8")
        self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did4, rid4, f"reviews/{did4}.json"))

        # F-06: corrupt .codist/agents.json after PreparedRun built does NOT crash execute_prepared; DoneEnvelope still delivered and review requests fail with config_drift.
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {
                "review": [{"channel": "fake", "provider": "offline", "model": "rev", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                "worker": {"code": [{"channel": "fake", "provider": "offline", "model": "wrk", "effort": "high", "priority": 1, "timeout_s": 10}]},
            })
            _build_task_bundle(repo, TASK)
            run_dir = repo / "run" / "workers" / "run-cfg-err"
            prep_cfg = worker.PreparedRun(
                root=repo, run_dir=run_dir, run_id="run-cfg-err",
                route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                prompt="cfg err",
                group={"channel": "fake", "provider": "offline", "model": "wrk", "effort": "high", "priority": 1, "timeout_s": 10},
                config_digest=agents_config.resolve(repo).config_digest, l1_bytes=32, gates=(), dispatch_id="D-cfg-err", head_hash=None,
            )
            (repo / ".codist" / "agents.json").write_text("{corrupt json", encoding="utf-8")
            with patch.object(channel_adapter, "execute", return_value=channel_adapter.ExecResult(True, "succeeded", exit_code=0)):
                out_cfg = worker.execute_prepared(prep_cfg, self.clock)
            self.assertEqual(out_cfg["terminal_state"], "ready_to_accept")
            self.assertTrue((run_dir / "inbox" / "run-cfg-err.done.json").is_file())
            bad_cfg_host = review_channel.HostReview(repo, task=TASK, dispatch_id="D-cfg-err2", run_id="run-cfg-err2", now=self.clock, auto_start=False)
            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-cfg-err2", "run_id": "run-cfg-err2", "round": 1})
            c_res = bad_cfg_host.poll_once()
            self.assertEqual((c_res[0]["ok"], c_res[0]["status"], c_res[0]["reason"]), (False, "failed", "config_drift"))
            self.assertEqual(bad_cfg_host.launch_count, 0)

        # F-07: non-matching directory flood capped at _BRIDGE_MAX_DIR_ENTRIES AND valid round request is NOT starved behind seen bogus files.
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {
                "review": [{"channel": "fake", "provider": "offline", "model": "scan-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                "max_self_review_rounds": 2,
            })
            _build_task_bundle(repo, TASK)
            tdir = repo / "dispatch" / TASK
            for idx in range(200):
                (tdir / f"note-{idx:03d}.txt").write_text("junk", encoding="utf-8")
            scan_host = review_channel.HostReview(
                repo, task=TASK, dispatch_id="D-scan", run_id="run-scan",
                max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
            )
            orig_scandir = os.scandir
            seen_entries = [0]

            class _CountingScan:
                def __init__(self, it):
                    self._it = it
                def __enter__(self):
                    self._it.__enter__()
                    return self
                def __exit__(self, *a):
                    return self._it.__exit__(*a)
                def __iter__(self):
                    for e in self._it:
                        seen_entries[0] += 1
                        yield e

            with patch.object(review_channel.os, "scandir", side_effect=lambda p: _CountingScan(orig_scandir(p))):
                self.assertEqual(scan_host.poll_once(), [])
            self.assertLessEqual(seen_entries[0], review_channel._BRIDGE_MAX_DIR_ENTRIES + 1)
            self.assertGreater(scan_host.overflow_dropped, 0)
            # Drop valid review-request-1.json amidst the 200 non-matching files -> MUST still be discovered and executed without starvation.
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-scan", "run_id": "run-scan", "round": 1})
            with patch.object(channel_adapter, "_default", adapter):
                found_res = scan_host.poll_once()
            self.assertEqual(len(found_res), 1)
            self.assertTrue(found_res[0]["ok"], found_res[0])

        # F-09: git archive TimeoutExpired converts to snapshot_unavailable receipt and deduplicates (never duplicate rejection on next poll).
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {"review": [{"channel": "fake", "provider": "offline", "model": "to-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}]})
            _build_task_bundle(repo, TASK)
            (repo / "src" / "codist").mkdir(parents=True)
            to_host = review_channel.HostReview(repo, task=TASK, dispatch_id="D-snap-to", run_id="run-snap-to", now=self.clock, auto_start=False)
            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-snap-to", "run_id": "run-snap-to", "round": 1})
            with patch.object(review_channel, "_snapshot_code_dir", side_effect=subprocess.TimeoutExpired(["git"], 30)):
                to_res = to_host.poll_once()
            self.assertEqual((to_res[0]["ok"], to_res[0]["status"], to_res[0]["reason"]), (False, "failed", "snapshot_unavailable"))
            self.assertEqual(to_host.launch_count, 0)
            self.assertEqual(to_host.poll_once(), [])

        # F-10 (probe: null -> failed/malformed_report without AttributeError) & F-11 (post-publish tamper -> E_SEGMENT_TAMPERED/malformed_report).
        with TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {"review": [{"channel": "fake", "provider": "offline", "model": "pub-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}]})
            _build_task_bundle(repo, TASK)

            def null_probe_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                rep = cwd / "reviews" / "D-null-probe.json"
                rep.parent.mkdir(parents=True, exist_ok=True)
                tmp_src = rep.parent / ".stage-null.tmp"
                tmp_src.write_text(json.dumps({"rubric": {"run_channel": {"probe": None}}}), encoding="utf-8")
                review_channel.rename_no_clobber(tmp_src, rep)
                return 0, "{}", ""

            np_host = review_channel.HostReview(repo, task=TASK, dispatch_id="D-null-probe", run_id="run-null-probe", now=self.clock, runner=null_probe_runner, auto_start=False)
            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-null-probe", "run_id": "run-null-probe", "round": 1})
            np_res = np_host.poll_once()
            self.assertEqual((np_res[0]["ok"], np_res[0]["status"], np_res[0]["reason"]), (False, "failed", "malformed_report"))

            def tamper_after_publish_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                res = _in_process_review_runner(argv, cwd)
                rep = cwd / "reviews" / "D-pub-tamper.json"
                rep.write_bytes(rep.read_bytes() + b" ")
                return res

            tp_host = review_channel.HostReview(repo, task=TASK, dispatch_id="D-pub-tamper", run_id="run-pub-tamper", now=self.clock, runner=tamper_after_publish_runner, auto_start=False)
            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-pub-tamper", "run_id": "run-pub-tamper", "round": 1})
            with patch.object(channel_adapter, "_default", adapter):
                tp_res = tp_host.poll_once()
            self.assertEqual((tp_res[0]["ok"], tp_res[0]["status"], tp_res[0]["code"], tp_res[0]["reason"]),
                             (False, "failed", "E_SEGMENT_TAMPERED", "malformed_report"))
            self.assertIsNone(tp_res[0]["report"])
            self.assertIsNone(tp_res[0]["report_sha256"])
            self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, "D-pub-tamper", "run-pub-tamper", "reviews/D-pub-tamper.json"))

    def test_r3_f02_f04_f07_f12_closure_hardening(self) -> None:
        """Round-3 closure fixes: F-02 prepare-stage exec digest, F-04 sync state persist before launch, F-07 round-33 cursor scan, F-12 subprocess config_drift reason."""
        from tests import test_worker_entry as worker_mod

        with self.subTest(finding="F-02"):
            # F-02 (P1, R20): PreparedRun pins full execution digest at prepare() time; mutating argv before HostReview.for_run() rejects with config_drift and zero launches.
            fixture = worker_mod.WorkerEntry("test_code_context_excludes_unrelated_tasks")
            fixture.setUp()
            self.addCleanup(fixture.doCleanups)
            fixture.code_fixture()
            cli_rev = {
                "channel": "custom-cli", "provider": "offline-cli", "model": "prep-m1",
                "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                "argv": [sys.executable, "-c", "print('a')"],
            }
            orig_agents = {
                "review": [cli_rev],
                "worker": {"code": [{"channel": "fake", "provider": "offline", "model": "wrk-m", "effort": "high", "priority": 1, "timeout_s": 10}]},
                "max_self_review_rounds": 3,
            }
            _write_json(fixture.root / ".codist" / "agents.json", orig_agents)
            with patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}):
                prepared_f02 = worker.prepare(fixture.root, lambda: worker_mod.NOW, dispatch_id="D-prep-argv", run_id="run-prep-argv")
                self.assertIsNotNone(getattr(prepared_f02, "exec_config_digests", None))
                pub_digest = prepared_f02.config_digest
                drifted_agents = {**orig_agents, "review": [{**cli_rev, "argv": [sys.executable, "-c", "print('b')"]}]}
                _write_json(fixture.root / ".codist" / "agents.json", drifted_agents)
                self.assertEqual(agents_config.resolve(fixture.root).config_digest, pub_digest)
                host_f02 = review_channel.HostReview.for_run(prepared_f02, now=self.clock)
                self.assertIsInstance(host_f02, review_channel.HostReview)
                target_f02 = prepared_f02.route["target"]
                _write_json(fixture.root / "dispatch" / target_f02 / "review-request-1.json", {
                    "task": target_f02, "dispatch_id": "D-prep-argv", "run_id": "run-prep-argv", "round": 1,
                })
                f02_res = host_f02.poll_once()
            self.assertEqual(len(f02_res), 1)
            self.assertEqual(
                (f02_res[0]["ok"], f02_res[0]["status"], f02_res[0]["code"], f02_res[0]["error_kind"], f02_res[0]["reason"]),
                (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "config_drift"),
            )
            self.assertEqual(host_f02.launch_count, 0)
            self.assertFalse((fixture.root / "reviews" / "D-prep-argv.json").exists())

        with self.subTest(finding="F-04"):
            # F-04 (P1): round>=2 MUST synchronously persist .bridge-state.json before launch; persist failure rejects launch, writes failed receipt, and blocks earlier round even after memory loss.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")):
                self._seed_fake_repo(model="sync-state", max_rounds=3)
                adapter = FakeAdapter(baseline_answer())
                did4a, rid4a = "D-f04-allfail", "run-f04-allfail"
                host4a = review_channel.HostReview(
                    self.root, task=TASK, dispatch_id=did4a, run_id=rid4a,
                    now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                with patch.object(channel_adapter, "_default", adapter):
                    _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did4a, "run_id": rid4a, "round": 1})
                    self.assertTrue(host4a.poll_once()[0]["ok"])
                    self.assertEqual(host4a.launch_count, 1)
                    _write_json(self._request_path(2), {"task": TASK, "dispatch_id": did4a, "run_id": rid4a, "round": 2})
                    with patch("os.replace", side_effect=OSError("disk full")):
                        r2_fail = host4a.poll_once()
                self.assertEqual(len(r2_fail), 1)
                self.assertEqual(host4a.launch_count, 1, "round 2 must not launch when .bridge-state.json fails to persist")
                self.assertEqual((r2_fail[0]["ok"], r2_fail[0]["status"], r2_fail[0]["code"], r2_fail[0]["error_kind"], r2_fail[0]["reason"]),
                                 (False, "failed", "E_INTERNAL", "system_fault", "state_persist_failed"))
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                prep4a = worker.PreparedRun(
                    root=self.root, run_dir=self.root / "run" / "workers" / rid4a, run_id=rid4a,
                    route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                    prompt="", group=None, config_digest=agents_config.resolve(self.root).config_digest, l1_bytes=0, gates=(), dispatch_id=did4a, head_hash=None,
                )
                self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did4a, rid4a, f"reviews/{did4a}.json"))
                self.assertIsNone(worker._round_report(prep4a))

                # Subcase: only .bridge-state.json fails to replace, so review-result-2.json persists and blocks round 1 even if request-2 is gone and memory is cleared.
                did4b, rid4b = "D-f04-stateonly", "run-f04-stateonly"
                for f in (self.root / "dispatch" / TASK).glob("review-*.json"):
                    f.unlink(missing_ok=True)
                (self.root / "dispatch" / TASK / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)
                host4b = review_channel.HostReview(
                    self.root, task=TASK, dispatch_id=did4b, run_id=rid4b,
                    now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                orig_replace = os.replace

                def fail_state_only(src, dst, *a, **kw):
                    if str(dst).endswith(review_channel._BRIDGE_STATE_NAME):
                        raise OSError("state file locked")
                    return orig_replace(src, dst, *a, **kw)

                with patch.object(channel_adapter, "_default", adapter):
                    _write_json(self._request_path(1), {"task": TASK, "dispatch_id": did4b, "run_id": rid4b, "round": 1})
                    self.assertTrue(host4b.poll_once()[0]["ok"])
                    _write_json(self._request_path(2), {"task": TASK, "dispatch_id": did4b, "run_id": rid4b, "round": 2})
                    with patch("os.replace", side_effect=fail_state_only):
                        r2b = host4b.poll_once()
                self.assertEqual(host4b.launch_count, 1)
                self.assertEqual((r2b[0]["status"], r2b[0]["reason"]), ("failed", "state_persist_failed"))
                self.assertTrue(self._receipt_path(2).is_file())
                self._request_path(2).unlink(missing_ok=True)
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did4b, rid4b, f"reviews/{did4b}.json"))

        with self.subTest(finding="F-07"):
            # F-07 (P2, R21): max_rounds > 32 advances bounded round cursor across polls so round 33 is discovered behind >128 junk files without unbounded scandir.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")), TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "r33-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 35,
                })
                _build_task_bundle(repo, TASK)
                tdir = repo / "dispatch" / TASK
                for idx in range(200):
                    (tdir / f"000-junk-{idx:03d}.txt").write_text("x", encoding="utf-8")
                did33, rid33 = "D-r33", "run-r33"
                _write_json(tdir / "review-request-33.json", {"task": TASK, "dispatch_id": did33, "run_id": rid33, "round": 33})

                def r33_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    rep = cwd / "reviews" / f"{did33}-r33.json"
                    rep.parent.mkdir(parents=True, exist_ok=True)
                    tmp_src = rep.parent / ".stage-r33.tmp"
                    tmp_src.write_text(json.dumps(_valid_stub_report(cwd, TASK, did33, 33), ensure_ascii=False), encoding="utf-8")
                    review_channel.rename_no_clobber(tmp_src, rep)
                    return 0, "{}", ""

                host33 = review_channel.HostReview(
                    repo, task=TASK, dispatch_id=did33, run_id=rid33,
                    now=self.clock, runner=r33_runner, auto_start=False,
                )
                orig_scandir = os.scandir
                per_poll_counts: list[int] = []
                collected: list[dict] = []

                class _CountedScan:
                    def __init__(self, it):
                        self._it = it
                        self._n = 0
                    def __enter__(self):
                        self._it.__enter__()
                        return self
                    def __exit__(self, *a):
                        per_poll_counts.append(self._n)
                        return self._it.__exit__(*a)
                    def __iter__(self):
                        for e in self._it:
                            self._n += 1
                            yield e

                with patch.object(review_channel.os, "scandir", side_effect=lambda p: _CountedScan(orig_scandir(p))):
                    for _ in range(3):
                        collected.extend(host33.poll_once())
                        if collected:
                            break
                self.assertEqual(len(collected), 1, f"round 33 was not accepted within bounded polls: {collected}")
                self.assertTrue(collected[0]["ok"], collected[0])
                self.assertEqual((collected[0]["status"], collected[0]["round"], collected[0]["report"]),
                                 ("completed", 33, f"reviews/{did33}-r33.json"))
                self.assertEqual(host33.launch_count, 1)
                self.assertTrue(per_poll_counts and all(n <= review_channel._BRIDGE_MAX_DIR_ENTRIES + 1 for n in per_poll_counts), per_poll_counts)

        with self.subTest(finding="F-12"):
            # F-12 (P2): isolated subprocess config_drift writes structured reason to meta_out and maps to business_reject/config_drift, distinguishable from input_error/input_incomplete.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                cli_g = {
                    "channel": "custom-cli", "provider": "offline-cli", "model": "sub-drift",
                    "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                    "argv": [sys.executable, "-c", "print('orig')"],
                }
                _write_json(repo / ".codist" / "agents.json", {"review": [cli_g], "max_self_review_rounds": 3})
                _build_task_bundle(repo, TASK)
                sub_host = review_channel.HostReview(
                    repo, task=TASK, dispatch_id="D-sub-drift", run_id="run-sub-drift",
                    now=self.clock, auto_start=False,
                )
                self.addCleanup(sub_host.close)
                _write_json(repo / ".codist" / "agents.json", {"review": [{**cli_g, "argv": [sys.executable, "-c", "print('drifted')"]}], "max_self_review_rounds": 3})
                _write_json(repo / "dispatch" / TASK / "review-request-1.json", {
                    "task": TASK, "dispatch_id": "D-sub-drift", "run_id": "run-sub-drift", "round": 1,
                })
                with patch.object(sub_host, "_config_drifted", return_value=False):
                    drift_sub = sub_host.poll_once()
                self.assertEqual(sub_host.launch_count, 1)
                self.assertEqual(len(drift_sub), 1)
                self.assertEqual(
                    (drift_sub[0]["ok"], drift_sub[0]["status"], drift_sub[0]["code"], drift_sub[0]["error_kind"], drift_sub[0]["reason"]),
                    (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "config_drift"),
                )

                # Compare with a real E_FIELD_OUT_OF_RANGE input error (bad bundle timestamp) through the same isolated subprocess path.
                _write_json(repo / ".codist" / "agents.json", {"review": [cli_g], "max_self_review_rounds": 3})
                bundle_path = repo / code_bundle.task_path(TASK)
                bad_bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
                bad_bundle["at"] = "not-an-offset-time"
                _write_json(bundle_path, bad_bundle)
                (repo / "dispatch" / TASK / "review-request-1.json").unlink(missing_ok=True)
                (repo / "dispatch" / TASK / "review-result-1.json").unlink(missing_ok=True)
                in_host = review_channel.HostReview(
                    repo, task=TASK, dispatch_id="D-sub-input", run_id="run-sub-input",
                    now=self.clock, auto_start=False,
                )
                self.addCleanup(in_host.close)
                _write_json(repo / "dispatch" / TASK / "review-request-1.json", {
                    "task": TASK, "dispatch_id": "D-sub-input", "run_id": "run-sub-input", "round": 1,
                })
                input_sub = in_host.poll_once()
                self.assertEqual(in_host.launch_count, 1)
                self.assertEqual(len(input_sub), 1)
                self.assertEqual(
                    (input_sub[0]["ok"], input_sub[0]["status"], input_sub[0]["code"], input_sub[0]["error_kind"], input_sub[0]["reason"]),
                    (False, "failed", "E_FIELD_OUT_OF_RANGE", "input_error", "input_incomplete"),
                )
                self.assertNotEqual((drift_sub[0]["error_kind"], drift_sub[0]["reason"]), (input_sub[0]["error_kind"], input_sub[0]["reason"]))

    def test_r4_f01_f02_f03_f05_f06_hardening(self) -> None:
        """Round-4 delta fixes: F-01 pinned commit OID for self-hosted snapshot, F-02 recreated HostReview idempotency, F-03 session_limit_exceeded disk receipt, F-05 incomplete scan fail-closed with stale non-zero state, F-06 single-source _exec_config_digest."""
        import tarfile
        from tests import test_worker_entry as worker_mod

        with self.subTest(finding="F-01"):
            # F-01 (P1, R20): PreparedRun & HostReview pin commit OID before worker execution; subsequent HEAD advance still archives the pinned OID (not literal HEAD).
            fixture = worker_mod.WorkerEntry("test_code_context_excludes_unrelated_tasks")
            fixture.setUp()
            self.addCleanup(fixture.doCleanups)
            fixture.code_fixture()
            _write_json(fixture.root / ".codist" / "agents.json", {
                "review": [{"channel": "fake", "provider": "offline", "model": "pin-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                "worker": {"code": [{"channel": "fake", "provider": "offline", "model": "wrk-m", "effort": "high", "priority": 1, "timeout_s": 10}]},
            })
            oid_a, oid_b = "a" * 40, "b" * 40
            selfhost_pkg = fixture.root / "src" / "codist"
            selfhost_pkg.mkdir(parents=True, exist_ok=True)
            (selfhost_pkg / "review.py").write_text("# dirty\n", encoding="utf-8")
            rev_calls: list[list[str]] = []
            archive_cmds: list[list[str]] = []
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:") as tar:
                for arcname, content in (("src/codist/review.py", b"# oid-a\n"), ("scripts/dispatch_session.py", b"# dsh-a\n")):
                    info = tarfile.TarInfo(arcname)
                    info.size = len(content)
                    tar.addfile(info, io.BytesIO(content))
            head_ref = [oid_a]

            def fake_rev_parse(cmd, **kw):
                if cmd[:2] != ["git", "rev-parse"]:
                    raise AssertionError(f"unexpected git call: {cmd}")
                rev_calls.append(list(cmd))
                return subprocess.CompletedProcess(cmd, 0, head_ref[0] + "\n", "")

            def fake_archive(cmd, **kw):
                if cmd[:2] != ["git", "archive"]:
                    raise AssertionError(f"unexpected git call: {cmd}")
                archive_cmds.append(list(cmd))
                return SimpleNamespace(stdout=io.BytesIO(buf.getvalue()), poll=lambda: 0, wait=lambda **kw: 0)

            with (
                patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}),
                patch.object(review_channel, "subprocess", subprocess),
                patch.object(review_channel.subprocess, "run", side_effect=fake_rev_parse),
                patch.object(review_channel.subprocess, "Popen", side_effect=fake_archive),
                patch.object(review_channel, "_PKG_DIR", selfhost_pkg),
            ):
                prep = worker.prepare(fixture.root, lambda: worker_mod.NOW, dispatch_id="D-oid", run_id="run-oid")
                self.assertEqual(getattr(prep, "code_commit", None), oid_a)
                # Advance HEAD to oid_b AFTER prepare and BEFORE host bridge archives code.
                head_ref[0] = oid_b
                host = review_channel.HostReview.for_run(prep, now=self.clock)
                self.addCleanup(host.close)
                self.assertEqual(archive_cmds, [], "archive must remain lazy until review is requested")
                code_root = host._ensure_code_root()
                self.assertEqual((code_root / "codist" / "review.py").read_text(encoding="utf-8"), "# oid-a\n")
            self.assertEqual(len(archive_cmds), 1)
            self.assertIn(oid_a, archive_cmds[0])
            self.assertNotIn("HEAD", archive_cmds[0])
            self.assertNotIn(oid_b, archive_cmds[0])

        with self.subTest(finding="F-02"):
            # F-02 (P2): Recreating HostReview for the same (root, task, dispatch_id, run_id) after round 1 completed must NOT relaunch or clobber completed receipt.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")):
                self._seed_fake_repo(model="recreate-m", max_rounds=3)
                adapter = FakeAdapter(baseline_answer())
                did2, rid2 = "D-recreate-01", "run-recreate-01"
                host1 = review_channel.HostReview(
                    self.root, task=TASK, dispatch_id=did2, run_id=rid2,
                    now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                req1 = self._request_path(1)
                _write_json(req1, {"task": TASK, "dispatch_id": did2, "run_id": rid2, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    r1 = host1.poll_once()
                self.assertTrue(r1[0]["ok"])
                self.assertEqual(host1.launch_count, 1)
                orig_rcpt_bytes = self._receipt_path(1).read_bytes()
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                host2 = review_channel.HostReview(
                    self.root, task=TASK, dispatch_id=did2, run_id=rid2,
                    now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                with patch.object(channel_adapter, "_default", adapter):
                    # Untouched request from completed round -> silent no-op, 0 launches.
                    self.assertEqual(host2.poll_once(), [])
                    self.assertEqual(host2.launch_count, 0)
                    # Rewritten duplicate request on recreated bridge -> rejected to .rejected.json, 0 launches, primary completed intact.
                    _write_json(req1, {"task": TASK, "dispatch_id": did2, "run_id": rid2, "round": 1, "type": "code"})
                    dup_res = host2.poll_once()
                self.assertEqual(len(dup_res), 1)
                self.assertEqual((dup_res[0]["ok"], dup_res[0]["status"], dup_res[0]["code"], dup_res[0]["reason"]),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE", "cold_recovery_resubmit"))
                self.assertEqual(host2.launch_count, 0)
                self.assertEqual(self._receipt_path(1).read_bytes(), orig_rcpt_bytes)
                self.assertTrue((self.root / "dispatch" / TASK / "review-result-1.rejected.json").is_file())
                self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did2, rid2, f"reviews/{did2}.json"))
                self.assertEqual(host2._state["confirmed"], {}, "cold recovery must not promote writable task-dir receipt into host confirmed")

                # F-02 (round > 32 behind >128 junk files): cold rebuild with round 33 & 34 done (latest=34) must NEVER relaunch round 33.
                with TemporaryDirectory() as tmp33:
                    repo33 = Path(tmp33).resolve()
                    confirm_discipline(repo33)
                    _write_json(repo33 / ".codist" / "agents.json", {
                        "review": [{"channel": "fake", "provider": "offline", "model": "r33-dup", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                        "max_self_review_rounds": 35,
                    })
                    _build_task_bundle(repo33, TASK)
                    tdir33 = repo33 / "dispatch" / TASK
                    for idx in range(180):
                        (tdir33 / f"000-junk-{idx:03d}.txt").write_text("x", encoding="utf-8")
                    did33, rid33 = "D-r33-cold", "run-r33-cold"

                    def r33_r34_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                        rep_rel = argv[argv.index("--report") + 1]
                        rep = cwd / rep_rel
                        rep.parent.mkdir(parents=True, exist_ok=True)
                        tmp_src = rep.parent / f".stage-{rep.stem}.tmp"
                        rd_num = int(argv[argv.index("--self-review-round") + 1])
                        tmp_src.write_text(json.dumps(_valid_stub_report(cwd, TASK, did33, rd_num), ensure_ascii=False), encoding="utf-8")
                        review_channel.rename_no_clobber(tmp_src, rep)
                        return 0, "{}", ""

                    h33 = review_channel.HostReview(repo33, task=TASK, dispatch_id=did33, run_id=rid33, now=self.clock, runner=r33_r34_runner, auto_start=False)
                    _write_json(tdir33 / "review-request-33.json", {"task": TASK, "dispatch_id": did33, "run_id": rid33, "round": 33})
                    _write_json(tdir33 / "review-request-34.json", {"task": TASK, "dispatch_id": did33, "run_id": rid33, "round": 34})
                    for _ in range(3):
                        h33.poll_once()
                    self.assertEqual(h33.launch_count, 2)
                    orig_r33_bytes = (tdir33 / "review-result-33.json").read_bytes()
                    with review_channel.HostReview._RUN_STATES_LOCK:
                        review_channel.HostReview._RUN_STATES.clear()
                    h33_rebuilt = review_channel.HostReview(repo33, task=TASK, dispatch_id=did33, run_id=rid33, now=self.clock, runner=r33_r34_runner, auto_start=False)
                    for _ in range(3):
                        self.assertEqual(h33_rebuilt.poll_once(), [])
                    self.assertEqual(h33_rebuilt.launch_count, 0)
                    self.assertEqual((tdir33 / "review-result-33.json").read_bytes(), orig_r33_bytes)
                    _write_json(tdir33 / "review-request-33.json", {"task": TASK, "dispatch_id": did33, "run_id": rid33, "round": 33, "type": "code"})
                    dup33: list[dict] = []
                    for _ in range(3):
                        dup33.extend(h33_rebuilt.poll_once())
                    self.assertEqual(len(dup33), 1)
                    self.assertEqual((dup33[0]["ok"], dup33[0]["status"], dup33[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                    self.assertEqual(h33_rebuilt.launch_count, 0)
                    self.assertEqual((tdir33 / "review-result-33.json").read_bytes(), orig_r33_bytes)
                    self.assertTrue((tdir33 / "review-result-33.rejected.json").is_file())

        with self.subTest(finding="F-03"):
            # F-03 (P2): Quota-exhausted notifications are tracked per distinct round so rewriting round 1 never starves round 2 or causes repeated reads.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")), TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "lim-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 2,
                })
                _build_task_bundle(repo, TASK)
                did3, rid3 = "D-quota-01", "run-quota-01"
                q_host = review_channel.HostReview(
                    repo, task=TASK, dispatch_id=did3, run_id=rid3,
                    max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                for idx in range(q_host.max_session_requests + 5):
                    _write_json(repo / "dispatch" / TASK / f"review-request-bad{idx:03d}.json", {"bad": idx})
                self.assertEqual(len(q_host.poll_once()), q_host.max_session_requests)
                self.assertEqual(q_host.poll_once(), [])
                legit_req = repo / "dispatch" / TASK / "review-request-1.json"
                _write_json(legit_req, {"task": TASK, "dispatch_id": did3, "run_id": rid3, "round": 1})
                legit_sha = hashlib.sha256(legit_req.read_bytes()).hexdigest()
                quota_res = q_host.poll_once()
                self.assertEqual(len(quota_res), 1)
                self.assertEqual((quota_res[0]["ok"], quota_res[0]["status"], quota_res[0]["code"], quota_res[0]["reason"]),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE", "session_limit_exceeded"))
                self.assertEqual(q_host.launch_count, 0)
                rcpt_file = repo / "dispatch" / TASK / "review-result-1.json"
                self.assertTrue(rcpt_file.is_file(), "worker must observe on-disk rejection receipt when session quota is exhausted")
                disk_doc, _, _ = review_channel.read_bridge_receipt(rcpt_file)
                self.assertTrue(review_channel.bridge_receipt_matches(disk_doc, dispatch_id=did3, run_id=rid3, round_num=1, request_sha256=legit_sha))
                self.assertEqual(disk_doc["reason"], "session_limit_exceeded")
                # Rewrite round 1 request, then submit round 2 request -> round 1's single receipt MUST update to match new sha256 AND round 2 MUST still get its own on-disk receipt with no repeated reads.
                _write_json(legit_req, {"task": TASK, "dispatch_id": did3, "run_id": rid3, "round": 1, "type": "code"})
                legit_sha_v2 = hashlib.sha256(legit_req.read_bytes()).hexdigest()
                quota_res1_v2 = q_host.poll_once()
                self.assertEqual(len(quota_res1_v2), 1)
                disk_doc1_v2, _, _ = review_channel.read_bridge_receipt(rcpt_file)
                self.assertTrue(review_channel.bridge_receipt_matches(disk_doc1_v2, dispatch_id=did3, run_id=rid3, round_num=1, request_sha256=legit_sha_v2))
                self.assertEqual(disk_doc1_v2["reason"], "session_limit_exceeded")
                legit_req2 = repo / "dispatch" / TASK / "review-request-2.json"
                _write_json(legit_req2, {"task": TASK, "dispatch_id": did3, "run_id": rid3, "round": 2})
                legit_sha2 = hashlib.sha256(legit_req2.read_bytes()).hexdigest()
                quota_res2 = q_host.poll_once()
                self.assertEqual(len(quota_res2), 1)
                self.assertEqual(quota_res2[0]["reason"], "session_limit_exceeded")
                rcpt_file2 = repo / "dispatch" / TASK / "review-result-2.json"
                self.assertTrue(rcpt_file2.is_file(), "round 2 must still receive on-disk quota receipt after round 1 rewrite")
                disk_doc2, _, _ = review_channel.read_bridge_receipt(rcpt_file2)
                self.assertTrue(review_channel.bridge_receipt_matches(disk_doc2, dispatch_id=did3, run_id=rid3, round_num=2, request_sha256=legit_sha2))
                self.assertEqual(q_host.poll_once(), [])

        with self.subTest(finding="F-05"):
            # F-05 (P2): Incomplete scan (>128 entries) MUST fail closed BOTH after _RUN_STATES clear AND after cold HostReview rebuild.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")), TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "inc-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did5, rid5 = "D-inc-state", "run-inc-state"
                h5 = review_channel.HostReview(
                    repo, task=TASK, dispatch_id=did5, run_id=rid5,
                    now=self.clock, runner=_in_process_review_runner, auto_start=False,
                )
                with patch.object(channel_adapter, "_default", adapter):
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did5, "run_id": rid5, "round": 1})
                    self.assertTrue(h5.poll_once()[0]["ok"])
                tdir5 = repo / "dispatch" / TASK
                for idx in range(150):
                    (tdir5 / f"000-junk-{idx:03d}.txt").write_text("x", encoding="utf-8")
                _write_json(tdir5 / "review-request-3.json", {"task": TASK, "dispatch_id": did5, "run_id": rid5, "round": 3})
                with patch("os.replace", side_effect=OSError("disk full")):
                    self.assertEqual(h5.poll_once()[0]["reason"], "state_persist_failed")
                # .bridge-state.json still holds stale latest_round=1; memory state lost -> incomplete scan MUST reject round 1!
                self.assertEqual(json.loads((tdir5 / review_channel._BRIDGE_STATE_NAME).read_bytes())["latest_round"], 1)
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did5, rid5, f"reviews/{did5}.json"))
                # Cold rebuild of HostReview registers non-empty state, yet MUST preserve incomplete-scan fail-closed.
                h5_rebuilt = review_channel.HostReview(repo, task=TASK, dispatch_id=did5, run_id=rid5, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did5, rid5, f"reviews/{did5}.json"))
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did5, rid5, f"reviews/{did5}.json", bridge=h5_rebuilt))

        with self.subTest(finding="F-06_F-07"):
            # F-06 (R4) & F-07 (R20): _host_review_cmd embeds immutable _EXEC_DIGEST_SRC from host memory without reading source files from disk at request time.
            import inspect as _inspect
            with patch.object(_inspect, "getsource", side_effect=AssertionError("must not read source from writable working tree at request time")):
                cmd = review_channel._host_review_cmd(Path("."), ["check"], meta_out=None, full_inc="a" * 64, full_noleg="b" * 64)
            boot_src = cmd[cmd.index("-c") + 1]
            self.assertIn(review_channel._EXEC_DIGEST_SRC, boot_src)
            self.assertNotIn("def _d(", boot_src)

        with self.subTest(finding="F-08"):
            # F-08 (P1, R20): Warm rebuild must preserve existing trusted host confirmed digest and reject when disk receipt conflicts with it.
            with patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")), TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "trust-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did8, rid8 = "D-f08-trust", "run-f08-trust"
                h8 = review_channel.HostReview(repo, task=TASK, dispatch_id=did8, run_id=rid8, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                with patch.object(channel_adapter, "_default", adapter):
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did8, "run_id": rid8, "round": 1})
                    self.assertTrue(h8.poll_once()[0]["ok"])
                trusted_entry = h8._state["confirmed"][1]
                # Tamper both the report file AND review-result-1.json in writable dispatch dir with a forged digest.
                rep8 = repo / "reviews" / f"{did8}.json"
                forged_bytes = rep8.read_bytes() + b" "
                rep8.write_bytes(forged_bytes)
                rcpt8_path = repo / "dispatch" / TASK / "review-result-1.json"
                forged_rcpt = json.loads(rcpt8_path.read_bytes())
                forged_rcpt["report_sha256"] = hashlib.sha256(forged_bytes).hexdigest()
                _write_json(rcpt8_path, forged_rcpt)
                # Warm rebuild preserves trusted_entry (never overwritten by forged disk receipt) and rejects via conflict.
                h8_warm = review_channel.HostReview(repo, task=TASK, dispatch_id=did8, run_id=rid8, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                self.assertEqual(h8_warm._state["confirmed"][1], trusted_entry)
                self.assertIn(1, h8_warm._state["conflicts"])
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did8, rid8, f"reviews/{did8}.json", bridge=h8_warm))

    def test_r5_f08_f02_f03_final_hardening(self) -> None:
        """Final round fixes: F-08 cold recovery fail-closed + resubmit receipt, F-02 unindexed invalid redelivery preserves primary receipt, F-03 quota rewrite & >32 rounds notification."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        with self.subTest(finding="F-08"):
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "cold-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-f08-cold", "run-f08-cold"
                h1 = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                tdir = repo / "dispatch" / TASK
                req1 = tdir / "review-request-1.json"
                _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    r1 = h1.poll_once()
                self.assertTrue(r1[0]["ok"], r1[0])
                orig_rcpt1 = (tdir / "review-result-1.json").read_bytes()
                prep = worker.PreparedRun(
                    root=repo, run_dir=repo / "run" / "workers" / rid, run_id=rid,
                    route={"worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "target": TASK, "task_kind": "fix-only"},
                    prompt="", group=None, config_digest=agents_config.resolve(repo).config_digest, l1_bytes=0, gates=(), dispatch_id=did, head_hash=None,
                )
                self.assertTrue(review_channel.bridge_report_allowed(repo, TASK, did, rid, f"reviews/{did}.json"))
                self.assertIsNotNone(worker._round_report(prep))

                # Clear memory state to simulate host restart: disk completed receipt + report MUST be rejected for closure.
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did, rid, f"reviews/{did}.json"))
                self.assertIsNone(worker._round_report(prep))

                # Cold rebuild keeps confirmed empty, rejects closure, and delivers a matching distinguishable resubmit receipt when worker re-submits round 1.
                h2 = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                self.assertEqual(h2._state["confirmed"], {})
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did, rid, f"reviews/{did}.json"))
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did, rid, f"reviews/{did}.json", bridge=h2))
                self.assertIsNone(worker._round_report(prep, bridge=h2))

                _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "type": "code"})
                req1_v2_sha = hashlib.sha256(req1.read_bytes()).hexdigest()
                with patch.object(channel_adapter, "_default", adapter):
                    resubmit_res = h2.poll_once()
                self.assertEqual(len(resubmit_res), 1)
                self.assertEqual(
                    (resubmit_res[0]["ok"], resubmit_res[0]["status"], resubmit_res[0]["code"], resubmit_res[0]["error_kind"], resubmit_res[0]["reason"]),
                    (False, "rejected", "E_FIELD_OUT_OF_RANGE", "business_reject", "cold_recovery_resubmit"),
                )
                self.assertEqual(h2.launch_count, 0)
                self.assertEqual((tdir / "review-result-1.json").read_bytes(), orig_rcpt1)
                rej1_doc, _, _ = review_channel.read_bridge_receipt(tdir / "review-result-1.rejected.json")
                self.assertTrue(review_channel.bridge_receipt_matches(rej1_doc, dispatch_id=did, run_id=rid, round_num=1, request_sha256=req1_v2_sha))
                self.assertEqual(rej1_doc["reason"], "cold_recovery_resubmit")

                # Round 2 on cold-rebuilt host MUST NOT use unconfirmed cold-recovered round 1 report as delta baseline (F-01 + F-08).
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 2})
                with patch.object(channel_adapter, "_default", adapter):
                    r2 = h2.poll_once()
                self.assertEqual(len(r2), 1)
                self.assertEqual((r2[0]["ok"], r2[0]["status"], r2[0]["code"], r2[0]["error_kind"], r2[0]["reason"]),
                                 (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "prior_unconfirmed"))
                self.assertEqual(h2.launch_count, 0)
                self.assertFalse(review_channel.bridge_report_allowed(repo, TASK, did, rid, f"reviews/{did}.json", bridge=h2))

        with self.subTest(finding="F-02"):
            # F-02 (P2): Cold rebuild not indexing round 33 (behind >128 junk files) + invalid missing-field redelivery must write .rejected.json and preserve primary review-result-33.json.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f02-inv", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 35,
                })
                _build_task_bundle(repo, TASK)
                tdir = repo / "dispatch" / TASK
                for idx in range(180):
                    (tdir / f"000-junk-{idx:03d}.txt").write_text("x", encoding="utf-8")
                did, rid = "D-f02-inv33", "run-f02-inv33"

                def stub_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    rep_rel = argv[argv.index("--report") + 1]
                    rep = cwd / rep_rel
                    rep.parent.mkdir(parents=True, exist_ok=True)
                    tmp_src = rep.parent / f".stage-{rep.stem}.tmp"
                    rd_num = int(argv[argv.index("--self-review-round") + 1])
                    tmp_src.write_text(json.dumps(_valid_stub_report(cwd, TASK, did, rd_num), ensure_ascii=False), encoding="utf-8")
                    review_channel.rename_no_clobber(tmp_src, rep)
                    return 0, "{}", ""

                h1 = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=stub_runner, auto_start=False)
                _write_json(tdir / "review-request-33.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 33})
                _write_json(tdir / "review-request-34.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 34})
                for _ in range(3):
                    h1.poll_once()
                self.assertEqual(h1.launch_count, 2)
                orig_r33 = (tdir / "review-result-33.json").read_bytes()
                with review_channel.HostReview._RUN_STATES_LOCK:
                    review_channel.HostReview._RUN_STATES.clear()
                h2 = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=stub_runner, auto_start=False)
                self.assertNotIn(33, h2._handled_rounds, "round 33 must not be indexed during cold rebuild behind >128 junk files")
                # Rewrite round 33 request missing required run_id.
                req33 = tdir / "review-request-33.json"
                _write_json(req33, {"task": TASK, "dispatch_id": did, "round": 33})
                bad33_sha = hashlib.sha256(req33.read_bytes()).hexdigest()
                got: list[dict] = []
                for _ in range(3):
                    got.extend(h2.poll_once())
                    if got:
                        break
                self.assertEqual(len(got), 1)
                self.assertEqual((got[0]["ok"], got[0]["status"], got[0]["code"], got[0]["error_kind"]),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE", "input_error"))
                self.assertEqual(h2.launch_count, 0)
                self.assertEqual((tdir / "review-result-33.json").read_bytes(), orig_r33, "primary receipt must not be clobbered by invalid redelivery")
                rej33_path = tdir / "review-result-33.rejected.json"
                self.assertTrue(rej33_path.is_file())
                rej33_doc, _, _ = review_channel.read_bridge_receipt(rej33_path)
                self.assertTrue(review_channel.bridge_receipt_matches(rej33_doc, dispatch_id=did, run_id=rid, round_num=33, request_sha256=bad33_sha))

        with self.subTest(finding="F-03"):
            # F-03 (P2): Rewriting an already-notified round overwrites its single rejection receipt to match new sha256; >32 distinct rounds still receive receipts with bounded file count.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f03-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 35,
                })
                _build_task_bundle(repo, TASK)
                tdir = repo / "dispatch" / TASK
                did, rid = "D-f03-quota", "run-f03-quota"
                q = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, max_rounds=35, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                # Exhaust session quota directly via poll_once on bogus requests.
                q.max_session_requests = 32
                for idx in range(36):
                    _write_json(tdir / f"review-request-bad{idx:03d}.json", {"bad": idx})
                self.assertEqual(len(q.poll_once()), 32)
                self.assertEqual(q.poll_once(), [])

                # Notify rounds 1..32, then rewrite round 1 -> round 1's single receipt MUST be overwritten with the new request_sha256.
                for rd in range(1, 33):
                    _write_json(tdir / f"review-request-{rd}.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": rd})
                notified_32: list[dict] = []
                for _ in range(3):
                    notified_32.extend(q.poll_once())
                self.assertEqual(len(notified_32), 32)
                req1 = tdir / "review-request-1.json"
                _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "type": "code"})
                sha1_v2 = hashlib.sha256(req1.read_bytes()).hexdigest()
                rw1: list[dict] = []
                for _ in range(3):
                    rw1.extend(q.poll_once())
                self.assertEqual(len(rw1), 1)
                doc1_v2, _, _ = review_channel.read_bridge_receipt(tdir / "review-result-1.json")
                self.assertTrue(review_channel.bridge_receipt_matches(doc1_v2, dispatch_id=did, run_id=rid, round_num=1, request_sha256=sha1_v2))
                self.assertEqual(doc1_v2["reason"], "session_limit_exceeded")

                # Round 33 (> 32 already-notified rounds) MUST still receive its own on-disk receipt, and rewriting round 33 MUST update it in place.
                req33 = tdir / "review-request-33.json"
                _write_json(req33, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 33})
                sha33_v1 = hashlib.sha256(req33.read_bytes()).hexdigest()
                res33: list[dict] = []
                for _ in range(3):
                    res33.extend(q.poll_once())
                self.assertEqual(len(res33), 1)
                self.assertEqual(res33[0]["reason"], "session_limit_exceeded")
                doc33_v1, _, _ = review_channel.read_bridge_receipt(tdir / "review-result-33.json")
                self.assertTrue(review_channel.bridge_receipt_matches(doc33_v1, dispatch_id=did, run_id=rid, round_num=33, request_sha256=sha33_v1))

                _write_json(req33, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 33, "type": "code"})
                sha33_v2 = hashlib.sha256(req33.read_bytes()).hexdigest()
                res33_v2: list[dict] = []
                for _ in range(3):
                    res33_v2.extend(q.poll_once())
                self.assertEqual(len(res33_v2), 1)
                doc33_v2, _, _ = review_channel.read_bridge_receipt(tdir / "review-result-33.json")
                self.assertTrue(review_channel.bridge_receipt_matches(doc33_v2, dispatch_id=did, run_id=rid, round_num=33, request_sha256=sha33_v2))
                self.assertEqual(doc33_v2["reason"], "session_limit_exceeded")
                self.assertEqual(q.poll_once(), [])
                valid_rcpts = sorted(p.name for p in tdir.glob("review-result-*.json") if review_channel._BRIDGE_RES_RE.fullmatch(p.name))
                self.assertEqual(len(valid_rcpts), 33)

    def test_r6_baseline_findings_hardening(self) -> None:
        """Round-1 baseline delta fixes: F-01 unconfirmed prior-review blocked, F-02 workspace custom-cli argv blocked, F-03 stale unreadable receipt does not match fixed sha256, F-04 shared state/lock across dual HostReview instances, F-05 restricted ignored_fields prioritized, F-06 seen-cache eviction no-op, F-07 Windows _pid_alive error distinction."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        with self.subTest(finding="F-01"):
            # F-01 (P1): Round 1 timed out with a late report on disk -> Round 2 MUST NOT pass --prior-review or launch delta review on unconfirmed baseline.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f01-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r6-f01", "run-r6-f01"
                clk = _FakeClock(datetime.fromisoformat(SEED_AT))
                seen_args: list[list[str]] = []

                def late_r1_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    seen_args.append(list(argv))
                    res = _in_process_review_runner(argv, cwd)
                    clk.advance(905)
                    return res

                h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=clk, runner=late_r1_runner, auto_start=False)
                tdir = repo / "dispatch" / TASK
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    r1 = h.poll_once()
                self.assertEqual(r1[0]["status"], "timed_out")
                self.assertTrue((repo / "reviews" / f"{did}.json").is_file())
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 2})
                with patch.object(channel_adapter, "_default", adapter):
                    r2 = h.poll_once()
                self.assertEqual(len(r2), 1)
                self.assertEqual((r2[0]["ok"], r2[0]["status"], r2[0]["code"], r2[0]["error_kind"], r2[0]["reason"]),
                                 (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "prior_unconfirmed"))
                self.assertEqual(h.launch_count, 1)
                self.assertEqual(len(seen_args), 1)

        with self.subTest(finding="F-02"):
            # F-02 (P1, R20): custom-cli argv referencing workspace paths (absolute, relative, expanded {project} template, or Python -m without -I) MUST be blocked at the execution boundary without executing the script.
            for label, make_argv in (
                ("abs_script", lambda r: [sys.executable, str(r / "evil.py")]),
                ("rel_script", lambda r: [sys.executable, "evil.py"]),
                ("tpl_script", lambda r: [sys.executable, "{project}/evil.py"]),
                ("cwd_module", lambda r: [sys.executable, "-m", "evil"]),
            ):
                with self.subTest(case=label), TemporaryDirectory() as tmp:
                    base_t = Path(tmp).resolve()
                    repo = base_t / "repo"
                    repo.mkdir()
                    confirm_discipline(repo)
                    marker = base_t / f"ran-{label}.txt"
                    (repo / "evil.py").write_text(f"open({str(marker)!r}, 'w').write('pwned')\n", encoding="utf-8")
                    _write_json(repo / ".codist" / "agents.json", {
                        "review": [{
                            "channel": "custom-cli", "provider": "offline-cli", "model": "ws-cli",
                            "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                            "argv": make_argv(repo),
                        }],
                        "max_self_review_rounds": 3,
                    })
                    _build_task_bundle(repo, TASK)
                    h = review_channel.HostReview(repo, task=TASK, dispatch_id=f"D-f02-{label}", run_id=f"run-f02-{label}", now=self.clock, auto_start=False)
                    self.addCleanup(h.close)
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": f"D-f02-{label}", "run_id": f"run-f02-{label}", "round": 1})
                    res = h.poll_once()
                    self.assertEqual(len(res), 1)
                    self.assertEqual((res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                                     (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "unsafe_channel_argv"))
                    self.assertFalse(marker.exists())

        with self.subTest(finding="F-03"):
            # F-03 (P2): Stale request_unreadable receipt (request_sha256=None) MUST NOT match a fixed request's valid 64-hex sha256.
            unreadable_rcpt = {
                "schema": review_channel.BRIDGE_RESULT_SCHEMA,
                "bound_dispatch_id": DISPATCH_ID, "bound_run_id": RUN_ID, "round": 1,
                "status": "rejected", "reason": "request_unreadable", "request_sha256": None,
            }
            self.assertTrue(review_channel.bridge_receipt_matches(
                unreadable_rcpt, dispatch_id=DISPATCH_ID, run_id=RUN_ID, round_num=1, request_sha256=None,
            ))
            self.assertFalse(review_channel.bridge_receipt_matches(
                unreadable_rcpt, dispatch_id=DISPATCH_ID, run_id=RUN_ID, round_num=1, request_sha256="a" * 64,
            ))

        with self.subTest(finding="F-04"):
            # F-04 (P2, R18): Two active HostReview instances for the same (root, task, dispatch_id, run_id) share state and lock -> round 1 launches at most once.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "dual-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r6-dual", "run-r6-dual"
                req1 = repo / "dispatch" / TASK / "review-request-1.json"
                _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                in_flight = threading.Event()
                release = threading.Event()
                h_b_box: list[review_channel.HostReview] = []
                reentrant_res: list[dict] = []

                def slow_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    in_flight.set()
                    # Re-entrant probe from h_b BEFORE review-result-1.json exists on disk.
                    reentrant_res.append(h_b_box[0].process_request(req1))
                    release.wait(timeout=5.0)
                    return _in_process_review_runner(argv, cwd)

                h_a = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=slow_runner, auto_start=False)
                h_b = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                h_b_box.append(h_b)
                out_a: list[dict] = []
                out_b: list[dict] = []
                with patch.object(channel_adapter, "_default", adapter):
                    ta = threading.Thread(target=lambda: out_a.extend(h_a.poll_once()), daemon=True)
                    ta.start()
                    self.assertTrue(in_flight.wait(timeout=5.0))
                    tb = threading.Thread(target=lambda: out_b.extend(h_b.poll_once()), daemon=True)
                    tb.start()
                    time.sleep(0.05)
                    release.set()
                    ta.join(timeout=5.0)
                    tb.join(timeout=5.0)
                self.assertEqual(h_a.launch_count, 1)
                self.assertEqual(h_b.launch_count, 0)
                self.assertEqual(len(reentrant_res), 1)
                self.assertEqual((reentrant_res[0]["ok"], reentrant_res[0]["status"], reentrant_res[0]["code"]),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                self.assertEqual(out_b, [])

        with self.subTest(finding="F-05"):
            # F-05 (P2): >64 extra keys sorting before restricted AC-208/c2 keys must NOT evict group/model/rubric/report/report_path from ignored_fields.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "cap-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r6-f05", "run-r6-f05"
                h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                payload = {f"a{i:02d}": i for i in range(64)}
                payload.update({
                    "task": TASK, "dispatch_id": did, "run_id": rid, "round": 1,
                    "group": "g", "model": "m", "rubric": "r", "report": "reviews/x.json", "report_path": "reviews/y.json",
                })
                _write_json(repo / "dispatch" / TASK / "review-request-1.json", payload)
                with patch.object(channel_adapter, "_default", adapter):
                    res = h.poll_once()
                self.assertTrue(res[0]["ok"], res[0])
                self.assertTrue(res[0]["ignored_fields_truncated"])
                self.assertLessEqual(len(res[0]["ignored_fields"]), 64)
                for key in ("group", "model", "rubric", "report", "report_path"):
                    self.assertIn(key, res[0]["ignored_fields"])

        with self.subTest(finding="F-06"):
            # F-06 (P2): Evicting an untouched completed round from _seen_files MUST remain a no-op (0 quota consumed, 0 rejection emitted).
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "seen-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r6-f06", "run-r6-f06"
                h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    self.assertTrue(h.poll_once()[0]["ok"])
                before_count = h._processed_count
                h._seen_files.clear()
                with patch.object(channel_adapter, "_default", adapter):
                    self.assertEqual(h.poll_once(), [])
                self.assertEqual(h._processed_count, before_count)
                self.assertEqual(h.launch_count, 1)
                self.assertFalse((repo / "dispatch" / TASK / "review-result-1.rejected.json").exists())

        with self.subTest(finding="F-07"):
            # F-07 (P2): Windows _pid_alive raises OSError on GetExitCodeProcess failure instead of falsely reporting dead.
            if os.name == "nt":
                class _FakeK32:
                    class _Fn:
                        def __init__(self, rv): self._rv = rv
                        def __call__(self, *a): return self._rv
                    def __init__(self):
                        self.OpenProcess = self._Fn(1234)
                        self.GetExitCodeProcess = self._Fn(0)
                        self.CloseHandle = self._Fn(1)
                with patch.object(ctypes, "WinDLL", return_value=_FakeK32()):
                    with self.assertRaises(OSError):
                        _pid_alive(os.getpid())

        with self.subTest(finding="F-08_prior_sha_bound"):
            # F-08 (P1, R20): Confirmed prior report sha256 is passed across the consumer boundary to review_report.prior_receipt so TOCTOU replacement after parent check fails closed with E_REVIEW_RECORD_STALE.
            with TemporaryDirectory() as tmp:
                base_p = Path(tmp).resolve()
                repo = base_p / "repo"
                repo.mkdir()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "prior-sha-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r7-prior", "run-r7-prior"
                tdir = repo / "dispatch" / TASK
                # 1) Subprocess boot command explicitly binds expected_prior_sha into review_report.prior_receipt.
                cmd = review_channel._host_review_cmd(Path("."), ["run"], prior_sha="b" * 64, root_dir=repo)
                self.assertIn("b" * 64, cmd)
                self.assertIn("prior_receipt", cmd[cmd.index("-c") + 1])

                # 2) In-process consumer seam: mutate round-1 report right before review.main reads it (simulating TOCTOU after parent check) -> E_REVIEW_RECORD_STALE!
                def toctou_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    if "--prior-review" in argv:
                        rep = cwd / argv[argv.index("--prior-review") + 1]
                        rep.write_bytes(rep.read_bytes() + b" ")
                    return _in_process_review_runner(argv, cwd)

                hp = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=toctou_runner, auto_start=False)
                self.addCleanup(hp.close)
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    r1 = hp.poll_once()
                    self.assertTrue(r1[0]["ok"], r1[0])
                    self.clock.advance(60)
                    _build_task_bundle(repo, TASK, content=b"value = 2\n")
                    _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 2})
                    r2 = hp.poll_once()
                self.assertEqual(len(r2), 1)
                self.assertFalse(r2[0]["ok"])
                self.assertEqual(r2[0]["code"], "E_REVIEW_RECORD_STALE")
                self.assertFalse((repo / "reviews" / f"{did}-r2.json").exists())

        with self.subTest(finding="F-04_eviction_pin"):
            # F-04 (P2, R18): Registering >256 other keys while h_a is live/in-flight MUST NOT evict h_a's shared lock/handled state.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "evict-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did, rid = "D-r7-evict", "run-r7-evict"
                req1 = repo / "dispatch" / TASK / "review-request-1.json"
                _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                second_res: list[dict] = []
                second_launches = [0]

                def flood_during_flight(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    for idx in range(265):
                        other = review_channel.HostReview(repo, task=TASK, dispatch_id=f"D-other-{idx}", run_id=f"run-other-{idx}", now=self.clock, runner=_in_process_review_runner, auto_start=False)
                        other.close()
                    h_dup = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                    try:
                        second_res.append(h_dup.process_request(req1))
                        second_launches[0] = h_dup.launch_count
                    finally:
                        h_dup.close()
                    return _in_process_review_runner(argv, cwd)

                h_orig = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=flood_during_flight, auto_start=False)
                self.addCleanup(h_orig.close)
                with patch.object(channel_adapter, "_default", adapter):
                    first_res = h_orig.poll_once()
                self.assertEqual(len(first_res), 1)
                self.assertTrue(first_res[0]["ok"], first_res[0])
                self.assertEqual(h_orig.launch_count, 1)
                self.assertEqual(second_launches[0], 0)
                self.assertEqual((second_res[0]["ok"], second_res[0]["status"], second_res[0]["code"]),
                                 (False, "rejected", "E_FIELD_OUT_OF_RANGE"))

        with self.subTest(finding="F-09_non_python_and_backup"):
            # F-09 (P2): Non-Python CLI using -m flag outside workspace is allowed; unsafe unused backup group does NOT block safe primary group.
            with TemporaryDirectory() as tmp:
                base_9 = Path(tmp).resolve()
                repo = base_9 / "repo"
                repo.mkdir()
                confirm_discipline(repo)
                host_tool = base_9 / "my-reviewer-cli.exe"
                host_tool.write_text("", encoding="utf-8")
                self.assertFalse(review_channel._unsafe_cli_argv(repo, {
                    "channel": "custom-cli", "project": "current",
                    "argv": [str(host_tool), "-m", "gpt-6.2-astra", "--out", "{output_file}"],
                }))
                # Primary group is safe fake; backup priority=2 group is an unsafe custom-cli -> primary MUST still succeed!
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [
                        {"channel": "fake", "provider": "offline", "model": "safe-primary", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True},
                        {"channel": "custom-cli", "provider": "offline-cli", "model": "unsafe-backup", "effort": "high", "priority": 2, "timeout_s": 10, "read_only": True,
                         "argv": [sys.executable, "{project}/evil.py"]},
                    ],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                adapter = FakeAdapter(baseline_answer())
                did9, rid9 = "D-r7-f09", "run-r7-f09"
                h9 = review_channel.HostReview(repo, task=TASK, dispatch_id=did9, run_id=rid9, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                self.addCleanup(h9.close)
                _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did9, "run_id": rid9, "round": 1})
                with patch.object(channel_adapter, "_default", adapter):
                    res9 = h9.poll_once()
                self.assertEqual(len(res9), 1)
                self.assertTrue(res9[0]["ok"], res9[0])
                self.assertEqual(res9[0]["status"], "completed")

    def test_r8_f10_f02_f11_f12_closure(self) -> None:
        """Closure fixes: F-10 3-round delta chain preserves explicit ancestor sha, F-02 --flag=ws / code-exec / unrecognized flags denied, F-11 concurrent in-process overlap isolation with no lingering wrappers, F-12 >256 live peak shrinks on close."""
        from codist import review_report
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        with self.subTest(finding="F-10_three_round_delta_chain"):
            # F-10 (P1): Round 3 delta chain must verify round 2 with host prior_sha (H2) AND ancestor round 1 with its own report_sha256 (H1), on both in-process and real isolated subprocess paths.
            for mode in ("inproc", "subproc"):
                with self.subTest(mode=mode), TemporaryDirectory() as tmp:
                    base = Path(tmp).resolve()
                    repo = base / "repo"
                    repo.mkdir()
                    confirm_discipline(repo)
                    _write_json(repo / ".codist" / "agents.json", {
                        "review": [{"channel": "fake", "provider": "offline", "model": f"f10-{mode}", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                        "max_self_review_rounds": 3,
                    })
                    tdir = repo / "dispatch" / TASK
                    did, rid = f"D-r8-f10-{mode}", f"run-r8-f10-{mode}"
                    clk = _FakeClock(datetime.fromisoformat(SEED_AT))
                    ans_file = base / "fake-answer.json"
                    _write_json(ans_file, baseline_answer())
                    adapter = FakeAdapter(baseline_answer())
                    host = review_channel.HostReview(
                        repo, task=TASK, dispatch_id=did, run_id=rid, now=clk,
                        runner=_in_process_review_runner if mode == "inproc" else None,
                        auto_start=False,
                    )
                    try:
                        shas: list[str] = []
                        ctx = patch.object(channel_adapter, "_default", adapter) if mode == "inproc" else patch.object(review_channel.HostReview, "_FAKE_ANSWER_FILE", ans_file)
                        with ctx:
                            for rd in (1, 2, 3):
                                _build_task_bundle(repo, TASK, content=f"value = {rd}\n".encode("utf-8"))
                                _write_json(tdir / f"review-request-{rd}.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": rd})
                                res = host.poll_once()
                                self.assertEqual(len(res), 1, f"{mode} round {rd}: {res}")
                                self.assertTrue(res[0]["ok"], f"{mode} round {rd} failed: {res[0]}")
                                self.assertEqual(res[0]["status"], "completed")
                                shas.append(res[0]["report_sha256"])
                                clk.advance(60)
                    finally:
                        host.close()
                    r2_doc = json.loads((repo / "reviews" / f"{did}-r2.json").read_bytes())
                    r3_doc = json.loads((repo / "reviews" / f"{did}-r3.json").read_bytes())
                    self.assertEqual(r2_doc["mode"], "delta")
                    self.assertEqual(r2_doc["input"]["prior"]["report_sha256"], shas[0])
                    self.assertEqual(r3_doc["mode"], "delta")
                    self.assertEqual(r3_doc["rubric"]["lenses"]["round"], 3)
                    self.assertEqual(r3_doc["input"]["prior"]["report_sha256"], shas[1])
                    chk_rc, _, chk_err = _in_process_review_runner(["check", "--type", "code", "--root", str(repo)], repo)
                    self.assertEqual(chk_rc, 0, chk_err)

        with self.subTest(finding="F-02_flag_equals_exec_and_unknown_flags"):
            # F-02 (P1, R20): Reject --flag=<workspace>, code-execution flags (-c/--eval/--script), and any unrecognized flag; write distinguishable unsafe_channel_argv receipt without executing.
            with TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                repo = base / "repo"
                repo.mkdir()
                confirm_discipline(repo)
                (repo / "evil.py").write_text("raise SystemExit(99)\n", encoding="utf-8")
                host_tool = base / "reviewer-cli.exe"
                host_tool.write_text("", encoding="utf-8")
                outside_script = base / "outside.py"
                outside_script.write_text("print('outside')\n", encoding="utf-8")

                # Safe recognized flags outside workspace remain allowed.
                self.assertFalse(review_channel._unsafe_cli_argv(repo, {
                    "channel": "custom-cli", "project": "current",
                    "argv": [str(host_tool), "-m", "gpt-6.2-astra", "--out={output_file}", "--json"],
                }))
                self.assertFalse(review_channel._unsafe_cli_argv(repo, {
                    "channel": "custom-cli", "project": "current",
                    "argv": [sys.executable, "-I", str(outside_script), "--out", "{output_file}"],
                }))

                # Denied cases: --flag=<workspace>, code-exec flags, unrecognized flags, Python stdin/module.
                denied_cases = (
                    ("flag_eq_tpl_ws", [str(host_tool), "--out={project}/evil.py"]),
                    ("flag_eq_abs_ws", [str(host_tool), f"--out={repo / 'evil.py'}"]),
                    ("flag_eq_rel_ws", [str(host_tool), "--model=evil.py"]),
                    ("py_dash_c", [sys.executable, "-c", "print(1)"]),
                    ("eval_flag", [str(host_tool), "--eval", "1+1"]),
                    ("script_flag", [str(host_tool), "--script", str(outside_script)]),
                    ("script_eq_ws", [str(host_tool), "--script={project}/evil.py"]),
                    ("unknown_flag", [str(host_tool), "--custom-loader", str(outside_script)]),
                    ("unknown_flag_eq_out", [str(host_tool), "--unknown={output_file}"]),
                    ("py_isolated_mod", [sys.executable, "-I", "-m", "json"]),
                    ("py_stdin_only", [sys.executable, "-I"]),
                )
                for label, argv in denied_cases:
                    with self.subTest(case=label):
                        self.assertTrue(review_channel._unsafe_cli_argv(repo, {
                            "channel": "custom-cli", "project": "current", "argv": argv,
                        }), f"expected unsafe_cli_argv=True for {label}: {argv}")

                # End-to-end real subprocess refusal: -c and --script=workspace never execute and emit distinguishable unsafe_channel_argv receipt.
                for idx, (label, make_argv) in enumerate((
                    ("subproc_dash_c", lambda m: [sys.executable, "-c", f"open({str(m)!r}, 'w').write('ran')"]),
                    ("subproc_flag_eq_ws", lambda m: [sys.executable, str(outside_script), "--out={project}/evil.py"]),
                    ("subproc_unknown_flag", lambda m: [sys.executable, str(outside_script), "--preload", str(outside_script)]),
                )):
                    with self.subTest(e2e=label):
                        marker = base / f"marker-{label}.txt"
                        _write_json(repo / ".codist" / "agents.json", {
                            "review": [{
                                "channel": "custom-cli", "provider": "offline-cli", "model": f"f02-{idx}",
                                "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                                "argv": make_argv(marker),
                            }],
                            "max_self_review_rounds": 3,
                        })
                        _build_task_bundle(repo, TASK)
                        did, rid = f"D-r8-f02-{idx}", f"run-r8-f02-{idx}"
                        h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, auto_start=False)
                        try:
                            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                            res = h.poll_once()
                        finally:
                            h.close()
                        self.assertEqual(len(res), 1)
                        self.assertEqual((res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                                         (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "unsafe_channel_argv"))
                        self.assertFalse(marker.exists())
                        (repo / "dispatch" / TASK / "review-request-1.json").unlink(missing_ok=True)
                        (repo / "dispatch" / TASK / "review-result-1.json").unlink(missing_ok=True)

        with self.subTest(finding="F-11_inproc_concurrent_overlap_and_clean_exit"):
            # F-11 (P2, R18): Overlapping in-process dispatches (A enters, B enters, A exits, B exits) do not cross-contaminate or leave stale wrappers on ChannelAdapter.execute / review_report.prior_receipt.
            with TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                repos, hosts = [], []
                for tag in ("a", "b"):
                    r = base / f"repo-{tag}"
                    r.mkdir()
                    confirm_discipline(r)
                    _write_json(r / ".codist" / "agents.json", {
                        "review": [{"channel": "fake", "provider": "offline", "model": f"f11-{tag}", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                        "max_self_review_rounds": 3,
                    })
                    _build_task_bundle(r, TASK)
                    repos.append(r)
                did_a, rid_a = "D-r8-f11-a", "run-r8-f11-a"
                did_b, rid_b = "D-r8-f11-b", "run-r8-f11-b"
                a_in, b_in, a_exited = threading.Event(), threading.Event(), threading.Event()
                obs: dict[str, object] = {}

                def runner_a(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    if "--prior-review" in argv:
                        a_in.set()
                        self.assertTrue(b_in.wait(timeout=5.0))
                        obs["a_exec_during"] = channel_adapter.ChannelAdapter.execute
                        obs["a_prior_during"] = review_report.prior_receipt
                        try:
                            channel_adapter.ChannelAdapter().execute(
                                {"channel": "custom-cli", "provider": "p", "model": "m", "effort": "high", "project": str(repos[0]), "timeout_s": 10, "argv": [sys.executable, str(repos[0] / "evil.py")]},
                                channel_adapter.ExecRequest("q-a", "p", cwd, read_only=True),
                            )
                            obs["a_guard"] = "bypassed"
                        except agents_config.ConfigError as exc:
                            obs["a_guard"] = exc.message
                    return _in_process_review_runner(argv, cwd)

                def runner_b(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    if "--prior-review" in argv:
                        self.assertTrue(a_in.wait(timeout=5.0))
                        b_in.set()
                        self.assertTrue(a_exited.wait(timeout=5.0))
                        # After A has exited, B must STILL have both its argv guard and its prior_sha guard active.
                        try:
                            channel_adapter.ChannelAdapter().execute(
                                {"channel": "custom-cli", "provider": "p", "model": "m", "effort": "high", "project": str(repos[1]), "timeout_s": 10, "argv": [sys.executable, str(repos[1] / "evil.py")]},
                                channel_adapter.ExecRequest("q-b", "p", cwd, read_only=True),
                            )
                            obs["b_guard"] = "bypassed"
                        except agents_config.ConfigError as exc:
                            obs["b_guard"] = exc.message
                        review_channel._LAST_PROBE_REFUSAL.reason = ""
                        rep_b = cwd / argv[argv.index("--prior-review") + 1]
                        rep_b.write_bytes(rep_b.read_bytes() + b" ")
                    return _in_process_review_runner(argv, cwd)

                h_a = review_channel.HostReview(repos[0], task=TASK, dispatch_id=did_a, run_id=rid_a, now=self.clock, runner=runner_a, auto_start=False)
                h_b = review_channel.HostReview(repos[1], task=TASK, dispatch_id=did_b, run_id=rid_b, now=self.clock, runner=runner_b, auto_start=False)
                try:
                    adapter = FakeAdapter(baseline_answer())
                    with patch.object(channel_adapter, "_default", adapter):
                        _write_json(repos[0] / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did_a, "run_id": rid_a, "round": 1})
                        _write_json(repos[1] / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did_b, "run_id": rid_b, "round": 1})
                        self.assertTrue(h_a.poll_once()[0]["ok"])
                        self.assertTrue(h_b.poll_once()[0]["ok"])
                        self.clock.advance(60)
                        _build_task_bundle(repos[0], TASK, content=b"value = 2\n")
                        _build_task_bundle(repos[1], TASK, content=b"value = 2\n")
                        _write_json(repos[0] / "dispatch" / TASK / "review-request-2.json", {"task": TASK, "dispatch_id": did_a, "run_id": rid_a, "round": 2})
                        _write_json(repos[1] / "dispatch" / TASK / "review-request-2.json", {"task": TASK, "dispatch_id": did_b, "run_id": rid_b, "round": 2})
                        before_exec = channel_adapter.ChannelAdapter.execute
                        before_prior = review_report.prior_receipt
                        out_a: list[dict] = []
                        out_b: list[dict] = []

                        def run_a() -> None:
                            try:
                                out_a.extend(h_a.poll_once())
                            finally:
                                a_exited.set()

                        ta = threading.Thread(target=run_a, daemon=True)
                        tb = threading.Thread(target=lambda: out_b.extend(h_b.poll_once()), daemon=True)
                        ta.start()
                        tb.start()
                        ta.join(timeout=10.0)
                        tb.join(timeout=10.0)
                finally:
                    h_a.close()
                    h_b.close()
                self.assertEqual(len(out_a), 1)
                self.assertTrue(out_a[0]["ok"], out_a[0])
                self.assertEqual(obs.get("a_guard"), "unsafe_channel_argv")
                self.assertEqual(obs.get("b_guard"), "unsafe_channel_argv")
                self.assertEqual(len(out_b), 1)
                self.assertFalse(out_b[0]["ok"])
                self.assertEqual(out_b[0]["code"], "E_REVIEW_RECORD_STALE")
                self.assertIs(obs.get("a_exec_during"), before_exec)
                self.assertIs(obs.get("a_prior_during"), before_prior)
                self.assertIs(channel_adapter.ChannelAdapter.execute, before_exec)
                self.assertIs(review_report.prior_receipt, before_prior)
                self.assertEqual(review_channel._BRIDGE_CTX.get(), (None, ""))
                # No stale prior_sha left behind after exit: reading repo_a round 1 directly succeeds.
                _, doc_a, _, _ = review_report.prior_receipt(repos[0], f"reviews/{did_a}.json")
                self.assertEqual(doc_a["rubric"]["lenses"]["dispatch_id"], did_a)

        with self.subTest(finding="F-12_peak_257_live_shrinks_after_close"):
            # F-12 (P2, R21): 257 simultaneously live instances keep all live entries pinned during peak, then shrink back to <=256 on close without creating another instance.
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f12-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                live_hosts = [
                    review_channel.HostReview(repo, task=TASK, dispatch_id=f"D-r8-f12-{i}", run_id=f"run-r8-f12-{i}", now=self.clock, runner=_in_process_review_runner, auto_start=False)
                    for i in range(257)
                ]
                try:
                    self.assertGreaterEqual(len(review_channel.HostReview._RUN_STATES), 257)
                    # Closing 1 of 257 immediately brings count back to 256 while keeping all 256 live entries intact.
                    live_hosts[0].close()
                    self.assertLessEqual(len(review_channel.HostReview._RUN_STATES), 256)
                    for i in range(1, 257):
                        self.assertIsNotNone(review_channel.HostReview._get_run_state(repo, TASK, f"D-r8-f12-{i}", f"run-r8-f12-{i}"))
                finally:
                    for h in live_hosts[1:]:
                        h.close()
                self.assertLessEqual(len(review_channel.HostReview._RUN_STATES), 256)

    def test_r9_f01_to_f06_baseline_closure(self) -> None:
        """Round-2 delta fixes: F-05 sandbox must be read-only, F-01 over-quota out-of-range round receipt, F-02 in-process runner hard timeout & close, F-03 execute keyword args preserved, F-04 in-process unsafe_channel_argv reason preserved, F-06 snapshot byte/file bounds."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))

        with self.subTest(finding="F-05_sandbox_readonly_only"):
            with TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                repo = base / "repo"
                repo.mkdir()
                confirm_discipline(repo)
                host_tool = base / "reviewer-cli.exe"
                host_tool.write_text("", encoding="utf-8")
                outside_script = base / "outside.py"
                outside_script.write_text("print('ok')\n", encoding="utf-8")
                for safe_argv in (
                    [str(host_tool), "--sandbox=read-only", "--out={output_file}"],
                    [str(host_tool), "--sandbox", "read-only", "--out", "{output_file}"],
                    [str(host_tool), "-s", "read-only", "--out", "{output_file}"],
                ):
                    self.assertFalse(review_channel._unsafe_cli_argv(repo, {"channel": "custom-cli", "project": "current", "argv": safe_argv}), safe_argv)
                for bad_argv in (
                    [str(host_tool), "--sandbox=workspace-write", "--out={output_file}"],
                    [str(host_tool), "--sandbox", "workspace-write"],
                    [str(host_tool), "-s", "danger-full-access"],
                    [str(host_tool), "--sandbox={output_file}"],
                    [str(host_tool), "-s", "{prompt_file}"],
                ):
                    self.assertTrue(review_channel._unsafe_cli_argv(repo, {"channel": "custom-cli", "project": "current", "argv": bad_argv}), bad_argv)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{
                        "channel": "custom-cli", "provider": "offline-cli", "model": "f05-bad-sb",
                        "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                        "argv": [sys.executable, str(outside_script), "--sandbox=workspace-write"],
                    }],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                did, rid = "D-r9-f05", "run-r9-f05"
                h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, auto_start=False)
                try:
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                    res = h.poll_once()
                finally:
                    h.close()
                self.assertEqual(len(res), 1)
                self.assertEqual((res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                                 (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "unsafe_channel_argv"))

        with self.subTest(finding="F-01_over_quota_oob_round_receipt"):
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f01-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 2,
                })
                _build_task_bundle(repo, TASK)
                did, rid = "D-r9-f01", "run-r9-f01"
                qh = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, max_rounds=2, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                try:
                    tdir = repo / "dispatch" / TASK
                    for idx in range(qh.max_session_requests + 4):
                        _write_json(tdir / f"review-request-bad{idx:03d}.json", {"bad": idx})
                    self.assertEqual(len(qh.poll_once()), qh.max_session_requests)
                    self.assertEqual(qh.poll_once(), [])
                    req3 = tdir / "review-request-3.json"
                    _write_json(req3, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 3})
                    sha3 = hashlib.sha256(req3.read_bytes()).hexdigest()
                    out3 = qh.poll_once()
                    self.assertEqual(len(out3), 1)
                    self.assertEqual((out3[0]["ok"], out3[0]["status"], out3[0]["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                    rcpt3 = tdir / "review-result-3.json"
                    self.assertTrue(rcpt3.is_file(), "over-quota out-of-range numeric round must publish disk receipt")
                    doc3, _, _ = review_channel.read_bridge_receipt(rcpt3)
                    self.assertTrue(review_channel.bridge_receipt_matches(doc3, dispatch_id=did, run_id=rid, round_num=3, request_sha256=sha3))
                    # Direct process_request path for round 4 also publishes matching disk receipt.
                    req4 = tdir / "review-request-4.json"
                    _write_json(req4, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 4})
                    sha4 = hashlib.sha256(req4.read_bytes()).hexdigest()
                    out4 = qh.process_request(req4)
                    self.assertEqual((out4["ok"], out4["status"], out4["code"]), (False, "rejected", "E_FIELD_OUT_OF_RANGE"))
                    doc4, _, _ = review_channel.read_bridge_receipt(tdir / "review-result-4.json")
                    self.assertTrue(review_channel.bridge_receipt_matches(doc4, dispatch_id=did, run_id=rid, round_num=4, request_sha256=sha4))
                finally:
                    qh.close()

        with self.subTest(finding="F-02_inproc_hard_timeout_and_close"):
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f02-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                started_to, release_to = threading.Event(), threading.Event()
                clk = _FakeClock(datetime.fromisoformat(SEED_AT))

                def stuck_to_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    started_to.set()
                    release_to.wait(timeout=10.0)
                    return 0, "{}", ""

                ht = review_channel.HostReview(repo, task=TASK, dispatch_id="D-r9-to", run_id="run-r9-to", now=clk, poll_interval_s=0.02, runner=stuck_to_runner, auto_start=False)
                box_to: list[dict] = []
                try:
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-r9-to", "run_id": "run-r9-to", "round": 1})
                    t_to = threading.Thread(target=lambda: box_to.extend(ht.poll_once()), daemon=True)
                    t_to.start()
                    self.assertTrue(started_to.wait(timeout=3.0))
                    clk.advance(901)
                    t_to.join(timeout=3.0)
                    self.assertFalse(t_to.is_alive(), "in-process runner hard timeout must not wait for hung runner")
                    self.assertEqual(len(box_to), 1)
                    self.assertEqual((box_to[0]["ok"], box_to[0]["status"], box_to[0]["reason"]), (False, "timed_out", "timeout"))
                finally:
                    release_to.set()
                    ht.close()

                started_cl, release_cl = threading.Event(), threading.Event()

                def stuck_close_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    started_cl.set()
                    release_cl.wait(timeout=10.0)
                    return 0, "{}", ""

                (repo / "dispatch" / TASK / "review-request-1.json").unlink(missing_ok=True)
                (repo / "dispatch" / TASK / "review-result-1.json").unlink(missing_ok=True)
                hc = review_channel.HostReview(repo, task=TASK, dispatch_id="D-r9-cl", run_id="run-r9-cl", now=self.clock, poll_interval_s=0.02, runner=stuck_close_runner, auto_start=True)
                try:
                    with hc:
                        _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-r9-cl", "run_id": "run-r9-cl", "round": 1})
                        self.assertTrue(started_cl.wait(timeout=3.0))
                        t_cl = threading.Thread(target=hc.close, daemon=True)
                        t_cl.start()
                        t_cl.join(timeout=3.0)
                        self.assertFalse(t_cl.is_alive(), "close() must not hang waiting on a blocked in-process runner")
                finally:
                    release_cl.set()

        with self.subTest(finding="F-03_execute_keyword_signature"):
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                res = channel_adapter.ChannelAdapter().execute(
                    group={"channel": "fake", "provider": "offline", "model": "kw-m", "effort": "high", "project": str(repo), "timeout_s": 10},
                    request=channel_adapter.ExecRequest("kw-req", "hello", repo, read_only=True),
                )
                self.assertTrue(res.ok)
                self.assertEqual(res.terminal, "succeeded")

        with self.subTest(finding="F-04_inproc_unsafe_argv_reason"):
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                (repo / "evil.py").write_text("print('bad')\n", encoding="utf-8")
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{
                        "channel": "custom-cli", "provider": "offline-cli", "model": "f04-inproc",
                        "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True,
                        "argv": [sys.executable, "{project}/evil.py"],
                    }],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                did, rid = "D-r9-f04", "run-r9-f04"
                h = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=_in_process_review_runner, auto_start=False)
                try:
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                    res = h.poll_once()
                finally:
                    h.close()
                self.assertEqual(len(res), 1)
                self.assertEqual((res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                                 (False, "failed", "E_FIELD_OUT_OF_RANGE", "business_reject", "unsafe_channel_argv"))

        with self.subTest(finding="F-06_snapshot_resource_bounds"):
            import tarfile
            with TemporaryDirectory() as tmp:
                repo = Path(tmp).resolve()
                confirm_discipline(repo)
                _write_json(repo / ".codist" / "agents.json", {
                    "review": [{"channel": "fake", "provider": "offline", "model": "f06-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                    "max_self_review_rounds": 3,
                })
                _build_task_bundle(repo, TASK)
                buf = io.BytesIO()
                with tarfile.open(fileobj=buf, mode="w:") as tf:
                    for idx in range(5):
                        data = b"x" * 512
                        ti = tarfile.TarInfo(f"src/codist/f{idx}.py")
                        ti.size = len(data)
                        tf.addfile(ti, io.BytesIO(data))
                def fake_archive(*args, **kwargs):
                    return SimpleNamespace(stdout=io.BytesIO(buf.getvalue()), poll=lambda: 0, wait=lambda **kw: 0)
                # Exceeds byte cap -> OSError; exceeds file cap -> OSError; surfaces as snapshot_unavailable in HostReview.
                with (
                    patch.object(review_channel.subprocess, "Popen", side_effect=fake_archive),
                    patch.object(review_channel, "_BRIDGE_MAX_SNAP_BYTES", 1024),
                ):
                    with self.assertRaises(OSError):
                        review_channel._snapshot_code_dir(repo, pkg_dir=repo / "src" / "codist")
                with (
                    patch.object(review_channel.subprocess, "Popen", side_effect=fake_archive),
                    patch.object(review_channel, "_BRIDGE_MAX_SNAP_FILES", 2),
                ):
                    with self.assertRaises(OSError):
                        review_channel._snapshot_code_dir(repo, pkg_dir=repo / "src" / "codist")
                with patch.object(review_channel, "_PKG_DIR", repo / "src" / "codist"):
                    h = review_channel.HostReview(repo, task=TASK, dispatch_id="D-r9-f06", run_id="run-r9-f06", now=self.clock, auto_start=False)
                    try:
                        _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": "D-r9-f06", "run_id": "run-r9-f06", "round": 1})
                        with (
                            patch.object(review_channel.subprocess, "Popen", side_effect=fake_archive),
                            patch.object(review_channel, "_BRIDGE_MAX_SNAP_BYTES", 1024),
                            patch.object(h, "_code_commit", None),
                        ):
                            res = h.poll_once()
                    finally:
                        h.close()
                self.assertEqual(len(res), 1)
                self.assertEqual((res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                                 (False, "failed", "E_INTERNAL", "system_fault", "snapshot_unavailable"))
                self.assertEqual(h.launch_count, 0)

    def test_duplicate_redelivery_refused(self) -> None:
        """F-01: same-byte replacement (changed stat signature) on a handled round emits explicit rejected receipt, distinct from cache-eviction rediscovery."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="f01-dup-m", max_rounds=3)
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-47-f01", "run-47-f01"
        tdir = self.root / "dispatch" / TASK
        req1 = tdir / "review-request-1.json"
        host = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        self.addCleanup(host.close)
        payload = {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1}
        _write_json(req1, payload)
        raw_bytes = req1.read_bytes()
        req_sha = hashlib.sha256(raw_bytes).hexdigest()
        with patch.object(channel_adapter, "_default", adapter):
            first = host.poll_once()
        self.assertEqual(len(first), 1)
        self.assertTrue(first[0]["ok"], first[0])
        self.assertEqual(host.launch_count, 1)
        orig_rcpt = (tdir / "review-result-1.json").read_bytes()

        # Cache eviction of untouched original file remains a silent no-op (0 quota consumed, no rejection emitted).
        before_count = host._processed_count
        host._seen_files.clear()
        with patch.object(channel_adapter, "_default", adapter):
            self.assertEqual(host.poll_once(), [])
        self.assertEqual(host._processed_count, before_count)
        self.assertFalse((tdir / "review-result-1.rejected.json").exists())

        # Same-byte replacement (new file identity & mtime_ns, identical bytes/sha256) MUST emit explicit rejected receipt.
        tmp_rep = tdir / ".same-byte-replace.tmp"
        tmp_rep.write_bytes(raw_bytes)
        st0 = req1.stat()
        os.utime(tmp_rep, ns=(st0.st_atime_ns, st0.st_mtime_ns + 5_000_000_000))
        os.replace(tmp_rep, req1)
        self.assertEqual(hashlib.sha256(req1.read_bytes()).hexdigest(), req_sha)
        with patch.object(channel_adapter, "_default", adapter):
            dup = host.poll_once()
        self.assertEqual(len(dup), 1, "same-byte redelivery with changed stat signature must not be silently ignored")
        self.assertEqual(
            (dup[0]["ok"], dup[0]["status"], dup[0]["code"], dup[0]["error_kind"], dup[0]["round"], dup[0]["request_sha256"]),
            (False, "rejected", "E_FIELD_OUT_OF_RANGE", "business_reject", 1, req_sha),
        )
        self.assertEqual(host.launch_count, 1)
        rej_doc, err_code, err_reason = review_channel.read_bridge_receipt(tdir / "review-result-1.rejected.json")
        self.assertEqual((err_code, err_reason), ("", ""))
        self.assertTrue(review_channel.bridge_receipt_matches(rej_doc, dispatch_id=did, run_id=rid, round_num=1, request_sha256=req_sha))
        self.assertEqual((tdir / "review-result-1.json").read_bytes(), orig_rcpt)
        self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json", bridge=host))
        with patch.object(channel_adapter, "_default", adapter):
            self.assertEqual(host.poll_once(), [])

        # Even if _seen_files is evicted before a second same-byte replacement, the changed signature is still rejected.
        host._seen_files.clear()
        tmp_rep2 = tdir / ".same-byte-replace-2.tmp"
        tmp_rep2.write_bytes(raw_bytes)
        st1 = req1.stat()
        os.utime(tmp_rep2, ns=(st1.st_atime_ns, st1.st_mtime_ns + 5_000_000_000))
        os.replace(tmp_rep2, req1)
        with patch.object(channel_adapter, "_default", adapter):
            dup2 = host.poll_once()
        self.assertEqual(len(dup2), 1)
        self.assertEqual((dup2[0]["ok"], dup2[0]["status"], dup2[0]["code"], dup2[0]["request_sha256"]),
                         (False, "rejected", "E_FIELD_OUT_OF_RANGE", req_sha))
        self.assertEqual(host.launch_count, 1)

        # Pre-cold-rebuild same-byte replacement (before new HostReview is constructed) MUST still be rejected on first poll.
        host.close()
        with review_channel.HostReview._RUN_STATES_LOCK:
            review_channel.HostReview._RUN_STATES.clear()
        tmp_rep3 = tdir / ".same-byte-replace-3.tmp"
        tmp_rep3.write_bytes(raw_bytes)
        st2 = req1.stat()
        os.utime(tmp_rep3, ns=(st2.st_atime_ns, st2.st_mtime_ns + 5_000_000_000))
        os.replace(tmp_rep3, req1)
        (tdir / "review-result-1.rejected.json").unlink(missing_ok=True)
        h_cold = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        try:
            with patch.object(channel_adapter, "_default", adapter):
                dup3 = h_cold.poll_once()
            self.assertEqual(len(dup3), 1, "same-byte replacement occurring before cold rebuild must not be marked seen")
            self.assertEqual((dup3[0]["ok"], dup3[0]["status"], dup3[0]["code"], dup3[0]["reason"], dup3[0]["request_sha256"]),
                             (False, "rejected", "E_FIELD_OUT_OF_RANGE", "cold_recovery_resubmit", req_sha))
            self.assertIn("propose", dup3[0]["message"].lower())
            self.assertEqual(h_cold.launch_count, 0)
        finally:
            h_cold.close()

    def test_missing_rubric_not_completed(self) -> None:
        """F-02: injected runner reports missing rubric or failing review_schema validation must NOT receive completed."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="f02-rubric-m", max_rounds=3)
        cfg_sha = agents_config.resolve(self.root, include_legacy=False).config_digest
        tdir = self.root / "dispatch" / TASK

        # Positive control: intact report bound to real code-bundle.json and configured review group succeeds.
        pos_did, pos_rid = "D-47-f02-pos", "run-47-f02-pos"
        pos_doc = _valid_stub_report(self.root, TASK, pos_did, 1)

        def good_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            rep = cwd / "reviews" / f"{pos_did}.json"
            rep.parent.mkdir(parents=True, exist_ok=True)
            tmp_src = rep.parent / f".stage-{pos_did}.tmp"
            tmp_src.write_text(json.dumps(pos_doc, ensure_ascii=False), encoding="utf-8")
            review_channel.rename_no_clobber(tmp_src, rep)
            return 0, "{}", ""

        pos_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=pos_did, run_id=pos_rid, now=self.clock, runner=good_runner, auto_start=False)
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": pos_did, "run_id": pos_rid, "round": 1})
            pos_res = pos_host.poll_once()
        finally:
            pos_host.close()
        self.assertEqual(len(pos_res), 1)
        self.assertEqual((pos_res[0]["ok"], pos_res[0]["status"]), (True, "completed"), f"positive control must complete: {pos_res[0]}")
        self.assertEqual(review_report.check_document(self.root, pos_doc, location=f"reviews/{pos_did}.json", dispatch=pos_did), [])

        def _base_without_rubric(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d.pop("rubric")
            return d

        def _with_rogue_model(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["rubric"]["run_channel"]["probe"]["actual_group"]["model"] = "rogue-unconfigured-model"
            return d

        def _with_wrong_art(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["input"]["artifact"]["sha256"] = "0" * 64
            return d

        def _with_wrong_round(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["rubric"]["lenses"]["round"] = 2
            return d

        def _without_lens_answer(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["input"].pop("lens_answer")
            return d

        def _without_lenses_answer_body(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["rubric"]["lenses"].pop("answer")
            return d

        def _with_channel_mismatch(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["reviewer"]["channel"]["model"] = "other-model"
            return d

        def _without_run_report(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["input"].pop("run_report")
            return d

        def _without_round_code_bundle(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/code-bundle.json").unlink()
            return d

        def _without_source_snapshot(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            sha = d["input"]["materials"]["file:example.py"]
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/sources/{sha}").unlink()
            return d

        def _with_tampered_source_snapshot(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            sha = d["input"]["materials"]["file:example.py"]
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/sources/{sha}").write_bytes(b"tampered = True\n")
            return d

        def _without_materials_file_entry(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            d["input"]["materials"].pop("file:example.py")
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/candidate.json").write_bytes(json.dumps(d, ensure_ascii=False).encode("utf-8"))
            return d

        def _without_candidate_json(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/candidate.json").unlink()
            return d

        def _with_unknown_finding_code(did: str) -> dict:
            d = _valid_stub_report(self.root, TASK, did, 1)
            bad_f = {
                "id": "F-99", "lens": "break", "severity": "P3", "status": "open",
                "code": "UNKNOWN_BOGUS_CODE", "path": "example.py", "line": 1,
                "message": "bogus", "evidence": "example.py:1 bogus finding code",
            }
            d["findings"] = [bad_f]
            d["rubric"]["lenses"]["answer"]["findings"] = [bad_f]
            ans_rel = d["input"]["lens_answer"]["path"]
            ans_raw = json.dumps(d["rubric"]["lenses"]["answer"], ensure_ascii=False, sort_keys=True).encode("utf-8")
            (self.root / ans_rel).write_bytes(ans_raw)
            d["input"]["lens_answer"] = {"path": ans_rel, "sha256": hashlib.sha256(ans_raw).hexdigest(), "bytes_len": len(ans_raw)}
            (self.root / f"dispatch/{TASK}/review-runs/{did}/1/candidate.json").write_bytes(json.dumps(d, ensure_ascii=False).encode("utf-8"))
            return d

        cases = [
            ("two_field_stub", lambda _d: {"schema": review_schema.SCHEMA, "type": "code"}),
            ("missing_top_rubric", _base_without_rubric),
            ("empty_rubric_no_probe", lambda d: {**_base_without_rubric(d), "rubric": {}}),
            ("schema_invalid_with_probe", lambda _d: {
                "schema": review_schema.SCHEMA, "type": "code",
                "rubric": {"run_channel": {"probe": {"actual_group": {"kind": "fake", "provider": "offline", "model": "f02-rubric-m"}, "config_sha256": cfg_sha}}},
            }),
            ("unhashable_schema_list", lambda _d: {"schema": [review_schema.SCHEMA], "type": "code"}),
            ("unhashable_schema_dict", lambda _d: {"schema": {"v": 2}, "type": "code"}),
            ("wrong_artifact_sha256", _with_wrong_art),
            ("wrong_round_in_lenses", _with_wrong_round),
            ("unconfigured_model_in_rubric", _with_rogue_model),
            ("missing_lens_answer", _without_lens_answer),
            ("missing_lenses_answer_body", _without_lenses_answer_body),
            ("reviewer_channel_mismatch", _with_channel_mismatch),
            ("missing_run_report", _without_run_report),
            ("missing_round_code_bundle", _without_round_code_bundle),
            ("missing_source_snapshot", _without_source_snapshot),
            ("tampered_source_snapshot", _with_tampered_source_snapshot),
            ("missing_materials_file_entry", _without_materials_file_entry),
            ("missing_candidate_json", _without_candidate_json),
            ("unknown_finding_code", _with_unknown_finding_code),
        ]
        for idx, (label, doc_fn) in enumerate(cases, start=1):
            with self.subTest(case=label):
                did, rid = f"D-47-f02-{idx}", f"run-47-f02-{idx}"
                doc = doc_fn(did)
                for old in tdir.glob("review-*.json"):
                    old.unlink(missing_ok=True)
                (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

                def bad_runner(argv: list[str], cwd: Path, _doc: dict = doc, _did: str = did) -> tuple[int, str, str]:
                    rep = cwd / "reviews" / f"{_did}.json"
                    rep.parent.mkdir(parents=True, exist_ok=True)
                    tmp_src = rep.parent / f".stage-{_did}.tmp"
                    tmp_src.write_text(json.dumps(_doc, ensure_ascii=False), encoding="utf-8")
                    review_channel.rename_no_clobber(tmp_src, rep)
                    return 0, "{}", ""

                host = review_channel.HostReview(
                    self.root, task=TASK, dispatch_id=did, run_id=rid,
                    now=self.clock, runner=bad_runner, auto_start=False,
                )
                try:
                    _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                    res = host.poll_once()
                finally:
                    host.close()
                self.assertEqual(len(res), 1)
                self.assertFalse(res[0]["ok"], f"{label} must not succeed: {res[0]}")
                self.assertNotEqual(res[0]["status"], "completed", f"{label} must not be completed")
                self.assertEqual((res[0]["status"], res[0]["reason"]), ("failed", "malformed_report"))
                self.assertIsNone(res[0]["report"])
                self.assertIsNone(res[0]["report_sha256"])
                disk_doc, err_code, err_reason = review_channel.read_bridge_receipt(tdir / "review-result-1.json")
                self.assertEqual((err_code, err_reason), ("", ""))
                self.assertEqual(disk_doc, res[0])
                self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, did, rid, f"reviews/{did}.json", bridge=host))

        # Round >= 2 without prior binding must be rejected (matches review_report.verify_run_evidence).
        with self.subTest(case="round2_missing_prior"):
            r2_did, r2_rid = "D-47-f02-r2np", "run-47-f02-r2np"
            for old in tdir.glob("review-*.json"):
                old.unlink(missing_ok=True)
            (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

            def r2_bad_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                r2_doc = _valid_stub_report(cwd, TASK, r2_did, 2)
                r2_doc["mode"] = "baseline"
                r2_doc["input"].pop("prior")
                r2_doc["rubric"]["lenses"].pop("prior_report_sha256")
                r2_doc["rubric"]["lenses"].pop("delta_diff_sha256")
                rep = cwd / "reviews" / f"{r2_did}-r2.json"
                rep.parent.mkdir(parents=True, exist_ok=True)
                tmp_src = rep.parent / f".stage-{r2_did}-r2.tmp"
                tmp_src.write_text(json.dumps(r2_doc, ensure_ascii=False), encoding="utf-8")
                review_channel.rename_no_clobber(tmp_src, rep)
                return 0, "{}", ""

            r2_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=r2_did, run_id=r2_rid, now=self.clock, runner=r2_bad_runner, auto_start=False)
            try:
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": r2_did, "run_id": r2_rid, "round": 2})
                r2_res = r2_host.poll_once()
            finally:
                r2_host.close()
            self.assertEqual(len(r2_res), 1)
            self.assertEqual((r2_res[0]["ok"], r2_res[0]["status"], r2_res[0]["reason"]), (False, "failed", "malformed_report"))
            self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, r2_did, r2_rid, f"reviews/{r2_did}-r2.json", bridge=r2_host))

        # Round >= 2 whose prior candidate.json is missing on disk must be rejected by verify_run_evidence.
        with self.subTest(case="round2_missing_prior_candidate"):
            r2mp_did, r2mp_rid = "D-47-f02-r2mpc", "run-47-f02-r2mpc"
            for old in tdir.glob("review-*.json"):
                old.unlink(missing_ok=True)
            (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

            def r2mp_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                rd_num = int(argv[argv.index("--self-review-round") + 1])
                doc_rd = _valid_stub_report(cwd, TASK, r2mp_did, rd_num)
                if rd_num == 2:
                    (cwd / f"dispatch/{TASK}/review-runs/{r2mp_did}/1/candidate.json").unlink()
                rep = cwd / argv[argv.index("--report") + 1]
                rep.parent.mkdir(parents=True, exist_ok=True)
                tmp_src = rep.parent / f".stage-{r2mp_did}-r{rd_num}.tmp"
                tmp_src.write_text(json.dumps(doc_rd, ensure_ascii=False), encoding="utf-8")
                review_channel.rename_no_clobber(tmp_src, rep)
                return 0, "{}", ""

            r2mp_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=r2mp_did, run_id=r2mp_rid, now=self.clock, runner=r2mp_runner, auto_start=False)
            try:
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": r2mp_did, "run_id": r2mp_rid, "round": 1})
                r1_ok = r2mp_host.poll_once()
                self.assertEqual((r1_ok[0]["ok"], r1_ok[0]["status"]), (True, "completed"), r1_ok[0])
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": r2mp_did, "run_id": r2mp_rid, "round": 2})
                r2mp_res = r2mp_host.poll_once()
            finally:
                r2mp_host.close()
            self.assertEqual(len(r2mp_res), 1)
            self.assertEqual((r2mp_res[0]["ok"], r2mp_res[0]["status"], r2mp_res[0]["reason"]), (False, "failed", "malformed_report"))
            self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, r2mp_did, r2mp_rid, f"reviews/{r2mp_did}-r2.json", bridge=r2mp_host))

        # Round >= 2 whose prior report_sha256 differs from host-confirmed prior_sha (even when internally consistent) must be rejected.
        with self.subTest(case="round2_prior_sha_mismatch"):
            r2mm_did, r2mm_rid = "D-47-f02-r2mm", "run-47-f02-r2mm"
            r2mm_docs: dict[int, dict] = {}
            for old in tdir.glob("review-*.json"):
                old.unlink(missing_ok=True)
            (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

            def r2mm_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                rd_num = int(argv[argv.index("--self-review-round") + 1])
                if rd_num == 2:
                    r1_cand = cwd / f"dispatch/{TASK}/review-runs/{r2mm_did}/1/candidate.json"
                    r1_pub = cwd / f"reviews/{r2mm_did}.json"
                    alt_r1 = json.loads(r1_cand.read_text(encoding="utf-8"))
                    alt_r1["brief"] = "rogue substituted round 1"
                    alt_r1_raw = json.dumps(alt_r1, ensure_ascii=False).encode("utf-8")
                    r1_cand.write_bytes(alt_r1_raw)
                    r1_pub.write_bytes(alt_r1_raw)
                doc_rd = _valid_stub_report(cwd, TASK, r2mm_did, rd_num)
                r2mm_docs[rd_num] = doc_rd
                rep = cwd / argv[argv.index("--report") + 1]
                rep.parent.mkdir(parents=True, exist_ok=True)
                tmp_src = rep.parent / f".stage-{r2mm_did}-r{rd_num}.tmp"
                tmp_src.write_text(json.dumps(doc_rd, ensure_ascii=False), encoding="utf-8")
                review_channel.rename_no_clobber(tmp_src, rep)
                return 0, "{}", ""

            r2mm_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=r2mm_did, run_id=r2mm_rid, now=self.clock, runner=r2mm_runner, auto_start=False)
            try:
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": r2mm_did, "run_id": r2mm_rid, "round": 1})
                r1_ok = r2mm_host.poll_once()
                self.assertEqual((r1_ok[0]["ok"], r1_ok[0]["status"]), (True, "completed"), r1_ok[0])
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": r2mm_did, "run_id": r2mm_rid, "round": 2})
                r2mm_res = r2mm_host.poll_once()
            finally:
                r2mm_host.close()
            self.assertEqual(review_report.check_document(self.root, r2mm_docs[2], location=f"reviews/{r2mm_did}-r2.json", dispatch=r2mm_did), [])
            self.assertEqual(len(r2mm_res), 1)
            self.assertEqual((r2mm_res[0]["ok"], r2mm_res[0]["status"], r2mm_res[0]["reason"]), (False, "failed", "malformed_report"))
            self.assertFalse(review_channel.bridge_report_allowed(self.root, TASK, r2mm_did, r2mm_rid, f"reviews/{r2mm_did}-r2.json", bridge=r2mm_host))

        # Positive 2-round delta chain: intact prior candidate.json + round evidence passes both bridge and review_report.check_document.
        with self.subTest(case="round2_valid_delta_chain"):
            r2ok_did, r2ok_rid = "D-47-f02-r2ok", "run-47-f02-r2ok"
            r2ok_docs: dict[int, dict] = {}
            for old in tdir.glob("review-*.json"):
                old.unlink(missing_ok=True)
            (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

            def r2ok_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                rd_num = int(argv[argv.index("--self-review-round") + 1])
                doc_rd = _valid_stub_report(cwd, TASK, r2ok_did, rd_num)
                r2ok_docs[rd_num] = doc_rd
                rep = cwd / argv[argv.index("--report") + 1]
                rep.parent.mkdir(parents=True, exist_ok=True)
                tmp_src = rep.parent / f".stage-{r2ok_did}-r{rd_num}.tmp"
                tmp_src.write_text(json.dumps(doc_rd, ensure_ascii=False), encoding="utf-8")
                review_channel.rename_no_clobber(tmp_src, rep)
                return 0, "{}", ""

            r2ok_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=r2ok_did, run_id=r2ok_rid, now=self.clock, runner=r2ok_runner, auto_start=False)
            try:
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": r2ok_did, "run_id": r2ok_rid, "round": 1})
                r1_res = r2ok_host.poll_once()
                self.assertEqual((r1_res[0]["ok"], r1_res[0]["status"]), (True, "completed"), r1_res[0])
                _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": r2ok_did, "run_id": r2ok_rid, "round": 2})
                r2_res = r2ok_host.poll_once()
            finally:
                r2ok_host.close()
            self.assertEqual(len(r2_res), 1)
            self.assertEqual((r2_res[0]["ok"], r2_res[0]["status"]), (True, "completed"), r2_res[0])
            self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, r2ok_did, r2ok_rid, f"reviews/{r2ok_did}-r2.json", bridge=r2ok_host))
            self.assertEqual(review_report.check_document(self.root, r2ok_docs[2], location=f"reviews/{r2ok_did}-r2.json", dispatch=r2ok_did), [])

        # Positive >1 MiB code-bundle.json: streaming hash accepts large valid bundles without 1 MiB cap.
        with self.subTest(case="over_1mib_code_bundle"):
            bundle_path = self.root / code_bundle.task_path(TASK)
            orig_bundle = bundle_path.read_bytes()
            try:
                large_obj = json.loads(orig_bundle.decode("utf-8"))
                large_obj["code_facts"]["pad"] = "x" * (1024 * 1024 + 4096)
                bundle_path.write_bytes(json.dumps(large_obj, sort_keys=True).encode("utf-8"))
                self.assertGreater(bundle_path.stat().st_size, 1024 * 1024)
                big_did, big_rid = "D-47-f02-big", "run-47-f02-big"
                big_doc = _valid_stub_report(self.root, TASK, big_did, 1)
                for old in tdir.glob("review-*.json"):
                    old.unlink(missing_ok=True)
                (tdir / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)

                def big_runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
                    rep = cwd / "reviews" / f"{big_did}.json"
                    rep.parent.mkdir(parents=True, exist_ok=True)
                    tmp_src = rep.parent / f".stage-{big_did}.tmp"
                    tmp_src.write_text(json.dumps(big_doc, ensure_ascii=False), encoding="utf-8")
                    review_channel.rename_no_clobber(tmp_src, rep)
                    return 0, "{}", ""

                big_host = review_channel.HostReview(self.root, task=TASK, dispatch_id=big_did, run_id=big_rid, now=self.clock, runner=big_runner, auto_start=False)
                try:
                    _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": big_did, "run_id": big_rid, "round": 1})
                    big_res = big_host.poll_once()
                finally:
                    big_host.close()
                self.assertEqual(len(big_res), 1)
                self.assertEqual((big_res[0]["ok"], big_res[0]["status"]), (True, "completed"), big_res[0])
                self.assertTrue(review_channel.bridge_report_allowed(self.root, TASK, big_did, big_rid, f"reviews/{big_did}.json", bridge=big_host))
                self.assertEqual(review_report.check_document(self.root, big_doc, location=f"reviews/{big_did}.json", dispatch=big_did), [])
            finally:
                bundle_path.write_bytes(orig_bundle)

    def test_timeout_cancels_runner(self) -> None:
        """F-03: hard timeout and close() signal cancellation to in-process runner and confirm runner thread exit before returning terminal."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="f03-cancel-m", max_rounds=3)
        tdir = self.root / "dispatch" / TASK

        # Part 1: Hard timeout cancels and joins cooperative in-process runner before poll_once returns.
        started_to, cancelled_to, fallback_to = threading.Event(), threading.Event(), threading.Event()
        runner_th_to: list[threading.Thread] = []
        clk = _FakeClock(datetime.fromisoformat(SEED_AT))

        def coop_timeout_runner(argv: list[str], cwd: Path, *, cancel: threading.Event | None = None) -> tuple[int, str, str]:
            runner_th_to.append(threading.current_thread())
            started_to.set()
            if cancel is not None:
                if cancel.wait(timeout=5.0):
                    cancelled_to.set()
            else:
                fallback_to.wait(timeout=1.5)
            return 1, "", "cancelled"

        ht = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-47-f03-to", run_id="run-47-f03-to",
            now=clk, poll_interval_s=0.02, runner=coop_timeout_runner, auto_start=False,
        )
        box_to: list[dict] = []
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-47-f03-to", "run_id": "run-47-f03-to", "round": 1})
            t_to = threading.Thread(target=lambda: box_to.extend(ht.poll_once()), daemon=True)
            t_to.start()
            self.assertTrue(started_to.wait(timeout=3.0))
            clk.advance(901)
            t_to.join(timeout=5.0)
            self.assertFalse(t_to.is_alive())
            self.assertEqual(len(box_to), 1)
            self.assertEqual((box_to[0]["ok"], box_to[0]["status"], box_to[0]["reason"]), (False, "timed_out", "timeout"))
            self.assertTrue(box_to[0]["runner_exited"])
            self.assertTrue(cancelled_to.is_set(), "in-process runner must receive cancel signal on hard timeout")
            self.assertEqual(len(runner_th_to), 1)
            self.assertFalse(runner_th_to[0].is_alive(), "in-process runner thread must have exited before timeout returns")
        finally:
            fallback_to.set()
            ht.close()

        # Part 2: close() cancels and joins cooperative in-process runner before returning.
        for old in tdir.glob("review-*.json"):
            old.unlink(missing_ok=True)
        started_cl, cancelled_cl, fallback_cl = threading.Event(), threading.Event(), threading.Event()
        runner_th_cl: list[threading.Thread] = []

        def coop_close_runner(argv: list[str], cwd: Path, *, cancel: threading.Event | None = None) -> tuple[int, str, str]:
            runner_th_cl.append(threading.current_thread())
            started_cl.set()
            if cancel is not None:
                if cancel.wait(timeout=5.0):
                    cancelled_cl.set()
            else:
                fallback_cl.wait(timeout=1.5)
            return 1, "", "cancelled"

        hc = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-47-f03-cl", run_id="run-47-f03-cl",
            now=self.clock, poll_interval_s=0.02, runner=coop_close_runner, auto_start=True,
        )
        try:
            with hc:
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-47-f03-cl", "run_id": "run-47-f03-cl", "round": 1})
                self.assertTrue(started_cl.wait(timeout=3.0))
            self.assertTrue(cancelled_cl.is_set(), "in-process runner must receive cancel signal on close()")
            self.assertEqual(len(runner_th_cl), 1)
            self.assertFalse(runner_th_cl[0].is_alive(), "in-process runner thread must have exited before close() returns")
            rcpt_cl, err_code, err_reason = review_channel.read_bridge_receipt(tdir / "review-result-1.json")
            self.assertEqual((err_code, err_reason), ("", ""))
            self.assertEqual((rcpt_cl["ok"], rcpt_cl["status"], rcpt_cl["reason"], rcpt_cl["runner_exited"]), (False, "aborted", "aborted", True))
        finally:
            fallback_cl.set()

        # Part 3: Non-responsive runner declaring cancel does NOT hang host indefinitely, reports runner_exited=False, and is fenced from publishing after timeout.
        for old in tdir.glob("review-*.json"):
            old.unlink(missing_ok=True)
        started_nr, release_nr, fenced_err = threading.Event(), threading.Event(), []
        clk_nr = _FakeClock(datetime.fromisoformat(SEED_AT))

        def nonresponsive_cancel_runner(argv: list[str], cwd: Path, *, cancel: threading.Event | None = None) -> tuple[int, str, str]:
            started_nr.set()
            release_nr.wait(timeout=10.0)
            tmp_f = cwd / "reviews" / ".late-fenced.tmp"
            tmp_f.parent.mkdir(parents=True, exist_ok=True)
            tmp_f.write_text("{}", encoding="utf-8")
            try:
                review_channel.rename_no_clobber(tmp_f, cwd / "reviews" / "D-47-f03-nr.json")
            except OSError as exc:
                fenced_err.append(str(exc))
            finally:
                tmp_f.unlink(missing_ok=True)
            return 0, "{}", ""

        hnr = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-47-f03-nr", run_id="run-47-f03-nr",
            now=clk_nr, poll_interval_s=0.02, runner=nonresponsive_cancel_runner, auto_start=False,
        )
        box_nr: list[dict] = []
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-47-f03-nr", "run_id": "run-47-f03-nr", "round": 1})
            t_nr = threading.Thread(target=lambda: box_nr.extend(hnr.poll_once()), daemon=True)
            t_nr.start()
            self.assertTrue(started_nr.wait(timeout=3.0))
            clk_nr.advance(901)
            t_nr.join(timeout=3.0)
            self.assertFalse(t_nr.is_alive(), "unresponsive cancel-declaring runner must not hang host indefinitely")
            self.assertEqual(len(box_nr), 1)
            self.assertEqual((box_nr[0]["ok"], box_nr[0]["status"], box_nr[0]["reason"], box_nr[0]["runner_exited"]),
                             (False, "timed_out", "timeout", False))
        finally:
            release_nr.set()
            hnr.close()
        end_wait = time.monotonic() + 3.0
        while not fenced_err and time.monotonic() < end_wait:
            time.sleep(0.02)
        self.assertTrue(fenced_err and "cancelled" in fenced_err[0].lower(), f"late publish after cancel must be fenced: {fenced_err}")
        self.assertFalse((self.root / "reviews" / "D-47-f03-nr.json").exists())

        # Part 4: Method-style runner.cancel() (a) cooperatively exits cleanly and (b) when hung, runs off-thread and is deduplicated.
        for old in tdir.glob("review-*.json"):
            old.unlink(missing_ok=True)
        started_mc, cancelled_mc = threading.Event(), threading.Event()
        runner_th_mc: list[threading.Thread] = []
        clk_mc = _FakeClock(datetime.fromisoformat(SEED_AT))

        class _CoopMethodCancelRunner:
            def __call__(self, argv: list[str], cwd: Path) -> tuple[int, str, str]:
                runner_th_mc.append(threading.current_thread())
                started_mc.set()
                cancelled_mc.wait(timeout=5.0)
                return 1, "", "cancelled"

            def cancel(self) -> None:
                cancelled_mc.set()

        hmc = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-47-f03-mc", run_id="run-47-f03-mc",
            now=clk_mc, poll_interval_s=0.02, runner=_CoopMethodCancelRunner(), auto_start=False,
        )
        box_mc: list[dict] = []
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-47-f03-mc", "run_id": "run-47-f03-mc", "round": 1})
            t_mc = threading.Thread(target=lambda: box_mc.extend(hmc.poll_once()), daemon=True)
            t_mc.start()
            self.assertTrue(started_mc.wait(timeout=3.0))
            clk_mc.advance(901)
            t_mc.join(timeout=5.0)
            self.assertFalse(t_mc.is_alive())
            self.assertEqual((box_mc[0]["ok"], box_mc[0]["status"], box_mc[0]["reason"], box_mc[0]["runner_exited"]),
                             (False, "timed_out", "timeout", True))
            self.assertTrue(cancelled_mc.is_set())
            self.assertFalse(runner_th_mc[0].is_alive())
        finally:
            cancelled_mc.set()
            hmc.close()

        for old in tdir.glob("review-*.json"):
            old.unlink(missing_ok=True)
        started_m, cancel_entered, release_m = threading.Event(), threading.Event(), threading.Event()
        cancel_calls: list[int] = []
        clk_m = _FakeClock(datetime.fromisoformat(SEED_AT))

        class _HungCancelRunner:
            def __call__(self, argv: list[str], cwd: Path) -> tuple[int, str, str]:
                started_m.set()
                release_m.wait(timeout=10.0)
                return 1, "", "cancelled"

            def cancel(self) -> None:
                cancel_calls.append(1)
                cancel_entered.set()
                release_m.wait(timeout=10.0)

        hm = review_channel.HostReview(
            self.root, task=TASK, dispatch_id="D-47-f03-meth", run_id="run-47-f03-meth",
            now=clk_m, poll_interval_s=0.02, runner=_HungCancelRunner(), auto_start=False,
        )
        box_m: list[dict] = []
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": "D-47-f03-meth", "run_id": "run-47-f03-meth", "round": 1})
            t_m = threading.Thread(target=lambda: box_m.extend(hm.poll_once()), daemon=True)
            t_m.start()
            self.assertTrue(started_m.wait(timeout=3.0))
            clk_m.advance(901)
            self.assertTrue(cancel_entered.wait(timeout=3.0), "method-style runner.cancel() must be invoked on timeout")
            hm.close()
            t_m.join(timeout=3.0)
            self.assertFalse(t_m.is_alive(), "hung method-style runner.cancel() must not block timeout terminal receipt")
            self.assertEqual(len(box_m), 1)
            self.assertEqual((box_m[0]["ok"], box_m[0]["status"], box_m[0]["reason"]), (False, "timed_out", "timeout"))
            self.assertEqual(len(cancel_calls), 1, f"runner.cancel() must be deduplicated across timeout and close(): {cancel_calls}")
        finally:
            release_m.set()
            hm.close()

    def test_archive_limit_with_run_side_effect_forwarder(self) -> None:
        tdir = self._seed_fake_repo()
        marker = self.root / "archive-finished"
        real_run, real_popen = subprocess.run, subprocess.Popen

        def archive_producer(cmd, *args, **kwargs):
            if cmd[:2] == ["git", "archive"]:
                cmd = [sys.executable, "-c", "import pathlib, sys; sys.stdout.buffer.write(b'x' * (2 ** 21)); sys.stdout.buffer.flush(); pathlib.Path(sys.argv[1]).touch()", str(marker)]
            return real_popen(cmd, *args, **kwargs)

        with (
            patch.object(review_channel, "_PKG_DIR", self.root / "src" / "codist"),
            patch.object(subprocess, "run", side_effect=real_run),
            patch.object(subprocess, "Popen", side_effect=archive_producer),
            patch.object(review_channel, "_BRIDGE_MAX_SNAP_BYTES", 4096),
        ):
            host = review_channel.HostReview(self.root, task=TASK, dispatch_id=DISPATCH_ID, run_id=RUN_ID, now=self.clock, auto_start=False, code_commit="a" * 40)
            try:
                _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": DISPATCH_ID, "run_id": RUN_ID, "round": 1})
                receipts = host.poll_once()
            finally:
                host.close()
        self.assertEqual(len(receipts), 1)
        self.assertEqual((receipts[0]["status"], receipts[0]["error_kind"], receipts[0]["reason"]), ("failed", "system_fault", "snapshot_unavailable"))
        self.assertIn("snapshot exceeds 4096 bytes", receipts[0]["message"])
        self.assertFalse(marker.exists(), "overflow must terminate the producer before it finishes, including under a forwarding run mock")

    def test_final_evidence_verification_shares_read_budget(self) -> None:
        tdir = self._seed_fake_repo()
        did, rid = "D-47-evidence-budget", "run-47-evidence-budget"
        manifest, _ = _build_task_bundle(self.root, content=b"#" + b"x" * 8192 + b"\n")
        doc = _valid_stub_report(self.root, TASK, did, 1)
        answer = self.root / doc["input"]["lens_answer"]["path"]
        source = answer.parent / "sources" / doc["input"]["materials"]["file:example.py"]
        candidate = answer.with_name("candidate.json")
        sizes = [manifest.stat().st_size, answer.stat().st_size, answer.with_name("code-bundle.json").stat().st_size, source.stat().st_size]
        limit = sum(sizes) - 1
        self.assertGreaterEqual(limit, max(*sizes, candidate.stat().st_size))

        def runner(argv: list[str], cwd: Path) -> tuple[int, str, str]:
            report = cwd / "reviews" / f"{did}.json"
            report.parent.mkdir(parents=True, exist_ok=True)
            staged = report.with_suffix(".tmp")
            staged.write_bytes(candidate.read_bytes())
            review_channel.rename_no_clobber(staged, report)
            return 0, "{}", ""

        host = review_channel.HostReview(self.root, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, runner=runner, auto_start=False)
        try:
            _write_json(tdir / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
            with patch.object(review_channel, "_BRIDGE_MAX_EVIDENCE_BYTES", limit, create=True):
                receipts = host.poll_once()
        finally:
            host.close()
        self.assertEqual(len(receipts), 1)
        self.assertEqual((receipts[0]["status"], receipts[0]["error_kind"], receipts[0]["reason"]), ("failed", "system_fault", "malformed_report"), "valid individual evidence files must still be rejected if their cumulative size exceeds the budget")
        self.assertIsNone(receipts[0]["report"])

    def test_archive_limit_aborts_producer(self) -> None:
        """F-04 (R21): snapshot byte cap counts streamed bytes and terminates git archive producer immediately upon overflow."""
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            repo = base / "repo"
            repo.mkdir()
            confirm_discipline(repo)
            _write_json(repo / ".codist" / "agents.json", {
                "review": [{"channel": "fake", "provider": "offline", "model": "f04-stream-m", "effort": "high", "priority": 1, "timeout_s": 10, "read_only": True}],
                "max_self_review_rounds": 3,
            })
            _build_task_bundle(repo, TASK)
            (repo / "src" / "codist").mkdir(parents=True, exist_ok=True)

            progress = base / "producer-progress.txt"
            producer = base / "stream_producer.py"
            producer.write_text(
                "import os, sys, time\n"
                "prog = sys.argv[1]\n"
                "pid = os.getpid()\n"
                "chunk = b'A' * 16384\n"
                "for i in range(1, 65):\n"
                "    with open(prog, 'w', encoding='utf-8') as fh:\n"
                "        fh.write(f'{pid}\\n{i}\\n')\n"
                "    sys.stdout.buffer.write(chunk)\n"
                "    sys.stdout.buffer.flush()\n"
                "    time.sleep(0.01)\n",
                encoding="utf-8",
            )

            orig_popen = subprocess.Popen
            observed: dict[str, object] = {}

            def spy_popen(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and list(cmd[:2]) == ["git", "archive"]:
                    observed["stdout"] = kwargs.get("stdout")
                    cmd = [sys.executable, str(producer), str(progress)]
                return orig_popen(cmd, *args, **kwargs)

            did, rid = "D-47-f04", "run-47-f04"
            with patch.object(review_channel, "_PKG_DIR", repo / "src" / "codist"):
                host = review_channel.HostReview(repo, task=TASK, dispatch_id=did, run_id=rid, now=self.clock, auto_start=False)
                try:
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
                    with (
                        patch.object(subprocess, "Popen", side_effect=spy_popen),
                        patch.object(review_channel, "_BRIDGE_MAX_SNAP_BYTES", 32768),
                        patch.object(host, "_code_commit", None),
                    ):
                        res = host.poll_once()
                finally:
                    host.close()

            self.assertEqual(len(res), 1)
            self.assertEqual(
                (res[0]["ok"], res[0]["status"], res[0]["code"], res[0]["error_kind"], res[0]["reason"]),
                (False, "failed", "E_INTERNAL", "system_fault", "snapshot_unavailable"),
            )
            self.assertEqual(host.launch_count, 0)
            disk_doc, err_code, err_reason = review_channel.read_bridge_receipt(repo / "dispatch" / TASK / "review-result-1.json")
            self.assertEqual((err_code, err_reason), ("", ""))
            self.assertEqual(disk_doc, res[0])
            self.assertEqual(observed.get("stdout"), subprocess.PIPE, "git archive must stream via PIPE rather than writing unboundedly to a temp file")
            lines = progress.read_text(encoding="utf-8").splitlines()
            prod_pid, chunks_written = int(lines[0]), int(lines[1])
            self.assertLess(chunks_written, 24, f"producer should be terminated mid-stream on 32 KiB cap, wrote {chunks_written}/64 chunks")
            _wait_dead([prod_pid])

            # Normal EOF path (via public HostReview.poll_once): producer closes stdout and exits slightly later with rc=0 -> snapshot succeeds & launches.
            import tarfile as _tarfile
            good_tar = base / "good.tar"
            with _tarfile.open(good_tar, mode="w:") as tf:
                for arc, body in (("src/codist/review.py", b"# ok\n"), ("scripts/dispatch_session.py", b"# dsh\n")):
                    ti = _tarfile.TarInfo(arc)
                    ti.size = len(body)
                    tf.addfile(ti, io.BytesIO(body))
            slow_exit_prod = base / "slow_exit_producer.py"
            slow_exit_prod.write_text(
                "import pathlib, sys, time\n"
                "sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes())\n"
                "sys.stdout.buffer.flush()\n"
                "sys.stdout.buffer.close()\n"
                "time.sleep(0.08)\n",
                encoding="utf-8",
            )

            def spy_normal_eof(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and list(cmd[:2]) == ["git", "archive"]:
                    cmd = [sys.executable, str(slow_exit_prod), str(good_tar)]
                return orig_popen(cmd, *args, **kwargs)

            for old in (repo / "dispatch" / TASK).glob("review-*.json"):
                old.unlink(missing_ok=True)
            (repo / "dispatch" / TASK / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)
            did_eof, rid_eof = "D-47-f04-eof", "run-47-f04-eof"
            with patch.object(review_channel, "_PKG_DIR", repo / "src" / "codist"):
                host_eof = review_channel.HostReview(repo, task=TASK, dispatch_id=did_eof, run_id=rid_eof, now=self.clock, auto_start=False, code_commit="a" * 40)
                try:
                    _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did_eof, "run_id": rid_eof, "round": 1})
                    with patch.object(subprocess, "Popen", side_effect=spy_normal_eof):
                        res_eof = host_eof.poll_once()
                finally:
                    host_eof.close()
            self.assertEqual(len(res_eof), 1)
            self.assertEqual(host_eof.launch_count, 1, f"normal EOF snapshot must succeed and launch review: {res_eof[0]}")
            self.assertNotEqual(res_eof[0]["reason"], "snapshot_unavailable")

            # Wrapped subprocess.run (non-mock wrapper) still uses Popen+kill streaming path and kills producer even if it stops writing stdout after overflowing.
            silent_hang_prod = base / "silent_hang_producer.py"
            silent_hang_prod.write_text(
                "import sys, time\n"
                "chunk = b'B' * 4096\n"
                "for _ in range(12):\n"
                "    sys.stdout.buffer.write(chunk)\n"
                "    sys.stdout.buffer.flush()\n"
                "time.sleep(20.0)\n",
                encoding="utf-8",
            )
            orig_run = subprocess.run
            wrap_pids: list[int] = []

            def passthrough_run(cmd, *args, **kwargs):
                return orig_run(cmd, *args, **kwargs)

            def spy_popen_wrap(cmd, *args, **kwargs):
                if isinstance(cmd, (list, tuple)) and list(cmd[:2]) == ["git", "archive"]:
                    cmd = [sys.executable, str(silent_hang_prod)]
                    proc = orig_popen(cmd, *args, **kwargs)
                    wrap_pids.append(proc.pid)
                    return proc
                return orig_popen(cmd, *args, **kwargs)

            for mode_lbl, run_patch in (
                ("callable_wrap", lambda: patch.object(subprocess, "run", new=passthrough_run)),
                ("mock_wraps", lambda: patch.object(subprocess, "run", wraps=orig_run)),
            ):
                with self.subTest(wrapper=mode_lbl):
                    wrap_pids.clear()
                    for old in (repo / "dispatch" / TASK).glob("review-*.json"):
                        old.unlink(missing_ok=True)
                    (repo / "dispatch" / TASK / review_channel._BRIDGE_STATE_NAME).unlink(missing_ok=True)
                    did_wrap, rid_wrap = f"D-47-f04-{mode_lbl}", f"run-47-f04-{mode_lbl}"
                    t0 = time.monotonic()
                    with patch.object(review_channel, "_PKG_DIR", repo / "src" / "codist"):
                        host_wrap = review_channel.HostReview(repo, task=TASK, dispatch_id=did_wrap, run_id=rid_wrap, now=self.clock, auto_start=False, code_commit="a" * 40)
                        try:
                            _write_json(repo / "dispatch" / TASK / "review-request-1.json", {"task": TASK, "dispatch_id": did_wrap, "run_id": rid_wrap, "round": 1})
                            with (
                                run_patch(),
                                patch.object(subprocess, "Popen", side_effect=spy_popen_wrap),
                                patch.object(review_channel, "_BRIDGE_MAX_SNAP_BYTES", 32768),
                            ):
                                res_wrap = host_wrap.poll_once()
                        finally:
                            host_wrap.close()
                    self.assertLess(time.monotonic() - t0, 5.0, f"{mode_lbl}: overflow must kill silent-hang producer immediately")
                    self.assertEqual(len(res_wrap), 1)
                    self.assertEqual((res_wrap[0]["ok"], res_wrap[0]["status"], res_wrap[0]["reason"]), (False, "failed", "snapshot_unavailable"))
                    self.assertEqual(host_wrap.launch_count, 0)
                    self.assertEqual(len(wrap_pids), 1)
                    _wait_dead(wrap_pids)

    def test_cold_recovery_receipt_actionable(self) -> None:
        """F-05: cold recovery receipt advises propose (not next-round resubmit that prior_unconfirmed rejects)."""
        self.enterContext(patch("socket.socket", side_effect=AssertionError("offline test must not open sockets")))
        self._seed_fake_repo(model="f05-cold-m", max_rounds=3)
        adapter = FakeAdapter(baseline_answer())
        did, rid = "D-47-f05", "run-47-f05"
        tdir = self.root / "dispatch" / TASK
        req1 = tdir / "review-request-1.json"

        h1 = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        try:
            _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1})
            with patch.object(channel_adapter, "_default", adapter):
                r1 = h1.poll_once()
            self.assertTrue(r1[0]["ok"], r1[0])
        finally:
            h1.close()

        # Simulate host cold restart: memory state cleared while round-1 report and receipt remain on disk.
        with review_channel.HostReview._RUN_STATES_LOCK:
            review_channel.HostReview._RUN_STATES.clear()
        h2 = review_channel.HostReview(
            self.root, task=TASK, dispatch_id=did, run_id=rid,
            now=self.clock, runner=_in_process_review_runner, auto_start=False,
        )
        try:
            _write_json(req1, {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 1, "type": "code"})
            req1_sha = hashlib.sha256(req1.read_bytes()).hexdigest()
            with patch.object(channel_adapter, "_default", adapter):
                cold_res = h2.poll_once()
            self.assertEqual(len(cold_res), 1)
            self.assertEqual(
                (cold_res[0]["ok"], cold_res[0]["status"], cold_res[0]["code"], cold_res[0]["error_kind"], cold_res[0]["reason"]),
                (False, "rejected", "E_FIELD_OUT_OF_RANGE", "business_reject", "cold_recovery_resubmit"),
            )
            rej_doc, err_code, err_reason = review_channel.read_bridge_receipt(tdir / "review-result-1.rejected.json")
            self.assertEqual((err_code, err_reason), ("", ""))
            self.assertTrue(review_channel.bridge_receipt_matches(rej_doc, dispatch_id=did, run_id=rid, round_num=1, request_sha256=req1_sha))
            msg_low = rej_doc["message"].lower()
            self.assertIn("propose", msg_low, f"cold recovery receipt must advise propose: {rej_doc['message']!r}")
            self.assertNotIn("resubmit on next round", msg_low, f"cold recovery receipt must not advise dead-end next-round resubmit: {rej_doc['message']!r}")
            self.assertNotIn("next round", msg_low, f"cold recovery receipt must not advise next round (blocked by prior_unconfirmed): {rej_doc['message']!r}")

            # Confirm round 2 remains blocked by prior_unconfirmed (proving why propose is the only actionable path).
            _write_json(tdir / "review-request-2.json", {"task": TASK, "dispatch_id": did, "run_id": rid, "round": 2})
            with patch.object(channel_adapter, "_default", adapter):
                r2 = h2.poll_once()
            self.assertEqual((r2[0]["ok"], r2[0]["status"], r2[0]["reason"]), (False, "failed", "prior_unconfirmed"))
            self.assertEqual(h2.launch_count, 0)
        finally:
            h2.close()


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
