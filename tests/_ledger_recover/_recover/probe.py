"""T02/C-01 的 red 探针：冷启动恢复的写分支（``_ledger_recover#_recover``）。

修前 recover 还没有实现：HEAD 与链不一致时不会补一条 ``system.recovered``，
更不会幂等。实现之后同一命令转绿——C-03 是它的绿灯收据。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger, recover


class Probe(unittest.TestCase):
    def test_c1_recover_writes_one_event(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            ledger = Ledger(root)
            for _ in range(3):
                ledger.append(
                    "loop.started", {"role": "supervisor", "id": "sup"},
                    {"kind": "system", "id": "loop"}, {"degraded": False},
                )
            head_path = root / "ledger/HEAD.json"
            head = json.loads(head_path.read_text(encoding="utf-8"))
            head["last_hash"] = "0" * 64
            head_path.write_text(json.dumps(head), encoding="utf-8")

            recover(root)
            events = Ledger(root).events()
            recovered = [event for event in events if event["type"] == "system.recovered"]
            self.assertEqual(len(recovered), 1)
            self.assertEqual(recovered[0]["payload"]["head_last_hash"], "0" * 64)
            self.assertEqual(recovered[0]["actor"], {"role": "validator", "id": "codist.ledger"})

            recover(root)
            again = [event for event in Ledger(root).events()
                     if event["type"] == "system.recovered"]
            self.assertEqual(len(again), 1, "同一不一致状态只写一条")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
