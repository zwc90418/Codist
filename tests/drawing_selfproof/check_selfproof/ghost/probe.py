"""``drawing_selfproof`` 的入口生产者探针（DRW-0016/T04；REQ-113 / AC-137）。

判定面是 ``drawing_selfproof#check_selfproof``（真实入口，最后调用
``check_entry_producers``），夹具是 ``tests/fixtures/audit/ghost-entry/``：

- ``DRW-0001.md``：有任务覆盖（``authority_of: ghost_entry#run``）但 ``modules``
  没声明该模块 → ``E_ARTIFACT_UNPRODUCED``（只判“有覆盖”一侧就漏）。
- ``DRW-0002.md``：``modules`` 声明了 ``src/codist/ghost_entry.py``，但没有任何
  任务 ``created`` / ``authority_of`` 覆盖它 → ``E_ARTIFACT_UNPRODUCED``
  （只判“已声明”一侧就漏）。
- **is_new 不豁免**：``ghost_entry.py`` 在磁盘上不存在（正是“待新建”的形态），
  它仍不能充当生产者；另用 ``ownership#judge_file`` 直接证明新建文件仍走属主判定。
- **正例**：给 ``DRW-0002.md`` 补上覆盖后不再报；证明不是“一律拒绝”。

只读：``check_selfproof`` / ``judge_file`` 都不写仓库账本；CLI 跑的是只读
``--stage list``，根指向夹具目录，不碰真实 ``ledger/``。
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from codist import drawing, drawing_selfproof, ownership, prd
from codist.scope_drift import ChangedLine, FileDiff

ROOT = Path(__file__).resolve().parents[4]
FIXTURE = ROOT / "tests" / "fixtures" / "audit" / "ghost-entry"
RELATIVE_FIXTURE = FIXTURE.relative_to(ROOT).as_posix()
TIMEOUT_S = 120
PRODUCER_CODE = "E_ARTIFACT_UNPRODUCED"


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(*argv: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", *argv],
        cwd=str(ROOT),
        env=_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_S,
        check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


def _block(name: str) -> dict:
    block, findings = drawing.read_document(FIXTURE / name)
    if findings:
        raise AssertionError(f"{name} 机器块不可解析：{findings}")
    assert block is not None
    return block


def _prd_block() -> dict:
    block, findings = prd.parse_document(
        (FIXTURE / "prd" / "PRD-9002.md").read_text(encoding="utf-8")
    )
    if findings:
        raise AssertionError(f"PRD-9002 机器块不可解析：{findings}")
    assert block is not None
    return block


def _check_selfproof(block: dict) -> list[dict]:
    findings: list[dict] = []
    drawing_selfproof.check_selfproof(block, _prd_block(), findings)
    return findings


def _producer_hits(block: dict) -> list[dict]:
    return [
        item for item in _check_selfproof(block)
        if item["code"] == PRODUCER_CODE
    ]


class GhostEntryProbe(unittest.TestCase):
    """AC-137/c2/c3/c4：入口生产者两侧都判，is_new 不豁免。"""

    def test_covered_but_not_declared_rejected(self) -> None:
        block = _block("DRW-0001.md")
        # 前提两条：有任务覆盖，但 modules 里没有该模块。
        self.assertIn(
            "ghost_entry#run",
            [symbol for task in block["tasks"]
             for symbol in task["declarations"].get("authority_of") or []],
        )
        self.assertEqual(
            [module["path_prefix"] for module in block["architecture"]["modules"]
             if "ghost_entry" in module["path_prefix"]],
            [],
        )
        hits = _producer_hits(block)
        self.assertEqual(len(hits), 1, hits)
        self.assertEqual(hits[0]["path"], "/architecture/entrypoints/0/invoke")
        # 真实入口的第一条 finding 就是目标码（CLI 另受夹具噪声门影响，只看退出码）。
        findings = _check_selfproof(block)
        self.assertEqual(findings[0]["code"], PRODUCER_CODE, findings)

        result = _run(
            "codist.drawing", "check", f"{RELATIVE_FIXTURE}/DRW-0001.md",
            "--stage", "list", "--root", RELATIVE_FIXTURE, "--json",
        )
        self.assertEqual(result.returncode, 2, _detail(result))
        reported = json.loads(result.stdout)
        cli_hits = [item for item in reported if item["code"] == PRODUCER_CODE]
        self.assertEqual(len(cli_hits), 1, _detail(result))
        self.assertEqual(cli_hits[0]["path"], "/architecture/entrypoints/0/invoke")

    def test_declared_but_not_produced_rejected(self) -> None:
        block = _block("DRW-0002.md")
        self.assertIn(
            "src/codist/ghost_entry.py",
            [module["path_prefix"] for module in block["architecture"]["modules"]],
        )
        self.assertNotIn(
            "ghost_entry#run",
            [symbol for task in block["tasks"]
             for symbol in task["declarations"].get("authority_of") or []],
        )
        # “待新建”的事实：模块文件根本不存在，声明不等于有人交付。
        self.assertFalse((ROOT / "src" / "codist" / "ghost_entry.py").exists())
        hits = _producer_hits(block)
        self.assertEqual(len(hits), 1, hits)
        self.assertEqual(hits[0]["path"], "/architecture/entrypoints/0/invoke")
        findings = _check_selfproof(block)
        self.assertEqual(findings[0]["code"], PRODUCER_CODE, findings)

        result = _run(
            "codist.drawing", "check", f"{RELATIVE_FIXTURE}/DRW-0002.md",
            "--stage", "list", "--root", RELATIVE_FIXTURE, "--json",
        )
        self.assertEqual(result.returncode, 2, _detail(result))
        reported = json.loads(result.stdout)
        cli_hits = [item for item in reported if item["code"] == PRODUCER_CODE]
        self.assertEqual(len(cli_hits), 1, _detail(result))

    def test_is_new_file_does_not_exempt_owner_check(self) -> None:
        """AC-137/c4：新建文件仍走属主派生，不能被 ``is_new`` 整段放行。"""
        block = {
            "drawing_id": "DRW-9010",
            "forbidden": [],
            "architecture": {"modules": [{
                "id": "alpha",
                "layer": "io",
                "path_prefix": "src/codist/alpha.py",
                "responsibility": "夹具",
                "change_reason": "夹具",
            }]},
            "tasks": [
                {"task_id": "T01", "declarations": {"authority_of": ["alpha#run"]}},
                {"task_id": "T02", "declarations": {}},
            ],
        }
        owner, other = block["tasks"]
        new_file = FileDiff(
            "src/codist/alpha.py",
            (ChangedLine(1, "+", "x = 1"),),
            is_new=True,
        )
        refused = ownership.judge_file(
            new_file, "src/codist/alpha.py", block, other
        )
        self.assertIsNotNone(refused, "新建文件也不能落进别人模块")
        self.assertEqual(refused.code, "E_SCOPE_DRIFT")
        # 同一个新文件由模块属主自己写仍放行：不是一刀切。
        self.assertIsNone(
            ownership.judge_file(new_file, "src/codist/alpha.py", block, owner)
        )
        # 无主的新路径也拒：给 repo（仓库里没有它的属主）就是 E_OWNER_UNKNOWN。
        scratch = FileDiff(
            "notes/scratch.txt", (ChangedLine(1, "+", "x"),), is_new=True
        )
        repo = ownership.RepoIndex(paths=frozenset({"src/codist/alpha.py"}))
        unowned = ownership.judge_file(
            scratch, "notes/scratch.txt", block, other, repo=repo
        )
        self.assertIsNotNone(unowned, "新建不等于免检")
        self.assertEqual(unowned.code, "E_OWNER_UNKNOWN")

    def test_declared_and_produced_passes(self) -> None:
        # 正例：同一份 DRW-0002，只补一条任务覆盖，就不再报生产者缺失。
        before = _producer_hits(_block("DRW-0002.md"))
        self.assertEqual(len(before), 1, "前提：未补覆盖前必须有一条拒绝")
        block = copy.deepcopy(_block("DRW-0002.md"))
        block["tasks"][0]["declarations"]["authority_of"].append("ghost_entry#run")
        self.assertEqual(_producer_hits(block), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
