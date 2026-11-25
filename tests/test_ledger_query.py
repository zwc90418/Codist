"""AC-195 / DRW-0026: L3 historical query and tier 3 read-only projection tests."""

from __future__ import annotations

import builtins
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

from codist import clock
from codist import dispatch as dispatch_api
from codist import ledger as ledger_cli
from codist import ledger_query, ledger_view
from codist.bootstrap import init_skeleton
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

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
        return self.store.append(
            event_type, {"role": role, "id": "offline"}, obj, payload,
            at=at or self._next_at(), cause_seq=cause_seq,
        )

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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
