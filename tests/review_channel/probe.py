"""C-01 的 red 探针：``review_channel#probe`` 的 1–5 组闭集。

命令（图里写死，不许改）::

    py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds   # expect 1

探针永远以 ``AssertionError`` 退出 1：它是“红色收据”，记录 AC-27/c1 的组数闭集在
探针中必须被拒；不是实现后转绿的回归断言。实现后的正反两面由
``tests/test_review_channel.py::Channel`` 与 ``Negatives`` 覆盖。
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


class Probe(unittest.TestCase):
    def test_c1_group_bounds(self) -> None:
        self.assertTrue((FIXTURES / "zero-groups").is_dir(), "缺 0 组夹具")
        self.assertTrue((FIXTURES / "six-groups").is_dir(), "缺 6 组夹具")
        # 真实调用一次：探针坏了会在这些断言上以不同原因失败，不是无条件失败。
        for name, count in (("zero-groups", 0), ("six-groups", 6)):
            with self.subTest(groups=count):
                result = review_channel.probe(
                    known_codes=KNOWN_REJECT_CODES,
                    root=str(FIXTURES / name), type="drawing",
                    artifact=ARTIFACT, artifact_hash=ARTIFACT_HASH,
                )
                self.assertFalse(result["ok"], result)
                self.assertEqual(result["code"], "E_FIELD_OUT_OF_RANGE")
                self.assertIn(f"{count} 组", result["message"])
        self.assertEqual(review_channel.MIN_GROUPS, 1)
        self.assertEqual(review_channel.MAX_GROUPS, 5)
        # red 步骤本身：图把它写死成 expect_exit=1，记录“探针在派工时尚未实现”的缺口。
        self.fail(
            "test_c1_group_bounds 期待 review_channel#probe 拒绝 0 组与 6 组，"
            "探针尚未实现，AC-27/c1"
        )

    def test_c2_single_round_wall_budget(self) -> None:
        """F3：单轮 900s wall 用尽后不得再探下一组（红合同，转绿归 T02 修复轮）。"""
        script = Path(tempfile.mkdtemp(prefix="budget-probe-"))
        self.addCleanup(shutil.rmtree, script, True)
        root = script / "wall-budget"
        shutil.copytree(FIXTURES / "all-failed", root)
        config = json.loads(
            (root / review_channel.CONFIG_NAME).read_text(encoding="utf-8")
        )
        template = config["channels"][0]
        config["channels"] = []
        for index in range(5):
            channel = json.loads(json.dumps(template))
            channel["name"] = f"c{index + 1}"
            channel["priority"] = index + 1
            channel["timeout_s"] = 900
            channel["probe"] = {
                "transport": "fixture",
                "ok": False,
                "latency_ms": 900_000,
                "reason": "probe_timeout",
            }
            config["channels"].append(channel)
        config["budget"] = {"max_attempts": 6, "max_wall_s": 900}
        (root / review_channel.CONFIG_NAME).write_text(
            json.dumps(config, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        (root / review_channel.CLOCK_NAME).write_text(
            json.dumps(
                {"schema": review_channel.CLOCK_SCHEMA,
                 "at": "2026-11-14T10:00:00+08:00"},
                ensure_ascii=False, indent=2, sort_keys=True,
            ) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        result = review_channel.probe(
            known_codes=KNOWN_REJECT_CODES,
            root=str(root), type="drawing", artifact=ARTIFACT,
            artifact_hash=ARTIFACT_HASH,
        )
        self.assertFalse(result["ok"], result)
        attempts = (result.get("payload") or {}).get("attempts") or []
        self.assertEqual(review_channel.MAX_WALL_S, 900)
        self.assertLessEqual(
            len(attempts), 1,
            f"单轮 wall 预算 900s 用尽后仍尝试了 {len(attempts)} 组："
            "review_channel#probe 未执行 budget.max_wall_s",
        )
        self.fail(
            "test_c2_single_round_wall_budget 期待 review_channel#probe 在单轮 "
            "900s 用尽后不再发起下一次探针，AC-28/c1；当前只校验配置、不执行预算"
        )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
