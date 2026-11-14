"""``tests/review/gates``：T12 的永久红收据（``review#gates``）。

镜像路径同 DRW-0019 §5：``tests/review/gates/probe.py`` ↔
``tests.review.gates.probe`` ↔ ``review#gates``。

本探针**永远 exit 1**：它是实现前的缺口收据，不是实现后的回归断言。它先对真实
对象做一次调用（P1 未清时派工必须被拒），再无条件 ``self.fail`` 收口，把“施工前
这条能力尚不存在”记成可复核的失败。实现后的回归在
``tests/test_m6_review.py::ReviewGates`` / ``ReviewGatesConsumers``，不靠本探针转绿。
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

        # red 步骤本身：图把 C-01 写死成 expect_exit=1，记录“三道门尚未收口”的缺口；
        # 实现后的 c1…c4 回归在 tests/test_m6_review.py::ReviewGates。
        self.fail(RECEIPT)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
