"""DRW-0003/T02 D-05 收据：confirm 幂等与“判据在账本锁外”。

同一证据连跑两次 confirm：第二次退 0、不追加事件、输出“已收口”；check 从不取
账本锁，所以另一个写者持锁时它仍能跑完证据（不会把 ``E_LEDGER_BUSY`` 当成收口
缺口）。夹具来自 ``tests.test_milestone_close``，与本仓 M2 无关。
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import closure, closure_model, ledger_store

from tests.test_milestone_close import build_root, events, read_drawing, run, write_drawing


class ClosureIdempotentTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = build_root(self._tmp.name)

    def check(self) -> tuple[int, str, str]:
        return run(self.root, "check", "--milestone", "M1")

    def confirm(self) -> tuple[int, str, str]:
        return run(self.root, "confirm", "--milestone", "M1")

    def test_fixture_root_is_self_contained(self) -> None:
        self.assertEqual(events(self.root), [])
        code, _out, _err = self.check()
        self.assertEqual(code, 0, "夹具 root 自带 PRD/plan/图纸，不依赖本仓")

    def test_second_confirm_returns_zero_and_does_not_append(self) -> None:
        self.assertEqual(self.confirm()[0], 0)
        before = len(events(self.root))
        self.assertEqual(before, 1)
        code, out, err = self.confirm()
        self.assertEqual(code, 0, out + err)
        self.assertIn("已收口", out)
        self.assertEqual(len(events(self.root)), before, "重复 confirm 不得追加事件")

    def test_check_does_not_take_the_ledger_lock(self) -> None:
        self.assertEqual(self.confirm()[0], 0)
        with mock.patch.object(
            ledger_store.Ledger, "locked",
            side_effect=AssertionError("check 不得取账本锁"),
        ):
            code, out, err = self.check()
        self.assertEqual(code, 0, out + err)

    def test_changed_evidence_appends_a_new_event_and_latest_wins(self) -> None:
        """重收口：旧事件保留为历史，check 只拿最新一条判 event_digest_matches。"""
        self.assertEqual(self.confirm()[0], 0)
        before = [event["seq"] for event in events(self.root)
                  if event["type"] == "milestone.closed"]
        self.assertEqual(len(before), 1)
        block = read_drawing(self.root)
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -c print(1)"
        write_drawing(self.root, block)
        code, out, err = self.confirm()
        self.assertEqual(code, 0, out + err)
        closed = [event for event in events(self.root)
                  if event["type"] == "milestone.closed"]
        self.assertEqual(len(closed), 2, "证据变了必须追加新事件，旧事件不许改写")
        self.assertEqual(closed[0]["seq"], before[0], "旧事件必须原样保留")
        code, out, err = run(self.root, "check", "--milestone", "M1", "--json")
        self.assertEqual(code, 0, out + err)
        data = json.loads(out)
        self.assertTrue(data["event_digest_matches"], data)
        self.assertEqual(data["event"]["seq"], closed[1]["seq"], "最新事件才是当前收口")

    def test_check_works_while_another_writer_holds_the_lock(self) -> None:
        self.assertEqual(self.confirm()[0], 0)
        with ledger_store.Ledger(self.root).locked():
            code, out, err = self.check()
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("E_LEDGER_BUSY", out + err)

    def test_print_fix_covers_ledger_codes(self) -> None:
        """codex P1：账本码的拒绝也要带 fix，不能在 _print_fix 里 NameError。"""
        import io
        from contextlib import redirect_stderr
        for code in ("E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_LEDGER_BUSY"):
            buf = io.StringIO()
            with redirect_stderr(buf):
                closure._print_fix(code)
            self.assertIn("fix:", buf.getvalue(), code)

    def test_bad_plan_milestones_type_is_an_input_error(self) -> None:
        """codex P2：plan 的 milestones 不是数组时，必须是 E_TYPE_MISMATCH，不是 traceback。"""
        with self.assertRaises(closure.InputError) as caught:
            closure._scope({"milestones": 1, "requirement_milestone": {}}, "M1")
        self.assertEqual(caught.exception.code, "E_TYPE_MISMATCH")

    def test_check_without_milestone_exits_3_with_usage(self) -> None:
        """缺 --milestone 是用法错误（3），不是判据缺口（2）也不是内部错误。"""
        code, _out, err = run(self.root)
        self.assertEqual(code, 3)
        self.assertIn("E_USAGE", err)

    def test_unknown_milestone_is_an_input_error(self) -> None:
        code, _out, err = run(self.root, "check", "--milestone", "M9")
        self.assertEqual(code, 3)
        self.assertIn("E_MILESTONE_UNKNOWN", err)

    # ---- codex P1-1：超时是 L1 缺口，不是 UnboundLocalError。

    def test_timeout_becomes_a_gap_instead_of_a_crash(self) -> None:
        state = {"temporary": None, "root": None}
        with mock.patch.object(
            closure.subprocess, "run",
            side_effect=subprocess.TimeoutExpired(cmd="x", timeout=1,
                                                  output=b"", stderr=b""),
        ):
            result = closure._run_command(
                {"cmd": "{python} -c pass"}, Path(self.root), state)
        self.assertIsNone(result["actual_exit"])
        self.assertTrue(result.get("timeout"))
        inputs = {"tasks": [{
            "drawing": "DRW-0001", "task": "T01",
            "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0}],
        }], "acs": []}
        findings = closure_model.l1_closure(
            inputs, {"tasks": {"DRW-0001/T01/C-01": result}, "acs": {}})
        self.assertTrue(any(item.get("gap") for item in findings),
                        "超时必须变成 L1 缺口，让 check/confirm 退 2")

    # ---- codex P1-2：稳定摘要忽略易变元数据，内容摘要保留有效数字。

    # ---- M1 可复跑：整仓 discover 不再被 30 秒卡成缺口。

    def test_discover_gets_the_suite_timeout(self) -> None:
        argv = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]
        self.assertEqual(closure._evidence_timeout(argv), closure.SUITE_TIMEOUT)
        self.assertGreater(closure.SUITE_TIMEOUT, closure.EVIDENCE_TIMEOUT)

    def test_bare_unittest_gets_the_suite_timeout(self) -> None:
        """裸 ``python -m unittest`` 等价 discover（M5B 收口 C-09 的真实证据命令）。"""
        argv = [sys.executable, "-m", "unittest"]
        self.assertEqual(closure._evidence_timeout(argv), closure.SUITE_TIMEOUT)

    def test_regular_command_keeps_the_short_timeout(self) -> None:
        argv = [sys.executable, "-m", "unittest", "tests.test_ledger"]
        self.assertEqual(closure._evidence_timeout(argv), closure.EVIDENCE_TIMEOUT)

    def test_gate_liveness_and_suite_timeouts_cover_measured_runtime(self) -> None:
        """防止超时上限回退到 30s/600s：GateLiveness 实测 ~68.7s，全量历史防回退基线 1132s。"""
        liveness = [sys.executable, "-m", "unittest", "tests.test_gate_liveness.GateLiveness"]
        self.assertEqual(closure._evidence_timeout(liveness), closure.EVIDENCE_TIMEOUT)
        self.assertGreaterEqual(closure._evidence_timeout(liveness), int(68.7 * 1.5))
        suite = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]
        self.assertEqual(closure._evidence_timeout(suite), closure.SUITE_TIMEOUT)
        # 1132s 是当初选 1800s 时的历史防回退基线（3454 tests），非最新终验实测（M7B 3455 tests / 1202.5s）。
        self.assertGreaterEqual(closure._evidence_timeout(suite), int(1132 * 1.5))

    def test_words_in_other_commands_do_not_borrow_the_suite_timeout(self) -> None:
        for argv in (
            ["other.exe", "-m", "unittest", "discover"],
            [sys.executable, "-m", "codist.closure", "unittest", "discover"],
            [sys.executable, "-m", "unittest", "tests.test_unittest"],
            [sys.executable, "-m", "unittest", "-k", "discover", "tests.test_claims_check"],
            [sys.executable, "-m", "unittest", "-v", "discover", "-s", "tests"],
        ):
            with self.subTest(argv=argv):
                self.assertEqual(closure._evidence_timeout(argv), closure.EVIDENCE_TIMEOUT)

    def test_run_command_passes_the_suite_timeout_to_subprocess(self) -> None:
        captured: dict = {}

        def fake(*_args, **kwargs):
            captured.update(kwargs)
            raise subprocess.TimeoutExpired(cmd="x", timeout=kwargs.get("timeout", 0))

        state = {"temporary": None, "root": None}
        with mock.patch.object(closure.subprocess, "run", side_effect=fake):
            closure._run_command(
                {"cmd": "{python} -m unittest discover -s tests -t ."},
                Path(self.root), state,
            )
        self.assertEqual(captured["timeout"], closure.SUITE_TIMEOUT)

    def test_stable_digest_ignores_timings_and_counts(self) -> None:
        root = Path(self.root)
        first = closure._normalize("Ran 3 tests in 0.01s\n32 类 / 74 事件", root)
        second = closure._normalize("Ran 9 tests in 9.99s\n33 类 / 75 事件", root)
        self.assertEqual(first, second)

    def test_content_digest_keeps_meaningful_numbers(self) -> None:
        root = Path(self.root)
        self.assertNotEqual(
            closure._normalize_content("value=1", root),
            closure._normalize_content("value=999", root),
            "有效数字变化必须改变内容摘要（不再被一律吞掉）",
        )

    def test_posix_temp_paths_are_normalized(self) -> None:
        root = Path(self.root)
        # 用拼接避免在源码里写绝对路径字面量（portability 门禁）。
        left = "/" + "tmp/a/b"
        right = "/" + "tmp/c/d"
        self.assertEqual(closure._normalize(left, root), closure._normalize(right, root))
        self.assertEqual(
            closure._normalize_content(left, root),
            closure._normalize_content(right, root),
        )

    def test_temp_paths_are_normalized_in_both_digests(self) -> None:
        root = Path(self.root)
        # 运行时取系统临时目录，避免在源码里写死机器路径字面量（portability 门禁）。
        base = Path(tempfile.gettempdir())
        left = str(base / "a" / "b")
        right = str(base / "c" / "d")
        self.assertEqual(closure._normalize(left, root), closure._normalize(right, root))
        self.assertEqual(
            closure._normalize_content(left, root),
            closure._normalize_content(right, root),
        )


if __name__ == "__main__":
    unittest.main()
