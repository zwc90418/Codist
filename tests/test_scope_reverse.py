"""C-17：拿 rev22 的每个修复提交反向跑 scope_drift，工具判自己的施工。

清单在 ``dispatch/DRW-0001/T03/rev22-commits.txt``，每行 ``<sha> <task>``，``#`` 开头是注释。
只用 ``git show --format=`` 产出的纯 unified diff——默认的 ``git show`` 带提交头，
解析器会在第一行就拒。

判据必须是**冻结的 rev23 注册态**，不能读当前 ``drawings/DRW-0001.md``：
这些提交是在 rev23 的声明下做的修复；rev24 起 T07 不再拥有 ``docs/DSH-BRIDGE.md``，
用当前图回放会把历史提交误判成越界。快照从 git 的注册提交
``e7c3fc4`` 读取，并断言 revision=23、``drawing_hash`` 与 registry 的 rev23 条目一致
（``78e5f8fe…``）。没有 git 历史的干净检出会跳过——跳过不是通过。
"""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.scope_drift import judge, parse_diff

ROOT = Path(__file__).resolve().parents[1]
COMMITS = ROOT / "dispatch/DRW-0001/T03/rev22-commits.txt"
SNAPSHOT_COMMIT = "e7c3fc4b8310f181f682c76aad1e5db468fbf0fc"
SNAPSHOT_FILE = "drawings/DRW-0001.md"
FROZEN_HASH = "78e5f8fed299ad18980a3686c551b2e59f1f6f7699cfa8b3fa69e38c727cbdbf"
HISTORY_OUT_OF_SCOPE = "31d1d34"  # rev21 的 T02 提交改了 ledger.py，属主是 T01
#: REQ-113（T02/T04 落地）把“新建文件也走属主派生”收紧后，rev22 回放暴露的两条历史
#: 事实：这两个提交新建了 rev23 声明里没有的文件。它们不是当前工作树的越界，而是冻结
#: 快照下的历史清单；缺的声明登记在 dispatch/DRW-0016/T07/declarations-proposal.md。
#: 名单精确冻结：任何提交多出/少掉一条都会红，防止把“已知”当“随便过”。
KNOWN_DRIFT = {
    "87f6734": {"tests/test_capability_table.py": "E_SCOPE_DRIFT"},
    "9621f38": {"tests/fixtures/dsh/credentials-grant.yaml": "E_SCOPE_DRIFT"},
}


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


def snapshot() -> dict:
    done = subprocess.run(["git", "show", f"{SNAPSHOT_COMMIT}:{SNAPSHOT_FILE}"],
                          cwd=ROOT, capture_output=True)
    if done.returncode != 0:
        raise AssertionError(done.stderr.decode("utf-8", "replace"))
    block, findings = parse_document(done.stdout.decode("utf-8"))
    if block is None or findings:
        raise AssertionError(findings)
    return block


class Rev22CommitsTest(unittest.TestCase):
    def setUp(self) -> None:
        # 干净检出（git archive / 干净 clone）里没有 .git：这是"提交之后才写得出"的收据，
        # 只能在带历史的仓库里跑。跳过不是通过——C-17 的证据在 T03/README.md 里。
        if subprocess.run(["git", "rev-parse", "--git-dir"], cwd=ROOT,
                          capture_output=True).returncode != 0:
            self.skipTest("干净检出里没有 git 历史：C-17 只能在带 .git 的仓库里跑")
        self.drawing = snapshot()
        self.assertEqual(self.drawing["revision"], 23)
        self.assertEqual(drawing_hash(self.drawing), FROZEN_HASH, "快照不是 rev23 注册态")
        self.tasks = {task["task_id"]: task for task in self.drawing["tasks"]}

    def test_commit_list_is_populated(self) -> None:
        listed = entries()
        self.assertTrue(listed, "rev22-commits.txt 没有条目：C-17 不能被当成已通过")
        for sha, task in listed:
            with self.subTest(sha=sha):
                self.assertIn(task, self.tasks)
                self.assertEqual(len(sha), 7)

    def test_every_commit_matches_the_known_scope_facts(self) -> None:
        """每个修复提交的越界集合必须是冻结名单：没有多出来的，也没有漏掉的。

        ``KNOWN_DRIFT`` 之外一律要求 0 finding；名单里的两条是 REQ-113 收紧后暴露的
        历史新建文件（rev23 的 T01/T07 声明里没有它们），由 T07 的声明提案补记。
        """
        for sha, task in entries():
            with self.subTest(sha=sha, task=task):
                findings = judge(parse_diff(diff_of(sha)), self.drawing, self.tasks[task])
                actual = {item["path"]: item["code"] for item in findings}
                self.assertEqual(actual, KNOWN_DRIFT.get(sha, {}),
                                 f"{sha} 的越界集合与冻结名单不一致")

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
        # REQ-113 收紧后同一提交还会暴露别的未声明新建文件；本条只锁“ledger.py 仍被
        # 点名”，finding 的排序不是判据。
        by_path = {item["path"]: item["code"] for item in findings}
        self.assertIn("src/codist/ledger.py", by_path)
        self.assertEqual(by_path["src/codist/ledger.py"], "E_SCOPE_DRIFT")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
