"""CLI 负例收据：退出 2 且是指定拒绝码（DRW-0002 rev26）。

每个用例都真的起一个子进程跑图纸里的命令，按 ``returncode`` 与**独立输出**断言；
不用管道、不靠 shell 解释。T02/T05/T06/T07/T10/T12 的负例步骤直接引用本模块，
收口器按 ``cmd.split()`` 执行也能跑通。

输出面的例外（与图纸一致）：多数用例断言 **stdout 首行**码；``portability`` 的
首行是清理/冻结计数，码在后续任意行，故断言任意行 ``E_PORT_*``；W-23/W-24 的
``plan``/``milestones`` 账本错误走 **stderr**，断言 stderr 首行。
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )


class NegativeCliTest(unittest.TestCase):
    def assert_code(
        self, result: subprocess.CompletedProcess[str], code: str, *, stdout: bool = True
    ) -> None:
        text = result.stdout if stdout else result.stderr
        lines = text.splitlines()
        self.assertEqual(result.returncode, 2, text + result.stderr)
        self.assertTrue(lines, "拒绝必须给出首行，不能只有退出码")
        first = lines[0]
        self.assertTrue(
            first == code or first.startswith(f"{code} ") or first.startswith(f"{code}:"),
            f"首行必须是 {code}，实际 {first!r}",
        )

    # ---------------------------------------------------------------- scope_drift
    def test_scope_drift_other_task_path_is_coded(self) -> None:
        self.assert_code(
            cli(
                "-m", "codist.scope_drift", "check",
                "--diff", "tests/fixtures/scope-drift/import-only.diff",
                "--drawing", "drawings/DRW-0002.md", "--task", "T10",
            ),
            "E_SCOPE_DRIFT",
        )

    def test_scope_drift_illegal_writes_is_coded(self) -> None:
        self.assert_code(
            cli(
                "-m", "codist.scope_drift", "check",
                "--diff", "tests/fixtures/scope-drift/owned.diff",
                "--drawing", "tests/fixtures/owners/illegal-writes.md",
                "--task", "T02",
                "--baseline", "tests/fixtures/owners/head.txt",
            ),
            "E_SCOPE_DECL_INVALID",
        )

    # ---------------------------------------------------------------- prd_revision
    def test_prd_revision_stale_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.prd_revision", "scan",
                "--root", "tests/fixtures/prd-revision/stale"),
            "E_PRD_HASH_MISMATCH",
        )

    def test_prd_revision_early_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.prd_revision", "scan",
                "--root", "tests/fixtures/prd-revision/early"),
            "E_MILESTONE_NOT_READY",
        )

    def test_prd_revision_unknown_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.prd_revision", "scan",
                "--root", "tests/fixtures/prd-revision/unknown"),
            "E_MILESTONE_UNKNOWN",
        )

    # ---------------------------------------------------------------- portability
    def test_portability_leaky_is_coded(self) -> None:
        result = cli(
            "-m", "codist.portability", "check",
            "--paths-from", "tests/fixtures/portability/tracked-leaky.txt",
            "--root", "tests/fixtures/portability/leaky",
        )
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertTrue(
            any(line.startswith("E_PORT_") for line in lines),
            f"必须点名 E_PORT_*，实际 {lines[:3]!r}",
        )

    # ---------------------------------------------------------------- drawing relations
    def test_step_uses_later_entrypoint_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.drawing", "check", "--stage", "list",
                "tests/fixtures/relations/step-uses-later-entrypoint.md"),
            "E_STEP_USES_LATER_ENTRYPOINT",
        )

    def test_baseline_without_mustnot_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.drawing", "check", "--stage", "list",
                "tests/fixtures/relations/baseline-without-mustnot.md"),
            "E_BASELINE_MUST_NOT",
        )

    def test_milestone_not_ready_is_coded(self) -> None:
        self.assert_code(
            cli("-m", "codist.drawing", "check",
                "tests/fixtures/relations/milestone-not-ready.md"),
            "E_MILESTONE_NOT_READY",
        )

    # ---------------------------------------------------------------- ledger_core edges
    def test_plan_check_missing_segment_is_coded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            shutil.copytree(ROOT / "tests/fixtures/stale-plan", root)
            (root / "ledger/current.jsonl").unlink()
            self.assert_code(
                cli("-m", "codist.plan", "--check", "--root", str(root)),
                "E_SEGMENT_TAMPERED",
                stdout=False,
            )

    def test_milestones_check_tampered_chain_is_coded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            shutil.copytree(ROOT / "tests/fixtures/audit/stale-prd", root)
            path = root / "ledger/current.jsonl"
            lines = path.read_text(encoding="utf-8").splitlines()
            event = json.loads(lines[0])
            event["hash"] = "0" * 64
            lines[0] = json.dumps(
                event, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            )
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            self.assert_code(
                cli("-m", "codist.milestones", "check", "--root", str(root)),
                "E_SEGMENT_TAMPERED",
                stdout=False,
            )

    # ---------------------------------------------------------------- clean install
    def test_install_clean_env_has_no_skips(self) -> None:
        result = cli("-m", "unittest", "-v", "tests.test_install_clean_env")
        out = (result.stderr or "") + (result.stdout or "")
        self.assertEqual(result.returncode, 0, out)
        self.assertNotIn("FAILED", out)
        self.assertNotIn("ERROR", out)
        self.assertNotIn("skipped", out, "干净安装用例被跳过：结论只能是未证明")
        lines = out.splitlines()
        for name in (
            "test_editable_install_then_plan_write_and_check",
            "test_plan_check_is_green",
        ):
            self.assertTrue(
                any(name in line and line.rstrip().endswith("ok") for line in lines),
                f"{name} 必须单独以 ... ok 收尾，实际输出没有这一行",
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
