"""C-01 的 red 探针：报告绑定输入哈希（DRW-0016/T09，AC-154/c1）。

命令（图里写死）::

    py -m unittest tests.review_checks.bind_inputs.probe   # 修前 1；修后 0

修前：:mod:`codist.review_checks` 还不存在时，真实调用失败并给出 ``AssertionError``。
修后：同一命令执行行为断言——缺 ``input`` 的报告被 :func:`codist.review_checks.bind_inputs`
拒并点名 ``/input``；不再用无条件 ``self.fail``。修前红证据留在
``dispatch/A3-DRW-0016/run/``，修后同命令绿灯由 T09/C-04 复跑。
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
            result = checks.bind_inputs(temporary, report, scope)
        self.assertFalse(result["ok"], result)
        self.assertEqual(result["findings"][0]["code"], "E_FIELD_MISSING", RECEIPT)
        self.assertEqual(result["findings"][0]["path"], "/input", RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
