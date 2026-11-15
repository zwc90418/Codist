"""DRW-0016/T12-fix2：写命令一律隔离，只读命令一律不隔离。

背景：``_needs_isolation`` 旧判据只看 ``--root`` 是不是 ``tests/fixtures/`` 下的夹具，
于是 ``DRW-0016/T02/C-04``
（``{python} -m codist.prd confirm --resign tests/fixtures/audit/resign/PRD-0001.md``）
因为**没有** ``--root`` 被判“不需要隔离”：一旦对真实仓库根跑 ``codist.closure check``，
它会往真实账本追加 ``prd.resigned`` 并改写真实夹具 PRD。本文件锁定新判据：

- 白名单里的 ``(模块, 子命令)`` 写命令无论带不带 ``--root`` 都隔离；
- 只读命令（``check`` / ``status`` / ``--check`` / ``unittest`` …）不得被隔离；
- 端到端只在 ``%TEMP%`` 整仓副本里跑 M6 收口，断言副本账本没有新增
  ``prd.resigned``（C-04 写的是隔离副本的账本），**不碰真实仓库根**。

本文件本身不在 M6 的证据命令清单里，所以副本里的 ``closure check`` 不会再跑到它。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from codist import closure
from codist.ledger_store import Ledger

from tests.support import ROOT

#: 端到端副本里要移除的本文件相对路径：防止将来证据里出现 ``unittest discover``
#: 时，副本内又递归跑一遍本用例。
E2E_MODULE = "tests/test_t12fix2_write_isolation.py"

#: 只读夹具根：用来证明“带 ``--root`` 也不会因此被隔离”。
FIXTURE_ROOT = "tests/fixtures/review/p2-debt/closed"


def _argv(module: str, *tail: str) -> list[str]:
    return [sys.executable, "-m", module, *tail]


def _with_root(tokens: list[str], root: str = FIXTURE_ROOT) -> list[str]:
    return [*tokens, "--root", root]


#: 白名单里的写命令（模块, 子命令, 其余参数）。这些命令带不带 ``--root`` 都隔离。
WRITE_COMMANDS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("codist.prd", "confirm",
     ("--resign", "tests/fixtures/audit/resign/PRD-0001.md")),
    ("codist.prd", "register", ("tests/fixtures/audit/resign/PRD-0001.md",)),
    ("codist.arch", "register", ("arch/ARCH-0001.md",)),
    ("codist.milestones", "confirm", ("docs/MILESTONES.draft.md",)),
    ("codist.sources", "init", ("--project", "codist")),
    ("codist.ledger", "recover", ()),
    ("codist.review", "run",
     ("--type", "drawing", "--artifact", "tests/fixtures/review-channel/drawing.md")),
    ("codist.review", "request",
     ("--type", "drawing", "--artifact", "tests/fixtures/review-channel/drawing.md")),
    ("codist.review", "tick", ()),
    ("codist.review", "argue", ("--fid", "F-1", "--reason", "反证")),
    ("codist.review", "waive",
     ("--type", "drawing", "--artifact-id", "DRW-0001", "--revision", "1",
      "--expires-at", "2026-12-31T00:00:00+08:00",
      "--authorization", "operator@2026-01-01:waive", "--reason", "豁免")),
    ("codist.flow", "dispatch", ("--once",)),
    ("codist.flow", "note", ("post", "--text", "worker note")),
    ("codist.review_placeholder", "wake", ("x", "--at", "2026-01-01T00:00:00+08:00")),
    ("codist", "init", ("demo",)),
    ("codist.__main__", "init", ("demo",)),
)

#: 统一入口（``-m codist <子命令>``）必须与模块入口同键，不能绕过白名单。
UNIFIED_WRITE_COMMANDS: tuple[tuple[str, ...], ...] = (
    ("prd", "confirm", "--resign", "tests/fixtures/audit/resign/PRD-0001.md"),
    ("prd", "register", "tests/fixtures/audit/resign/PRD-0001.md"),
    ("arch", "register", "arch/ARCH-0001.md"),
    ("milestones", "confirm", "docs/MILESTONES.draft.md"),
    ("sources", "init", "--project", "codist"),
    ("sources", "--root", ".", "init", "--project", "codist"),
    ("milestones", "--root", ".", "confirm", "docs/MILESTONES.draft.md"),
    ("review", "run", "--type", "drawing", "--artifact", "x"),
    ("review", "tick"),
    ("drawing", "registry", "rebuild"),
)

#: 只读命令（模块, 其余参数）。它们不能被隔离，否则换根会改变结论。
READ_ONLY_COMMANDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("codist.prd", ("check", "prd/PRD-0001.md", "--stage", "list")),
    ("codist.arch", ("check", "arch/ARCH-0001.md")),
    ("codist.drawing", ("check", "tests/fixtures/audit/cases-static/DRW-0001.md",
                        "--stage", "list")),
    ("codist.drawing", ("audit", "DRW-0001")),
    ("codist.drawing", ("registry", "rebuild", "--check")),
    ("codist.milestones", ("check", "docs/MILESTONES.draft.md")),
    ("codist.closure", ("check", "--milestone", "M6")),
    ("codist.impact", ("status",)),
    ("codist.plan", ("--check",)),
    ("codist.review_debt", ("check",)),
    ("codist.review", ("check", "--type", "drawing")),
    ("codist.review", ("status",)),
    ("codist.ledger", ("verify", "--schema")),
    ("codist.findings", ("--severity", "p2", "--open")),
    ("codist.doctor", ("--skills",)),
    ("unittest", ("discover", "-s", "tests", "-t", ".")),
)


class WriteCommandIsolationTest(unittest.TestCase):
    """§2.4 前半：每条写命令带 ``--root`` 与不带 ``--root`` 都判 True。"""

    def test_write_commands_are_isolated_with_and_without_root(self) -> None:
        for module, subcommand, tail in WRITE_COMMANDS:
            for labelled, tokens in (
                ("no-root", _argv(module, subcommand, *tail)),
                ("with-root", _with_root(_argv(module, subcommand, *tail))),
            ):
                with self.subTest(module=module, subcommand=subcommand, form=labelled):
                    self.assertTrue(
                        closure._needs_isolation(tokens, ROOT),
                        f"{module} {subcommand} ({labelled}) 会写账本/工作树，必须隔离",
                    )

    def test_each_write_command_entry_is_in_the_single_whitelist(self) -> None:
        for module, subcommand, _tail in WRITE_COMMANDS:
            with self.subTest(module=module, subcommand=subcommand):
                self.assertIn((module, subcommand), closure._WRITE_COMMANDS)

    def test_registry_and_arch_rebuild_are_writers_unless_read_only_form(self) -> None:
        for tokens in (
            _argv("codist.drawing", "registry", "rebuild"),
            _argv("codist", "drawing", "registry", "rebuild"),
        ):
            with self.subTest(tokens=tokens):
                self.assertTrue(closure._needs_isolation(tokens, ROOT))
        for tokens in (
            _argv("codist.arch", "rebuild"),
            _argv("codist", "arch", "rebuild"),
        ):
            with self.subTest(tokens=tokens):
                self.assertTrue(closure._needs_isolation(tokens, ROOT))
        for tokens in (
            _argv("codist.drawing", "registry", "rebuild", "--check"),
            _argv("codist", "drawing", "registry", "rebuild", "--check"),
        ):
            with self.subTest(tokens=tokens):
                self.assertFalse(closure._needs_isolation(tokens, ROOT))
        for tokens in (
            _argv("codist.arch", "rebuild", "--dry-run"),
            _argv("codist", "arch", "rebuild", "--dry-run"),
        ):
            with self.subTest(tokens=tokens):
                self.assertFalse(closure._needs_isolation(tokens, ROOT))


class UnifiedEntryIsolationTest(unittest.TestCase):
    """P1 回归：``-m codist <子命令>`` 会转发到模块入口，不能绕过白名单。"""

    def test_unified_write_commands_are_isolated(self) -> None:
        for tail in UNIFIED_WRITE_COMMANDS:
            for labelled, tokens in (
                ("no-root", _argv("codist", *tail)),
                ("with-root", _with_root(_argv("codist", *tail))),
            ):
                with self.subTest(tail=tail, form=labelled):
                    self.assertTrue(
                        closure._needs_isolation(tokens, ROOT),
                        f"codist {' '.join(tail)} ({labelled}) 会写账本/工作树",
                    )

    def test_unified_read_only_commands_stay_unisolated(self) -> None:
        for tail in (
            ("prd", "check", "prd/PRD-0001.md"),
            ("drawing", "check", "x", "--stage", "list"),
            ("milestones", "check"),
            ("sources", "--root", ".", "check"),
            ("review", "check", "--type", "drawing"),
            ("plan", "--check"),
        ):
            with self.subTest(tail=tail):
                self.assertFalse(
                    closure._needs_isolation(_argv("codist", *tail), ROOT))

    def test_options_before_subcommand_are_still_writers(self) -> None:
        # argparse 接受把 --root 放在位置参数之前（sources / milestones）。
        for tokens in (
            _argv("codist.sources", "--root", ".", "init", "--project", "codist"),
            _argv("codist.milestones", "--root", ".", "confirm",
                  "docs/MILESTONES.draft.md"),
            _argv("codist.milestones", "--json", "--root", ".", "confirm", "x"),
        ):
            with self.subTest(tokens=tokens):
                self.assertTrue(closure._needs_isolation(tokens, ROOT))
        for tokens in (
            _argv("codist.sources", "--root", ".", "check"),
            _argv("codist.milestones", "--root", ".", "check"),
            _argv("codist.milestones", "--json", "check"),
        ):
            with self.subTest(tokens=tokens):
                self.assertFalse(closure._needs_isolation(tokens, ROOT))

    def test_unified_entry_and_module_entry_share_the_same_key(self) -> None:
        from codist.__main__ import FORWARD

        for module, subcommand, tail in WRITE_COMMANDS:
            forwarded = module.split(".", 1)[-1]
            if forwarded not in FORWARD:
                continue
            with self.subTest(module=module, subcommand=subcommand):
                self.assertEqual(
                    closure._command_key(_argv(module, subcommand, *tail)),
                    closure._command_key(
                        _argv("codist", forwarded, subcommand, *tail)),
                )


class ConditionalWriteFormTest(unittest.TestCase):
    """写形态由开关决定的命令：只读预览不隔离，写形态隔离。"""

    def test_claims_init_preview_is_read_only(self) -> None:
        tail = ("init", "docs/MILESTONES.draft.md")
        for tokens in (_argv("codist.claims", *tail),
                       _with_root(_argv("codist.claims", *tail))):
            with self.subTest(tokens=tokens):
                self.assertFalse(closure._needs_isolation(tokens, ROOT))

    def test_claims_init_with_write_is_isolated(self) -> None:
        tail = ("init", "docs/MILESTONES.draft.md", "--write")
        for tokens in (_argv("codist.claims", *tail),
                       _with_root(_argv("codist.claims", *tail))):
            with self.subTest(tokens=tokens):
                self.assertTrue(closure._needs_isolation(tokens, ROOT))

    def test_argparse_abbreviations_are_honoured(self) -> None:
        # argparse 接受无歧义前缀：--w = --write、--che = --check、--sta = --stage。
        self.assertTrue(closure._needs_isolation(
            _argv("codist.claims", "init", "x", "--w"), ROOT))
        self.assertFalse(closure._needs_isolation(
            _argv("codist.claims", "init", "x"), ROOT))
        self.assertFalse(closure._needs_isolation(
            _argv("codist.plan", "--che"), ROOT))
        self.assertFalse(closure._needs_isolation(
            _argv("codist.plan", "--std"), ROOT))
        self.assertTrue(closure._needs_isolation(
            _argv("codist.plan", "--w"), ROOT))

    def test_bare_plan_writes_and_read_only_flags_do_not(self) -> None:
        for tokens in (
            _argv("codist.plan"),
            _argv("codist.plan", "--root", "."),
            _argv("codist", "plan", "--root", "."),
        ):
            with self.subTest(tokens=tokens):
                self.assertTrue(closure._needs_isolation(tokens, ROOT))
        for tokens in (
            _argv("codist.plan", "--check"),
            _argv("codist.plan", "--stdout"),
            _argv("codist", "plan", "--check"),
        ):
            with self.subTest(tokens=tokens):
                self.assertFalse(closure._needs_isolation(tokens, ROOT))


class ArgparseSpellingTest(unittest.TestCase):
    """``--root`` 的缩写/``=`` 形态与隔离执行的重映射必须一致。"""

    def test_root_argument_accepts_abbreviation(self) -> None:
        self.assertEqual(
            closure._root_argument(
                _argv("codist.closure", "check", "--ro", "tests/fixtures")),
            "tests/fixtures")
        self.assertEqual(
            closure._root_argument(
                _argv("codist.closure", "check", "--ro=tests/fixtures")),
            "tests/fixtures")

    def test_self_reference_accepts_abbreviated_root(self) -> None:
        self.assertTrue(closure._is_self_closure_run(
            _argv("codist.closure", "check", "--ro", str(ROOT)), ROOT))

    def test_abbreviated_root_equals_form_is_remapped(self) -> None:
        run_root = Path(tempfile.gettempdir()) / "codist-copy"
        fixture = ROOT / "tests/fixtures/close-cycle"
        mapped = closure._remap_isolated_argv(
            _argv("codist.drawing", "close", "x", "--ro=" + str(fixture)),
            ROOT, run_root)
        self.assertEqual(mapped[5], "--ro=" + str(run_root / "tests/fixtures/close-cycle"))

    def test_ledger_rotate_root_abbreviation_keeps_existing_rule(self) -> None:
        self.assertFalse(closure._needs_isolation(
            _argv("codist.ledger", "rotate", "--ro", "tests/fixtures/replay"), ROOT))
        self.assertTrue(closure._needs_isolation(
            _argv("codist.ledger", "rotate"), ROOT))


class DrawingCheckFullStageTest(unittest.TestCase):
    """``drawing check`` 缺省/full 会 ``_commit`` 写盘；执行入口必须隔离。"""

    def test_predicate_keeps_compat_but_execution_isolates_full(self) -> None:
        for full in (
            _argv("codist.drawing", "check", "x"),
            _argv("codist.drawing", "check", "x", "--stage", "full"),
            _argv("codist", "drawing", "check", "x"),
        ):
            with self.subTest(tokens=full):
                # 既有 tests/test_closure_isolation.py 锁定该接口为 False；兼容保留。
                self.assertFalse(closure._needs_isolation(full, ROOT))
                self.assertTrue(
                    closure._needs_isolation_for_execution(full, ROOT))
        listed = _argv("codist.drawing", "check", "x", "--stage", "list")
        self.assertFalse(closure._needs_isolation_for_execution(listed, ROOT))
        abbreviated = _argv("codist.drawing", "check", "x", "--stage", "list",
                            "--sta", "full")
        self.assertTrue(
            closure._needs_isolation_for_execution(abbreviated, ROOT),
            "--sta 是 --stage 的 argparse 前缀：最后阶段是 full，必须隔离")
        self.assertFalse(closure._needs_isolation_for_execution(
            _argv("codist.drawing", "check", "x", "--sta", "list"), ROOT))

    def test_full_stage_execution_writes_copy_not_real_root(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-drawcheck-") as directory:
            root = Path(directory)
            package = root / "src" / "codist"
            package.mkdir(parents=True)
            (package / "__init__.py").write_text("", encoding="utf-8")
            (package / "drawing.py").write_text(
                "from pathlib import Path\n"
                "Path('marker.txt').write_text('written', encoding='utf-8')\n",
                encoding="utf-8",
            )
            state: dict = {"temporary": None, "root": None}
            try:
                result = closure._run_command(
                    {"cmd": "{python} -m codist.drawing check x"}, root, state)
                self.assertEqual(result["actual_exit"], 0, result)
                self.assertTrue(result["isolated"])
                self.assertFalse((root / "marker.txt").exists(),
                                 "drawing check full 没隔离：真实根被写盘")
                self.assertTrue((state["root"] / "marker.txt").is_file())
            finally:
                if state["temporary"] is not None:
                    state["temporary"].cleanup()


class ClosureConfirmIsolationTest(unittest.TestCase):
    """closure confirm 是异根写入口；同根由自指判据更早跳过。"""

    def test_confirm_with_root_is_isolated(self) -> None:
        for root in (FIXTURE_ROOT, str(ROOT / FIXTURE_ROOT)):
            with self.subTest(root=root):
                self.assertTrue(closure._needs_isolation(
                    _argv("codist.closure", "confirm", "--milestone", "M6",
                          "--root", root), ROOT))

    def test_confirm_without_root_is_left_to_self_reference_skip(self) -> None:
        tokens = _argv("codist.closure", "confirm", "--milestone", "M6")
        # 缺 --root 时 cwd（本次收口的根）就是目标：_run_command 在隔离之前先判
        # 自指（self_skipped=True，actual_exit=None），所以这里不需要复制整仓。
        self.assertTrue(closure._is_self_closure_run(tokens, ROOT))
        self.assertFalse(closure._needs_isolation(tokens, ROOT))
        state: dict = {"temporary": None, "root": None}
        try:
            result = closure._run_command(
                {"cmd": "{python} -m codist.closure confirm --milestone M6"},
                ROOT, state)
        finally:
            if state["temporary"] is not None:
                state["temporary"].cleanup()
        self.assertTrue(result["self_skipped"])
        self.assertIsNone(result["actual_exit"])


class ReadOnlyCommandIsolationTest(unittest.TestCase):
    """§2.4 后半：只读命令带不带 ``--root`` 都不得隔离。"""

    def test_read_only_commands_are_not_isolated(self) -> None:
        for module, tail in READ_ONLY_COMMANDS:
            for labelled, tokens in (
                ("no-root", _argv(module, *tail)),
                ("with-root", _with_root(_argv(module, *tail))),
            ):
                with self.subTest(module=module, tail=tail, form=labelled):
                    self.assertFalse(
                        closure._needs_isolation(tokens, ROOT),
                        f"{module} {tail} ({labelled}) 只读，隔离会换根失真",
                    )

    def test_closure_check_on_fixture_root_stays_unisolated(self) -> None:
        self.assertFalse(closure._needs_isolation(
            _argv("codist.closure", "check", "--milestone", "M6",
                  "--root", FIXTURE_ROOT), ROOT))


class DrawingFixtureRuleRetainedTest(unittest.TestCase):
    """``drawing amend|close|reopen`` 保留任务书要求的原有夹具根判据。

    本任务书对 drawing 写命令写的是“原有夹具判定保留，但不再必要”；既有
    ``tests/test_closure_isolation.py`` 的负向用例锁定了 fixture 之外不隔离，
    所以这里只断言保留后的边界，不改既有用例、也不把只读的 ``check`` 圈进来。
    """

    def test_fixture_root_still_isolated(self) -> None:
        for subcommand in ("amend", "close", "reopen"):
            with self.subTest(subcommand=subcommand):
                self.assertTrue(closure._needs_isolation(
                    _argv("codist.drawing", subcommand, "x",
                          "--root", FIXTURE_ROOT), ROOT))

    def test_non_fixture_root_keeps_existing_behaviour(self) -> None:
        for tail in (
            ("close", "tests/fixtures/close-cycle/x.md"),
            ("amend", "x", "--root", "build/x"),
            ("reopen", "x", "--root", "tests/fixtures-x"),
        ):
            with self.subTest(tail=tail):
                self.assertFalse(
                    closure._needs_isolation(_argv("codist.drawing", *tail), ROOT))

    def test_drawing_check_is_read_only(self) -> None:
        self.assertFalse(closure._needs_isolation(
            _argv("codist.drawing", "check", "x", "--root", FIXTURE_ROOT), ROOT))


def _resigned_count(root: Path) -> int:
    return sum(1 for event in Ledger(root).events()
               if event.get("type") == "prd.resigned")


class MilestoneCheckOnCopyTest(unittest.TestCase):
    """端到端：M6 收口只在 ``%TEMP%`` 副本里跑，C-04 写的是隔离副本的账本。

    断言的不是“命令退 0”，而是**副本**账本跑前跑后 ``prd.resigned`` 条数不变：
    若 C-04 没被隔离，它会以副本根为 cwd 直接追加一条，条数必然 +1。

    现场（2026-11-16）：M6 收口之后 ``reviews/P2-DEBT.json`` 又补登了 5 条全局
    P2 债，``closure check --milestone M6`` 会先被全局债务门挡住并退 2；PRD rev33
    还给 AC-152 加了尚未实现的 c5（code 类型 @2）。因此本条按验收口径**保持红**，
    成因与「应另派」登记在 ``dispatch/GREEN-SUITE/report.md``；不修改本条断言。
    """

    def test_m6_check_adds_no_prd_resigned_to_copy_ledger(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-t12fix2-e2e-") as directory:
            copy = Path(directory) / "root"
            shutil.copytree(
                ROOT, copy,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".lock"),
            )
            (copy / E2E_MODULE).unlink(missing_ok=True)
            resign_fixture = copy / "tests/fixtures/audit/resign/PRD-0001.md"
            prd_before = resign_fixture.read_bytes()
            before = _resigned_count(copy)

            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = closure.main([
                    "check", "--milestone", "M6", "--root", str(copy), "--json",
                ])
            self.assertEqual(code, 0, output.getvalue()[-4000:])
            data = json.loads(output.getvalue())

            after = _resigned_count(copy)
            self.assertEqual(after, before,
                             "副本账本新增了 prd.resigned：C-04 没有在隔离副本里执行")
            self.assertEqual(resign_fixture.read_bytes(), prd_before,
                             "副本里的 resign 夹具 PRD 被改写：隔离没有重映射路径")
            self.assertEqual(data["gaps"], [], data["gaps"])
            self.assertEqual(data["counts"]["reqs"], 30)
            self.assertEqual(data["counts"]["acs"], 35)
            self.assertEqual(data["counts"]["task_evidence"], 71)
            self.assertEqual(data["counts"]["ac_evidence"], 35)

            entries = [entry for entry in data["evidence"]
                       if entry.get("id") == "C-04"
                       and "prd confirm --resign" in str(entry.get("cmd"))]
            self.assertEqual(len(entries), 1, entries)
            self.assertTrue(entries[0]["isolated"],
                            "C-04 没有走隔离：真实根上执行会写脏真实账本")
            self.assertEqual(entries[0]["actual_exit"], 0, entries[0])

            # 顺带锁住本轮一并堵上的两个写入口（review run / tick 都落账本）。
            isolated_ids = {entry.get("id") for entry in data["evidence"]
                            if entry.get("isolated")}
            self.assertTrue({"C-04", "C-07", "C-08"} <= isolated_ids, isolated_ids)


def _isolated_m6_evidence(root: Path) -> list[dict]:
    """M6 收口记录里声明 ``isolated: true`` 的写命令证据。

    C-04 在记录里有多条同名任务证据，只取 ``prd confirm --resign`` 那一条
    （它才是会写真账本的 C-04）；C-07/C-08 是 review run / tick。
    """
    data = json.loads(
        (root / "docs" / "closure" / "M6.json").read_text(encoding="utf-8"))
    isolated = [entry for entry in data["evidence"]
                if entry.get("isolated") and entry.get("cmd")]
    chosen = [entry for entry in isolated
              if "prd confirm --resign" in entry["cmd"]
              or entry.get("id") in ("C-07", "C-08")]
    ids = [entry.get("id") for entry in chosen]
    assert sorted(ids) == ["C-04", "C-07", "C-08"], ids
    return chosen


class MilestoneEvidenceIsolationTest(unittest.TestCase):
    """端到端：M6 的写命令证据只在 ``%TEMP%`` 副本里执行。

    M6 收口**整体**是否还能重跑绿，受收口之后新增的 AC/债务影响（PRD rev33
    给 AC-152 加了 c5「code 类型走同一 @2 契约」，而 code 评审归 M9）；那是
    产品缺口，将写进 ``report.md`` 的「应另派」，不拿它来判写隔离。本用例只判
    隔离：C-04 的 ``prd confirm --resign`` 与 C-07/C-08 的 review run/tick 在
    副本里跑，**不**改副本账本、**不**改副本夹具。
    """

    def test_m6_write_evidence_is_isolated_on_copy(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-t12fix2-e2e-") as directory:
            copy = Path(directory) / "root"
            shutil.copytree(
                ROOT, copy,
                ignore=shutil.ignore_patterns(".git", "__pycache__", ".lock"),
            )
            (copy / E2E_MODULE).unlink(missing_ok=True)
            evidence = _isolated_m6_evidence(copy)
            resign_fixture = copy / "tests/fixtures/audit/resign/PRD-0001.md"
            prd_before = resign_fixture.read_bytes()
            before = _resigned_count(copy)

            state: dict[str, object] = {}
            try:
                results = {
                    entry["id"]: closure._run_command(
                        {"cmd": entry["cmd"]}, copy, state)
                    for entry in evidence
                }
            finally:
                temporary = state.get("temporary")
                if temporary is not None:
                    temporary.cleanup()

            after = _resigned_count(copy)
            self.assertEqual(after, before,
                             "副本账本新增了 prd.resigned：C-04 没有在隔离副本里执行")
            self.assertEqual(resign_fixture.read_bytes(), prd_before,
                             "副本里的 resign 夹具 PRD 被改写：隔离没有重映射路径")
            for evidence_id, result in results.items():
                with self.subTest(evidence=evidence_id):
                    self.assertTrue(result["isolated"],
                                    f"{evidence_id} 没有走隔离：真实根上执行会写脏真实账本")
                    self.assertEqual(result["actual_exit"], 0, result)
            self.assertEqual(sorted(results), ["C-04", "C-07", "C-08"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
