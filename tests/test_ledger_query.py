"""AC-195 / DRW-0026: L3 historical query and tier 3 read-only projection tests."""

from __future__ import annotations

import builtins
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from codist import clock, closure, next as next_tool, next_model, review_debt, worker
from codist import dispatch as dispatch_api
from codist import ledger_close, ledger_core, ledger_query, ledger_view
from codist.arch_schema import content_digest as arch_digest
from codist.bootstrap import init_skeleton
from codist.canonical import canonical_bytes, content_hash, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

AT_BASE = "2026-01-01T00:00:0{sec}Z"
NOW = datetime.fromisoformat("2026-01-02T00:00:00Z")
FUTURE_AT = "2026-01-05T00:00:00Z"


class _BytesStdout:
    """In-process stdout wrapper exposing .buffer for CLI byte output capture."""

    def __init__(self) -> None:
        self.buffer = io.BytesIO()

    def write(self, text: str) -> int:
        data = text.encode("utf-8")
        self.buffer.write(data)
        return len(text)

    def flush(self) -> None:
        pass


class LedgerQuery(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.store = Ledger(self.root)
        self.config_home = self.root / "home"
        self.home_override = patch.dict(os.environ, {"CODIST_HOME": str(self.config_home)})
        self.home_override.start()
        self.addCleanup(self.home_override.stop)
        self._tick = 0
        self.archive_files: set[Path] = set()
        self._seed_fixture()

    def _next_at(self) -> str:
        self._tick += 1
        return f"2026-01-01T00:00:{self._tick:02d}Z"

    def _add(self, event_type: str, payload: dict, *, obj: dict, role: str = "supervisor",
             at: str | None = None, cause_seq: int | None = None) -> dict:
        actor, at = {"role": role, "id": "offline"}, at or self._next_at()
        if event_type in ledger_core.REGISTRATION_EVENTS:
            return fixture_append(self.store, event_type, actor, obj, payload, at=at, cause_seq=cause_seq)
        return self.store.append(event_type, actor, obj, payload, at=at, cause_seq=cause_seq)

    def _write_archive(self, relative: str, body: str) -> str:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        self.archive_files.add(path.resolve())
        return relative

    def _register_drawing(self, drawing_id: str, tasks: list[str]) -> dict:
        drawing = {
            "schema": "codist/drawing@7",
            "drawing_id": drawing_id,
            "revision": 1,
            "milestone": "M9",
            "prd": {"id": "PRD-0001", "rev": 40, "hash": "a" * 64},
            "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 42, "hash": "b" * 64}},
            "tasks": [{"task_id": tid, "title": f"Task {tid}"} for tid in tasks],
            "forbidden": ["ledger/**"],
        }
        path = self.root / "drawings" / f"{drawing_id}.md"
        path.parent.mkdir(exist_ok=True)
        fence = chr(96) * 3
        path.write_text(f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8")
        obj = {"kind": "drawing", "id": drawing_id, "rev": 1}
        self._add("drawing.validated", {
            "drawing_id": drawing_id, "revision": 1, "prd": drawing["prd"],
            "drawing_hash": drawing_hash(drawing), "json_hash": "c" * 64,
            "task_ids": tasks, "milestone": "M9",
        }, obj=obj, role="validator")
        self._add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 1}}, obj=obj)
        return drawing

    def _record_dispatch_and_review(
        self, dispatch_id: str, drawing_id: str, task_id: str, review_id: str,
    ) -> dict[str, dict]:
        target = f"{drawing_id}/{task_id}"
        prompt_rel = self._write_archive(
            f"dispatch/{drawing_id}/{task_id}/{dispatch_id}-prompt.md",
            f"SECRET_PROMPT_BODY_{dispatch_id}",
        )
        receipt_rel = self._write_archive(
            f"dispatch/{drawing_id}/{task_id}/{dispatch_id}-receipt.json",
            json.dumps({"secret": f"SECRET_RECEIPT_BODY_{dispatch_id}"}),
        )
        excerpt_rel = self._write_archive(
            f"dispatch/{drawing_id}/{task_id}/{dispatch_id}-excerpt.log",
            f"SECRET_EXCERPT_BODY_{dispatch_id}",
        )
        envelope_rel = self._write_archive(
            f"run/inbox/{dispatch_id}.done.json",
            json.dumps({"secret": f"SECRET_ENVELOPE_BODY_{dispatch_id}"}),
        )
        bundle_rel = self._write_archive(
            f"dispatch/{drawing_id}/{task_id}/{dispatch_id}-code-bundle.json",
            json.dumps({"secret": f"SECRET_BUNDLE_BODY_{dispatch_id}"}),
        )
        review_rel = self._write_archive(
            f"reviews/{review_id}.json",
            json.dumps({"secret": f"SECRET_REVIEW_BODY_{review_id}"}),
        )
        obj = {"kind": "dispatch", "id": dispatch_id}
        spec = dispatch_api.DispatchSpec(
            dispatch_id, "worker", target, dispatch_api.Runner("fake", "offline", "fixture"),
            10, prompt_rel, "d" * 64, stage="build", drawing_id=drawing_id, drawing_revision=1,
        )
        req = self._add("dispatch.requested", dispatch_api.requested_payload(spec) | {"task_id": task_id}, obj=obj)
        started = self._add("dispatch.started", {"dispatch_id": dispatch_id, "prompt_sha256": "e" * 64}, obj=obj)
        ended = self._add("dispatch.ended", {
            "dispatch_id": dispatch_id, "outcome": "returned", "exit_code": 0, "error_class": None,
            "excerpt": {"path": excerpt_rel, "envelope_path": envelope_rel, "sha256": "f" * 64},
            "tier": None, "blocked_code": None,
            "receipt": receipt_rel, "review": review_rel, "task_id": task_id,
        }, obj=obj)
        rev_obj = {"kind": "review", "id": review_id}
        rev_req = self._add("review.requested", {
            "review_id": review_id, "dispatch_id": dispatch_id,
            "package": {"artifact": {"path": bundle_rel, "sha256": "2" * 64}}, "channels": ["offline"],
            "rubric": "code", "checklist": {}, "task_id": task_id,
        }, obj=rev_obj)
        rev_rec = self._add("review.received", {
            "review_id": review_id, "dispatch_id": dispatch_id, "verdict": "pass",
            "counts": {"p0": 0, "p1": 0, "p2": 0}, "findings": [],
            "report": {"path": review_rel, "sha256": "1" * 64},
        }, obj=rev_obj, role="reviewer")
        return {
            "requested": req, "started": started, "ended": ended,
            "review_requested": rev_req, "review_received": rev_rec,
            "paths": {
                "prompt": prompt_rel, "receipt": receipt_rel,
                "excerpt": excerpt_rel, "envelope": envelope_rel,
                "bundle": bundle_rel, "review": review_rel,
            },
        }

    def _seed_fixture(self) -> None:
        self._register_drawing("DRW-0001", ["T01", "T02"])
        self.t01_act = self._add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0001"},
                                 obj={"kind": "task", "id": "DRW-0001/T01"})
        self.d101 = self._record_dispatch_and_review("D-101", "DRW-0001", "T01", "REV-101")
        self.p101_raised = self._add("proposal.raised", {
            "proposal_id": "P-101", "kind": "repair", "reason": "need fix",
            "drawing_id": "DRW-0001", "task_id": "T01",
        }, obj={"kind": "proposal", "id": "P-101"}, role="worker")
        self.p101_decided = self._add("proposal.decided", {
            "proposal_id": "P-101", "decision": "approved", "reason": "go",
        }, obj={"kind": "proposal", "id": "P-101"})
        # Qualified task_id on proposal.raised must resolve cleanly for both raised & decided (F09).
        self.p101q_raised = self._add("proposal.raised", {
            "proposal_id": "P-101Q", "kind": "fix-only", "reason": "qualified ref",
            "drawing_id": "DRW-0001", "task_id": "DRW-0001/T01",
        }, obj={"kind": "proposal", "id": "P-101Q"}, role="worker")
        self.p101q_decided = self._add("proposal.decided", {
            "proposal_id": "P-101Q", "decision": "approved", "reason": "ok",
        }, obj={"kind": "proposal", "id": "P-101Q"})
        # Proposal with omitted task_id and conflicting object/payload drawings must not attribute (F03).
        self.p_conflict_raised = self._add("proposal.raised", {
            "proposal_id": "P-CONF", "kind": "repair", "reason": "conflicting drawings",
            "drawing_id": "DRW-0002",
        }, obj={"kind": "task", "id": "DRW-0001/T01"}, role="worker")
        self.p_conflict_decided = self._add("proposal.decided", {
            "proposal_id": "P-CONF", "decision": "rejected", "reason": "conflict",
        }, obj={"kind": "proposal", "id": "P-CONF"})
        self.note_ev = self._add("note.recorded", {
            "note_id": "N-1", "kind": "risk", "affects_current": False,
            "text": "SECRET_LONG_NOTE_BODY_SHOULD_NOT_BE_IN_SUMMARY",
        }, obj={"kind": "note", "id": "N-1"}, role="worker")
        # Verified event with role-only actor (no actor.id) must not fail summary rendering.
        self.role_only_ev = self.store.append(
            "loop.started", {"role": "supervisor"}, {"kind": "system", "id": "loop"},
            {"degraded": False}, at=self._next_at(),
        )
        # Conflicting task coordinates (object DRW-0001/T01 vs payload drawing_id DRW-0002).
        self.conflict_ev = self._add(
            "task.completed", {"task_id": "T01", "drawing_id": "DRW-0002"},
            obj={"kind": "task", "id": "DRW-0001/T01"},
        )
        # Rotate segment so events span archive segment + current segment.
        self.assertTrue(self.store.rotate())
        self.t02_act = self._add("task.activated", {"task_id": "T02", "drawing_id": "DRW-0001"},
                                 obj={"kind": "task", "id": "DRW-0001/T02"})
        self.d102 = self._record_dispatch_and_review("D-102", "DRW-0001", "T02", "REV-102")
        self.p102_raised = self._add("proposal.raised", {
            "proposal_id": "P-102", "kind": "continue", "reason": "carry on",
            "drawing_id": "DRW-0001", "task_id": "T02",
        }, obj={"kind": "proposal", "id": "P-102"}, role="worker")
        self.p102_decided = self._add("proposal.decided", {
            "proposal_id": "P-102", "decision": "approved", "reason": "ok",
        }, obj={"kind": "proposal", "id": "P-102"})
        self._register_drawing("DRW-0002", ["T01"])
        self.drw2_t01_act = self._add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0002"},
                                      obj={"kind": "task", "id": "DRW-0002/T01"})
        self.d201 = self._record_dispatch_and_review("D-201", "DRW-0002", "T01", "REV-201")

    def _files_snapshot(self) -> dict[Path, bytes]:
        return {p.relative_to(self.root): p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}

    def _run_inprocess(self, argv: list[str], *, now: datetime = NOW) -> tuple[int, bytes, str]:
        out = _BytesStdout()
        err = io.StringIO()
        real_path_open = Path.open
        real_builtin_open = builtins.open
        forbidden = self.archive_files

        def guarded_path_open(path_obj: Path, *args, **kwargs):
            resolved = path_obj.resolve()
            self.assertNotIn(resolved, forbidden, f"L3 must never open archive file via Path.open: {resolved}")
            return real_path_open(path_obj, *args, **kwargs)

        def guarded_builtin_open(file, *args, **kwargs):
            if isinstance(file, (str, os.PathLike)):
                resolved = Path(file).resolve()
                self.assertNotIn(resolved, forbidden, f"L3 must never open archive file via builtins.open: {resolved}")
            return real_builtin_open(file, *args, **kwargs)

        # 入口模块只许 -m 运行，进程内测试按 test_ledger_busy 先例经由 importlib 取引用。
        ledger_cli = importlib.import_module("codist.ledger")
        with (
            patch.object(clock, "utc_now", return_value=now),
            patch.object(Path, "open", guarded_path_open),
            patch.object(builtins, "open", guarded_builtin_open),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = ledger_cli.main(argv)
        return code, out.buffer.getvalue(), err.getvalue()

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        source = Path(ledger_view.__file__).resolve().parents[1]
        env = os.environ | {"CODIST_HOME": str(self.config_home), "PYTHONPATH": str(source)}
        return subprocess.run(
            [sys.executable, "-m", "codist.ledger", *args],
            env=env, capture_output=True, check=False, timeout=20,
        )

    def _run_cli_at(self, *args: str, now: datetime = NOW) -> subprocess.CompletedProcess[bytes]:
        source = Path(ledger_view.__file__).resolve().parents[1]
        env = os.environ | {"CODIST_HOME": str(self.config_home), "PYTHONPATH": str(source)}
        runner = (
            "import sys; from datetime import datetime; from unittest.mock import patch; "
            "from codist import clock, ledger; "
            "fixed = datetime.fromisoformat(sys.argv[1]); "
            "patch.object(clock, 'utc_now', return_value=fixed).start(); "
            "raise SystemExit(ledger.main(sys.argv[2:]))"
        )
        return subprocess.run(
            [sys.executable, "-c", runner, now.isoformat(), *args],
            env=env, capture_output=True, check=False, timeout=20,
        )

    def test_query_filters_archive_receipt_references(self) -> None:
        before = self._files_snapshot()

        # 1. --task filter (qualified DRW-0001/T01 vs bare T01)
        code, raw, err = self._run_inprocess(["query", "--root", str(self.root), "--task", "DRW-0001/T01"])
        self.assertEqual(code, 0, f"query --task failed: {err}")
        data = json.loads(raw)
        expected_seqs = [
            self.t01_act["seq"],
            self.d101["requested"]["seq"],
            self.d101["started"]["seq"],
            self.d101["ended"]["seq"],
            self.d101["review_requested"]["seq"],
            self.d101["review_received"]["seq"],
            self.p101_raised["seq"],
            self.p101_decided["seq"],
            self.p101q_raised["seq"],
            self.p101q_decided["seq"],
        ]
        self.assertEqual([ev["seq"] for ev in data["events"]], expected_seqs)
        self.assertEqual(data["total"], len(expected_seqs))
        self.assertEqual(
            data["receipt_paths"],
            sorted(set(self.d101["paths"].values())),
        )
        # Verify single-event receipt_paths include producer-shape envelope_path and package.artifact.path.
        by_seq = {ev["seq"]: ev for ev in data["events"]}
        self.assertIn(self.d101["paths"]["envelope"], by_seq[self.d101["ended"]["seq"]]["receipt_paths"])
        self.assertIn(self.d101["paths"]["bundle"], by_seq[self.d101["review_requested"]["seq"]]["receipt_paths"])
        for secret in (
            b"SECRET_PROMPT_BODY", b"SECRET_RECEIPT_BODY", b"SECRET_EXCERPT_BODY",
            b"SECRET_ENVELOPE_BODY", b"SECRET_BUNDLE_BODY", b"SECRET_REVIEW_BODY",
        ):
            self.assertNotIn(secret, raw)

        # Proposal decisions link to their originating task without cross-task leakage (bare & qualified refs).
        code_pd, raw_pd, err_pd = self._run_inprocess([
            "query", "--root", str(self.root), "--task", "DRW-0001/T01", "--type", "proposal.decided",
        ])
        self.assertEqual(code_pd, 0, err_pd)
        self.assertEqual(
            [ev["seq"] for ev in json.loads(raw_pd)["events"]],
            [self.p101_decided["seq"], self.p101q_decided["seq"]],
        )

        # Conflicting task & proposal coordinates must not match any qualified or bare task filter.
        code_d2, raw_d2, err_d2 = self._run_inprocess(["query", "--root", str(self.root), "--task", "DRW-0002/T01"])
        self.assertEqual(code_d2, 0, err_d2)
        d2_seqs = [ev["seq"] for ev in json.loads(raw_d2)["events"]]
        for bad_ev in (self.conflict_ev, self.p_conflict_raised, self.p_conflict_decided):
            self.assertNotIn(bad_ev["seq"], expected_seqs)
            self.assertNotIn(bad_ev["seq"], d2_seqs)

        # Bare --task T01 matches both DRW-0001/T01 (incl. qualified proposal) and DRW-0002/T01, excludes conflicts.
        code_bare, raw_bare, err_bare = self._run_inprocess(["query", "--root", str(self.root), "--task", "T01"])
        self.assertEqual(code_bare, 0, err_bare)
        bare_seqs = [ev["seq"] for ev in json.loads(raw_bare)["events"]]
        self.assertIn(self.t01_act["seq"], bare_seqs)
        self.assertIn(self.p101q_raised["seq"], bare_seqs)
        self.assertIn(self.p101q_decided["seq"], bare_seqs)
        self.assertIn(self.drw2_t01_act["seq"], bare_seqs)
        self.assertNotIn(self.t02_act["seq"], bare_seqs)
        for bad_ev in (self.conflict_ev, self.p_conflict_raised, self.p_conflict_decided):
            self.assertNotIn(bad_ev["seq"], bare_seqs)

        # 2. --object filter (dispatch object and drawing object)
        code_obj, raw_obj, err_obj = self._run_inprocess(
            ["query", "--root", str(self.root), "--object", "dispatch:D-102"],
        )
        self.assertEqual(code_obj, 0, err_obj)
        obj_data = json.loads(raw_obj)
        self.assertEqual(
            [ev["seq"] for ev in obj_data["events"]],
            [self.d102["requested"]["seq"], self.d102["started"]["seq"], self.d102["ended"]["seq"]],
        )
        self.assertIn(self.d102["paths"]["receipt"], obj_data["receipt_paths"])
        self.assertNotIn(self.d101["paths"]["receipt"], obj_data["receipt_paths"])

        # 3. --type filter
        code_type, raw_type, err_type = self._run_inprocess(
            ["query", "--root", str(self.root), "--type", "dispatch.ended"],
        )
        self.assertEqual(code_type, 0, err_type)
        type_data = json.loads(raw_type)
        self.assertEqual(
            [ev["seq"] for ev in type_data["events"]],
            [self.d101["ended"]["seq"], self.d102["ended"]["seq"], self.d201["ended"]["seq"]],
        )
        self.assertTrue(all(ev["type"] == "dispatch.ended" for ev in type_data["events"]))

        # 4. --since-seq filter
        cutoff = self.t02_act["seq"]
        code_seq, raw_seq, err_seq = self._run_inprocess(
            ["query", "--root", str(self.root), "--since-seq", str(cutoff)],
        )
        self.assertEqual(code_seq, 0, err_seq)
        seq_data = json.loads(raw_seq)
        seqs = [ev["seq"] for ev in seq_data["events"]]
        self.assertEqual(seqs, sorted(seqs))
        self.assertTrue(seqs and min(seqs) == cutoff)
        self.assertNotIn(self.t01_act["seq"], seqs)

        # 5. All four filters combined
        code_all, raw_all, err_all = self._run_inprocess([
            "query", "--root", str(self.root),
            "--task", "DRW-0002/T01",
            "--object", "dispatch:D-201",
            "--type", "dispatch.ended",
            "--since-seq", str(self.d201["ended"]["seq"]),
        ])
        self.assertEqual(code_all, 0, err_all)
        all_data = json.loads(raw_all)
        self.assertEqual([ev["seq"] for ev in all_data["events"]], [self.d201["ended"]["seq"]])
        self.assertEqual(
            all_data["receipt_paths"],
            sorted({
                self.d201["paths"]["receipt"], self.d201["paths"]["review"],
                self.d201["paths"]["excerpt"], self.d201["paths"]["envelope"],
            }),
        )

        # 6. ledger view --tier 3 shares the same read-only projection as unfiltered query
        code_v3, raw_v3, err_v3 = self._run_inprocess(["view", "--root", str(self.root), "--tier", "3"])
        self.assertEqual(code_v3, 0, f"view --tier 3 failed: {err_v3}")
        code_q0, raw_q0, err_q0 = self._run_inprocess(["query", "--root", str(self.root)])
        self.assertEqual(code_q0, 0, err_q0)
        self.assertEqual(raw_v3, raw_q0)
        self.assertNotIn(b"SECRET_LONG_NOTE_BODY", raw_v3)
        self.assertNotIn(b"SECRET_RECEIPT_BODY", raw_v3)
        # Role-only actor is preserved without fabricating actor.id; conflicting events stay in unfiltered L3.
        v3_by_seq = {ev["seq"]: ev for ev in json.loads(raw_v3)["events"]}
        self.assertEqual(v3_by_seq[self.role_only_ev["seq"]]["actor"], {"role": "supervisor"})
        for bad_ev in (self.conflict_ev, self.p_conflict_raised, self.p_conflict_decided):
            self.assertIn(bad_ev["seq"], v3_by_seq)
            self.assertNotIn("task", v3_by_seq[bad_ev["seq"]])

        # Subprocess parity + zero disk writes + cacheless rebuild parity
        proc_v3 = self._run_cli("view", "--root", str(self.root), "--tier", "3")
        self.assertEqual(proc_v3.returncode, 0, proc_v3.stderr)
        self.assertEqual(proc_v3.stdout, raw_v3)
        self.assertEqual(self._files_snapshot(), before)

        self.store.head_path.unlink()
        cacheless = self._files_snapshot()
        code_v3_nc, raw_v3_nc, err_v3_nc = self._run_inprocess(["view", "--root", str(self.root), "--tier", "3"])
        self.assertEqual(code_v3_nc, 0, err_v3_nc)
        self.assertEqual(raw_v3_nc, raw_v3)
        self.assertEqual(self._files_snapshot(), cacheless)

        # Restore HEAD via an append, then verify concurrent append after HEAD read does NOT false-flag (F08).
        self._add("loop.started", {"degraded": False}, obj={"kind": "system", "id": "loop"})
        real_verified = Ledger.verified_events
        appended = {"done": False}

        def concurrent_append_then_verify(ledger_obj: Ledger):
            if not appended["done"] and ledger_obj.dir == self.store.dir:
                appended["done"] = True
                self._add("loop.stopped", {"reason": "concurrent append"}, obj={"kind": "system", "id": "loop"})
            return real_verified(ledger_obj)

        with patch.object(Ledger, "verified_events", concurrent_append_then_verify):
            code_conc, raw_conc, err_conc = self._run_inprocess(["query", "--root", str(self.root)])
            self.assertEqual(code_conc, 0, f"concurrent append false-flagged: {err_conc}")
            self.assertTrue(appended["done"])
            self.assertEqual(json.loads(raw_conc)["total"], len(v3_by_seq) + 2)
            self.assertIsNotNone(ledger_view.build_tier(self.root, 1, now=NOW))

        # Injected clock determinism: future event excluded at NOW, included at later clock.
        future_ev = self._add("note.recorded", {
            "note_id": "N-future", "kind": "risk", "affects_current": False, "text": "FUTURE_SECRET_TEXT",
        }, obj={"kind": "note", "id": "N-future"}, role="worker", at=FUTURE_AT)
        at_now = ledger_query.LedgerQuery(self.root).query(now=NOW)
        self.assertNotIn(future_ev["seq"], [ev["seq"] for ev in at_now["events"]])
        at_future = ledger_query.LedgerQuery(self.root).query(now=datetime.fromisoformat(FUTURE_AT))
        self.assertIn(future_ev["seq"], [ev["seq"] for ev in at_future["events"]])
        self.assertNotIn(b"FUTURE_SECRET_TEXT", ledger_query.LedgerQuery(self.root).query_bytes(
            now=datetime.fromisoformat(FUTURE_AT),
        ))

        # Initialized empty skeleton returns zero events for both query and view --tier 3.
        with tempfile.TemporaryDirectory() as empty_dir:
            init_skeleton(Path(empty_dir), "demo")
            q_empty = ledger_query.LedgerQuery(empty_dir).query_bytes(now=NOW)
            v3_empty = ledger_view.build_tier(empty_dir, 3, now=NOW)
            self.assertEqual(q_empty, v3_empty)
            self.assertEqual(json.loads(q_empty)["total"], 0)

    def test_query_rejects_invalid_filters(self) -> None:
        before = self._files_snapshot()
        bad_cases = [
            (["--since-seq", "0"], "zero since-seq"),
            (["--since-seq", "0" * 5000], "overlong zero since-seq"),
            (["--since-seq", "9" * 5000], "overlong positive since-seq"),
            (["--since-seq", "-3"], "negative since-seq"),
            (["--since-seq", "abc"], "non-numeric since-seq"),
            (["--since-seq", "1.5"], "float since-seq"),
            (["--since-seq", ""], "empty since-seq"),
            (["--type", "made.up"], "unknown event type"),
            (["--type", ""], "empty event type"),
            (["--task", ""], "empty task"),
            (["--task", "   "], "blank task"),
            (["--task", "DRW-0001/"], "trailing slash task"),
            (["--task", "/T01"], "leading slash task"),
            (["--task", "DRW-0001/T01/extra"], "triple slash task"),
            (["--object", ""], "empty object"),
            (["--object", "   "], "blank object"),
            (["--object", "bogus_kind:ID"], "unknown object kind"),
            (["--object", "drawing:"], "empty id after kind"),
            (["--object", "drawing/DRW-0001@0"], "zero revision"),
            (["--object", f"drawing/DRW-0001@{'0' * 5000}"], "overlong zero revision"),
            (["--object", f"drawing/DRW-0001@{'9' * 5000}"], "overlong positive revision"),
            (["--object", "drawing/DRW-0001@abc"], "non-numeric revision"),
        ]
        for extra_args, label in bad_cases:
            with self.subTest(case=label):
                code, raw, err = self._run_inprocess(["query", "--root", str(self.root), *extra_args])
                self.assertEqual(code, 3, f"{label}: expected exit 3, got {code}, stderr={err!r}")
                self.assertEqual(raw, b"", f"{label}: expected empty stdout")
                self.assertTrue(err.startswith("E_FIELD_OUT_OF_RANGE:"), f"{label}: {err!r}")

        # Subprocess verification for W-01 negative path.
        proc = self._run_cli("query", "--root", str(self.root), "--since-seq", "0")
        self.assertEqual((proc.returncode, proc.stdout), (3, b""))
        self.assertTrue(proc.stderr.startswith(b"E_FIELD_OUT_OF_RANGE:"), proc.stderr)

        # Direct API rejects bool masquerading as int and naive datetime.
        for bad_seq in (True, False, 0, -1):
            with self.assertRaises(ledger_query.ViewInputError) as rejected:
                ledger_query.LedgerQuery(self.root).query(now=NOW, since_seq=bad_seq)
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(ValueError):
            ledger_query.LedgerQuery(self.root).query(now=datetime(2026, 1, 2, 0, 0, 0))

        self.assertEqual(self._files_snapshot(), before)

    def test_query_rejects_tampered_segment(self) -> None:
        # Case 1: Tamper an archived segment; both query and view --tier 3 must fail-closed with exit 2.
        archive_dir = self.root / "ledger" / "archive"
        archived = sorted(archive_dir.glob("segment-*.jsonl"))
        self.assertTrue(archived, "fixture must contain at least one archived segment")
        original_archive = archived[0].read_bytes()
        lines = archived[0].read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[0])
        event["payload"]["milestone"] = "M99"
        lines[0] = json.dumps(event, ensure_ascii=False)
        archived[0].write_text("\n".join(lines) + "\n", encoding="utf-8")
        snap_archived = self._files_snapshot()

        for argv in (
            ["query", "--root", str(self.root), "--task", "DRW-0001/T01"],
            ["view", "--root", str(self.root), "--tier", "3"],
        ):
            code, raw, err = self._run_inprocess(argv)
            self.assertEqual((code, raw), (2, b""), f"{argv}: err={err!r}")
            self.assertTrue(err.startswith("E_SEGMENT_TAMPERED:"), f"{argv}: {err!r}")

        proc_q = self._run_cli("query", "--root", str(self.root), "--type", "dispatch.ended")
        self.assertEqual((proc_q.returncode, proc_q.stdout), (2, b""))
        self.assertTrue(proc_q.stderr.startswith(b"E_SEGMENT_TAMPERED:"), proc_q.stderr)
        self.assertEqual(self._files_snapshot(), snap_archived)

        # Restore archive and test tail truncation (dropping last complete line while HEAD still points to it).
        archived[0].write_bytes(original_archive)
        original_current = self.store.path.read_bytes()
        cur_lines = self.store.path.read_text(encoding="utf-8").splitlines()
        self.store.path.write_text("\n".join(cur_lines[:-1]) + "\n", encoding="utf-8")
        snap_trunc = self._files_snapshot()
        for argv in (
            ["query", "--root", str(self.root)],
            ["view", "--root", str(self.root), "--tier", "3"],
        ):
            code, raw, err = self._run_inprocess(argv)
            self.assertEqual((code, raw), (2, b""), f"truncated tail {argv}: err={err!r}")
            self.assertTrue(err.startswith("E_SEGMENT_TAMPERED:"), f"truncated tail {argv}: {err!r}")
        self.assertEqual(self._files_snapshot(), snap_trunc)

        # Restore current segment and test stale HEAD with hash conflict at seq N when chain has N+1 events (F07).
        self.store.path.write_bytes(original_current)
        original_head = self.store.head_path.read_bytes()
        head_obj = json.loads(original_head)
        self.assertGreaterEqual(head_obj["last_seq"], 2)
        forked_head = head_obj | {"last_seq": head_obj["last_seq"] - 1, "last_hash": "0" * 64}
        self.store.head_path.write_text(json.dumps(forked_head) + "\n", encoding="utf-8")
        snap_fork = self._files_snapshot()
        for argv in (
            ["query", "--root", str(self.root)],
            ["view", "--root", str(self.root), "--tier", "3"],
        ):
            code, raw, err = self._run_inprocess(argv)
            self.assertEqual((code, raw), (2, b""), f"stale HEAD hash conflict {argv}: err={err!r}")
            self.assertTrue(err.startswith("E_SEGMENT_TAMPERED:"), f"stale HEAD hash conflict {argv}: {err!r}")
        self.assertEqual(self._files_snapshot(), snap_fork)
        self.store.head_path.write_bytes(original_head)

        # Tamper the active segment payload via self.store.path.
        cur_lines = self.store.path.read_text(encoding="utf-8").splitlines()
        cur_ev = json.loads(cur_lines[-1])
        cur_ev["payload"]["verdict"] = "fail"
        cur_lines[-1] = json.dumps(cur_ev, ensure_ascii=False)
        self.store.path.write_text("\n".join(cur_lines) + "\n", encoding="utf-8")
        snap_current = self._files_snapshot()

        for argv in (
            ["query", "--root", str(self.root)],
            ["view", "--root", str(self.root), "--tier", "3"],
        ):
            code, raw, err = self._run_inprocess(argv)
            self.assertEqual((code, raw), (2, b""), f"{argv}: err={err!r}")
            self.assertTrue(err.startswith("E_SEGMENT_TAMPERED:"), f"{argv}: {err!r}")
        self.assertEqual(self._files_snapshot(), snap_current)

    def _run_inprocess_at(
        self,
        root: Path,
        argv: list[str],
        *,
        now: datetime = NOW,
        forbidden_paths: set[Path] | None = None,
    ) -> tuple[int, bytes, str]:
        out = _BytesStdout()
        err = io.StringIO()
        real_path_open = Path.open
        real_builtin_open = builtins.open
        forbidden = {p.resolve() for p in (forbidden_paths or set())}

        def guarded_path_open(path_obj: Path, *args, **kwargs):
            resolved = path_obj.resolve()
            self.assertNotIn(resolved, forbidden, f"forbidden file opened via Path.open: {resolved}")
            return real_path_open(path_obj, *args, **kwargs)

        def guarded_builtin_open(file, *args, **kwargs):
            if isinstance(file, (str, os.PathLike)):
                resolved = Path(file).resolve()
                self.assertNotIn(resolved, forbidden, f"forbidden file opened via builtins.open: {resolved}")
            return real_builtin_open(file, *args, **kwargs)

        # 入口模块只许 -m 运行，进程内测试按 test_ledger_busy 先例经由 importlib 取引用。
        ledger_cli = importlib.import_module("codist.ledger")
        with (
            patch.object(clock, "utc_now", return_value=now),
            patch.object(Path, "open", guarded_path_open),
            patch.object(builtins, "open", guarded_builtin_open),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            code = ledger_cli.main(argv)
        return code, out.buffer.getvalue(), err.getvalue()

    def _make_close_workspace(self, *, close_stage: bool = True, close_drawing: bool | None = None,
                              extra_reqs: tuple[str, ...] = (), rotate_mid: bool = False) -> dict:
        if close_drawing is None:
            close_drawing = close_stage
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        store = Ledger(root)
        tick = 0

        def next_at() -> str:
            nonlocal tick
            tick += 1
            return f"2026-01-01T00:00:{tick:02d}Z"

        def add(event_type: str, payload: dict, *, obj: dict, role: str = "supervisor",
                at: str | None = None, cause_seq: int | None = None) -> dict:
            actor, at = {"role": role, "id": "offline"}, at or next_at()
            if event_type in ledger_core.REGISTRATION_EVENTS:
                return fixture_append(store, event_type, actor, obj, payload, at=at, cause_seq=cause_seq)
            return store.append(event_type, actor, obj, payload, at=at, cause_seq=cause_seq)

        fence = chr(96) * 3
        # 1. PRD + registry
        all_reqs = ["REQ-169", *extra_reqs]
        prd_block = {
            "schema": "codist/prd@2",
            "prd_id": "PRD-0001",
            "revision": 40,
            "title": "Fixture PRD",
            "goal": "Test L4",
            "requirements": [{"req_id": rid, "statement": f"Req {rid}", "acceptance": ["AC-195"]} for rid in all_reqs],
            "acceptance": [{"ac_id": "AC-195", "criterion": "c2", "verify": {"kind": "command", "cmd": "{python} -V", "expect_exit": 0}}],
            "undecided": [],
        }
        prd_digest = prd_hash(prd_block)
        (root / "prd").mkdir(parents=True, exist_ok=True)
        (root / "prd" / "PRD-0001.md").write_text(
            f"{fence}codist-prd\n{json.dumps(prd_block)}\n{fence}\n", encoding="utf-8",
        )
        (root / "prd" / "REGISTRY.json").write_text(
            json.dumps({"entries": [{"prd_id": "PRD-0001", "revision": 40, "prd_hash": prd_digest}]}),
            encoding="utf-8",
        )
        add("prd.registered", {
            "prd_id": "PRD-0001", "revision": 40, "prd_hash": prd_digest,
            "digest": prd_digest, "title": "Fixture PRD",
            "req_count": len(all_reqs), "ac_count": 1,
            "confirmed_by": "operator", "confirmed_at": "2026-01-01T00:00:00Z",
        }, obj={"kind": "prd", "id": "PRD-0001", "rev": 40}, role="validator")

        # 2. ARCH + snapshot
        arch_block = {
            "schema": "codist/arch@4",
            "arch_id": "ARCH-0001",
            "revision": 44,
            "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
            "layers": [
                {"id": "domain", "role": "domain", "definition": "d", "depends_on": [], "rejects": ["io"]},
                {"id": "service", "role": "service", "definition": "s", "depends_on": ["domain"], "rejects": ["cli"]},
                {"id": "cli", "role": "delivery", "definition": "c", "depends_on": ["service", "domain"], "rejects": ["x"]},
            ],
            "components": [{"id": "ledger", "req_refs": all_reqs, "rejects": ["bad"]}],
            "modules": [
                {"id": "ledger_close", "component": "ledger", "layer": "service", "status": "planned"},
                {"id": "ledger_view", "component": "ledger", "layer": "service", "status": "existing"},
                {"id": "ledger", "component": "ledger", "layer": "cli", "status": "existing"},
            ],
        }
        a_digest = arch_digest(arch_block)
        arch_md = f"{fence}codist-arch\n{json.dumps(arch_block)}\n{fence}\n"
        (root / "arch" / "snapshots").mkdir(parents=True, exist_ok=True)
        (root / "arch" / "ARCH-0001.md").write_text(arch_md, encoding="utf-8")
        snap_path = root / "arch" / "snapshots" / "ARCH-0001.rev44.md"
        snap_path.write_text(arch_md, encoding="utf-8")
        add("arch.registered", {
            "arch_id": "ARCH-0001", "revision": 44, "arch_hash": a_digest,
            "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
            "component_count": 1,
            "snapshot": {"path": "arch/snapshots/ARCH-0001.rev44.md", "sha256": sha256_hex(snap_path.read_bytes())},
        }, obj={"kind": "arch", "id": "ARCH-0001", "rev": 44}, role="validator")

        # 3. Milestones plan + confirmation + M8 closed
        plan = {
            "schema": "codist/plan-milestones@2",
            "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
            "arch": {"id": "ARCH-0001", "rev": 44, "hash": a_digest},
            "milestones": [{"id": "M8", "after": []}, {"id": "M9", "after": ["M8"]}, {"id": "M10", "after": ["M9"]}],
            "requirement_milestone": {rid: "M9" for rid in all_reqs},
        }
        (root / "docs").mkdir(parents=True, exist_ok=True)
        (root / "docs" / "plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
        add("milestones.confirmed", {
            "prd_id": "PRD-0001", "prd_rev": 40,
            "milestone_count": 3, "requirement_count": len(all_reqs),
            "arch": plan["arch"], "plan_digest": content_hash(plan),
        }, obj={"kind": "milestone", "id": "PLAN", "rev": 1}, role="validator")
        add("milestone.closed", {
            "milestone_id": "M8", "evidence_digest": "1" * 64,
        }, obj={"kind": "milestone", "id": "M8"}, role="validator")

        # 4. Drawing DRW-0001 (M9)
        drawing = {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-0001",
            "revision": 1,
            "milestone": "M9",
            "prd": {"id": "PRD-0001", "rev": 40, "hash": prd_digest},
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 44, "hash": a_digest},
                "modules": [
                    {"id": "ledger_close", "layer": "service", "path_prefix": "src/codist/ledger_close.py"},
                ],
                "forbidden_edges": [],
            },
            "tasks": [
                {
                    "task_id": "T01", "title": "Core work", "kind": "build",
                    "steps": [{"n": 1, "run": {"id": "C-01", "cmd": "{python} -V", "expect_exit": 0}}],
                    "done_when": {"evidence": ["C-01"]},
                    "traces": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
                    "declarations": {"authority_of": ["ledger_close#CloseDebtLedger"], "created": [], "modified": []},
                    "deliverables": [],
                },
                {
                    "task_id": "T02", "title": "Deferred with resume_after", "kind": "build",
                    "steps": [], "done_when": {"evidence": []},
                    "traces": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
                    "declarations": {"authority_of": [], "created": [], "modified": []},
                    "deliverables": [],
                },
                {
                    "task_id": "T03", "title": "Superseded task", "kind": "build",
                    "steps": [], "done_when": {"evidence": []},
                    "traces": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
                    "declarations": {"authority_of": [], "created": [], "modified": []},
                    "deliverables": [],
                },
                {
                    "task_id": "T04", "title": "Resumed task", "kind": "build",
                    "steps": [], "done_when": {"evidence": []},
                    "traces": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
                    "declarations": {"authority_of": [], "created": [], "modified": []},
                    "deliverables": [],
                },
                {
                    "task_id": "T05", "title": "Deferred without resume_after", "kind": "build",
                    "steps": [], "done_when": {"evidence": []},
                    "traces": {"req_refs": ["REQ-169"], "ac_refs": ["AC-195"]},
                    "declarations": {"authority_of": [], "created": [], "modified": []},
                    "deliverables": [],
                },
            ],
            "forbidden": ["ledger/**"],
        }
        drw_hash = drawing_hash(drawing)
        (root / "drawings").mkdir(parents=True, exist_ok=True)
        (root / "drawings" / "DRW-0001.md").write_text(
            f"{fence}codist-drawing\n{json.dumps(drawing)}\n{fence}\n", encoding="utf-8",
        )
        drw_json = root / "drawings" / "DRW-0001.rev1.json"
        drw_json_bytes = canonical_bytes(drawing | {"drawing_hash": drw_hash})
        drw_json.write_bytes(drw_json_bytes)
        (root / "drawings" / "REGISTRY.json").write_text(
            json.dumps({"entries": [{
                "drawing_id": "DRW-0001", "revision": 1, "milestone": "M9",
                "drawing_hash": drw_hash, "json_hash": sha256_hex(drw_json_bytes),
                "path": "drawings/DRW-0001.rev1.json",
            }]}),
            encoding="utf-8",
        )
        drw_obj = {"kind": "drawing", "id": "DRW-0001", "rev": 1}
        add("drawing.validated", {
            "drawing_id": "DRW-0001", "revision": 1, "prd": drawing["prd"],
            "drawing_hash": drw_hash, "json_hash": sha256_hex(drw_json_bytes),
            "task_ids": ["T01", "T02", "T03", "T04", "T05"], "milestone": "M9",
        }, obj=drw_obj, role="validator")
        add("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 1}}, obj=drw_obj)

        # Event-referenced archive receipt/prompt/excerpt/review files that L4 must NEVER open (P2-13)
        prompt_rel = "dispatch/DRW-0001/T01/D-901-prompt.md"
        receipt_rel = "dispatch/DRW-0001/T01/D-901-receipt.json"
        excerpt_rel = "dispatch/DRW-0001/T01/D-901-excerpt.log"
        review_rel = "reviews/REV-901.json"
        archive_paths: set[Path] = set()
        for rel, body in (
            (prompt_rel, "SECRET_L4_PROMPT_BODY"),
            (receipt_rel, '{"secret":"SECRET_L4_ARCHIVE_BODY"}'),
            (excerpt_rel, "SECRET_L4_EXCERPT_BODY"),
            (review_rel, '{"secret":"SECRET_L4_REVIEW_BODY"}'),
        ):
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(body, encoding="utf-8")
            archive_paths.add(p)

        # Task + dispatch + review events referencing the archive files
        add("task.activated", {"task_id": "T01", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T01"})
        spec = dispatch_api.DispatchSpec(
            "D-901", "worker", "DRW-0001/T01", dispatch_api.Runner("fake", "offline", "fixture"),
            10, prompt_rel, "d" * 64, stage="build", drawing_id="DRW-0001", drawing_revision=1,
        )
        add("dispatch.requested", dispatch_api.requested_payload(spec) | {"task_id": "T01"}, obj={"kind": "dispatch", "id": "D-901"})
        add("dispatch.started", {"dispatch_id": "D-901", "prompt_sha256": "e" * 64}, obj={"kind": "dispatch", "id": "D-901"})
        add("dispatch.ended", {
            "dispatch_id": "D-901", "outcome": "returned", "exit_code": 0, "error_class": None,
            "excerpt": {"path": excerpt_rel, "sha256": "f" * 64}, "tier": None, "blocked_code": None,
            "receipt": receipt_rel, "review": review_rel, "task_id": "T01",
        }, obj={"kind": "dispatch", "id": "D-901"})
        add("review.requested", {
            "review_id": "REV-901", "dispatch_id": "D-901", "package": {"path": prompt_rel},
            "channels": ["offline"], "rubric": "code", "checklist": {}, "task_id": "T01",
        }, obj={"kind": "review", "id": "REV-901"})
        add("review.received", {
            "review_id": "REV-901", "dispatch_id": "D-901", "verdict": "pass",
            "counts": {"p0": 0, "p1": 0, "p2": 0}, "findings": [],
            "report": {"path": review_rel, "sha256": "1" * 64},
        }, obj={"kind": "review", "id": "REV-901"}, role="reviewer")
        if rotate_mid:
            self.assertTrue(store.rotate())

        if close_stage:
            add("task.accepted", {"task_id": "T01", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T01"})
            skip_t02 = add("task.skipped", {
                "task_id": "T02", "drawing_id": "DRW-0001", "kind": "deferred",
                "resume_after": "T01", "reason": "wait for T01", "capability_ref": "offline",
            }, obj={"kind": "task", "id": "DRW-0001/T02"})
            add("task.skipped", {
                "task_id": "T03", "drawing_id": "DRW-0001", "kind": "superseded",
                "superseded_by": "T01", "reason": "merged into T01", "capability_ref": "offline",
            }, obj={"kind": "task", "id": "DRW-0001/T03"})
            add("task.skipped", {
                "task_id": "T04", "drawing_id": "DRW-0001", "kind": "deferred",
                "reason": "brief pause", "capability_ref": "offline",
            }, obj={"kind": "task", "id": "DRW-0001/T04"})
            add("task.resumed", {
                "task_id": "T04", "drawing_id": "DRW-0001", "reason": "resumed", "capability_ref": "offline",
            }, obj={"kind": "task", "id": "DRW-0001/T04"})
            add("task.accepted", {"task_id": "T04", "drawing_id": "DRW-0001"}, obj={"kind": "task", "id": "DRW-0001/T04"})
            add("task.skipped", {
                "task_id": "T05", "drawing_id": "DRW-0001", "kind": "deferred",
                "reason": "deferred without resume_after", "capability_ref": "offline",
            }, obj={"kind": "task", "id": "DRW-0001/T05"})
            if close_drawing:
                add("drawing.closed", {
                    "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drw_hash,
                    "reason": "all tasks terminal", "capability_ref": "offline", "scope": [], "handover": [],
                }, obj=drw_obj, role="validator")
        else:
            skip_t02 = None

        # 5. All 6 managed debt tables
        (root / "reviews").mkdir(parents=True, exist_ok=True)
        p2_path = root / "reviews" / "P2-DEBT.json"
        p2_path.write_text(json.dumps({
            "schema": "codist/p2-debt@1",
            "items": [
                {
                    "id": "P1-OPEN-0", "severity": "p1", "status": "open",
                    "owner": "worker", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "open p1 blocking closure",
                },
                {
                    "id": "P2-OPEN-1", "severity": "p2", "status": "open",
                    "owner": "worker", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "open p2 blocking closure",
                },
                {
                    "id": "P2-EXP-2", "severity": "p2", "status": "waived",
                    "owner": "worker", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "expired p2 waiver",
                    "waiver": {"authorization": "operator@2026-01-01:short", "expires_at": "2026-01-01T12:00:00Z"},
                },
                {
                    "id": "P2-WAIVED-OK", "severity": "p2", "status": "waived",
                    "owner": "worker", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "active waiver",
                    "waiver": {"authorization": "operator@2026-01-01:valid", "expires_at": "2026-01-10T00:00:00Z"},
                },
                {
                    "id": "P2-CLOSED", "severity": "p2", "status": "closed",
                    "owner": "worker", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "already fixed",
                },
                {
                    "id": "P3-DATED-1", "severity": "p3", "status": "debt",
                    "owner": "supervisor", "due": "2026-01-01",
                    "artifact": "drawings/DRW-0001.md", "summary": "dated p3 debt item",
                },
                {
                    "id": "P3-CLOSED", "severity": "p3", "status": "closed",
                    "owner": "supervisor", "due": "2026-01-10",
                    "artifact": "drawings/DRW-0001.md", "summary": "closed p3",
                },
            ],
        }), encoding="utf-8")

        layers_path = root / "arch" / "layers-allowlist.json"
        layers_path.write_text(json.dumps([
            {"from": "domain_a", "to": "io_b", "owner": "supervisor", "due": "M9@2026-12-31", "reason": "anchors M9"},
            {"from": "domain_c", "to": "io_d", "owner": "supervisor", "due": "M10@2026-12-31", "reason": "future M10"},
        ]), encoding="utf-8")

        clock_path = root / "arch" / "clock-allowlist.json"
        clock_path.write_text(json.dumps([
            {"path": "src/codist/demo.py", "line": 12, "owner": "supervisor", "due": "M10@2026-01-01", "reason": "date overdue"},
        ]), encoding="utf-8")

        ratchet_path = root / "arch" / "ratchet.json"
        ratchet_path.write_text(json.dumps({
            "src/codist/old_big.py": {"lines": 450, "owner": "supervisor", "due": "M8@2026-12-31"},
            "src/codist/grandfathered.py": {"lines": 420, "owner": "supervisor"},
        }), encoding="utf-8")

        ph_path = root / "reviews" / "PRD-0001.rev40.placeholder.json"
        ph_path.write_text(json.dumps({
            "schema": "codist/placeholder@1",
            "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 40, "hash": prd_digest},
            "reason": "offline review pending",
            "expires_at": "2026-12-31T00:00:00Z",
            "owner": "supervisor",
        }), encoding="utf-8")
        ev_note = root / "reviews" / "arch-evidence.md"
        ev_note.write_text("arch evidence\n", encoding="utf-8")
        review_debt_path = root / "reviews" / "REVIEW-DEBT.json"
        review_debt_path.write_text(json.dumps({
            "schema": "codist/review-debt@1",
            "owner": "supervisor",
            "updated_at": "2026-01-01T00:00:00Z",
            "items": [
                {
                    "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 40, "hash": prd_digest},
                    "status": "placeholder", "owner": "supervisor", "due": "2026-02-01",
                    "target_milestone": "M9", "reason": "reviews/PRD-0001.rev40.placeholder.json",
                },
                {
                    "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 44, "hash": a_digest},
                    "status": "unreviewed", "owner": "supervisor", "due": "2026-02-01",
                    "target_milestone": "M9", "reason": "see reviews/arch-evidence.md",
                },
                {
                    "artifact": {"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": drw_hash},
                    "status": "reviewed", "owner": "supervisor", "due": "2026-02-01",
                    "target_milestone": "M9", "reason": "unconsumed retro without @2 record",
                },
            ],
        }), encoding="utf-8")

        run_debt_path = root / "drawings" / "RUN-DEBT.json"
        run_debt_path.write_text(json.dumps({
            "schema": "codist/run-debt@1",
            "owner": "supervisor",
            "due": "2026-01-01",
            "items": [{
                "drawing": "DRW-0001", "rev": 1, "task": "T01", "run": "C-01",
                "expected": "X-01", "cmd": "{python} -V",
                "reason": "legacy command", "target_milestone": "M9",
            }],
        }), encoding="utf-8")

        teaching_path = root / "docs" / "teaching" / "M9.json"
        teaching_path.parent.mkdir(parents=True, exist_ok=True)
        teaching_path.write_text(json.dumps({
            "schema": "codist/teaching@1",
            "milestone": "M9",
            "zero_hits": False,
            "increments": [],
            "debt": [
                {"id": "TEACH-M9-1", "owner": "supervisor", "due": "2026-01-15", "status": "open", "reason": "pending teaching doc"},
                {"id": "TEACH-M9-DONE", "owner": "supervisor", "due": "2026-01-15", "status": "closed", "reason": "done"},
            ],
        }), encoding="utf-8")

        # Worker channel config for M8 dispatch verification
        agents_cfg = root / ".codist" / "agents.json"
        agents_cfg.parent.mkdir(parents=True, exist_ok=True)
        agents_cfg.write_text(json.dumps({
            "worker": {
                "code": [{
                    "channel": "fake", "provider": "fake", "model": "fake", "effort": "high",
                    "project": "current", "timeout_s": 30, "priority": 1,
                }],
            },
        }), encoding="utf-8")

        debt_files = {
            p2_path, layers_path, clock_path, ratchet_path,
            review_debt_path, run_debt_path, teaching_path,
        }
        return {
            "root": root, "store": store, "add": add, "skip_t02": skip_t02,
            "archive_paths": archive_paths, "debt_files": debt_files,
            "drawing": drawing, "prd_digest": prd_digest, "arch_digest": a_digest,
            "paths": {
                "p2": p2_path, "layers": layers_path, "clock": clock_path,
                "ratchet": ratchet_path, "review_debt": review_debt_path,
                "run_debt": run_debt_path, "teaching": teaching_path,
                "plan": root / "docs" / "plan.milestones.json",
            },
        }

    def test_close_projection_no_self_waiver(self) -> None:
        # 1. stage=close fixture with all 7 categories of debt/deferred
        fx = self._make_close_workspace(close_stage=True)
        close_root = fx["root"]
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(close_root)), "close")

        before_files = {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()}
        # Prove CLI production path executes CloseDebtProjection -> CloseDebtLedger (P2-12)
        wiring_hits: list[str] = []
        real_render = ledger_view.CloseDebtProjection.render
        real_build_events = ledger_close.CloseDebtLedger.build_from_events

        def spy_render(inst, verified, events, *, now, stage=None):
            wiring_hits.append("CloseDebtProjection.render")
            return real_render(inst, verified, events, now=now, stage=stage)

        def spy_build_events(inst, verified, events, *, now, stage=None):
            wiring_hits.append("CloseDebtLedger.build_from_events")
            return real_build_events(inst, verified, events, now=now, stage=stage)

        with (
            patch.object(ledger_view.CloseDebtProjection, "render", spy_render),
            patch.object(ledger_close.CloseDebtLedger, "build_from_events", spy_build_events),
        ):
            code, raw, err = self._run_inprocess_at(
                close_root,
                ["view", "--root", str(close_root), "--tier", "4"],
                now=NOW,
                forbidden_paths=fx["archive_paths"],
            )
        self.assertEqual(code, 0, f"view --tier 4 in stage=close failed: {err}")
        self.assertEqual(wiring_hits, ["CloseDebtProjection.render", "CloseDebtLedger.build_from_events"])
        for secret in (b"SECRET_L4_ARCHIVE_BODY", b"SECRET_L4_PROMPT_BODY", b"SECRET_L4_EXCERPT_BODY", b"SECRET_L4_REVIEW_BODY"):
            self.assertNotIn(secret, raw)
        data = json.loads(raw)
        self.assertEqual(data["tier"], 4)
        self.assertEqual(data["stage"], "close")
        self.assertEqual(data["milestone"], "M9")
        self.assertTrue(data["p2_blocks_closure"])

        debts = data["debts"]
        # P2-9: blocking P1 preserved with original severity alongside open/expired-waiver P2
        self.assertEqual(
            [(item["id"], item["severity"]) for item in debts["p2_review"]],
            [("P1-OPEN-0", "p1"), ("P2-EXP-2", "p2"), ("P2-OPEN-1", "p2")],
        )
        self.assertEqual([item["id"] for item in debts["dated_p3"]], ["P3-DATED-1"])
        self.assertTrue(debts["dated_p3"][0]["overdue"])
        self.assertEqual(
            {(item["table"], item["due"]) for item in debts["arch_due"]},
            {("layers", "M9@2026-12-31"), ("clock", "M10@2026-01-01"), ("ratchet", "M8@2026-12-31")},
        )
        self.assertEqual(
            {(item["artifact"]["kind"], item["artifact"]["id"], item["status"]) for item in debts["review_debt"]},
            {("prd", "PRD-0001", "placeholder"), ("arch", "ARCH-0001", "unreviewed"), ("drawing", "DRW-0001", "reviewed")},
        )
        self.assertEqual(
            [(item["drawing"], item["task"], item["run"], item["expired"]) for item in debts["run_debt"]],
            [("DRW-0001", "T01", "C-01", True)],
        )
        self.assertEqual([item["id"] for item in debts["teaching_debt"]], ["TEACH-M9-1"])
        # Both deferred with resume_after (T02) and without resume_after (T05) appear; superseded (T03) & resumed (T04) do not
        self.assertEqual(
            [(item["drawing_id"], item["task_id"], item["ready_to_resume"]) for item in debts["unresumed_deferred"]],
            [("DRW-0001", "T02", True), ("DRW-0001", "T05", False)],
        )
        self.assertEqual(data["counts"]["total"], sum(len(v) for v in debts.values()))

        # Read-only: zero files modified or created
        after_files = {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()}
        self.assertEqual(after_files, before_files)

        # P2-10: same instant in UTC vs Asia/Shanghai yields byte-for-byte identical L4 output
        same_utc = datetime.fromisoformat("2026-01-01T16:30:00Z")
        same_sh = datetime.fromisoformat("2026-01-02T00:30:00+08:00")
        self.assertEqual(
            ledger_view.build_tier(close_root, 4, now=same_utc),
            ledger_view.build_tier(close_root, 4, now=same_sh),
        )

        # Cacheless rebuild parity + verify HEAD.json is NOT recreated (P2-13)
        fx["store"].head_path.unlink()
        code_nc, raw_nc, err_nc = self._run_inprocess_at(
            close_root,
            ["view", "--root", str(close_root), "--tier", "4"],
            now=NOW,
            forbidden_paths=fx["archive_paths"],
        )
        self.assertEqual(code_nc, 0, err_nc)
        self.assertEqual(raw_nc, raw)
        self.assertFalse(fx["store"].head_path.exists(), "L4 rebuild must not recreate HEAD.json")

        # P1-4: future drawing registration (at > NOW) must NOT perturb historical L4 at NOW
        future_drw = fx["drawing"] | {"drawing_id": "DRW-9999", "milestone": "M10"}
        (close_root / "drawings" / "DRW-9999.md").write_text(
            f"```codist-drawing\n{json.dumps(future_drw)}\n```\n", encoding="utf-8",
        )
        fx["add"]("drawing.validated", {
            "drawing_id": "DRW-9999", "revision": 1, "prd": future_drw["prd"],
            "drawing_hash": drawing_hash(future_drw), "json_hash": "9" * 64,
            "task_ids": ["T01"], "milestone": "M10",
        }, obj={"kind": "drawing", "id": "DRW-9999", "rev": 1}, role="validator", at=FUTURE_AT)
        self.assertEqual(ledger_view.build_tier(close_root, 4, now=NOW), raw)

        # P1-5 & P2-8: stale rev1 task.accepted cannot erase rev2 deferred; tampered archive cannot hide deferred
        rev_fx = self._make_close_workspace(close_stage=True)
        rev_root = rev_fx["root"]
        drw2 = rev_fx["drawing"] | {"revision": 2}
        drw2_hash = drawing_hash(drw2)
        (rev_root / "drawings" / "DRW-0001.md").write_text(
            f"```codist-drawing\n{json.dumps(drw2)}\n```\n", encoding="utf-8",
        )
        # Tampered archive for rev1 claiming milestone=M8 (closed) must be rejected by hash check
        arch_dir = rev_root / "drawings" / "archive"
        arch_dir.mkdir(parents=True, exist_ok=True)
        tampered_rev1 = rev_fx["drawing"] | {"milestone": "M8"}
        (arch_dir / "DRW-0001.rev1.md").write_text(
            f"```codist-drawing\n{json.dumps(tampered_rev1)}\n```\n", encoding="utf-8",
        )
        rev_fx["add"]("drawing.reopened", {
            "drawing_id": "DRW-0001", "revision": 1, "reason": "amend",
            "approved_by": "operator", "capability_ref": "offline", "scope": [],
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 1})
        rev_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0001", "revision": 2, "prd": drw2["prd"],
            "drawing_hash": drw2_hash, "json_hash": "7" * 64,
            "task_ids": ["T01", "T02", "T03", "T04", "T05"], "milestone": "M9",
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 2}, role="validator")
        rev_fx["add"]("drawing.activated", {"drawing": {"id": "DRW-0001", "rev": 2}},
                      obj={"kind": "drawing", "id": "DRW-0001", "rev": 2})
        for tid in ("T01", "T03", "T04", "T05"):
            rev_fx["add"]("task.accepted", {"task_id": tid, "drawing_id": "DRW-0001"},
                          obj={"kind": "task", "id": f"DRW-0001/{tid}", "rev": 2})
        rev_fx["add"]("task.skipped", {
            "task_id": "T02", "drawing_id": "DRW-0001", "kind": "deferred",
            "reason": "still deferred in rev2", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 2})
        # Late rev1 acceptance and late rev1 skipped(superseded/deferred) must NOT erase or overwrite rev2 deferred T02
        rev_fx["add"]("task.accepted", {"task_id": "T02", "drawing_id": "DRW-0001"},
                      obj={"kind": "task", "id": "DRW-0001/T02", "rev": 1})
        rev_fx["add"]("task.skipped", {
            "task_id": "T02", "drawing_id": "DRW-0001", "kind": "superseded",
            "superseded_by": "T01", "reason": "late rev1 superseded", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 1})
        rev_fx["add"]("task.skipped", {
            "task_id": "T02", "drawing_id": "DRW-0001", "kind": "deferred",
            "reason": "late rev1 deferred", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 1})
        # R3-P1-3 & R3-P2-6: late rev1 deferred cannot resurrect rev2-accepted T05, nor attach rev1 resume_hint to rev2 T02
        rev_fx["add"]("task.skipped", {
            "task_id": "T05", "drawing_id": "DRW-0001", "kind": "deferred",
            "reason": "late rev1 resurrect attempt", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T05", "rev": 1})
        rev_fx["add"]("task.skipped", {
            "task_id": "T02", "drawing_id": "DRW-0001", "kind": "deferred", "resume_after": "T01",
            "reason": "late rev1 deferred with resume_after", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0001/T02", "rev": 1})
        rev_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0001", "revision": 2, "drawing_hash": drw2_hash,
            "reason": "rev2 closed", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 2}, role="validator")
        # Include rev2 + milestones PLAN in REVIEW-DEBT (R2-P2-3 & R3-P1-2)
        def make_at2(kind: str, aid: str, rev: int, raw_bytes: bytes, path_str: str,
                     *, sha_override: str | None = None, tasks: list[str] | None = None,
                     req_refs: list[str] | None = None, ac_refs: list[str] | None = None) -> dict:
            from codist import review_schema
            rep = {
                "schema": "codist/review@2", "type": kind, "mode": "baseline", "stage": "已完工",
                "input": {
                    "artifact": {
                        "kind": kind, "id": aid, "rev": rev, "label": f"{aid} rev{rev}",
                        "sha256": sha_override or sha256_hex(raw_bytes),
                        "bytes_len": len(raw_bytes), "path": path_str,
                    },
                    "pins": [], "rubric": review_schema.RUBRIC,
                    "materials": {"artifact": sha256_hex(raw_bytes)},
                },
                "coverage": {"anchors": [], "req_refs": req_refs or [], "ac_refs": ac_refs or [], "tasks": tasks or []},
                "findings": [], "exits": [], "conclusion": "pass",
                "reviewer": {"by": "offline-reviewer", "role": "reviewer", "independence_declared": True},
                "at": "2026-01-01T00:00:00Z", "brief": "offline fixture review",
            }
            self.assertEqual(review_schema.validate_report(rep)[0], [])
            return rep
        plan_bytes = rev_fx["paths"]["plan"].read_bytes()
        bad_plan_at2 = make_at2("milestones", "PLAN", 1, plan_bytes, "docs/plan.milestones.json", sha_override="0" * 64)
        (rev_root / "reviews" / "PLAN.rev1.review.json").write_text(json.dumps(bad_plan_at2), encoding="utf-8")
        rd = json.loads(rev_fx["paths"]["review_debt"].read_text(encoding="utf-8"))
        rd["items"].append({
            "artifact": {"kind": "drawing", "id": "DRW-0001", "rev": 2, "hash": drw2_hash},
            "status": "unreviewed", "owner": "supervisor", "due": "2026-02-01",
            "target_milestone": "M9", "reason": "see reviews/arch-evidence.md",
        })
        rd["items"].append({
            "artifact": {"kind": "milestones", "id": "PLAN", "rev": 1, "hash": "1" * 64},
            "status": "reviewed", "owner": "supervisor", "due": "2026-02-01",
            "target_milestone": "M9", "reason": "bad sha256 plan review must stay unconsumed",
        })
        rev_fx["paths"]["review_debt"].write_text(json.dumps(rd), encoding="utf-8")
        rev_data = ledger_close.CloseDebtLedger(rev_root).project(now=NOW)
        self.assertEqual(
            [(item["drawing_id"], item["revision"], item["task_id"], item["ready_to_resume"]) for item in rev_data["debts"]["unresumed_deferred"]],
            [("DRW-0001", 2, "T02", False)],
        )
        self.assertIn(("milestones", "PLAN", True), {
            (i["artifact"]["kind"], i["artifact"]["id"], i["unconsumed"]) for i in rev_data["debts"]["review_debt"]
        })

        # R2-P2-1 & R3-P2-7: archive fallback on rev1 working drift; tampered rev1 archive MUST be read (working copy is rev2) and cannot hide rev1 deferred
        arch_fx = self._make_close_workspace(close_stage=True)
        arch_root = arch_fx["root"]
        drw_arch_dir = arch_root / "drawings" / "archive"
        drw_arch_dir.mkdir(parents=True, exist_ok=True)
        authentic_rev1_bytes = (arch_root / "drawings" / "DRW-0001.md").read_bytes()
        (drw_arch_dir / "DRW-0001.rev1.md").write_bytes(authentic_rev1_bytes)
        # Valid @2 review for DRW-0001 rev1 matching authentic rev1 bytes -> consumed even after working copy drifts (R3-P2-5)
        good_at2 = make_at2(
            "drawing", "DRW-0001", 1, authentic_rev1_bytes, "drawings/DRW-0001.md",
            tasks=["T01", "T02", "T03", "T04", "T05"], req_refs=["REQ-169"], ac_refs=["AC-195"],
        )
        (arch_root / "reviews" / "DRW-0001.rev1.review.json").write_text(json.dumps(good_at2), encoding="utf-8")
        mutated_drw = arch_fx["drawing"] | {"forbidden": ["mutated/**"]}
        (arch_root / "drawings" / "DRW-0001.md").write_text(
            f"```codist-drawing\n{json.dumps(mutated_drw)}\n```\n", encoding="utf-8",
        )
        arch_proj = ledger_close.CloseDebtLedger(arch_root).project(now=NOW)
        self.assertEqual(arch_proj["milestone"], "M9")
        self.assertNotIn(("drawing", "DRW-0001"), {(i["artifact"]["kind"], i["artifact"]["id"]) for i in arch_proj["debts"]["review_debt"]})

        # R3-P2-7: DRW-0002 rev1 has NO milestone on reg, T02 deferred in rev1; working md is rev2 so rev1 lookup MUST hit tampered archive (claiming M8)
        nom_fx = self._make_close_workspace(close_stage=True)
        nom_root = nom_fx["root"]
        nom_drw1 = nom_fx["drawing"] | {"drawing_id": "DRW-0002", "tasks": [nom_fx["drawing"]["tasks"][0], nom_fx["drawing"]["tasks"][1]]}
        nom_hash1 = drawing_hash(nom_drw1)
        nom_drw2 = nom_drw1 | {"revision": 2, "tasks": [nom_fx["drawing"]["tasks"][0]]}
        nom_hash2 = drawing_hash(nom_drw2)
        nom_arch = nom_root / "drawings" / "archive"
        nom_arch.mkdir(parents=True, exist_ok=True)
        (nom_root / "drawings" / "DRW-0002.md").write_text(f"```codist-drawing\n{json.dumps(nom_drw2)}\n```\n", encoding="utf-8")
        (nom_arch / "DRW-0002.rev1.md").write_text(
            f"```codist-drawing\n{json.dumps(nom_drw1 | {'milestone': 'M8'})}\n```\n", encoding="utf-8",
        )
        nom_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": nom_drw1["prd"],
            "drawing_hash": nom_hash1, "json_hash": "8" * 64, "task_ids": ["T01", "T02"],
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")
        nom_fx["add"]("task.skipped", {
            "task_id": "T02", "drawing_id": "DRW-0002", "kind": "deferred",
            "reason": "no milestone on reg", "capability_ref": "offline",
        }, obj={"kind": "task", "id": "DRW-0002/T02", "rev": 1})
        nom_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 2, "prd": nom_drw2["prd"],
            "drawing_hash": nom_hash2, "json_hash": "9" * 64, "task_ids": ["T01"], "milestone": "M9",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 2}, role="validator")
        nom_fx["add"]("task.accepted", {"task_id": "T01", "drawing_id": "DRW-0002"},
                      obj={"kind": "task", "id": "DRW-0002/T01", "rev": 2})
        nom_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0002", "revision": 2, "drawing_hash": nom_hash2,
            "reason": "closed rev2", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 2}, role="validator")
        rd_nom = json.loads(nom_fx["paths"]["review_debt"].read_text(encoding="utf-8"))
        rd_nom["items"].append({
            "artifact": {"kind": "drawing", "id": "DRW-0002", "rev": 2, "hash": nom_hash2},
            "status": "unreviewed", "owner": "supervisor", "due": "2026-02-01",
            "target_milestone": "M9", "reason": "see reviews/arch-evidence.md",
        })
        nom_fx["paths"]["review_debt"].write_text(json.dumps(rd_nom), encoding="utf-8")
        nom_proj = ledger_close.CloseDebtLedger(nom_root).project(now=NOW)
        self.assertIn(("DRW-0002", 1, "T02"), [
            (i["drawing_id"], i["revision"], i["task_id"]) for i in nom_proj["debts"]["unresumed_deferred"]
        ])

        # R2-P1-5 & R3-P2-8: schema-valid @2 report with ONLY wrong byte sha256 stays unconsumed even after future rev2 bump
        hist_fx = self._make_close_workspace(close_stage=True)
        hist_root = hist_fx["root"]
        hist_arch = hist_root / "drawings" / "archive"
        hist_arch.mkdir(parents=True, exist_ok=True)
        rev1_raw = (hist_root / "drawings" / "DRW-0001.md").read_bytes()
        (hist_arch / "DRW-0001.rev1.md").write_bytes(rev1_raw)
        # First verify schema-valid @2 with matching sha256 IS consumed (isolating sha256 check)
        good_hist = make_at2(
            "drawing", "DRW-0001", 1, rev1_raw, "drawings/DRW-0001.md",
            tasks=["T01", "T02", "T03", "T04", "T05"], req_refs=["REQ-169"], ac_refs=["AC-195"],
        )
        (hist_root / "reviews" / "DRW-0001.rev1.review.json").write_text(json.dumps(good_hist), encoding="utf-8")
        self.assertNotIn(("drawing", "DRW-0001"), {
            (i["artifact"]["kind"], i["artifact"]["id"]) for i in ledger_close.CloseDebtLedger(hist_root).project(now=NOW)["debts"]["review_debt"]
        })
        # Now change ONLY sha256 -> unconsumed both before and after future rev2 working bump
        bad_at2 = make_at2(
            "drawing", "DRW-0001", 1, rev1_raw, "drawings/DRW-0001.md", sha_override="0" * 64,
            tasks=["T01", "T02", "T03", "T04", "T05"], req_refs=["REQ-169"], ac_refs=["AC-195"],
        )
        (hist_root / "reviews" / "DRW-0001.rev1.review.json").write_text(json.dumps(bad_at2), encoding="utf-8")
        before_bump = ledger_close.CloseDebtLedger(hist_root).project(now=NOW)
        self.assertIn(("drawing", "DRW-0001", True), {
            (i["artifact"]["kind"], i["artifact"]["id"], i["unconsumed"]) for i in before_bump["debts"]["review_debt"]
        })
        future_rev2 = hist_fx["drawing"] | {"revision": 2}
        (hist_root / "drawings" / "DRW-0001.md").write_text(f"```codist-drawing\n{json.dumps(future_rev2)}\n```\n", encoding="utf-8")
        hist_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0001", "revision": 2, "prd": future_rev2["prd"],
            "drawing_hash": drawing_hash(future_rev2), "json_hash": "4" * 64,
            "task_ids": ["T01", "T02", "T03", "T04", "T05"], "milestone": "M9",
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 2}, role="validator", at=FUTURE_AT)
        after_bump = ledger_close.CloseDebtLedger(hist_root).project(now=NOW)
        self.assertIn(("drawing", "DRW-0001", True), {
            (i["artifact"]["kind"], i["artifact"]["id"], i["unconsumed"]) for i in after_bump["debts"]["review_debt"]
        })

        # 2. M8 dispatch path (worker.prepare) must NOT inject L4 or read L4 debt files
        m8_fx = self._make_close_workspace(close_stage=False)
        m8_root = m8_fx["root"]
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(m8_root)), "dispatch")
        seen_tiers: list[int] = []
        real_build_tier = ledger_view.build_tier

        def spy_build_tier(r, tier, *, now, stage=None):
            seen_tiers.append(tier)
            return real_build_tier(r, tier, now=now, stage=stage)

        forbidden_m8 = {
            p.resolve() for k, p in m8_fx["paths"].items()
            if k in {"layers", "clock", "ratchet", "review_debt", "run_debt", "teaching"}
        }
        real_path_open = Path.open

        def guard_m8_open(path_obj: Path, *args, **kwargs):
            self.assertNotIn(path_obj.resolve(), forbidden_m8, f"M8 dispatch must not read L4 file: {path_obj}")
            return real_path_open(path_obj, *args, **kwargs)

        with (
            patch.object(ledger_view, "build_tier", side_effect=spy_build_tier),
            patch.object(Path, "open", guard_m8_open),
        ):
            prepared = worker.prepare(m8_root, lambda: NOW, dispatch_id="D-M8-1", run_id="run-m8-1")
        self.assertTrue(set(seen_tiers) <= {1, 2}, f"M8 worker called forbidden tiers: {seen_tiers}")
        self.assertNotIn(3, seen_tiers)
        self.assertNotIn(4, seen_tiers)
        for leaked in ("TEACH-M9-1", "P2-OPEN-1", "P3-DATED-1", "RUN-DEBT", "REVIEW-DEBT", '"tier":4'):
            self.assertNotIn(leaked, prepared.prompt)

        # 3. Generating L4 or recording a supervisor deferral recommendation MUST NOT self-waive P2
        fx["add"]("escalation.raised", {
            "reason": "p2_deferral_recommendation",
            "object": {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            "detail": "supervisor recommends deferring P2-OPEN-1 and P2-EXP-2 to M10",
            "suggested_action": "defer P2-OPEN-1 and P2-EXP-2 to M10",
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 1}, role="supervisor")
        code_after, raw_after, err_after = self._run_inprocess_at(
            close_root,
            ["view", "--root", str(close_root), "--tier", "4"],
            now=NOW,
            forbidden_paths=fx["archive_paths"],
        )
        self.assertEqual(code_after, 0, err_after)
        self.assertEqual(
            [item["id"] for item in json.loads(raw_after)["debts"]["p2_review"]],
            ["P1-OPEN-0", "P2-EXP-2", "P2-OPEN-1"],
        )

        gate_findings = review_debt.closure_gate(close_root, now=NOW.isoformat())
        gate_codes = {item["code"] for item in gate_findings}
        gate_msgs = "\n".join(item["message"] for item in gate_findings)
        self.assertIn("E_MILESTONE_NOT_READY", gate_codes)
        self.assertIn("P2-OPEN-1", gate_msgs)
        self.assertIn("P2-EXP-2", gate_msgs)

        # Closure CLI itself reports E_MILESTONE_NOT_READY naming P2-OPEN-1 and P2-EXP-2 (P2-13)
        closure_out = io.StringIO()
        closure_err = io.StringIO()
        with redirect_stdout(closure_out), redirect_stderr(closure_err):
            closure_rc = closure.main([
                "check", "--milestone", "M9", "--root", str(close_root),
                "--now", NOW.isoformat(), "--json",
            ])
        self.assertEqual(closure_rc, 2)
        c_stderr = closure_err.getvalue()
        self.assertIn("E_MILESTONE_NOT_READY", c_stderr)
        self.assertIn("P2-OPEN-1", c_stderr)
        self.assertIn("P2-EXP-2", c_stderr)

        # Direct authority symbols produce byte-for-byte identical canonical output
        self.assertEqual(ledger_view.CloseDebtProjection(close_root).build(now=NOW), raw)
        self.assertEqual(ledger_close.CloseDebtLedger(close_root).project_bytes(now=NOW), raw)

    def test_tier4_rejected_outside_close_stage(self) -> None:
        # 1. Active dispatch stage (T01 not terminal) rejects --tier 4 with exit 3 and opens ZERO L4 debt files
        disp_fx = self._make_close_workspace(close_stage=False)
        disp_root = disp_fx["root"]
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(disp_root)), "dispatch")
        before_disp = {p.relative_to(disp_root): p.read_bytes() for p in sorted(disp_root.rglob("*")) if p.is_file()}

        code, raw, err = self._run_inprocess_at(
            disp_root,
            ["view", "--root", str(disp_root), "--tier", "4"],
            now=NOW,
            forbidden_paths=disp_fx["debt_files"],
        )
        self.assertEqual((code, raw), (3, b""), f"expected exit 3 outside close: {err!r}")
        self.assertTrue(err.startswith("E_FIELD_OUT_OF_RANGE:"), err)

        # Even passing explicit stage="close" must NOT forge close on a non-close ledger
        for call in (
            lambda: ledger_view.build_tier(disp_root, 4, now=NOW),
            lambda: ledger_view.build_tier(disp_root, 4, now=NOW, stage="close"),
            lambda: ledger_view.CloseDebtProjection(disp_root).build(now=NOW),
            lambda: ledger_close.CloseDebtLedger(disp_root).project(now=NOW),
            lambda: ledger_close.CloseDebtLedger(disp_root).project(now=NOW, stage="close"),
        ):
            with self.assertRaises(ledger_query.ViewInputError) as rejected:
                call()
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")

        # Subprocess parity for W-03/W-05 negative path
        proc = self._run_cli("view", "--root", str(disp_root), "--tier", "4")
        self.assertEqual((proc.returncode, proc.stdout), (3, b""))
        self.assertTrue(proc.stderr.startswith(b"E_FIELD_OUT_OF_RANGE:"), proc.stderr)
        after_disp = {p.relative_to(disp_root): p.read_bytes() for p in sorted(disp_root.rglob("*")) if p.is_file()}
        self.assertEqual(after_disp, before_disp)

        # 2. P1-1: all tasks terminal but drawing NOT closed, OR missing REQ coverage -> rejected exit 3, zero debt IO
        for label, kwargs in (
            ("unclosed_drawing", {"close_stage": True, "close_drawing": False}),
            ("uncovered_req", {"close_stage": True, "close_drawing": True, "extra_reqs": ("REQ-170",)}),
        ):
            with self.subTest(case=label):
                fx_nc = self._make_close_workspace(**kwargs)
                c_nc, r_nc, e_nc = self._run_inprocess_at(
                    fx_nc["root"], ["view", "--root", str(fx_nc["root"]), "--tier", "4"],
                    now=NOW, forbidden_paths=fx_nc["debt_files"],
                )
                self.assertEqual((c_nc, r_nc), (3, b""), f"{label}: {e_nc!r}")
                self.assertTrue(e_nc.startswith("E_FIELD_OUT_OF_RANGE:"), f"{label}: {e_nc!r}")

        # 3. P1-2: mutating docs/plan.milestones.json without reconfirming is rejected (exit 3, zero debt IO)
        mut_fx = self._make_close_workspace(close_stage=True)
        plan_obj = json.loads(mut_fx["paths"]["plan"].read_text(encoding="utf-8"))
        plan_obj["milestones"] = [{"id": "M8", "after": []}, {"id": "M10", "after": ["M8"]}, {"id": "M9", "after": ["M10"]}]
        mut_fx["paths"]["plan"].write_text(json.dumps(plan_obj), encoding="utf-8")
        c_mut, r_mut, e_mut = self._run_inprocess_at(
            mut_fx["root"], ["view", "--root", str(mut_fx["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=mut_fx["debt_files"],
        )
        self.assertEqual((c_mut, r_mut), (3, b""), e_mut)
        self.assertTrue(e_mut.startswith("E_FIELD_OUT_OF_RANGE:"), e_mut)

        # 4. P1-3: rev1 accepted without drawing.activated/rev cannot satisfy rev2 gate
        rev_gap_fx = self._make_close_workspace(close_stage=False)
        rg_root = rev_gap_fx["root"]
        # Create a fresh unactivated drawing DRW-0002 covering REQ-169 at rev1, accept T01 without rev, then rev2 closed
        rg_drw1 = rev_gap_fx["drawing"] | {"drawing_id": "DRW-0002", "tasks": [rev_gap_fx["drawing"]["tasks"][0]]}
        rg_drw1_h = drawing_hash(rg_drw1)
        rev_gap_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 1, "prd": rg_drw1["prd"],
            "drawing_hash": rg_drw1_h, "json_hash": "5" * 64, "task_ids": ["T01"], "milestone": "M9",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 1}, role="validator")
        rev_gap_fx["add"]("task.accepted", {"task_id": "T01", "drawing_id": "DRW-0002"},
                          obj={"kind": "task", "id": "DRW-0002/T01"})
        rg_drw2 = rg_drw1 | {"revision": 2}
        rg_drw2_h = drawing_hash(rg_drw2)
        (rg_root / "drawings" / "DRW-0002.md").write_text(
            f"```codist-drawing\n{json.dumps(rg_drw2)}\n```\n", encoding="utf-8",
        )
        rev_gap_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0002", "revision": 2, "prd": rg_drw2["prd"],
            "drawing_hash": rg_drw2_h, "json_hash": "6" * 64, "task_ids": ["T01"], "milestone": "M9",
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 2}, role="validator")
        rev_gap_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0002", "revision": 2, "drawing_hash": rg_drw2_h,
            "reason": "closed without rev2 accept", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0002", "rev": 2}, role="validator")
        # Close DRW-0001 cleanly so only DRW-0002 rev2's missing acceptance blocks close
        for tid in ("T01", "T02", "T03", "T04", "T05"):
            rev_gap_fx["add"]("task.accepted", {"task_id": tid, "drawing_id": "DRW-0001"},
                              obj={"kind": "task", "id": f"DRW-0001/{tid}", "rev": 1})
        rev_gap_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(rev_gap_fx["drawing"]),
            "reason": "done", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 1}, role="validator")
        c_rg, r_rg, e_rg = self._run_inprocess_at(
            rg_root, ["view", "--root", str(rg_root), "--tier", "4"],
            now=NOW, forbidden_paths=rev_gap_fx["debt_files"],
        )
        self.assertEqual((c_rg, r_rg), (3, b""), e_rg)
        self.assertTrue(e_rg.startswith("E_FIELD_OUT_OF_RANGE:"), e_rg)

        # 5. Explicit non-close stage parameter on a close workspace is rejected before reading L4 files
        close_fx = self._make_close_workspace(close_stage=True)
        close_root = close_fx["root"]
        real_open = Path.open
        forbidden_close = {p.resolve() for p in close_fx["debt_files"]}

        def no_debt_open(path_obj: Path, *args, **kwargs):
            self.assertNotIn(path_obj.resolve(), forbidden_close, f"must not open {path_obj}")
            return real_open(path_obj, *args, **kwargs)

        with patch.object(Path, "open", no_debt_open):
            with self.assertRaises(ledger_query.ViewInputError) as rejected:
                ledger_view.build_tier(close_root, 4, now=NOW, stage="dispatch")
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 6. Milestone M9 closed (next open milestone M10 is stage=drawing) and all milestones closed (stage=done)
        done_fx = self._make_close_workspace(close_stage=True)
        done_root = done_fx["root"]
        done_fx["add"]("milestone.closed", {
            "milestone_id": "M9", "evidence_digest": "2" * 64,
        }, obj={"kind": "milestone", "id": "M9"}, role="validator")
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(done_root)), "drawing")
        code_drw, raw_drw, err_drw = self._run_inprocess_at(
            done_root, ["view", "--root", str(done_root), "--tier", "4"],
            now=NOW, forbidden_paths=done_fx["debt_files"],
        )
        self.assertEqual((code_drw, raw_drw), (3, b""), err_drw)
        self.assertTrue(err_drw.startswith("E_FIELD_OUT_OF_RANGE:"), err_drw)
        done_fx["add"]("milestone.closed", {
            "milestone_id": "M10", "evidence_digest": "3" * 64,
        }, obj={"kind": "milestone", "id": "M10"}, role="validator")
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(done_root)), "done")
        code_done, raw_done, err_done = self._run_inprocess_at(
            done_root, ["view", "--root", str(done_root), "--tier", "4"],
            now=NOW, forbidden_paths=done_fx["debt_files"],
        )
        self.assertEqual((code_done, raw_done), (3, b""), err_done)
        self.assertTrue(err_done.startswith("E_FIELD_OUT_OF_RANGE:"), err_done)

        # 7. Empty skeleton (stage=prd) rejects --tier 4
        with tempfile.TemporaryDirectory() as empty_dir:
            init_skeleton(Path(empty_dir), "demo")
            code_emp, raw_emp, err_emp = self._run_inprocess_at(
                Path(empty_dir), ["view", "--root", empty_dir, "--tier", "4"], now=NOW,
            )
            self.assertEqual((code_emp, raw_emp), (3, b""), err_emp)
            self.assertTrue(err_emp.startswith("E_FIELD_OUT_OF_RANGE:"), err_emp)

        # 8. Corrupt managed debt tables in stage=close must fail-closed (exit 2, coded error, no silent swallow)
        corrupt_cases = [
            ("p2", b"{not json", "E_REVIEW_DEBT_SHAPE"),
            ("review_debt", b"{not json", "E_REVIEW_DEBT_SHAPE"),
            ("run_debt", b'{"schema":"codist/run-debt@1","owner":"x","due":"bad","items":[]}', "E_RUN_DEBT_MALFORMED"),
            ("layers", b'[{"from":"a","to":"b","owner":"s","due":42,"reason":"int rev"}]', "E_DEBT_DUE_BINDS_REV"),
            ("layers", b'[{"due":"M10@2099-12-31"}]', "E_ARCH_LAYER_IMPORT_INPUT"),
            ("clock", b"{not a list}", "E_ARCH_CLOCK_READ"),
            ("ratchet", b'{"src/codist/x.py":{"lines":450,"owner":"s","due":"not-dual"}}', "E_ARCH_RATCHET"),
            ("ratchet", b'{"src/codist/x.py":{}}', "E_ARCH_RATCHET"),
            ("teaching", b'{"schema":"codist/teaching@1","milestone":"M9","debt":[{"id":"T1","owner":"s","due":"2026-01-15","status":[]}]}', "E_REVIEW_DEBT_SHAPE"),
            ("plan", b"{corrupt plan", "E_TYPE_MISMATCH"),
            ("plan", b'{"milestones":[],"requirement_milestone":{}}', "E_TYPE_MISMATCH"),
        ]
        for key, bad_bytes, expected_code in corrupt_cases:
            with self.subTest(corrupt=key, code=expected_code):
                bad_fx = self._make_close_workspace(close_stage=True)
                bad_fx["paths"][key].write_bytes(bad_bytes)
                c_code, c_raw, c_err = self._run_inprocess_at(
                    bad_fx["root"], ["view", "--root", str(bad_fx["root"]), "--tier", "4"], now=NOW,
                )
                self.assertEqual((c_code, c_raw), (2, b""), f"{key}: err={c_err!r}")
                self.assertTrue(c_err.startswith(f"{expected_code}:"), f"{key}: expected {expected_code}, got {c_err!r}")

        # 9. P1-6: existing non-regular paths (directories) for debt tables must fail-closed, not look empty
        for key, expected_code in (("run_debt", "E_RUN_DEBT_MALFORMED"), ("clock", "E_ARCH_CLOCK_READ")):
            with self.subTest(dir_table=key):
                dir_fx = self._make_close_workspace(close_stage=True)
                target = dir_fx["paths"][key]
                target.unlink()
                target.mkdir()
                d_code, d_raw, d_err = self._run_inprocess_at(
                    dir_fx["root"], ["view", "--root", str(dir_fx["root"]), "--tier", "4"], now=NOW,
                )
                self.assertEqual((d_code, d_raw), (2, b""), f"{key} dir: err={d_err!r}")
                self.assertTrue(d_err.startswith(f"{expected_code}:"), f"{key} dir: got {d_err!r}")

        # 10. R2-P1-1: active M10 drawing or pending item in supervisor queue rejects tier 4 (exit 3, zero debt IO)
        act_m10 = self._make_close_workspace(close_stage=True)
        m10_drw = act_m10["drawing"] | {"drawing_id": "DRW-0010", "milestone": "M10"}
        (act_m10["root"] / "drawings" / "DRW-0010.md").write_text(
            f"```codist-drawing\n{json.dumps(m10_drw)}\n```\n", encoding="utf-8",
        )
        act_m10["add"]("drawing.validated", {
            "drawing_id": "DRW-0010", "revision": 1, "prd": m10_drw["prd"],
            "drawing_hash": drawing_hash(m10_drw), "json_hash": "a" * 64, "task_ids": ["T01"], "milestone": "M10",
        }, obj={"kind": "drawing", "id": "DRW-0010", "rev": 1}, role="validator")
        act_m10["add"]("drawing.activated", {"drawing": {"id": "DRW-0010", "rev": 1}},
                       obj={"kind": "drawing", "id": "DRW-0010", "rev": 1})
        c_m10, r_m10, e_m10 = self._run_inprocess_at(
            act_m10["root"], ["view", "--root", str(act_m10["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=act_m10["debt_files"],
        )
        self.assertEqual((c_m10, r_m10), (3, b""), e_m10)
        self.assertTrue(e_m10.startswith("E_FIELD_OUT_OF_RANGE:"), e_m10)

        q_fx = self._make_close_workspace(close_stage=True)
        q_path = q_fx["root"] / "run" / "supervisor" / "queue.json"
        q_path.parent.mkdir(parents=True, exist_ok=True)
        q_path.write_text(json.dumps({
            "schema": "codist/supervisor-queue@1", "epoch": 1, "updated_at": "2026-01-01T00:00:00Z",
            "pending": [{"drawing_id": "DRW-0010", "revision": 1, "drawing_hash": "b" * 64,
                         "enqueued_at": "2026-01-01T00:00:00Z", "by": "supervisor"}],
        }), encoding="utf-8")
        c_q, r_q, e_q = self._run_inprocess_at(
            q_fx["root"], ["view", "--root", str(q_fx["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=q_fx["debt_files"],
        )
        self.assertEqual((c_q, r_q), (3, b""), e_q)
        self.assertTrue(e_q.startswith("E_FIELD_OUT_OF_RANGE:"), e_q)

        # 11. R2-P1-2: unactivated drawing without reg.milestone (but M9 block) or closed drawing with missing block rejects tier 4
        unact_fx = self._make_close_workspace(close_stage=True)
        unact_drw = unact_fx["drawing"] | {"drawing_id": "DRW-0009", "milestone": "M9"}
        (unact_fx["root"] / "drawings" / "DRW-0009.md").write_text(
            f"```codist-drawing\n{json.dumps(unact_drw)}\n```\n", encoding="utf-8",
        )
        unact_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0009", "revision": 1, "prd": unact_drw["prd"],
            "drawing_hash": drawing_hash(unact_drw), "json_hash": "b" * 64, "task_ids": ["T01"],
        }, obj={"kind": "drawing", "id": "DRW-0009", "rev": 1}, role="validator")
        c_ua, r_ua, e_ua = self._run_inprocess_at(
            unact_fx["root"], ["view", "--root", str(unact_fx["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=unact_fx["debt_files"],
        )
        self.assertEqual((c_ua, r_ua), (3, b""), e_ua)
        self.assertTrue(e_ua.startswith("E_FIELD_OUT_OF_RANGE:"), e_ua)

        # 12. R2-P1-4: bare unscoped legacy task.skipped(deferred) without drawing_id cannot prove terminal state
        bare_fx = self._make_close_workspace(close_stage=False)
        for tid in ("T01", "T03", "T04", "T05"):
            bare_fx["add"]("task.accepted", {"task_id": tid, "drawing_id": "DRW-0001"},
                           obj={"kind": "task", "id": f"DRW-0001/{tid}"})
        bare_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0001", "revision": 1, "drawing_hash": drawing_hash(bare_fx["drawing"]),
            "reason": "closed with bare skip", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0001", "rev": 1}, role="validator")
        verified_base, events_base = ledger_query.load_verified_events(bare_fx["root"], now=NOW)
        legacy_bare_skip = {
            "seq": verified_base[-1]["seq"] + 1, "at": "2026-01-01T00:50:00Z",
            "type": "task.skipped", "actor": {"role": "supervisor", "id": "legacy"},
            "object": {"kind": "task", "id": "T02"},
            "payload": {"task_id": "T02", "kind": "deferred", "reason": "bare legacy skip", "capability_ref": "offline"},
        }
        # Insert legacy bare skip right before drawing.closed (while DRW-0001 was active)
        legacy_stream = [*verified_base[:-1], legacy_bare_skip, verified_base[-1] | {"seq": legacy_bare_skip["seq"] + 1}]
        forbidden_bare = {p.resolve() for p in bare_fx["debt_files"]}
        real_open_bare = Path.open

        def guard_bare_open(path_obj: Path, *args, **kwargs):
            self.assertNotIn(path_obj.resolve(), forbidden_bare, f"bare legacy skip must not open {path_obj}")
            return real_open_bare(path_obj, *args, **kwargs)

        with patch.object(Path, "open", guard_bare_open):
            with self.assertRaises(ledger_query.ViewInputError) as rejected_bare:
                ledger_close.project_l4(bare_fx["root"], legacy_stream, legacy_stream, now=NOW)
            self.assertEqual(rejected_bare.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 13. R2-P2-4 & R2-P2-5: unhashable .review.json schema and duplicate layers-allowlist edges fail closed (exit 2)
        bad_rev_fx = self._make_close_workspace(close_stage=True)
        (bad_rev_fx["root"] / "reviews" / "DRW-0001.rev1.review.json").write_text('{"schema":[]}', encoding="utf-8")
        c_br, r_br, e_br = self._run_inprocess_at(
            bad_rev_fx["root"], ["view", "--root", str(bad_rev_fx["root"]), "--tier", "4"], now=NOW,
        )
        self.assertEqual((c_br, r_br), (2, b""), e_br)
        self.assertTrue(e_br.startswith("E_REVIEW_DEBT_SHAPE:"), e_br)

        dup_lay_fx = self._make_close_workspace(close_stage=True)
        dup_lay_fx["paths"]["layers"].write_text(json.dumps([
            {"from": "a", "to": "b", "owner": "s", "due": "M9@2026-12-31", "reason": "r1"},
            {"from": "a", "to": "b", "owner": "s", "due": "M9@2026-12-31", "reason": "r2"},
        ]), encoding="utf-8")
        c_dl, r_dl, e_dl = self._run_inprocess_at(
            dup_lay_fx["root"], ["view", "--root", str(dup_lay_fx["root"]), "--tier", "4"], now=NOW,
        )
        self.assertEqual((c_dl, r_dl), (2, b""), e_dl)
        self.assertTrue(e_dl.startswith("E_ARCH_LAYER_IMPORT_INPUT:"), e_dl)

        # 14. R3-P1-1 & R3-P2-4: closed drawing missing verifiable block rejects (exit 3); non-file queue.json fails closed (exit 2)
        unver_fx = self._make_close_workspace(close_stage=True)
        unver_fx["add"]("drawing.validated", {
            "drawing_id": "DRW-0010", "revision": 1, "prd": unver_fx["drawing"]["prd"],
            "drawing_hash": "e" * 64, "json_hash": "f" * 64, "task_ids": ["T01"], "milestone": "M10",
        }, obj={"kind": "drawing", "id": "DRW-0010", "rev": 1}, role="validator")
        unver_fx["add"]("drawing.closed", {
            "drawing_id": "DRW-0010", "revision": 1, "drawing_hash": "e" * 64,
            "reason": "missing block", "capability_ref": "offline", "scope": [], "handover": [],
        }, obj={"kind": "drawing", "id": "DRW-0010", "rev": 1}, role="validator")
        c_uv, r_uv, e_uv = self._run_inprocess_at(
            unver_fx["root"], ["view", "--root", str(unver_fx["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=unver_fx["debt_files"],
        )
        self.assertEqual((c_uv, r_uv), (3, b""), e_uv)
        self.assertTrue(e_uv.startswith("E_FIELD_OUT_OF_RANGE:"), e_uv)

        bad_q_fx = self._make_close_workspace(close_stage=True)
        bad_q_dir = bad_q_fx["root"] / "run" / "supervisor" / "queue.json"
        bad_q_dir.mkdir(parents=True, exist_ok=True)
        c_bq, r_bq, e_bq = self._run_inprocess_at(
            bad_q_fx["root"], ["view", "--root", str(bad_q_fx["root"]), "--tier", "4"],
            now=NOW, forbidden_paths=bad_q_fx["debt_files"],
        )
        self.assertEqual((c_bq, r_bq), (2, b""), e_bq)
        self.assertTrue(e_bq.startswith("E_SUPERVISOR_QUEUE_INVALID:"), e_bq)

    def test_view_tiers_3_and_4_and_rebuilds_all_tiers(self) -> None:
        # 1. Multi-segment stage=close fixture with all 7 debt categories + active L2 waivers/deferred/notes
        close_fx = self._make_close_workspace(close_stage=True, rotate_mid=True)
        close_root = close_fx["root"]
        close_fx["add"]("note.recorded", {
            "note_id": "N-CLOSE-1", "kind": "risk", "affects_current": True,
            "text": "close stage active note",
        }, obj={"kind": "note", "id": "N-CLOSE-1"}, role="worker")
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(close_root)), "close")
        archived_segments = sorted((close_root / "ledger" / "archive").glob("segment-*.jsonl"))
        self.assertTrue(archived_segments, "close fixture must span archived and current segments")
        self.assertTrue(close_fx["store"].head_path.is_file())

        before_files = {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()}
        cli_before: dict[int, bytes] = {}
        l12_forbidden = close_fx["archive_paths"] | {
            p for k, p in close_fx["paths"].items()
            if k in {"layers", "clock", "ratchet", "review_debt", "run_debt", "teaching"}
        }
        for tier in (1, 2, 3, 4):
            guarded = l12_forbidden if tier in (1, 2) else close_fx["archive_paths"]
            code, raw, err = self._run_inprocess_at(
                close_root, ["view", "--root", str(close_root), "--tier", str(tier)],
                now=NOW, forbidden_paths=guarded,
            )
            self.assertEqual(code, 0, f"stage=close view --tier {tier} failed: {err}")
            self.assertTrue(raw, f"stage=close view --tier {tier} must return canonical JSON bytes")
            cli_before[tier] = raw

        # Sanity-check tier 3 (cross-segment summaries + receipt paths, no body) & tier 4 (7 debt categories)
        l2_obj = json.loads(cli_before[2])
        self.assertTrue({"waivers", "deferred", "notes"} <= set(l2_obj))
        l3_obj = json.loads(cli_before[3])
        self.assertEqual(l3_obj["tier"], 3)
        self.assertGreater(l3_obj["total"], 10)
        self.assertIn("dispatch/DRW-0001/T01/D-901-receipt.json", l3_obj["receipt_paths"])
        self.assertNotIn(b"SECRET_L4_ARCHIVE_BODY", cli_before[3])
        l4_obj = json.loads(cli_before[4])
        self.assertEqual((l4_obj["tier"], l4_obj["stage"], l4_obj["milestone"]), (4, "close", "M9"))
        for cat in ("p2_review", "dated_p3", "arch_due", "review_debt", "run_debt", "teaching_debt", "unresumed_deferred"):
            self.assertTrue(l4_obj["debts"][cat], f"expected non-empty L4 category {cat}")
        self.assertEqual(
            {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()},
            before_files,
        )

        # Verify T03 authority symbol ledger_view#FourTierRebuild exists and is wired into real CLI production path
        rebuilder_cls = getattr(ledger_view, "FourTierRebuild", None)
        self.assertIsNotNone(rebuilder_cls, "DRW-0026/T03 requires ledger_view#FourTierRebuild authority")
        seen_tiers: list[int] = []
        real_rebuild_one = rebuilder_cls.build

        def spy_build(inst, tier, *, now, stage=None):
            seen_tiers.append(tier)
            return real_rebuild_one(inst, tier, now=now, stage=stage)

        with patch.object(rebuilder_cls, "build", spy_build):
            for tier in (1, 2, 3, 4):
                code, raw, err = self._run_inprocess_at(
                    close_root, ["view", "--root", str(close_root), "--tier", str(tier)],
                    now=NOW, forbidden_paths=close_fx["archive_paths"],
                )
                self.assertEqual(code, 0, err)
                self.assertEqual(raw, cli_before[tier])
        self.assertEqual(seen_tiers, [1, 2, 3, 4])
        self.assertEqual(rebuilder_cls(close_root).rebuild_all(now=NOW), cli_before)

        # Fail-closed validation on invalid tiers passed to FourTierRebuild.rebuild_all
        for bad_tiers in ((), (0,), (5,), (True,), (1, 1), ([1],), "123"):
            with self.assertRaises(ledger_query.ViewInputError) as rejected:
                rebuilder_cls(close_root).rebuild_all(now=NOW, tiers=bad_tiers)
            self.assertEqual(rejected.exception.code, "E_FIELD_OUT_OF_RANGE")

        # R1-P2 (mutable tiers list): mutating list during load_verified_events cannot bypass validation
        mutable_tiers = [3]
        real_load = ledger_query.load_verified_events

        def mutate_then_load(r, *, now):
            mutable_tiers[0] = 5
            return real_load(r, now=now)

        with patch.object(ledger_query, "load_verified_events", mutate_then_load):
            res_mut = rebuilder_cls(close_root).rebuild_all(now=NOW, tiers=mutable_tiers)
        self.assertEqual(res_mut, {3: cli_before[3]})

        # R1-P2 (P2 snapshot consistency): rebuild_all reads P2-DEBT.json at most once across L2 and L4
        p2_doc_waived = json.loads(close_fx["paths"]["p2"].read_text(encoding="utf-8"))
        p2_doc_open = json.loads(json.dumps(p2_doc_waived))
        for row in p2_doc_open["items"]:
            if row["id"] == "P2-WAIVED-OK":
                row["status"] = "open"
                row.pop("waiver", None)
        for tier_order in ((1, 2, 3, 4), (4, 2)):
            p2_reads = {"n": 0}

            def flip_p2(_root):
                p2_reads["n"] += 1
                return (p2_doc_waived, True) if p2_reads["n"] == 1 else (p2_doc_open, True)

            with patch.object(review_debt, "_read_p2", flip_p2):
                snap_res = rebuilder_cls(close_root).rebuild_all(now=NOW, tiers=tier_order)
            self.assertEqual(p2_reads["n"], 1, f"P2-DEBT.json must be read once for tiers={tier_order}")
            self.assertIn("P2-WAIVED-OK", [w["id"] for w in json.loads(snap_res[2])["waivers"]])
            self.assertNotIn("P2-WAIVED-OK", [i["id"] for i in json.loads(snap_res[4])["debts"]["p2_review"]])

        # R2-P2 (no cross-request/cross-root P2 cache leakage): public L4 APIs do not accept external cache
        import inspect
        for fn in (
            ledger_close.project_l4, ledger_close.build_tier4,
            ledger_close.CloseDebtLedger.build_from_events, ledger_view.CloseDebtProjection.render,
        ):
            self.assertNotIn("p2_cache", inspect.signature(fn).parameters)

        # CLI view --help exposes all 4 tiers {1,2,3,4}
        help_proc = self._run_cli("view", "--help")
        self.assertEqual(help_proc.returncode, 0, help_proc.stderr)
        self.assertIn(b"{1,2,3,4}", help_proc.stdout)

        # Capture subprocess baseline at frozen NOW across ALL 4 tiers BEFORE deleting HEAD.json
        sub_before: dict[int, bytes] = {}
        for tier in (1, 2, 3, 4):
            proc = self._run_cli_at("view", "--root", str(close_root), "--tier", str(tier), now=NOW)
            self.assertEqual(proc.returncode, 0, f"subprocess baseline tier {tier} failed: {proc.stderr!r}")
            self.assertEqual(proc.stdout, cli_before[tier], f"subprocess baseline tier {tier} diverged from in-process NOW")
            sub_before[tier] = proc.stdout

        # 2. Delete ledger/HEAD.json and recompute all 4 tiers -> byte-for-byte identical, zero writes
        close_fx["store"].head_path.unlink()
        self.assertFalse(close_fx["store"].head_path.exists())
        cacheless_files = {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()}
        for tier in (1, 2, 3, 4):
            guarded = l12_forbidden if tier in (1, 2) else close_fx["archive_paths"]
            code, raw, err = self._run_inprocess_at(
                close_root, ["view", "--root", str(close_root), "--tier", str(tier)],
                now=NOW, forbidden_paths=guarded,
            )
            self.assertEqual(code, 0, f"cacheless view --tier {tier} failed: {err}")
            self.assertEqual(raw, cli_before[tier], f"tier {tier} drifted after deleting HEAD.json")
        self.assertEqual(rebuilder_cls(close_root).rebuild_all(now=NOW), cli_before)
        # Same instant in Asia/Shanghai (+08:00) also matches byte-for-byte without HEAD.json
        same_sh = datetime.fromisoformat("2026-01-02T08:00:00+08:00")
        self.assertEqual(rebuilder_cls(close_root).rebuild_all(now=same_sh), cli_before)
        self.assertFalse(close_fx["store"].head_path.exists(), "rebuild must never recreate HEAD.json")
        self.assertEqual(
            {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()},
            cacheless_files,
        )

        # Subprocess parity at the EXACT same frozen NOW across ALL 4 tiers after deleting HEAD.json
        for tier in (1, 2, 3, 4):
            proc = self._run_cli_at("view", "--root", str(close_root), "--tier", str(tier), now=NOW)
            self.assertEqual(proc.returncode, 0, f"subprocess tier {tier} failed: {proc.stderr!r}")
            self.assertEqual(proc.stdout, sub_before[tier], f"subprocess tier {tier} drifted after deleting HEAD.json")
            self.assertEqual(proc.stdout, cli_before[tier], f"subprocess tier {tier} diverged from in-process NOW")
        self.assertFalse(close_fx["store"].head_path.exists())
        self.assertEqual(
            {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()},
            cacheless_files,
        )

        # 3. Rotate again so current.jsonl is 0 bytes (all events in multiple archive segments) + delete HEAD.json
        self.assertTrue(close_fx["store"].rotate())
        self.assertEqual(close_fx["store"].path.stat().st_size, 0)
        self.assertGreaterEqual(len(list((close_root / "ledger" / "archive").glob("segment-*.jsonl"))), 2)
        close_fx["store"].head_path.unlink()
        empty_cur_files = {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()}
        self.assertEqual(rebuilder_cls(close_root).rebuild_all(now=NOW), cli_before)
        self.assertFalse(close_fx["store"].head_path.exists())
        self.assertEqual(
            {p.relative_to(close_root): p.read_bytes() for p in sorted(close_root.rglob("*")) if p.is_file()},
            empty_cur_files,
        )

        # 4. Active (non-close) multi-segment task fixture: L1/L2/L3 byte-for-byte identical after deleting HEAD.json; L4 rejected
        act_fx = self._make_close_workspace(close_stage=False, rotate_mid=True)
        act_root = act_fx["root"]
        act_fx["add"]("note.recorded", {
            "note_id": "N-ACT-1", "kind": "risk", "affects_current": True,
            "text": "active task note",
        }, obj={"kind": "note", "id": "N-ACT-1"}, role="worker")
        self.assertEqual(next_model.select_stage(next_tool.collect_facts(act_root)), "dispatch")
        act_before: dict[int, bytes] = {}
        for tier in (1, 2, 3):
            code, raw, err = self._run_inprocess_at(
                act_root, ["view", "--root", str(act_root), "--tier", str(tier)],
                now=NOW, forbidden_paths=act_fx["archive_paths"],
            )
            self.assertEqual(code, 0, f"active view --tier {tier} failed: {err}")
            self.assertTrue(raw)
            act_before[tier] = raw
        c4, r4, e4 = self._run_inprocess_at(
            act_root, ["view", "--root", str(act_root), "--tier", "4"],
            now=NOW, forbidden_paths=act_fx["debt_files"],
        )
        self.assertEqual((c4, r4), (3, b""), e4)
        self.assertTrue(e4.startswith("E_FIELD_OUT_OF_RANGE:"), e4)

        act_fx["store"].head_path.unlink()
        act_cacheless = {p.relative_to(act_root): p.read_bytes() for p in sorted(act_root.rglob("*")) if p.is_file()}
        for tier in (1, 2, 3):
            code, raw, err = self._run_inprocess_at(
                act_root, ["view", "--root", str(act_root), "--tier", str(tier)],
                now=NOW, forbidden_paths=act_fx["archive_paths"],
            )
            self.assertEqual(code, 0, err)
            self.assertEqual(raw, act_before[tier], f"active tier {tier} drifted without HEAD.json")
        self.assertEqual(rebuilder_cls(act_root).rebuild_all(now=NOW, tiers=(1, 2, 3)), act_before)
        with self.assertRaises(ledger_query.ViewInputError) as act_t4:
            rebuilder_cls(act_root).rebuild_all(now=NOW, tiers=(1, 2, 3, 4))
        self.assertEqual(act_t4.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertFalse(act_fx["store"].head_path.exists())
        self.assertEqual(
            {p.relative_to(act_root): p.read_bytes() for p in sorted(act_root.rglob("*")) if p.is_file()},
            act_cacheless,
        )

    def test_tampered_ledger_rejected_across_all_tiers(self) -> None:
        # Multi-segment stage=close workspace where ALL 4 tiers and query succeed before tampering
        fx = self._make_close_workspace(close_stage=True, rotate_mid=True)
        root = fx["root"]
        store = fx["store"]
        archived = sorted((root / "ledger" / "archive").glob("segment-*.jsonl"))
        self.assertTrue(archived, "fixture must have at least one archived segment")
        orig_archive = archived[0].read_bytes()
        orig_current = store.path.read_bytes()
        orig_head = store.head_path.read_bytes()
        guarded = fx["debt_files"] | fx["archive_paths"]

        commands = [
            ["view", "--root", str(root), "--tier", "1"],
            ["view", "--root", str(root), "--tier", "2"],
            ["view", "--root", str(root), "--tier", "3"],
            ["view", "--root", str(root), "--tier", "4"],
            ["query", "--root", str(root)],
        ]
        # Confirm baseline: all 5 commands succeed before tampering
        for argv in commands:
            code, raw, err = self._run_inprocess_at(root, argv, now=NOW, forbidden_paths=fx["archive_paths"])
            self.assertEqual(code, 0, f"baseline {argv} failed: {err}")
            self.assertTrue(raw)

        def assert_all_tampered(label: str, *, check_subprocess: bool = False) -> None:
            snap = {p.relative_to(root): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}
            for argv in commands:
                code, raw, err = self._run_inprocess_at(root, argv, now=NOW, forbidden_paths=guarded)
                self.assertEqual((code, raw), (2, b""), f"{label} {argv}: code={code}, err={err!r}")
                self.assertTrue(err.startswith("E_SEGMENT_TAMPERED:"), f"{label} {argv}: {err!r}")
            guarded_resolved = {p.resolve() for p in guarded}
            real_path_open, real_builtin_open = Path.open, builtins.open

            def guard_path(path_obj: Path, *args, **kwargs):
                self.assertNotIn(path_obj.resolve(), guarded_resolved, f"{label} rebuild_all opened forbidden {path_obj}")
                return real_path_open(path_obj, *args, **kwargs)

            def guard_open(file, *args, **kwargs):
                if isinstance(file, (str, os.PathLike)):
                    self.assertNotIn(Path(file).resolve(), guarded_resolved, f"{label} rebuild_all opened forbidden {file}")
                return real_builtin_open(file, *args, **kwargs)

            with patch.object(Path, "open", guard_path), patch.object(builtins, "open", guard_open):
                with self.assertRaises(ledger_core.LedgerError) as raised:
                    ledger_view.FourTierRebuild(root).rebuild_all(now=NOW)
            self.assertEqual(raised.exception.code, "E_SEGMENT_TAMPERED", label)
            if check_subprocess:
                for sub_args in (
                    ("view", "--root", str(root), "--tier", "1"),
                    ("view", "--root", str(root), "--tier", "2"),
                    ("view", "--root", str(root), "--tier", "3"),
                    ("view", "--root", str(root), "--tier", "4"),
                    ("query", "--root", str(root)),
                ):
                    proc = self._run_cli(*sub_args)
                    self.assertEqual((proc.returncode, proc.stdout), (2, b""), f"{label} sub {sub_args}: {proc.stderr!r}")
                    self.assertTrue(proc.stderr.startswith(b"E_SEGMENT_TAMPERED:"), f"{label} sub {sub_args}: {proc.stderr!r}")
            self.assertEqual(
                {p.relative_to(root): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()},
                snap,
                f"{label}: tamper rejection must not write files",
            )

        # Case 1: Tamper archived segment payload + delete HEAD.json (cacheless rebuild)
        store.head_path.unlink()
        arch_lines = orig_archive.decode("utf-8").splitlines()
        tampered_ev = json.loads(arch_lines[0])
        tampered_ev["payload"]["title"] = "TAMPERED_ARCHIVE_TITLE"
        arch_lines[0] = json.dumps(tampered_ev, ensure_ascii=False)
        archived[0].write_text("\n".join(arch_lines) + "\n", encoding="utf-8")
        assert_all_tampered("tampered_archive_cacheless", check_subprocess=True)

        # Case 2: Delete middle line in archived segment (seq gap / broken chain) + no HEAD.json
        arch_lines_orig = orig_archive.decode("utf-8").splitlines()
        self.assertGreaterEqual(len(arch_lines_orig), 3)
        archived[0].write_text("\n".join([arch_lines_orig[0], *arch_lines_orig[2:]]) + "\n", encoding="utf-8")
        assert_all_tampered("archive_seq_gap_cacheless")

        # Case 2b: Truncate final complete line of archived segment (cross-segment tail truncation) + no HEAD.json
        archived[0].write_text("\n".join(arch_lines_orig[:-1]) + "\n", encoding="utf-8")
        assert_all_tampered("archive_tail_truncation_cacheless")

        # Case 3: Missing archived segment (current.jsonl starts at seq > 1) + no HEAD.json
        archived[0].unlink()
        assert_all_tampered("missing_archive_segment_cacheless")
        archived[0].write_bytes(orig_archive)

        # Case 4: Tamper current.jsonl payload + no HEAD.json
        cur_lines = orig_current.decode("utf-8").splitlines()
        cur_ev = json.loads(cur_lines[-1])
        cur_ev["payload"]["reason"] = "TAMPERED_CURRENT_REASON"
        cur_lines[-1] = json.dumps(cur_ev, ensure_ascii=False)
        store.path.write_text("\n".join(cur_lines) + "\n", encoding="utf-8")
        assert_all_tampered("tampered_current_cacheless")

        # Case 5: Partial/corrupt JSON tail appended to current.jsonl + no HEAD.json
        store.path.write_bytes(orig_current + b'{"seq":999,"broken":\n')
        assert_all_tampered("corrupt_tail_json_cacheless")

        # Case 6: Restore current + HEAD.json, then truncate last complete line of current.jsonl (HEAD vs chain mismatch)
        store.head_path.write_bytes(orig_head)
        cur_lines_orig = orig_current.decode("utf-8").splitlines()
        store.path.write_text("\n".join(cur_lines_orig[:-1]) + "\n", encoding="utf-8")
        assert_all_tampered("head_tail_truncation")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
