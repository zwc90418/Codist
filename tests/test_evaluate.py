"""AC-87 / REQ-68：评估器（DRW-0013 T03–T06）。

- 同一输入连跑两次，输出逐字节相同；
- 机器项全绿时，一条该合并的重复 REQ 仍进 ``review.pending[]`` 并被点名；
- 评估器跑完后 PRD、图纸与账本一字未变（只读）；
- 输出是确定性 JSON：键排序、无时间戳、LF、UTF-8 无 BOM、无机器路径；
- 入口退出码：0 报告 / 2 输入坏 / 3 用法。
"""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from codist.evaluate import InputError, main, machine_pass_rate, report_json, run_chain

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures"
EVALUATE = FIXTURES / "evaluate"


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _snapshot(root: Path) -> dict[str, str]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes().hex()
        for path in sorted(root.rglob("*")) if path.is_file()
    }


class DeterminismTest(unittest.TestCase):
    def test_same_input_twice_is_byte_identical(self) -> None:
        first = report_json(run_chain(EVALUATE))
        second = report_json(run_chain(EVALUATE))
        self.assertEqual(first.encode("utf-8"), second.encode("utf-8"))

    def test_report_is_sorted_json_without_timestamps_or_absolute_paths(self) -> None:
        report = run_chain(EVALUATE)
        text = report_json(report)
        self.assertFalse(text.startswith("\ufeff"))
        self.assertTrue(text.endswith("\n"))
        self.assertNotIn("\r\n", text)
        parsed = json.loads(text)
        self.assertEqual(parsed, report)
        self.assertEqual(
            text,
            json.dumps(parsed, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        )
        drive_f = "F" + ":"
        drive_c = "C" + ":"
        for needle in ("2026-", drive_f, drive_c, str(ROOT)):
            self.assertNotIn(needle, text)
        machine = report["machine"]
        self.assertEqual(machine["total"], 8)
        self.assertEqual(machine["passed"], 8)
        self.assertEqual(machine["failed"], 0)
        self.assertEqual(machine["pass_rate"], 1.0)

    def test_machine_pass_rate_of_empty_set_is_zero(self) -> None:
        self.assertEqual(machine_pass_rate([])["pass_rate"], 0.0)
        self.assertEqual(machine_pass_rate([{"status": "pass"}, {"status": "fail"}])["passed"], 1)


class PendingReviewTest(unittest.TestCase):
    def test_mergeable_duplicate_is_pending_while_machine_is_green(self) -> None:
        report = run_chain(EVALUATE)
        self.assertEqual(report["machine"]["failed"], 0)
        pending = report["review"]["pending"]
        near = [item for item in pending if item["kind"] == "merge_decision"]
        self.assertEqual(len(near), 1)
        self.assertIn("REQ-921", near[0]["refs"])
        self.assertIn("REQ-922", near[0]["refs"])
        self.assertIn("近似重复", near[0]["reason"])
        atomicity = [item for item in pending if item["kind"] == "atomicity"]
        self.assertEqual([item["refs"] for item in atomicity], [["REQ-923"]])

    def test_pending_is_sorted_and_does_not_depend_on_set_order(self) -> None:
        pending = run_chain(EVALUATE)["review"]["pending"]
        keys = [(item["kind"], item["id"]) for item in pending]
        self.assertEqual(keys, sorted(keys))


class ReadOnlyTest(unittest.TestCase):
    def test_run_leaves_artifacts_untouched(self) -> None:
        before = _snapshot(EVALUATE)
        run_chain(EVALUATE)
        self.assertEqual(before, _snapshot(EVALUATE))

    def test_cli_leaves_artifacts_untouched(self) -> None:
        before = _snapshot(EVALUATE)
        code, _, err = _run(["--root", str(EVALUATE), "--json"])
        self.assertEqual(code, 0, err)
        self.assertEqual(before, _snapshot(EVALUATE))


class EntrypointTest(unittest.TestCase):
    def test_ep03_clean_root_exits_zero(self) -> None:
        code, out, err = _run(["--root", str(EVALUATE), "--json"])
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["machine"]["pass_rate"], 1.0)

    def test_ep04_atomicity_and_architecture_record(self) -> None:
        root = FIXTURES / "prd-review"
        code, out, err = _run(["--root", str(root), "--record", str(root / "record.json"), "--json"])
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertTrue(report["review"]["record"])
        self.assertEqual(report["review"]["atomicity"]["candidates"][0]["conclusion"], "keep")
        self.assertEqual(report["review"]["architecture"]["verdicts"][0]["rules"], ["R2", "R5"])

    def test_ep05_hidden_capabilities_and_blind_extraction(self) -> None:
        root = FIXTURES / "hidden-review"
        code, out, err = _run(["--root", str(root), "--record", str(root / "record.json"), "--json"])
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertEqual(report["review"]["capabilities"][0]["id"], "cache")
        self.assertEqual(report["review"]["blind_extraction"]["diff"][0]["anchor"],
                         "demo/hidden#01")

    def test_ep06_arch_novice(self) -> None:
        root = FIXTURES / "arch-novice"
        code, out, err = _run(["--root", str(root), "--record", str(root / "record.json"), "--json"])
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertEqual(report["review"]["novice"]["recommendation"]["name"], "monolith")

    def test_bad_root_missing_inputs_exits_two(self) -> None:
        code, _, err = _run(["--root", str(EVALUATE / "bad"), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("输入不可用", err)

    def test_unparseable_drawing_exits_two_and_names_the_file(self) -> None:
        code, _, err = _run(["--root", str(FIXTURES / "evaluate" / "bad-drawing"), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("DRW-9999.md", err)
        self.assertIn("解析失败", err)

    def test_empty_tasks_cannot_report_one_hundred_percent(self) -> None:
        report = run_chain(FIXTURES / "evaluate" / "empty-tasks")
        checks = {item["id"]: item for item in report["machine"]["checks"]}
        self.assertEqual(checks["drawing.tasks"]["status"], "fail")
        self.assertLess(report["machine"]["pass_rate"], 1.0)
        self.assertIn("tasks 为空", checks["drawing.tasks"]["detail"])

    def test_bad_prd_review_record_exits_two(self) -> None:
        root = FIXTURES / "prd-review"
        code, _, err = _run(["--root", str(root), "--record", str(root / "bad" / "record.json"), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("输入不可用", err)

    def test_bad_hidden_record_exits_two(self) -> None:
        root = FIXTURES / "hidden-review"
        code, _, err = _run(["--root", str(root), "--record", str(root / "bad" / "record.json"), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("输入不可用", err)

    def test_bad_arch_novice_record_exits_two(self) -> None:
        root = FIXTURES / "arch-novice"
        code, _, err = _run(["--root", str(root), "--record", str(root / "bad" / "record.json"), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("输入不可用", err)

    def test_usage_error_exits_three_not_two(self) -> None:
        code, _, err = _run(["--bogus"])
        self.assertEqual(code, 3)
        self.assertIn("codist.evaluate", err)

    def test_missing_record_path_exits_two(self) -> None:
        code, _, err = _run(["--root", str(EVALUATE), "--record", str(EVALUATE / "nope.json")])
        self.assertEqual(code, 2)
        self.assertIn("输入不可用", err)

    def test_input_error_class_is_used_for_bad_inputs(self) -> None:
        with self.assertRaises(InputError):
            run_chain(EVALUATE / "bad")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
