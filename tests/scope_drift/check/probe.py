"""T05/C-01 的 red 探针：越界判定（``scope_drift#check``）。

修前 ``codist.scope_drift`` 还不存在：只改 import 行的 diff 无法被认成已声明。
实现之后同一命令转绿——C-03 是它的绿灯收据。
"""

from __future__ import annotations

import unittest
from pathlib import Path

from codist.drawing_parse import parse_document
from codist.scope_drift import judge, parse_diff

ROOT = Path(__file__).resolve().parents[3]


class Probe(unittest.TestCase):
    def test_c1_import_only_allowed(self) -> None:
        drawing, findings = parse_document(
            (ROOT / "drawings/DRW-0001.md").read_text(encoding="utf-8")
        )
        self.assertEqual(findings, [])
        tasks = {task["task_id"]: task for task in drawing["tasks"]}
        text = (ROOT / "tests/fixtures/scope-drift/import-only.diff").read_text(encoding="utf-8")
        self.assertEqual(judge(parse_diff(text), drawing, tasks["T01"]), [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
