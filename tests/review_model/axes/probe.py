"""C-01 的 red 探针：三轴成为放行依据（DRW-0016/T08，AC-153/c1）。

命令（图里写死）::

    py -m unittest tests.review_model.axes.probe   # 修前 1；修后 0

修前：:mod:`codist.review_model` 还不存在时，真实调用失败并给出 ``AssertionError``。
修后：同一命令执行行为断言——空 root 下机器算 baseline，声明 delta 被
:func:`codist.review_model.check_axes` 拒并点名 ``/mode``；不再用无条件 ``self.fail``。
修前红证据留在 ``dispatch/A3-DRW-0016/run/``，修后同命令绿灯由 T08/C-04 复跑。
"""

from __future__ import annotations

import importlib
import importlib.util
import tempfile
import unittest

#: 图纸 T08/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待无上一版时拒绝 delta，review_model#axes 尚未实现，AC-153/c1"


def _review_model():
    """导入 ``codist.review_model``；模块缺失时仍给同一个可读的 AssertionError。"""
    try:
        spec = importlib.util.find_spec("codist.review_model")
    except ModuleNotFoundError:
        spec = None
    if spec is None:
        raise AssertionError(RECEIPT)
    return importlib.import_module("codist.review_model")


class Probe(unittest.TestCase):
    def test_c1(self) -> None:
        model = _review_model()
        with tempfile.TemporaryDirectory() as temporary:
            artifact = "drawings/DRW-9901.md"
            machine = model.axes(temporary, "drawing", artifact)
            problems = model.check_axes(
                temporary, "drawing", artifact,
                {"type": "drawing", "mode": "delta", "stage": machine["stage"]},
            )
        self.assertEqual(machine["mode"], "baseline", RECEIPT)
        self.assertEqual(machine["previous_revisions"], [], RECEIPT)
        self.assertEqual(len(problems), 1, problems)
        self.assertEqual(problems[0]["code"], "E_FIELD_OUT_OF_RANGE", RECEIPT)
        self.assertEqual(problems[0]["path"], "/mode", RECEIPT)
        self.assertIn("AC-153/c1", problems[0]["message"], RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
