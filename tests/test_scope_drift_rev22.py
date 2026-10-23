"""T05 rev22 的收据：空新文件认 new file mode、finding 带行摘要（≤60 字符）。

放在独立文件里，因为这两个行为是 rev22 新加的合同（D-05/D-06），
不改动 rev21 已有的 test_scope_drift 断言。
"""

from __future__ import annotations

import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.scope_drift import judge, parse_diff

ROOT = Path(__file__).resolve().parents[1]
DRAWING = ROOT / "drawings" / "DRW-0001.md"


def empty_new(path: str) -> str:
    """git 对空文件只发 new file mode，没有 ---/+++。"""
    return f"diff --git a/{path} b/{path}\nnew file mode 100644\nindex 0000000..e69de29\n"


class NewFileModeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.drawing, findings = parse_document(DRAWING.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}

    def test_empty_new_file_is_new(self) -> None:
        parsed, = parse_diff(empty_new(".gitkeep"))
        self.assertTrue(parsed.is_new)
        self.assertEqual(parsed.changes, ())

    def test_old_banner_form_still_counts_as_new(self) -> None:
        text = ("diff --git a/src/codist/x.py b/src/codist/x.py\n"
                "--- /dev/null\n+++ b/src/codist/x.py\n@@ -0,0 +1 @@\n+x = 1\n")
        parsed, = parse_diff(text)
        self.assertTrue(parsed.is_new)

    def test_empty_new_file_outside_prd_is_allowed(self) -> None:
        findings = judge(parse_diff(empty_new("tests/fixtures/no-ledger/.gitkeep")),
                         self.drawing, self.tasks["T01"])
        self.assertEqual(findings, [])

    def test_empty_new_file_under_prd_is_refused(self) -> None:
        findings = judge(parse_diff(empty_new("prd/NEW.md")), self.drawing, self.tasks["T01"])
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["code"], "E_SCOPE_DRIFT")
        self.assertEqual(findings[0]["path"], "prd/NEW.md")


class LineSummaryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.drawing, _ = parse_document(DRAWING.read_text(encoding="utf-8"))
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}

    def test_finding_carries_line_summary(self) -> None:
        text = ("diff --git a/src/codist/plan_model.py b/src/codist/plan_model.py\n"
                "--- a/src/codist/plan_model.py\n+++ b/src/codist/plan_model.py\n"
                "@@ -10,1 +10,1 @@\n-old = 1\n+new = 2\n")
        finding, = judge(parse_diff(text), self.drawing, self.tasks["T01"])
        self.assertEqual(finding["line"], 10)
        self.assertIn("new = 2", finding["detail"])

    def test_summary_is_capped_at_60_characters(self) -> None:
        long_line = "x" * 200
        text = ("diff --git a/src/codist/plan_model.py b/src/codist/plan_model.py\n"
                "--- a/src/codist/plan_model.py\n+++ b/src/codist/plan_model.py\n"
                "@@ -10,1 +10,1 @@\n-old = 1\n+" + long_line + "\n")
        finding, = judge(parse_diff(text), self.drawing, self.tasks["T01"])
        excerpt = finding["detail"].rsplit("；该行：", 1)[1]
        self.assertLessEqual(len(excerpt), 60)
        self.assertEqual(excerpt, "x" * 60)

    def test_no_change_lines_use_fixed_wording(self) -> None:
        finding, = judge(parse_diff(empty_new("prd/NEW.md")), self.drawing, self.tasks["T01"])
        self.assertNotIn("该行：", finding["detail"])

    def test_tabs_and_newlines_are_flattened(self) -> None:
        text = ("diff --git a/src/codist/plan_model.py b/src/codist/plan_model.py\n"
                "--- a/src/codist/plan_model.py\n+++ b/src/codist/plan_model.py\n"
                "@@ -10,1 +10,1 @@\n-old = 1\n+\tif x:\treturn 1\n")
        finding, = judge(parse_diff(text), self.drawing, self.tasks["T01"])
        excerpt = finding["detail"].rsplit("；该行：", 1)[1]
        self.assertNotIn("\t", excerpt)
        self.assertTrue(excerpt.startswith("if x:"))


if __name__ == "__main__":
    unittest.main()
