"""DRW-0018 rev4 证据探针：W-02 的真实入口正反夹具（隔离副本）。

评审 P2（codex r1）指出 W-02 的 `e2e` 只直接调用 ``check_created_coverage``，
没有经过声明入口；断开 ``run_checks`` 里的调用，测试仍会通过。

本探针用 ``drawing.check_file(stage="full")``（CLI 背后的真实入口）在
``tests.test_m5b_checks._clean_at7_root`` 建出的临时仓库上跑：

- 正例：干净 @7 图纸 0 finding；
- 反例：新增一步引用没有 ``created`` 覆盖、也不存在的测试文件，必须由
  ``check_created_coverage`` 在真实入口上报 ``E_CREATED_COVERAGE``。

断开 ``run_checks`` 里的 ``check_created_coverage`` 调用后，反例会失败。
"""

from __future__ import annotations

import unittest

from codist import drawing

from tests.test_m5b_checks import _at7_block_of, _clean_at7_root, _rewrite_at7


class CreatedCoverageEntry(unittest.TestCase):
    def test_clean_at7_passes(self) -> None:
        with _clean_at7_root() as (root, path):
            self.assertEqual(drawing.check_file(path, stage="full", root=root), [])

    def test_created_coverage_violation_rejected(self) -> None:
        with _clean_at7_root() as (root, path):
            block = _at7_block_of(path)
            task = block["tasks"][0]
            task["steps"].append(
                {
                    "n": 3,
                    "do": "引用一个既不存在、也没有 created 覆盖的测试文件",
                    "intent": "green",
                    "expect": "真实入口报 E_CREATED_COVERAGE 并拒绝",
                    "run": {
                        "id": "C-99",
                        "cmd": "{python} -m unittest tests.test_none.NoneCase.test_x",
                        "expect_exit": 0,
                    },
                }
            )
            _rewrite_at7(root, path, block)
            findings = drawing.check_file(path, stage="full", root=root)
        paths = [
            item["path"]
            for item in findings
            if item["code"] == "E_CREATED_COVERAGE"
        ]
        self.assertIn("/tasks/0/steps/2/run/cmd", paths)


if __name__ == "__main__":
    unittest.main()
