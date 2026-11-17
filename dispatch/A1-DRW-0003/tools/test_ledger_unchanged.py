"""DRW-0003 rev17 F-04 收据：本仓账本在 e2e 前后逐字节不变。

先记录 ``ledger/current.jsonl`` 的事件条数与 ``ledger/HEAD.json`` 的链尾哈希，
再跑隔离 e2e 与 ``codist.ledger verify --full``，最后要求两份账本事实逐字节相同。
放在 dispatch/ 下是因为本轮写边界不允许改 ``tests/``。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _snapshot() -> dict[str, object]:
    current = (ROOT / "ledger" / "current.jsonl").read_bytes()
    head = (ROOT / "ledger" / "HEAD.json").read_bytes()
    count = len([line for line in current.splitlines() if line.strip()])
    return {
        "count": count,
        "current_sha256": hashlib.sha256(current).hexdigest(),
        "head_sha256": hashlib.sha256(head).hexdigest(),
        "head": json.loads(head.decode("utf-8")),
    }


class LedgerUnchangedTest(unittest.TestCase):
    def _run(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, *args],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=300,
            check=False,
        )

    def test_repo_ledger_is_unchanged_by_e2e(self) -> None:
        before = _snapshot()
        e2e = self._run(["-m", "unittest", "tests.test_contract_closure_e2e"])
        self.assertEqual(e2e.returncode, 0, e2e.stdout + e2e.stderr)
        after_e2e = _snapshot()
        self.assertEqual(before, after_e2e, "e2e 不得追加/改写本仓账本（合法多一条也算被改动）")

        verify = self._run(["-m", "codist.ledger", "verify", "--full"])
        self.assertEqual(verify.returncode, 0, verify.stdout + verify.stderr)
        after_verify = _snapshot()
        self.assertEqual(before, after_verify, "ledger verify --full 前后账本必须逐字节相同")
        self.assertGreater(int(before["count"]), 0)


if __name__ == "__main__":
    unittest.main()
