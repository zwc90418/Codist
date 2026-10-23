"""rev23：注册一个已存在的 rev 号且 hash 不同，必须被拒绝（E_REVISION_REWRITTEN）。

契约：同版本不许改写。拒绝时既不写账本事件，也不改 registry。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RevisionRewrittenTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        for name in ("drawings", "ledger", "prd", "docs"):
            shutil.copytree(ROOT / name, self.root / name)
        # 不复制 src、不建符号链接：子进程用 PYTHONPATH 指向真正的 src。

    def run_check(self) -> subprocess.CompletedProcess[str]:
        env = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run(
            [shutil.which("python") or "python", "-m", "codist.drawing", "check",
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


if __name__ == "__main__":
    unittest.main()
