"""DRW-0032/T01 并发回归：P2 债表互斥与合并写（REQ-169 / AC-195）。

覆盖三条性质：
1. Interleave.test_concurrent_close_survives_stale_writer：交错写不丢条目、不丢核销；
2. Interleave.test_stale_writer_does_not_reopen_closed：同 id 按终点序合并（open < argued < closed < waived）；
3. Interleave.test_failed_write_leaves_whole_file：写入任一步失败不留半截、空文件或锁残留。
"""

from __future__ import annotations

import errno
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from codist import review_debt


def _row(
    item_id: str,
    *,
    severity: str = "p2",
    status: str = "open",
    owner: str = "supervisor",
    due: str = "2026-12-31",
    artifact: str = "DRW-0032/T01:src/codist/review_debt.py:1",
    summary: str = "p2 debt finding",
    waiver: dict[str, str] | None = None,
) -> dict[str, object]:
    item: dict[str, object] = {
        "id": item_id,
        "severity": severity,
        "status": status,
        "owner": owner,
        "due": due,
        "artifact": artifact,
        "summary": summary,
    }
    if waiver is not None:
        item["waiver"] = dict(waiver)
    return item


def _by_id(root: Path) -> dict[str, dict[str, object]]:
    return {str(item["id"]): item for item in review_debt.p2_rows(root)}


class Interleave(unittest.TestCase):
    """P2 债表多写者并发交错、终点序合并与原子失败回归。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="codist-p2-conc-")
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _leftovers(self) -> list[str]:
        reviews_dir = self.root / "reviews"
        if not reviews_dir.exists():
            return []
        allowed = {review_debt.P2_PATH.name, review_debt.P2_PATH.name + ".lock"}
        return sorted(
            path.name
            for path in reviews_dir.iterdir()
            if path.name not in allowed
        )

    def test_concurrent_close_survives_stale_writer(self) -> None:
        """W-01：慢写者持旧快照落盘时，并发写者的新增条目与核销都必须保留。"""
        review_debt.add_rows(self.root, [_row("P2-0001")])

        paused = threading.Event()
        other_done = threading.Event()
        slow_tid: list[int] = []
        errors: list[BaseException] = []
        real_read = review_debt._read_p2_tolerant

        def delayed_read(root: str | Path) -> tuple[object, bool]:
            result = real_read(root)
            if slow_tid and threading.get_ident() == slow_tid[0] and not paused.is_set():
                paused.set()
                self.assertTrue(other_done.wait(timeout=5.0), "并发写者超时未完成")
            return result

        def slow_writer() -> None:
            slow_tid.append(threading.get_ident())
            try:
                review_debt.add_rows(self.root, [_row("P2-SLOW", summary="slow writer row")])
            except BaseException as exc:  # pragma: no cover - 失败时转交主线程断言
                errors.append(exc)

        def concurrent_writer() -> None:
            try:
                self.assertTrue(paused.wait(timeout=5.0), "慢写者未进入读后窗口")
                review_debt.add_rows(self.root, [_row("P2-FAST", summary="fast writer row")])
                closed = review_debt.close_p2(self.root, "P2-0001")
                self.assertIsNotNone(closed)
                assert closed is not None
                self.assertEqual(closed["status"], "closed")
            except BaseException as exc:  # pragma: no cover
                errors.append(exc)
            finally:
                other_done.set()

        with mock.patch.object(review_debt, "_read_p2_tolerant", side_effect=delayed_read):
            t_slow = threading.Thread(target=slow_writer)
            t_fast = threading.Thread(target=concurrent_writer)
            t_slow.start()
            t_fast.start()
            t_slow.join(timeout=10.0)
            t_fast.join(timeout=10.0)

        self.assertFalse(t_slow.is_alive() or t_fast.is_alive())
        self.assertEqual(errors, [])

        doc = review_debt.p2_document(self.root)
        self.assertEqual(review_debt.validate_p2(doc), [])
        by_id = _by_id(self.root)
        self.assertEqual(set(by_id), {"P2-0001", "P2-SLOW", "P2-FAST"})
        self.assertEqual(by_id["P2-0001"]["status"], "closed")
        self.assertEqual(by_id["P2-SLOW"]["status"], "open")
        self.assertEqual(by_id["P2-FAST"]["status"], "open")
        self.assertEqual(self._leftovers(), [])

        # 真实无 mock 多线程并发压测：多个写者同时追加与核销，不丢一条。
        burst_root = self.root / "burst"
        review_debt.add_rows(burst_root, [_row("P2-SEED")])
        start = threading.Barrier(7)
        burst_errors: list[BaseException] = []

        def burst_add(index: int) -> None:
            try:
                start.wait(timeout=5.0)
                review_debt.add_rows(burst_root, [_row(f"P2-B{index}")])
            except BaseException as exc:  # pragma: no cover
                burst_errors.append(exc)

        def burst_close() -> None:
            try:
                start.wait(timeout=5.0)
                review_debt.close_p2(burst_root, "P2-SEED")
            except BaseException as exc:  # pragma: no cover
                burst_errors.append(exc)

        workers = [threading.Thread(target=burst_add, args=(i,)) for i in range(6)]
        workers.append(threading.Thread(target=burst_close))
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=10.0)
        self.assertEqual(burst_errors, [])
        self.assertEqual(review_debt.validate_p2(review_debt.p2_document(burst_root)), [])
        burst_by_id = _by_id(burst_root)
        self.assertEqual(
            set(burst_by_id),
            {"P2-SEED", *(f"P2-B{i}" for i in range(6))},
        )
        self.assertEqual(burst_by_id["P2-SEED"]["status"], "closed")

        # F-01/F-05/F-06 回归：未触及条目不覆写 argued→open；set_status 不覆盖并发 owner 更新；add_rows 返回落盘合并行。
        r2 = self.root / "r2"
        review_debt.add_rows(r2, [_row("P2-UNARG", status="argued"), _row("P2-OWN", owner="甲"), _row("P2-RET")])
        ev_p, ev_d = threading.Event(), threading.Event()
        res_add: list[list[dict[str, object]]] = []
        res_cls: list[dict[str, object] | None] = []
        err2: list[BaseException] = []
        tids: set[int] = set()

        def pause_once(root: str | Path) -> tuple[object, bool]:
            out = real_read(root)
            if threading.get_ident() in tids and not ev_p.is_set():
                ev_p.set()
                self.assertTrue(ev_d.wait(timeout=5.0))
            return out

        def run_pair(stale_fn, concurrent_fn) -> None:
            ev_p.clear(); ev_d.clear(); tids.clear(); err2.clear()
            def t1() -> None:
                tids.add(threading.get_ident())
                try: stale_fn()
                except BaseException as exc: err2.append(exc)
            def t2() -> None:
                try:
                    self.assertTrue(ev_p.wait(timeout=5.0))
                    concurrent_fn()
                except BaseException as exc: err2.append(exc)
                finally: ev_d.set()
            with mock.patch.object(review_debt, "_read_p2_tolerant", side_effect=pause_once):
                a, b = threading.Thread(target=t1), threading.Thread(target=t2)
                a.start(); b.start(); a.join(timeout=10.0); b.join(timeout=10.0)
            self.assertEqual(err2, [])

        run_pair(
            lambda: res_add.append(review_debt.add_rows(r2, [_row("P2-NEW"), _row("P2-RET", status="open")])),
            lambda: (review_debt.set_status(r2, "P2-UNARG", "open"), review_debt.close_p2(r2, "P2-RET")),
        )
        run_pair(
            lambda: res_cls.append(review_debt.close_p2(r2, "P2-OWN")),
            lambda: review_debt.add_rows(r2, [_row("P2-OWN", owner="乙", due="2027-02-01", summary="updated")]),
        )
        b2 = _by_id(r2)
        self.assertEqual(b2["P2-UNARG"]["status"], "open")
        self.assertEqual((b2["P2-OWN"]["status"], b2["P2-OWN"]["owner"], b2["P2-OWN"]["summary"]), ("closed", "乙", "updated"))
        self.assertEqual(res_cls[0]["owner"], "乙")
        self.assertEqual({row["id"]: row["status"] for row in res_add[0]}["P2-RET"], "closed")

    def test_stale_writer_does_not_reopen_closed(self) -> None:
        """W-02：同 id 按终点序合并（open < argued < closed < waived），低态不覆盖高态。"""
        waiver = {
            "authorization": "operator@2026-11-27:accepted-risk",
            "expires_at": "2027-01-01T00:00:00+08:00",
        }
        review_debt.add_rows(self.root, [
            _row("P2-CLOSE"),
            _row("P2-ARGUE"),
            _row("P2-WAIVE", status="waived", waiver=waiver),
        ])

        paused = threading.Event()
        closer_done = threading.Event()
        stale_tid: list[int] = []
        errors: list[BaseException] = []
        stale_result: list[dict[str, object] | None] = []
        real_read = review_debt._read_p2_tolerant

        def delayed_read(root: str | Path) -> tuple[object, bool]:
            result = real_read(root)
            if stale_tid and threading.get_ident() == stale_tid[0] and not paused.is_set():
                paused.set()
                self.assertTrue(closer_done.wait(timeout=5.0), "并发核销线程超时")
            return result

        def stale_status_writer() -> None:
            stale_tid.append(threading.get_ident())
            try:
                stale_result.append(review_debt.set_status(self.root, "P2-CLOSE", "argued"))
            except BaseException as exc:  # pragma: no cover
                errors.append(exc)

        def concurrent_closer() -> None:
            try:
                self.assertTrue(paused.wait(timeout=5.0), "旧快照写者未进入读后窗口")
                review_debt.close_p2(self.root, "P2-CLOSE")
                review_debt.set_status(self.root, "P2-ARGUE", "argued")
            except BaseException as exc:  # pragma: no cover
                errors.append(exc)
            finally:
                closer_done.set()

        with mock.patch.object(review_debt, "_read_p2_tolerant", side_effect=delayed_read):
            t_stale = threading.Thread(target=stale_status_writer)
            t_close = threading.Thread(target=concurrent_closer)
            t_stale.start()
            t_close.start()
            t_stale.join(timeout=10.0)
            t_close.join(timeout=10.0)

        self.assertEqual(errors, [])
        self.assertEqual(len(stale_result), 1)
        assert stale_result[0] is not None
        self.assertEqual(stale_result[0]["status"], "closed")

        by_id = _by_id(self.root)
        self.assertEqual(by_id["P2-CLOSE"]["status"], "closed")
        self.assertEqual(by_id["P2-ARGUE"]["status"], "argued")
        self.assertEqual(by_id["P2-WAIVE"]["status"], "waived")

        # F-02 回归：底层 _write_p2（submit._land_p2_rows 所走路径，touched=None）
        # 对同 ID 冲突快照必须抛 OSError 拒绝提交而不静默覆写；仅新增无关 ID 且已有行一致时合并落盘。
        review_debt.add_rows(self.root, [_row("P2-OPEN", owner="乙", summary="fresh summary")])
        conflict_doc = {
            "schema": review_debt.P2_SCHEMA,
            "items": [_row("P2-OPEN", owner="甲", summary="stale summary"), _row("P2-CONFLICT", status="open")],
        }
        with self.assertRaises(OSError) as caught_conflict:
            review_debt._write_p2(self.root, conflict_doc)
        self.assertIn("E_LEDGER_BUSY", str(caught_conflict.exception))
        self.assertEqual(_by_id(self.root)["P2-OPEN"]["owner"], "乙")
        self.assertNotIn("P2-CONFLICT", _by_id(self.root))

        # 无冲突的 _write_p2 调用保留磁盘全部已有行并并入新条目。
        review_debt._write_p2(self.root, {"schema": review_debt.P2_SCHEMA, "items": [_row("P2-EXTRA", status="open")]})
        after = _by_id(self.root)
        self.assertEqual((after["P2-CLOSE"]["status"], after["P2-ARGUE"]["status"], after["P2-WAIVE"]["status"]), ("closed", "argued", "waived"))
        self.assertEqual(after["P2-WAIVE"]["waiver"], waiver)
        self.assertEqual(after["P2-EXTRA"]["status"], "open")

        # 普通重复登记不得把 argued / closed / waived 改回 open；合并写同样不得回退。
        review_debt.add_rows(self.root, [
            _row("P2-CLOSE", status="open"),
            _row("P2-ARGUE", status="open"),
            _row("P2-WAIVE", status="open"),
        ])
        after_add = _by_id(self.root)
        self.assertEqual(after_add["P2-CLOSE"]["status"], "closed")
        self.assertEqual(after_add["P2-ARGUE"]["status"], "argued")
        self.assertEqual(after_add["P2-WAIVE"]["status"], "waived")

        # F-03 回归：对已 closed 行调用 close_p2 时仍保留未裁决争议与账本不可读校验。
        with mock.patch.object(review_debt, "unadjudicated_dispute_ids", return_value={"p2-close"}):
            with self.assertRaises(ValueError) as caught_disp:
                review_debt.close_p2(self.root, "P2-CLOSE")
            self.assertIn("E_DECISION_MISSING", str(caught_disp.exception))
        with mock.patch.object(review_debt, "unadjudicated_dispute_ids", return_value=None):
            with self.assertRaises(ValueError) as caught_busy:
                review_debt.close_p2(self.root, "P2-CLOSE")
            self.assertIn("E_LEDGER_BUSY", str(caught_busy.exception))
        # F-01/F-02：单写者 p3 debt→open 生效；close_p2 读后拿锁前落争议+argued 必须锁内拒核销。
        review_debt.add_rows(self.root, [_row("P2-RACE"), _row("P3-DEBT", severity="p3", status="debt")])
        self.assertEqual((review_debt.set_status(self.root, "P3-DEBT", "open")["status"], _by_id(self.root)["P3-DEBT"]["status"]), ("open", "open"))
        disputed, real_flock = set(), review_debt._flock
        race_lock = lambda fd, unl: ((disputed.add("p2-race"), review_debt.set_status(self.root, "P2-RACE", "argued")) if (not unl and not disputed) else None, real_flock(fd, unl))[1]
        with mock.patch.object(review_debt, "unadjudicated_dispute_ids", side_effect=lambda _: set(disputed)), mock.patch.object(review_debt, "_flock", side_effect=race_lock):
            with self.assertRaisesRegex(ValueError, "E_DECISION_MISSING"): review_debt.close_p2(self.root, "P2-RACE")
        self.assertEqual(_by_id(self.root)["P2-RACE"]["status"], "argued")
        self.assertEqual(review_debt.validate_p2(review_debt.p2_document(self.root)), [])
        self.assertEqual(self._leftovers(), [])

    def test_failed_write_leaves_whole_file(self) -> None:
        """W-03：形状校验失败或落盘任一步抛错时，磁盘保留完整旧文件（或缺文件），不留半截或锁。"""
        # 1) 初始无文件时，替换失败不得留下空文件、半截文件或临时/锁残留。
        with mock.patch.object(os, "replace", side_effect=OSError("disk full on replace")):
            with self.assertRaises(OSError):
                review_debt.add_rows(self.root, [_row("P2-INIT")])
        self.assertFalse(review_debt.p2_path(self.root).exists())
        self.assertEqual(self._leftovers(), [])

        # 2) 已有完整债表时，os.replace 失败必须原样保留旧字节。
        review_debt.add_rows(self.root, [_row("P2-0001")])
        target = review_debt.p2_path(self.root)
        before_bytes = target.read_bytes()

        with mock.patch.object(os, "replace", side_effect=OSError("replace interrupted")):
            with self.assertRaises(OSError):
                review_debt.close_p2(self.root, "P2-0001")
        self.assertEqual(target.read_bytes(), before_bytes)
        self.assertEqual(review_debt.validate_p2(json.loads(target.read_text(encoding="utf-8"))), [])
        self.assertEqual(self._leftovers(), [])

        # 3) 落盘刷盘阶段（os.fsync）失败时，必须保留旧字节且清理临时文件与锁。
        with mock.patch.object(os, "fsync", side_effect=OSError("io error during fsync")):
            with self.assertRaises(OSError):
                review_debt.close_p2(self.root, "P2-0001")
        self.assertEqual(target.read_bytes(), before_bytes)
        self.assertEqual(self._leftovers(), [])

        # 4) 形状不合法的文档在落盘前即被 E_REVIEW_DEBT_SHAPE 整体拒绝，不改盘。
        bad_doc = {
            "schema": review_debt.P2_SCHEMA,
            "items": [_row("P2-BAD", due="not-a-date")],
        }
        with self.assertRaises(ValueError) as caught:
            review_debt._write_p2(self.root, bad_doc)
        self.assertIn("E_REVIEW_DEBT_SHAPE", str(caught.exception))
        self.assertEqual(target.read_bytes(), before_bytes)
        self.assertEqual(self._leftovers(), [])

        # 5) F-04 回归：残留 .lock 文件（模拟写者被强杀）不得永久阻塞后续写入；OS 持锁期间阻塞，释放后立即恢复。
        lock_file = target.with_name(target.name + ".lock")
        lock_file.write_bytes(b"stale")
        review_debt.add_rows(self.root, [_row("P2-AFTER-CRASH")])
        self.assertIn("P2-AFTER-CRASH", _by_id(self.root))
        fd = os.open(lock_file, os.O_RDWR | os.O_CREAT, 0o644)
        review_debt._flock(fd, False)
        entered = threading.Event()
        done = threading.Event()
        lock_errors: list[BaseException] = []
        def waiter() -> None:
            entered.set()
            try:
                review_debt.add_rows(self.root, [_row("P2-AFTER-LOCK")])
            except BaseException as exc:  # pragma: no cover
                lock_errors.append(exc)
            finally:
                done.set()
        t_wait = threading.Thread(target=waiter)
        t_wait.start()
        self.assertTrue(entered.wait(timeout=5.0))
        self.assertFalse(done.wait(timeout=0.05))
        review_debt._flock(fd, True)
        os.close(fd)
        t_wait.join(timeout=10.0)
        self.assertEqual(lock_errors, [])
        self.assertIn("P2-AFTER-LOCK", _by_id(self.root))
        # 6) F-08 回归：非锁竞争的系统错误（如 EIO）不得重试 10 秒或伪装超时，首次失败即原样上抛。
        with mock.patch.object(review_debt, "_flock", side_effect=OSError(errno.EIO, "I/O error")) as m_flock:
            with self.assertRaises(OSError) as caught_eio:
                review_debt.add_rows(self.root, [_row("P2-EIO")])
        self.assertEqual(caught_eio.exception.errno, errno.EIO)
        self.assertEqual(m_flock.call_count, 1)
        self.assertEqual(self._leftovers(), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
