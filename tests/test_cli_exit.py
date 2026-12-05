"""T06：四个 CLI 在临时仓库上的成功出口与账本结构损坏拒绝。"""

from __future__ import annotations

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import milestones
from codist.ledger_store import Ledger


ROOT = Path(__file__).resolve().parents[1]
#: 只读命令：干净副本上必须退 0（``milestones check`` 只读，但**读账本**取上游 pin）。
COMMANDS = (
    ("codist.drawing", "check", "drawings/DRW-0001.md"),
    ("codist.milestones", "check", "docs/MILESTONES.draft.md"),
    ("codist.plan", "--check"),
    ("codist.prd", "check", "prd/PRD-0001.md"),
)
#: PRD 的 AC-141 契约债已按 R1 棘轮基线降级为 warn；干净副本上默认门禁 exit 0。
PRD_CHECK = ("codist.prd", "check", "prd/PRD-0001.md")
#: 会读账本的命令：半账本上必须给出带码拒绝（REQ-114 起 milestones check 也在这一组）。
LEDGER_COMMANDS = (
    PRD_CHECK,
    COMMANDS[0],
    COMMANDS[1],
    ("codist.plan", "--check"),
    ("codist.milestones", "confirm", "docs/MILESTONES.draft.md"),
)
CONFIRM = ("codist.milestones", "confirm", "docs/MILESTONES.draft.md")
PLAN_PATH = Path("docs/plan.milestones.json")


class CliExitTest(unittest.TestCase):
    def copy_root(self) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        # @7 的 E_CREATED_COVERAGE 要按工作树判 tests/ 与 src/；干净副本必须带上它们。
        for directory in ("prd", "drawings", "docs", "ledger", "arch", "tests", "src"):
            shutil.copytree(
                ROOT / directory, root / directory,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
            )
        return root

    def half_ledger(self, root: Path) -> None:
        ledger = Ledger(root)
        if not ledger.head_path.is_file():
            self.assertIsNotNone(ledger.last(), "precondition: current must hold events to rebuild HEAD")
        self.assertTrue(ledger.head_path.is_file())
        ledger.path.unlink()
        self.assertFalse(ledger.path.exists())

    def snapshot(self, root: Path) -> dict[str, bytes]:
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file() and path.name != ".lock"
        }

    def cli(self, root: Path, command: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
        module, *arguments = command
        if module in {"codist.prd", "codist.drawing"}:
            arguments[-1] = str(root / arguments[-1])
        environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, "-m", module, *arguments, "--root", str(root)],
            cwd=ROOT, env=environment, capture_output=True, text=True,
            encoding="utf-8", timeout=60, check=False,
        )

    def assert_refusal(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.stdout, "", "拒绝前不得输出成功消息")
        lines = result.stderr.splitlines()
        self.assertTrue(lines, "拒绝必须输出带码详情")
        prefix = "E_SEGMENT_TAMPERED: "
        self.assertTrue(lines[0].startswith(prefix), lines[0])
        self.assertTrue(lines[0][len(prefix):].strip(), "拒绝码后必须有详情")

    def test_clean_copy_commands_succeed(self) -> None:
        for command in COMMANDS:
            with self.subTest(command=command):
                root = self.copy_root()
                result = self.cli(root, command)
                if command == COMMANDS[0]:
                    output = result.stdout + result.stderr
                    codes = {
                        line.split()[0].rstrip(":")
                        for line in output.splitlines()
                        if line.startswith("E_")
                    }
                    self.assertEqual(codes, set(), output)
                    # DRW-0001 rev30 的 T05/T07 仅声明依赖 T01，没有 consumes；清债见 docs/TODO.md。
                    warnings = [line.partition(":")[0] for line in output.splitlines() if line.startswith("W_")]
                    self.assertCountEqual(warnings, [
                        "W_ORDER_DECLARED_ONLY /tasks/3/depends_on/0",
                        "W_ORDER_DECLARED_ONLY /tasks/5/depends_on/0",
                    ], output)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_clean_copy_prd_check_reports_contract_debt(self) -> None:
        """干净副本上 ``prd check`` exit 0：契约债是逐条可枚举的 warn，不是豁免。"""
        root = self.copy_root()
        result = self.cli(root, PRD_CHECK)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("E_PRD_CONTRACT_DEBT", result.stdout)
        self.assertIn("E_AC_UNREACHABLE", result.stdout)
        self.assertNotIn("E_AC_UNVERIFIABLE", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_half_ledger_commands_have_coded_refusal(self) -> None:
        for command in LEDGER_COMMANDS:
            with self.subTest(command=command):
                root = self.copy_root()
                self.half_ledger(root)
                before = self.snapshot(root)
                result = self.cli(root, command)
                self.assert_refusal(result)
                self.assertEqual(self.snapshot(root), before, "拒绝不得改写产物或修复账本")

    def test_half_ledger_rebuilds_missing_ignored_head(self) -> None:
        root = self.copy_root()
        (root / "ledger/HEAD.json").unlink(missing_ok=True)
        self.half_ledger(root)
        result = self.cli(root, ("codist.drawing", "check", "drawings/DRW-0001.md"))
        self.assert_refusal(result)

    def test_confirm_refusal_preserves_existing_plan_bytes(self) -> None:
        root = self.copy_root()
        target = root / PLAN_PATH
        target.write_bytes(b"existing plan must remain byte-identical\r\n")
        before = target.read_bytes()
        self.half_ledger(root)
        result = self.cli(root, CONFIRM)
        self.assert_refusal(result)
        self.assertEqual(target.read_bytes(), before)

    def test_confirm_refusal_does_not_create_missing_plan(self) -> None:
        root = self.copy_root()
        target = root / PLAN_PATH
        target.unlink()
        self.half_ledger(root)
        before = self.snapshot(root)
        result = self.cli(root, CONFIRM)
        self.assert_refusal(result)
        self.assertFalse(target.exists(), "拒绝不得留下新的里程碑产物")
        self.assertEqual(self.snapshot(root), before)

    def test_milestones_check_reads_the_registered_pin(self) -> None:
        """REQ-114：``check`` 只读但**必须读账本**——上游 pin 的权威在账本里。

        半账本按不可证拒（带码，不改写产物），而不是绕过账本直接看 Markdown 工作稿。
        """
        root = self.copy_root()
        self.half_ledger(root)
        before = self.snapshot(root)
        result = self.cli(root, ("codist.milestones", "check", "docs/MILESTONES.draft.md"))
        self.assert_refusal(result)
        self.assertEqual(self.snapshot(root), before, "check 必须全程只读")
        with mock.patch.object(
            milestones, "Ledger", side_effect=AssertionError("check 必须读账本取上游 pin")
        ):
            with self.assertRaises(AssertionError):
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    milestones.main(["check", "--root", str(root)])

    def test_confirm_on_current_draft_refuses_until_arch_is_pinned(self) -> None:
        """M4.2 起 ``milestones confirm`` 必须有 ``@2`` 草案 + 已注册 ARCH（REQ-91）。"""
        root = self.copy_root()
        # rev10 注册后真实草案已是 @2；这里把副本改回 @1，验证 confirm 仍拒绝非 @2 草案。
        draft = root / "docs" / "MILESTONES.draft.md"
        draft.write_text(
            draft.read_text(encoding="utf-8").replace(
                '"codist/milestones@2"', '"codist/milestones@1"'),
            encoding="utf-8", newline="\n")
        before = self.snapshot(root)
        result = self.cli(root, CONFIRM)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        output = result.stdout + result.stderr
        self.assertIn("E_MS_SCHEMA_NOT_REGISTERABLE", output)
        self.assertEqual(self.snapshot(root), before, "拒绝不得留下产物或事件")


if __name__ == "__main__":
    unittest.main()
