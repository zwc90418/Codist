"""C-17/C-18：拿 rev22 的每个修复提交反向跑 scope_drift，工具判自己的施工。

清单在 ``dispatch/DRW-0001/T03/rev22-commits.txt``，每行 ``<sha> <task>``，``#`` 开头是注释。
只用 ``git show --format=`` 产出的纯 unified diff——默认的 ``git show`` 带提交头，
解析器会在第一行就拒。
"""

from __future__ import annotations

import subprocess
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.scope_drift import judge, parse_diff

ROOT = Path(__file__).resolve().parents[1]
COMMITS = ROOT / "dispatch/DRW-0001/T03/rev22-commits.txt"
DRAWING = ROOT / "drawings/DRW-0001.md"
HISTORY_OUT_OF_SCOPE = "31d1d34"  # rev21 的 T02 提交改了 ledger.py，属主是 T01


def entries() -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    for line in COMMITS.read_text(encoding="utf-8").splitlines():
        text = line.split("#", 1)[0].strip()
        if not text:
            continue
        sha, _, task = text.partition(" ")
        result.append((sha.strip(), task.strip()))
    return result


def changed_files(sha: str) -> list[str]:
    done = subprocess.run(["git", "show", "--format=", "--name-only", sha, "--"],
                          cwd=ROOT, capture_output=True)
    if done.returncode != 0:
        raise AssertionError(done.stderr.decode("utf-8", "replace"))
    return [line for line in done.stdout.decode("utf-8").splitlines() if line.strip()]


def diff_of(sha: str) -> str:
    done = subprocess.run(["git", "show", "--format=", "--no-ext-diff", "--no-renames", sha, "--"],
                          cwd=ROOT, capture_output=True)
    if done.returncode != 0:
        raise AssertionError(done.stderr.decode("utf-8", "replace"))
    return done.stdout.decode("utf-8")


class Rev22CommitsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.drawing, findings = parse_document(DRAWING.read_text(encoding="utf-8"))
        self.assertEqual(findings, [])
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}
        # 干净检出（git archive / 干净 clone）里没有 .git：这是"提交之后才写得出"的收据，
        # 只能在带历史的仓库里跑。跳过不是通过——C-17 的证据在 T03/README.md 里。
        if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT,
                          capture_output=True).returncode != 0:
            self.skipTest("干净检出里没有 git 历史：C-17 只能在带 .git 的仓库里跑")

    def test_commit_list_is_populated(self) -> None:
        listed = entries()
        self.assertTrue(listed, "rev22-commits.txt 没有条目：C-17 不能被当成已通过")
        for sha, task in listed:
            with self.subTest(sha=sha):
                self.assertIn(task, self.tasks)
                self.assertEqual(len(sha), 7)

    def test_every_commit_is_within_scope(self) -> None:
        for sha, task in entries():
            with self.subTest(sha=sha, task=task):
                findings = judge(parse_diff(diff_of(sha)), self.drawing, self.tasks[task])
                self.assertEqual(findings, [], f"{sha} 被判越界")

    def test_listed_commits_do_not_touch_other_owners_files(self) -> None:
        owned_by_others = {"tests/test_cli_exit.py", "tests/test_plan_segments.py"}
        for sha, task in entries():
            if task == "T03":
                with self.subTest(sha=sha):
                    touched = owned_by_others.intersection(changed_files(sha))
                    self.assertEqual(touched, set(), f"{sha} 改了别人的文件")

    def test_history_out_of_scope_is_still_named(self) -> None:
        """rev21 的 T02 提交改了 ledger.py（属主 T01）。这是历史事实：图纸不改写它。"""
        findings = judge(parse_diff(diff_of(HISTORY_OUT_OF_SCOPE)), self.drawing,
                         self.tasks["T02"])
        self.assertTrue(findings)
        self.assertEqual(findings[0]["path"], "src/codist/ledger.py")
        self.assertEqual(findings[0]["code"], "E_SCOPE_DRIFT")


if __name__ == "__main__":
    unittest.main()
