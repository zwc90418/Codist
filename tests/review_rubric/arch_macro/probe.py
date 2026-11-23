"""C-01 的 red 探针：``review_rubric#arch_macro`` 的双线题面（DRW-0016/T11）。

命令（图里写死）::

    py -m unittest tests.review_rubric.arch_macro.probe     # 修前 1；修后 0

修前：题面还不存在时，真实调用失败并给出 ``AssertionError``。
修后：同一命令执行行为断言——coverage 缺 macro 被拒并点名，双线齐全放行；不再用
无条件 ``self.fail``。修前红证据留在 ``dispatch/A3-DRW-0016/run/``，修后同命令绿灯
由 T11/C-05 复跑。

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
    from tests.test_review_record_gate import arch_review_lenses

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
        "rubric": {"omissions": [], "lenses": arch_review_lenses()},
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
        # 真实调用 1：coverage 缺 macro 必须被 arch_macro 拒，且点名缺的是哪条线。
        missing_macro = _report({"micro": _line(rubric, "micro")})
        macro_result = rubric.arch_macro(missing_macro)
        self.assertFalse(macro_result["ok"], macro_result)
        self.assertTrue(
            any(item["code"] == "E_RUBRIC_ARCH_LINE_MISSING"
                for item in macro_result["findings"]),
            macro_result["findings"],
        )
        self.assertIn(
            "/coverage/lines/macro",
            [item["path"] for item in macro_result["findings"]],
        )

        # 真实调用 2：coverage 缺 micro 也必须被 arch_review 拒，且点名缺的是哪条线。
        lines = {"micro": _line(rubric, "micro")}
        result = rubric.arch_review(_report(lines))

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


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
