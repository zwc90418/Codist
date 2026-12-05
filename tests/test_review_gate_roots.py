"""W-08…W-19 的负例根：缺基线时的“先退 2”不再冒充目标缺陷（DRW-0013 T04–T06）。

三个 ``bad/`` 根现在都带 ``docs/capability-baseline.json``；每条坏记录只放**一个**
目标缺陷。测试断言：

1. 根里必需输入齐全（基线存在），拒绝不是“缺输入”；
2. 具体 finding 码与路径命中目标判据；
3. 抽掉**目标判据函数**（不是整个包装函数）后，该码不再出现——证明负例确实由目标
   检查拒绝，而不是同码的另一条检查在兜底。
"""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_review, evaluate
from codist.evaluate import _load_record, _read_drawings, _read_prd, _record_findings, main

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures"

#: (夹具根, 相对记录路径, 目标码, 目标路径, 对照要抽掉的 (模块, 函数))
CASES = (
    ("prd-review", "atomicity-conclusion/record.json", "E_DECISION_INCOMPLETE",
     "/atomicity/candidates/0/conclusion", (evaluate, "review_record_atomicity")),
    ("prd-review", "atomicity-reason/record.json", "E_DECISION_INCOMPLETE",
     "/atomicity/candidates/0/reason", (evaluate, "review_record_atomicity")),
    ("prd-review", "arch-fit/record.json", "E_DECISION_INCOMPLETE",
     "/architecture/verdicts/0/rules", (evaluate, "review_record_arch_fit")),
    ("prd-review", "rejected/record.json", "E_DECISION_MISSING",
     "/architecture/verdicts/0", (evaluate, "review_record_arch_fit")),
    ("hidden-review", "record.json", "E_DELIVERABLE_NO_REQ",
     "/capabilities/0", (evaluate, "review_record_capabilities")),
    ("hidden-review", "blind/record.json", "E_DECISION_INCOMPLETE",
     "/blind_extraction/diff/0/disposition", (evaluate, "review_record_blind_extraction")),
    ("hidden-review", "diff/record.json", "E_DECISION_INCOMPLETE",
     "/blind_extraction/diff", (evaluate, "review_record_blind_extraction")),
    ("arch-novice", "record.json", "E_DECISION_MISSING",
     "/architecture_novice/cost_card", (arch_review, "novice_choice")),
    ("arch-novice", "minimal-concurrency/record.json", "E_DECISION_MISSING",
     "/architecture_novice/minimal/concurrency", (arch_review, "minimal_mode")),
    ("arch-novice", "minimal-deployments/record.json", "E_DECISION_MISSING",
     "/architecture_novice/minimal/deployments", (arch_review, "minimal_mode")),
    ("arch-novice", "novice/record.json", "E_FIELD_OUT_OF_RANGE",
     "/architecture_novice/questions/5", (arch_review, "novice_choice")),
)


def _root(name: str) -> Path:
    return FIXTURES / name / "bad"


def _record_path(name: str, relative: str) -> Path:
    return _root(name) / relative


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class BadRootCompletenessTest(unittest.TestCase):
    def test_every_bad_root_has_a_capability_baseline(self) -> None:
        for name in ("prd-review", "hidden-review", "arch-novice"):
            with self.subTest(root=name):
                self.assertTrue(
                    (_root(name) / "docs" / "capability-baseline.json").is_file(),
                    f"{name}/bad 缺 docs/capability-baseline.json；"
                    "负例会在读评审记录前先因缺输入退 2",
                )

    def test_bad_records_are_json_objects(self) -> None:
        for name, relative, *_ in CASES:
            with self.subTest(case=(name, relative)):
                self.assertIsInstance(
                    json.loads(_record_path(name, relative).read_text(encoding="utf-8")),
                    dict,
                )

    def test_each_bad_record_has_exactly_one_target_defect(self) -> None:
        for name, relative, code, path, _control in CASES:
            with self.subTest(case=(name, relative)):
                base = _root(name)
                findings, _warnings, _produced = _record_findings(
                    _load_record(_record_path(name, relative)),
                    _read_prd(base),
                    _read_drawings(base),
                    base,
                )
                self.assertEqual(
                    [(item["code"], item["path"]) for item in findings],
                    [(code, path)],
                    f"{relative} 不是单缺陷记录",
                )


class TargetFindingTest(unittest.TestCase):
    def test_each_bad_record_is_rejected_by_its_target_code(self) -> None:
        for name, relative, code, path, _control in CASES:
            with self.subTest(case=(name, relative)):
                status, _out, err = _run([
                    "--root", str(_root(name)),
                    "--record", str(_record_path(name, relative)),
                    "--json",
                ])
                self.assertEqual(status, 2, err)
                self.assertIn(code, err)
                self.assertIn(path, err)
                self.assertNotIn("capability-baseline.json", err)

    def test_removing_the_target_check_removes_the_code(self) -> None:
        for name, relative, code, path, (module, attribute) in CASES:
            with self.subTest(case=(name, relative)):
                base = _root(name)
                findings, _warnings, _produced = _record_findings(
                    _load_record(_record_path(name, relative)),
                    _read_prd(base),
                    _read_drawings(base),
                    base,
                )
                self.assertIn((code, path), {(item["code"], item["path"])
                                             for item in findings})
                with mock.patch.object(module, attribute, return_value=[]):
                    patched, _warnings, _produced = _record_findings(
                        _load_record(_record_path(name, relative)),
                        _read_prd(base),
                        _read_drawings(base),
                        base,
                    )
                self.assertNotIn(code, {item["code"] for item in patched},
                                 f"{attribute} 被抽掉后仍出现 {code}：负例没有命中目标检查")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
