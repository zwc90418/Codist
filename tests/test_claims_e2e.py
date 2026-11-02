"""claims CLI e2e 收据（DRW-0007/T07）。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class E2ETest(unittest.TestCase):
    def test_cli_accepts_backfilled_claims(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prd").mkdir()
            (root / "reqdiscuss" / "codist").mkdir(parents=True)
            block = {"schema": "codist/prd@2", "requirements": [{"req_id": "REQ-1"}]}
            (root / "prd" / "PRD-0001.md").write_text(
                "```codist-prd\n" + json.dumps(block) + "\n```\n", encoding="utf-8")
            (root / "reqdiscuss" / "codist" / "claims.json").write_text(
                json.dumps({"schema": "codist/source-claims@1",
                            "claims": {"a": {"verdict": "prd", "target": "REQ-1"}}}), encoding="utf-8")
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT / "src")
            result = subprocess.run([sys.executable, "-m", "codist.claims", "check",
                                     "--prd", "prd/PRD-0001.md",
                                     "--claims", "reqdiscuss/codist/claims.json"],
                                    cwd=root, env=env, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
