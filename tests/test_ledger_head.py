"""AC-02 机器半收据：``ledger/HEAD.json`` 只是缓存，不是真值。

判据（与 DEC-17 一致）：

- 读面 = ``events()`` / ``verified_events()`` / ``last()``；
- 全量回放 = 全部段文件（归档段 + 当前段）按序的原始字节；
- 两态 = **显式**删掉 HEAD，以及把 HEAD 改成与链尾不符（last_seq / last_hash / first_seq）；
- 不追加 = 段文件逐字节不变、事件数不变、``system.recovered`` 条数不变。

所有删除/改坏都在临时副本里做；真仓库只读（C-05 跑真账本）。
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist.canonical import canonical_bytes
from codist.ledger_core import LedgerError
from codist.ledger_store import Ledger
from tests.test_ledger_split import HEAD_SCHEMA, seed


ROOT = Path(__file__).resolve().parents[1]


def segments(ledger: Ledger) -> list[Path]:
    """按 seq 顺序的全部段文件路径；不写死段文件名。"""
    archive = ledger.dir / "archive"
    archived = sorted(archive.glob("*.jsonl")) if archive.is_dir() else []
    return archived + [ledger.path]


def segment_bytes(ledger: Ledger) -> dict[str, bytes]:
    return {
        path.relative_to(ledger.dir).as_posix(): path.read_bytes()
        for path in segments(ledger)
    }


def full_replay(ledger: Ledger) -> bytes:
    """全量回放：段文件原始字节按序拼接。"""
    return b"".join(path.read_bytes() for path in segments(ledger))


def canonical_lines(events: list[dict]) -> bytes:
    """读面事件的标准写法：每条规范化 JSON 加换行，用于与原始段逐字比对。"""
    return b"".join(canonical_bytes(event) + b"\n" for event in events)


def read_face(ledger: Ledger) -> bytes:
    """读面的逐字快照：结构读取面与全量校验读取面一起比。"""
    return canonical_bytes({
        "events": ledger.events(),
        "verified": ledger.verified_events(),
    })


def recovered(ledger: Ledger) -> int:
    return sum(event["type"] == "system.recovered" for event in ledger.events())


def files(root: Path) -> dict[str, bytes]:
    # 锁文件不算账本产物（与既有只读断言同口径）。
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and path.name != ".lock"
    }


class LedgerHeadCacheTest(unittest.TestCase):
    def test_missing_head_rebuilds_cache_without_touching_the_chain(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            expected = seed(root, split=True)
            ledger = Ledger(root)
            self.assertTrue(ledger.head_path.is_file(), "夹具必须先显式造出 HEAD")
            before = read_face(ledger)
            replay = full_replay(ledger)
            chain = segment_bytes(ledger)
            self.assertEqual(canonical_lines(ledger.events()), replay)
            self.assertEqual(recovered(ledger), 0)

            ledger.head_path.unlink()
            deleted = files(root)
            self.assertFalse(ledger.head_path.is_file())
            # 读面与全量回放逐字相同、事件数不变、没有新增 system.recovered。
            self.assertEqual(read_face(ledger), before)
            self.assertEqual(full_replay(ledger), replay)
            self.assertEqual(len(ledger.events()), len(expected))
            self.assertEqual(segment_bytes(ledger), chain)
            self.assertEqual(recovered(ledger), 0)
            # 全量校验同样只读：缺 HEAD 是缓存缺失，不是链错误，也不重建它。
            self.assertEqual(ledger.verify(), len(expected))
            self.assertEqual(files(root), deleted, "只读面不得重建缓存或写事件")
            self.assertFalse(ledger.head_path.is_file())

            # 显式重建：只重写缓存，事件流逐字节不变。
            self.assertEqual(ledger.last(), expected[-1])
            rebuilt = json.loads(ledger.head_path.read_bytes())
            self.assertEqual(rebuilt["schema"], HEAD_SCHEMA)
            self.assertEqual(rebuilt["segment"], segments(ledger)[-1].name)
            self.assertEqual(
                (rebuilt["first_seq"], rebuilt["last_seq"], rebuilt["last_hash"]),
                (1, len(expected), expected[-1]["hash"]),
            )
            self.assertEqual(read_face(ledger), before)
            self.assertEqual(segment_bytes(ledger), chain)
            self.assertEqual(len(ledger.events()), len(expected))
            self.assertEqual(recovered(ledger), 0)

    def test_stale_head_keeps_read_face_and_never_appends_recovery(self) -> None:
        for field, value in (("last_seq", 2), ("last_hash", "f" * 64), ("first_seq", 2)):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                expected = seed(root, split=True)
                ledger = Ledger(root)
                before = read_face(ledger)
                replay = full_replay(ledger)
                chain = segment_bytes(ledger)
                head = json.loads(ledger.head_path.read_bytes())
                head[field] = value
                ledger.head_path.write_bytes(canonical_bytes(head) + b"\n")

                # 证据：这份缓存确实与链尾不一致（全量校验认得出，且它是只读的）。
                with self.assertRaises(LedgerError) as caught:
                    ledger.verify()
                self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")

                self.assertEqual(read_face(ledger), before)
                self.assertEqual(full_replay(ledger), replay)
                self.assertEqual(len(ledger.events()), len(expected))
                self.assertEqual(segment_bytes(ledger), chain)
                self.assertEqual(recovered(ledger), 0)
                # 重建缓存后读面仍然逐字相同，且事件流没有被追加 recovery。
                self.assertEqual(ledger.last(), expected[-1])
                self.assertEqual(read_face(ledger), before)
                self.assertEqual(segment_bytes(ledger), chain)
                self.assertEqual(recovered(ledger), 0)
                rebuilt = json.loads(ledger.head_path.read_bytes())
                self.assertEqual(
                    (rebuilt["last_seq"], rebuilt["last_hash"]),
                    (expected[-1]["seq"], expected[-1]["hash"]),
                )

    def test_repository_cache_copy_is_equivalent(self) -> None:
        """真实账本的临时副本：删掉真实缓存、再把重建的缓存改坏，两态都等价。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(
                ROOT / "ledger", root / "ledger",
                ignore=shutil.ignore_patterns(".lock", "*.tmp"),
            )
            ledger = Ledger(root)
            if not ledger.head_path.is_file():
                # 干净 checkout 里 HEAD 被忽略：先显式重建一次，再做删除实验。
                self.assertIsNotNone(ledger.last(), "空账本没有可证明的缓存等价")
            self.assertTrue(ledger.head_path.is_file())

            before = read_face(ledger)
            replay = full_replay(ledger)
            chain = segment_bytes(ledger)
            count = len(ledger.events())
            recovered_before = recovered(ledger)
            self.assertGreater(count, 0)
            self.assertEqual(canonical_lines(ledger.events()), replay)

            # 两态之一：删掉真实缓存的副本。
            ledger.head_path.unlink()
            self.assertEqual(read_face(ledger), before)
            self.assertEqual(full_replay(ledger), replay)
            self.assertEqual(len(ledger.events()), count)
            self.assertEqual(segment_bytes(ledger), chain)
            self.assertEqual(recovered(ledger), recovered_before)
            self.assertEqual(ledger.verify(), count)
            self.assertFalse(ledger.head_path.is_file(), "读面不得重建真实缓存的副本")

            # 两态之二：把显式重建的缓存改成与链尾不符。
            self.assertIsNotNone(ledger.last())
            head = json.loads(ledger.head_path.read_bytes())
            head["last_hash"] = "f" * 64
            ledger.head_path.write_bytes(canonical_bytes(head) + b"\n")
            with self.assertRaises(LedgerError) as caught:
                ledger.verify()
            self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
            self.assertEqual(read_face(ledger), before)
            self.assertEqual(full_replay(ledger), replay)
            self.assertEqual(len(ledger.events()), count)
            self.assertEqual(recovered(ledger), recovered_before)


if __name__ == "__main__":
    unittest.main()
