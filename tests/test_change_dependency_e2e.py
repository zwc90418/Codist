"""T06 收据：DRW-0012 的入口 e2e 与离线集成链（REQ-34/35/36/38/40）。

C-01 集成链（冻结 → scope → 跨图 → amend → skip/resume）在临时根里跑完整；
C-02..C-06 真跑 ``{python} -m codist.drawing`` 的五个入口命令——夹具先复制到临时根，
不把静态夹具当可变工作区。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch

from codist import clock, drawing
from codist.ledger_store import Ledger

from tests import change_support as support

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
CANDIDATE = ROOT / "dispatch" / "M3" / "B1b" / "DRW-0012.candidate.md"


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "codist.drawing", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class EntryE2ETest(unittest.TestCase):
    """C-02..C-06：五个入口命令的 e2e（复制夹具后真跑 CLI）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def copy(self, name: str) -> Path:
        destination = self.root / name
        shutil.copytree(FIXTURES / name, destination)
        return destination

    def test_amend_repair_e2e(self) -> None:
        root = self.copy("amend-cycle")
        path = root / "drawings" / "DRW-9002.md"
        result = run_cli("amend", str(path), "--reason", "repair", "--of", "1",
                         "--root", str(root))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((root / "drawings" / "DRW-9002.rev2.json").is_file())
        self.assertTrue((root / "drawings" / "DRW-9002.rev1.json").is_file())
        payloads = [
            event["payload"]
            for event in Ledger(root).verified_events()
            if event["type"] == "drawing.validated"
        ]
        self.assertEqual([item["revision"] for item in payloads], [1, 2])
        self.assertEqual(payloads[1]["reason"], "repair")

    def test_amend_scope_e2e(self) -> None:
        root = self.copy("scope-change")
        path = root / "drawings" / "DRW-9004.md"
        result = run_cli("amend", str(path), "--reason", "scope", "--of", "1",
                         "--root", str(root))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = [
            event["payload"]
            for event in Ledger(root).verified_events()
            if event["type"] == "drawing.validated"
            and event["payload"].get("reason") == "scope"
        ][0]
        self.assertEqual([entry["ref"] for entry in payload["scope_change"]["removed_refs"]],
                         ["AC-02", "REQ-02"])

    def test_check_list_e2e(self) -> None:
        self.assertTrue(CANDIDATE.is_file(), "DRW-0012 的候选稿必须还在")
        result = run_cli("check", "--stage", "list",
                         "dispatch/M3/B1b/DRW-0012.candidate.md", "--root", ".")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_close_e2e(self) -> None:
        root = self.copy("close-cycle")
        result = run_cli(
            "close", str(root / "drawings" / "DRW-9001.md"),
            "--reason", "e2e", "--capability-ref", "e2e", "--root", str(root),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("drawing.closed", result.stdout)

    def test_reopen_e2e(self) -> None:
        root = self.copy("close-cycle")
        closed = run_cli(
            "close", str(root / "drawings" / "DRW-9001.md"),
            "--reason", "e2e", "--capability-ref", "e2e", "--root", str(root),
        )
        self.assertEqual(closed.returncode, 0, closed.stdout + closed.stderr)
        result = run_cli(
            "reopen", str(root / "drawings" / "DRW-9001.md"),
            "--reason", "e2e", "--approved-by", "operator",
            "--capability-ref", "e2e", "--scope", "T01", "--root", str(root),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("drawing.reopened", result.stdout)

    def test_negative_e2e_exit_two(self) -> None:
        root = self.copy("amend-cycle/bad-out-of-scope")
        result = run_cli(
            "amend", str(root / "drawings" / "DRW-9002.md"),
            "--reason", "repair", "--of", "1", "--root", str(root),
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("E_AMEND_OUT_OF_SCOPE", result.stdout)


class IntegrationChainTest(unittest.TestCase):
    """C-01：冻结 → scope → 跨图 → amend → skip/resume 的离线集成链。"""

    def test_chain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 1. 冻结：rev1 一个任务，T01 已受理。
            rev1 = support.build_root(root, drawing_id="DRW-9002")
            support.mark_accepted(root, "DRW-9002", "T01")
            # 2. 跨图：同里程碑注册第二张图。
            prd = support.tiny_prd()
            support.register(root, support.foreign_block(prd, "DRW-9005"))
            # 3. amend：新增 repair 任务，跨图依赖第二张图的 T01。
            candidate = support.repair_candidate(rev1, task_id="T02")
            for task in candidate["tasks"]:
                if task["task_id"] == "T02":
                    task["depends_on"] = ["T01", "DRW-9005/T01"]
            path = support.write_candidate(root, support.resign(candidate))
            instant = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)
            with patch.object(clock, "utc_now", return_value=instant):
                findings = drawing.amend_file(path, reason="repair", of=1, root=root, today=instant.astimezone().date())
            self.assertEqual(findings, [])
            self.assertTrue((root / "drawings" / "DRW-9002.rev2.json").is_file())
            # 4. 冻结拒绝：rev3 删掉已受理的 T01（T02 改成无依赖的入口）。
            blocked = support.repair_candidate(rev1, task_id="T02")
            blocked["revision"] = 3
            blocked["tasks"] = [task for task in blocked["tasks"] if task["task_id"] != "T01"]
            blocked["entry"] = "T02"
            blocked = support.resign(blocked)
            findings = drawing.check_file(
                support.write_candidate(root, blocked), root=root,
                today=date(2026, 11, 19),
            )
            self.assertIn("E_REVISION_DROPS_ACCEPTED", codes(findings))
            self.assertFalse((root / "drawings" / "DRW-9002.rev3.json").exists())
            # 5. skip/resume：第二张图的 T01 deferred → 依赖它的 T02 被拒；resume 后放行。
            support.mark_skipped(root, "DRW-9005", "T01", kind="deferred")
            current = support.repair_candidate(rev1, task_id="T02")
            for task in current["tasks"]:
                if task["task_id"] == "T02":
                    task["depends_on"] = ["T01", "DRW-9005/T01"]
            current = support.resign(current)
            findings = drawing.check_file(
                support.write_candidate(root, current), root=root,
                today=date(2026, 11, 19),
            )
            self.assertIn("E_DEPEND_SKIPPED", codes(findings))
            support.mark_resumed(root, "DRW-9005", "T01")
            self.assertEqual(
                drawing.check_file(support.write_candidate(root, current), root=root, today=date(2026, 11, 19)), []
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
