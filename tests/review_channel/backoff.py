"""C-05 的 red 探针：``review_channel#backoff`` 的三段 retry_after。

命令（图里写死，不许改）::

    py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after   # expect 1

探针永远以 ``AssertionError`` 退出 1：它是“红色收据”，记录 AC-28/c1 的全失败退避
必须写 15 分钟 / 1 小时 / 3 小时；不是实现后转绿的回归断言。实现后的三段推进与
未到点拒绝由 ``tests/test_review_channel.py::Backoff`` 覆盖。
"""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist.code_registry import KNOWN_REJECT_CODES
from codist import review_channel

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "review-channel"
ARTIFACT = "tests/fixtures/review-channel/drawing.md"
ARTIFACT_HASH = hashlib.sha256((ROOT / ARTIFACT).read_bytes()).hexdigest()
AT = "2026-11-14T11:00:00+08:00"


class Probe(unittest.TestCase):
    def test_c1_retry_after(self) -> None:
        source = FIXTURES / "retry-due"
        self.assertTrue(source.is_dir(), "缺 retry-due 夹具")
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "retry-due"
        shutil.copytree(source, root)
        # 不依赖既有账本事件：本探针只验三段值，独立根上不读“已派发”。
        shutil.rmtree(root / "ledger", ignore_errors=True)
        record_path = next(
            (root / review_channel.REPORT_DIR).glob(
                "*" + review_channel.FAILED_SUFFIX
            )
        )
        expected = review_channel.dispatch_review_id(
            json.loads(record_path.read_text(encoding="utf-8"))
        )
        # 真实调用一次：注入时钟，绝不读墙钟。
        result = review_channel.backoff(root=str(root), at=AT, known_codes=KNOWN_REJECT_CODES)
        self.assertTrue(result["ok"], result)
        payload = result["payload"]
        self.assertEqual(payload["due"], [expected])
        self.assertEqual(payload["retry_after"], [900, 3600, 10800])
        self.assertEqual(len(payload["retry_after"]), 3)
        self.assertTrue(all(
            isinstance(value, int) and not isinstance(value, bool) and value >= 0
            for value in payload["retry_after"]
        ))
        # red 步骤本身：图把它写死成 expect_exit=1，记录“退避在派工时尚未实现”的缺口。
        self.fail(
            "test_c1_retry_after 期待 review_channel#backoff 写三段 retry_after，"
            "AC-28/c1"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
