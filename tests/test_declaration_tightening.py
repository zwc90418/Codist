"""rev23 补充收据：规则⑤ 收紧之后的三条否定断言。

- `writes` 认领 `src/`、`tests/test_<模块>.py` 或模块 path_prefix → E_SCOPE_DECL_INVALID；
- `created` 认领 HEAD 里已有的路径 → E_SCOPE_DECL_INVALID；
- `modified` 在机器块围栏之外出现新增行 → E_SCOPE_DRIFT。
"""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.scope_drift import judge, parse_diff

ROOT = Path(__file__).resolve().parents[1]
DRAWING = ROOT / "drawings/DRW-0001.md"


def one_line(path: str, before: str = "a", after: str = "b") -> str:
    return (f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
            f"@@ -1,1 +1,1 @@\n-{before}\n+{after}\n")


class DeclarationTighteningTest(unittest.TestCase):
    def setUp(self) -> None:
        self.drawing, findings = parse_document(DRAWING.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        # 这些用例专测声明语义，先撤掉 forbidden（禁区由另一组用例覆盖）。
        self.drawing = dict(self.drawing, forbidden=[])
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}
        done = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.head = frozenset(line.strip() for line in done.stdout.splitlines() if line.strip())

    def test_writes_cannot_claim_src(self) -> None:
        task = {"declarations": {"authority_of": [], "writes": ["src/codist/new_module.py"]}}
        findings = judge((), self.drawing, task, head_paths=self.head)
        self.assertTrue(findings)
        self.assertEqual(findings[0]["code"], "E_SCOPE_DECL_INVALID")
        self.assertIn("src/", findings[0]["detail"])

    def test_writes_cannot_claim_module_test_file(self) -> None:
        task = {"declarations": {"authority_of": [], "writes": ["tests/test_ledger_extra.py"]}}
        findings = judge((), self.drawing, task, head_paths=self.head)
        self.assertTrue(findings)
        self.assertEqual(findings[0]["code"], "E_SCOPE_DECL_INVALID")
        self.assertIn("规则③", findings[0]["detail"])

    def test_writes_cannot_claim_module_path_prefix(self) -> None:
        modules = [m["path_prefix"] for m in self.drawing["architecture"]["modules"]]
        task = {"declarations": {"authority_of": [], "writes": ["src/codist/plan_model.py"]}}
        findings = judge((), self.drawing, task, head_paths=self.head)
        self.assertTrue(findings)
        self.assertIn(findings[0]["path"], modules)
        self.assertEqual(findings[0]["code"], "E_SCOPE_DECL_INVALID")

    def test_created_only_valid_for_paths_absent_from_head(self) -> None:
        existing = "docs/PROGRESS.md"
        self.assertIn(existing, self.head)
        task = {"declarations": {"authority_of": [],
                                 "created": [{"path": existing, "reason": "x"}]}}
        findings = judge((), self.drawing, task, head_paths=self.head)
        self.assertEqual([f["code"] for f in findings], ["E_SCOPE_DECL_INVALID"])
        self.assertIn("HEAD", findings[0]["detail"])

    def test_modified_outside_machine_block_is_refused(self) -> None:
        task = {"declarations": {"authority_of": [],
                                 "modified": [{"path": "drawings/DRW-0001.md", "reason": "x"}]}}
        # 行 1 是 markdown 标题，围栏之外
        findings = judge(parse_diff(one_line("drawings/DRW-0001.md")), self.drawing, task,
                         head_paths=self.head)
        self.assertTrue(any("围栏" in f["detail"] for f in findings), findings)

    def test_inside_machine_block_is_allowed(self) -> None:
        text = DRAWING.read_text(encoding="utf-8").splitlines()
        fence = next(i for i, row in enumerate(text, 1) if row.strip() == "```codist-drawing")
        inside = fence + 3
        pattern = (f"diff --git a/drawings/DRW-0001.md b/drawings/DRW-0001.md\n"
                   f"--- a/drawings/DRW-0001.md\n+++ b/drawings/DRW-0001.md\n"
                   f"@@ -{inside},1 +{inside},1 @@\n-a\n+b\n")
        task = {"declarations": {"authority_of": [],
                                 "modified": [{"path": "drawings/DRW-0001.md", "reason": "x"}]}}
        findings = judge(parse_diff(pattern), self.drawing, task, head_paths=self.head)
        self.assertFalse(any(f["code"] == "E_SCOPE_DRIFT" for f in findings), findings)


if __name__ == "__main__":
    unittest.main()
