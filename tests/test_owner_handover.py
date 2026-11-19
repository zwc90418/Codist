"""T02 的跨图自检：两图注册序、DEC-01 移交表、模拟 rev24 后的属主与入口链。

不写任何文件：两张真图与 ``drawings/REGISTRY.json`` 只读；临时副本用完即删。
"""

from __future__ import annotations

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import ownership
from codist.drawing_parse import parse_document
from codist.ownership import (HANDOVER, Owner, handover_map, owner_of,
                              registered_blocks)

ROOT = Path(__file__).resolve().parents[1]

# DEC-01 的六个同名模块 → 本图承接任务。
EXPECTED = {
    "drawing": "T01",
    "scope_drift": "T02",
    "prd": "T08",
    "ledger": "T09",
    "ledger_core": "T09",
    "dsh_bridge": "T06",
}


def read(name: str) -> dict:
    block, findings = parse_document((ROOT / name).read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def registered_targets() -> dict[str, tuple[str, str]]:
    """模块 → 承接图/任务：读注册产物里的 handover（生效的那一条）。

    这组断言原来钉的是“rev24 之前六个模块都归 0002”的快照；0003 注册后那几个模块
    已经按 REQ-73 交出去了，所以期望值必须从注册产物派生，不能写死。
    """
    return {module: (entry.to_drawing, entry.to_task)
            for module, entry in handover_map([
                block for block in registered_blocks(ROOT)
                if block.get("drawing_id") in {"DRW-0001", "DRW-0002", "DRW-0003", "DRW-0004", "DRW-0005"}
            ]).items()}


def registry_order() -> list[str]:
    data = json.loads((ROOT / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
    order: list[str] = []
    for entry in data["entries"]:
        if entry["drawing_id"] not in order:
            order.append(entry["drawing_id"])
    return order


def drop_modules(block: dict, modules: tuple[str, ...]) -> dict:
    """模拟 rev24：删 6 个模块声明，只留 authority_of 里的符号引用。"""
    revision = copy.deepcopy(block)
    architecture = revision["architecture"]
    architecture["modules"] = [
        module for module in architecture["modules"] if module["id"] not in modules
    ]
    return revision


class OwnerHandoverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.first = read("drawings/DRW-0001.md")
        cls.second = read("drawings/DRW-0002.md")
        cls.blocks = [cls.first, cls.second]

    def test_registration_order_is_0001_then_0002(self) -> None:
        self.assertEqual(registry_order()[:2], ["DRW-0001", "DRW-0002"])
        self.assertEqual(self.first["drawing_id"], "DRW-0001")
        self.assertEqual(self.second["drawing_id"], "DRW-0002")

    def test_six_shared_modules_follow_the_handover_chain(self) -> None:
        second_modules = {module["id"]: module["path_prefix"]
                          for module in self.second["architecture"]["modules"]}
        for module, task in EXPECTED.items():
            with self.subTest(module=module):
                prefix = second_modules[module]
                target_drawing, target_task = registered_targets().get(
                    module, ("DRW-0002", task))
                from_first = owner_of("DRW-0001", prefix, blocks=self.blocks)
                from_second = owner_of("DRW-0002", prefix, blocks=self.blocks)
                self.assertEqual((from_first.rule, from_first.drawing, from_first.name),
                                 (1, target_drawing, target_task))
                self.assertEqual(from_first, from_second)
                # 自持视图：DRW-0014 注册后按 handover 收归 prd / ledger_core（M4.3），
                # DRW-0015 rev2 再按 handover 收归 prd（M5 的 prd confirm）；
                # DRW-0016 注册后 drawing/prd 归 M6 的 T04/T02；
                # DRW-0021 rev1（seq247）的 handover 再把 ledger_core 交给 T06。
                # 这是当前注册产物的快照，移交再变时同步改这里。
                # 同号任务不串图：承接方读的是 (承接图, 承接任务) 对。
                self.assertEqual(
                    HANDOVER[module],
                    {"drawing": ("DRW-0016", "T04"),
                     "prd": ("DRW-0016", "T02"),
                     "ledger_core": ("DRW-0021", "T06")}.get(module, ("DRW-0002", task)),
                )

    def test_later_registered_handover_wins_on_colliding_task_ids(self) -> None:
        """同号任务跨图解析必须确定：按注册顺序后写的移交覆盖先写的，任务要和图成对读。

        DRW-0016 的 T02/T03/T04 与 DRW-0015/DRW-0014 的 T02/T05/T04 撞号。若只按
        task id 解析、或“先注册先赢”，同一个模块会落到不确定的任务上。这里用两条
        合成移交锁住规则：承接方是 (to_drawing, to_task) 对，注册序最后的图胜出。
        """
        first = {"drawing_id": "DRW-0015", "handover": [{
            "module": "shared", "to_drawing": "DRW-0015", "to_task": "T02",
            "capability_ref": "synthetic:first"}]}
        second = {"drawing_id": "DRW-0016", "handover": [{
            "module": "shared", "to_drawing": "DRW-0016", "to_task": "T02",
            "capability_ref": "synthetic:second"}]}
        resolved = handover_map([first, second])["shared"]
        self.assertEqual((resolved.to_drawing, resolved.to_task), ("DRW-0016", "T02"))
        self.assertEqual(resolved.capability_ref, "synthetic:second")
        # 输入顺序就是注册顺序；倒序是确定的另一条结果，不是随机或按 task id 猜。
        reversed_resolved = handover_map([second, first])["shared"]
        self.assertEqual((reversed_resolved.to_drawing, reversed_resolved.to_task),
                         ("DRW-0015", "T02"))

    def test_no_module_is_owned_by_both_drawings(self) -> None:
        declaring: dict[str, set[str]] = {}
        prefixes: dict[str, str] = {}
        for block in self.blocks:
            for item in block["architecture"]["modules"]:
                prefixes[item["id"]] = item["path_prefix"]
                declaring.setdefault(item["id"], set()).add(block["drawing_id"])
        for module, prefix in prefixes.items():
            with self.subTest(module=module):
                try:
                    owner = owner_of("DRW-0001", prefix, blocks=self.blocks)
                except ownership.OwnershipError as exc:
                    # @1 旧图里 ledger_store 被 T01/T02 两个任务引用，是 DEC-03 的存量冲突；
                    # 新口径只在声明了 owners 的图上判（check_registration）。
                    self.assertEqual((exc.code, module), ("E_OWNER_DUPLICATE", "ledger_store"))
                    continue
                target = registered_targets().get(module)
                expected = (target[0] if target
                            else ("DRW-0010" if module == "ledger_store"
                                  else "DRW-0002" if declaring[module] == {"DRW-0002"} else "DRW-0001"))
                self.assertEqual(owner.drawing, expected)
                self.assertEqual(len(declaring[module]), 2 if module in EXPECTED else 1)

    def test_module_tests_follow_the_module_owner(self) -> None:
        for test_path, module in (
            ("tests/test_drawing.py", "drawing"),
            ("tests/test_scope_drift.py", "scope_drift"),
            ("tests/test_prd.py", "prd"),
            ("tests/test_ledger_split.py", "ledger"),
            ("tests/test_dsh_bridge.py", "dsh_bridge"),
        ):
            with self.subTest(path=test_path):
                owner = owner_of("DRW-0001", test_path, blocks=self.blocks)
                drawing, task = registered_targets().get(
                    module, ("DRW-0002", EXPECTED[module]))
                self.assertEqual((owner.kind, owner.drawing, owner.name),
                                 ("test", drawing, task))

    def test_simulated_rev24_keeps_write_power_in_0002(self) -> None:
        revision = drop_modules(self.first, tuple(EXPECTED))
        self.assertEqual(len(revision["architecture"]["modules"]),
                         len(self.first["architecture"]["modules"]) - len(EXPECTED))
        for module in EXPECTED:
            self.assertNotIn(module, [item["id"] for item in revision["architecture"]["modules"]])
        # authority_of 只作引用：6 个模块的符号仍留在 0001 里，但不授予写权。
        symbols = [symbol for task in revision["tasks"]
                   for symbol in task.get("declarations", {}).get("authority_of", [])]
        for symbol in ("drawing#main", "scope_drift#check", "prd#main", "ledger#main",
                       "ledger_core#verify_chain", "dsh_bridge#main"):
            self.assertIn(symbol, symbols)
        second_modules = {module["id"]: module["path_prefix"]
                          for module in self.second["architecture"]["modules"]}
        for module, task in EXPECTED.items():
            with self.subTest(module=module):
                owner = owner_of("DRW-0001", second_modules[module],
                                 blocks=[revision, self.second])
                self.assertIsInstance(owner, Owner)
                drawing, target_task = registered_targets().get(module, ("DRW-0002", task))
                self.assertEqual((owner.drawing, owner.name), (drawing, target_task))

    def test_entrypoint_chain_lives_on_0002(self) -> None:
        second_entries = {entry["id"]: entry for entry in self.second["architecture"]["entrypoints"]}
        self.assertEqual(second_entries["EP-01"]["created_by"], "T01")
        self.assertEqual(second_entries["EP-07"]["created_by"], "T02")
        self.assertEqual(second_entries["EP-08"]["created_by"], "T08")
        self.assertEqual(second_entries["EP-06"]["created_by"], "T09")
        # 模拟 rev24：0001 把 4 条重复入口与它们的 wiring 让出。
        released = {"{python} -m codist.drawing check", "{python} -m codist.scope_drift check",
                    "{python} -m codist.prd check", "{python} -m codist.ledger verify"}
        revision = copy.deepcopy(self.first)
        revision["architecture"]["entrypoints"] = [
            entry for entry in revision["architecture"]["entrypoints"]
            if not any(entry["invoke"].startswith(released) for released in released)
        ]
        revision["architecture"]["wiring"] = [
            edge for edge in revision["architecture"]["wiring"]
            if not edge["id"] in {"W-03", "W-11", "W-20", "W-21"}
        ]
        remaining = " ".join(entry["invoke"] for entry in revision["architecture"]["entrypoints"])
        for command in released:
            self.assertNotIn(command, remaining)
        # 引用形式的入口（``ref``）不创建命令，也没有 ``invoke``：只比对创建形式的入口。
        still_there = " ".join(
            entry["invoke"] for entry in second_entries.values() if "invoke" in entry
        )
        for command in released:
            self.assertIn(command, still_there)

    def test_registration_is_quiet_on_both_drawings(self) -> None:
        for block in self.blocks:
            with self.subTest(drawing=block["drawing_id"]):
                findings: list[dict] = []
                ownership.check_registration(block, findings)
                self.assertEqual(findings, [])

    def test_materialized_table_matches_the_drawing(self) -> None:
        # rev20 把 docs/DRAWING-CODES.md 的 owners 条目转交 DRW-0008/T03，0002 从 33 变 32。
        self.assertEqual(len(ownership.owner_entries(self.second)), 32)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            shutil.copytree(ROOT / "drawings", root / "drawings",
                            ignore=shutil.ignore_patterns("__pycache__", "*.tmp"))
            for block in ownership.registered_blocks(ROOT):
                ownership.write_owners(block, root=root)
            path = root / "OWNERS.json"
            materialized = path.read_bytes()
            self.assertEqual(materialized, (ROOT / "OWNERS.json").read_bytes())
            repeated = ownership.write_owners(self.second, root=root)
            self.assertIsNotNone(repeated)
            self.assertEqual(repeated.read_bytes(), materialized)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
