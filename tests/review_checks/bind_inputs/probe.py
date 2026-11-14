"""C-01 的 red 探针：报告还没有绑定输入哈希（DRW-0016/T09，AC-154/c1）。

命令（图里写死，不许改）::

    py -m unittest tests.review_checks.bind_inputs.probe   # expect 1

本探针**永远 exit 1**：它是“缺 input 哈希的报告还没被挡在放行路径之外”这一缺口的
收据，不是实现后的回归断言。即使本轮已经实现了 :mod:`codist.review_checks`，它也先
对真实入口 :func:`codist.review_checks.bind_inputs` 做一次调用（传一份**没有**
``input`` 的报告），记录返回值/异常，然后**无条件** ``self.fail``。实现后的回归在
``tests/test_m6_review.py::ReviewInput``，不靠本探针转绿。
"""

from __future__ import annotations

import importlib
import importlib.util
import tempfile
import unittest

#: 图纸 T09/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待缺 input 哈希被拒，review_checks#bind_inputs 尚未实现，AC-154/c1"


def _review_checks():
    """导入 ``codist.review_checks``；模块缺失时仍给同一个可读的 AssertionError。"""
    try:
        spec = importlib.util.find_spec("codist.review_checks")
    except ModuleNotFoundError:
        spec = None
    if spec is None:
        raise AssertionError(RECEIPT)
    return importlib.import_module("codist.review_checks")


class Probe(unittest.TestCase):
    def test_c1(self) -> None:
        checks = _review_checks()
        report = {
            "schema": "codist/review@2",
            "type": "drawing",
            "mode": "baseline",
            "stage": "已出图未开工",
            "coverage": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": []},
            "findings": [],
            "exits": [],
            "conclusion": "pass",
            "reviewer": {"by": "probe", "role": "reviewer",
                         "independence_declared": True},
            "at": "2026-11-14T18:40:00+08:00",
            "brief": "探针：这份报告没有 input 哈希。",
        }
        scope = {"anchors": ["codist/x#01"], "req_refs": ["REQ-129"],
                 "ac_refs": ["AC-154"], "tasks": ["DRW-9901/T01"]}
        with tempfile.TemporaryDirectory() as temporary:
            # 真实调用：缺 input 哈希的报告交给同一处判定。
            try:
                result = checks.bind_inputs(temporary, report, scope)
            except Exception as exc:  # noqa: BLE001 - 记录异常也要走同一条收据
                recorded = f"{type(exc).__name__}: {exc}"
            else:
                recorded = repr(result)
            # 记录到局部变量（不塞进失败信息）：失败信息必须逐字等于 RECEIPT。
            _recorded = recorded
        # red 步骤本身：图把 C-01 写死成 expect_exit=1，记录“缺 input 哈希的报告
        # 还没被挡在放行路径之外”的缺口；实现后的 c1…c4 回归在
        # tests/test_m6_review.py::ReviewInput。
        self.fail(RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
