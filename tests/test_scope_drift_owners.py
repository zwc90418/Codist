"""AC-78 / D-03 的越界判定收据：声明规则搬进 ``ownership`` 之后的五类正反例。

每个用例都读两张真图里的 DRW-0002 与仓库级 ``OWNERS.json``；不 mock 文件系统。
"""

from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import ownership
from codist.drawing_parse import parse_document
from codist.ownership import OwnerEntry
from codist.scope_drift import ChangedLine, FileDiff, judge

from tests.support import copy_unclosed_root

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures"
DRAWING = "drawings/DRW-0002.md"


def file_diff(path: str, line: int, text: str = "x = 2", *, kind: str = "+",
              new: bool = False, deleted: bool = False) -> FileDiff:
    changes = () if (new or deleted) and text == "" else (ChangedLine(line, kind, text),)
    return FileDiff(path, changes, is_new=new, is_deleted=deleted)


class ScopeDriftOwnersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.drawing, findings = parse_document((ROOT / DRAWING).read_text(encoding="utf-8"))
        assert not findings, findings
        cls.tasks = {task["task_id"]: task for task in cls.drawing["tasks"]}
        cls.owners = ownership.load_owners(ROOT)
        cls.repo = ownership.repo_index(ROOT)

    def check(self, diff: FileDiff, task: str = "T02", **kwargs) -> list[dict]:
        return judge([diff], self.drawing, self.tasks[task],
                     owners=self.owners, repo=self.repo, **kwargs)

    def test_module_path_is_owned_by_module_declaration(self) -> None:
        self.assertEqual(self.check(file_diff("src/codist/ownership.py", 1), "T11"), [])
        finding, = self.check(file_diff("src/codist/drawing.py", 1))
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")

    def test_module_test_follows_the_module_and_not_the_name(self) -> None:
        self.assertEqual(self.check(file_diff("tests/test_ownership.py", 1), "T11"), [])
        # OWNERS 里的入口级测试不按名字派生：改它需要 writes/modified 声明。
        finding, = self.check(file_diff("tests/test_owner_handover.py", 1))
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")
        finding, = self.check(file_diff("tests/test_declaration_model.py", 1))
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")

    def test_owners_entry_owner_may_write_others_may_not(self) -> None:
        self.assertEqual(self.check(file_diff("docs/DSH-BRIDGE.md", 1), "T06"), [])
        task = copy.deepcopy(self.tasks["T02"])
        task["declarations"]["writes"] = ["docs/DSH-BRIDGE.md"]
        findings = judge([file_diff("docs/DSH-BRIDGE.md", 1)], self.drawing, task,
                         owners=self.owners, repo=self.repo)
        self.assertEqual([item["code"] for item in findings], ["E_SCOPE_DECL_INVALID"])

    def test_owner_needs_a_writes_or_modified_declaration(self) -> None:
        task = copy.deepcopy(self.tasks["T01"])
        task["declarations"].pop("writes", None)
        finding, = judge([file_diff("docs/PROGRESS.md", 1)], self.drawing, task,
                         owners=self.owners, repo=self.repo)
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")
        self.assertIn("writes", finding["detail"])

    def test_non_owner_generated_is_allowed(self) -> None:
        task = copy.deepcopy(self.tasks["T02"])
        task["declarations"]["generated"] = ["docs/PROGRESS.md"]
        findings = judge([file_diff("docs/PROGRESS.md", 1)], self.drawing, task,
                         owners=self.owners, repo=self.repo)
        self.assertEqual(findings, [])

    def test_created_reads_the_baseline_path_table(self) -> None:
        created = file_diff("tests/fixtures/owners/head.txt", 1, "{}", new=True)
        self.assertEqual(self.check(created), [])
        blocked = self.check(created, baseline=frozenset({"tests/fixtures/owners/head.txt"}))
        self.assertEqual([item["code"] for item in blocked], ["E_SCOPE_DECL_INVALID"])

    def test_modified_pure_deletion_inside_and_outside_the_range(self) -> None:
        task = self.tasks["T06"]
        inside = FileDiff("AGENTS.md", (ChangedLine(10, "-", "机器路径"),))
        self.assertEqual(judge([inside], self.drawing, task, owners=self.owners, repo=self.repo), [])
        outside = FileDiff("AGENTS.md", (ChangedLine(11, "-", "机器路径"),))
        finding, = judge([outside], self.drawing, task, owners=self.owners, repo=self.repo)
        self.assertEqual((finding["code"], finding["line"]), ("E_SCOPE_DRIFT", 11))

    def test_forced_no_longer_has_any_effect(self) -> None:
        task = copy.deepcopy(self.tasks["T02"])
        task["declarations"]["forced"] = ["src/codist/ledger.py"]
        findings = judge([file_diff("src/codist/ledger.py", 1)], self.drawing, task,
                         owners=self.owners, repo=self.repo)
        self.assertEqual([item["code"] for item in findings], ["E_SCOPE_DRIFT"])

    def test_directory_prefix_covers_subtree(self) -> None:
        block = {
            "drawing_id": "DRW-0002",
            "forbidden": [".git/**", "prd/**", "drawings/**"],
            "architecture": {"modules": [
                {"id": "fixtures", "layer": "io", "path_prefix": "tests/fixtures/owners/",
                 "responsibility": "夹具", "change_reason": "夹具变化"}]},
            "tasks": [{"task_id": "T02", "declarations": {
                "authority_of": ["fixtures#owner"]}}],
        }
        task = block["tasks"][0]
        self.assertEqual(judge([file_diff("tests/fixtures/owners/head.txt", 1)], block, task), [])
        similar = file_diff("tests/fixtures/owners-extra/head.txt", 1)
        finding, = judge([similar], block, task, repo=ownership.RepoIndex(paths=frozenset(
            {"tests/fixtures/owners-extra/"})))
        self.assertEqual(finding["code"], "E_SCOPE_DRIFT")

    def test_unknown_owner_path_is_named(self) -> None:
        finding, = judge([file_diff("notes/scratch.txt", 3)], self.drawing,
                         self.tasks["T02"], owners=self.owners, repo=self.repo)
        self.assertEqual((finding["code"], finding["path"]), ("E_OWNER_UNKNOWN", "notes/scratch.txt"))
        findings = judge([file_diff("notes/scratch.txt", 3)], self.drawing,
                         self.tasks["T02"], owners=self.owners)
        self.assertEqual(findings[0]["code"], "E_SCOPE_DRIFT")

    def test_owners_table_conflict_is_reported(self) -> None:
        entries = (OwnerEntry("AGENTS.md", "DRW-0002/T06", "a"),
                   OwnerEntry("AGENTS.md", "DRW-0002/T02", "b"))
        findings = judge([], self.drawing, self.tasks["T02"], owners=entries)
        self.assertEqual([item["code"] for item in findings], ["E_OWNER_DUPLICATE"])

    def test_writes_cannot_claim_src_even_with_ownership(self) -> None:
        task = copy.deepcopy(self.tasks["T02"])
        task["declarations"]["writes"] = ["src/codist/ownership.py"]
        findings = judge([], self.drawing, task, owners=self.owners)
        self.assertEqual([item["code"] for item in findings], ["E_SCOPE_DECL_INVALID"])
        self.assertIn("src/", findings[0]["detail"])


class ScopeDriftCliTest(unittest.TestCase):
    def cli(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
                           PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run([sys.executable, "-m", "codist.scope_drift", *args],
                              cwd=ROOT, env=environment, capture_output=True,
                              timeout=30, check=False)

    def test_illegal_writes_fixture_reports_declaration_first_and_writes_nothing(self) -> None:
        before = {path: path.read_bytes() for path in FIX.rglob("*") if path.is_file()}
        result = self.cli(
            "check", "--diff", "tests/fixtures/scope-drift/owned.diff",
            "--drawing", "tests/fixtures/owners/illegal-writes.md", "--task", "T02",
            "--baseline", "tests/fixtures/owners/head.txt",
        )
        self.assertEqual(result.returncode, 2, result.stderr.decode("utf-8"))
        self.assertIn(b"E_SCOPE_DECL_INVALID", result.stdout.splitlines()[0])
        self.assertNotIn(b"forbidden", result.stdout.splitlines()[0])
        after = {path: path.read_bytes() for path in FIX.rglob("*") if path.is_file()}
        self.assertEqual(after, before)

    def test_owner_conflict_fixture_is_refused_by_registration(self) -> None:
        environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
                           PYTHONDONTWRITEBYTECODE="1")
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_unclosed_root(tmp)
            result = subprocess.run(
                [sys.executable, "-m", "codist.drawing", "check",
                 "tests/fixtures/owners/owner-conflict.md", "--root", str(root)],
                cwd=ROOT, env=environment, capture_output=True, timeout=30, check=False,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"E_OWNER_DUPLICATE", result.stdout.splitlines()[0])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
