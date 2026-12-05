"""REQ-73 / AC-92：写权移交是注册产物里的数据，不是源码常量。

四条判定各钉一条：
1. 承接图未注册时，条目只是记录，属主派生不动（否则迁移任务会把自己锁死）；
2. 承接图进已注册集合后，规则①改指它（同一模块两图都声明也不再是重复）；
3. 同一模块多条时后写覆盖先写（先自持、后交出）；
4. 形状错的条目按码报，不静默跳过；源码里不存在可按模块改的移交表。
"""

from __future__ import annotations

import unittest

from codist import ownership
from codist.ownership import Owner, handover_issues, handover_map, owner_of

MODULE = "ledger_core"
PREFIX = "src/codist/ledger_core.py"


def _block(drawing_id: str, task_id: str, handover: list[dict] | None = None) -> dict:
    block = {
        "drawing_id": drawing_id,
        "revision": 1,
        "architecture": {
            "modules": [
                {"id": MODULE, "layer": "domain", "path_prefix": PREFIX,
                 "responsibility": "夹具模块", "change_reason": "夹具"},
            ],
            "entrypoints": [],
            "wiring": [],
        },
        "tasks": [
            {"task_id": task_id, "kind": "build",
             "declarations": {"authority_of": [f"{MODULE}#envelope_report"]}},
        ],
    }
    if handover is not None:
        block["handover"] = handover
    return block


def _entry(to_drawing: str, to_task: str, module: str = MODULE,
           capability_ref: str = "reqdiscuss/codist/x#01") -> dict:
    return {"module": module, "to_drawing": to_drawing, "to_task": to_task,
            "capability_ref": capability_ref}


class HandoverDataTest(unittest.TestCase):
    def test_unregistered_target_is_only_a_record(self) -> None:
        first = _block("DRW-0101", "T09")
        second = _block("DRW-0102", "T09", [
            _entry("DRW-0102", "T09"),
            _entry("DRW-0103", "T01"),
        ])

        self.assertEqual(handover_map([first]), {})  # 没有任何条目
        handed = handover_map([first, second])
        self.assertEqual((handed[MODULE].to_drawing, handed[MODULE].to_task),
                         ("DRW-0102", "T09"))  # 承接图还没出生：只认自持那条
        owner = owner_of("DRW-0101", PREFIX, blocks=[first, second])
        self.assertEqual((owner.rule, owner.drawing, owner.name), (1, "DRW-0102", "T09"))

    def test_registered_target_takes_the_module(self) -> None:
        first = _block("DRW-0101", "T09")
        second = _block("DRW-0102", "T01", [_entry("DRW-0103", "T01")])
        third = _block("DRW-0103", "T01")

        owner = owner_of("DRW-0101", PREFIX, blocks=[first, second, third])
        self.assertIsInstance(owner, Owner)
        self.assertEqual((owner.rule, owner.drawing, owner.name), (1, "DRW-0103", "T01"))
        self.assertEqual(handover_map([first, second, third])[MODULE].to_task, "T01")

    def test_candidate_counts_as_registered(self) -> None:
        first = _block("DRW-0101", "T09")
        second = _block("DRW-0102", "T01", [_entry("DRW-0103", "T01")])

        handed = handover_map([first, second], candidate="DRW-0103")
        self.assertEqual((handed[MODULE].to_drawing, handed[MODULE].to_task), ("DRW-0103", "T01"))

    def test_later_entry_wins_self_then_handover(self) -> None:
        first = _block("DRW-0101", "T09")
        second = _block("DRW-0102", "T09", [
            _entry("DRW-0102", "T09"),
            _entry("DRW-0103", "T01"),
        ])

        before = owner_of("DRW-0101", PREFIX, blocks=[first, second])
        self.assertEqual((before.rule, before.drawing, before.name), (1, "DRW-0102", "T09"))
        after = owner_of("DRW-0101", PREFIX, blocks=[first, second, _block("DRW-0103", "T01")])
        self.assertEqual((after.rule, after.drawing, after.name), (1, "DRW-0103", "T01"))

    def test_registered_target_survives_worktree_drift(self) -> None:
        """承接图的注册事实在注册表里，不在工作树里：同版改写不许把写权退回去。"""
        first = _block("DRW-0101", "T09")
        second = _block("DRW-0102", "T09", [
            _entry("DRW-0102", "T09"),
            _entry("DRW-0103", "T01"),
        ])

        handed = handover_map([first, second],
                              registered={"DRW-0101", "DRW-0102", "DRW-0103"})
        self.assertEqual((handed[MODULE].to_drawing, handed[MODULE].to_task),
                         ("DRW-0103", "T01"))

    def test_shape_errors_are_reported(self) -> None:
        block = _block("DRW-0101", "T09", [
            {"module": MODULE, "to_drawing": "DRW-0103", "to_task": "T01"},
            {"module": "nope", "to_drawing": "0103", "to_task": "1",
             "capability_ref": "x"},
            {"module": MODULE, "to_drawing": "DRW-0103", "to_task": "T99",
             "capability_ref": "x"},
            _entry("DRW-0103", "T01"),
        ])
        third = _block("DRW-0103", "T01")
        codes = [issue.code for issue in handover_issues(block, [third, block])]

        self.assertIn("E_FIELD_MISSING", codes)  # 缺 capability_ref
        self.assertEqual(codes.count("E_ID_FORMAT"), 2)  # 图号与任务号都不合形状
        self.assertEqual([code for code in codes if code == "E_OWNER_UNKNOWN"],
                         ["E_OWNER_UNKNOWN", "E_OWNER_UNKNOWN"])  # 模块没声明 + 承接任务不存在
        self.assertIn("E_OWNER_DUPLICATE", codes)  # 同一条写了两遍

    def test_there_is_no_source_side_handover_table(self) -> None:
        # HANDOVER 只剩只读的自持视图：它不是 dict，也没有 __setitem__。
        self.assertNotIsInstance(ownership.HANDOVER, dict)
        with self.assertRaises(TypeError):
            ownership.HANDOVER["ledger_core"] = ("DRW-0002", "T09")  # type: ignore[index]

    def test_plain_repository_view_is_read_only_and_self_only(self) -> None:
        table = dict(ownership.HANDOVER)
        for module, (drawing, task) in table.items():
            self.assertRegex(drawing, r"^DRW-\d{4}$")
            self.assertRegex(task, r"^T\d{2}$")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
