"""DRW-0016/T12-fix：自指判准收窄成“同根自指”（AC-73 的 CLI 面要有证据）。

回归现场：``DRW-0019/T01/C-07`` 的证据是
``closure check --milestone M6 --root tests/fixtures/review/p2-debt/closed``，
旧判据只看命令里有没有 ``codist.closure``，就把**夹具根**收口也当成“自指”跳过，
于是这条 CLI 证据永远没有执行记录。

收窄后的判准：缺 ``--root``（cwd 就是本次根）或 ``--root`` 解析后等于本次收口的根
才算自指；``--root`` 落到夹具根的命令必须照常执行，并按真实退出码判定。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist import closure
from codist.ledger_store import Ledger
from tests.support import ROOT

#: ``DRW-0019/T01/C-07`` 的逐字命令（``%TEMP%`` 副本里也一样）。
FIXTURE_ROOT = "tests/fixtures/review/p2-debt/closed"
FIXTURE_CMD = (
    "{python} -m codist.closure check --milestone M6 --root " + FIXTURE_ROOT
)


def _argv(command: str) -> list[str]:
    parsed = closure._argv(command)
    assert parsed is not None
    return parsed


class SelfReferencePredicateTest(unittest.TestCase):
    def test_same_root_closure_run_is_self_reference(self) -> None:
        for command in (
            "{python} -m codist.closure check --milestone M6",
            "{python} -m codist.closure check --milestone M6 --root .",
            "{python} -m codist.closure check --milestone M6 --root " + str(ROOT),
        ):
            with self.subTest(command=command):
                self.assertTrue(
                    closure._is_self_closure_run(_argv(command), ROOT), command)

    def test_fixture_root_closure_run_is_not_self_reference(self) -> None:
        for command in (
            FIXTURE_CMD,
            "{python} -m codist.closure check --milestone M6 --root=" + FIXTURE_ROOT,
            "{python} -m codist.closure check --milestone M6 --root "
            + str(ROOT / FIXTURE_ROOT),
        ):
            with self.subTest(command=command):
                self.assertFalse(
                    closure._is_self_closure_run(_argv(command), ROOT), command)

    def test_help_and_other_modules_are_not_self_reference(self) -> None:
        for command in (
            "{python} -m codist.closure --help",
            "{python} -m unittest tests.test_closure_idempotent",
            "{python} -c import codist.closure",
        ):
            with self.subTest(command=command):
                self.assertFalse(
                    closure._is_self_closure_run(_argv(command), ROOT), command)


class SelfReferenceExecutionTest(unittest.TestCase):
    def test_same_root_closure_command_is_still_skipped(self) -> None:
        state = {"temporary": None, "root": None}
        result = closure._run_command(
            {"cmd": "{python} -m codist.closure check --milestone M6"},
            ROOT, state,
        )
        self.assertTrue(result["self_skipped"])
        self.assertIsNone(result["actual_exit"], "跳过不等于执行过")

    def test_fixture_root_closure_command_really_runs(self) -> None:
        state = {"temporary": None, "root": None}
        result = closure._run_command({"cmd": FIXTURE_CMD}, ROOT, state)
        self.assertFalse(result.get("self_skipped"))
        self.assertEqual(result["actual_exit"], 0, result)
        self.assertTrue(result["output_sha256"], "真跑必须留下输出摘要")

    def test_fixture_root_exit_code_is_taken_from_the_child(self) -> None:
        """同一夹具根、不存在的里程碑：子进程退 3，证据不得伪装成通过或跳过。"""
        command = FIXTURE_CMD.replace("--milestone M6", "--milestone M9")
        state = {"temporary": None, "root": None}
        result = closure._run_command({"cmd": command}, ROOT, state)
        self.assertFalse(result.get("self_skipped"))
        self.assertEqual(result["actual_exit"], 3, result)


class FixtureConfirmIsolationTest(unittest.TestCase):
    """P1 回归：异根 ``closure confirm`` 现在会真跑，必须隔离其写入口。

    夹具根 confirm 会追加 ``milestone.closed`` 并写 ``docs/closure/<m>.json``；
    不隔离就等于让证据直接把真实夹具账本写脏。
    """

    def test_fixture_root_confirm_is_isolated(self) -> None:
        for command in (
            "{python} -m codist.closure confirm --milestone M6 --root " + FIXTURE_ROOT,
            "{python} -m codist.closure confirm --milestone M6 --root=" + FIXTURE_ROOT,
            "{python} -m codist.closure confirm --milestone M6 --root "
            + str(ROOT / FIXTURE_ROOT),
        ):
            with self.subTest(command=command):
                self.assertTrue(
                    closure._needs_isolation(_argv(command), ROOT), command)

    def test_fixture_root_check_stays_unisolated(self) -> None:
        """``check`` 只读：沿用既有行为，不做多余的整仓复制。"""
        self.assertFalse(closure._needs_isolation(_argv(FIXTURE_CMD), ROOT))

    def test_confirm_without_root_is_not_isolated_here(self) -> None:
        # 同根 confirm 在 ``_run_command`` 里更早被判成自指跳过，不会走到隔离。
        self.assertFalse(closure._needs_isolation(
            _argv("{python} -m codist.closure confirm --milestone M6"), ROOT))

    def test_isolated_root_skips_nested_copies_and_runtime_outputs(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        retained = root / "docs" / "input.md"
        nested = root / ".tmp" / "nested" / "repo" / "docs" / "input.md"
        runtime = root / "run" / "x"
        for path in (retained, nested, runtime):
            path.parent.mkdir(parents=True)
            path.write_text("fixture", encoding="utf-8")

        state = {}
        copied = closure._isolated_root(root, state)
        self.addCleanup(state["temporary"].cleanup)
        self.assertEqual((copied / retained.relative_to(root)).read_text(encoding="utf-8"), "fixture")
        for directory in (".tmp", "run"):
            with self.subTest(directory=directory):
                self.assertFalse((copied / directory).exists())

    def test_fixture_confirm_execution_writes_copy_not_real_fixture(self) -> None:
        fixture = ROOT / FIXTURE_ROOT
        ledger = Ledger(fixture).path
        before = ledger.read_bytes()
        projection = fixture / "docs" / "closure" / "M6.json"
        self.assertFalse(projection.exists())
        state: dict = {"temporary": None, "root": None}
        try:
            result = closure._run_command(
                {"cmd": "{python} -m codist.closure confirm --milestone M6 "
                        "--root " + FIXTURE_ROOT},
                ROOT, state,
            )
            self.assertEqual(result["actual_exit"], 0, result)
            self.assertTrue(result["isolated"])
            copied = (state["root"] / FIXTURE_ROOT / "docs" / "closure" / "M6.json")
            self.assertTrue(copied.is_file(),
                            "confirm 没在副本里写投影：用例没有证明写入口真在跑")
        finally:
            if state["temporary"] is not None:
                state["temporary"].cleanup()
        self.assertEqual(ledger.read_bytes(), before,
                         "隔离没有生效：真实夹具账本被写脏")
        self.assertFalse(projection.exists(), "隔离没有生效：真实夹具投影被写")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
