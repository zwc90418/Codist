"""DRW-0003 rev17 R17-02 收据：六种收口情形的行为证据。

不是码表测试：每种情形都真跑一次 CLI/注册入口，断言退出码、码面文本与账本是否变化。
夹具复用 ``tests.test_milestone_close``（缺口/证据/幂等）与
``tests.test_milestone_frozen``（冻结门），全部在临时 root 上，不碰本仓账本。
"""
from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from codist import drawing

from tests.test_milestone_close import (
    build_root,
    events,
    read_drawing,
    run,
    write_drawing,
)
from tests.test_milestone_frozen import (
    close_milestone,
    fake_checkers,
    full_check,
    prepare_root,
    write_revision,
)


class ClosureSixCasesBehaviorTest(unittest.TestCase):
    def test_c1_unclosed_confirm_is_rejected_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp)
            block = read_drawing(root)
            block["scope"]["req_refs"].remove("REQ-02")
            write_drawing(root, block)
            code, out, _err = run(root, "confirm", "--milestone", "M1")
            self.assertEqual(code, 2, out + _err)
            self.assertIn("E_MILESTONE_NOT_READY", out)
            self.assertIn("fix", out, "缺口拒绝必须给 fix")
            self.assertEqual(events(root), [], "有缺口 confirm 不得写事件")

    def test_c2_frozen_milestone_rejects_new_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare_root(root)
            self.assertEqual(full_check(path, root), [])
            close_milestone(root, "M1")
            before = len(events(root))
            write_revision(path, 2)
            findings = full_check(path, root)
            self.assertTrue(findings)
            self.assertEqual(findings[0]["code"], "E_MILESTONE_NOT_READY")
            self.assertIn("已收口（冻结）", findings[0]["message"])
            out, err = io.StringIO(), io.StringIO()
            with fake_checkers(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                cli_code = drawing.main(["check", str(path), "--root", str(root)])
            self.assertEqual(cli_code, 2, out.getvalue() + err.getvalue())
            text = out.getvalue() + err.getvalue()
            self.assertIn("E_MILESTONE_NOT_READY", text)
            self.assertIn("fix", text, "冻结拒绝必须给 fix")
            self.assertFalse((root / "drawings" / "DRW-0001.rev2.json").exists())
            self.assertEqual(len(events(root)), before, "冻结拒绝不得写事件")

    def test_c3_unknown_milestone_is_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp)
            code, _out, err = run(root, "check", "--milestone", "M9")
            self.assertEqual(code, 3, err)
            self.assertIn("E_MILESTONE_UNKNOWN", err)
            self.assertIn("fix", err, "输入错必须给 fix")

    def test_c4_missing_plan_is_an_input_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp)
            (root / "docs" / "plan.milestones.json").unlink()
            code, _out, err = run(root, "check", "--milestone", "M1")
            self.assertEqual(code, 3, err)
            self.assertIn("E_BLOCK_MISSING", err)
            self.assertIn("fix", err, "输入错必须给 fix")

    def test_c5_evidence_exit_mismatch_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp)
            block = read_drawing(root)
            block["tasks"][0]["steps"][0]["run"]["expect_exit"] = 1
            write_drawing(root, block)
            code, out, _err = run(root, "confirm", "--milestone", "M1")
            self.assertEqual(code, 2, out + _err)
            self.assertIn("E_MILESTONE_NOT_READY", out)
            self.assertIn("DRW-0001/T01/C-01", out)
            self.assertIn("fix", out, "证据缺口必须给 fix")

    def test_c6_repeat_confirm_is_idempotent_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = build_root(tmp)
            self.assertEqual(run(root, "confirm", "--milestone", "M1")[0], 0)
            code, out, _err = run(root, "confirm", "--milestone", "M1")
            self.assertEqual(code, 0, out + _err)
            self.assertIn("已收口", out)
            self.assertEqual(len(events(root)), 1, "同证据重复 confirm 不得追加事件")


if __name__ == "__main__":
    unittest.main()
