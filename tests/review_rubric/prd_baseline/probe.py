"""C-01 的 red 探针：``review_rubric#prd_baseline`` 的六问题面（DRW-0016/T10）。

命令（图里写死）::

    py -m unittest tests.review_rubric.prd_baseline.probe   # 修前 1；修后 0

修前：题面还不存在时，真实调用失败并给出 ``AssertionError``。
修后：同一命令执行行为断言——六问缺一问被拒并点名，六问齐全放行；不再用无条件
``self.fail``。修前红证据留在 ``dispatch/A3-DRW-0016/run/``，修后同命令绿灯由
T10/C-04 复跑。

镜像路径同 DRW-0019 §5：``tests/review_rubric/prd_baseline/probe.py`` ↔
``tests.review_rubric.prd_baseline.probe`` ↔ ``review_rubric#prd_baseline``。
"""

from __future__ import annotations

import importlib
import importlib.util
import unittest

#: 图纸 T10/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待六问缺一问被拒，review_rubric#prd_baseline 尚未实现，AC-157/c1"

#: 一条可解析的锚点证据（证据必须能指到锚点或 REQ）。
ANCHOR = "codist/2026-11-11-m6-review#07"


def _rubric():
    """导入 ``codist.review_rubric``；模块缺失时仍给同一个可读的 AssertionError。"""
    try:
        spec = importlib.util.find_spec("codist.review_rubric")
    except ModuleNotFoundError:
        spec = None
    if spec is None:
        raise AssertionError(RECEIPT)
    return importlib.import_module("codist.review_rubric")


def _report(without: str) -> dict:
    """一份六问少一问的 PRD baseline 报告（用真实题面 id 构造）。"""
    rubric = _rubric()
    answers = {
        question.id: {"verdict": "clear", "evidence": [ANCHOR]}
        for question in rubric.PRD_BASELINE_QUESTIONS
        if question.id != without
    }
    return {
        "schema": "codist/review@2",
        "type": "prd",
        "mode": "baseline",
        "stage": "里程碑已确认",
        "coverage": {"anchors": [ANCHOR], "req_refs": ["REQ-132"],
                     "ac_refs": ["AC-157"], "tasks": []},
        "findings": [],
        "exits": [],
        "conclusion": "pass",
        "reviewer": {"by": "codex", "role": "independent-reviewer",
                     "independence_declared": True},
        "at": "2026-11-14T18:20:00+08:00",
        "brief": "PRD baseline 六问探针。",
        "rubric": {"questions": answers},
    }


class Probe(unittest.TestCase):
    def test_c1(self) -> None:
        rubric = _rubric()
        self.assertEqual(len(rubric.PRD_BASELINE_QUESTIONS), 6, "六问必须六条")
        missing = rubric.PRD_BASELINE_QUESTIONS[-1].id
        result = rubric.prd_baseline(_report(missing))

        # 真实调用 1：六问缺一问必须被拒，且点名缺的是哪个题面。
        self.assertFalse(result["ok"], result)
        self.assertTrue(
            any(item["code"] == "E_RUBRIC_QUESTION_MISSING" for item in result["findings"]),
            result["findings"],
        )
        # 真实调用 2：六问齐全（同一形状）时必须能给出结论，不是一律拒。
        full = _report("")
        for question in rubric.PRD_BASELINE_QUESTIONS:
            full["rubric"]["questions"][question.id] = {
                "verdict": "clear", "evidence": [ANCHOR],
            }
        self.assertTrue(rubric.prd_baseline(full)["ok"], rubric.prd_baseline(full))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
