"""T01/C-01 的 red 探针：跨段读取面（``ledger_store#events``）。

修前（T01 施工之前）``ledger_store`` 还没有跨段读取：rotate 之后同一消费者读不到
归档里的事件。实现之后同一命令转绿——C-03 是它的绿灯收据。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger


class Probe(unittest.TestCase):
    def test_c1_cross_segment_reads_after_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = Ledger(root)
            for _ in range(3):
                ledger.append(
                    "loop.started", {"role": "supervisor", "id": "sup"},
                    {"kind": "system", "id": "loop"}, {"degraded": False},
                )
            before = ledger.events()
            self.assertEqual(len(before), 3)
            self.assertTrue(ledger.rotate())
            self.assertTrue((root / "ledger/archive/segment-000001.jsonl").is_file())
            self.assertEqual(ledger.events(), before)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
