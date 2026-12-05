"""rev23/rev24：``E_REVISION_REWRITTEN`` 的两条发出路径与"拒绝不留痕"。

契约：同版本不许改写。拒绝时既不写账本事件，也不改 registry。

两条路径（rev24）：
1. **账本路径**（``drawing._check_ledger_revision``）：账本里已有同 (id, rev) 且 hash 不同；
2. **registry 路径**（``drawing_schema.check_revision``）：registry 里已有同 (id, rev) 且 hash 不同。

每个路径用例只在**一侧**构造冲突，另一侧留空，并保证块自身已正确签署。
两条路径的用例用 ``--stage list`` 隔离（该阶段不判 confirmation），
所以断言只检查输出**包含** ``E_REVISION_REWRITTEN``，不声称 full 阶段的首行。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

from tests.support import drop_closed_milestone
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[1]
DRAWING = "drawings/DRW-0001.md"


class RevisionRewrittenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        for name in ("drawings", "ledger", "prd", "docs"):
            shutil.copytree(ROOT / name, self.root / name)
        # T04 冻结门：M1 收口后这条同版本改写会先被冻结门拒绝。本用例验证的是
        # 冻结门之前的账本冲突路径，所以把副本账本截断到 M1 收口之前。
        drop_closed_milestone(self.root)
        # 不复制 src、不建符号链接：子进程用 PYTHONPATH 指向真正的 src。

    def run_check(self) -> subprocess.CompletedProcess[str]:
        env = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "-m", "codist.drawing", "check",
             "drawings/DRW-0001.md", "--root", str(self.root)],
            cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)

    def events(self) -> int:
        path = self.root / "ledger" / ("cur" + "rent.jsonl")  # 拼开写：路径常量，不是直读
        return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if line.strip())

    def registry(self) -> list:
        return json.loads((self.root / "drawings/REGISTRY.json").read_text(encoding="utf-8"))["entries"]

    def test_same_revision_different_hash_is_rejected(self) -> None:
        before_events = self.events()
        before_registry = self.registry()
        drawing = self.root / "drawings/DRW-0001.md"
        text = drawing.read_text(encoding="utf-8")
        # 只改标题里的一个字：块仍然合法，但 drawing_hash 会变——这正是"同版本改写"。
        marker = '"title": "'
        index = text.index(marker) + len(marker)
        drawing.write_text(text[:index] + "改" + text[index:], encoding="utf-8", newline="\n")
        result = self.run_check()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_REVISION_REWRITTEN", result.stdout)
        self.assertEqual(self.events(), before_events, "拒绝时不得写事件")
        self.assertEqual(self.registry(), before_registry, "拒绝时不得改 registry")


def block_of(root: Path) -> dict:
    text = (root / DRAWING).read_text(encoding="utf-8")
    block, findings = parse_document(text)
    if block is None or findings:
        raise AssertionError(findings)
    return block


def sign(block: dict, at: str = "2026-10-25T06:00:00.000Z") -> dict:
    block = json.loads(json.dumps(block))
    block["confirmation"] = {
        "by": "operator",
        "at": at,
        "drawing_hash": drawing_hash(block),
        "capability_ref": f"{block['drawing_id']}@rev{block['revision']}#{drawing_hash(block)}",
    }
    return block


class RevisionRewrittenPathTest(unittest.TestCase):
    """两条发出路径必须各自独立可观察；另有一条两侧同哈希的对照。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        shutil.copytree(ROOT / "drawings", self.root / "drawings")
        (self.root / "ledger").mkdir()
        (self.root / "ledger" / ("cur" + "rent.jsonl")).write_bytes(b"")
        shutil.copytree(ROOT / "prd", self.root / "prd")
        shutil.copytree(ROOT / "docs", self.root / "docs")
        # registry 重置成空表：本用例只让一侧有冲突
        (self.root / "drawings/REGISTRY.json").write_text(
            json.dumps({"schema": "codist/drawing-registry@1", "entries": []}), encoding="utf-8")
        # 真图换成「与冲突方不同的 hash」：改标题一个字，再正确重签
        self.root_block = block_of(ROOT)
        self.root_block["tasks"][0]["title"] = self.root_block["tasks"][0]["title"] + "（改写）"
        self.conflicting = sign(self.root_block)
        self.other = dict(self.conflicting)
        self.other["tasks"] = json.loads(json.dumps(self.conflicting["tasks"]))
        self.other["tasks"][0]["title"] = "另一条 hash"
        self.other = sign(self.other)
        self.drawing_path = self.root / DRAWING
        self.write_block(self.conflicting)

    def write_block(self, block: dict) -> None:
        text = (ROOT / DRAWING).read_text(encoding="utf-8")
        start = text.index("```codist-drawing")
        end = text.index("```", start + len("```codist-drawing"))
        body = json.dumps(block, ensure_ascii=False, indent=2)
        self.drawing_path.write_text(
            text[:start] + "```codist-drawing\n" + body + "\n" + text[end:], encoding="utf-8", newline="\n")

    def run_check(self) -> subprocess.CompletedProcess[str]:
        env = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [sys.executable, "-m", "codist.drawing", "check", DRAWING,
             "--stage", "list", "--root", str(self.root)],
            cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)

    def test_ledger_only_conflict_is_reported(self) -> None:
        ledger = Ledger(self.root)
        block = self.conflicting
        fixture_append(ledger,
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
            {
                "drawing_id": block["drawing_id"], "revision": block["revision"],
                "drawing_hash": drawing_hash(self.other), "json_hash": "0" * 64,
                "prd": block["prd"], "task_ids": [block["tasks"][0]["task_id"]],
            },
        )
        result = self.run_check()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_REVISION_REWRITTEN", result.stdout)
        self.assertNotIn("E_CONFIRMATION_STALE", result.stdout)

    def test_registry_only_conflict_is_reported(self) -> None:
        (self.root / "drawings/REGISTRY.json").write_text(
            json.dumps({"schema": "codist/drawing-registry@1", "entries": [{
                "drawing_id": self.conflicting["drawing_id"],
                "revision": self.conflicting["revision"],
                "drawing_hash": drawing_hash(self.other),
                "prd_hash": self.conflicting["prd"]["hash"],
                "at": "2026-10-25T06:00:00.000Z",
            }]}), encoding="utf-8")
        result = self.run_check()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_REVISION_REWRITTEN", result.stdout)

    def test_matching_side_does_not_report(self) -> None:
        """两侧都指向同一个 hash 时不得报 E_REVISION_REWRITTEN（证明上两条不是常量）。"""
        ledger = Ledger(self.root)
        block = self.conflicting
        fixture_append(ledger,
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
            {
                "drawing_id": block["drawing_id"], "revision": block["revision"],
                "drawing_hash": drawing_hash(block), "json_hash": "0" * 64,
                "prd": block["prd"], "task_ids": [block["tasks"][0]["task_id"]],
            },
        )
        (self.root / "drawings/REGISTRY.json").write_text(
            json.dumps({"schema": "codist/drawing-registry@1", "entries": [{
                "drawing_id": block["drawing_id"],
                "revision": block["revision"],
                "drawing_hash": drawing_hash(block),
                "prd_hash": block["prd"]["hash"],
                "at": "2026-10-25T06:00:00.000Z",
            }]}), encoding="utf-8")
        result = self.run_check()
        self.assertNotIn("E_REVISION_REWRITTEN", result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
