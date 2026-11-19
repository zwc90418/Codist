"""M5C / DRW-0018：新静态规则的 case 夹具。

T01：技术选型的判据只认显式声明（REQ-124 / AC-149）。
T02：本图创建的测试文件免方法级 AST（REQ-125 / AC-150）。
T03：``@7`` 升为首次注册的唯一版本（REQ-126 / AC-151）。

四个 case 逐条对应 AC 的 c1…c4：判据入口分别是
``drawing_checks.check_tech_subset`` 与 ``drawing_checks.check_created_coverage``；
声明的形状（字符串数组、``@7`` 字段）另由 ``drawing_schema.check_structure`` 兜住
（D-08 / W-04）。``SchemaPromotion`` 的 c1…c5 对应 AC-151，判据入口是
``declarations.register_check`` 与 ``drawing_checks.check_steps``。只断言码、路径与
关键语义词，不断言整句中文文案。
"""

from __future__ import annotations

import copy
import errno
import os
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist.code_registry import KNOWN_REJECT_CODES
from codist import drawing
from codist.declarations import drawing_hash, register_check
from codist.drawing_checks import (
    check_ac_case_coverage,
    check_created_coverage,
    check_steps,
    check_tech_subset,
    check_wiring_negative_codes,
    run_checks,
)
from codist.drawing_schema import check_structure
from codist.ledger_store import Ledger

from tests import arch_support
from tests.drawing_support import drawing_markdown, minimal_drawing, upgrade_to_v7
from tests.support import sample_block


def _paths(findings: list[dict[str, str]], code: str = "E_TECH_SUBSET") -> list[str]:
    return [item["path"] for item in findings if item["code"] == code]


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _check(
    block: dict,
    *,
    version: int = 7,
    arch: dict | None = None,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_tech_subset(block, findings, version=version, arch_block=arch)
    return findings


def _block(
    *,
    tech: list[str] | None = None,
    task_tech: list[str] | None = None,
    do: str = "按图纸实现",
    schema: str = "codist/drawing@7",
) -> dict:
    task: dict = {
        "task_id": "T01",
        "steps": [{"n": 1, "do": do, "intent": "green", "expect": "测试退出 0"}],
    }
    if task_tech is not None:
        task["tech"] = list(task_tech)
    block: dict = {"schema": schema, "tasks": [task]}
    if tech is not None:
        block["tech"] = list(tech)
    return block


def _arch(
    *,
    decisions: list[dict] | None = None,
    rows: list[dict] | None = None,
) -> dict:
    """最小 ARCH 已选面：一条 language_runtime 决定 + 可选的 build_buy 行。"""
    return {
        "technology": [
            {
                "point": "language_runtime",
                "decision": "Python 3.12",
                "reason": "本仓只用标准库",
            }
        ]
        + list(decisions or []),
        "build_buy": list(rows or []),
    }


def _schema_block() -> dict:
    """能过结构门的 ``@7`` 图纸，只用来验 tech 字段的形状。"""
    return {
        "schema": "codist/drawing@7",
        "drawing_id": "DRW-0001",
        "revision": 1,
        "title": "tech 形状夹具",
        "milestone": "M5C",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
        "scope": {"req_refs": ["REQ-124"], "ac_refs": ["AC-149"]},
        "entry": "T01",
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": "a" * 64},
            "layers": [],
            "modules": [],
            "forbidden_edges": [],
            "ceilings": {},
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": [
            {
                "task_id": "T01",
                "title": "任务",
                "kind": "build",
                "depends_on": [],
                "order_reason": "无",
                "prerequisite": [],
                "steps": [{"n": 1, "do": "实现", "intent": "green", "expect": "退出 0"}],
                "done_when": {"evidence": []},
                "deliverables": [],
                "expected": [],
                "must_not": [],
                "traces": {},
                "touches": [],
                "declarations": {},
            }
        ],
        "forbidden": [],
    }


class TechSubset(unittest.TestCase):
    def test_c1(self) -> None:
        """c1：散文里有 current/index 等普通词、tech 为空 → 放行，0 finding。"""
        prose = "把 current 下标挪到 index 的下一个 seq，payload 带 confirmed_at，e2e 再看"
        block = _block(tech=[], task_tech=[], do=prose)
        self.assertEqual(_check(block, arch=None), [])

        # “tech 为空”也包括两处都没声明：未声明不判，且不因读不到 ARCH 而拒。
        self.assertEqual(_check(_block(do=prose), arch=None), [])

        # 已注册的 @6 图不回溯：即使写了未登记库，@6 的判据也不运行。
        legacy = _block(tech=["requests"], schema="codist/drawing@6")
        self.assertEqual(_check(legacy, version=6, arch=None), [])

    def test_c2(self) -> None:
        """c2：声明未登记的第三方库 → E_TECH_SUBSET，path 指向声明处。"""
        block = _block(task_tech=["requests"], do="这里只有散文，不该被抽词")
        findings = _check(block, arch=_arch())
        self.assertEqual(_codes(findings), ["E_TECH_SUBSET"])
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])

        # 图纸层声明同样点名声明处（不是 do，也不是 run.cmd）。
        top_level = _block(tech=["orjson"], do="这里只有散文")
        self.assertEqual(_paths(_check(top_level, arch=_arch())), ["/tech/0"])

        # options 里的未选项且该行没有 chosen：仍是“未登记为已选”。
        rows = [{"need": "JSON 解析", "options": ["json", "orjson"], "chosen": None}]
        option_only = _block(task_tech=["orjson"])
        findings = _check(option_only, arch=_arch(rows=rows))
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])

        # ARCH 的说明性散文/否定项不产生“已登记”：决定里提到但被排除的词仍算未登记。
        decisions = [
            {
                "point": "http_client",
                "decision": "Python 3.12（不引入 requests）",
                "reason": "只用标准库",
            }
        ]
        findings = _check(_block(task_tech=["requests"]), arch=_arch(decisions=decisions))
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])

        # 说明性尾巴同理：决定正文里的普通拉丁词不是已选名字。
        decisions = [
            {
                "point": "storage",
                "decision": "sidecar 快照；rebuild 只重建投影",
                "reason": "快照可重放",
            }
        ]
        findings = _check(_block(task_tech=["rebuild"]), arch=_arch(decisions=decisions))
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])

        # D-08 / W-04：tech 必须是字符串数组；形状不对在结构层拒。
        malformed = _schema_block()
        malformed["tasks"][0]["tech"] = "requests"
        findings = []
        check_structure(malformed, "list", findings)
        self.assertIn("/tasks/0/tech", _paths(findings, "E_TYPE_MISMATCH"))

        malformed = _schema_block()
        malformed["tasks"][0]["tech"] = ["requests", 3]
        findings = []
        check_structure(malformed, "list", findings)
        self.assertIn("/tasks/0/tech/1", _paths(findings, "E_TYPE_MISMATCH"))

        # tech 是 @7 字段：@6 图出现即 E_FIELD_UNKNOWN，不静默接受。
        at6 = _schema_block()
        at6["schema"] = "codist/drawing@6"
        at6["tech"] = ["requests"]
        findings = []
        check_structure(at6, "list", findings)
        self.assertIn("/tech", _paths(findings, "E_FIELD_UNKNOWN"))

    def test_c3(self) -> None:
        """c3：声明了 ARCH technology[].decision 里的库 → 放行。"""
        # decision 以名字开头（Python 3.12）：取开头的名字，大小写不敏感。
        block = _block(tech=["Python"])
        self.assertEqual(_check(block, arch=_arch()), [])

        # 决定里用 + / , 、 显式列出多个名字时，每个名字都算已选。
        decisions = [
            {
                "point": "runtime",
                "decision": "argparse + json + pathlib + unittest（全部标准库）",
                "reason": "只用标准库",
            }
        ]
        # 逐项断言四个名字：只验 json 会在“解析在第二项后提前停止”时仍然通过。
        for name in ("argparse", "json", "pathlib", "unittest"):
            with self.subTest(name=name):
                self.assertEqual(
                    _check(_block(task_tech=[name]), arch=_arch(decisions=decisions)),
                    [],
                )

        # 词法合同：`+` 默认是分隔符（有无空格都一样成立），只有 `++` 结尾属于名字。
        for decision in ("argparse+json", "argparse+ json", "argparse +json"):
            with self.subTest(decision=decision):
                decisions = [
                    {"point": "runtime", "decision": decision, "reason": "只用标准库"}
                ]
                self.assertEqual(
                    _check(_block(task_tech=["json"]), arch=_arch(decisions=decisions)),
                    [],
                )
        cpp = [{"point": "tools", "decision": "C++ + Python（工具链）", "reason": "示例"}]
        self.assertEqual(
            _check(_block(task_tech=["C++"]), arch=_arch(decisions=cpp)), []
        )

        # build_buy[].chosen（对象形式 chosen.id）里的库同样放行。
        rows = [
            {
                "need": "跨平台文件锁",
                "options": ["portalocker", "flock"],
                "chosen": {"id": "portalocker", "why": "跨平台"},
            }
        ]
        block = _block(task_tech=["portalocker"])
        self.assertEqual(_check(block, arch=_arch(rows=rows)), [])

        # 字符串数组形状正确：图纸层与任务层同时声明，结构层放行。
        shape = _schema_block()
        shape["tech"] = ["Python"]
        shape["tasks"][0]["tech"] = ["portalocker"]
        findings = []
        check_structure(shape, "list", findings)
        self.assertEqual(
            [
                item
                for item in findings
                if item["path"].startswith(("/tech", "/tasks/0/tech"))
            ],
            [],
        )

    def test_c4(self) -> None:
        """c4：同一能力双实现 → 拒；该能力已在 ARCH 登记为已选 → 放行。"""
        # 该行已有 chosen（决定记录），图纸又声明了未选项 → 两种实现。
        rows = [
            {
                "need": "跨平台文件锁",
                "options": ["portalocker", "flock"],
                "chosen": "portalocker",
                "rejected_reason": "flock 不跨平台",
            }
        ]
        findings = _check(_block(task_tech=["flock"]), arch=_arch(rows=rows))
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])
        self.assertIn("两种实现", findings[0]["message"])

        # 已登记为已选（chosen 就是决定记录）→ 放行，不再报双实现。
        self.assertEqual(
            _check(_block(task_tech=["portalocker"]), arch=_arch(rows=rows)), []
        )
        self.assertEqual(_check(_block(tech=["Python"]), arch=_arch(rows=rows)), [])

        # 已登记的值与同一行的未选项共享散文 token 时仍按“已登记”放行：
        # chosen="pytest 7"、options 里还有 "pytest 8"，声明 "pytest" 不能误报双实现。
        version_rows = [
            {
                "need": "测试框架",
                "options": ["pytest 7", "pytest 8"],
                "chosen": "pytest 7",
                "rejected_reason": "pytest 8 未采用",
            }
        ]
        self.assertEqual(
            _check(_block(task_tech=["pytest"]), arch=_arch(rows=version_rows)), []
        )

        # 该能力在 technology[].decision 里明确登记了两种实现 → 已登记，放行。
        # `+` 有无空格都按分隔符处理（词法合同：只有 `++` 结尾属于名字）。
        for decision in (
            "portalocker + flock（不同平台各用一种，决定记录）",
            "portalocker+flock（不同平台各用一种，决定记录）",
        ):
            with self.subTest(decision=decision):
                decisions = [
                    {
                        "point": "file_lock",
                        "decision": decision,
                        "reason": "决定记录",
                    }
                ]
                self.assertEqual(
                    _check(
                        _block(task_tech=["flock"]),
                        arch=_arch(decisions=decisions, rows=rows),
                    ),
                    [],
                )

        # 否定性决定不产生已登记：说明性散文里的“不采用 flock”不能把 flock 洗白。
        for decision in (
            "采用 portalocker，不采用 flock",
            "portalocker，不采用 flock",
        ):
            with self.subTest(decision=decision):
                negative = [
                    {
                        "point": "file_lock",
                        "decision": decision,
                        "reason": "只选 portalocker",
                    }
                ]
                findings = _check(
                    _block(task_tech=["flock"]),
                    arch=_arch(decisions=negative, rows=rows),
                )
                self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])
                self.assertIn("两种实现", findings[0]["message"])

    def test_entry_wiring(self) -> None:
        """补充证据（W-01）：``drawing.validate_machine`` 真的跑到这条判据。"""
        block = minimal_drawing(sample_block(), schema="codist/drawing@7")
        arch_support.pin(block)
        block["schema"] = "codist/drawing@7"
        block["tasks"][0]["tech"] = ["requests"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            arch_support.install(root)
            findings = drawing.validate_machine(
                block,
                stage="list",
                prd_block=sample_block(),
                ledger_events=Ledger(root).verified_events(),
                root=root,
                today=date(2026, 11, 19),
            )
        self.assertEqual(_paths(findings), ["/tasks/0/tech/0"])


# --------------------------------------------------------------------------- #
# AC-150：本图创建的测试文件免方法级 AST（REQ-125，修正 REQ-120）
# --------------------------------------------------------------------------- #


def _created(path: str) -> list[dict]:
    return [{"path": path, "reason": "测试夹具"}]


def _coverage_task(
    task_id: str,
    cmd: str,
    *,
    created: list[dict] | None = None,
    authority: list[str] | None = None,
) -> dict:
    return {
        "task_id": task_id,
        "steps": [
            {
                "n": 1,
                "do": f"{task_id} 的步骤",
                "run": {"id": f"C-{task_id[1:]}", "cmd": cmd, "expect_exit": 0},
            }
        ],
        "declarations": {
            "created": created or [],
            "authority_of": authority or [],
        },
    }


def _coverage_block(*tasks: dict, modules: list[dict] | None = None) -> dict:
    return {
        "schema": "codist/drawing@7",
        "architecture": {
            "modules": modules or [{"id": "demo", "path_prefix": "src/codist/demo.py"}],
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": list(tasks),
    }


class CreatedCoverage(unittest.TestCase):
    """REQ-125：方法级 AST 只对**已存在的测试文件**生效。

    文件级判据保持两向都查：无 ``created`` 覆盖且文件不存在 → 拒；由更晚的任务
    创建 → 拒。由 ``created`` 覆盖、尚未创建的文件只判路径与创建顺序。
    """

    def _check(self, block: dict, root: Path) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        check_created_coverage(block, findings, version=7, root=root)
        return findings

    def test_c1(self) -> None:
        """c1：引用的测试方法在其文件里已存在 → 放行。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "test_demo.py").write_text(
                "import unittest\n\n"
                "class DemoCase(unittest.TestCase):\n"
                "    def test_present(self):\n"
                "        pass\n",
                encoding="utf-8",
            )
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_demo.DemoCase.test_present",
                    created=_created("tests/test_demo.py"),
                )
            )
            self.assertEqual(self._check(block, root), [])

            # 反面证据：文件已存在时方法级 AST 仍在跑，文件存在不能代替方法存在。
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_demo.DemoCase.test_missing",
                    created=_created("tests/test_demo.py"),
                )
            )
            findings = self._check(block, root)
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"), ["/tasks/0/steps/0/run/cmd"]
            )
            self.assertIn("test_missing", findings[0]["message"])

    def test_existing_non_file_target_rejected(self) -> None:
        """边界：路径存在但不是文件，不属于 REQ-125 的“尚未创建”，仍拒。

        反例：本图 module 声明一个真实存在的目录（如 ``tests/fixtures``）后，步骤引用
        ``tests/fixtures::DemoCase.test_missing``；若把“不是文件”也当成未创建，方法级
        拒绝会被跳过，既有目录就能吞掉方法引用（r1 评审 P2）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests" / "fixtures").mkdir(parents=True)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests/fixtures::DemoCase.test_missing",
                ),
                modules=[{"id": "fixtures", "path_prefix": "tests/fixtures"}],
            )
            findings = self._check(block, root)
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"), ["/tasks/0/steps/0/run/cmd"]
            )
            self.assertIn("不是文件", findings[0]["message"])

    def test_broken_link_target_rejected(self) -> None:
        """边界：断链符号链接/junction 不算“尚未创建”，仍拒（r2 评审 P2）。

        ``Path.exists()`` 会跟随链接并返回假，必须用不跟随链接的 ``os.lstat`` 判
        “路径自身存在”。Windows 用目录 junction（不需要符号链接权限），POSIX 用
        悬空 symlink，复现同一种“存在但不是文件”的路径。
        """
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            link = root / "tests" / "test_future.py"
            target = root / "tests" / "missing"
            if os.name == "nt":
                done = subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            else:
                link.symlink_to(target, target_is_directory=True)
            self.assertFalse(link.exists())
            self.assertTrue(os.path.lexists(link))
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_future.FutureCase.test_new",
                    created=_created("tests/test_future.py"),
                )
            )
            findings = self._check(block, root)
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"), ["/tasks/0/steps/0/run/cmd"]
            )
            self.assertIn("不是文件", findings[0]["message"])

    def test_unconfirmed_existence_rejected(self) -> None:
        """边界：存在性探测失败不按“尚未创建”豁免（r3 评审 P2）。

        ``os.lstat`` 的 ``PermissionError`` / ``ELOOP`` 不是“文件不存在”；
        若把它们当成未创建，``created`` 覆盖就会吞掉方法级拒绝。
        """
        block = _coverage_block(
            _coverage_task(
                "T01",
                "{python} -m unittest tests.test_future.FutureCase.test_new",
                created=_created("tests/test_future.py"),
            )
        )
        for error in (
            PermissionError(errno.EACCES, "denied"),
            OSError(errno.ELOOP, "loop"),
        ):
            with (
                self.subTest(error=type(error).__name__),
                tempfile.TemporaryDirectory() as tmp,
                mock.patch("codist.drawing_checks.os.lstat", side_effect=error),
            ):
                findings = self._check(block, Path(tmp))
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"),
                ["/tasks/0/steps/0/run/cmd"],
            )
            self.assertIn("存在性无法确认", findings[0]["message"])

    def test_c2(self) -> None:
        """c2：文件由本图 created 覆盖但尚未创建 → 放行（只判路径与创建顺序）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m codist.demo run",
                    created=_created("tests/test_future.py"),
                ),
                _coverage_task(
                    "T02",
                    "{python} -m unittest tests.test_future.FutureCase.test_new",
                ),
            )
            # 事实前提：文件确实尚未创建；被引用的方法也尚不存在。
            self.assertFalse((root / "tests" / "test_future.py").exists())
            self.assertEqual(self._check(block, root), [])

    def test_c3(self) -> None:
        """c3：引用方法、文件既不存在也无 created 覆盖 → 拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_none.NoneCase.test_x",
                )
            )
            findings = self._check(block, root)
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"), ["/tasks/0/steps/0/run/cmd"]
            )
            self.assertIn("tests/test_none.py", findings[0]["message"])
            # 方法级不补第二条：文件不存在时按 REQ-125 不再要求 AST。
            self.assertEqual(len(findings), 1)

    def test_c4(self) -> None:
        """c4：引用方法、由更晚的任务创建 → 拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = _coverage_block(
                _coverage_task(
                    "T01",
                    "{python} -m unittest tests.test_late.LateCase.test_x",
                ),
                _coverage_task(
                    "T02",
                    "{python} -m codist.demo run",
                    created=_created("tests/test_late.py"),
                ),
            )
            findings = self._check(block, root)
            self.assertEqual(
                _paths(findings, "E_CREATED_COVERAGE"), ["/tasks/0/steps/0/run/cmd"]
            )
            self.assertIn("更晚", findings[0]["message"])
            self.assertEqual(len(findings), 1)


# --------------------------------------------------------------------------- #
# AC-151：``@7`` 升为首次注册的唯一版本（REQ-126）
# --------------------------------------------------------------------------- #


def _validated(block: dict) -> dict:
    """一条与 ``block`` 内容匹配的 ``drawing.validated`` 事件（注册事实）。"""
    return {
        "type": "drawing.validated",
        "payload": {
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": drawing_hash(block),
        },
    }


def _registry_entry(block: dict) -> dict:
    return {
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": drawing_hash(block),
    }


def _promotion_block(schema: str) -> dict:
    """同一 ``(drawing_id, revision)`` 的 ``@6`` / ``@7`` 块；只差 schema 与内容哈希。"""
    return minimal_drawing(sample_block(), schema=schema)


class SchemaPromotion(unittest.TestCase):
    """REQ-126：未注册的 ``(drawing_id, revision)`` 首次注册必须 ``@7``。

    ``@6`` 及以下只读兼容：**已注册**的旧版本不因本条判红，但同一个
    ``(drawing_id, revision)`` 不能以 ``@6`` 重新注册。
    """

    def _register(self, block: dict, *, events=(), entries=()) -> list[dict[str, str]]:
        findings: list[dict[str, str]] = []
        register_check(
            block,
            events=list(events),
            entries=list(entries),
            missing=[],
            require_checks=False,
            findings=findings,
        )
        return findings

    def test_c1(self) -> None:
        """c1：新图 ``@6`` 首次注册 → 拒（``E_CHECK_MISSING /schema``）。"""
        findings = self._register(_promotion_block("codist/drawing@6"))
        self.assertEqual(
            [(item["code"], item["path"]) for item in findings],
            [("E_CHECK_MISSING", "/schema")],
        )
        self.assertIn("@7", findings[0]["message"])
        # ``@5`` 及以下同样拒，不只是 @6 这一档。
        for schema in ("codist/drawing@1", "codist/drawing@5"):
            with self.subTest(schema=schema):
                self.assertEqual(
                    [item["code"] for item in self._register(_promotion_block(schema))],
                    ["E_CHECK_MISSING"],
                )

    def test_c2(self) -> None:
        """c2：新图 ``@7`` 首次注册 → 放行（六项齐全时 0 finding）。"""
        block = _promotion_block("codist/drawing@7")
        self.assertEqual(self._register(block), [])
        # 反面证据：放行的不是“任何 schema”，同一份块换成 @6 仍拒（c1 的对照）。
        self.assertNotEqual(self._register(_promotion_block("codist/drawing@6")), [])

    def test_c3(self) -> None:
        """c3：已注册的 ``@6`` 图不因本条变红（无 E_CHECK_MISSING /schema）。"""
        block = _promotion_block("codist/drawing@6")
        self.assertEqual(
            self._register(block, events=[_validated(block)], entries=[_registry_entry(block)]),
            [],
        )
        # 真实全链：已注册 @6 版本走 ``drawing.check_file``（含 register_check 与六项
        # 真实检查器，不替换任何模块），且幂等重放不追加注册事件。
        from tests import change_support
        from tests.test_check_registry import add_event, add_registry
        from tests.test_m5b_checks import _at7_block_of, _clean_at7_root

        with _clean_at7_root() as (root, path):
            legacy = _at7_block_of(path)
            legacy["schema"] = "codist/drawing@6"
            for task in legacy["tasks"]:
                for step in task["steps"]:
                    step.pop("do", None)  # ``do`` 是 @7 才登记的新键，@6 图里不能有
            legacy["confirmation"]["drawing_hash"] = drawing_hash(legacy)
            add_event(root, legacy)
            add_registry(root, legacy)
            path.write_text(drawing_markdown(legacy), encoding="utf-8")
            change_support.write_dry_run(root, legacy)
            before = len(Ledger(root).verified_events())
            self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
            self.assertEqual(
                len(Ledger(root).verified_events()),
                before,
                "已注册 @6 重放不得追加注册事件",
            )

    def test_c4(self) -> None:
        """c4：``@7`` 图缺少 ``do`` / ``intent`` / ``expect`` → 拒（``E_STEP_INTENT``）。"""
        base = upgrade_to_v7(minimal_drawing(sample_block(), schema="codist/drawing@7"))
        arch_support.pin(base)  # @7 结构门要求 ARCH pin，否则 validate_machine 结构短路
        for field in ("do", "intent", "expect"):
            with self.subTest(field=field):
                candidate = copy.deepcopy(base)
                candidate["tasks"][0]["steps"][0].pop(field)
                findings: list[dict[str, str]] = []
                check_steps(candidate, findings, version=7)
                self.assertEqual(
                    [item["path"] for item in findings if item["code"] == "E_STEP_INTENT"],
                    [f"/tasks/0/steps/0/{field}"],
                )
        # 入口证据：``drawing.validate_machine`` 的 @7 链真的跑到这条判据。
        broken = copy.deepcopy(base)
        broken["tasks"][0]["steps"][0].pop("do")
        findings = drawing.validate_machine(broken, stage="list", prd_block=sample_block(), today=date(2026, 11, 19))
        self.assertIn(
            "/tasks/0/steps/0/do",
            [item["path"] for item in findings if item["code"] == "E_STEP_INTENT"],
        )

    def test_c5(self) -> None:
        """c5：已注册的 ``(drawing_id, revision)`` 以 ``@6`` 重新注册 → 拒。"""
        registered = _promotion_block("codist/drawing@7")
        candidate = _promotion_block("codist/drawing@6")
        self.assertEqual(
            (candidate["drawing_id"], candidate["revision"]),
            (registered["drawing_id"], registered["revision"]),
        )
        self.assertNotEqual(drawing_hash(candidate), drawing_hash(registered))
        findings = self._register(
            candidate,
            events=[_validated(registered)],
            entries=[_registry_entry(registered)],
        )
        self.assertEqual(
            [(item["code"], item["path"]) for item in findings],
            [("E_CHECK_MISSING", "/schema")],
        )
        # 精确重放已注册内容不是“重新注册”：同块重放仍放行（幂等）。
        self.assertEqual(
            self._register(
                registered,
                events=[_validated(registered)],
                entries=[_registry_entry(registered)],
            ),
            [],
        )


# --------------------------------------------------------------------------- #
# M6 判据增量：red 真测试 / wiring 负例绑码 / AC case 证据（只对 @7 生效）
# --------------------------------------------------------------------------- #


def _evidence_step(
    n: int,
    cmd: str,
    *,
    intent: str = "green",
    expect: str = "tests.test_demo 退出 0",
    expect_exit: int = 0,
) -> dict:
    return {
        "n": n,
        "do": f"第 {n} 步",
        "intent": intent,
        "expect": expect,
        "run": {"id": f"C-{n:02d}", "cmd": cmd, "expect_exit": expect_exit},
    }


def _steps_block(steps: list[dict], *, version: int = 7) -> dict:
    return {
        "schema": f"codist/drawing@{version}",
        "tasks": [
            {
                "task_id": "T01",
                "steps": steps,
                "done_when": {
                    "evidence": [step["run"]["id"] for step in steps],
                    "fail": ["退出 0 但没有断言"],
                },
            }
        ],
    }


def _step_code(
    steps: list[dict], *, version: int = 7, code: str = "E_STEP_RED_NOT_TEST"
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_steps(_steps_block(steps, version=version), findings, version=version)
    return [item for item in findings if item["code"] == code]


def _wiring_edge(
    index: int,
    to: str,
    cmd: str,
    *,
    error_code: str | None = "E_CMD_NOT_PORTABLE",
    negative_case: str = "坏参数返回 2",
) -> dict:
    negative: dict = {"cmd": cmd, "expect_exit": 2}
    if error_code is not None:
        negative["error_code"] = error_code
    return {
        "id": f"W-{index:02d}",
        "from": "entrypoint:EP-01",
        "to": to,
        "negative_case": negative_case,
        "e2e": {"cmd": cmd.split(" --bad")[0], "expect_exit": 0},
        "negative": negative,
    }


def _wiring_code(
    wiring: list[dict], *, version: int = 7, code: str
) -> list[dict[str, str]]:
    block = {
        "schema": f"codist/drawing@{version}",
        "architecture": {"wiring": wiring},
    }
    findings: list[dict[str, str]] = []
    check_wiring_negative_codes(block, findings, version=version, known_codes=KNOWN_REJECT_CODES)
    return [item for item in findings if item["code"] == code]


def _ac(ac_id: str, cases: tuple[str, ...] = ("c1", "c2"), *, kind: str = "cases") -> dict:
    verify: dict = {"kind": kind}
    if kind == "cases":
        verify["cases"] = [
            {
                "id": case_id,
                "cmd": f"{{python}} -m unittest tests.test_x.Case.test_{case_id}",
            }
            for case_id in cases
        ]
    return {"ac_id": ac_id, "verify": verify}


def _ac_task(
    expects: list[str], *, ac_refs: tuple[str, ...] = ("AC-149",), task_id: str = "T01"
) -> dict:
    return {
        "task_id": task_id,
        "steps": [
            _evidence_step(index + 1, "{python} -m unittest tests.test_x", expect=text)
            for index, text in enumerate(expects)
        ],
        "traces": {"ac_refs": list(ac_refs)},
    }


def _case_code(
    tasks: list[dict],
    acceptance: list[dict],
    *,
    version: int = 7,
    code: str,
) -> list[dict[str, str]]:
    block = {"schema": f"codist/drawing@{version}", "tasks": tasks}
    findings: list[dict[str, str]] = []
    check_ac_case_coverage(
        block, {"acceptance": acceptance}, findings, version=version
    )
    return [item for item in findings if item["code"] == code]


class StepEvidenceContract(unittest.TestCase):
    """M6 三条增量：只对 ``@7`` 生效；每条都有能证明“回退实现就红”的反例。"""

    # ---- 判据一：red 必须是真测试 -----------------------------------------
    def test_red_cli_negative_rejected(self) -> None:
        """反例：跑一次 CLI、只等 exit 2 的“red”不是红。"""
        findings = _step_code(
            [
                _evidence_step(
                    1,
                    "{python} -m codist.ledger append --dry-run --event bad.json",
                    intent="red",
                    expect="退出 2 且首行是 E_LEDGER_MISSING",
                    expect_exit=2,
                )
            ]
        )
        self.assertEqual(
            [item["path"] for item in findings], ["/tasks/0/steps/0/run"]
        )
        self.assertIn("测试命令", findings[0]["message"])

    def test_red_unittest_with_assertion_accepted(self) -> None:
        """正例：``-m unittest`` + ``AssertionError`` 的 red 放行；``tests/`` 探针也认。"""
        accepted = [
            _evidence_step(
                1,
                "{python} -m unittest tests.test_demo.DemoCase.test_c1",
                intent="red",
                expect="AssertionError: test_c1 尚未实现",
                expect_exit=1,
            ),
            _evidence_step(
                2,
                "{python} tests/red/t01/probe.py",
                intent="red",
                expect="self.assert 失败：assert 0 == 1",
                expect_exit=1,
            ),
        ]
        self.assertEqual(_step_code(accepted), [])

    def test_red_without_assertion_rejected(self) -> None:
        """反例：命令是 unittest、但 ``expect`` 只写退出码，也不算点名了断言。"""
        findings = _step_code(
            [
                _evidence_step(
                    1,
                    "{python} -m unittest tests.test_demo",
                    intent="red",
                    expect="退出 1",
                    expect_exit=1,
                )
            ]
        )
        self.assertEqual(
            [item["path"] for item in findings], ["/tasks/0/steps/0/run"]
        )
        self.assertIn("断言", findings[0]["message"])

    def test_red_rule_is_v7_only(self) -> None:
        """``@6`` 的同一块不判（``@7`` 的判据不能回扫已注册图）。"""
        legacy = [
            _evidence_step(
                1,
                "{python} -m codist.ledger append --dry-run --event bad.json",
                intent="red",
                expect="退出 2",
                expect_exit=2,
            )
        ]
        self.assertEqual(_step_code(legacy, version=6), [])
        # 不显式传 version 时也必须从 schema 推出 @6：门控不能只挂在调用方参数上。
        derived: list[dict[str, str]] = []
        check_steps(_steps_block(legacy, version=6), derived)
        self.assertNotIn(
            "E_STEP_RED_NOT_TEST", [item["code"] for item in derived]
        )

    # ---- 判据二：wiring 负例必须绑错误码 ---------------------------------
    def test_wiring_negative_requires_error_code(self) -> None:
        """反例：负例缺 ``error_code`` → ``E_WIRING_NO_NEGATIVE_CODE``。"""
        findings = _wiring_code(
            [_wiring_edge(1, "demo#a", "{python} -m codist.demo run --bad", error_code=None)],
            code="E_WIRING_NO_NEGATIVE_CODE",
        )
        self.assertEqual(
            [item["path"] for item in findings],
            ["/architecture/wiring/0/negative/error_code"],
        )

    def test_wiring_negative_unknown_code_rejected(self) -> None:
        """反例：``error_code`` 不在 ``DRAWING_CODES`` 闭集里 → 未知码。"""
        findings = _wiring_code(
            [
                _wiring_edge(
                    1,
                    "demo#a",
                    "{python} -m codist.demo run --bad",
                    error_code="E_MADE_UP",
                )
            ],
            code="E_WIRING_NEGATIVE_CODE_UNKNOWN",
        )
        self.assertEqual(
            [item["path"] for item in findings],
            ["/architecture/wiring/0/negative/error_code"],
        )
        self.assertIn("E_MADE_UP", findings[0]["message"])

    def test_wiring_negative_retired_ratchet_code_rejected(self) -> None:
        retired = "E_ARCH_RATCHET_OVERDUE"
        edge = _wiring_edge(1, "demo#a", "{python} -m codist.demo run --bad", error_code=retired)
        [finding] = _wiring_code([edge], version=7, code="E_WIRING_NEGATIVE_CODE_UNKNOWN")
        self.assertEqual(finding["path"], "/architecture/wiring/0/negative/error_code")
        self.assertIn(retired, finding["message"])

    def test_wiring_negative_reuse_warns_then_explanation_silences(self) -> None:
        """不同 ``to`` 复用同一条 ``negative.cmd`` → 一条 warning；说明后消失。"""
        command = "{python} -m codist.demo run --bad"
        wiring = [
            _wiring_edge(1, "demo#a", command),
            _wiring_edge(2, "demo#b", command),
        ]
        findings = _wiring_code(wiring, code="W_WIRING_NEGATIVE_REUSED")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["severity"], "warn")
        self.assertEqual(
            findings[0]["path"], "/architecture/wiring/0/negative/cmd"
        )

        wiring[0]["negative_case"] = "同一条命令：两条边在同一个 CLI 解析器前被拒"
        self.assertEqual(
            _wiring_code(wiring, code="W_WIRING_NEGATIVE_REUSED"), []
        )
        wiring[0]["negative_case"] = "shared-by-design：两条边共用同一解析器"
        self.assertEqual(
            _wiring_code(wiring, code="W_WIRING_NEGATIVE_REUSED"), []
        )

        # 不是“复用”：同 to，或换了能区分两条边的输入，都不告警。
        self.assertEqual(
            _wiring_code(
                [
                    _wiring_edge(1, "demo#a", command),
                    _wiring_edge(2, "demo#a", command),
                ],
                code="W_WIRING_NEGATIVE_REUSED",
            ),
            [],
        )
        self.assertEqual(
            _wiring_code(
                [
                    _wiring_edge(1, "demo#a", command),
                    _wiring_edge(
                        2, "demo#b", "{python} -m codist.demo other --bad"
                    ),
                ],
                code="W_WIRING_NEGATIVE_REUSED",
            ),
            [],
        )

    def test_wiring_negative_rule_is_v7_only(self) -> None:
        """``@6`` 同块不判：缺 ``error_code`` 也不报。"""
        edge = _wiring_edge(
            1, "demo#a", "{python} -m codist.demo run --bad", error_code=None
        )
        self.assertEqual(
            _wiring_code(
                [edge], version=6, code="E_WIRING_NO_NEGATIVE_CODE"
            ),
            [],
        )
        # 不显式传 version 时从 schema 推出版本，同样是 @6 → 不判。
        derived: list[dict[str, str]] = []
        check_wiring_negative_codes(
            {
                "schema": "codist/drawing@6",
                "architecture": {"wiring": [edge]},
            },
            derived,
            known_codes=KNOWN_REJECT_CODES,
        )
        self.assertEqual(derived, [])

    def test_wiring_negative_valid_code_accepted(self) -> None:
        """正例：闭集内的码不报缺码、也不报未知码。"""
        edge = _wiring_edge(1, "demo#a", "{python} -m codist.demo run --bad")
        for code in (
            "E_WIRING_NO_NEGATIVE_CODE",
            "E_WIRING_NEGATIVE_CODE_UNKNOWN",
            "W_WIRING_NEGATIVE_REUSED",
        ):
            with self.subTest(code=code):
                self.assertEqual(_wiring_code([edge], code=code), [])

    # ---- 判据三：每条 AC 的每个 case 都要有一步点名 ----------------------
    def test_ac_case_unproven_rejected(self) -> None:
        """反例：认领了 cases 型 AC，却没有任何一步点名它的 case。"""
        findings = _case_code(
            [_ac_task(["tests.test_x 退出 0"])],
            [_ac("AC-149", ("c1", "c2"))],
            code="E_AC_CASE_UNPROVEN",
        )
        self.assertEqual(
            [item["path"] for item in findings],
            ["/tasks/0/traces/ac_refs/0", "/tasks/0/traces/ac_refs/0"],
        )
        joined = "\n".join(item["message"] for item in findings)
        self.assertIn("c1", joined)
        self.assertIn("c2", joined)

    def test_ac_case_named_by_step_accepted(self) -> None:
        """正例：``/`` 与空格两种分隔、大小写不敏感都算点名。"""
        findings = _case_code(
            [_ac_task(["ac-149/C1 断言通过", "AC-149 c2 断言通过"])],
            [_ac("AC-149", ("c1", "c2"))],
            code="E_AC_CASE_UNPROVEN",
        )
        self.assertEqual(findings, [])

    def test_ac_case_mention_ascii_boundary_accepts_chinese_adjacent(self) -> None:
        """中文紧邻也认：``证明AC-149/c1`` / ``AC-149/c2通过`` 不能被 ``\\b`` 挡掉。"""
        findings = _case_code(
            [_ac_task(["证明AC-149/c1", "退出 0；AC-149/c2通过"])],
            [_ac("AC-149", ("c1", "c2"))],
            code="E_AC_CASE_UNPROVEN",
        )
        self.assertEqual(findings, [])
        # 反向也要认：紧邻中文的未知 case 不能漏报。
        unknown = _case_code(
            [_ac_task(["退出 0；AC-149/c9不存在"])],
            [_ac("AC-149", ("c1",))],
            code="E_STEP_CASE_UNKNOWN",
        )
        self.assertEqual(len(unknown), 1)

    def test_step_cannot_name_other_task_case(self) -> None:
        """反例：步骤点名别的任务认领的 case → ``E_STEP_CASE_UNKNOWN``。"""
        findings = _case_code(
            [
                _ac_task(["AC-150/c1 通过"], ac_refs=("AC-149",)),
                _ac_task(["AC-150/c1 通过"], ac_refs=("AC-150",), task_id="T02"),
            ],
            [_ac("AC-149", ("c1", "c2")), _ac("AC-150", ("c1",))],
            code="E_STEP_CASE_UNKNOWN",
        )
        self.assertEqual(
            [item["path"] for item in findings],
            ["/tasks/0/steps/0/expect"],
        )
        self.assertIn("AC-150", findings[0]["message"])

    def test_step_cannot_name_unknown_case(self) -> None:
        """反例：点名一条不存在的 case（或 AC）→ ``E_STEP_CASE_UNKNOWN``。"""
        findings = _case_code(
            [_ac_task(["AC-149/c9 通过", "AC-999/c1 通过"])],
            [_ac("AC-149", ("c1", "c2"))],
            code="E_STEP_CASE_UNKNOWN",
        )
        self.assertEqual(
            [item["path"] for item in findings],
            ["/tasks/0/steps/0/expect", "/tasks/0/steps/1/expect"],
        )
        self.assertIn("c9", findings[0]["message"])

    def test_manual_ac_is_skipped(self) -> None:
        """manual 形态（没有 cases）整条跳过：不判、不报；点名也不报。"""
        manual = _ac("AC-149", kind="manual")
        self.assertEqual(
            _case_code(
                [_ac_task(["AC-149/c1 通过"])],
                [manual],
                code="E_STEP_CASE_UNKNOWN",
            ),
            [],
        )
        self.assertEqual(
            _case_code(
                [_ac_task(["人工核对完成"])],
                [manual],
                code="E_AC_CASE_UNPROVEN",
            ),
            [],
        )

    def test_ac_case_rule_is_v7_only(self) -> None:
        """``@6`` 同块不判：缺 case 点名也不报。"""
        self.assertEqual(
            _case_code(
                [_ac_task(["tests.test_x 退出 0"])],
                [_ac("AC-149", ("c1", "c2"))],
                version=6,
                code="E_AC_CASE_UNPROVEN",
            ),
            [],
        )
        # 不显式传 version 时从 schema 推出 @6 → 同样不判。
        derived: list[dict[str, str]] = []
        check_ac_case_coverage(
            {
                "schema": "codist/drawing@6",
                "tasks": [_ac_task(["tests.test_x 退出 0"])],
            },
            {"acceptance": [_ac("AC-149", ("c1", "c2"))]},
            derived,
        )
        self.assertEqual(derived, [])

    def test_run_checks_reaches_wiring_and_case_checks(self) -> None:
        """接入口证据：删掉 ``run_checks`` 里的两个调用，这条测试会红。"""
        edge = {
            "id": "W-01",
            "from": "entrypoint:EP-01",
            "to": "demo#run",
            "negative_case": "坏参数返回 2",
            "e2e": {"cmd": "{python} -m codist.demo run", "expect_exit": 0},
            "negative": {"cmd": "{python} -m codist.demo run --bad", "expect_exit": 2},
        }
        block = {
            "schema": "codist/drawing@7",
            "architecture": {"wiring": [edge]},
            "tasks": [_ac_task(["tests.test_x 退出 0"])],
        }
        findings: list[dict[str, str]] = []
        run_checks(block, {"acceptance": [_ac("AC-149", ("c1",))]}, findings, today=date(2026, 11, 19), known_codes=KNOWN_REJECT_CODES)
        codes = {item["code"] for item in findings}
        self.assertIn("E_WIRING_NO_NEGATIVE_CODE", codes)
        self.assertIn("E_AC_CASE_UNPROVEN", codes)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
