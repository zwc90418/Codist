"""DRW-0035/T01 单读快速路径回归：无 WAL 只读一次、有 WAL 投影、读失败上抛不缓存（REQ-169 / AC-195）。"""

from __future__ import annotations

import errno
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from codist import ledger_close, review, review_checks, review_debt
from codist.ledger_store import Ledger


def _row(
    item_id: str,
    *,
    severity: str = "p2",
    status: str = "open",
    owner: str = "supervisor",
    due: str = "2026-12-31",
    artifact: str = "DRW-0035/T01:src/codist/review_debt.py:1168",
    summary: str = "single read regression",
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


def _seed_ledger(root: Path) -> Ledger:
    store = Ledger(root)
    store.append(
        "note.recorded",
        {"role": "worker", "id": "test"},
        {"kind": "note", "id": "seed"},
        {"note_id": "seed", "kind": "note", "text": "seed", "affects_current": False},
        at="2026-11-27T22:00:00+08:00",
    )
    return store


def _write_p2_file(path: Path, document: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    review_debt._replace_p2(path, document)


def _write_pending(root: Path, fid: str, review_id: str, **overrides: object) -> Path:
    path = review_debt._pending_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "fid": fid,
        "review_id": review_id,
        "event_type": "finding.disputed",
        "match_review": False,
        "prev_status": "open",
    } | overrides
    review_debt._replace_p2(path, [record])
    return path


class SingleRead(unittest.TestCase):
    """W-01：无恢复记录时只读一次债表；有恢复记录时走 WAL 投影；读失败上抛不缓存。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="codist-p2-single-read-")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_no_wal_reads_table_once(self) -> None:
        """① 无恢复记录时一次只读投影只读一次债表；预览作用域多任务共享快照且不受中途变更影响。"""
        p2_file = review_debt.p2_path(self.root)
        pend_file = review_debt._pending_path(self.root)
        orig_read_text = Path.read_text

        # 缺失债表且无 WAL：0 次 read_text，返回 None。
        absent_reads = 0

        def _count_absent(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal absent_reads
            if path_self == p2_file:
                absent_reads += 1
            return orig_read_text(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_text", _count_absent):
            self.assertIsNone(review_debt.p2_document(self.root))
        self.assertEqual(absent_reads, 0)
        self.assertFalse(pend_file.exists())

        # 已提交债表（含 open 与已提交 argued）、无 WAL：一次 p2_document 只读一次债表。
        doc_v1 = {
            "schema": review_debt.P2_SCHEMA,
            "items": [
                _row("P2-V1", status="open"),
                _row("P2-COMMITTED-ARGUED", status="argued"),
            ],
        }
        doc_v2 = {
            "schema": review_debt.P2_SCHEMA,
            "items": [_row("P2-V2", status="open")],
        }
        _write_p2_file(p2_file, doc_v1)
        before_bytes = p2_file.read_bytes()
        self.assertFalse(pend_file.exists())

        reads = 0

        def _count_once(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal reads
            if path_self == p2_file:
                reads += 1
            return orig_read_text(path_self, *args, **kwargs)

        with (
            mock.patch.object(Path, "read_text", _count_once),
            mock.patch.object(review_debt, "_p2_lock", side_effect=AssertionError("只读投影不得取写锁")),
        ):
            loaded = review_debt.p2_document(self.root)
        self.assertEqual(reads, 1, f"无恢复记录时只允许读一次债表，实测 {reads} 次")
        self.assertEqual(loaded, doc_v1)
        self.assertEqual(review_debt.validate_p2(loaded), [])
        self.assertEqual(p2_file.read_bytes(), before_bytes)
        self.assertFalse(pend_file.exists())

        # 快照作用域：首次读盘缓存 v1 后盘上债表变化为 v2，作用域内第二次读取仍只读盘 1 次且共享 v1 快照。
        scope_reads = 0

        def _count_scope(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal scope_reads
            if path_self == p2_file:
                scope_reads += 1
            return orig_read_text(path_self, *args, **kwargs)

        with (
            mock.patch.object(Path, "read_text", _count_scope),
            ledger_close._p2_snapshot_scope(),
        ):
            snap_a, present_a = ledger_close._read_p2_cached(self.root)
            p2_file.write_text(json.dumps(doc_v2), encoding="utf-8")
            snap_b, present_b = ledger_close._read_p2_cached(self.root)
        self.assertEqual(scope_reads, 1, f"快照作用域内只允许读一次债表，实测 {scope_reads} 次")
        self.assertTrue(present_a and present_b)
        self.assertEqual(snap_a, doc_v1)
        self.assertEqual(snap_b, doc_v1)

        # 退出作用域后，新一次只读投影以 1 次读盘看到最新的 v2。
        fresh_reads = 0

        def _count_fresh(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal fresh_reads
            if path_self == p2_file:
                fresh_reads += 1
            return orig_read_text(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_text", _count_fresh):
            fresh = review_debt.p2_document(self.root)
        self.assertEqual(fresh_reads, 1)
        self.assertEqual(fresh, doc_v2)

    def test_registration_gate_reads_p2_debt_exactly_once(self) -> None:
        p2_file = review_debt.p2_path(self.root)
        _write_p2_file(p2_file, {"schema": review_debt.P2_SCHEMA, "items": []})
        reads = 0
        orig_read_text = Path.read_text

        def _count(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal reads
            if path_self.resolve() == p2_file.resolve():
                reads += 1
            return orig_read_text(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_text", _count):
            review_checks.gates(self.root, report={}, now="2026-12-10T00:00:00+00:00")
        self.assertEqual(reads, 1, f"registration gate must share one P2 debt snapshot, got {reads}")

    def test_registration_gate_rejects_non_list_p2_items_without_crashing(self) -> None:
        p2_file = review_debt.p2_path(self.root)
        p2_file.parent.mkdir(parents=True, exist_ok=True)
        p2_file.write_text(json.dumps({"schema": review_debt.P2_SCHEMA, "items": 1}), encoding="utf-8")
        result = review_checks.gates(self.root, report={}, now="2026-12-10T00:00:00+00:00")
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in result["registration"]["findings"]})
        self.assertIn("E_REVIEW_DEBT_SHAPE", {item["code"] for item in result["closure"]["findings"]})

    def test_with_wal_projects_without_mutating_or_exposing_uncommitted(self) -> None:
        """② 存在恢复记录（或读写交错期间出现 WAL）时走 WAL 投影：不暴露未提交 argued、不写盘、不删 WAL。"""
        store = _seed_ledger(self.root)
        p2_file = review_debt.p2_path(self.root)
        pend_file = review_debt._pending_path(self.root)

        # (a) 静态残留 WAL（账本无 finding.disputed）：盘上 argued 必须投影为 open，且不改主表、不删 WAL、不取写锁。
        _write_p2_file(p2_file, {"schema": review_debt.P2_SCHEMA, "items": [_row("P2-UNCOMMITTED", status="argued")]})
        _write_pending(self.root, "P2-UNCOMMITTED", "RV-UNCOMMITTED", prev_status="open")
        before_p2 = p2_file.read_bytes()
        before_pend = pend_file.read_bytes()

        with mock.patch.object(review_debt, "_p2_lock", side_effect=AssertionError("只读投影不得取写锁")):
            projected = review_debt.p2_document(self.root)
            gate_findings = review_debt.closure_gate(self.root, now="2026-11-27T22:05:00+08:00")
        self.assertIsInstance(projected, dict)
        self.assertEqual(projected["items"][0]["status"], "open")
        self.assertTrue(any(item["code"] == "E_MILESTONE_NOT_READY" for item in gate_findings))
        self.assertTrue(pend_file.exists())
        self.assertEqual(pend_file.read_bytes(), before_pend)
        self.assertEqual(p2_file.read_bytes(), before_p2)

        # (b) 账本已落 finding.disputed 但 WAL 残留：投影为 argued，仍不删 WAL、不写盘。
        store.append(
            "finding.disputed",
            {"role": "worker", "id": "test"},
            {"kind": "review", "id": "RV-UNCOMMITTED", "rev": 1},
            {"fid": "P2-UNCOMMITTED", "reason": "dispute persisted", "review_id": "RV-UNCOMMITTED"},
            at="2026-11-27T22:01:00+08:00",
        )
        with mock.patch.object(review_debt, "_p2_lock", side_effect=AssertionError("只读投影不得取写锁")):
            committed_proj = review_debt.p2_document(self.root)
        self.assertEqual(committed_proj["items"][0]["status"], "argued")
        self.assertTrue(pend_file.exists())
        self.assertEqual(pend_file.read_bytes(), before_pend)
        self.assertEqual(p2_file.read_bytes(), before_p2)

        # (c) 并发交错：读者首次探 WAL 为 None 后暂停，写者写 WAL+argued 停在 append 前，读者二次探见 WAL 必须退回复检并投影为 open。
        race_root = self.root / "race"
        _seed_ledger(race_root)
        review_debt.add_rows(race_root, [_row("P2-RACE", status="open")])
        r_paused, w_staged, r_done = threading.Event(), threading.Event(), threading.Event()
        real_ptext = review_debt._pending_text
        r_tid: list[int] = []
        r_docs: list[object] = []
        r_errs: list[BaseException] = []
        w_errs: list[BaseException] = []

        def _pause_reader(path: Path) -> str | None:
            res = real_ptext(path)
            if r_tid and threading.get_ident() == r_tid[0] and res is None and not r_paused.is_set():
                r_paused.set()
                self.assertTrue(w_staged.wait(timeout=5.0))
            return res

        def _abort_append(*_args: object, **_kwargs: object) -> dict[str, object]:
            w_staged.set()
            self.assertTrue(r_done.wait(timeout=5.0))
            raise OSError("injected append abort")

        def _reader() -> None:
            r_tid.append(threading.get_ident())
            try:
                r_docs.append(review_debt.p2_document(race_root))
            except BaseException as exc:  # pragma: no cover
                r_errs.append(exc)
            finally:
                r_done.set()

        def _writer() -> None:
            try:
                self.assertTrue(r_paused.wait(timeout=5.0))
                review.argue(
                    race_root,
                    fid="P2-RACE",
                    review_id="RV-RACE",
                    reason="并发反证",
                    evidence=["reviews/x.md"],
                    at="2026-11-27T22:02:00+08:00",
                )
            except BaseException as exc:
                w_errs.append(exc)

        with (
            mock.patch.object(review_debt, "_pending_text", side_effect=_pause_reader),
            mock.patch.object(Ledger, "append", side_effect=_abort_append),
        ):
            t_r = threading.Thread(target=_reader)
            t_w = threading.Thread(target=_writer)
            t_r.start()
            t_w.start()
            t_r.join(timeout=10.0)
            t_w.join(timeout=10.0)
        self.assertEqual(r_errs, [])
        self.assertEqual(len(w_errs), 1)
        self.assertIsInstance(w_errs[0], OSError)
        self.assertEqual(r_docs[0]["items"][0]["status"], "open")
        self.assertFalse(review_debt._pending_path(race_root).exists())

        # (d) WAL 未匹配条目：_read_p2 上抛 E_REVIEW_DEBT_SHAPE，closure_gate / p2_problems 返回结构化阻塞并保留 WAL。
        bad_root = self.root / "unmatched"
        _seed_ledger(bad_root)
        _write_p2_file(review_debt.p2_path(bad_root), {"schema": review_debt.P2_SCHEMA, "items": [_row("P2-OTHER")]})
        bad_pend = _write_pending(bad_root, "P2-MISSING", "RV-MISS")
        with self.assertRaisesRegex(ValueError, "E_REVIEW_DEBT_SHAPE"):
            review_debt._read_p2(bad_root)
        probs, present = review_debt.p2_problems(bad_root)
        self.assertTrue(present)
        self.assertEqual(probs[0]["code"], "E_REVIEW_DEBT_SHAPE")
        self.assertTrue(bad_pend.exists())

        # (e) F-01 交错：pend1=None -> 写者写 WAL+argued -> 读者 _p2_snap 读到 argued 停在 pend2 前
        #     -> 写者 append 失败回滚 open 并删 WAL -> 读者放行见 pend2=None，仍须复检 stat 并重试返回 open。
        rb_root = self.root / "f01-rollback"
        _seed_ledger(rb_root)
        review_debt.add_rows(rb_root, [_row("P2-F01", status="open")])
        r_p1, w_staged2, r_snap, w_done2 = (threading.Event() for _ in range(4))
        rb_tid, rb_docs, rb_errs, wb_errs = [], [], [], []
        p_calls, saw_argued, p_results = [0], [], []
        real_snap = review_debt._p2_snap

        def _f01_ptext(path: Path) -> str | None:
            if rb_tid and threading.get_ident() == rb_tid[0]:
                p_calls[0] += 1
                if p_calls[0] == 1:
                    res = real_ptext(path)
                    p_results.append(res); r_p1.set(); self.assertTrue(w_staged2.wait(timeout=5.0))
                    return res
                if p_calls[0] == 2:
                    r_snap.set(); self.assertTrue(w_done2.wait(timeout=5.0))
                    res = real_ptext(path); p_results.append(res)
                    return res
            return real_ptext(path)

        def _f01_snap(root_arg: str | Path, *, read: bool = True):
            out = real_snap(root_arg, read=read)
            if read and rb_tid and threading.get_ident() == rb_tid[0] and not saw_argued:
                if isinstance(out[0], dict) and out[0]["items"][0]["status"] == "argued":
                    saw_argued.append(True)
            return out

        def _f01_append(*_args: object, **_kwargs: object) -> dict[str, object]:
            w_staged2.set(); self.assertTrue(r_snap.wait(timeout=5.0))
            raise OSError("f01 injected append failure")

        def _f01_reader() -> None:
            rb_tid.append(threading.get_ident())
            try: rb_docs.append(review_debt.p2_document(rb_root))
            except BaseException as exc: rb_errs.append(exc)  # pragma: no cover

        def _f01_writer() -> None:
            try:
                self.assertTrue(r_p1.wait(timeout=5.0))
                review.argue(rb_root, fid="P2-F01", review_id="RV-F01", reason="F-01 回滚回归", evidence=["reviews/x.md"], at="2026-11-27T22:28:00+08:00")
            except BaseException as exc: wb_errs.append(exc)
            finally: w_done2.set()

        with (
            mock.patch.object(review_debt, "_pending_text", side_effect=_f01_ptext),
            mock.patch.object(review_debt, "_p2_snap", side_effect=_f01_snap),
            mock.patch.object(Ledger, "append", side_effect=_f01_append),
        ):
            tr2, tw2 = threading.Thread(target=_f01_reader), threading.Thread(target=_f01_writer)
            tr2.start(); tw2.start(); tr2.join(timeout=10.0); tw2.join(timeout=10.0)
        self.assertEqual((rb_errs, len(wb_errs), isinstance(wb_errs[0], OSError)), ([], 1, True))
        self.assertEqual((p_results, saw_argued, rb_docs[0]["items"][0]["status"]), ([None, None], [True], "open"))
        self.assertFalse(review_debt._pending_path(rb_root).exists())

    def test_read_failure_propagates_without_caching(self) -> None:
        """③ 读盘失败照旧上抛错误且不缓存为空债表；结构化读接口与门禁返回 E_REVIEW_DEBT_SHAPE。"""
        p2_file = review_debt.p2_path(self.root)
        doc = {"schema": review_debt.P2_SCHEMA, "items": [_row("P2-KEEP", status="open")]}
        _write_p2_file(p2_file, doc)

        orig_read_text = Path.read_text
        fail_active = True
        attempts = 0

        def _flaky_read_text(path_self: Path, *args: object, **kwargs: object) -> str:
            nonlocal attempts
            if path_self == p2_file and fail_active:
                attempts += 1
                raise PermissionError(errno.EACCES, "p2 debt read denied", str(p2_file))
            return orig_read_text(path_self, *args, **kwargs)

        with mock.patch.object(Path, "read_text", _flaky_read_text), ledger_close._p2_snapshot_scope():
            # 同一快照作用域内连续两次读盘失败都必须上抛 PermissionError，不得把失败缓存成空债表。
            for expected in (1, 2):
                with self.assertRaises(PermissionError) as caught:
                    ledger_close._read_p2_cached(self.root)
                self.assertEqual(caught.exception.errno, errno.EACCES)
                self.assertEqual(attempts, expected)

            # 结构化读接口与收口门在读盘失败时 fail-closed 返回 E_REVIEW_DEBT_SHAPE，不得退化成空债表放行。
            probs, present = review_debt.p2_problems(self.root)
            gate = review_debt.closure_gate(self.root, now="2026-11-27T22:05:00+08:00")
            state = review_debt.p2_state(self.root)
            self.assertTrue(present)
            self.assertEqual(probs[0]["code"], "E_REVIEW_DEBT_SHAPE")
            self.assertEqual(gate[0]["code"], "E_REVIEW_DEBT_SHAPE")
            self.assertEqual(state, {"state": "malformed", "present": True, "count": 0})

            # 故障解除后，仍在同一作用域内立刻读到真实债表（证明之前失败未被缓存）。
            fail_active = False
            recovered, rec_present = ledger_close._read_p2_cached(self.root)
            self.assertTrue(rec_present)
            self.assertEqual(recovered, doc)

    def test_stable_path_counts_real_read_and_json_loads_once(self) -> None:
        """D-ceeceaf8 F-32-03：不替换 _read_p2，直接在真实读取入口下方统计 read_text 与 json.loads 次数均为 1。"""
        p2_file = review_debt.p2_path(self.root)
        orig_read_text = Path.read_text
        orig_json_loads = json.loads

        for case_name, items in (
            ("open_only", [_row("P2-STABLE-OPEN", status="open")]),
            ("with_committed_argued", [_row("P2-STABLE-OPEN", status="open"), _row("P2-STABLE-ARG", status="argued")]),
        ):
            doc = {"schema": review_debt.P2_SCHEMA, "items": items}
            _write_p2_file(p2_file, doc)
            for label, invoke in (
                ("ledger_close_cache_miss", lambda: ledger_close._read_p2_cached(self.root)[0]),
                ("p2_document", lambda: review_debt.p2_document(self.root)),
                ("closure_gate", lambda: review_debt.closure_gate(self.root, now="2026-11-29T05:20:00+08:00")),
            ):
                with self.subTest(case=case_name, entry=label):
                    counts = {"read_text": 0, "json_loads": 0}
                    def counted_read_text(path_self: Path, *args: object, **kwargs: object) -> str:
                        if path_self == p2_file:
                            counts["read_text"] += 1
                        return orig_read_text(path_self, *args, **kwargs)
                    def counted_json_loads(raw: str | bytes | bytearray, *args: object, **kwargs: object) -> object:
                        counts["json_loads"] += 1
                        return orig_json_loads(raw, *args, **kwargs)
                    with (
                        mock.patch.object(Path, "read_text", counted_read_text),
                        mock.patch.object(review_debt.json, "loads", side_effect=counted_json_loads),
                        mock.patch.object(review_debt, "_p2_lock", side_effect=AssertionError("只读投影不得取写锁")),
                    ):
                        result = invoke()
                    self.assertEqual(counts, {"read_text": 1, "json_loads": 1})
                    if label != "closure_gate":
                        self.assertEqual(result, doc)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
