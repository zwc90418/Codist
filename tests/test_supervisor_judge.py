"""Offline acceptance tests for DRW-0029 T01: AC-16 (supervisor_judge), AC-13 (dry-run), REQ-08 fold, W-01 & W-02."""

from __future__ import annotations

import importlib
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest.mock import patch

from codist import drawing_schema, ledger_core, ledger_store, next as next_route, supervisor
from tests.registration_support import fixture_append

SHANGHAI = timezone(timedelta(hours=8))
NOW = datetime(2026, 11, 28, 10, 0, 0, tzinfo=SHANGHAI)
SUPERVISOR_ACTOR = {"id": "codist.supervisor", "role": "supervisor"}
REVIEWER_ACTOR = {"id": "codist.reviewer", "role": "reviewer"}
VALIDATOR_ACTOR = {"id": "codist.validator", "role": "validator"}


def _require_judge(case: unittest.TestCase) -> ModuleType:
    """Import codist.supervisor_judge; fail with AssertionError (never ImportError) in red phase."""
    try:
        return importlib.import_module("codist.supervisor_judge")
    except ModuleNotFoundError as exc:
        case.fail(f"codist.supervisor_judge is not implemented yet: {exc}")


def _run_cli(*argv: str) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = supervisor.main(list(argv))
    return code, stdout.getvalue(), stderr.getvalue()


def _ledger_snapshot(root: Path) -> tuple[bool, bytes | None, int]:
    ledger_dir = root / "ledger"
    if not ledger_dir.exists():
        return False, None, 0
    current = ledger_dir / "current.jsonl"
    raw = current.read_bytes() if current.exists() else None
    count = 0 if ledger_store.empty_skeleton(root) else len(ledger_store.Ledger(root).verified_events())
    return True, raw, count


def _write_registered_drawing(root: Path, *, drawing_id: str = "DRW-0029", revision: int = 1, task_ids: tuple[str, ...] = ("T01",)) -> str:
    prd_hash, arch_hash = "b" * 64, "c" * 64
    block = {
        "schema": "codist/drawing@7",
        "drawing_id": drawing_id,
        "revision": revision,
        "milestone": "M9",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash},
        "architecture": {"arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": arch_hash}},
        "scope": {"req_refs": ["REQ-08"], "ac_refs": ["AC-13"]},
        "tasks": [{"task_id": tid, "title": f"Task {tid}", "kind": "build", "depends_on": []} for tid in task_ids],
    }
    drw_hash = drawing_schema.drawing_hash(block)
    block["confirmation"] = {
        "by": "operator", "at": NOW.isoformat(),
        "capability_ref": "operator@2026-11-28:fixture", "drawing_hash": drw_hash,
    }
    drw_dir = root / "drawings"
    drw_dir.mkdir(parents=True, exist_ok=True)
    (drw_dir / f"{drawing_id}.md").write_text(
        f"# {drawing_id}\n\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n",
        encoding="utf-8",
    )
    return drw_hash


def _seed_active_task_ledger(
    root: Path, *, at: datetime, task_id: str = "T01", with_drawing_file: bool = True, task_ids: tuple[str, ...] = ("T01",),
) -> ledger_store.Ledger:
    store = ledger_store.Ledger(root)
    drw_hash = _write_registered_drawing(root, task_ids=task_ids) if with_drawing_file else "a" * 64
    prd_hash = "b" * 64
    arch_hash = "c" * 64
    fixture_append(store,
        "prd.registered", VALIDATOR_ACTOR, {"kind": "prd", "id": "PRD-0001"},
        {
            "prd_id": "PRD-0001", "revision": 1, "prd_hash": prd_hash, "digest": prd_hash,
            "title": "Test PRD", "req_count": 1, "ac_count": 1,
            "confirmed_by": "operator", "confirmed_at": at.isoformat(),
        },
        at=at.isoformat(),
    )
    fixture_append(store,
        "arch.registered", VALIDATOR_ACTOR, {"kind": "arch", "id": "ARCH-0001"},
        {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": arch_hash},
        at=(at + timedelta(seconds=1)).isoformat(),
    )
    fixture_append(store,
        "milestones.confirmed", VALIDATOR_ACTOR, {"kind": "milestone", "id": "PLAN"},
        {"prd_id": "PRD-0001", "prd_rev": 1, "milestone_count": 1, "requirement_count": 1},
        at=(at + timedelta(seconds=2)).isoformat(),
    )
    fixture_append(store,
        "drawing.validated", VALIDATOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
        {
            "drawing_id": "DRW-0029", "revision": 1, "drawing_hash": drw_hash, "json_hash": drw_hash,
            "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash}, "task_ids": list(task_ids),
        },
        at=(at + timedelta(seconds=3)).isoformat(),
    )
    store.append(
        "drawing.activated", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
        {"drawing": {"id": "DRW-0029", "rev": 1}},
        at=(at + timedelta(seconds=4)).isoformat(),
    )
    store.append(
        "task.activated", SUPERVISOR_ACTOR, {"kind": "task", "id": f"DRW-0029/{task_id}"},
        {"drawing_id": "DRW-0029", "task_id": task_id},
        at=(at + timedelta(seconds=5)).isoformat(),
    )
    return store


class DryRunTick(unittest.TestCase):
    """AC-13 & W-01: supervisor dry-run --ticks <N> zero ledger writes and <= 1 action per tick."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def test_dry_run_idle_zero_writes_and_single_action(self) -> None:
        before = _ledger_snapshot(self.root)
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            code, out, err = _run_cli("dry-run", "--ticks", "1", "--root", str(self.root), "--json")
        self.assertEqual(code, 0, f"dry-run --ticks 1 failed: out={out!r} err={err!r}")
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["ticks_requested"], 1)
        self.assertEqual(payload["ticks_executed"], 1)
        self.assertEqual(payload["ledger_writes"], 0)
        self.assertEqual(payload["actions_advanced"], 0)
        self.assertEqual(payload["noop_ticks"], 1)
        self.assertEqual(len(payload["decisions"]), 1)
        self.assertEqual(payload["decisions"][0]["action"], "noop")
        self.assertEqual(payload["decisions"][0]["actions_advanced"], 0)
        self.assertEqual(payload["decisions"][0]["ledger_writes"], 0)
        self.assertEqual(_ledger_snapshot(self.root), before)
        self.assertFalse((self.root / "run" / "supervisor").exists())

        # Plain-text output also exits 0 with zero writes.
        with patch.object(supervisor.clock, "utc_now", return_value=NOW):
            t_code, t_out, t_err = _run_cli("dry-run", "--ticks", "1", "--root", str(self.root))
        self.assertEqual((t_code, t_err), (0, ""))
        self.assertIn("ticks=1", t_out)
        self.assertIn("ledger_writes=0", t_out)
        self.assertEqual(_ledger_snapshot(self.root), before)

        # Verified registered drawing + active task: Tick 1 plans dispatch (1 action), Tick 2 sees simulated in-flight -> noop.
        active_root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = _seed_active_task_ledger(active_root, at=NOW, with_drawing_file=True)
        snap_before = _ledger_snapshot(active_root)
        t_run = NOW + timedelta(seconds=30)
        with patch.object(supervisor.clock, "utc_now", return_value=t_run):
            a_code, a_out, a_err = _run_cli("dry-run", "--ticks", "2", "--root", str(active_root), "--json")
        self.assertEqual((a_code, a_err), (0, ""), f"active dry-run failed: out={a_out!r} err={a_err!r}")
        a_data = json.loads(a_out)
        self.assertEqual(a_data["ledger_writes"], 0)
        self.assertEqual(a_data["ticks_executed"], 2)
        for dec in a_data["decisions"]:
            self.assertIn(dec["actions_advanced"], (0, 1))
            self.assertEqual(dec["ledger_writes"], 0)
        self.assertEqual(a_data["decisions"][0]["action"], "dispatch")
        self.assertEqual(a_data["decisions"][0]["actions_advanced"], 1)
        self.assertEqual(a_data["decisions"][1]["action"], "noop")
        self.assertEqual(a_data["decisions"][1]["actions_advanced"], 0)
        self.assertEqual(_ledger_snapshot(active_root), snap_before)
        self.assertEqual(store.verify(), snap_before[2])

        # F-02 guard: missing or drifted drawing text must NOT predict dispatch (matches WakeService).
        missing_root = Path(self.enterContext(TemporaryDirectory())).resolve()
        _seed_active_task_ledger(missing_root, at=NOW, with_drawing_file=False)
        with patch.object(supervisor.clock, "utc_now", return_value=t_run):
            m_code, m_out, m_err = _run_cli("dry-run", "--ticks", "1", "--root", str(missing_root), "--json")
        self.assertEqual((m_code, m_err), (0, ""))
        m_data = json.loads(m_out)
        self.assertEqual(m_data["decisions"][0]["action"], "noop")
        self.assertEqual(m_data["decisions"][0]["reason"], "drawing_unverified_or_drift")
        self.assertEqual((m_data["actions_advanced"], m_data["ledger_writes"]), (0, 0))

        # F-03 guard: task.unblocked(to="current") is recognized as dispatchable active task (R11 parity with ledger_view).
        store.append(
            "task.blocked", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01"},
            {"drawing_id": "DRW-0029", "task_id": "T01", "code": "BLOCK_VERDICT_CONFLICT", "suggested_action": "review", "default_if_ignored": "wait"},
            at=(NOW + timedelta(seconds=10)).isoformat(),
        )
        store.append(
            "task.unblocked", SUPERVISOR_ACTOR, {"kind": "task", "id": "DRW-0029/T01"},
            {"drawing_id": "DRW-0029", "task_id": "T01", "to": "current", "reason": "resolved"},
            at=(NOW + timedelta(seconds=15)).isoformat(),
        )
        with patch.object(supervisor.clock, "utc_now", return_value=t_run):
            u_code, u_out, u_err = _run_cli("dry-run", "--ticks", "1", "--root", str(active_root), "--json")
        self.assertEqual((u_code, u_err), (0, ""))
        u_data = json.loads(u_out)
        self.assertEqual(u_data["decisions"][0]["action"], "dispatch")
        self.assertEqual(u_data["decisions"][0]["target"], "DRW-0029/T01")

        # F-06 guard: input_hash binds event content AND tick_interval_s (T01 vs T02 and 2s vs 3s yield distinct hashes).
        r_t1 = Path(self.enterContext(TemporaryDirectory())).resolve()
        r_t2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        s_t1 = _seed_active_task_ledger(r_t1, at=NOW, task_id="T01", task_ids=("T01", "T02"))
        s_t2 = _seed_active_task_ledger(r_t2, at=NOW, task_id="T02", task_ids=("T01", "T02"))
        with patch.object(supervisor.clock, "utc_now", return_value=t_run):
            _, o1, _ = _run_cli("dry-run", "--ticks", "1", "--root", str(r_t1), "--json")
            _, o2, _ = _run_cli("dry-run", "--ticks", "1", "--root", str(r_t2), "--json")
        d1, d2 = json.loads(o1), json.loads(o2)
        self.assertEqual((d1["head_seq"], d2["head_seq"]), (6, 6))
        self.assertNotEqual(d1["decisions"][0]["target"], d2["decisions"][0]["target"])
        self.assertNotEqual(d1["input_hash"], d2["input_hash"])
        sj = _require_judge(self)
        ev_t1, facts_t1 = s_t1.verified_events(), next_route.collect_facts(r_t1, events=s_t1.verified_events())
        self.assertNotEqual(
            sj.plan_dry_run_ticks(ev_t1, ticks=2, now=t_run, facts=facts_t1, tick_interval_s=2).input_hash,
            sj.plan_dry_run_ticks(ev_t1, ticks=2, now=t_run, facts=facts_t1, tick_interval_s=3).input_hash,
        )
        # F-06 guard for run_round: actual events_provider snapshots & signals_by_tick are bound in input_hash.
        ev_t2 = s_t2.verified_events()
        rr_loop = sj.DeterministicTickLoop()
        rr1 = rr_loop.run_round(ev_t1, start_now=t_run, judge=sj.FakeJudge(), max_ticks=1, events_provider=lambda: ev_t1)
        rr2 = rr_loop.run_round(ev_t1, start_now=t_run, judge=sj.FakeJudge(), max_ticks=1, events_provider=lambda: ev_t2)
        self.assertNotEqual(rr1.input_hash, rr2.input_hash)
        rs1 = rr_loop.run_round(ev_t1, start_now=t_run, judge=sj.FakeJudge(), max_ticks=1, signals_by_tick={1: ({"kind": "select_channel", "payload": {"channel": "c1"}},)})
        rs2 = rr_loop.run_round(ev_t1, start_now=t_run, judge=sj.FakeJudge(), max_ticks=1, signals_by_tick={1: ({"kind": "select_channel", "payload": {"channel": "c2"}},)})
        self.assertNotEqual(rs1.input_hash, rs2.input_hash)

    def test_invalid_ticks_rejected(self) -> None:
        """W-01 negative: invalid/oversized/huge-digit --ticks rejected with E_FIELD_OUT_OF_RANGE (exit 2), zero writes."""
        _require_judge(self)
        before = _ledger_snapshot(self.root)
        for bad in ("0", "-1", "abc", "", "1.5", "1001", "1000000", "9" * 5000):
            with self.subTest(ticks=bad[:16]):
                with patch.object(supervisor.clock, "utc_now", return_value=NOW):
                    code, out, err = _run_cli("dry-run", "--ticks", bad, "--root", str(self.root))
                self.assertEqual(code, 2, f"expected exit 2 for --ticks {bad[:16]!r}, got {code}: out={out!r} err={err!r}")
                self.assertEqual(out, "")
                self.assertIn("E_FIELD_OUT_OF_RANGE", err)
                self.assertEqual(_ledger_snapshot(self.root), before)
                self.assertFalse((self.root / "run" / "supervisor").exists())

        # F-04 regression: existing logs --tail also rejects 4301+ digit integers cleanly without ValueError traceback.
        l_code, l_out, l_err = _run_cli("logs", "--tail", "9" * 5000, "--root", str(self.root))
        self.assertEqual((l_code, l_out), (2, ""))
        self.assertIn("E_FIELD_OUT_OF_RANGE", l_err)


class JudgeContract(unittest.TestCase):
    """AC-16 & W-02: replaceable offline FakeJudge full round + code-owned ledger boundary."""

    def test_offline_fake_judge_full_round_all_six_actions_and_code_owned_ledger(self) -> None:
        sj = _require_judge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = _seed_active_task_ledger(root, at=NOW)
        # Pre-seed an operator-authorized grant.recorded in ledger for sign_drawing to consume (never forged by Judge).
        grant_cap = "operator@2026-11-28:design confirmation"
        grant_ev = store.append(
            "grant.recorded", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
            {
                "object": {"kind": "drawing", "id": "DRW-0029", "revision": 1},
                "reason": "operator granted drawing confirmation authority",
                "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                "authorization": grant_cap,
            },
            at=(NOW + timedelta(seconds=6)).isoformat(),
        )
        initial_count = len(store.verified_events())

        self.assertEqual(
            set(sj.JUDGE_ACTION_KINDS),
            {"adjudicate_finding", "insert_repair", "pause_stop", "select_channel", "sign_drawing", "escalate"},
        )

        script = (
            sj.JudgeAction(
                kind="select_channel", target="DRW-0029/T01",
                reason="select offline deterministic worker channel",
                payload={"channel": "offline-fake", "group": "group-1", "worker_type": "code"},
            ),
            sj.JudgeAction(
                kind="adjudicate_finding", target="review:code:D-1",
                reason="finding F-01 confirmed genuine",
                payload={"fid": "F-01", "review_id": "code:D-1", "verdict": "upheld"},
            ),
            sj.JudgeAction(
                kind="insert_repair", target="DRW-0029/T01",
                reason="insert repair for confirmed finding F-01",
                payload={"drawing_id": "DRW-0029", "task_id": "T01", "findings": ["F-01"]},
            ),
            sj.JudgeAction(
                kind="sign_drawing", target="DRW-0029",
                reason="consume existing operator drawing confirmation grant",
                payload={"drawing_id": "DRW-0029", "revision": 1, "capability_ref": grant_cap},
            ),
            sj.JudgeAction(
                kind="escalate", target="DRW-0029/T01",
                reason="notify operator of repeated channel congestion",
                payload={
                    "object": {"kind": "task", "id": "DRW-0029/T01"},
                    "detail": "primary channel deferred twice",
                    "suggested_action": "check secondary channel quota",
                },
            ),
            sj.JudgeAction(
                kind="pause_stop", target="DRW-0029/T01",
                reason="pause task pending human verdict",
                payload={
                    "drawing_id": "DRW-0029", "task_id": "T01",
                    "code": "BLOCK_VERDICT_CONFLICT",
                    "suggested_action": "operator adjudicates conflicting evidence",
                    "default_if_ignored": "stay blocked until operator responds",
                },
            ),
            None,  # idle tick -> noop, zero ledger writes
        )
        judge = sj.FakeJudge(script=script)
        self.assertIsInstance(judge, sj.SupervisorJudge)
        for attr in ("ledger", "ledger_store", "append", "write_ledger", "commit"):
            self.assertFalse(hasattr(judge, attr), f"FakeJudge must not expose write handle {attr!r}")

        committed: list[dict] = []

        def code_side_commit(planned: object) -> dict:
            actor = REVIEWER_ACTOR if planned.actor_role == "reviewer" else SUPERVISOR_ACTOR
            ev = store.append(planned.event_type, actor, planned.obj, planned.payload, at=planned.at)
            committed.append(ev)
            return ev

        # Snapshot exact initial ledger bytes before run_round to verify byte-for-byte determinism on identical event log.
        initial_ledger_bytes = (root / "ledger" / "current.jsonl").read_bytes()
        initial_head_bytes = (root / "ledger" / "HEAD.json").read_bytes()
        loop = sj.DeterministicTickLoop()
        start_now = NOW + timedelta(minutes=1)
        report = loop.run_round(
            store.verified_events(), start_now=start_now, judge=judge, commit_event=code_side_commit,
            max_ticks=len(script), tick_interval_s=2, events_provider=store.verified_events,
        )

        self.assertEqual((report.ticks_executed, report.actions_advanced, report.noop_ticks), (7, 6, 1))
        self.assertEqual(report.selected_channels, ("offline-fake",))
        for dec in report.decisions:
            self.assertIn(dec.actions_advanced, (0, 1))
            if dec.action == "noop":
                self.assertEqual(dec.ledger_writes, 0)
        self.assertEqual([dec.action for dec in report.decisions], [
            "select_channel", "adjudicate_finding", "insert_repair",
            "sign_drawing", "escalate", "pause_stop", "noop",
        ])
        # F-01 check: sign_drawing consumed pre-existing grant_ev["seq"] and wrote ZERO grant.recorded events.
        self.assertEqual(report.decisions[3].consumed_grant_seq, grant_ev["seq"])
        self.assertEqual(report.decisions[3].ledger_writes, 0)
        self.assertEqual([ev["type"] for ev in committed], [
            "finding.adjudicated", "task.repairing", "escalation.raised", "task.blocked",
        ])
        all_events = store.verified_events()
        self.assertEqual(len(all_events), initial_count + 4)
        self.assertEqual(store.verify(), len(all_events))

        # Determinism: identical event stream + fixed clock + fresh FakeJudge produce identical input_hash and decisions.
        root2 = Path(self.enterContext(TemporaryDirectory())).resolve()
        (root2 / "ledger").mkdir(parents=True, exist_ok=True)
        (root2 / "ledger" / "current.jsonl").write_bytes(initial_ledger_bytes)
        (root2 / "ledger" / "HEAD.json").write_bytes(initial_head_bytes)
        store2 = ledger_store.Ledger(root2)
        report2 = loop.run_round(
            store2.verified_events(), start_now=start_now, judge=sj.FakeJudge(script=script),
            commit_event=lambda p: store2.append(
                p.event_type, REVIEWER_ACTOR if p.actor_role == "reviewer" else SUPERVISOR_ACTOR, p.obj, p.payload, at=p.at
            ),
            max_ticks=len(script), tick_interval_s=2, events_provider=store2.verified_events,
        )
        self.assertEqual(report.input_hash, report2.input_hash)
        self.assertEqual([d.to_dict() for d in report.decisions], [d.to_dict() for d in report2.decisions])

    def test_unknown_or_direct_write_action_rejected(self) -> None:
        """W-02 negative: unregistered action, ungranted sign_drawing, unhashable types, or direct-write rejected with E_FIELD_OUT_OF_RANGE."""
        sj = _require_judge(self)
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = _seed_active_task_ledger(root, at=NOW)
        snap_before = _ledger_snapshot(root)
        loop = sj.DeterministicTickLoop()
        commits: list[object] = []

        class _StaticJudge:
            def __init__(self, result: object) -> None:
                self._result = result

            def decide(self, context: object) -> object:
                return self._result

        class _HandleBearingJudge:
            def __init__(self, handle: object) -> None:
                self.ledger = handle

            def decide(self, context: object) -> object:
                return None

        cases = (
            ("unknown_action_kind", _StaticJudge(sj.JudgeAction(kind="ledger.append", target="DRW-0029/T01", reason="sneak append", payload={}))),
            ("direct_write_payload", _StaticJudge(sj.JudgeAction(kind="escalate", target="DRW-0029/T01", reason="sneak flag", payload={"object": {"kind": "task", "id": "DRW-0029/T01"}, "detail": "x", "suggested_action": "y", "direct_write": True}))),
            ("raw_dict_return", _StaticJudge({"type": "task.accepted", "direct_write": True})),
            ("ledger_handle_attribute", _HandleBearingJudge(store)),
            # F-01 negative: sign_drawing without any prior operator grant.recorded in ledger must be rejected.
            ("sign_drawing_without_prior_grant", _StaticJudge(sj.JudgeAction(kind="sign_drawing", target="DRW-0029", reason="forge grant", payload={"drawing_id": "DRW-0029", "revision": 1, "capability_ref": "operator@2026-11-28:design confirmation"}))),
            # F-07 negatives: unhashable JSON list for code / object.kind must raise JudgeError (never raw TypeError).
            ("unhashable_pause_code", _StaticJudge(sj.JudgeAction(kind="pause_stop", target="DRW-0029/T01", reason="bad code type", payload={"drawing_id": "DRW-0029", "task_id": "T01", "code": ["BLOCK_VERDICT_CONFLICT"], "suggested_action": "a", "default_if_ignored": "b"}))),
            ("unhashable_escalate_kind", _StaticJudge(sj.JudgeAction(kind="escalate", target="DRW-0029/T01", reason="bad kind type", payload={"object": {"kind": ["task"], "id": "DRW-0029/T01"}, "detail": "d", "suggested_action": "s"}))),
        )
        for label, bad_judge in cases:
            with self.subTest(case=label):
                with self.assertRaises(sj.JudgeError) as ctx:
                    loop.step(store.verified_events(), now=NOW + timedelta(seconds=30), judge=bad_judge, commit_event=commits.append)
                self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(commits, [])
                self.assertEqual(_ledger_snapshot(root), snap_before)

        # F-09 negative: existing active unrevoked grant with wrong purpose (not "design confirmation") is rejected.
        wrong_purpose_cap = "operator@2026-11-28:review"
        store.append(
            "grant.recorded", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
            {
                "object": {"kind": "drawing", "id": "DRW-0029", "revision": 1},
                "reason": "non-confirmation grant",
                "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                "authorization": wrong_purpose_cap,
            },
            at=(NOW + timedelta(seconds=7)).isoformat(),
        )
        # Also seed a valid design confirmation grant for DRW-0029 so F-10 proves target mismatch is rejected even when DRW-0029 grant exists.
        valid_cap = "operator@2026-11-28:design confirmation"
        store.append(
            "grant.recorded", SUPERVISOR_ACTOR, {"kind": "drawing", "id": "DRW-0029"},
            {
                "object": {"kind": "drawing", "id": "DRW-0029", "revision": 1},
                "reason": "valid confirmation grant for DRW-0029",
                "expires_at": (NOW + timedelta(hours=2)).isoformat(),
                "authorization": valid_cap,
            },
            at=(NOW + timedelta(seconds=8)).isoformat(),
        )
        snap_with_grants = _ledger_snapshot(root)
        for label, bad_judge in (
            ("sign_drawing_wrong_grant_purpose", _StaticJudge(sj.JudgeAction(kind="sign_drawing", target="DRW-0029", reason="misuse review grant", payload={"drawing_id": "DRW-0029", "revision": 1, "capability_ref": wrong_purpose_cap}))),
            ("sign_drawing_target_payload_mismatch", _StaticJudge(sj.JudgeAction(kind="sign_drawing", target="DRW-0030", reason="cross-drawing receipt mismatch", payload={"drawing_id": "DRW-0029", "revision": 1, "capability_ref": valid_cap}))),
        ):
            with self.subTest(case=label):
                with self.assertRaises(sj.JudgeError) as ctx:
                    loop.step(store.verified_events(), now=NOW + timedelta(seconds=30), judge=bad_judge, commit_event=commits.append)
                self.assertEqual(ctx.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(commits, [])
                self.assertEqual(_ledger_snapshot(root), snap_with_grants)


class RetryFold(unittest.TestCase):
    """REQ-08 fold retry/backoff invariants: 15m/1h/3h, deferred exempt from attempts, production returned & ok reset."""

    def test_req08_fold_backoff_tiers_deferred_and_ok_reset(self) -> None:
        sj = _require_judge(self)
        t0 = NOW
        root = Path(self.enterContext(TemporaryDirectory())).resolve()
        store = _seed_active_task_ledger(root, at=t0, with_drawing_file=True)

        def _append_req(did: str, at: datetime, *, run_id: str) -> None:
            store.append(
                ledger_core.DISPATCH_REQUESTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": did},
                {"dispatch_id": did, "kind": "build", "target": "DRW-0029/T01", "runner": {"channel": "offline", "run_id": run_id}, "timeout_s": 60, "prompt": {"path": "p", "sha256": "0" * 64}, "fingerprint": "f"},
                at=at.isoformat(),
            )

        def _append_started(did: str, at: datetime) -> None:
            store.append(
                ledger_core.DISPATCH_STARTED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": did},
                {"dispatch_id": did, "prompt_sha256": "0" * 64},
                at=at.isoformat(),
            )

        # Failure #1: real ledger dispatch.ended(timeout) -> 15m (900s), attempts=1.
        _append_req("D-1", t0 + timedelta(seconds=10), run_id="r-1")
        _append_started("D-1", t0 + timedelta(seconds=12))
        store.append(
            ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-1"},
            {"dispatch_id": "D-1", "outcome": "timeout", "exit_code": None, "error_class": None, "excerpt": {"reason": "timeout"}, "tier": 1, "blocked_code": None},
            at=(t0 + timedelta(minutes=1)).isoformat(),
        )
        s1 = sj.fold_retry_states(store.verified_events(), now=t0 + timedelta(minutes=5))["DRW-0029/T01"]
        self.assertEqual((s1.attempts, s1.consecutive_failures, s1.backoff_tier, s1.backoff_seconds), (1, 1, 1, 900))
        self.assertEqual(s1.next_retry_at, (t0 + timedelta(minutes=16)).isoformat())
        self.assertFalse(s1.retry_ready)
        self.assertEqual(s1.wait_seconds, 660)

        # Backoff cooldown causes dry-run tick with verified drawing facts to return noop/backoff_wait.
        ev1 = store.verified_events()
        facts1 = next_route.collect_facts(root, events=ev1)
        dr = sj.plan_dry_run_ticks(ev1, ticks=1, now=t0 + timedelta(minutes=5), facts=facts1)
        self.assertEqual((dr.ledger_writes, dr.actions_advanced, dr.decisions[0].action, dr.decisions[0].reason, dr.decisions[0].retry_ready), (0, 0, "noop", "backoff_wait", False))

        # Past 15m -> retry_ready becomes True.
        s1_ready = sj.fold_retry_states(ev1, now=t0 + timedelta(minutes=16))["DRW-0029/T01"]
        self.assertTrue(s1_ready.retry_ready)
        self.assertEqual(s1_ready.wait_seconds, 0)

        # Failure #2: real ledger dispatch.deferred -> attempts stays 1, backoff escalates to tier 2 (1h = 3600s).
        t_def = t0 + timedelta(minutes=17)
        _append_req("D-2", t_def, run_id="r-2")
        store.append(
            ledger_core.DISPATCH_DEFERRED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-2"},
            {"dispatch_id": "D-2", "worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "tried_groups": ["g1"], "reason": "overload"},
            at=t_def.isoformat(),
        )
        s2 = sj.fold_retry_states(store.verified_events(), now=t_def + timedelta(minutes=10))["DRW-0029/T01"]
        self.assertEqual((s2.attempts, s2.consecutive_failures, s2.backoff_tier, s2.backoff_seconds), (1, 2, 2, 3600))
        self.assertEqual(s2.next_retry_at, (t_def + timedelta(hours=1)).isoformat())
        self.assertFalse(s2.retry_ready)

        # Failure #3: real ledger dispatch.ended(error) -> attempts becomes 2, backoff escalates to tier 3 (3h = 10800s).
        t_err = t_def + timedelta(hours=1, minutes=5)
        _append_req("D-3", t_err - timedelta(seconds=10), run_id="r-3")
        _append_started("D-3", t_err - timedelta(seconds=5))
        store.append(
            ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-3"},
            {"dispatch_id": "D-3", "outcome": "error", "exit_code": 2, "error_class": "crash", "excerpt": {"reason": "crash"}, "tier": 2, "blocked_code": None},
            at=t_err.isoformat(),
        )
        s3 = sj.fold_retry_states(store.verified_events(), now=t_err + timedelta(hours=1))["DRW-0029/T01"]
        self.assertEqual((s3.attempts, s3.consecutive_failures, s3.backoff_tier, s3.backoff_seconds), (2, 3, 3, 10800))
        self.assertEqual(s3.next_retry_at, (t_err + timedelta(hours=3)).isoformat())

        # Failure #4: deferred -> attempts stays 2, backoff stays capped at 3h (10800s) from new at.
        t_def2 = t_err + timedelta(hours=3, minutes=1)
        _append_req("D-4", t_def2, run_id="r-4")
        store.append(
            ledger_core.DISPATCH_DEFERRED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-4"},
            {"dispatch_id": "D-4", "worker_type": "code", "artifact_kind": "code", "stage": "dispatch", "tried_groups": ["g1"], "reason": "overload"},
            at=t_def2.isoformat(),
        )
        s4 = sj.fold_retry_states(store.verified_events(), now=t_def2 + timedelta(minutes=1))["DRW-0029/T01"]
        self.assertEqual((s4.attempts, s4.consecutive_failures, s4.backoff_tier, s4.backoff_seconds), (2, 4, 3, 10800))
        self.assertEqual(s4.next_retry_at, (t_def2 + timedelta(hours=3)).isoformat())

        # F-05 fix: failed outcome="returned" (exit_code=1 / terminal_state="failed") does NOT reset backoff.
        t_bad_ret = t_def2 + timedelta(hours=3, minutes=10)
        _append_req("D-4b", t_bad_ret - timedelta(seconds=10), run_id="r-4b")
        _append_started("D-4b", t_bad_ret - timedelta(seconds=5))
        store.append(
            ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-4b"},
            {"dispatch_id": "D-4b", "outcome": "returned", "exit_code": 1, "error_class": None, "excerpt": {"terminal_state": "failed"}, "tier": 2, "blocked_code": None},
            at=t_bad_ret.isoformat(),
        )
        s4b = sj.fold_retry_states(store.verified_events(), now=t_bad_ret + timedelta(minutes=1))["DRW-0029/T01"]
        self.assertEqual((s4b.attempts, s4b.consecutive_failures, s4b.backoff_tier), (3, 5, 3))

        # F-05 fix: real production ledger event outcome="returned" (exit_code=0, error_class=None, ready_to_accept) resets both attempts and backoff to 0!
        t_ok = t_bad_ret + timedelta(hours=4)
        _append_req("D-5", t_ok - timedelta(seconds=10), run_id="r-5")
        _append_started("D-5", t_ok - timedelta(seconds=5))
        store.append(
            ledger_core.DISPATCH_ENDED, SUPERVISOR_ACTOR, {"kind": "dispatch", "id": "D-5"},
            {"dispatch_id": "D-5", "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"terminal_state": "ready_to_accept"}, "tier": None, "blocked_code": None},
            at=t_ok.isoformat(),
        )
        all_ev = store.verified_events()
        self.assertEqual(store.verify(), len(all_ev))
        s_ok = sj.fold_retry_states(all_ev, now=t_ok + timedelta(seconds=1))["DRW-0029/T01"]
        self.assertEqual((s_ok.attempts, s_ok.consecutive_failures, s_ok.backoff_tier, s_ok.backoff_seconds), (0, 0, 0, 0))
        self.assertIsNone(s_ok.next_retry_at)
        self.assertTrue(s_ok.retry_ready)

        # Future events after injected `now` are ignored.
        s_past = sj.fold_retry_states(all_ev, now=t_def2 + timedelta(minutes=1))["DRW-0029/T01"]
        self.assertEqual((s_past.attempts, s_past.consecutive_failures, s_past.backoff_tier), (2, 4, 3))

        # Naive clock is rejected with E_FIELD_OUT_OF_RANGE.
        with self.assertRaises(sj.JudgeError) as naive_ctx:
            sj.fold_retry_states(all_ev, now=datetime(2026, 11, 28, 10, 0, 0))
        self.assertEqual(naive_ctx.exception.code, "E_FIELD_OUT_OF_RANGE")

        # Signal-driven FakeJudge default policy works offline without a script.
        sig_judge = sj.FakeJudge()
        sig_dec = sj.DeterministicTickLoop().step(
            all_ev, now=t_ok + timedelta(minutes=1), judge=sig_judge,
            signals=({"kind": "select_channel", "target": "DRW-0029/T01", "payload": {"channel": "offline-sig"}},),
        )
        self.assertEqual((sig_dec.action, sig_dec.actions_advanced, sig_dec.selected_channel, sig_dec.ledger_writes), ("select_channel", 1, "offline-sig", 0))


if __name__ == "__main__":
    unittest.main()
