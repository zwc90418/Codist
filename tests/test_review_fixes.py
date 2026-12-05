"""T-R1 修正轮的六条必改，每条一个能证伪的反例（F1…F6）。

| F | 修的是什么 | 谁证明 |
|---|---|---|
| F1 | 账本已确认时 registry 缺失不得要求 rev1 | ``F1RegistryIndexTest`` |
| F2 | 旧图任务改已移交模块必须红 | ``F2GlobalOwnerTest`` |
| F3 | ``writes`` 的目录前缀不得吃掉 OWNERS 别人的具体文件 | ``F3WritesPrefixTest`` |
| F4 | ``decisions`` 数组里的非对象必须拒 | ``F4NonRecordTest`` |
| F5 | 跨版本改写 ``decision`` 段接进 full 注册链 | ``F5PreviousArtifactTest`` |
| F6 | ``--root`` 必须传进检查器链，不看进程 cwd | ``F6RootTest`` |

每个用例都先在修复前真红过（见 ``dispatch/DRW-0002/T-R1/receipt.md`` 的“修前”列）。
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import decision, drawing, ownership
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.scope_drift import ChangedLine, FileDiff, judge

from tests.drawing_support import minimal_drawing
from tests.support import ROOT

OLD_DRAWING = ROOT / "drawings" / "DRW-0001.md"
NEW_DRAWING = ROOT / "drawings" / "DRW-0002.md"


def read_block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def file_diff(path: str, line: int = 1, text: str = "x = 2") -> FileDiff:
    return FileDiff(path, (ChangedLine(line, "+", text),))


def sample_record(identity: str = "DEC-01", *, decision_text: str = "①先做 A",
                  gap: str = "缺口 A") -> dict:
    return {
        "id": identity,
        "gap": gap,
        "options": "①先做 A ②先做 B",
        "decision": decision_text,
        "owner": "supervisor",
        "revisit": "下一轮复核",
    }


def block_with(records: list, *, drawing_id: str = "DRW-0010", revision: int = 2) -> dict:
    block = minimal_drawing(schema="codist/drawing@2")
    block["drawing_id"] = drawing_id
    block["revision"] = revision
    block["tasks"][0]["declarations"] = {
        "authority_of": ["decision#check"],
        "decisions": copy.deepcopy(records),
        "decision_refs": [record["id"] for record in records if isinstance(record, dict)],
    }
    return block


class F1RegistryIndexTest(unittest.TestCase):
    """registry 只是索引：账本确认同一 (id, rev, hash) 时，缺 registry 不是版本错。"""

    def event(self, block: dict, hash_value: str | None = None) -> dict:
        return {
            "type": "drawing.validated",
            "payload": {
                "drawing_id": block["drawing_id"],
                "revision": block["revision"],
                "drawing_hash": hash_value or drawing_hash(block),
            },
        }

    def block(self) -> dict:
        block = minimal_drawing(schema="codist/drawing@2")
        block["drawing_id"] = "DRW-0002"
        block["revision"] = 14
        return block

    def test_empty_registry_with_ledger_event_has_no_monotonic_error(self) -> None:
        block = self.block()
        findings: list[dict[str, str]] = []
        confirmed = drawing._check_ledger_revision(block, [self.event(block)], findings)
        self.assertTrue(confirmed)
        self.assertEqual(findings, [])
        drawing.check_revision(block, [], findings, ledger_confirms=confirmed)
        self.assertEqual(findings, [], "账本已确认的版本不因 registry 为空被要求 rev1")

    def test_ledger_hash_mismatch_is_still_reported(self) -> None:
        block = self.block()
        findings: list[dict[str, str]] = []
        confirmed = drawing._check_ledger_revision(block, [self.event(block, "0" * 64)], findings)
        self.assertFalse(confirmed)
        drawing.check_revision(block, [], findings, ledger_confirms=confirmed)
        self.assertIn("E_REVISION_REWRITTEN", [item["code"] for item in findings])
        self.assertIn("E_REVISION_NOT_MONOTONIC", [item["code"] for item in findings])


class F2GlobalOwnerTest(unittest.TestCase):
    """判 diff / 判声明按全局属主：旧图任务改已移交模块必须红。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.old = read_block(OLD_DRAWING)
        cls.new = read_block(NEW_DRAWING)
        cls.blocks = [cls.old, cls.new]
        cls.old_tasks = {task["task_id"]: task for task in cls.old["tasks"]}
        cls.owners = ownership.load_owners(ROOT)
        cls.repo = ownership.repo_index(ROOT)

    def judge(self, path: str, task: str) -> list[dict]:
        return judge([file_diff(path)], self.old, self.old_tasks[task],
                     owners=self.owners, repo=self.repo, blocks=self.blocks)

    def test_old_task_cannot_change_a_handed_over_module(self) -> None:
        finding, = self.judge("src/codist/ledger.py", "T01")
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")
        self.assertIn("已移交，现属主是 DRW-0002/T09", finding["detail"])

    def test_old_task_changing_its_own_module_is_still_green(self) -> None:
        self.assertEqual(self.judge("src/codist/_ledger_recover.py", "T02"), [])

    def test_import_only_migration_line_is_still_allowed(self) -> None:
        """旧图对已移交模块的单行 import 迁移是 T10 C-09 的既有命令，不误伤。"""
        diff = FileDiff(
            "src/codist/drawing.py",
            (ChangedLine(41, "-", "from .ledger import Ledger, LedgerBusy"),
             ChangedLine(41, "+", "from .ledger_store import Ledger, LedgerBusy")),
        )
        self.assertEqual(
            judge([diff], self.old, self.old_tasks["T01"], owners=self.owners,
                  repo=self.repo, blocks=self.blocks),
            [],
        )

    def test_created_declaration_on_a_handed_over_path_is_rejected(self) -> None:
        task = copy.deepcopy(self.old_tasks["T01"])
        task["declarations"]["created"] = [
            {"path": "src/codist/ledger.py", "reason": "越权认领"}
        ]
        issues = ownership.declaration_issues(self.old, task, owners=self.owners,
                                              blocks=self.blocks)
        self.assertTrue(any(issue.code == "E_SCOPE_DECL_INVALID" for issue in issues), issues)
        detail = " ".join(issue.detail for issue in issues)
        self.assertIn("已移交，现属主是 DRW-0002/T09", detail)


class F3WritesPrefixTest(unittest.TestCase):
    """``writes`` 的目录前缀不得覆盖 OWNERS 表里别人拥有的具体路径。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.drawing = read_block(NEW_DRAWING)
        cls.tasks = {task["task_id"]: task for task in cls.drawing["tasks"]}
        cls.owners = ownership.load_owners(ROOT)

    def issues(self, task_id: str, writes: list[str]):
        task = copy.deepcopy(self.tasks[task_id])
        task["declarations"]["writes"] = writes
        return ownership.declaration_issues(self.drawing, task, owners=self.owners)

    def test_directory_prefix_cannot_eat_another_owners_file(self) -> None:
        issues = self.issues("T02", ["docs/"])
        self.assertTrue(any(issue.code == "E_SCOPE_DECL_INVALID" for issue in issues), issues)
        hit = [issue for issue in issues if issue.path == "docs/"]
        detail = " ".join(issue.detail for issue in hit)
        self.assertIn("docs/PROGRESS.md", detail)
        self.assertIn("DRW-0002/T01", detail)

    def test_owner_may_write_its_own_exact_file(self) -> None:
        self.assertEqual(self.issues("T01", ["docs/PROGRESS.md"]), [])


class F4NonRecordTest(unittest.TestCase):
    """``decisions`` 数组的每一项必须是对象；非对象不得静默通过。"""

    def test_every_non_object_item_is_reported(self) -> None:
        for value, label in ((1, "int"), ("not a record", "str"), (None, "null")):
            with self.subTest(kind=label):
                findings: list[dict[str, str]] = []
                decision.check(block_with([value]), findings)
                self.assertEqual([item["code"] for item in findings],
                                 ["E_DECISION_INCOMPLETE"], findings)
                self.assertTrue(findings[0]["path"].endswith("/decisions/0"))
                self.assertIn("对象", findings[0]["message"])

    def test_real_drawing_records_are_untouched(self) -> None:
        block = read_block(NEW_DRAWING)
        findings: list[dict[str, str]] = []
        decision.check(block, findings, ROOT)
        self.assertEqual(findings, [])
        self.assertEqual(len(decision.records_of(block)), 28)


class F5PreviousArtifactTest(unittest.TestCase):
    """跨版本不可变接进 full 注册链：改写 ``decision`` 段即 ``E_DECISION_REOPENED``。"""

    def make_root(self, temporary: str, *, previous: dict | None,
                  writing: str = "①先做 B") -> tuple[Path, dict]:
        root = Path(temporary) / "repo"
        (root / "drawings").mkdir(parents=True)
        if previous is not None:
            (root / "drawings" / "DRW-0010.rev1.json").write_text(
                json.dumps(previous, ensure_ascii=False), encoding="utf-8")
        (root / "drawings" / "REGISTRY.json").write_text(
            json.dumps({"schema": "codist/drawing-registry@1", "entries": [
                {"drawing_id": "DRW-0010", "revision": 1,
                 "drawing_hash": "a" * 64, "prd_hash": "b" * 64,
                 "at": "2026-10-24T00:00:00.000Z"}]}), encoding="utf-8")
        return root, block_with([sample_record(decision_text=writing)])

    def test_rewriting_the_decision_section_is_rejected(self) -> None:
        previous = {
            "drawing_id": "DRW-0010",
            "revision": 1,
            "tasks": [{"task_id": "T01", "declarations": {
                "decisions": [sample_record(decision_text="①先做 A")]}}],
        }
        with tempfile.TemporaryDirectory() as temporary:
            root, block = self.make_root(temporary, previous=previous)
            findings: list[dict[str, str]] = []
            decision.check(block, findings, root)
        self.assertEqual([item["code"] for item in findings], ["E_DECISION_REOPENED"], findings)
        self.assertTrue(findings[0]["path"].endswith("/decision"))
        self.assertIn("不可改写", findings[0]["message"])

    def test_missing_previous_artifact_is_not_a_false_positive(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root, block = self.make_root(temporary, previous=None)
            findings: list[dict[str, str]] = []
            decision.check(block, findings, root)
        self.assertEqual(findings, [])

    def test_registered_revision_is_not_retroactively_judged(self) -> None:
        """已登记版本不回判：DRW-0002 rev14 的 DEC-03 文字是注册时的历史事实。"""
        previous = {
            "drawing_id": "DRW-0010",
            "revision": 1,
            "tasks": [{"task_id": "T01", "declarations": {
                "decisions": [sample_record(decision_text="①先做 A")]}}],
        }
        with tempfile.TemporaryDirectory() as temporary:
            root, block = self.make_root(temporary, previous=previous)
            registry = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
            registry["entries"].append({
                "drawing_id": "DRW-0010", "revision": 2, "drawing_hash": drawing_hash(block),
                "prd_hash": block["prd"]["hash"], "at": "2026-10-24T01:00:00.000Z"})
            (root / "drawings" / "REGISTRY.json").write_text(
                json.dumps(registry), encoding="utf-8")
            findings: list[dict[str, str]] = []
            decision.check(block, findings, root)
        self.assertEqual(findings, [])


class F6RootTest(unittest.TestCase):
    """``--root`` 必须进检查器链：异 cwd 下也要 pass，不能读 cwd 的 "."。"""

    def test_ownership_registration_uses_the_given_root(self) -> None:
        block = read_block(NEW_DRAWING)
        findings: list[dict[str, str]] = []
        previous = os.getcwd()
        with tempfile.TemporaryDirectory() as temporary:
            os.chdir(temporary)
            try:
                ownership.check_registration(block, findings, ROOT)
            finally:
                os.chdir(previous)
        self.assertEqual(findings, [])

    def test_drawing_check_from_foreign_cwd_passes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            root.mkdir()
            for name in ("drawings", "ledger", "prd", "docs", "arch", "src", "tests"):
                shutil.copytree(ROOT / name, root / name,
                                ignore=shutil.ignore_patterns("__pycache__", "*.tmp"))
            environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"),
                               PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run(
                [sys.executable, "-m", "codist.drawing", "check",
                 str(root / "drawings" / "DRW-0002.md"), "--root", str(root)],
                cwd=temporary, env=environment, capture_output=True, text=True,
                encoding="utf-8", timeout=120, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("pass", result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
