"""AC-42 / AC-43 的机器半：进度报告逐字节复算与纯表格形状（REQ-33）。

- ``ProgressReport``：同一输入两次生成逐字节相同，``--check`` 与文件逐字节一致；
- ``ReportShape``：报告只有 markdown 表格、没有代码围栏、六档状态都出现；
- ``StaleReport``：合法编码但内容过期（账本事实变了）必须被拒；
- ``CodeFenceProbe``：BOM / 代码围栏在派生之前就被拒，不给“未过期”放行。

人工判定（AC-43）在 ``dispatch/M6/manual.jsonl``，本文件不冒充。
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from codist import plan, plan_inputs, plan_model
from codist.ledger_store import Ledger
from codist.plan_inputs import derive
from codist.plan_render import render

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "plan"
SIX_STATES = ("需求未决", "需求明确", "PRD 已注册", "图纸已注册", "当前实施图纸", "当前任务")

DRAWING = {
    "schema": "codist/drawing@1",
    "drawing_id": "DRW-9002",
    "revision": 1,
    "milestone": "M1",
    "entry": "T01",
    "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
    "tasks": [
        {
            "task_id": "T01",
            "title": "夹具任务",
            "kind": "build",
            "depends_on": [],
            "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "deliverables": [{"id": "D-01"}],
            "expected": [{"id": "X-01"}],
        }
    ],
}


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = plan.main(argv)
    return code, out.getvalue(), err.getvalue()


class _CopyCase(unittest.TestCase):
    def copy_fixture(self, name: str) -> Path:
        source = FIXTURES / name
        self.assertTrue(source.is_dir(), f"夹具缺失：{source}")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "repo"
        shutil.copytree(source, root)
        return root

    def ledger_path(self, root: Path) -> Path:
        # 段的落点由账本读取面的 ``Ledger.path`` 给，不在测试里硬编文件名。
        return Ledger(root).path

    def append_event(self, root: Path, event: dict) -> None:
        path = self.ledger_path(root)
        text = path.read_text(encoding="utf-8")
        path.write_text(
            text + json.dumps(event, ensure_ascii=False) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    def add_drawing(self, root: Path) -> None:
        body = json.dumps(DRAWING, ensure_ascii=False, indent=2)
        path = root / "drawings" / "DRW-9002.md"
        path.write_text(
            f"# 夹具图\n\n```codist-drawing\n{body}\n```\n",
            encoding="utf-8",
            newline="\n",
        )
        self.append_event(root, {
            "seq": 2,
            "type": "drawing.validated",
            "payload": {"drawing_id": "DRW-9002", "revision": 1},
        })


class PlanInputsTest(unittest.TestCase):
    def test_derive_loads_in_order_then_folds(self):
        inputs = Mock(wraps=plan_inputs)
        root = FIXTURES / "clean"
        expected = derive(root)
        self.assertIs(plan_inputs.fold, plan_model.fold)
        with patch.multiple(
            plan_inputs, load_prd=inputs.load_prd, load_drawings=inputs.load_drawings,
            load_events=inputs.load_events, load_editorial=inputs.load_editorial, fold=inputs.fold,
        ):
            self.assertEqual(derive(root), expected)
        self.assertEqual([entry[0] for entry in inputs.mock_calls],
                         ["load_prd", "load_drawings", "load_events", "load_editorial", "fold"])


class ProgressReport(_CopyCase):
    """AC-42：同一输入两次生成逐字节相同；--check 与文件逐字节一致。"""

    def test_c1_render_is_byte_identical_twice(self) -> None:
        root = FIXTURES / "clean"
        first = render(derive(root)).encode("utf-8")
        second = render(derive(root)).encode("utf-8")
        self.assertEqual(first, second)
        self.assertEqual(first, (root / "docs" / "PROGRESS.md").read_bytes())

    def test_c2_cli_check_passes_on_the_clean_fixture(self) -> None:
        code, out, err = _run(["--check", "--root", str(FIXTURES / "clean")])
        self.assertEqual(code, 0, err)
        self.assertIn("与派生结果一致", out)

    def test_c3_write_then_check_round_trips(self) -> None:
        root = self.copy_fixture("clean")
        (root / "docs" / "PROGRESS.md").unlink()
        self.assertEqual(_run(["--check", "--root", str(root)])[0], 2)
        self.assertEqual(_run(["--write", "--root", str(root)])[0], 0)
        self.assertEqual(_run(["--check", "--root", str(root)])[0], 0)

    def test_c4_check_does_not_rewrite_the_report(self) -> None:
        root = self.copy_fixture("clean")
        target = root / "docs" / "PROGRESS.md"
        before = target.read_bytes()
        self.assertEqual(_run(["--check", "--root", str(root)])[0], 0)
        self.assertEqual(target.read_bytes(), before, "--check 不得写 PROGRESS.md")

    def test_c5_two_stdout_runs_are_identical(self) -> None:
        first = _run(["--stdout", "--root", str(FIXTURES / "clean")])[1]
        second = _run(["--stdout", "--root", str(FIXTURES / "clean")])[1]
        self.assertEqual(first, second)

    def test_c5b_stdout_is_the_same_bytes_as_the_written_file(self) -> None:
        """``--stdout`` 必须是原始字节：Windows 文本模式会把 LF 翻成 CRLF。"""
        environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"),
                           PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        done = subprocess.run(
            [sys.executable, "-m", "codist.plan", "--stdout",
             "--root", str(FIXTURES / "clean")],
            cwd=ROOT, env=environment, capture_output=True, timeout=120, check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            done.stdout, (FIXTURES / "clean" / "docs" / "PROGRESS.md").read_bytes()
        )
        self.assertNotIn(b"\r\n", done.stdout)

    def test_c6_generator_does_not_read_the_wall_clock(self) -> None:
        for name in ("plan.py", "plan_inputs.py", "plan_model.py", "plan_render.py"):
            source = (ROOT / "src" / "codist" / name).read_text(encoding="utf-8")
            with self.subTest(module=name):
                self.assertNotIn("import datetime", source)
                self.assertNotIn("from datetime", source)
                self.assertNotIn("time.time", source)
                self.assertNotIn("datetime.now", source)


class ReportShape(_CopyCase):
    """AC-43 机器半：纯 markdown 表格、无代码围栏、六档状态齐全。"""

    def test_c1_render_has_no_code_fence(self) -> None:
        self.assertNotIn("```", render(derive(FIXTURES / "clean")))

    def test_c2_all_six_states_appear(self) -> None:
        text = render(derive(FIXTURES / "clean"))
        for state in SIX_STATES:
            with self.subTest(state=state):
                self.assertIn(state, text)

    def test_c3_report_is_made_of_tables(self) -> None:
        text = render(derive(FIXTURES / "clean"))
        for header in ("| 里程碑 |", "| 需求 |", "| 图纸 |", "| 任务 |", "| 状态 | 判据 |"):
            with self.subTest(header=header):
                self.assertIn(header, text)

    def test_c4_generated_fixture_has_no_fence(self) -> None:
        raw = (FIXTURES / "clean" / "docs" / "PROGRESS.md").read_bytes()
        self.assertFalse(raw.startswith(plan.BOM))
        self.assertNotIn(plan.FENCE, raw.decode("utf-8"))

    def test_c5_fenced_report_is_rejected_by_the_cli(self) -> None:
        code, _, err = _run(["--check", "--root", str(FIXTURES / "fence")])
        self.assertEqual(code, 2)
        first = err.splitlines()[0]
        self.assertTrue(first.startswith("E_PROGRESS_STALE:"), first)
        self.assertIn("代码围栏", first)


class StaleReport(_CopyCase):
    """AC-42 的过期半边：合法编码但内容过期必须被拒（逐字节）。"""

    def test_c1_changed_ledger_facts_make_the_report_stale(self) -> None:
        root = self.copy_fixture("clean")
        self.add_drawing(root)
        code, _, err = _run(["--check", "--root", str(root)])
        self.assertEqual(code, 2)
        self.assertTrue(err.splitlines()[0].startswith("E_PROGRESS_STALE:"), err)
        self.assertEqual(derive(root)["current_task"], "T01")

    def test_c2_one_extra_byte_is_already_stale(self) -> None:
        root = self.copy_fixture("clean")
        target = root / "docs" / "PROGRESS.md"
        target.write_bytes(target.read_bytes() + b"\n")
        code, _, err = _run(["--check", "--root", str(root)])
        self.assertEqual(code, 2)
        self.assertIn("E_PROGRESS_STALE", err.splitlines()[0])

    def test_c3_check_progress_api_reports_ok_and_stale(self) -> None:
        root = FIXTURES / "clean"
        expected = render(derive(root))
        self.assertEqual(plan.check_progress(root, expected).state, "OK")
        stale = plan.check_progress(root, expected + "多一行\n")
        self.assertEqual(stale.state, "STALE")
        self.assertEqual(stale.code, "E_PROGRESS_STALE")

    def test_c4_write_after_a_fact_change_makes_it_green_again(self) -> None:
        root = self.copy_fixture("clean")
        self.add_drawing(root)
        self.assertEqual(_run(["--check", "--root", str(root)])[0], 2)
        self.assertEqual(_run(["--write", "--root", str(root)])[0], 0)
        self.assertEqual(_run(["--check", "--root", str(root)])[0], 0)


class CodeFenceProbe(_CopyCase):
    """编码 / 围栏在派生之前就被拒：不需要 PRD 与账本也能判。"""

    def test_c1_fence_is_rejected_without_any_input(self) -> None:
        root = FIXTURES / "fence"
        self.assertFalse((root / "prd").exists(), "这组夹具故意没有 PRD/账本")
        code, _, err = _run(["--check", "--root", str(root)])
        self.assertEqual(code, 2, "围栏必须先于输入校验被拒")
        self.assertTrue(err.splitlines()[0].startswith("E_PROGRESS_STALE:"), err)

    def test_c2_bom_is_rejected_with_e_doc_bom(self) -> None:
        root = FIXTURES / "bom"
        self.assertTrue((root / "docs" / "PROGRESS.md").read_bytes().startswith(plan.BOM))
        code, _, err = _run(["--check", "--root", str(root)])
        self.assertEqual(code, 2)
        first = err.splitlines()[0]
        self.assertTrue(first.startswith("E_DOC_BOM:"), first)

    def test_c3_bom_state_is_reported_by_the_api(self) -> None:
        status = plan.check_progress(FIXTURES / "bom")
        self.assertEqual(status.state, "BOM")
        self.assertEqual(status.code, "E_DOC_BOM")

    def test_c4_invalid_utf8_is_an_encoding_rejection(self) -> None:
        root = self.copy_fixture("clean")
        (root / "docs" / "PROGRESS.md").write_bytes(b"\xff\xfe\x00not utf-8")
        status = plan.check_progress(root)
        self.assertEqual(status.state, "BOM")
        self.assertEqual(status.code, "E_DOC_BOM")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
