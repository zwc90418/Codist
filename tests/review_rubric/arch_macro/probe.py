"""C-01 的 red 探针：``review_rubric#arch_macro`` 的双线题面尚未实现。

命令（图里写死，不许改）::

    py -m unittest tests.review_rubric.arch_macro.probe     # expect 1

本探针**永远 exit 1**：它是施工前的缺口收据，不是实现后的回归断言。它先对真实对象
做一次调用（coverage 缺 macro 必须被拒），再用 ``self.fail`` 收口。实现后的回归在
``tests/test_m6_review.py::ArchReview``，不靠本探针转绿。

镜像路径同 DRW-0019 §5：``tests/review_rubric/arch_macro/probe.py`` ↔
``tests.review_rubric.arch_macro.probe`` ↔ ``review_rubric#arch_macro``。
"""

from __future__ import annotations

import importlib
import importlib.util
import unittest

#: 图纸 T11/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待 coverage 缺 macro 被拒，review_rubric#arch_macro 尚未实现，AC-159/c1"

#: 一条可解析的锚点证据（证据必须能指到锚点或 REQ）。
ANCHOR = "codist/2026-11-11-m6-review#09"


def _rubric():
    """导入 ``codist.review_rubric``；模块缺失时仍给同一个可读的 AssertionError。"""
    try:
        spec = importlib.util.find_spec("codist.review_rubric")
    except ModuleNotFoundError:
        spec = None
    if spec is None:
        raise AssertionError(RECEIPT)
    return importlib.import_module("codist.review_rubric")


def _report(lines: dict) -> dict:
    """一份 ARCH 报告（只给指定的双线）；缺 macro 就删掉它。"""
    return {
        "schema": "codist/review@2",
        "type": "arch",
        "mode": "baseline",
        "stage": "已开工",
        "coverage": {
            "anchors": [ANCHOR], "req_refs": ["REQ-134"],
            "ac_refs": ["AC-159"], "tasks": [], "lines": lines,
        },
        "findings": [],
        "exits": [],
        "conclusion": "pass",
        "reviewer": {"by": "codex", "role": "independent-reviewer",
                     "independence_declared": True},
        "at": "2026-11-14T18:20:00+08:00",
        "brief": "ARCH 双线探针。",
        "rubric": {"omissions": []},
    }


def _line(rubric, name: str) -> dict:
    return {
        "conclusion": "pass",
        "focus": list(rubric.ARCH_LINE_FOCUS[name]),
        "evidence": [ANCHOR],
    }


class Probe(unittest.TestCase):
    def test_c1(self) -> None:
        rubric = _rubric()
        self.assertEqual(rubric.ARCH_LINES, ("macro", "micro"), "双线闭集")
        lines = {"micro": _line(rubric, "micro")}
        result = rubric.arch_review(_report(lines))

        # 真实调用 1：coverage 缺 macro 必须被拒，且点名缺的是哪条线。
        self.assertFalse(result["ok"], result)
        self.assertTrue(
            any(item["code"] == "E_RUBRIC_ARCH_LINE_MISSING" for item in result["findings"]),
            result["findings"],
        )

        # 真实调用 2：双线都在时能给出结论，不是一律拒。
        full = _report({
            "macro": _line(rubric, "macro"), "micro": _line(rubric, "micro"),
        })
        self.assertTrue(rubric.arch_review(full)["ok"], rubric.arch_review(full))

        # red 步骤本身：图把 C-01 写死成 expect_exit=1，记录「ARCH 双线题面在派工
        # 时尚未实现」的缺口；实现后的 c1…c5 回归在 tests.test_m6_review.ArchReview。
        self.fail(RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
