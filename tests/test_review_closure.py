"""AC-73 / REQ-57：p1/p2 未关闭、P3 未转欠账时收口被拒。

两半：

- ``ClosureGate`` 直接判 :func:`codist.review_debt.closure_gate` 的三态；
- ``P2OpenBlocks`` 是接缝用例：走真实 ``codist.closure`` 判定链，把下游执行器
  （``closure._run_command``）换成假的，断言未清 p1/p2 时它一次都没跑。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import closure, review_debt

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "review" / "p2-debt"
P2_OPEN = FIXTURES / "p2-open"
P2_CLOSED = FIXTURES / "p2-closed"
P3_PROSE_ONLY = FIXTURES / "p3-prose-only"
P2_MALFORMED = FIXTURES / "p2-malformed"
CLOSED_ROOT = FIXTURES / "closed"


def _item(item_id: str, severity: str, status: str) -> dict[str, str]:
    return {
        "id": item_id,
        "severity": severity,
        "status": status,
        "owner": "DRW-0019/T01",
        "due": "2026-12-31",
        "artifact": "src/codist/findings.py",
        "summary": f"{item_id} 的测试输入",
    }


def _ledger_root(directory: str, items: list[dict[str, str]]) -> Path:
    root = Path(directory) / "root"
    (root / "reviews").mkdir(parents=True)
    (root / "reviews" / "P2-DEBT.json").write_text(
        json.dumps({"schema": "codist/p2-debt@1", "items": items},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return root


class ClosureGate(unittest.TestCase):
    def test_c1_p2_open_is_rejected(self) -> None:
        findings = review_debt.closure_gate(P2_OPEN)
        self.assertEqual([item["code"] for item in findings],
                         ["E_MILESTONE_NOT_READY"])
        self.assertIn("P2-0001", findings[0]["message"])
        self.assertIn("未关闭", findings[0]["message"])

    def test_c2_p1_open_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-p1-") as directory:
            root = _ledger_root(directory, [_item("P1-0001", "p1", "open")])
            findings = review_debt.closure_gate(root)
        self.assertEqual([item["code"] for item in findings],
                         ["E_MILESTONE_NOT_READY"])
        self.assertIn("P1-0001", findings[0]["message"])

    def test_c3_p3_only_in_review_md_is_rejected(self) -> None:
        """review.md 里写了 owner/due 也不算：清单条目仍是 open。"""
        prose = (P3_PROSE_ONLY / "reviews" / "review.md").read_text(encoding="utf-8")
        self.assertIn("owner=DRW-0019/T01", prose)
        self.assertIn("due=2026-12-31", prose)
        findings = review_debt.closure_gate(P3_PROSE_ONLY)
        self.assertEqual([item["code"] for item in findings],
                         ["E_MILESTONE_NOT_READY"])
        self.assertIn("P3-0001", findings[0]["message"])
        self.assertIn("status=debt", findings[0]["message"])

    def test_c4_p3_debt_with_owner_and_due_allows_closure(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-p3debt-") as directory:
            root = _ledger_root(directory, [_item("P3-0001", "p3", "debt")])
            self.assertEqual(review_debt.closure_gate(root), [])
        # closed 夹具同时含“p2 已核销”与“p3 已转欠账”，收口门必须放行。
        self.assertEqual(review_debt.closure_gate(CLOSED_ROOT), [])
        self.assertEqual(review_debt.closure_gate(P2_CLOSED), [])

    def test_c5_closed_fixture_passes_the_real_closure_command(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = closure.main([
                "check", "--milestone", "M6", "--root", str(CLOSED_ROOT),
            ])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("缺口 0", out.getvalue())

    def test_c6_malformed_record_is_a_shape_rejection(self) -> None:
        findings = review_debt.closure_gate(P2_MALFORMED)
        self.assertTrue(findings)
        self.assertTrue(all(item["code"] == "E_REVIEW_DEBT_SHAPE"
                            for item in findings), findings)
        paths = [item["path"] for item in findings]
        self.assertIn("/items/0/owner", paths)
        self.assertIn("/items/0/due", paths)

    def test_c7_cli_reports_the_shape_code_on_stderr_first(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = closure.main([
                "check", "--milestone", "M6", "--root", str(P2_MALFORMED),
            ])
        self.assertEqual(code, 2)
        first = err.getvalue().splitlines()[0]
        self.assertTrue(first.startswith("E_REVIEW_DEBT_SHAPE"), first)

    def test_c8_missing_ledger_means_no_recorded_debt(self) -> None:
        with tempfile.TemporaryDirectory(prefix="codist-nop2-") as directory:
            self.assertEqual(review_debt.closure_gate(directory), [])
            self.assertEqual(review_debt.open_p2(directory), [])


class P2OpenBlocks(unittest.TestCase):
    """接缝：未清 p1/p2 时下游证据执行器一次都不跑。"""

    def test_c1_executor_never_runs_when_p2_is_open(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="codist-p2seam-")
        try:
            root = Path(temporary.name) / "root"
            shutil.copytree(P2_OPEN, root)
            calls: list[tuple] = []

            def fake_executor(*args, **kwargs):
                calls.append((args, kwargs))
                raise AssertionError("p2 未关闭时不应执行任何证据命令")

            with mock.patch.object(closure, "_run_command", fake_executor):
                with contextlib.redirect_stderr(io.StringIO()):
                    code = closure.main([
                        "check", "--milestone", "M6", "--root", str(root),
                    ])
            self.assertEqual(code, 2)
            self.assertEqual(calls, [])
        finally:
            temporary.cleanup()

    def test_c2_real_run_cases_seam_would_execute(self) -> None:
        """同一个 seam（``_run_cases``）在 gate 放行时确实会调执行器。"""
        ac = {"setup": [], "cases": [{
            "id": "c1", "cmd": "{python} evidence/ok.py", "expect_exit": 0,
        }]}
        seen: list[str] = []

        def fake_executor(item, root, state, cache=None):
            seen.append(str(item.get("cmd")))
            return {"actual_exit": 0, "output_sha256": "0" * 64}

        with mock.patch.object(closure, "_run_command", fake_executor):
            result = closure._run_cases(ac, ROOT, {"temporary": None, "root": None})
        self.assertEqual(result["cases"]["c1"]["actual_exit"], 0)
        self.assertEqual(seen, ["{python} evidence/ok.py"])

    def test_c3_closed_fixture_runs_its_evidence(self) -> None:
        """放行时下游执行器真的跑：closed 夹具的证据命令产出固定输出摘要。"""
        data = closure._collect(CLOSED_ROOT.resolve(), "M6", today=date(2026, 11, 19))
        self.assertEqual(data["gaps"], [])
        self.assertEqual(len(data["entries"]), 2)  # 1 任务证据 + 1 AC 证据
        self.assertTrue(all(entry["actual_exit"] == 0 for entry in data["entries"]))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
