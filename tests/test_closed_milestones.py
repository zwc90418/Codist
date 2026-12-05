"""T06 收据：``milestone.closed`` 的唯一消费者口径。

三条断言：

1. 真仓库（M1 已收口）``closed_milestones()`` 读到 ``M1``；
2. 账本里没有收口事件时读到空集，不是「未知即已收口」；
3. 同一 ``milestone_id`` 的多条事件按集合去重（即使中间夹着别的里程碑）。

全部离线：临时目录自建账本，不联网、不跑子进程、不依赖时钟。
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from codist.ledger_store import Ledger
from codist.prd_revision import closed_milestones

from tests.support import ROOT

CLOSED_ACTOR = {"role": "validator", "id": "codist.closure"}
DIGEST = "0" * 64


def _close(root: Path, milestone_id: str) -> None:
    """写一条账本认可的 ``milestone.closed``（validator 是唯一有权角色）。"""
    Ledger(root).append(
        "milestone.closed",
        CLOSED_ACTOR,
        {"kind": "milestone", "id": milestone_id},
        {"milestone_id": milestone_id, "evidence_digest": DIGEST},
    )


class RealRepositoryTest(unittest.TestCase):
    def test_m1_is_read_from_the_ledger(self) -> None:
        """M1 的收口事件在账本里（seq 75）：消费者必须读到它，而不是读 M1.json。"""
        self.assertIn("M1", closed_milestones(ROOT))
        # 证据命令都在仓库根执行：默认参数与显式根的读取结果必须一致。
        self.assertEqual(closed_milestones("."), closed_milestones(ROOT))


class MissingEventTest(unittest.TestCase):
    def test_ledger_without_closed_event_is_empty(self) -> None:
        """有账本、有事件，但没有 milestone.closed → 空集；未知不等于已收口。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            Ledger(root).append(
                "note.recorded",
                {"role": "worker", "id": "codist.worker"},
                {"kind": "note", "id": "N-001"},
                {"note_id": "N-001", "kind": "risk", "affects_current": False,
                 "text": "只记录，不收口"},
            )
            # 落盘投影写着已收口也不算数：事件才是权威，消费者不许读它。
            projection = root / "docs" / "closure" / "M1.json"
            projection.parent.mkdir(parents=True)
            projection.write_text(
                '{"milestone": "M1", "status": "closed"}\n', encoding="utf-8"
            )
            self.assertEqual(closed_milestones(root), set())

    def test_missing_ledger_is_empty(self) -> None:
        """连账本都没有时同样返回空集，不抛、也不猜。"""
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(closed_milestones(Path(tmp)), set())


class DedupeTest(unittest.TestCase):
    def test_repeated_milestone_id_keeps_one_entry(self) -> None:
        """M1 → M2 → M1：乱序夹写也只按 milestone_id 留一个。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _close(root, "M1")
            _close(root, "M2")
            _close(root, "M1")
            closed = closed_milestones(root)
        self.assertEqual(closed, {"M1", "M2"})
        self.assertEqual(len(closed), 2)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
