"""DRW-0003/T07 D-01：收口链路的四阶段 e2e（真子进程，隔离夹具 root）。

四阶段：有缺口 ``confirm`` 退 2 且不写事件；补齐后退 0 并恰好写一条
``milestone.closed``；``check`` 退 0 且事件是权威；再 ``confirm`` 幂等退 0、事件数不变。

**为什么用夹具 root，而不是复制本仓**：旧版把整仓复制到临时目录、截断账本再跑
``closure``，而复制出来的仓里 closure 的 M1 证据又包含整仓 ``unittest discover``，
于是本测试被它自己间接调用（递归）——单次跑 20 分钟以上，收口执行器只能靠
"名字匹配跳过 + 30s 超时"兜住。那既贵又假：跳过的命令在证据里还记成通过。
本测试要证明的是**四阶段契约**，不是"大仓能跑多慢"，所以用
``tests.test_milestone_close.build_root`` 的纯夹具（PRD / plan / 图纸 / manual 记录
都在临时目录里），每个阶段都是真的 ``python -m codist.closure`` 子进程。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import ledger_store

from tests.test_milestone_close import build_root, events

ROOT = Path(__file__).resolve().parents[1]
MILESTONE = "M1"
STAGE_TIMEOUT = 120


def _run(root: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "codist.closure", *args, "--root", str(root)],
        cwd=str(ROOT), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=STAGE_TIMEOUT, check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return f"exit={result.returncode}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"


class ContractClosureE2ETest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = build_root(self._tmp.name)
        self.ledger = ledger_store.Ledger(self.root).path
        self.addCleanup(lambda: self.assertFalse(
            events(self.root) and len(events(self.root)) > 1,
            "四阶段最多写一条 milestone.closed",
        ))

    def test_four_stage_contract_chain(self) -> None:
        manual = self.root / "dispatch" / MILESTONE / "manual.jsonl"
        manual_before = manual.read_bytes()
        records = manual_before.splitlines(keepends=True)
        target = next(
            (index for index, line in enumerate(records)
             if json.loads(line).get("ac_id") == "AC-04"),
            None,
        )
        self.assertIsNotNone(target, "夹具 manual.jsonl 里没有 AC-04 记录")
        manual.write_bytes(b"".join(records[:target] + records[target + 1:]))

        # 阶段 (a)：有缺口 → confirm 退 2，点名 AC-04，不写事件。
        failed = _run(self.root, "confirm", "--milestone", MILESTONE, "--json")
        self.assertEqual(failed.returncode, 2, _detail(failed))
        failed_data = json.loads(failed.stdout)
        self.assertTrue(failed_data["gaps"], "缺 manual 记录必须报缺口")
        self.assertIn("AC-04", json.dumps(failed_data["gaps"], ensure_ascii=False))
        self.assertEqual(events(self.root), [], "有缺口 confirm 不得写事件")

        # 阶段 (b)：恢复记录 → confirm 退 0，恰好写一条 milestone.closed。
        manual.write_bytes(manual_before)
        written = _run(self.root, "confirm", "--milestone", MILESTONE, "--json")
        self.assertEqual(written.returncode, 0, _detail(written))
        written_data = json.loads(written.stdout)
        self.assertTrue(written_data["ok"], written_data.get("gaps"))
        self.assertTrue(written_data["appended"], "首次 confirm 必须追加事件")
        after_write = events(self.root)
        self.assertEqual(len(after_write), 1)
        closed = after_write[0]
        self.assertEqual(closed["type"], "milestone.closed")
        self.assertEqual(closed["payload"]["milestone_id"], MILESTONE)
        self.assertEqual(closed["actor"], {"role": "validator", "id": "codist.closure"})

        # 阶段 (c)：check 退 0，事件是权威、投影可读。
        checked = _run(self.root, "check", "--milestone", MILESTONE, "--json")
        self.assertEqual(checked.returncode, 0, _detail(checked))
        checked_data = json.loads(checked.stdout)
        self.assertTrue(checked_data["ok"], checked_data.get("gaps"))
        self.assertTrue(checked_data["closed"])
        self.assertEqual(checked_data["gaps"], [])
        self.assertEqual(len(events(self.root)), 1)

        # 阶段 (d)：再 confirm 幂等退 0，事件数不变。
        again = _run(self.root, "confirm", "--milestone", MILESTONE, "--json")
        self.assertEqual(again.returncode, 0, _detail(again))
        again_data = json.loads(again.stdout)
        self.assertTrue(again_data["ok"], again_data.get("gaps"))
        self.assertTrue(again_data["idempotent"], "重复 confirm 必须报幂等")
        self.assertFalse(again_data["appended"], "重复 confirm 不得追加")
        self.assertEqual(len(events(self.root)), 1)

        projection = json.loads(
            (self.root / "docs" / "closure" / f"{MILESTONE}.json").read_text(encoding="utf-8"))
        self.assertEqual(projection["status"], "closed")
        self.assertEqual(projection["ledger_seq"], closed["seq"])
        self.assertEqual(projection["evidence_digest"], closed["payload"]["evidence_digest"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
