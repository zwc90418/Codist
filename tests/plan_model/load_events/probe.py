"""T04/C-01 的 red 探针：派生视图的读取面（``plan_inputs#load_events``）。

修前 ``load_events`` 只读当前段：切段之后归档里的事件读不到，派生结果在
切段前后不一致。实现之后同一命令转绿——C-03 是它的绿灯收据。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger
from codist.plan_inputs import load_events


class Probe(unittest.TestCase):
    def test_c1_after_rotation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = Ledger(root)
            for _ in range(2):
                ledger.append(
                    "loop.started", {"role": "supervisor", "id": "sup"},
                    {"kind": "system", "id": "loop"}, {"degraded": False},
                )
            before = load_events(root)
            self.assertEqual(len(before), 2)
            ledger.rotate()
            self.assertEqual(load_events(root), before, "切段前后派生结果必须逐字相同")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
