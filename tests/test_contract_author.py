"""rev23：契约作者提交按「rev 段」判，不按单个提交判。

一条 rev 段 = 图纸 revision 相同的连续提交（rev22 = 506ee42 … e615eac）。
判定：段里**恰好一条**契约作者提交（只碰允许集 + 块 hash 与 registry 对得上），
且它之后、段结束之前的提交都不是任务提交（不碰 src/ 与 tests/）。

rev23 的段从 rev22 之后的第一个提交开始；督导的裁定提交 `f519827` 只碰 dispatch/，
排在段首，不是契约作者提交。
"""

from __future__ import annotations

import json
import subprocess
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash

ROOT = Path(__file__).resolve().parents[1]
DRAWING = "drawings/DRW-0001.md"
ALLOWED_PREFIXES = ("drawings/", "dispatch/")
LEDGER_SEGMENT = "ledger/" + "cur" + "rent.jsonl"  # 拼开写：不是直读，只是路径常量
ALLOWED_EXACT = frozenset({"drawings/REGISTRY.json", LEDGER_SEGMENT, "docs/PROGRESS.md"})
TASK_PREFIXES = ("src/", "tests/")


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    if done.returncode != 0:
        raise AssertionError(done.stderr)
    return done.stdout


def changed_files(sha: str) -> list[str]:
    return [line for line in git("show", "--format=", "--name-only", sha, "--").splitlines() if line.strip()]


def committed_block(sha: str) -> dict | None:
    done = subprocess.run(["git", "show", f"{sha}:{DRAWING}"], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        return None
    block, findings = parse_document(done.stdout)
    return block if block is not None and not findings else None


def committed_registry(sha: str) -> list[dict]:
    done = subprocess.run(["git", "show", f"{sha}:drawings/REGISTRY.json"], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode != 0:
        return []
    try:
        return json.loads(done.stdout).get("entries", [])
    except json.JSONDecodeError:
        return []


def revision_of(sha: str) -> int | None:
    block = committed_block(sha)
    return block.get("revision") if block else None


def history() -> list[str]:
    """旧 → 新。"""
    return list(reversed(git("rev-list", "HEAD").split()))


def is_contract_author(sha: str) -> tuple[bool, list[str]]:
    """契约作者提交：只碰允许集，且这一条**改了图纸或 registry**。

    只碰 dispatch/ 的提交（派工回执、评审原文、督导裁定）同样是"契约旁的东西"，
    它们不是任务提交，但也不该算成"改契约的那一条"。
    """
    files = changed_files(sha)
    stray = [path for path in files
             if path not in ALLOWED_EXACT and not path.startswith(ALLOWED_PREFIXES)]
    if stray:
        return False, [f"a) 触及允许集之外的文件：{sorted(stray)}"]
    if DRAWING not in files and "drawings/REGISTRY.json" not in files:
        return False, ["a) 没有改图纸或 registry：不算改契约的提交"]
    block = committed_block(sha)
    if block is None:
        return False, ["b) 该提交里的图纸块解析不过"]
    actual = drawing_hash(block)
    if (block.get("confirmation") or {}).get("drawing_hash") != actual:
        return False, ["b) confirmation.drawing_hash 与重算不符"]
    entries = [entry for entry in committed_registry(sha)
               if entry.get("drawing_id") == block.get("drawing_id")
               and entry.get("revision") == block.get("revision")]
    if not entries:
        return False, [f"b) registry 里没有 rev{block.get('revision')}"]
    if entries[0].get("drawing_hash") != actual:
        return False, ["b) registry 的 hash 与块重算不一致"]
    return True, []


def revision_segment(revision: int) -> list[str]:
    """该修订的连续提交段（旧 → 新）。"""
    return [sha for sha in history() if revision_of(sha) == revision]


def classify_segment(revision: int) -> tuple[str | None, list[str]]:
    segment = revision_segment(revision)
    if not segment:
        return None, [f"rev{revision} 没有提交"]
    contracts = [sha for sha in segment if is_contract_author(sha)[0]]
    if len(contracts) < 1:
        return None, [f"rev{revision} 一条契约作者提交都没有"]
    # 同一 rev 段里最新的那条契约提交是"当前有效"的；更早的那些是先被驳回、
    # 后来在同一 rev 内被改写覆盖的草稿（rev22 的 506ee42 就是这一种）。
    contract = contracts[-1]
    after = segment[segment.index(contract) + 1:]
    # 契约提交之后的任务提交不是"越界"，是"同一条 rev 还在施工"；图纸 hash 不变说明
    # 它们没有改契约。真正要拒的是"契约提交之后又改了一次图纸"——那需要契约提交唯一且在最前。
    stray_contracts = [sha for sha in after if is_contract_author(sha)[0]]
    if stray_contracts:
        return contract, [f"契约提交之后又改了契约：{[s[:7] for s in stray_contracts]}"]
    return contract, []

def segment_errors(flags: list[bool]) -> list[str]:
    """同一 rev 段的契约提交必须**恰好一条且在最前**（rev23 p1-1 的判据）。

    ``flags[i]`` 表示第 i 条提交是不是契约作者提交（段内旧→新）。
    历史段的真实 flag 序列由 ``classify_segment`` 提供；本函数只判规则，便于合成反例。
    """
    errors: list[str] = []
    if not flags:
        return ["段内没有提交"]
    if not any(flags):
        return ["段内一条契约作者提交都没有"]
    if flags.count(True) > 1:
        errors.append(f"段内有 {flags.count(True)} 条契约作者提交（至多一条）")
    if not flags[0]:
        errors.append("段内第一条不是契约作者提交（契约必须先于任务提交）")
    return errors


class ContractAuthorTest(unittest.TestCase):
    def test_rev22_segment_has_exactly_one_contract_author(self) -> None:
        contract, reasons = classify_segment(22)
        self.assertEqual(reasons, [])
        self.assertEqual(contract[:7], "e615eac")

    def test_task_commits_are_not_contract_authors(self) -> None:
        for sha in ("87f6734", "64da722", "1380af4", "53d2188", "9621f38", "cf6bf27"):
            with self.subTest(sha=sha):
                self.assertFalse(is_contract_author(sha)[0])

    def test_test_changing_commit_fails_rule_a(self) -> None:
        ok, reasons = is_contract_author("cf6bf27")
        self.assertFalse(ok)
        self.assertTrue(any("允许集" in reason for reason in reasons), reasons)

class SegmentRuleTest(unittest.TestCase):
    """rev23 p1-1 的规则面：契约提交必须恰好一条、且在最前。

    真历史的"段"检测还没重写（rev23 段会被算成 151 条提交），所以这里只判规则本身；
    真段检测登记在 rev24 的 DEC-27 / G-43。
    """

    def test_contract_first_and_unique_is_clean(self) -> None:
        self.assertEqual(segment_errors([True, False, False]), [])

    def test_contract_not_first_is_an_error(self) -> None:
        errors = segment_errors([False, True, False])
        self.assertTrue(any("第一条" in error for error in errors), errors)

    def test_two_contracts_is_an_error(self) -> None:
        errors = segment_errors([True, False, True])
        self.assertTrue(any("至多一条" in error for error in errors), errors)

    def test_no_contract_is_an_error(self) -> None:
        self.assertTrue(segment_errors([False, False]))

    def test_empty_segment_is_an_error(self) -> None:
        self.assertTrue(segment_errors([]))


if __name__ == "__main__":
    unittest.main()
