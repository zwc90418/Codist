"""夹具隔离：``closure._needs_isolation`` 的判定边界。

PRE-M4 决策 (b)：``drawing amend|close|reopen --root tests/fixtures/<x>`` 会写
夹具（账本/产物），必须放进整仓临时副本里跑。判据按**解析后的真实路径**，
``..``/相对/绝对/``--root=`` 都要一致；解析失败时 fail-closed（不隔离）。
既有 ``--write`` 与无 ``--root`` 的 ``ledger rotate`` 行为不能变。
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import closure

from tests.support import ROOT


def argv(*tail: str) -> list[str]:
    return [sys.executable, "-m", "codist.drawing", *tail]


class FixtureIsolationPositiveTest(unittest.TestCase):
    def test_close_cycle_relative(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv(
                    "close",
                    "tests/fixtures/close-cycle/drawings/DRW-9001.md",
                    "--reason",
                    "e2e",
                    "--capability-ref",
                    "e2e",
                    "--root",
                    "tests/fixtures/close-cycle",
                ),
                ROOT,
            )
        )

    def test_reopen_cycle_relative(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv(
                    "reopen",
                    "tests/fixtures/close-cycle/drawings/DRW-9001.md",
                    "--reason",
                    "e2e",
                    "--approved-by",
                    "operator",
                    "--capability-ref",
                    "e2e",
                    "--scope",
                    "T01",
                    "--root",
                    "tests/fixtures/close-cycle",
                ),
                ROOT,
            )
        )

    def test_amend_cycle_relative(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv(
                    "amend",
                    "tests/fixtures/amend-cycle/drawings/DRW-9002.md",
                    "--reason",
                    "repair",
                    "--of",
                    "1",
                    "--root",
                    "tests/fixtures/amend-cycle",
                ),
                ROOT,
            )
        )

    def test_scope_change_dotdot(self) -> None:
        # bad-missing/.. 解析回 scope-change：必须按真实路径判，而不是按字符串。
        self.assertTrue(
            closure._needs_isolation(
                argv(
                    "amend",
                    "tests/fixtures/scope-change/drawings/DRW-9004.md",
                    "--reason",
                    "scope",
                    "--of",
                    "1",
                    "--root",
                    "tests/fixtures/scope-change/bad-missing/..",
                ),
                ROOT,
            )
        )

    def test_scope_change_absolute(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv(
                    "close",
                    str(ROOT / "tests/fixtures/scope-change/drawings/DRW-9004.md"),
                    "--reason",
                    "e2e",
                    "--capability-ref",
                    "e2e",
                    "--root",
                    str(ROOT / "tests/fixtures/scope-change"),
                ),
                ROOT,
            )
        )

    def test_root_equals_form(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv("close", "x", "--root=tests/fixtures/close-cycle"),
                ROOT,
            )
        )

    def test_relative_root_resolved_against_repo_not_process_cwd(self) -> None:
        # 子进程 cwd 是仓库根；closure 自己从别处启动时，相对 --root 仍必须
        # 按仓库根解析，否则会漏隔离并把真实夹具写脏。
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                self.assertTrue(
                    closure._needs_isolation(
                        argv("amend", "x", "--root", "tests/fixtures/close-cycle"),
                        ROOT,
                    )
                )
            finally:
                os.chdir(previous)

    @unittest.skipUnless(os.name == "nt", "大小写只在大小写不敏感文件系统上有意义")
    def test_case_insensitive(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                argv("amend", "x", "--root", "TESTS/Fixtures/CLOSE-CYCLE"),
                ROOT,
            )
        )


class FixtureIsolationNegativeTest(unittest.TestCase):
    def assertNotIsolated(self, args: list[str]) -> None:
        self.assertFalse(closure._needs_isolation(args, ROOT))

    def test_root_build(self) -> None:
        self.assertNotIsolated(argv("amend", "x", "--root", "build/x"))

    def test_root_other_tests_dir(self) -> None:
        self.assertNotIsolated(argv("amend", "x", "--root", "tests/other"))

    def test_non_drawing_command(self) -> None:
        self.assertNotIsolated(
            [sys.executable, "-m", "codist.ledger", "verify", "--root",
             "tests/fixtures/close-cycle"]
        )

    def test_drawing_without_root(self) -> None:
        self.assertNotIsolated(argv("close", "tests/fixtures/close-cycle/x.md"))

    def test_drawing_check_is_read_only(self) -> None:
        self.assertNotIsolated(
            argv("check", "x", "--root", "tests/fixtures/close-cycle")
        )

    def test_fixtures_directory_itself(self) -> None:
        # 只隔离 fixtures 的**下级**；fixtures 根不是某张图的根。
        self.assertNotIsolated(argv("amend", "x", "--root", "tests/fixtures"))

    def test_dotdot_leaves_fixtures(self) -> None:
        self.assertNotIsolated(
            argv("amend", "x", "--root", "tests/fixtures/../../build")
        )

    def test_sibling_prefix_is_not_a_child(self) -> None:
        # tests/fixtures-x 不是 tests/fixtures 的子目录（前缀陷阱）。
        self.assertNotIsolated(argv("amend", "x", "--root", "tests/fixtures-x"))

    def test_missing_root_value(self) -> None:
        self.assertNotIsolated(argv("amend", "x", "--root"))

    def test_unrelated_python_module(self) -> None:
        self.assertNotIsolated(
            [sys.executable, "-m", "codist.closure", "--root",
             "tests/fixtures/close-cycle"]
        )

    def test_not_python_m(self) -> None:
        self.assertNotIsolated(
            ["cmd.exe", "/c", "drawing", "amend", "--root",
             "tests/fixtures/close-cycle"]
        )

    def test_resolve_failure_is_not_isolated(self) -> None:
        with mock.patch.object(Path, "resolve", side_effect=OSError("boom")):
            self.assertNotIsolated(
                argv("amend", "x", "--root", "tests/fixtures/close-cycle")
            )


class IsolationExecutionTest(unittest.TestCase):
    def test_absolute_paths_are_remapped_into_copy(self) -> None:
        root = ROOT
        run_root = Path(tempfile.gettempdir()) / "codist-copy"
        argv = [
            sys.executable,
            "-m",
            "codist.drawing",
            "amend",
            str(root / "tests/fixtures/scope-change/drawings/DRW-9004.md"),
            "--reason",
            "scope",
            "--of",
            "1",
            "--root",
            str(root / "tests/fixtures/scope-change"),
        ]
        mapped = closure._remap_isolated_argv(argv, root, run_root)
        self.assertTrue(mapped[4].startswith(str(run_root)))
        self.assertEqual(
            mapped[10], str(run_root / "tests/fixtures/scope-change")
        )

    def test_absolute_root_equals_form_is_remapped(self) -> None:
        root = ROOT
        run_root = Path(tempfile.gettempdir()) / "codist-copy"
        argv = [
            sys.executable,
            "-m",
            "codist.drawing",
            "close",
            "x",
            "--root=" + str(root / "tests/fixtures/close-cycle"),
        ]
        mapped = closure._remap_isolated_argv(argv, root, run_root)
        self.assertEqual(
            mapped[5],
            "--root=" + str(run_root / "tests/fixtures/close-cycle"),
        )

    def test_execution_writes_copy_not_real_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / "tests" / "fixtures" / "x"
            fixture.mkdir(parents=True)
            package = root / "src" / "codist"
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("", encoding="utf-8")
            (package / "drawing.py").write_text(
                "import sys\n"
                "from pathlib import Path\n"
                "root = Path(sys.argv[sys.argv.index('--root') + 1])\n"
                "(root / 'marker.txt').write_text('written', encoding='utf-8')\n",
                encoding="utf-8",
            )
            item = {
                "cmd": f"{{python}} -m codist.drawing close x --root {fixture}"
            }
            state: dict = {"temporary": None, "root": None}
            try:
                result = closure._run_command(item, root, state)
            finally:
                if state["temporary"] is not None:
                    state["temporary"].cleanup()
            self.assertEqual(result["actual_exit"], 0, result)
            self.assertTrue(result["isolated"])
            self.assertFalse(
                (fixture / "marker.txt").exists(),
                "绝对 --root 仍指向真实工作树：隔离没有重映射 argv",
            )


class ExistingIsolationBehaviourTest(unittest.TestCase):
    def test_ledger_rotate_without_root_still_isolated(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                [sys.executable, "-m", "codist.ledger", "rotate"], ROOT
            )
        )

    def test_ledger_rotate_with_root_not_isolated(self) -> None:
        self.assertFalse(
            closure._needs_isolation(
                [sys.executable, "-m", "codist.ledger", "rotate", "--root",
                 "tests/fixtures/replay"],
                ROOT,
            )
        )

    def test_write_flag_still_isolated(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                [sys.executable, "-m", "codist.whatever", "--write"], ROOT
            )
        )


class InitIsolationTest(unittest.TestCase):
    """AC-127 的 ``codist init`` 会建目录：证据轮在真实仓库里跑会留下空目录，
    ``sources check`` 随后按新项目报 306 个问题。"""

    def test_unified_init_is_isolated(self) -> None:
        self.assertTrue(
            closure._needs_isolation(
                [sys.executable, "-m", "codist", "init", "demo"], ROOT
            )
        )

    def test_read_only_next_is_not_isolated(self) -> None:
        self.assertFalse(
            closure._needs_isolation([sys.executable, "-m", "codist", "next"], ROOT)
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
