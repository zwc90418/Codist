"""C-03 的 red 探针：``review_channel#reuse`` 的复用摘要。

命令（图里写死，不许改）::

    py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest   # expect 1

探针永远以 ``AssertionError`` 退出 1：它是“红色收据”，记录 AC-28/c3 的复用声明
必须指向同一份配置与探针摘要；不是实现后转绿的回归断言。实现后的正反两面由
``tests/test_review_channel.py::Reuse`` 覆盖。
"""

from __future__ import annotations

import hashlib
import unittest

from codist.code_registry import KNOWN_REJECT_CODES
from codist import review_channel

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "review-channel"
ARTIFACT = "tests/fixtures/review-channel/drawing.md"
ARTIFACT_HASH = hashlib.sha256((ROOT / ARTIFACT).read_bytes()).hexdigest()


class Probe(unittest.TestCase):
    def test_c1_reuse_digest(self) -> None:
        valid_root = FIXTURES / "reuse-config"
        drift_root = FIXTURES / "reuse-drift"
        self.assertTrue(valid_root.is_dir(), "缺复用配置夹具")
        self.assertTrue(drift_root.is_dir(), "缺复用漂移夹具")
        # 真实调用：同一份配置/探针摘要的声明必须通过。
        valid = review_channel.reuse(
            known_codes=KNOWN_REJECT_CODES,
            root=str(valid_root), type="code",
            artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
        )
        self.assertTrue(valid["ok"], valid)
        self.assertEqual(
            valid["payload"]["config_sha256"],
            hashlib.sha256((valid_root / review_channel.CONFIG_NAME).read_bytes()).hexdigest(),
        )
        # 真实调用：声明指向另一份合法配置时，摘要不可比，必须拒绝。
        drift = review_channel.reuse(
            known_codes=KNOWN_REJECT_CODES,
            root=str(drift_root), type="code",
            artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
        )
        self.assertFalse(drift["ok"], drift)
        self.assertEqual(drift["code"], "E_FIELD_OUT_OF_RANGE")
        self.assertIn("漂移", drift["message"])
        # red 步骤本身：图把它写死成 expect_exit=1，记录“复用判定在派工时尚未实现”的缺口。
        self.fail(
            "test_c1_reuse_digest 期待 review_channel#reuse 拒绝摘要不可比的复用声明，"
            "AC-28/c3"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
