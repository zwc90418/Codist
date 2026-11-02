"""claims CLI e2e 收据（DRW-0007/T07 / REQ-76）：从 init 骨架到判定到 CLI 绿。

真子进程跑 ``codist.claims``：先在临时项目里 init 出条款骨架，再把唯一一条判成
``prd -> REQ-1``，CLI 必须退 0；把判定改回 ``undecided``，CLI 必须退 2 并点名条款。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = """# demo

## 一

- 必须记录每个判定。
"""


class E2ETest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        (self.root / "reqdiscuss" / "codist").mkdir(parents=True)
        (self.root / "reqdiscuss" / "codist" / "doc.md").write_text(DOC, encoding="utf-8")
        block = {
            "schema": "codist/prd@2",
            "requirements": [{"req_id": "REQ-1", "source_refs": ["codist/doc#01"]}],
            "acceptance": [],
        }
        (self.root / "prd" / "PRD-0001.md").write_text(
            "```codist-prd\n" + json.dumps(block) + "\n```\n", encoding="utf-8")
        self.claims = self.root / "reqdiscuss" / "codist" / "claims.json"

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-m", "codist.claims", *args],
            cwd=self.root, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, check=False)

    def load(self) -> dict:
        return json.loads(self.claims.read_text(encoding="utf-8"))

    def test_init_then_prd_verdict_then_undecided(self) -> None:
        init = self.run_cli("init", "--project", "reqdiscuss/codist", "--write")
        self.assertEqual(init.returncode, 0, init.stdout + init.stderr)
        data = self.load()
        self.assertEqual(len(data["claims"]), 1)
        claim_id, entry = next(iter(data["claims"].items()))
        self.assertEqual(entry["verdict"], "undecided")

        data["claims"][claim_id] = {"verdict": "prd", "target": "REQ-1",
                                    "digest": entry["digest"]}
        self.claims.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        green = self.run_cli("check", "--prd", "prd/PRD-0001.md",
                             "--claims", str(self.claims.relative_to(self.root)))
        self.assertEqual(green.returncode, 0, green.stdout + green.stderr)

        data["claims"][claim_id] = {"verdict": "undecided", "digest": entry["digest"]}
        self.claims.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        red = self.run_cli("check", "--prd", "prd/PRD-0001.md",
                           "--claims", str(self.claims.relative_to(self.root)))
        self.assertEqual(red.returncode, 2, red.stdout + red.stderr)
        self.assertIn("E_CLAIM_UNDECIDED", red.stdout)
        self.assertIn(claim_id, red.stdout)


if __name__ == "__main__":
    unittest.main()
