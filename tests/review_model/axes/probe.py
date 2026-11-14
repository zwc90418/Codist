"""C-01 的 red 探针：三轴尚未成为放行依据（DRW-0016/T08，AC-153/c1）。

命令（图里写死，不许改）::

    py -m unittest tests.review_model.axes.probe   # expect 1

本探针**永远 exit 1**：它是“三轴还没被注册/派工门当作放行依据”这一缺口的收据，
不是实现后的回归断言。即使本轮已经实现了 :mod:`codist.review_model`，它也先对
真实入口做一次调用（算出机器三轴、把 ``declared mode=delta`` 交给
:func:`codist.review_model.check_axes` 核对），记录返回值/异常，然后**无条件**
``self.fail``，把缺口记成可复核的失败。实现后的回归在
``tests/test_m6_review.py::ReviewAxes``，不靠本探针转绿。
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
            # 真实调用 1：机器算三轴（空 root：没有注册表、没有账本）。
            try:
                machine = model.axes(temporary, "drawing", artifact)
            except Exception as exc:  # noqa: BLE001 - 记录异常也要走同一条收据
                recorded = f"{type(exc).__name__}: {exc}"
            else:
                recorded = repr(machine)
                # 真实调用 2：把“没有上一版却声明 delta”交给判据核对。
                try:
                    problems = model.check_axes(
                        temporary, "drawing", artifact,
                        {"type": "drawing", "mode": "delta", "stage": machine["stage"]},
                    )
                except Exception as exc:  # noqa: BLE001
                    recorded += f" | check_axes raised {type(exc).__name__}: {exc}"
                else:
                    recorded += f" | check_axes={problems!r}"
            # 记录到局部变量（不塞进失败信息）：探针的失败信息必须逐字等于 RECEIPT。
            _recorded = recorded
        # red 步骤本身：图把 C-01 写死成 expect_exit=1，记录“三轴尚未成为放行依据”
        # 的缺口；实现后的 c1…c4 回归在 tests/test_m6_review.py::ReviewAxes。
        self.fail(RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
