"""rev24：两条 ``E_REVISION_REWRITTEN`` 路径必须能**各自独立**观察（rev23 p1-4）。

两条路径：
1. **账本路径**（``drawing._check_ledger_revision``）：账本里已有同 (id, rev) 且 hash 不同；
2. **registry 路径**（``drawing_schema.check_revision``）：registry 里已有同 (id, rev) 且 hash 不同。

每个用例只在**一侧**构造冲突，另一侧留空，并保证块自身已正确签署——这样
``E_CONFIRMATION_STALE`` 不会混进来，首行只可能是 ``E_REVISION_REWRITTEN``。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]
DRAWING = "drawings/DRW-0001.md"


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
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        for name in ("drawings",):
            shutil.copytree(ROOT / name, self.root / name)
        (self.root / "ledger").mkdir()
        (self.root / "ledger" / "current.jsonl").write_bytes(b"")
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
            [str(Path(r"E:\python\python.exe")), "-m", "codist.drawing", "check", DRAWING,
             "--stage", "list", "--root", str(self.root)],
            cwd=self.root, env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)

    def test_ledger_only_conflict_is_reported(self) -> None:
        ledger = Ledger(self.root)
        block = self.conflicting
        ledger.append(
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
        ledger.append(
            "drawing.validated",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
            {
                "drawing_id": block["drawing_id"], "revision": block["revision"],
                "drawing_hash": drawing_hash(block), "json_hash": "0" * 64,
                "prd": block["prd"], "task_ids": [block["tasks"][0]["task_id"]],
            },
        )
        result = self.run_check()
        self.assertNotIn("E_REVISION_REWRITTEN", result.stdout)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
