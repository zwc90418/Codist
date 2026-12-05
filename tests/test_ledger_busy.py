"""并发冲突必须有自己的码：四个入口退 4、首行带 E_LEDGER_BUSY（REQ-06 的可重试归类）。

四个有锁入口：prd、drawing、milestones、plan。ledger 的 rotate/recover 也抢锁，
但入口按通用出口退 2，首行同样是 E_LEDGER_BUSY。本文件的 mock 用例只证明"接住了异常"；
真实 OS 锁是否传播到入口由 ``tests.test_ledger_busy_real`` 负责。
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
import unittest
from unittest import mock

import importlib

from codist import drawing, milestones, plan, prd
from codist.ledger_codes import LEDGER_CODES
from codist.ledger_core import LedgerBusy, LedgerError


class BusyCodeTest(unittest.TestCase):
    def test_busy_has_its_own_code(self) -> None:
        error = LedgerBusy("另一个写者")
        self.assertEqual(error.code, "E_LEDGER_BUSY")
        self.assertIn("E_LEDGER_BUSY", LEDGER_CODES)
        self.assertNotEqual(error.code, LedgerError("x").code)

    def _run(self, module, argv: list[str]) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(argv)
        return code, err.getvalue()

    def test_prd_returns_4_with_code(self) -> None:
        with mock.patch("codist.prd.register_file", side_effect=LedgerBusy("另一个写者")):
            code, err = self._run(prd, ["register", "x.md"])
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)

    def test_drawing_returns_4_with_code(self) -> None:
        with mock.patch("codist.drawing.check_file", side_effect=LedgerBusy("另一个写者")):
            code, err = self._run(drawing, ["check", "x.md"])
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)

    def test_milestones_returns_4_with_code(self) -> None:
        with (mock.patch("codist.milestones.Ledger") as ledger_type,
              mock.patch("codist.milestones._prd_context", wraps=milestones._prd_context) as prd_context):
            ledger_type.return_value.dir = Path("ledger")
            ledger_type.return_value.events.side_effect = LedgerBusy("另一个写者")
            ledger_type.return_value.verified_events.side_effect = LedgerBusy("另一个写者")
            ledger_type.return_value.append.side_effect = LedgerBusy("另一个写者")
            code, err = self._run(milestones, ["confirm", "docs/MILESTONES.draft.md"])
            ledger_type.return_value.verified_events.assert_called_once_with()
            prd_context.assert_not_called()
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)

    def test_plan_returns_4_with_code(self) -> None:
        # 隔离 Ledger.locked()：这个 mock 只证明 plan 把 LedgerBusy 转成退 4，
        # 不应依赖真仓库的锁文件可写；真实锁的传播归 test_ledger_busy_real。
        with mock.patch("codist.plan.Ledger") as ledger_type:
            ledger_type.return_value.locked.return_value = contextlib.nullcontext()
            with mock.patch("codist.plan.load_events", side_effect=LedgerBusy("另一个写者")):
                code, err = self._run(plan, ["--check"])
        self.assertEqual(code, 4)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)

    def test_ledger_returns_2_but_still_names_the_code(self) -> None:
        # 入口模块只许 -m 运行，所以运行时才 import。
        ledger = importlib.import_module("codist.ledger")
        with mock.patch("codist.ledger.ledger_store.verify", side_effect=LedgerBusy("另一个写者")):
            code, err = self._run(ledger, ["verify", "--full"])
        self.assertEqual(code, 2)
        self.assertTrue(err.startswith("E_LEDGER_BUSY: "), err)


if __name__ == "__main__":
    unittest.main()
