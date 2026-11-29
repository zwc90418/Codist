"""DRW-0033/T01 原子性回归：争议事件与债表状态同锁原子（REQ-169 / AC-195）。

覆盖 W-01（锁前争议/并发登记不覆盖 closed→waived）、W-02（CLI 单次持锁、热/冷同序 ledger→p2）、
写盘/首次验链失败与消费返回值、F-01 三态独立用例（已落盘含段尾核对/确定没落盘/真不可核）及前报校验与轮次守卫。
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest import mock

from codist import agents_config, code_bundle, review, review_channel, review_debt, review_lenses, review_report
from codist.ledger_core import LedgerBusy
from codist.ledger_store import Ledger


def _row(item_id: str, *, severity: str = "p2", status: str = "open", owner: str = "supervisor", due: str = "2026-12-31", waiver: dict[str, str] | None = None) -> dict[str, object]:
    row: dict[str, object] = {"id": item_id, "severity": severity, "status": status, "owner": owner, "due": due, "artifact": "DRW-0033/T01:src/codist/review_debt.py:1", "summary": "dispute atomic regression"}
    return row | ({"waiver": dict(waiver)} if waiver is not None else {})


def _seed_ledger(root: Path) -> Ledger:
    store = Ledger(root)
    store.append("note.recorded", {"role": "worker", "id": "test"}, {"kind": "note", "id": "seed"}, {"note_id": "seed", "kind": "note", "text": "seed", "affects_current": False}, at="2026-11-27T17:00:00+08:00")
    return store


def _write_pending(root: Path, fid: str, review_id: str, **overrides: object) -> Path:
    path = review_debt._pending_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"fid": fid, "review_id": review_id, "event_type": "finding.disputed", "match_review": False, "prev_status": "open"} | overrides
    review_debt._replace_p2(path, [rec])
    return path


def _dispute_events(root: Path, fid: str) -> list[dict[str, object]]:
    wanted = fid.strip().casefold()
    return [ev for ev in Ledger(root).verified_events() if ev.get("type") == "finding.disputed" and str((ev.get("payload") or {}).get("fid", "")).strip().casefold() == wanted]


def _cli_argue(root: Path, fid: str, rid: str, *extra: str, reason: str = "反证 reviews/x.md") -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = review.main(["argue", "--fid", fid, "--reason", reason, "--review-id", rid, "--root", str(root), *extra])
    return code, out.getvalue(), err.getvalue()


def _debt_lock_is_held(root: Path) -> bool:
    lock_path = review_debt.p2_path(root).with_name(review_debt.P2_PATH.name + ".lock")
    if not lock_path.exists(): return False
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try: review_debt._flock(fd, False)
        except (PermissionError if os.name == "nt" else BlockingIOError): return True
        review_debt._flock(fd, True)
        return False
    finally: os.close(fd)


def _status_of(root: Path, item_id: str) -> str:
    return str({str(item["id"]): item for item in review_debt.p2_rows(root)}[item_id]["status"])


def _fail_second_verify():
    calls, real_verify = 0, Ledger.verified_events
    def _fn(self_ledger: Ledger) -> list[dict[str, object]]:
        nonlocal calls
        calls += 1
        if calls > 1: raise OSError("second verify failed")
        return real_verify(self_ledger)
    return _fn


def _run_pair(first_fn, other_fn, first_tid: list[int] | None = None) -> tuple[list[BaseException], list[BaseException]]:
    first_errs: list[BaseException] = []
    other_errs: list[BaseException] = []
    def _wrap(fn, errs: list[BaseException], record_tid: bool = False) -> None:
        if record_tid and first_tid is not None:
            first_tid.append(threading.get_ident())
        try: fn()
        except BaseException as exc: errs.append(exc)
    ta, tb = threading.Thread(target=_wrap, args=(first_fn, first_errs, True)), threading.Thread(target=_wrap, args=(other_fn, other_errs))
    ta.start(); tb.start(); ta.join(timeout=10.0); tb.join(timeout=10.0)
    return first_errs, other_errs


def _interleave_before_flock(test: unittest.TestCase, first_fn, concurrent_fn) -> tuple[list[BaseException], list[BaseException]]:
    paused, done = threading.Event(), threading.Event()
    first_tid: list[int] = []
    real_flock = review_debt._flock
    def pause_lock(fd: int, unlock: bool) -> None:
        if not unlock and first_tid and threading.get_ident() == first_tid[0] and not paused.is_set():
            paused.set(); test.assertTrue(done.wait(timeout=5.0), "并发线程超时未完成")
        real_flock(fd, unlock)
    def run_other() -> None:
        try:
            test.assertTrue(paused.wait(timeout=5.0), "首线程未进入拿锁前窗口")
            concurrent_fn()
        finally: done.set()
    with mock.patch.object(review_debt, "_flock", side_effect=pause_lock):
        return _run_pair(first_fn, run_other, first_tid)


class Atomic(unittest.TestCase):
    """DRW-0033/T01 争议与债表状态同锁原子性回归。"""

    def _check_ro_then_reconcile(self, root: Path, fid: str, exp_status: str, exp_cnt: int) -> None:
        before_files = sorted(p.name for p in (root / "reviews").iterdir())
        before_bytes = review_debt.p2_path(root).read_bytes()
        with mock.patch.object(review_debt, "_p2_lock", side_effect=AssertionError("只读投影不得取写锁")):
            _doc, pres = review_debt._read_p2(root)
            self.assertEqual((pres, _status_of(root, fid), sorted(p.name for p in (root / "reviews").iterdir()), review_debt.p2_path(root).read_bytes()), (True, exp_status, before_files, before_bytes))
        review_debt.reconcile_pending(root)
        self.assertEqual((_status_of(root, fid), len(_dispute_events(root, fid)), review_debt._pending_path(root).exists()), (exp_status, exp_cnt, False))

    def _check_append_fail(self, root: Path, fid: str, rid: str, fail_attr: str, dual: bool, exp_status: str, exp_cnt: int) -> None:
        with contextlib.ExitStack() as stack:
            stack.enter_context(mock.patch.object(Ledger, fail_attr, side_effect=OSError(f"{fail_attr} failed")))
            if dual:
                stack.enter_context(mock.patch.object(Ledger, "verified_events", side_effect=_fail_second_verify(), autospec=True))
            with self.assertRaises(OSError) as caught:
                review.argue(root, fid=fid, review_id=rid, reason="反证", evidence=["reviews/x.md"], at="2026-11-27T17:16:00+08:00")
        self.assertNotIsInstance(caught.exception, review_debt.ArguePersistError)
        self.assertEqual((_status_of(root, fid), len(_dispute_events(root, fid)), review_debt._pending_path(root).exists()), (exp_status, exp_cnt, False))

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="codist-argue-atomic-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_dispute_before_lock_is_observed(self) -> None:
        """W-01：核销、并发登记与 argue 串行；窗口内争议不漏且已核销 closed 不被旧快照 waived 覆盖（F-02）。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-0001"), _row("P2-0002"), _row("P2-0003"), _row("P2-0004")])

        before_replace, release_replace = threading.Event(), threading.Event()
        argue_entered, argue_appended = threading.Event(), threading.Event()
        close_tid: list[int] = []
        argue_res: list[dict[str, object]] = []
        real_replace, real_append = os.replace, Ledger.append

        def paused_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
            if close_tid and threading.get_ident() == close_tid[0] and Path(dst) == review_debt.p2_path(self.root) and not before_replace.is_set():
                before_replace.set()
                self.assertTrue(release_replace.wait(timeout=5.0))
            real_replace(src, dst)

        def tracked_append(self_ledger: Ledger, event_type: str, *args: object, **kwargs: object) -> dict[str, object]:
            out = real_append(self_ledger, event_type, *args, **kwargs)
            if event_type == "finding.disputed": argue_appended.set()
            return out

        def arguer() -> None:
            self.assertTrue(before_replace.wait(timeout=5.0))
            argue_entered.set()
            argue_res.append(review.argue(self.root, fid="P2-0001", review_id="RV-01", reason="证据不成立", evidence=["reviews/RV-01/argue/p2-0001.md"], at="2026-11-27T17:10:00+08:00"))

        def release_after_probe() -> None:
            self.assertTrue(argue_entered.wait(timeout=5.0))
            appended_while_locked.append(argue_appended.wait(timeout=0.15))
            release_replace.set()

        appended_while_locked: list[bool] = []
        with mock.patch.object(os, "replace", side_effect=paused_replace), mock.patch.object(Ledger, "append", side_effect=tracked_append, autospec=True):
            probe = threading.Thread(target=release_after_probe); probe.start()
            close_errs, argue_errs = _run_pair(lambda: review_debt.close_p2(self.root, "P2-0001"), arguer, close_tid)
            probe.join(timeout=10.0)

        self.assertEqual((close_errs, appended_while_locked, _status_of(self.root, "P2-0001"), _dispute_events(self.root, "P2-0001"), argue_res), ([], [False], "closed", [], []))
        self.assertEqual((len(argue_errs), type(argue_errs[0]), getattr(argue_errs[0], "code", None)), (1, review.ArgueError, "E_FIELD_OUT_OF_RANGE"))

        argue2_res: list[dict[str, object]] = []
        close2_errs, argue2_errs = _interleave_before_flock(self, lambda: review_debt.close_p2(self.root, "P2-0002"), lambda: argue2_res.append(review.argue(self.root, fid="P2-0002", review_id="RV-02", reason="窗口内争议", evidence=["reviews/RV-02/argue/p2-0002.md"], at="2026-11-27T17:11:00+08:00")))
        self.assertEqual((argue2_errs, argue2_res[0]["status"], _status_of(self.root, "P2-0002"), len(_dispute_events(self.root, "P2-0002"))), ([], "argued", "argued", 1))
        self.assertEqual((type(close2_errs[0]), "E_DECISION_MISSING" in str(close2_errs[0])), (ValueError, True))

        waiver = {"authorization": "operator@2026-11-27:risk", "expires_at": "2026-12-01T00:00:00+08:00"}
        e1, e2 = _interleave_before_flock(self, lambda: review_debt.add_rows(self.root, [_row("P2-0003", status="closed")]), lambda: review.argue(self.root, fid="P2-0003", review_id="RV-03", reason="并发争议", evidence=["reviews/RV-03/argue/p2-0003.md"], at="2026-11-27T17:11:30+08:00"))
        e3, e4 = _interleave_before_flock(self, lambda: review_debt.add_rows(self.root, [_row("P2-0004", status="waived", waiver=waiver)]), lambda: review_debt.close_p2(self.root, "P2-0004"))
        self.assertEqual((e1 + e2 + e3 + e4, _status_of(self.root, "P2-0003"), _status_of(self.root, "P2-0004")), ([], "argued", "closed"))
        self.assertNotIn("waiver", next(r for r in review_debt.p2_rows(self.root) if r["id"] == "P2-0004"))
        gate_findings = review_debt.closure_gate(self.root, now="2027-01-01T00:00:00+08:00")
        self.assertTrue(any(item["code"] == "E_MILESTONE_NOT_READY" and "P2-0002" in item["message"] for item in gate_findings))
        self.assertFalse(any("P2-0004" in item["message"] for item in gate_findings))

    def test_cli_argue_holds_debt_lock(self) -> None:
        """W-02：CLI argue 写账本期间持债表锁且单次持锁；首次建账 API 与 CLI 同锁序 ledger→p2（F-03）。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-0001")])
        lock_states, acquires = [], []
        real_append, real_flock = Ledger.append, review_debt._flock
        def probe_append(self_ledger: Ledger, event_type: str, *args: object, **kwargs: object) -> dict[str, object]:
            if event_type == "finding.disputed": lock_states.append(_debt_lock_is_held(self.root))
            return real_append(self_ledger, event_type, *args, **kwargs)
        def count_flock(fd: int, unlock: bool) -> None:
            real_flock(fd, unlock)
            if not unlock: acquires.append(1)
        with (
            mock.patch.object(Ledger, "append", side_effect=probe_append, autospec=True),
            mock.patch.object(review_debt, "_flock", side_effect=count_flock),
            mock.patch.object(review_debt, "set_status", side_effect=AssertionError("CLI argue 不得单独调 set_status")),
        ):
            code, out, err = _cli_argue(self.root, "P2-0001", "RV-01", "--at", "2026-11-27T17:12:00+08:00", reason="证据见 reviews/RV-01/argue/p2-0001.md")
        self.assertEqual((code, lock_states, len(acquires)), (0, [True], 1), err)
        self.assertIn("status=argued", out)
        self.assertEqual((_status_of(self.root, "P2-0001"), len(_dispute_events(self.root, "P2-0001")), _debt_lock_is_held(self.root)), ("argued", 1, False))

        cold = self.root / "cold-order"
        review_debt.add_rows(cold, [_row("P2-COLD")])
        self.assertFalse((cold / "ledger").exists())
        lock_order: list[str] = []
        real_locked, real_p2_lock = Ledger.locked, review_debt._p2_lock
        @contextlib.contextmanager
        def trace_cm(label: str, cm, arg):
            lock_order.append(label)
            with cm(arg) as val: yield val
        with mock.patch.object(Ledger, "locked", lambda s: trace_cm("ledger", real_locked, s)), mock.patch.object(review_debt, "_p2_lock", lambda r: trace_cm("p2", real_p2_lock, r)):
            result = review.argue(cold, fid="P2-COLD", review_id="RV-COLD", reason="冷启动同序", evidence=["reviews/x.md"], at="2026-11-27T17:12:30+08:00")
        self.assertEqual((lock_order, result["status"]), (["ledger", "p2"], "argued"))
        review_debt.add_rows(self.root, [_row("P2-BUSY")])
        with Ledger(self.root).locked(), mock.patch.object(review_debt, "_replace_p2", side_effect=AssertionError("账本忙时不得先写债表")), self.assertRaises(LedgerBusy):
            review.argue(self.root, fid="P2-BUSY", review_id="RV-BUSY", reason="反证", evidence=["reviews/x.md"])
        self.assertEqual(_status_of(self.root, "P2-BUSY"), "open")

    def test_status_write_failure_leaves_no_partial_dispute(self) -> None:
        """债表落盘/首次验链失败均上抛不留半截；评审入口消费返回值且不放宽已清拒绝判据。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-0001"), _row("P2-0002"), _row("P2-CLOSED", status="closed")])
        real_replace = os.replace

        def p2_replace_hook(after: bool, exc: BaseException):
            def _hook(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
                if after: real_replace(src, dst)
                if Path(dst) == review_debt.p2_path(self.root): raise exc
                if not after: real_replace(src, dst)
            return _hook

        with mock.patch.object(os, "replace", side_effect=p2_replace_hook(False, OSError("injected debt replace failure"))):
            with self.assertRaises(OSError):
                review.argue(self.root, fid="P2-0001", review_id="RV-FAIL-1", reason="反证", evidence=["reviews/x.md"], at="2026-11-27T17:13:00+08:00")
            code, _out, err = _cli_argue(self.root, "P2-0001", "RV-FAIL-2", "--at", "2026-11-27T17:14:00+08:00")
        self.assertEqual((code, _status_of(self.root, "P2-0001"), _dispute_events(self.root, "P2-0001"), review_debt._pending_path(self.root).exists()), (3, "open", [], False))

        # F-04：主表 os.replace 已生效但返回前遇 KeyboardInterrupt，必须保留 WAL；只读投影返回 open 且不写盘，持锁恢复回滚 open。
        with mock.patch.object(os, "replace", side_effect=p2_replace_hook(True, KeyboardInterrupt("interrupted after replace"))), self.assertRaises(KeyboardInterrupt):
            review.argue(self.root, fid="P2-0001", review_id="RV-INT", reason="反证", evidence=["reviews/x.md"])
        self.assertEqual((review_debt._read_p2_raw(self.root)[0]["items"][0]["status"], review_debt._pending_path(self.root).exists()), ("argued", True))
        self._check_ro_then_reconcile(self.root, "P2-0001", "open", 0)

        with mock.patch.object(Ledger, "verified_events", side_effect=OSError("injected verify failure")), mock.patch.object(Ledger, "append") as m_app:
            with self.assertRaises(OSError):
                review.argue(self.root, fid="P2-0002", review_id="RV-VER", reason="反证", evidence=["reviews/x.md"])
        self.assertEqual((m_app.call_count, _status_of(self.root, "P2-0002")), (0, "open"))

        fake_event = {"seq": 99, "payload": {"fid": "P2-0001", "review_id": "RV-RET", "reason": "反证", "evidence": ["reviews/x.md"]}, "actor": {"role": "worker"}}
        with mock.patch.object(review_debt, "argue", return_value=(fake_event, _row("P2-0001", status="closed"))):
            with self.assertRaises(review.ArgueError):
                review.argue(self.root, fid="P2-0001", review_id="RV-RET", reason="反证", evidence=["reviews/x.md"])
            code, _out, err = _cli_argue(self.root, "P2-0001", "RV-RET")
            self.assertEqual(code, 3, err)

        with self.assertRaises(review.ArgueError) as caught:
            review.argue(self.root, fid="P2-CLOSED", review_id="RV-CLOSED", reason="反证", evidence=["reviews/x.md"])
        self.assertEqual((caught.exception.code, _dispute_events(self.root, "P2-CLOSED")), ("E_FIELD_OUT_OF_RANGE", []))

    def test_append_failure_persisted_keeps_argued(self) -> None:
        """F-01 三态①（已落盘）：_write_head 失败后，无论二次验链成功还是降级段尾核对，均确认已落盘并保留 argued。"""
        for target_root, fid, rid, dual in ((self.root, "P2-PERSIST", "RV-HEAD", False), (self.root / "tail-persist", "P2-PERSIST-TAIL", "RV-TAIL", True)):
            _seed_ledger(target_root); review_debt.add_rows(target_root, [_row(fid)])
            self._check_append_fail(target_root, fid, rid, "_write_head", dual, "argued", 1)

    def test_append_failure_not_persisted_rolls_back(self) -> None:
        """F-01 三态②（确定没落盘）：append 写前抛错（含二次验链抛错但段未增长）均确认未落盘并回滚 open。"""
        _seed_ledger(self.root); review_debt.add_rows(self.root, [_row("P2-NOP"), _row("P2-NOP-TAIL")])
        for fid, rid, dual in (("P2-NOP", "RV-NOP", False), ("P2-NOP-TAIL", "RV-NOP2", True)):
            self._check_append_fail(self.root, fid, rid, "append", dual, "open", 0)

    def test_append_failure_unverified_rolls_back_with_structured_error(self) -> None:
        """F-01 三态③（判不了）与 F-03/F-05：不可核落恢复记录并按账本自动对账；段尾假链被 verify_chain 拒绝。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-UNVER"), _row("P2-RBFAIL")])

        # (a)-(c) 不可核（写前失败 API/CLI 及已落账+_write_head 失败）：保留 WAL；只读投影（L4 _read_p2）不写盘不删 WAL，持锁恢复落盘并删 WAL。
        p_root = self.root / "unver-persisted"
        _seed_ledger(p_root); review_debt.add_rows(p_root, [_row("P2-UNVER-W")])
        for target_root, fid, rid, mode, fail_attr, exp_status, exp_cnt in (
            (self.root, "P2-UNVER", "RV-UNV", "api", "append", "open", 0),
            (self.root, "P2-UNVER", "RV-UNV-CLI", "cli", "append", "open", 0),
            (p_root, "P2-UNVER-W", "RV-UNV-W", "api", "_write_head", "argued", 1),
        ):
            with mock.patch.object(Ledger, "verified_events", side_effect=_fail_second_verify(), autospec=True), mock.patch.object(Ledger, fail_attr, side_effect=OSError(f"{fail_attr} failed")), mock.patch.object(review_debt, "_tail_state", side_effect=OSError("tail unreadable")):
                if mode == "api":
                    with self.assertRaises(review_debt.ArguePersistError) as caught:
                        review.argue(target_root, fid=fid, review_id=rid, reason="反证", evidence=["reviews/x.md"], at="2026-11-27T17:16:00+08:00")
                    self.assertEqual((caught.exception.code, caught.exception.state, caught.exception.rolled_back, caught.exception.pending), ("E_LEDGER_BUSY", "unverified", False, True))
                else:
                    code, out, err = _cli_argue(target_root, fid, rid, "--json")
                    payload = json.loads(out)
                    self.assertEqual((code, payload[0]["code"], payload[0]["state"], payload[0]["rolled_back"], payload[0]["pending"]), (3, "E_LEDGER_BUSY", "unverified", False, True))
                    self.assertNotIn("发布 argue 反证失败", err)
            self._check_ro_then_reconcile(target_root, fid, exp_status, exp_cnt)

        # (d) F-05/F-08：伪造 prev_hash 被 verify_chain 拒绝；对账遇真实 LedgerError 保留 WAL 并返回结构化阻塞。
        from codist.ledger_core import envelope_hash
        f_root = self.root / "forged-tail"
        store = _seed_ledger(f_root); snap = review_debt._ledger_snap(store)
        review_debt.add_rows(f_root, [_row("P2-F", status="argued")])
        forged = {"v": 1, "seq": 2, "event_id": "01999999-0000-7000-8000-000000000001", "type": "finding.disputed", "at": "2026-11-27T17:20:00+08:00", "actor": {"role": "worker", "id": "x"}, "object": {"kind": "review", "id": "RV-F", "rev": 1}, "cause_seq": None, "payload": {"fid": "P2-F", "reason": "r", "review_id": "RV-F"}, "prev_hash": "f" * 64}
        forged["hash"] = envelope_hash(forged)
        with store.path.open("ab") as fh: fh.write((json.dumps(forged, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        with self.assertRaises(Exception):
            review_debt._tail_state(store, snap, 2, store.events()[0]["hash"], "finding.disputed", "P2-F", "RV-F", False)
        _write_pending(f_root, "P2-F", "RV-F")
        f8_gate, (f8_probs, f8_pres) = review_debt.closure_gate(f_root), review_debt.p2_problems(f_root)
        self.assertEqual((f8_gate[0]["code"], f8_gate[0]["path"], f8_probs[0]["code"], f8_pres, review_debt._pending_path(f_root).exists(), review_debt.p2_state(f_root)["state"]), ("E_SEGMENT_TAMPERED", "/ledger", "E_SEGMENT_TAMPERED", True, True, "malformed"))

        # (e) F-06/F-02 前写日志与无锁读者一致快照：写 pending 失败不改债表；并发读者不得看见未提交 argued；回滚/删 WAL 失败均由写侧自愈。
        real_replace, pend_path = review_debt._replace_p2, review_debt._pending_path(self.root)
        with mock.patch.object(review_debt, "_replace_p2", side_effect=lambda p, d: (_ for _ in ()).throw(OSError("wal fail")) if p == pend_path else real_replace(p, d)):
            code_wal, _o, _e = _cli_argue(self.root, "P2-RBFAIL", "RV-WAL", "--json")
        self.assertEqual((code_wal, _status_of(self.root, "P2-RBFAIL"), _dispute_events(self.root, "P2-RBFAIL"), pend_path.exists()), (3, "open", [], False))
        # F-02 并发交错：读者先看到无 pending 后暂停，写者发布 WAL+argued 停在 append 前，读者恢复后重试投影为 open（绝不见未提交 argued）。
        r_paused, w_staged, r_done = threading.Event(), threading.Event(), threading.Event()
        real_ptext, r_tid, r_out = review_debt._pending_text, [], []
        def pause_reader(p: Path) -> str | None:
            res = real_ptext(p)
            if r_tid and threading.get_ident() == r_tid[0] and res is None and not r_paused.is_set():
                r_paused.set(); self.assertTrue(w_staged.wait(timeout=5.0))
            return res
        def stage_append(*_a: object, **_kw: object) -> dict[str, object]:
            w_staged.set(); self.assertTrue(r_done.wait(timeout=5.0)); raise OSError("append aborted")
        with mock.patch.object(review_debt, "_pending_text", side_effect=pause_reader), mock.patch.object(Ledger, "append", side_effect=stage_append):
            r_errs, w_errs = _run_pair(lambda: (r_out.append(_status_of(self.root, "P2-RBFAIL")), r_done.set()), lambda: (self.assertTrue(r_paused.wait(timeout=5.0)), review.argue(self.root, fid="P2-RBFAIL", review_id="RV-F2", reason="反证", evidence=["reviews/x.md"])), r_tid)
        self.assertEqual((r_errs, r_out, type(w_errs[0]), _status_of(self.root, "P2-RBFAIL"), _dispute_events(self.root, "P2-RBFAIL"), pend_path.exists()), ([], ["open"], OSError, "open", [], False))
        calls = [0]
        def fail_rollback(path: Path, doc: object) -> None:
            calls[0] += 1
            if calls[0] == 3: raise OSError("rollback write failed")
            real_replace(path, doc)
        with mock.patch.object(Ledger, "append", side_effect=OSError("append failed")), mock.patch.object(review_debt, "_replace_p2", side_effect=fail_rollback):
            code_rb, out_rb, _e = _cli_argue(self.root, "P2-RBFAIL", "RV-RB", "--json")
        rb = json.loads(out_rb)[0]
        self.assertEqual((code_rb, rb["code"], rb["state"], rb["rolled_back"], rb["pending"], pend_path.exists()), (3, "E_LEDGER_BUSY", "not_persisted", False, True, True))
        self._check_ro_then_reconcile(self.root, "P2-RBFAIL", "open", 0)
        with mock.patch.object(review_debt, "_drop_pending"):
            self.assertEqual((review.argue(self.root, fid="P2-RBFAIL", review_id="RV-OK", reason="反证", evidence=["reviews/x.md"])["status"], pend_path.exists()), ("argued", True))
        self._check_ro_then_reconcile(self.root, "P2-RBFAIL", "argued", 1)

        # (f) F-07/F-03：缺主表、缺目标行与非法字段类型（prev_status=[] / match_review='false'）均保留 WAL 并返回 E_REVIEW_DEBT_SHAPE。
        m_root = self.root / "missing-debt"
        _seed_ledger(m_root).append("finding.disputed", {"role": "worker", "id": "t"}, {"kind": "review", "id": "RV-M", "rev": 1}, {"fid": "P2-MISS", "reason": "r", "review_id": "RV-M"})
        _write_pending(m_root, "P2-MISS", "RV-M")
        self.assertEqual((review_debt.closure_gate(m_root)[0]["code"], review_debt.p2_problems(m_root)[0][0]["code"], review_debt._pending_path(m_root).exists()), ("E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_SHAPE", True))
        review_debt._replace_p2(review_debt.p2_path(m_root), {"schema": review_debt.P2_SCHEMA, "items": [_row("P2-OTHER", status="closed")]})
        for ov in ({}, {"prev_status": []}, {"match_review": "false"}):
            _write_pending(m_root, "P2-OTHER" if ov else "P2-MISS", "RV-M", **ov)
            self.assertEqual((review_debt.closure_gate(m_root)[0]["code"], review_debt.p2_problems(m_root)[0][0]["code"], review_debt._pending_path(m_root).exists()), ("E_REVIEW_DEBT_SHAPE", "E_REVIEW_DEBT_SHAPE", True))

    def test_prior_review_validation_and_round_limit(self) -> None:
        """F-02/F-04/F-05：reviews/ 前报先过结构校验，拒绝过旧前报，且覆写轮次后复核上限。"""
        (self.root / "reviews").mkdir(parents=True, exist_ok=True)
        (self.root / "reviews" / "bad-shape.json").write_text(json.dumps({"rubric": [1]}), encoding="utf-8")
        bundle = code_bundle.CodeBundle("DRW-0033", "T01", (), "a" * 64, (), (), {"diff_path": "dispatch/DRW-0033/T01/task.diff"}, "2026-11-27T18:00:00+08:00")
        args = argparse.Namespace(root=str(self.root), type="code", artifact="dispatch/DRW-0033/T01/code-bundle.json", prior_review="reviews/bad-shape.json", at="2026-11-27T18:00:00+08:00")
        cfg = types.SimpleNamespace(max_self_review_rounds=3, review={"code": {}})
        with self.assertRaises(review_lenses.LensError) as caught_shape:
            review._run_report(args, "b" * 64, {}, 10, bundle, ["R4"], (1, "D-1", cfg, ()))
        self.assertEqual(caught_shape.exception.path, "/prior-review")

        # F-02（过旧前报）与 F-04（轮次上限）：在调用 review_once 前分别以 LensError / ConfigError 拒绝。
        for fname, prior_round, completed, exc_type, check in (
            ("reviews/r1.json", 1, 2, review_lenses.LensError, lambda e: self.assertEqual((e.code, e.path), ("E_FIELD_OUT_OF_RANGE", "/prior-review"))),
            ("reviews/r3.json", 3, 3, agents_config.ConfigError, lambda e: self.assertIn("max_rounds_reached", e.message)),
        ):
            with (
                mock.patch.object(review_report, "prior_receipt", return_value=(b"{}", {"input": {"materials": {}}}, b"{}", {"report_sha256": "c" * 64})),
                mock.patch.object(review_lenses, "pins", return_value=(f"dispatch/DRW-0033/T01/review-runs/D-1/{prior_round}/candidate.json", {}, {}, {"round": prior_round})),
                mock.patch.object(review_report, "verify_run_evidence", return_value=None),
                mock.patch.object(review_report, "latest_completed_round", return_value=completed),
                mock.patch.object(review_channel, "review_once", side_effect=AssertionError("非法前报不得触发评审通道")),
            ):
                with self.assertRaises(exc_type) as caught_prior:
                    review._run_report(argparse.Namespace(**(vars(args) | {"prior_review": fname})), "b" * 64, {}, 10, bundle, ["R4"], (3, "D-1", cfg, ()))
            check(caught_prior.exception)

    def test_cli_and_api_share_single_ledger_lock(self) -> None:
        """D-24d8b225 F-05：CLI 与 API 进入 review_debt.argue 时均未自持账本锁，事务起点只由服务决定。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-CLI-LOCK"), _row("P2-API-LOCK")])
        real_locked, real_p2_lock, real_argue = Ledger.locked, review_debt._p2_lock, review_debt.argue

        def trace_entry(invoke) -> tuple[bool, object, list[str]]:
            ledger_held, lock_order, observed = [False], [], []
            @contextlib.contextmanager
            def wrapped_locked(store: Ledger):
                lock_order.append("ledger")
                ledger_held[0] = True
                try:
                    with real_locked(store) as val:
                        yield val
                finally:
                    ledger_held[0] = False
            @contextlib.contextmanager
            def wrapped_p2(root_arg: str | Path):
                lock_order.append("p2")
                with real_p2_lock(root_arg) as val:
                    yield val
            def wrapped_argue(*args: object, **kwargs: object):
                observed.append((ledger_held[0], kwargs.get("ledger_locked")))
                return real_argue(*args, **kwargs)
            with (
                mock.patch.object(Ledger, "locked", wrapped_locked),
                mock.patch.object(review_debt, "_p2_lock", wrapped_p2),
                mock.patch.object(review_debt, "argue", side_effect=wrapped_argue),
            ):
                invoke()
            self.assertEqual(len(observed), 1)
            return observed[0][0], observed[0][1], lock_order

        cli_held, cli_flag, cli_order = trace_entry(lambda: self.assertEqual(
            _cli_argue(self.root, "P2-CLI-LOCK", "RV-CLI-L", "--at", "2026-11-29T05:20:00+08:00", reason="证据见 reviews/x.md")[0], 0
        ))
        api_held, api_flag, api_order = trace_entry(lambda: self.assertEqual(
            review.argue(self.root, fid="P2-API-LOCK", review_id="RV-API-L", reason="证据见 reviews/x.md", evidence=["reviews/x.md"], at="2026-11-29T05:20:01+08:00")["status"], "argued"
        ))
        self.assertEqual((cli_held, cli_flag, cli_order), (False, None, ["ledger", "p2"]))
        self.assertEqual((api_held, api_flag, api_order), (False, None, ["ledger", "p2"]))
        self.assertEqual((_status_of(self.root, "P2-CLI-LOCK"), _status_of(self.root, "P2-API-LOCK")), ("argued", "argued"))

        # R1 F-01：并发重试同一 argue 时，私有临时文件写完同步后再以不覆盖链接发布 pending，不误报 E_CAPABILITY。
        review_debt.add_rows(self.root, [_row("P2-RETRY-PEND")])
        staged_ready, second_done = threading.Event(), threading.Event()
        real_publish = review._publish_no_clobber
        first_tid, results = [], {}

        def pause_before_pending_link(temp: Path, dst: Path, data: bytes) -> str:
            if first_tid and threading.get_ident() == first_tid[0] and dst.name.endswith(".pending") and not staged_ready.is_set():
                staged_ready.set()
                self.assertTrue(second_done.wait(timeout=5.0), "并发重试线程超时未完成")
            return real_publish(temp, dst, data)

        def call_retry(slot: str, wait_first: bool) -> None:
            if wait_first:
                self.assertTrue(staged_ready.wait(timeout=5.0), "首调用未到发布 pending 窗口")
            try:
                results[slot] = _cli_argue(self.root, "P2-RETRY-PEND", "RV-RETRY", "--at", "2026-11-29T05:31:00+08:00", reason="证据见 reviews/x.md")
            finally:
                if wait_first:
                    second_done.set()

        with mock.patch.object(review, "_publish_no_clobber", side_effect=pause_before_pending_link):
            e_a, e_b = _run_pair(lambda: call_retry("first", False), lambda: call_retry("second", True), first_tid)
        self.assertEqual((e_a, e_b, results["first"][0], results["second"][0]), ([], [], 0, 0), results)
        argue_dir = self.root / "reviews" / "rv-retry" / "argue"
        self.assertEqual([p.name for p in argue_dir.iterdir() if p.name.endswith(".tmp")], [])

        # R2 F-04：清理暂存文件时发现目录身份变化，必须立即停止且不得执行第二次 _publish_no_clobber（发布最终反证）。
        review_debt.add_rows(self.root, [_row("P2-DRIFT-STOP")])
        drift_publishes: list[str] = []
        pending_published = [False]
        real_dir_changed = review._dir_changed

        def tracked_publish(temp: Path, dst: Path, data: bytes) -> str:
            drift_publishes.append(dst.name)
            res = real_publish(temp, dst, data)
            if dst.name.endswith(".pending"):
                pending_published[0] = True
            return res

        def drifted_after_pending(directory: Path, identity: tuple[int, int]) -> bool:
            if pending_published[0] and directory.name == "argue":
                return True
            return real_dir_changed(directory, identity)

        with (
            mock.patch.object(review, "_publish_no_clobber", side_effect=tracked_publish),
            mock.patch.object(review, "_dir_changed", side_effect=drifted_after_pending),
        ):
            code_d, _out_d, err_d = _cli_argue(self.root, "P2-DRIFT-STOP", "RV-DRIFT", "--at", "2026-11-29T05:35:00+08:00", reason="证据见 reviews/x.md")
        self.assertEqual(code_d, 3, err_d)
        self.assertEqual(drift_publishes, [".p2-drift-stop.md.pending"])
        self.assertFalse((self.root / "reviews" / "rv-drift" / "argue" / "p2-drift-stop.md").exists())

    def test_readonly_projection_rechecks_after_ledger_read(self) -> None:
        """D-24d8b225 F-06：只读投影在读账本算出结果后复核 WAL 与主表，跨事务回滚+重试不拼出幽灵状态。"""
        _seed_ledger(self.root)
        review_debt.add_rows(self.root, [_row("P2-A"), _row("P2-B")])
        w1_staged, r_at_verify, tx2_done = threading.Event(), threading.Event(), threading.Event()
        real_append, real_verify = Ledger.append, Ledger.verified_events
        r_tid, w1_tid, r_docs = [], [], []
        tx1_failed, verify_paused = [False], [False]

        def hook_append(self_ledger: Ledger, event_type: str, *args: object, **kwargs: object) -> dict[str, object]:
            if w1_tid and threading.get_ident() == w1_tid[0] and event_type == "finding.disputed" and not tx1_failed[0]:
                tx1_failed[0] = True
                w1_staged.set()
                self.assertTrue(r_at_verify.wait(timeout=5.0), "读者未停在 verified_events 前")
                raise OSError("tx1 append failed")
            return real_append(self_ledger, event_type, *args, **kwargs)

        def hook_verify(self_ledger: Ledger) -> list[dict[str, object]]:
            if r_tid and threading.get_ident() == r_tid[0] and not verify_paused[0]:
                verify_paused[0] = True
                r_at_verify.set()
                self.assertTrue(tx2_done.wait(timeout=5.0), "后续关闭 B 与重试 A 未完成")
            return real_verify(self_ledger)

        def run_writers() -> None:
            w1_tid.append(threading.get_ident())
            try:
                with self.assertRaises(OSError):
                    review.argue(self.root, fid="P2-A", review_id="RV-F06", reason="首次争议", evidence=["reviews/x.md"], at="2026-11-29T05:21:00+08:00")
                review_debt.close_p2(self.root, "P2-B")
                review.argue(self.root, fid="P2-A", review_id="RV-F06", reason="重试争议", evidence=["reviews/x.md"], at="2026-11-29T05:21:01+08:00")
            finally:
                tx2_done.set()

        def run_reader() -> None:
            self.assertTrue(w1_staged.wait(timeout=5.0), "第一次 argue 未暂存 WAL")
            r_tid.append(threading.get_ident())
            r_docs.append(review_debt.p2_document(self.root))

        with mock.patch.object(Ledger, "append", side_effect=hook_append, autospec=True), mock.patch.object(Ledger, "verified_events", side_effect=hook_verify, autospec=True):
            r_errs, w_errs = _run_pair(run_reader, run_writers)
        self.assertEqual((r_errs, w_errs), ([], []))
        by_id = {item["id"]: item["status"] for item in r_docs[0]["items"]}
        self.assertNotEqual((by_id["P2-A"], by_id["P2-B"]), ("argued", "open"))
        self.assertEqual((by_id["P2-A"], by_id["P2-B"]), ("argued", "closed"))

    def test_terminal_closed_dominates_waived_regardless_of_order(self) -> None:
        """D-ceeceaf8 F-32-01（永久修复优先口径）：同 ID 的 closed 与合法 waived 无论先后或并发都收敛为 closed 并剥离 waiver。"""
        _seed_ledger(self.root)
        waiver = {"authorization": "operator@2026-11-29:temp-risk", "expires_at": "2027-06-01T00:00:00+08:00"}

        # 顺序 1：先 waived 后 close_p2
        review_debt.add_rows(self.root, [_row("P2-W-THEN-CLOSE", status="waived", waiver=waiver)])
        closed_ret = review_debt.close_p2(self.root, "P2-W-THEN-CLOSE")
        self.assertIsNotNone(closed_ret)
        self.assertEqual(closed_ret["status"], "closed")
        self.assertNotIn("waiver", closed_ret)

        # 顺序 2：先 waived 后 add_rows(closed)
        review_debt.add_rows(self.root, [_row("P2-W-THEN-ADD-C", status="waived", waiver=waiver)])
        review_debt.add_rows(self.root, [_row("P2-W-THEN-ADD-C", status="closed")])

        # 顺序 3：先 closed 后 add_rows(waived)
        review_debt.add_rows(self.root, [_row("P2-C-THEN-W", status="open")])
        review_debt.close_p2(self.root, "P2-C-THEN-W")
        review_debt.add_rows(self.root, [_row("P2-C-THEN-W", status="waived", waiver=waiver)])

        # 并发 1：add_rows(closed) 读旧快照后暂停，并发 add_rows(waived) 先落盘
        review_debt.add_rows(self.root, [_row("P2-CONC-ADD-C"), _row("P2-CONC-CLOSE"), _row("P2-CONC-WAIVE")])
        e1, e2 = _interleave_before_flock(
            self,
            lambda: review_debt.add_rows(self.root, [_row("P2-CONC-ADD-C", status="closed")]),
            lambda: review_debt.add_rows(self.root, [_row("P2-CONC-ADD-C", status="waived", waiver=waiver)]),
        )
        # 并发 2：close_p2 读旧快照后暂停，并发 add_rows(waived) 先落盘
        e3, e4 = _interleave_before_flock(
            self,
            lambda: review_debt.close_p2(self.root, "P2-CONC-CLOSE"),
            lambda: review_debt.add_rows(self.root, [_row("P2-CONC-CLOSE", status="waived", waiver=waiver)]),
        )
        # 并发 3：add_rows(waived) 读旧快照后暂停，并发 close_p2 先落盘
        e5, e6 = _interleave_before_flock(
            self,
            lambda: review_debt.add_rows(self.root, [_row("P2-CONC-WAIVE", status="waived", waiver=waiver)]),
            lambda: review_debt.close_p2(self.root, "P2-CONC-WAIVE"),
        )
        self.assertEqual(e1 + e2 + e3 + e4 + e5 + e6, [])

        doc = review_debt.p2_document(self.root)
        self.assertEqual(review_debt.validate_p2(doc), [])
        by_id = {row["id"]: row for row in doc["items"]}
        for fid in ("P2-W-THEN-CLOSE", "P2-W-THEN-ADD-C", "P2-C-THEN-W", "P2-CONC-ADD-C", "P2-CONC-CLOSE", "P2-CONC-WAIVE"):
            with self.subTest(fid=fid):
                self.assertEqual(by_id[fid]["status"], "closed")
                self.assertNotIn("waiver", by_id[fid])
        self.assertEqual(review_debt.closure_gate(self.root, now="2028-01-01T00:00:00+08:00"), [])

    def test_write_entrypoints_propagate_ledger_busy_on_unstable_snapshot(self) -> None:
        """D-ceeceaf8 F-32-02：可重试快照竞争在 add_rows / set_status / close_p2 原样传播 E_LEDGER_BUSY。"""
        review_debt.add_rows(self.root, [_row("P2-BUSY-PROP")])
        seq = [0]
        def unstable_pending(_path: Path) -> str:
            seq[0] += 1
            return f'[{{"seq": {seq[0]}}}]'

        with mock.patch.object(review_debt, "_pending_text", side_effect=unstable_pending):
            probs, present = review_debt.p2_problems(self.root)
            self.assertEqual((present, probs[0]["code"]), (True, "E_LEDGER_BUSY"))
            for label, call in (
                ("add_rows", lambda: review_debt.add_rows(self.root, [_row("P2-BUSY-NEW")])),
                ("set_status", lambda: review_debt.set_status(self.root, "P2-BUSY-PROP", "argued")),
                ("close_p2", lambda: review_debt.close_p2(self.root, "P2-BUSY-PROP")),
            ):
                with self.subTest(entrypoint=label):
                    with self.assertRaises(OSError) as caught:
                        call()
                    self.assertIn("E_LEDGER_BUSY", str(caught.exception))
                    self.assertNotIn("E_REVIEW_DEBT_SHAPE", str(caught.exception))
