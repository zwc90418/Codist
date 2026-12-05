"""AC-10 / AC-12：``codist.flow check`` 的真实 CLI 出口、JSON 形状与无副作用。"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

from codist import flow

ROOT = Path(__file__).resolve().parents[1]


def run_flow(*arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    environment = dict(
        os.environ,
        PYTHONPATH=str(ROOT / "src"),
        PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
    )
    return subprocess.run(
        [sys.executable, "-m", "codist.flow", *arguments],
        cwd=cwd or ROOT,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        check=False,
    )


@dataclass(frozen=True)
class _Issue:
    code: str
    detail: str


class _BrokenModel:
    """只用于证明 CLI 会把模型问题转成 exit 2，不冒充真实模型。"""

    TASK_BLOCKED_CODES = frozenset({"BLOCK_AUTH_REQUIRED"})

    def dead_ends(self, **kwargs):
        return (_Issue("E_FLOW_DEAD_END", "非终态 completed 没有合法出口"),)

    def ladder_issues(self, **kwargs):
        return (_Issue("E_BLOCK_CODE_INVALID", "blocked 码必须恰好 8 个"),)

    def states(self):
        return ("pending",)

    def ladder(self):
        return ()

    def tiers(self):
        return ()

    def blocked_codes(self):
        return frozenset()


class FlowCliTest(unittest.TestCase):
    def test_dead_ends_exit_zero_on_real_cli(self) -> None:
        result = run_flow("check", "--dead-ends")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("0 死路", result.stdout)

    def test_ladder_exit_zero_on_real_cli(self) -> None:
        result = run_flow("check", "--ladder")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertIn("8 个 blocked 码", result.stdout)

    def test_dead_ends_json_shape(self) -> None:
        result = run_flow("check", "--dead-ends", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["schema"], "codist/flow-check@1")
        self.assertEqual(payload["check"], "dead-ends")
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["issues"], [])

    def test_ladder_json_shape(self) -> None:
        result = run_flow("check", "--ladder", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["schema"], "codist/flow-check@1")
        self.assertEqual(payload["check"], "ladder")
        self.assertIs(payload["ok"], True)
        self.assertEqual(payload["issues"], [])
        self.assertEqual([tier["level"] for tier in payload["tiers"]], [1, 2, 3, 4])
        self.assertEqual(len(payload["blocked_codes"]), 8)
        self.assertEqual(payload["blocked_codes"], sorted(payload["blocked_codes"]))
        self.assertEqual(len(payload["task_blocked_codes"]), 7)
        self.assertNotIn("BLOCK_LEDGER_UNRECOVERABLE", payload["task_blocked_codes"])

    def test_unknown_flag_is_usage_error(self) -> None:
        for arguments in (
            ("check", "--dead-ends", "--bogus"),
            ("check", "--ladder", "--bogus"),
        ):
            with self.subTest(arguments=arguments):
                result = run_flow(*arguments)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("E_USAGE", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_selection_is_required_and_exclusive(self) -> None:
        for arguments in (
            ("check",),
            ("check", "--dead-ends", "--ladder"),
            ("nope",),
            (),
        ):
            with self.subTest(arguments=arguments):
                result = run_flow(*arguments)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("E_USAGE", result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_no_side_effects_on_disk(self) -> None:
        for arguments in (
            ("check", "--dead-ends"),
            ("check", "--ladder"),
            ("check", "--dead-ends", "--json"),
        ):
            with self.subTest(arguments=arguments), tempfile.TemporaryDirectory() as name:
                workdir = Path(name)
                result = run_flow(*arguments, cwd=workdir)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(list(workdir.iterdir()), [], "检查不得写盘")

    def test_flow_does_not_import_ledger(self) -> None:
        environment = dict(
            os.environ,
            PYTHONPATH=str(ROOT / "src"),
            PYTHONIOENCODING="utf-8",
            PYTHONDONTWRITEBYTECODE="1",
        )
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, codist.flow; print('codist.ledger' in sys.modules)",
            ],
            cwd=ROOT,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "False")


class FlowCliFailureTest(unittest.TestCase):
    def invoke(self, arguments: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = flow.main(arguments, model=_BrokenModel())
        return code, out.getvalue(), err.getvalue()

    def test_dead_ends_failure_exits_two_with_code_and_detail(self) -> None:
        code, out, err = self.invoke(["check", "--dead-ends"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("E_FLOW_DEAD_END: 非终态 completed 没有合法出口", err)
        self.assertIn("1 个问题", err)

    def test_ladder_failure_json_exits_two_and_keeps_machine_shape(self) -> None:
        code, out, err = self.invoke(["check", "--ladder", "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertIs(payload["ok"], False)
        self.assertEqual(payload["issues"][0]["code"], "E_BLOCK_CODE_INVALID")
        self.assertIn("恰好 8 个", payload["issues"][0]["detail"])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
