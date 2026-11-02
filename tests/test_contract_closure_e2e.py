"""DRW-0003/T07 D-01：收口链路的四阶段 e2e（隔离副本，不碰本仓账本）。

链路：把仓库复制到临时目录 → 把账本当前段截到 M1 收口前（seq 74）
→ 删掉 ``ledger/HEAD.json`` 后跑 ``codist.ledger recover`` 重建缓存 → 依次跑：

1. 删一条 M1 manual 记录 → ``confirm --milestone M1`` 退 2，事件数不变；
2. 恢复记录 → ``confirm`` 退 0，恰好写一条 ``milestone.closed``；
3. ``check`` 退 0；
4. 再 ``confirm`` 幂等退 0，事件数不变。

四条断言都只读副本账本；真仓库账本的当前段在测试前后逐字节比对。

**为什么在 ``discover`` 下 skip**：本测试会复制仓库并在副本里跑 closure，而 closure
自己的 M1 证据包含 ``{python} -m unittest discover -s tests -t .``。若本测试在
discover 下执行，就会递归跑 closure；单条证据命令有 600s 上限，递归必然超时。
C-03 用显式模块路径调用（``unittest tests.test_contract_closure_e2e``），本测试只在
那条路径运行；``CODIST_CLOSURE_E2E=1`` 再兜住“副本 closure 证据直接调模块”的嵌套。

**副本里两处自洽修正**（只改临时副本，不改本仓）：

- ``docs/PROGRESS.md`` 是账本派生生成物；截断账本后先在副本里 ``plan --write``，
  否则 ``plan --check`` 证据会因“生成物落后于账本”报 2。
- ``tests/test_closed_milestones.py::RealRepositoryTest`` 断言“真仓库 M1 已收口”；
  副本模拟的正是 M1 收口前，所以副本里给该类加 skip。它测的是真仓库消费者事实，
  不是本 e2e 的收口契约。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import ledger_store

ROOT = Path(__file__).resolve().parents[1]
MILESTONE = "M1"
TRUNCATE_TO = 74
GUARD = "CODIST_CLOSURE_E2E"
COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".lock")
STAGE_TIMEOUT = 900
FIXTURE_TIMEOUT = 300


def _events(root: Path) -> list[dict]:
    """副本账本事件（``Ledger.events`` 只读，不取写锁）。"""
    return ledger_store.Ledger(root).events()


def _run(root: Path, *args: str, timeout: int = STAGE_TIMEOUT) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((root / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env[GUARD] = "1"
    return subprocess.run(
        [sys.executable, *args], cwd=str(root), env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=False,
    )


def _detail(result: subprocess.CompletedProcess) -> str:
    return (f"exit={result.returncode}\nstdout:\n{result.stdout}\n"
            f"stderr:\n{result.stderr}")


def _closed_events(events: list[dict]) -> list[dict]:
    return [
        event for event in events
        if event.get("type") == "milestone.closed"
        and (event.get("payload") or {}).get("milestone_id") == MILESTONE
    ]


@unittest.skipIf(
    "discover" in sys.argv,
    "e2e 会复制仓库并在副本里跑 closure；closure 的 M1 证据包含 unittest discover，"
    "在 discover 下执行会递归并把 600s 证据命令拖超时。由 C-03 显式调用模块运行。",
)
class ContractClosureE2ETest(unittest.TestCase):
    def test_four_stage_contract_chain_on_truncated_copy(self) -> None:
        if os.environ.get(GUARD) == "1":
            self.skipTest("嵌套的 closure e2e（副本 closure 证据又调到了本测试）")

        real_ledger = ledger_store.Ledger(ROOT).path
        real_before = real_ledger.read_bytes()
        # codex P2：失败/超时/清理异常也要检查真账本，不只成功路径。
        self.addCleanup(lambda: self.assertEqual(
            real_ledger.read_bytes(), real_before, "e2e 不得改写本仓账本当前段"))

        with tempfile.TemporaryDirectory(prefix="codist-t07-e2e-") as name:
            copy = Path(name) / "root"
            shutil.copytree(ROOT, copy, ignore=COPY_IGNORE)
            self._prepare_before_m1_close(copy)

            # 阶段 (a)：有缺口 → confirm 退 2，不写事件。
            manual = copy / "dispatch" / MILESTONE / "manual.jsonl"
            manual_before = manual.read_bytes()
            records = manual_before.splitlines(keepends=True)
            target = next(
                (index for index, line in enumerate(records)
                 if json.loads(line).get("ac_id") == "AC-05"),
                None,
            )
            self.assertIsNotNone(target, "副本 manual.jsonl 里没有 AC-05 记录")
            manual.write_bytes(b"".join(records[:target] + records[target + 1:]))
            before = _events(copy)
            self.assertEqual(len(before), TRUNCATE_TO)
            self.assertEqual(_closed_events(before), [])

            failed = _run(copy, "-m", "codist.closure", "confirm",
                          "--milestone", MILESTONE, "--json")
            self.assertEqual(failed.returncode, 2, _detail(failed))
            failed_data = json.loads(failed.stdout)
            self.assertTrue(failed_data["gaps"], "缺 manual 记录必须报缺口")
            self.assertIn("AC-05", json.dumps(failed_data["gaps"], ensure_ascii=False))
            self.assertEqual(len(_events(copy)), TRUNCATE_TO, "有缺口 confirm 不得写事件")
            self.assertEqual(_closed_events(_events(copy)), [])

            # 阶段 (b)：恢复记录 → confirm 退 0，恰好写一条 milestone.closed。
            manual.write_bytes(manual_before)
            written = _run(copy, "-m", "codist.closure", "confirm",
                           "--milestone", MILESTONE, "--json")
            self.assertEqual(written.returncode, 0, _detail(written))
            written_data = json.loads(written.stdout)
            self.assertTrue(written_data["ok"], written_data.get("gaps"))
            self.assertTrue(written_data["appended"], "首次 confirm 必须追加事件")
            after_write = _events(copy)
            self.assertEqual(len(after_write), TRUNCATE_TO + 1)
            closed = _closed_events(after_write)
            self.assertEqual(len(closed), 1)
            self.assertEqual(closed[0]["seq"], TRUNCATE_TO + 1)
            self.assertEqual(
                closed[0]["actor"], {"role": "validator", "id": "codist.closure"})

            # 阶段 (c)：check 退 0，事件是权威、投影可读。
            checked = _run(copy, "-m", "codist.closure", "check",
                           "--milestone", MILESTONE, "--json")
            self.assertEqual(checked.returncode, 0, _detail(checked))
            checked_data = json.loads(checked.stdout)
            self.assertTrue(checked_data["ok"], checked_data.get("gaps"))
            self.assertTrue(checked_data["closed"])
            self.assertEqual(checked_data["gaps"], [])
            self.assertEqual(len(_events(copy)), TRUNCATE_TO + 1)

            # 阶段 (d)：再 confirm 幂等退 0，事件数不变。
            again = _run(copy, "-m", "codist.closure", "confirm",
                         "--milestone", MILESTONE, "--json")
            self.assertEqual(again.returncode, 0, _detail(again))
            again_data = json.loads(again.stdout)
            self.assertTrue(again_data["ok"], again_data.get("gaps"))
            self.assertTrue(again_data["idempotent"], "重复 confirm 必须报幂等")
            self.assertFalse(again_data["appended"], "重复 confirm 不得追加")
            self.assertEqual(len(_events(copy)), TRUNCATE_TO + 1)
            self.assertEqual(len(_closed_events(_events(copy))), 1)

        # 真仓库账本逐字节未被测试触碰。
        self.assertEqual(real_ledger.read_bytes(), real_before,
                         "e2e 不得改写本仓账本当前段")

    def _prepare_before_m1_close(self, copy: Path) -> None:
        ledger = ledger_store.Ledger(copy)
        current = ledger.path
        lines = current.read_bytes().splitlines(keepends=True)
        self.assertGreater(len(lines), TRUNCATE_TO)
        self.assertIn(b"\n", lines[TRUNCATE_TO - 1], "账本行必须保留换行")
        boundary = json.loads(lines[TRUNCATE_TO])
        self.assertEqual(
            (boundary.get("type"),
             (boundary.get("payload") or {}).get("milestone_id")),
            ("milestone.closed", MILESTONE),
            f"第 {TRUNCATE_TO + 1} 条不是 M1 收口事件；截断点会切错",
        )
        current.write_bytes(b"".join(lines[:TRUNCATE_TO]))

        # HEAD 指向截断前的链尾，不删会先被 recover 拒为 E_SEGMENT_TAMPERED。
        ledger.head_path.unlink(missing_ok=True)
        recovered = _run(copy, "-m", "codist.ledger", "recover",
                         timeout=FIXTURE_TIMEOUT)
        self.assertEqual(recovered.returncode, 0, _detail(recovered))
        self.assertEqual(len(_events(copy)), TRUNCATE_TO)

        # 生成物跟账本走（否则副本里的 plan --check 证据会退 2）。
        planned = _run(copy, "-m", "codist.plan", "--write", timeout=FIXTURE_TIMEOUT)
        self.assertEqual(planned.returncode, 0, _detail(planned))

        # 真仓库消费者断言在“M1 收口前”的副本里不适用；只在这个临时副本里 skip。
        consumer = copy / "tests" / "test_closed_milestones.py"
        text = consumer.read_text(encoding="utf-8")
        needle = "class RealRepositoryTest(unittest.TestCase):"
        self.assertIn(needle, text, "test_closed_milestones.py 结构变了，e2e 需要重新适配")
        consumer.write_text(
            text.replace(
                needle,
                "@unittest.skip(\"e2e 副本把账本截到 M1 收口前；真仓库消费者断言不适用\")\n"
                + needle,
            ),
            encoding="utf-8",
            newline="\n",
        )
        checked = _run(copy, "-m", "codist.plan", "--check", timeout=FIXTURE_TIMEOUT)
        self.assertEqual(checked.returncode, 0, _detail(checked))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
