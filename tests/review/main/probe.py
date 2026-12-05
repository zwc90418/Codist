"""C-01 的 red 探针：``review#main`` 的 type 闭集与只读边界（DRW-0016/T07）。

命令（图里写死）::

    py -m unittest tests.review.main.probe   # 修前 1；修后 0

修前：入口能力还不存在时，下面的真实调用会失败并给出 ``AssertionError``。
修后：同一命令由同一组行为断言执行；**不再**用无条件 ``self.fail`` 维持失败。
修前红证据留在 ``dispatch/A3-DRW-0016/run/``，修后同命令绿灯由 T07/C-04 复跑。

镜像路径同 DRW-0019 §5：``tests/review/main/probe.py`` ↔ ``tests.review.main.probe``
↔ ``review#main``。
"""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import io
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "review"

#: 图纸 T07/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待 custom 被拒，review#main 尚未实现，AC-152/c1"


def _review():
    """导入 ``codist.review``；模块缺失时仍给同一个可读的 AssertionError。

    ``find_spec`` 对点分名会先导入父包：``codist`` 也不存在时它抛
    ``ModuleNotFoundError``，这里一并折成同一条收据，避免裸 Traceback。
    """
    try:
        spec = importlib.util.find_spec("codist.review")
    except ModuleNotFoundError:
        spec = None
    if spec is None:
        raise AssertionError(RECEIPT)
    return importlib.import_module("codist.review")


def _call(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = _review().main(argv)
    return code, out.getvalue(), err.getvalue()


class Probe(unittest.TestCase):
    def test_c1_custom_is_rejected(self) -> None:
        fixture = FIXTURES / "custom"
        self.assertTrue(fixture.is_dir(), f"夹具缺失：{fixture}")

        # 真实调用 1：custom 必须在 type 闭集处被拒，不落到默认 type。
        code, _out, err = _call([
            "check", "--type", "custom", "--root", str(fixture),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_FIELD_OUT_OF_RANGE: "), err)
        self.assertIn("custom", err)
        self.assertIn("不支持", err)

        # 真实调用 2：闭集内五个 type（含 code，AC-152/c2 rev33）都必须进入检查。
        for artifact_type in ("prd", "arch", "milestones", "drawing", "code"):
            with self.subTest(type=artifact_type):
                code, out, err = _call([
                    "check", "--type", artifact_type,
                    "--root", str(FIXTURES / artifact_type),
                ])
                self.assertEqual(code, 0, err)
                self.assertIn(f"type={artifact_type}", out)

        # 真实调用 3：评审者只读——写制品在读盘前就被能力表拒绝。
        artifact = FIXTURES / "readonly" / "PRD-9901.md"
        before = artifact.read_bytes()
        code, _out, err = _call([
            "run", "--type", "prd",
            "--artifact", "tests/fixtures/review/readonly/PRD-9901.md",
            "--root", str(FIXTURES / "readonly"),
            "--report", str(artifact.resolve()),
        ])
        self.assertEqual(code, 2, err)
        self.assertTrue(err.splitlines()[0].startswith("E_CAPABILITY: "), err)
        self.assertEqual(artifact.read_bytes(), before, "评审不得改制品")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
