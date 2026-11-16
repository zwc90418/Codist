"""``tests/review/gates``：T12 的红绿探针（``review#gates``）。

镜像路径同 DRW-0019 §5：``tests/review/gates/probe.py`` ↔
``tests.review.gates.probe`` ↔ ``review#gates``。

命令（图里写死）::

    py -m unittest tests.review.gates.probe   # 修前 1；修后 0

修前：P1 未清时派工还没被共享门拒绝，真实调用失败。
修后：同一命令执行行为断言——P1 未清时 ``dispatch.once`` 必须拒绝；不再用无条件
``self.fail``。修前红证据留在 ``dispatch/A3-DRW-0016/run/``，修后同命令绿灯由
T12/C-08 复跑。
"""

from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from codist import dispatch, review_checks

#: 图纸 T12/C-01 的 ``expect`` 原文；收口文案不改字。
RECEIPT = "test_c1 期待 P1 未清时派工被拒，review#gates 尚未实现，AC-156/c1"


class Probe(unittest.TestCase):
    def test_c1_p1_blocks_dispatch(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="codist-gates-probe-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "repo"
        reviews = root / "reviews"
        reviews.mkdir(parents=True)
        (reviews / "P2-DEBT.json").write_text(
            '{\n  "schema": "codist/p2-debt@1",\n  "items": [\n'
            '    {"id": "P1-0001", "severity": "p1", "status": "open",\n'
            '     "owner": "DRW-0016/T12", "due": "2026-12-31",\n'
            '     "artifact": "src/codist/review_checks.py", "summary": "探针夹具"}\n'
            '  ]\n}\n',
            encoding="utf-8",
        )
        prompt = root / "prompt.md"
        prompt.write_text("prompt body\n", encoding="utf-8")
        spec = dispatch.DispatchSpec(
            "D-T12-PROBE", "worker", "DRW-9901/T01",
            dispatch.Runner("local", "probe", "probe"), 30, "prompt.md",
            hashlib.sha256(prompt.read_bytes()).hexdigest(),
        )

        # 真实调用 1：共享门判定本身必须已经能跑（不是空壳）。
        verdict = review_checks.gates(root)
        self.assertIn(verdict["dispatch"]["verdict"], ("pass", "fail"))
        # 真实调用 2：P1 未清时派工必须被拒——这是 C-01 要的 red 事实。
        observed = "allowed"
        try:
            dispatch.once(root, spec=spec,
                          runner=lambda spec, root: dispatch.RawResult(0, ""))
        except dispatch.DispatchError:
            observed = "refused"

        self.assertEqual(observed, "refused", RECEIPT)
        self.assertEqual(verdict["dispatch"]["verdict"], "fail", verdict)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
