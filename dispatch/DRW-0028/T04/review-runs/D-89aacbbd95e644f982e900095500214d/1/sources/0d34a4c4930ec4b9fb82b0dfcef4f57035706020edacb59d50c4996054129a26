"""Offline acceptance tests for DRW-0028/T03 (REQ-177 / AC-203 c1, c2, c3 and W-05)."""

from __future__ import annotations

import importlib
import io
import json
import os
import re
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from codist import (
    channel_adapter,
    clock,
    code_bundle,
    drawing_registry,
    review,
    supervisor,
    supervisor_loop,
    supervisor_queue,
    worker_notifier,
)
from codist.canonical import sha256_hex
from codist.drawing_schema import drawing_hash
from tests import test_worker_entry as worker_fixtures
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.support import assert_no_live_dsh
from tests.test_code_bundle import _BundleFixture
from tests.test_worker_contract import REUSE_CONFIG, _call

SHANGHAI = timezone(timedelta(hours=8))
FIXED_NOW = datetime(2026, 11, 26, 10, 0, 0, tzinfo=SHANGHAI)
DRAWING_ID = "DRW-0001"
TARGET = f"{DRAWING_ID}/T01"
BRIEFS_REL = Path("dispatch") / "briefs"


def _run_supervisor(*argv: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = supervisor.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def _list_briefs(root: Path) -> list[Path]:
    briefs_dir = root / BRIEFS_REL
    if not briefs_dir.exists():
        return []
    return sorted(p for p in briefs_dir.iterdir() if p.is_file())


class Brief(unittest.TestCase):
    def setUp(self) -> None:
        assert_no_live_dsh()
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))
        self.enterContext(patch.dict(os.environ, {"DSH_SESSION_ID": "", "DSH_WEB_URL": "", "DSH_HOME": ""}))

    def _new_fixture(self) -> worker_fixtures.WorkerEntry:
        fx = worker_fixtures.WorkerEntry()
        self.addCleanup(fx.doCleanups)
        fx.setUp()
        return fx

    def _seed_drawing(
        self,
        fx: worker_fixtures.WorkerEntry,
        *,
        drawing_id: str = DRAWING_ID,
        req_refs: list[str] | None = None,
        ac_refs: list[str] | None = None,
        activate: bool = True,
        close: bool = False,
        accept_t01: bool = False,
    ) -> tuple[dict, str]:
        if not any(e["type"] == "prd.registered" for e in fx.ledger.verified_events()):
            fx.register_prd()
            fx.register_arch()
            fx.confirm_plan()
        reqs = req_refs or ["REQ-01"]
        acs = ac_refs or ["AC-01"]
        step = {
            "n": 1,
            "do": "verify offline task",
            "intent": "green",
            "expect": "exit 0",
            "run": {"id": "C-01", "cmd": '{python} -c "print(42)"', "expect_exit": 0},
        }
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": drawing_id,
            "revision": 1,
            "title": f"Brief fixture {drawing_id}",
            "prd": fx.prd_pin,
            "milestone": "M8",
            "confirmation": {"by": "supervisor", "at": worker_fixtures.AT},
            "scope": {"req_refs": reqs, "ac_refs": acs},
            "forbidden": [
                "arch/**",
                "dispatch/**/dry-run.md",
                "dispatch/briefs/**",
                "docs/plan.milestones.json",
                "drawings/**",
                "ledger/**",
                "prd/**",
                "reqdiscuss/**",
                "reviews/**",
                "reviews/**/*.placeholder.json",
                "src/codist/supervisor_wake.py",
            ],
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": fx.arch_pin["hash"]},
                "modules": [{"id": "thing", "path_prefix": "src/thing.py", "layer": "cli", "responsibility": "SCOPE"}],
                "forbidden_edges": [],
            },
            "tasks": [
                {
                    "task_id": "T01",
                    "title": "Brief task one",
                    "kind": "build",
                    "depends_on": [],
                    "steps": [step],
                    "done_when": {"evidence": ["C-01"], "fail": ["broken"]},
                    "traces": {"req_refs": reqs, "ac_refs": acs},
                    "declarations": {"created": [{"path": "src/thing.py"}], "authority_of": ["thing#one"]},
                },
            ],
        }
        fx.drawing = block
        fx.document(f"drawings/{drawing_id}.md", "codist-drawing", block)
        art = drawing_registry.write_artifact(fx.root, block)
        dhash = drawing_hash(block)
        drawing_registry.append_registry(
            fx.root,
            {
                "drawing_id": drawing_id,
                "revision": 1,
                "drawing_hash": dhash,
                "prd_hash": fx.prd_pin["hash"],
                "at": worker_fixtures.AT,
            },
        )
        fx.add(
            "drawing.validated",
            {
                "drawing_id": drawing_id,
                "revision": 1,
                "prd": fx.prd_pin,
                "drawing_hash": dhash,
                "json_hash": sha256_hex(art.read_bytes()),
                "milestone": "M8",
                "task_ids": ["T01"],
            },
            "drawing",
            drawing_id,
            role="validator",
        )
        if activate or close:
            fx.add("drawing.activated", {"drawing": {"id": drawing_id, "rev": 1}}, "drawing", drawing_id)
            fx.add("task.activated", {"task_id": "T01", "drawing_id": drawing_id}, "task", f"{drawing_id}/T01")
        if accept_t01 or close:
            fx.add("task.completed", {"task_id": "T01", "drawing_id": drawing_id}, "task", f"{drawing_id}/T01")
            fx.add("task.accepted", {"task_id": "T01", "drawing_id": drawing_id}, "task", f"{drawing_id}/T01")
        if close:
            fx.add(
                "drawing.closed",
                {
                    "drawing_id": drawing_id,
                    "revision": 1,
                    "drawing_hash": dhash,
                    "reason": "offline fake worker and reviewer finished",
                    "capability_ref": "operator@fixture:close",
                    "scope": [],
                    "handover": [],
                },
                "drawing",
                drawing_id,
                role="validator",
            )
        return block, dhash

    def _seed_decisions(self, fx: worker_fixtures.WorkerEntry) -> list[int]:
        ev1 = fx.add(
            "proposal.decided",
            {"proposal_id": "P-01", "decision": "continue", "reason": "按既定图纸范围继续施工"},
            "proposal",
            "P-01",
        )
        ev2 = fx.add(
            "finding.adjudicated",
            {
                "review_id": "code:D-old",
                "fid": "F-01",
                "verdict": "dismissed",
                "reason": "核验证据充分驳回误报",
                "report_sha256": "a" * 64,
            },
            "review",
            "code:D-old",
            role="reviewer",
        )
        return [ev1["seq"], ev2["seq"]]

    def _assert_five_sections_and_limit(self, text: str, *, expected_seqs: list[int], expected_status_token: str) -> None:
        lines = text.splitlines()
        self.assertGreaterEqual(len(lines), 5, f"brief too short:\n{text}")
        self.assertLessEqual(len(lines), 30, f"brief exceeded 30 lines ({len(lines)}):\n{text}")
        # 1. Completed drawings & accepted tasks stats
        self.assertRegex(text, r"完成|accepted")
        # 2. Queue remaining progress
        self.assertRegex(text, r"队列")
        # 3. Delegated decisions/signatures with seq ascending & one-line reason
        self.assertRegex(text, r"代裁决|代签")
        positions = []
        for seq in expected_seqs:
            m = re.search(rf"\bseq={seq}\b", text)
            self.assertIsNotNone(m, f"expected seq={seq} in brief:\n{text}")
            positions.append(m.start())
        self.assertEqual(positions, sorted(positions), f"decisions must be ordered by seq ascending:\n{text}")
        # 4. Current runtime status
        self.assertRegex(text, r"运行状态")
        self.assertIn(expected_status_token, text, f"expected status token {expected_status_token!r} in brief:\n{text}")
        # 5. Unique next step or A/B option
        self.assertRegex(text, r"下一步")

    def _write_supervisor_config(self, root: Path, **supervisor_cfg: object) -> None:
        cfg_dir = root / ".codist"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg_path = cfg_dir / "agents.json"
        existing = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
        existing["supervisor"] = supervisor_cfg
        cfg_path.write_text(json.dumps(existing, ensure_ascii=False), encoding="utf-8")

    def _add_inflight_dispatch(self, fx: worker_fixtures.WorkerEntry, dispatch_id: str, run_id: str) -> None:
        runner = {"channel": "agy", "provider": "p", "model": "m", "effort": "high", "run_id": run_id}
        obj = {"kind": "dispatch", "id": dispatch_id}
        actor = {"role": "supervisor", "id": "offline"}
        fx.ledger.append(
            "dispatch.requested",
            actor,
            obj,
            {
                "dispatch_id": dispatch_id,
                "kind": "worker",
                "target": TARGET,
                "runner": runner,
                "timeout_s": 60,
                "prompt": {"path": f"run/workers/{run_id}/prompt.txt", "sha256": "b" * 64},
                "fingerprint": "f" * 64,
                "worker_type": "code",
                "artifact_kind": "code",
                "stage": "build",
            },
            at=worker_fixtures.AT,
        )
        fx.ledger.append(
            "dispatch.started",
            actor,
            obj,
            {
                "dispatch_id": dispatch_id,
                "prompt_sha256": "b" * 64,
                "group_id": "g1",
                "config_digest": "c" * 64,
                "runner": runner,
            },
            at=worker_fixtures.AT,
        )

    def _end_dispatch(
        self,
        fx: worker_fixtures.WorkerEntry,
        dispatch_id: str,
        *,
        outcome: str = "returned",
        exit_code: int = 0,
        blocked_code: str | None = None,
    ) -> None:
        fx.ledger.append(
            "dispatch.ended",
            {"role": "supervisor", "id": "offline"},
            {"kind": "dispatch", "id": dispatch_id},
            {
                "dispatch_id": dispatch_id,
                "outcome": outcome,
                "exit_code": exit_code,
                "error_class": None,
                "excerpt": {"reason": blocked_code} if blocked_code else {},
                "tier": 1,
                "blocked_code": blocked_code,
            },
            at=worker_fixtures.AT,
        )

    def _configure_fake_review(self, fx: worker_fixtures.WorkerEntry) -> None:
        confirm_discipline(fx.root)
        for name in ("reviewers.json", "review-reuse.json"):
            (fx.root / name).write_bytes((REUSE_CONFIG / name).read_bytes())
        configure_readonly(fx.root)

    def _publish_fake_worker(self, fx: worker_fixtures.WorkerEntry, now: datetime, group: dict, request: object) -> channel_adapter.ExecResult:
        dispatch_id = next(
            line.removeprefix("Dispatch ID: ")
            for line in request.prompt.splitlines()
            if line.startswith("Dispatch ID: ")
        )
        bundle = code_bundle.task_path(TARGET)
        diff_path = f"dispatch/{TARGET}/task.diff"
        fx.put("src/thing.py", "VALUE = 1\n")
        fx.put(diff_path, "--- a/src/thing.py\n+++ b/src/thing.py\n@@ -1 +1 @@\n-VALUE = 0\n+VALUE = 1\n")
        artifact = code_bundle.build_bundle(
            fx.root,
            DRAWING_ID,
            "T01",
            ["src/thing.py"],
            ["src/thing.py"],
            {"diff_path": diff_path, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
            now.isoformat(),
        )
        (fx.root / bundle).write_bytes(artifact.to_bytes())
        (request.log_dir / "gate.out").write_bytes(b"42\n")
        (request.log_dir / "gate-results.json").write_text(
            json.dumps([{"cmd": '{python} -c "print(42)"', "exit_code": 0, "output": "gate.out"}]),
            encoding="utf-8",
        )
        answer = baseline_answer()
        answer["lenses"]["biz"]["coverage"][0].update(req="REQ-01", ac="AC-01")
        transport = FakeAdapter(answer)
        with (
            patch.object(review, "_invoke_channel", return_value=(_BundleFixture.fake, [], 0)),
            patch.object(channel_adapter, "execute", side_effect=transport.execute),
        ):
            code, output, error = _call(
                [
                    "run", "--type", "code", "--task", TARGET, "--root", str(fx.root),
                    "--json", "--dispatch-id", dispatch_id, "--self-review-round", "1",
                ]
            )
        self.assertEqual(code, 0, (output, error))
        report = json.loads((fx.root / "reviews" / json.loads(output)["report"]).read_bytes())
        report.update(at=now.isoformat(), conclusion="pass")
        report["reviewer"].update(by="offline-independent-reviewer", independence_declared=True)
        report["coverage"]["tasks"] = [TARGET]
        fx.put(worker_notifier.report_destination(dispatch_id), report)
        return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

    def test_four_triggers_after_inflight_finish(self) -> None:
        # 1) Breaker trigger: trips during in-flight launch, zero files before settle, brief after settle.
        with self.subTest("trigger=breaker"):
            fx = self._new_fixture()
            self._seed_drawing(fx, activate=True)
            seqs = self._seed_decisions(fx)
            self._configure_fake_review(fx)
            self._write_supervisor_config(fx.root, max_duty_dispatches=1, on_breaker="pause", tick_s=1)

            started_ev = threading.Event()
            release_ev = threading.Event()
            done_ev = threading.Event()
            observed_while_inflight: list[list[Path]] = []

            def blocking_worker(group: dict, request: object) -> channel_adapter.ExecResult:
                started_ev.set()
                release_ev.wait(timeout=5)
                try:
                    return self._publish_fake_worker(fx, FIXED_NOW, group, request)
                finally:
                    done_ev.set()

            tick_idx = [0]

            def fake_now() -> datetime:
                tick_idx[0] += 1
                return FIXED_NOW + timedelta(seconds=tick_idx[0])

            def fast_wait(_self: object, _max_ticks: int | None) -> None:
                if started_ev.is_set() and not release_ev.is_set():
                    observed_while_inflight.append(_list_briefs(fx.root))
                    release_ev.set()
                    done_ev.wait(timeout=5)
                time.sleep(0.02)

            with (
                patch.object(clock, "utc_now", side_effect=fake_now),
                patch.object(channel_adapter, "execute", side_effect=blocking_worker),
                patch.object(supervisor_loop.SupervisorLoop, "_wait_next_tick", fast_wait),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "20", "--json")
            self.assertEqual(code, 0, f"breaker run failed: out={out!r} err={err!r}")
            self.assertTrue(observed_while_inflight, "worker never entered in-flight state")
            for files in observed_while_inflight:
                self.assertEqual(files, [], f"brief must not be written while in-flight: {files}")
            brief_path = fx.root / BRIEFS_REL / "2026-11-26.md"
            self.assertTrue(brief_path.is_file(), f"expected breaker brief at {brief_path}, got {_list_briefs(fx.root)}")
            self._assert_five_sections_and_limit(
                brief_path.read_text(encoding="utf-8"),
                expected_seqs=seqs,
                expected_status_token="熔断",
            )

        # 2) BLOCK_* trigger: zero files while in-flight, brief written after settle on BLOCK_* stop.
        with self.subTest("trigger=BLOCK_*"):
            fx = self._new_fixture()
            fx.register_prd()
            fx.register_arch()
            seqs = self._seed_decisions(fx)
            # An in-flight dispatch without dispatch.ended blocks brief emission until settled.
            self._add_inflight_dispatch(fx, "D-block-inflight", "r-blk")
            with (
                patch.object(clock, "utc_now", return_value=FIXED_NOW),
                patch.object(supervisor_loop, "_reconcile_startup", return_value=None),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, f"inflight blocked run failed: out={out!r} err={err!r}")
            self.assertEqual(_list_briefs(fx.root), [], "brief must not be written while in-flight dispatch exists")

            # Settle the in-flight dispatch, then run again -> BLOCK_CONFIRM_REQUIRED stops & writes brief.
            self._end_dispatch(fx, "D-block-inflight", outcome="returned", exit_code=2, blocked_code="BLOCK_WORKER_DENYLIST")
            with patch.object(clock, "utc_now", return_value=FIXED_NOW):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, f"blocked run failed: out={out!r} err={err!r}")
            brief_path = fx.root / BRIEFS_REL / "2026-11-26.md"
            self.assertTrue(brief_path.is_file(), f"expected BLOCK_* brief at {brief_path}")
            self._assert_five_sections_and_limit(
                brief_path.read_text(encoding="utf-8"),
                expected_seqs=seqs,
                expected_status_token="BLOCK_",
            )

        # 3) Queue exhausted (standby) trigger: zero files while in-flight, brief written after settle.
        with self.subTest("trigger=queue_empty"):
            fx = self._new_fixture()
            self._seed_drawing(fx, req_refs=["REQ-01"], ac_refs=["AC-01"], activate=False, close=True)
            seqs = self._seed_decisions(fx)
            # Confirm plan requires REQ-01 + REQ-02 so closing only REQ-01 yields standby (queue empty).
            plan = json.loads((fx.root / "docs/plan.milestones.json").read_text(encoding="utf-8"))
            plan["requirement_milestone"]["REQ-02"] = "M8"
            (fx.root / "docs/plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
            # Re-confirm milestone digest won't match -> exhaustion() returns standby cleanly.
            # First test with open in-flight dispatch: zero brief files.
            self._add_inflight_dispatch(fx, "D-q-inflight", "r-q")
            with (
                patch.object(clock, "utc_now", return_value=FIXED_NOW),
                patch.object(supervisor_loop, "_reconcile_startup", return_value=None),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, (out, err))
            self.assertEqual(_list_briefs(fx.root), [], "queue_empty must not write brief before in-flight settles")

            self._end_dispatch(fx, "D-q-inflight")
            with patch.object(clock, "utc_now", return_value=FIXED_NOW):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, (out, err))
            brief_path = fx.root / BRIEFS_REL / "2026-11-26.md"
            self.assertTrue(brief_path.is_file(), f"expected queue_empty brief at {brief_path}")
            self._assert_five_sections_and_limit(
                brief_path.read_text(encoding="utf-8"),
                expected_seqs=seqs,
                expected_status_token="队列跑空",
            )

        # 4) Milestone stage=close trigger: zero files while in-flight, brief written after settle.
        with self.subTest("trigger=stage_close"):
            fx = self._new_fixture()
            self._seed_drawing(fx, req_refs=["REQ-01"], ac_refs=["AC-01"], activate=False, close=True)
            seqs = self._seed_decisions(fx)
            self._add_inflight_dispatch(fx, "D-c-inflight", "r-c")
            with (
                patch.object(clock, "utc_now", return_value=FIXED_NOW),
                patch.object(supervisor_loop, "_reconcile_startup", return_value=None),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, (out, err))
            self.assertEqual(_list_briefs(fx.root), [], "stage=close must not write brief before in-flight settles")

            # Remove wake_packet if queue_tick wrote one during in-flight check, settle dispatch, then run again.
            (fx.root / "run/supervisor/wake_packet.json").unlink(missing_ok=True)
            self._end_dispatch(fx, "D-c-inflight")
            with patch.object(clock, "utc_now", return_value=FIXED_NOW):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "1", "--json")
            self.assertEqual(code, 0, (out, err))
            brief_path = fx.root / BRIEFS_REL / "2026-11-26.md"
            self.assertTrue(brief_path.is_file(), f"expected stage=close brief at {brief_path}")
            self._assert_five_sections_and_limit(
                brief_path.read_text(encoding="utf-8"),
                expected_seqs=seqs,
                expected_status_token="stage=close",
            )

        # Verify supervisor_brief.BriefWriter contract symbol exists.
        try:
            mod = importlib.import_module("codist.supervisor_brief")
        except ImportError as exc:
            self.fail(f"supervisor_brief module not implemented yet: {exc}")
        self.assertTrue(hasattr(mod, "BriefWriter"), "supervisor_brief must expose BriefWriter")

    def test_second_trigger_creates_numbered_file(self) -> None:
        from codist import supervisor_brief

        fx = self._new_fixture()
        self._seed_drawing(fx, activate=False, close=True)
        seqs = self._seed_decisions(fx)
        writer = supervisor_brief.BriefWriter(fx.root)
        events = fx.ledger.verified_events()

        # First trigger on 2026-11-26 -> 2026-11-26.md
        t1 = datetime(2026, 11, 26, 9, 0, 0, tzinfo=SHANGHAI)
        writer.register_intent("breaker", status="熔断暂停（第 1 次）", next_step="核对后重启", now=t1)
        r1 = writer.flush_after_inflight(in_flight=False, events=events, pending_drawings=("DRW-0002",), now=t1)
        self.assertEqual(len(r1), 1)
        self.assertEqual(r1[0].path, "dispatch/briefs/2026-11-26.md")
        self.assertEqual(r1[0].sequence, 1)
        first_bytes = (fx.root / r1[0].path).read_bytes()

        # Second trigger on same day -> 2026-11-26-02.md (first untouched byte-for-byte)
        t2 = datetime(2026, 11, 26, 14, 30, 0, tzinfo=SHANGHAI)
        writer.register_intent("blocked", status="阻塞停机（BLOCK_CONFIRM_REQUIRED）", next_step="请人工确认", now=t2)
        r2 = writer.flush_after_inflight(in_flight=False, events=events, pending_drawings=("DRW-0002",), now=t2)
        self.assertEqual(len(r2), 1)
        self.assertEqual(r2[0].path, "dispatch/briefs/2026-11-26-02.md")
        self.assertEqual(r2[0].sequence, 2)
        second_bytes = (fx.root / r2[0].path).read_bytes()
        self.assertEqual((fx.root / r1[0].path).read_bytes(), first_bytes, "first brief must not be overwritten")

        # Third trigger on same day -> 2026-11-26-03.md (first & second untouched)
        t3 = datetime(2026, 11, 26, 21, 15, 0, tzinfo=SHANGHAI)
        writer.register_intent("queue_empty", status="队列跑空停机待命（standby）", next_step="入队新图纸", now=t3)
        r3 = writer.flush_after_inflight(in_flight=False, events=events, pending_drawings=(), now=t3)
        self.assertEqual(len(r3), 1)
        self.assertEqual(r3[0].path, "dispatch/briefs/2026-11-26-03.md")
        self.assertEqual(r3[0].sequence, 3)
        self.assertEqual((fx.root / r1[0].path).read_bytes(), first_bytes)
        self.assertEqual((fx.root / r2[0].path).read_bytes(), second_bytes)

        # Next day -> 2026-11-27.md, naturally ordered after 2026-11-26*
        t4 = datetime(2026, 11, 27, 8, 0, 0, tzinfo=SHANGHAI)
        writer.register_intent("stage_close", status="里程碑收口（stage=close）", next_step="确认收口", now=t4)
        r4 = writer.flush_after_inflight(in_flight=False, events=events, pending_drawings=(), now=t4)
        self.assertEqual(r4[0].path, "dispatch/briefs/2026-11-27.md")
        self.assertEqual(r4[0].sequence, 1)

        names = [p.name for p in _list_briefs(fx.root)]
        self.assertEqual(names, sorted(names))
        self.assertEqual(set(names), {"2026-11-26.md", "2026-11-26-02.md", "2026-11-26-03.md", "2026-11-27.md"})
        self.assertLess(names.index("2026-11-26.md"), names.index("2026-11-27.md"))
        self._assert_five_sections_and_limit(first_bytes.decode("utf-8"), expected_seqs=seqs, expected_status_token="熔断")
        self._assert_five_sections_and_limit(second_bytes.decode("utf-8"), expected_seqs=seqs, expected_status_token="BLOCK_")

    def test_no_credentials_or_abs_path(self) -> None:
        from codist import supervisor_brief

        fx = self._new_fixture()
        self._seed_drawing(fx, activate=False, close=True)
        writer = supervisor_brief.BriefWriter(fx.root)
        dirty_decisions = (
            supervisor_brief.BriefDecision(
                10,
                "proposal.decided",
                "Authorization: Bearer sk_live_secret_987654; api_key=MY_SUPER_SECRET_KEY; password=topsecretpass",
            ),
            supervisor_brief.BriefDecision(
                11,
                "finding.adjudicated",
                r"-----BEGIN RSA PRIVATE KEY----- path C:\Users\alice\repo\a.py \\filesrv\share\doc /home/alice/x /Users/bob/y /var/log/app /tmp/leak",
            ),
            supervisor_brief.BriefDecision(
                12,
                "review.waived",
                "host DESKTOP-99ABCDE and prod-db.internal and devbox.local",
            ),
        )
        # 1) Normal sanitized write: zero leaked credentials, absolute paths, or hostnames.
        writer.register_intent(
            "blocked",
            status=r"阻塞停机（BLOCK_WORKER_DENYLIST）at C:\Users\alice\secret token=tok_secret_42",
            next_step=r"检查 \\corp\share\logs 与 /home/alice/.codist（DESKTOP-77XYZ / app.lan）",
            now=FIXED_NOW,
            detail="Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig",
            decisions=dirty_decisions,
        )
        receipts = writer.flush_after_inflight(in_flight=False, events=fx.ledger.verified_events(), now=FIXED_NOW)
        self.assertEqual(len(receipts), 1)
        written = (fx.root / receipts[0].path).read_text(encoding="utf-8")
        self.assertEqual(supervisor_brief.scan_portable(written), [], f"sanitized brief still dirty:\n{written}")
        for forbidden in (
            "sk_live_secret_987654",
            "MY_SUPER_SECRET_KEY",
            "topsecretpass",
            "tok_secret_42",
            "eyJhbGciOiJIUzI1NiJ9",
            "BEGIN RSA PRIVATE KEY",
            r"C:\Users\alice",
            r"\\filesrv\share",
            r"\\corp\share",
            "/home/alice",
            "/Users/bob",
            "/var/log/app",
            "/tmp/leak",
            "DESKTOP-99ABCDE",
            "DESKTOP-77XYZ",
            "prod-db.internal",
            "devbox.local",
            "app.lan",
        ):
            self.assertNotIn(forbidden, written)
        self.assertLessEqual(len(written.splitlines()), 30)

        # 2) W-05 fail-closed negative cases: bypass sanitization -> must reject with E_PORT_SECRET / E_PORT_PATH / E_PORT_HOSTNAME and write ZERO files.
        fx2 = self._new_fixture()
        writer2 = supervisor_brief.BriefWriter(fx2.root)
        ctx = supervisor_brief.BriefContext()

        for label, status_text, expected_code in (
            ("bearer", "阻塞 Authorization: Bearer raw_leak_token_999", "E_PORT_SECRET"),
            ("api_key", "阻塞 api_key=raw_key_123456", "E_PORT_SECRET"),
            ("private_key", "阻塞 -----BEGIN OPENSSH PRIVATE KEY-----", "E_PORT_SECRET"),
            ("win_drive", r"阻塞位于 D:\secret\project\a.py", "E_PORT_PATH"),
            ("unc_path", r"阻塞位于 \\nas01\private\brief.md", "E_PORT_PATH"),
            ("posix_home", "阻塞位于 /home/operator/work", "E_PORT_PATH"),
            ("posix_users", "阻塞位于 /Users/operator/work", "E_PORT_PATH"),
            ("posix_var", "阻塞位于 /var/log/codist/app.log", "E_PORT_PATH"),
            ("posix_tmp", "阻塞位于 /tmp/codist-secret", "E_PORT_PATH"),
            ("hostname", "阻塞主机 DESKTOP-LEAK01", "E_PORT_HOSTNAME"),
        ):
            with self.subTest(fail_closed=label):
                intent = supervisor_brief.BriefIntent("blocked", status_text, "修复后重启", FIXED_NOW.isoformat())
                with self.assertRaises(supervisor_brief.BriefError) as ctx_err:
                    writer2.write_brief(intent, ctx, now=FIXED_NOW, sanitize=False)
                self.assertEqual(ctx_err.exception.code, expected_code)
                self.assertNotIn("raw_leak_token_999", str(ctx_err.exception))
                self.assertNotIn("raw_key_123456", str(ctx_err.exception))
                self.assertEqual(_list_briefs(fx2.root), [], f"fail-closed must leave zero files for {label}")
                self.assertFalse((fx2.root / BRIEFS_REL).exists(), "briefs dir must not be created on fail-closed reject")

    def test_extra_invariants_clock_cap_continue_and_symlink(self) -> None:
        from codist import supervisor_brief

        fx = self._new_fixture()
        writer = supervisor_brief.BriefWriter(fx.root)
        # 1) Naive clock rejected
        with self.assertRaises(supervisor_brief.BriefError) as err:
            writer.register_intent("queue_empty", status="待命", next_step="入队", now=datetime(2026, 11, 26, 10, 0, 0))
        self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 2) >30 decisions still capped at <=30 lines and ordered by seq ascending
        many = tuple(supervisor_brief.BriefDecision(seq, "proposal.decided", f"理由 {seq}\n多行注入") for seq in range(40, 0, -1))
        ctx = supervisor_brief.BriefContext(closed_drawings=("DRW-0001",), accepted_tasks=("DRW-0001/T01",), decisions=many)
        intent = supervisor_brief.BriefIntent("queue_empty", "队列跑空", "入队新图", FIXED_NOW.isoformat())
        rec = writer.write_brief(intent, ctx, now=FIXED_NOW)
        self.assertLessEqual(rec.line_count, 30)
        body = (fx.root / rec.path).read_text(encoding="utf-8")
        self.assertIn("seq=1 ", body)
        self.assertIn("省略", body)

        # 3) Future ledger events excluded by extract_context(at=FIXED_NOW)
        events = [
            {"seq": 1, "type": "proposal.decided", "at": "2026-11-26T09:00:00+08:00", "actor": {"role": "supervisor"}, "object": {"kind": "proposal", "id": "P-1"}, "payload": {"reason": "过去裁决"}},
            {"seq": 2, "type": "proposal.decided", "at": "2026-11-26T12:00:00+08:00", "actor": {"role": "supervisor"}, "object": {"kind": "proposal", "id": "P-2"}, "payload": {"reason": "未来裁决"}},
        ]
        extracted = supervisor_brief.extract_context(events, at=FIXED_NOW)
        self.assertEqual([d.seq for d in extracted.decisions], [1])

        # 4) Directory / non-regular target collision rejected (never overwritten or followed)
        fx3 = self._new_fixture()
        bad_target = fx3.root / BRIEFS_REL / "2026-11-26.md"
        bad_target.mkdir(parents=True, exist_ok=True)
        writer3 = supervisor_brief.BriefWriter(fx3.root)
        with self.assertRaises(supervisor_brief.BriefError):
            writer3.write_brief(intent, supervisor_brief.BriefContext(), now=FIXED_NOW)

        # 5) on_breaker="continue" waits for in-flight finish then writes brief with continue status
        fx4 = self._new_fixture()
        self._seed_drawing(fx4, activate=True)
        self._configure_fake_review(fx4)
        self._write_supervisor_config(fx4.root, max_duty_dispatches=1, on_breaker="continue", tick_s=1)
        started_ev, release_ev, done_ev = threading.Event(), threading.Event(), threading.Event()
        seen_inflight: list[list[Path]] = []

        def worker_fn(group: dict, request: object) -> channel_adapter.ExecResult:
            started_ev.set()
            release_ev.wait(timeout=5)
            try:
                return self._publish_fake_worker(fx4, FIXED_NOW, group, request)
            finally:
                done_ev.set()

        tick_idx = [0]
        def fake_now() -> datetime:
            tick_idx[0] += 1
            return FIXED_NOW + timedelta(seconds=tick_idx[0])

        def fast_wait(_self: object, _max_ticks: int | None) -> None:
            if started_ev.is_set() and not release_ev.is_set():
                seen_inflight.append(_list_briefs(fx4.root))
                release_ev.set()
                done_ev.wait(timeout=5)
            time.sleep(0.02)

        with (
            patch.object(clock, "utc_now", side_effect=fake_now),
            patch.object(channel_adapter, "execute", side_effect=worker_fn),
            patch.object(supervisor_loop.SupervisorLoop, "_wait_next_tick", fast_wait),
        ):
            code, out, err = _run_supervisor("run", "--root", str(fx4.root), "--max-ticks", "20", "--json")
        self.assertEqual(code, 0, (out, err))
        self.assertTrue(seen_inflight and all(files == [] for files in seen_inflight))
        brief_cont = fx4.root / BRIEFS_REL / "2026-11-26.md"
        self.assertTrue(brief_cont.is_file())
        self.assertIn("on_breaker=continue", brief_cont.read_text(encoding="utf-8"))

    def test_worker_write_briefs_dir_rejected(self) -> None:
        """AC-203/c4 & EP-05: worker write/modify/delete on dispatch/briefs/ rejected with BLOCK_WORKER_DENYLIST;
        supervisor BriefWriter and worker review report writes remain unaffected."""
        from codist import supervisor_brief, worker

        fx = self._new_fixture()
        fx.code_fixture()

        # 1) Worker attempting to create a new file under dispatch/briefs/ must fail with BLOCK_WORKER_DENYLIST.
        run_dir, result, envelope = fx.run_worker(
            action=lambda: fx.put("dispatch/briefs/2026-11-26.md", "# forged worker brief\n"),
            expect=2,
        )
        self.assertEqual(
            (result["terminal_state"], envelope["suggested_action"]),
            ("failed", "BLOCK_WORKER_DENYLIST"),
        )
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        changes = {row["path"]: row["change"] for row in audit["changes"]}
        self.assertEqual(changes.get("dispatch/briefs/2026-11-26.md"), "added", f"unexpected denylist audit: {audit}")
        (fx.root / "dispatch/briefs/2026-11-26.md").unlink()
        (fx.root / "dispatch/briefs").rmdir()

        # 2) Supervisor writing a brief via BriefWriter succeeds cleanly (not blocked by worker denylist).
        writer = supervisor_brief.BriefWriter(fx.root)
        writer.register_intent("queue_empty", status="队列跑空停机待命（standby）", next_step="入队下一张图纸", now=FIXED_NOW)
        receipts = writer.flush_after_inflight(in_flight=False, events=fx.ledger.verified_events(), now=FIXED_NOW)
        self.assertEqual(len(receipts), 1)
        brief_file = fx.root / receipts[0].path
        self.assertEqual(receipts[0].path, "dispatch/briefs/2026-11-26.md")
        original_bytes = brief_file.read_bytes()

        # 3) Worker attempting to modify supervisor-written brief must fail with BLOCK_WORKER_DENYLIST.
        run_dir, result, envelope = fx.run_worker(
            action=lambda: brief_file.write_text("# tampered by worker\n", encoding="utf-8"),
            expect=2,
        )
        self.assertEqual(
            (result["terminal_state"], envelope["suggested_action"]),
            ("failed", "BLOCK_WORKER_DENYLIST"),
        )
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        changes = {row["path"]: row["change"] for row in audit["changes"]}
        self.assertEqual(changes.get("dispatch/briefs/2026-11-26.md"), "modified", f"unexpected audit: {audit}")
        brief_file.write_bytes(original_bytes)

        # 4) Worker attempting to delete supervisor-written brief must fail with BLOCK_WORKER_DENYLIST.
        run_dir, result, envelope = fx.run_worker(
            action=lambda: brief_file.unlink(),
            expect=2,
        )
        self.assertEqual(
            (result["terminal_state"], envelope["suggested_action"]),
            ("failed", "BLOCK_WORKER_DENYLIST"),
        )
        audit = json.loads((run_dir / "denylist.json").read_bytes())
        changes = {row["path"]: row["change"] for row in audit["changes"]}
        self.assertEqual(changes.get("dispatch/briefs/2026-11-26.md"), "deleted", f"unexpected audit: {audit}")
        brief_file.write_bytes(original_bytes)

        # 5) Legitimate worker review report write (reviews/*.report.md) remains allowed.
        run_dir, result, _ = fx.run_worker(
            action=lambda: fx.put("reviews/DRW-0001.report.md", "# review report\n"),
            expect=0,
        )
        self.assertEqual(result["terminal_state"], "ready_to_accept")
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        self.assertEqual(brief_file.read_bytes(), original_bytes)

        # 6) Verify worker#WorkerBriefDenylist contract symbol is exposed.
        self.assertTrue(hasattr(worker, "WorkerBriefDenylist"), "worker must expose WorkerBriefDenylist")

    def test_brief_wake_non_overlapping_and_worker_link_rejected(self) -> None:
        """W-06 negative case & write-order invariant: worker symlink/junction on dispatch/briefs/
        rejected with BLOCK_WORKER_DENYLIST (and E_SCOPE_DRIFT scope contract), and brief/wake_packet.json
        writes are strictly serialized with zero overlap across triggers and concurrent threads."""
        import subprocess
        from codist import agents_config, codes, supervisor_brief, supervisor_budget, worker

        def assert_disjoint_intervals(intervals: list[tuple[str, int, int]], *, require_kinds: set[str]) -> None:
            self.assertTrue(require_kinds.issubset({kind for kind, _, _ in intervals}), f"missing kinds in {intervals}")
            ordered = sorted(intervals, key=lambda item: (item[1], item[2]))
            for kind, start_ns, end_ns in ordered:
                self.assertLessEqual(start_ns, end_ns, f"invalid interval for {kind}: {(start_ns, end_ns)}")
            for (k1, s1, e1), (k2, s2, e2) in zip(ordered, ordered[1:]):
                self.assertLessEqual(
                    e1,
                    s2,
                    f"overlapping write intervals detected: {(k1, s1, e1)} overlaps {(k2, s2, e2)}",
                )

        # Part 1: Worker symlink/junction rejection on dispatch/briefs and dispatch/briefs/nested (W-06).
        with self.subTest("worker_link_rejected"):
            fx = self._new_fixture()
            fx.code_fixture()
            staging = fx.root / "briefs-staging"
            staging.mkdir()
            (staging / "2026-11-26.md").write_text("# redirected\n", encoding="utf-8")

            def make_dir_link(link_path: Path) -> None:
                link_path.parent.mkdir(parents=True, exist_ok=True)
                if os.name == "nt":
                    proc = subprocess.run(
                        ["cmd", "/c", "mklink", "/J", str(link_path), str(staging)],
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                else:
                    link_path.symlink_to(staging, target_is_directory=True)

            def remove_dir_link(link_path: Path) -> None:
                if os.name == "nt":
                    link_path.rmdir()
                else:
                    link_path.unlink()

            for rel in ("dispatch/briefs", "dispatch/briefs/nested"):
                link_path = fx.root / rel
                with self.subTest(phase="during", rel=rel):
                    run_dir, result, envelope = fx.run_worker(action=lambda lp=link_path: make_dir_link(lp), expect=2)
                    self.assertEqual(
                        (result["terminal_state"], envelope["suggested_action"]),
                        ("failed", "BLOCK_WORKER_DENYLIST"),
                    )
                    audit = json.loads((run_dir / "denylist.json").read_bytes())
                    self.assertIn(rel, [issue["path"] for issue in audit["errors"]])
                with self.subTest(phase="before", rel=rel):
                    run_dir, error, _ = fx.run_worker(expect=2)
                    self.assertIn("BLOCK_WORKER_DENYLIST", error)
                    self.assertIn(rel, error)
                    self.assertFalse(run_dir.exists())
                if rel == "dispatch/briefs":
                    # Supervisor BriefWriter must also refuse writing through a symlink/junction.
                    with self.assertRaises(supervisor_brief.BriefError):
                        supervisor_brief.BriefWriter(fx.root).write_brief(
                            supervisor_brief.BriefIntent("queue_empty", "待命", "人工排查", FIXED_NOW.isoformat()),
                            supervisor_brief.BriefContext(),
                            now=FIXED_NOW,
                        )
                remove_dir_link(link_path)

            # Placing worker --run-dir under dispatch/briefs/ is also rejected with BLOCK_WORKER_DENYLIST.
            sneaky_dir = fx.root / "dispatch" / "briefs" / "sneaky-run"
            out_buf, err_buf = io.StringIO(), io.StringIO()
            with redirect_stdout(out_buf), redirect_stderr(err_buf):
                rc = worker.main(
                    ["run", "--root", str(fx.root), "--run-dir", str(sneaky_dir)],
                    now=lambda: FIXED_NOW,
                )
            self.assertEqual(rc, 2)
            self.assertIn("BLOCK_WORKER_DENYLIST", err_buf.getvalue())
            self.assertFalse(sneaky_dir.exists())
            self.assertIn("E_SCOPE_DRIFT", codes.OTHER_CODES)

        # Part 2: Non-overlapping serial write order in supervisor run across stage=close, BLOCK_*, and breaker.
        with self.subTest("serial_stage_close"):
            fx = self._new_fixture()
            self._seed_drawing(fx, req_refs=["REQ-01"], ac_refs=["AC-01"], activate=False, close=True)
            self._seed_decisions(fx)
            intervals: list[tuple[str, int, int]] = []
            rec_lock = threading.Lock()
            orig_brief = supervisor_brief.BriefWriter._write_rendered
            orig_wake = supervisor_budget.SupervisorBudget.write_wake

            def timed_brief(self_w: object, rendered: str, *, trigger: str, moment: datetime) -> object:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                res = orig_brief(self_w, rendered, trigger=trigger, moment=moment)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals.append(("brief", t0, t1))
                return res

            def timed_wake(self_b: object, packet: object, *, replace_wake: object = None) -> None:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                orig_wake(self_b, packet, replace_wake=replace_wake)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals.append(("wake", t0, t1))

            with (
                patch.object(clock, "utc_now", return_value=FIXED_NOW),
                patch.object(supervisor_brief.BriefWriter, "_write_rendered", timed_brief),
                patch.object(supervisor_budget.SupervisorBudget, "write_wake", timed_wake),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "2", "--json")
            self.assertEqual(code, 0, (out, err))
            self.assertTrue((fx.root / "run/supervisor/wake_packet.json").is_file())
            self.assertTrue((fx.root / BRIEFS_REL / "2026-11-26.md").is_file())
            assert_disjoint_intervals(intervals, require_kinds={"wake", "brief"})
            self.assertEqual([k for k, _, _ in sorted(intervals, key=lambda i: i[1])], ["wake", "brief"])
            ops_entries = [json.loads(line) for line in (fx.root / "run/supervisor/ops.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            brief_logs = [e for e in ops_entries if e.get("event") == "supervisor.brief.written"]
            self.assertTrue(brief_logs and brief_logs[-1]["data"].get("after_wake") is True)

        with self.subTest("serial_blocked_worker_denylist"):
            fx = self._new_fixture()
            self._seed_drawing(fx, activate=True)
            self._seed_decisions(fx)
            self._write_supervisor_config(fx.root, tick_s=1)
            intervals_blk: list[tuple[str, int, int]] = []
            rec_lock = threading.Lock()
            orig_brief = supervisor_brief.BriefWriter._write_rendered
            orig_wake = supervisor_budget.SupervisorBudget.write_wake

            def rogue_worker(group: dict, request: object) -> channel_adapter.ExecResult:
                fx.put("dispatch/briefs/rogue.md", "# rogue write\n")
                return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

            def timed_brief(self_w: object, rendered: str, *, trigger: str, moment: datetime) -> object:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                res = orig_brief(self_w, rendered, trigger=trigger, moment=moment)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals_blk.append(("brief", t0, t1))
                return res

            def timed_wake(self_b: object, packet: object, *, replace_wake: object = None) -> None:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                orig_wake(self_b, packet, replace_wake=replace_wake)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals_blk.append(("wake", t0, t1))

            tick_idx = [0]
            def fake_now() -> datetime:
                tick_idx[0] += 1
                return FIXED_NOW + timedelta(seconds=tick_idx[0])

            with (
                patch.object(clock, "utc_now", side_effect=fake_now),
                patch.object(channel_adapter, "execute", side_effect=rogue_worker),
                patch.object(supervisor_loop.SupervisorLoop, "_wait_next_tick", lambda _s, _m: time.sleep(0.02)),
                patch.object(supervisor_brief.BriefWriter, "_write_rendered", timed_brief),
                patch.object(supervisor_budget.SupervisorBudget, "write_wake", timed_wake),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "15", "--json")
            self.assertEqual(code, 0, (out, err))
            self.assertTrue((fx.root / "run/supervisor/wake_packet.json").is_file())
            brief_file = fx.root / BRIEFS_REL / "2026-11-26.md"
            self.assertTrue(brief_file.is_file(), f"expected blocked brief, got {_list_briefs(fx.root)}")
            self.assertIn("BLOCK_WORKER_DENYLIST", brief_file.read_text(encoding="utf-8"))
            assert_disjoint_intervals(intervals_blk, require_kinds={"wake", "brief"})

        with self.subTest("serial_breaker_pause"):
            fx = self._new_fixture()
            self._seed_drawing(fx, activate=True)
            self._seed_decisions(fx)
            self._write_supervisor_config(fx.root, max_duty_dispatches=1, on_breaker="pause", tick_s=1)
            # Pre-pause breaker as if prior duty already drained to pause -> next tick writes wake_packet then brief.
            cfg = agents_config.resolve(fx.root).supervisor
            bud = supervisor_budget.SupervisorBudget(fx.root, cfg, now_fn=lambda: FIXED_NOW)
            bud.start_run(
                dispatch_id="D-prev", run_id="r-prev", target=TARGET, worker_type="code",
                started_at=FIXED_NOW.isoformat(), timeout_s=60, now=FIXED_NOW,
            )
            bud.complete_run(dispatch_id="D-prev", now=FIXED_NOW, clear_wake=False)
            bud.on_inflight_settled(now=FIXED_NOW)

            intervals_brk: list[tuple[str, int, int]] = []
            rec_lock = threading.Lock()
            orig_brief = supervisor_brief.BriefWriter._write_rendered
            orig_wake = supervisor_budget.SupervisorBudget.write_wake

            def timed_brief(self_w: object, rendered: str, *, trigger: str, moment: datetime) -> object:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                res = orig_brief(self_w, rendered, trigger=trigger, moment=moment)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals_brk.append(("brief", t0, t1))
                return res

            def timed_wake(self_b: object, packet: object, *, replace_wake: object = None) -> None:
                t0 = time.perf_counter_ns()
                time.sleep(0.01)
                orig_wake(self_b, packet, replace_wake=replace_wake)
                t1 = time.perf_counter_ns()
                with rec_lock:
                    intervals_brk.append(("wake", t0, t1))

            with (
                patch.object(clock, "utc_now", return_value=FIXED_NOW),
                patch.object(supervisor_brief.BriefWriter, "_write_rendered", timed_brief),
                patch.object(supervisor_budget.SupervisorBudget, "write_wake", timed_wake),
            ):
                code, out, err = _run_supervisor("run", "--root", str(fx.root), "--max-ticks", "2", "--json")
            self.assertEqual(code, 0, (out, err))
            self.assertTrue((fx.root / "run/supervisor/wake_packet.json").is_file())
            self.assertTrue((fx.root / BRIEFS_REL / "2026-11-26.md").is_file())
            assert_disjoint_intervals(intervals_brk, require_kinds={"wake", "brief"})

        # Part 3: Concurrent multi-threaded contention proof on the shared brief_wake_lock / budget.lock.
        with self.subTest("concurrent_lock_mutual_exclusion"):
            fx = self._new_fixture()
            self._write_supervisor_config(fx.root, max_duty_dispatches=5, on_breaker="pause", tick_s=1)
            cfg = agents_config.resolve(fx.root).supervisor
            bud = supervisor_budget.SupervisorBudget(fx.root, cfg, now_fn=lambda: FIXED_NOW)
            writer_a = supervisor_brief.BriefWriter(fx.root)
            writer_b = supervisor_brief.BriefWriter(fx.root)
            ctx = supervisor_brief.BriefContext(closed_drawings=("DRW-0001",), accepted_tasks=("DRW-0001/T01",))
            packet = {
                "schema": supervisor_budget.WAKE_SCHEMA,
                "stage": "dispatch",
                "trigger": "duty_breaker",
                "at": FIXED_NOW.isoformat(),
                "target": TARGET,
                "reason": "concurrent lock test",
                "actions": ["inspect"],
                "evidence": ["run/supervisor/ops.jsonl"],
            }

            intervals_mt: list[tuple[str, int, int]] = []
            state_lock = threading.Lock()
            active_writers = [0]
            max_active = [0]
            errors: list[BaseException] = []
            barrier = threading.Barrier(4)

            orig_create = supervisor_brief._create_excl_fd
            orig_write_pinned = supervisor_budget._write_pinned

            def traced_create(pinned: object, name: str, logical: str) -> int:
                t0 = time.perf_counter_ns()
                with state_lock:
                    active_writers[0] += 1
                    max_active[0] = max(max_active[0], active_writers[0])
                try:
                    time.sleep(0.015)
                    return orig_create(pinned, name, logical)
                finally:
                    t1 = time.perf_counter_ns()
                    with state_lock:
                        active_writers[0] -= 1
                        intervals_mt.append(("brief", t0, t1))

            def traced_write_pinned(pinned: object, name: str, payload: object, logical: str) -> None:
                if name != "wake_packet.json":
                    orig_write_pinned(pinned, name, payload, logical)
                    return
                t0 = time.perf_counter_ns()
                with state_lock:
                    active_writers[0] += 1
                    max_active[0] = max(max_active[0], active_writers[0])
                try:
                    time.sleep(0.015)
                    orig_write_pinned(pinned, name, payload, logical)
                finally:
                    t1 = time.perf_counter_ns()
                    with state_lock:
                        active_writers[0] -= 1
                        intervals_mt.append(("wake", t0, t1))

            def run_brief_thread(w: supervisor_brief.BriefWriter, tag: str) -> None:
                try:
                    barrier.wait(timeout=5)
                    for idx in range(3):
                        intent = supervisor_brief.BriefIntent("queue_empty", f"并发测试-{tag}-{idx}", "核对简报", FIXED_NOW.isoformat())
                        w.write_brief(intent, ctx, now=FIXED_NOW)
                except BaseException as exc:
                    errors.append(exc)

            def run_wake_thread() -> None:
                try:
                    barrier.wait(timeout=5)
                    for _ in range(3):
                        bud.write_wake(packet)
                except BaseException as exc:
                    errors.append(exc)

            with (
                patch.object(supervisor_brief, "_create_excl_fd", traced_create),
                patch.object(supervisor_budget, "_write_pinned", traced_write_pinned),
            ):
                threads = [
                    threading.Thread(target=run_brief_thread, args=(writer_a, "A")),
                    threading.Thread(target=run_brief_thread, args=(writer_b, "B")),
                    threading.Thread(target=run_wake_thread),
                    threading.Thread(target=run_wake_thread),
                ]
                for th in threads:
                    th.start()
                for th in threads:
                    th.join(timeout=15)

            self.assertEqual(errors, [], f"concurrent writers failed: {errors}")
            self.assertEqual(max_active[0], 1, f"brief and wake writes overlapped! max_active={max_active[0]}")
            assert_disjoint_intervals(intervals_mt, require_kinds={"brief", "wake"})
            brief_names = [p.name for p in _list_briefs(fx.root)]
            self.assertEqual(
                set(brief_names),
                {
                    "2026-11-26.md",
                    "2026-11-26-02.md",
                    "2026-11-26-03.md",
                    "2026-11-26-04.md",
                    "2026-11-26-05.md",
                    "2026-11-26-06.md",
                },
            )
            self.assertEqual(json.loads((fx.root / "run/supervisor/wake_packet.json").read_text(encoding="utf-8"))["trigger"], "duty_breaker")


if __name__ == "__main__":
    unittest.main()
