"""AC-92 的补充断言（DRW-0004/T01 C-16）。

只读：临时根 + 内存块，不碰真账本、真图纸或 tests/ 夹具。

覆盖三条 AC-92 行为：
1. 收口后的图再以新 revision 进 check → E_SCOPE_FROZEN（拒派工/拒注册）；
2. 移交记录只有在承接图已注册时才改变属主；未注册的承接图不改变；
3. 同一模块两图都声明且无移交 → E_OWNER_DUPLICATE；有移交后不再报；
4. 属主派生只读机器块，源码常量（这里用任意额外字段模拟）不参与。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import drawing, ownership, scope_drift
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger


def block(drawing_id: str, revision: int = 1, handover: list[dict] | None = None) -> dict:
    value = {
        "drawing_id": drawing_id,
        "revision": revision,
        "title": f"{drawing_id} fixture",
        "milestone": "M2",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
        "tasks": [{"task_id": "T01", "kind": "build",
                   "declarations": {"authority_of": ["demo#main"]}}],
        "architecture": {
            "modules": [
                {
                    "id": "demo",
                    "layer": "domain",
                    "path_prefix": "src/codist/demo.py",
                    "responsibility": "fixture",
                    "change_reason": "fixture",
                }
            ]
        },
    }
    if handover:
        value["handover"] = handover
    return value


def register(root: Path, value: dict) -> None:
    Ledger(root).append(
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": value["drawing_id"], "rev": value["revision"]},
        {
            "drawing_id": value["drawing_id"],
            "revision": value["revision"],
            "drawing_hash": drawing_hash(value),
            "json_hash": "0" * 64,
            "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
            "task_ids": ["T01"],
        },
    )


def write_registry(root: Path, blocks: list[dict]) -> None:
    path = root / "drawings" / "REGISTRY.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema": "codist/drawing-registry@1",
                "entries": [
                    {
                        "drawing_id": item["drawing_id"],
                        "revision": item["revision"],
                        "drawing_hash": drawing_hash(item),
                    }
                    for item in blocks
                ],
            }
        ),
        encoding="utf-8",
    )


class ClosedDrawingTest(unittest.TestCase):
    def test_closed_drawing_refuses_a_new_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # check_file 读 PRD 前会先取已校验事件；放一份最小 PRD 让流程走到冻结门。
            (root / "prd").mkdir()
            (root / "prd" / "PRD-0001.md").write_text(
                "# fixture\n\n```codist-prd\n"
                + json.dumps(
                    {
                        "schema": "codist/prd@1",
                        "prd_id": "PRD-0001",
                        "revision": 1,
                        "title": "fixture",
                        "requirements": [],
                        "acceptance": [],
                    }
                )
                + "\n```\n",
                encoding="utf-8",
            )
            registered = block("DRW-9001", 1)
            registered["tasks"] = []  # 本测试只判冻结门，不判收口任务的受理状态
            register(root, registered)
            candidate = block("DRW-9001", 2)
            path = root / "drawings" / "DRW-9001.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "# fixture\n\n```codist-drawing\n"
                + json.dumps(candidate, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8",
            )
            # 反证：收口前同一条路径不报冻结（否则下面的断言是空绿）。
            before = [item["code"] for item in drawing.check_file(path, stage="full", root=root)]
            self.assertNotIn("E_SCOPE_FROZEN", before)
            drawing.close_drawing(
                registered, root, reason="fixture close", capability_ref="fixture@1"
            )
            findings = drawing.check_file(path, stage="full", root=root)
            codes = [item["code"] for item in findings]
            self.assertIn("E_SCOPE_FROZEN", codes, findings)


class HandoverOwnerTest(unittest.TestCase):
    def test_close_refuses_an_unregistered_block(self) -> None:
        """收口任务未完成（块还没注册）时不能写 drawing.closed / 移交快照。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = block("DRW-9001")
            source["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            with self.assertRaises(drawing.DrawingStateError):
                drawing.close_drawing(
                    source, root, reason="fixture close", capability_ref="fixture@1"
                )
            self.assertEqual(list((root / "ledger").glob("*.jsonl")), [])

    def test_close_refuses_until_the_closing_task_is_accepted(self) -> None:
        """已注册但收口任务未受理 → 不能声明移交；受理后才写 drawing.closed。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            value = block("DRW-9001")
            value["tasks"] = [{"task_id": "T05", "kind": "integration",
                               "declarations": {"authority_of": ["demo#main"]}}]
            value["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            register(root, value)
            with self.assertRaises(drawing.DrawingStateError) as caught:
                drawing.close_drawing(
                    value, root, reason="fixture close", capability_ref="fixture@1"
                )
            self.assertIn("T05", str(caught.exception))
            self.assertEqual(
                [event["type"] for event in Ledger(root).verified_events()],
                ["drawing.validated"],
            )
            Ledger(root).append(
                "task.accepted",
                {"role": "supervisor", "id": "codist.supervisor"},
                {"kind": "task", "id": "T05"},
                {"task_id": "T05", "drawing_id": "DRW-9001"},
            )
            closed = drawing.close_drawing(
                value, root, reason="fixture close", capability_ref="fixture@1"
            )
            self.assertEqual([entry["module"] for entry in closed["payload"]["handover"]],
                             ["demo"])

    def test_handover_is_not_effective_before_the_closing_task_is_accepted(self) -> None:
        """REQ-73 的真实路径：收口事实未成立时，已注册 handover 也不得改变 owner_of。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = block("DRW-9001")
            source["milestone"] = "M9"
            source["tasks"] = [{"task_id": "T05", "kind": "integration",
                               "declarations": {"authority_of": ["demo#main"]}}]
            source["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            receiver = block("DRW-9002")
            receiver["milestone"] = "M9"
            register(root, source)
            register(root, receiver)
            with self.assertRaises(ownership.OwnershipError) as caught:
                ownership.owner_of(
                    "DRW-9001", "src/codist/demo.py", root=root,
                    blocks=[source, receiver],
                )
            self.assertEqual(caught.exception.code, "E_OWNER_DUPLICATE")
            # 旧格式（payload 没有 drawing_id）的 task.accepted 与进度视图同口径。
            Ledger(root).append(
                "task.accepted",
                {"role": "supervisor", "id": "codist.supervisor"},
                {"kind": "task", "id": "T05"},
                {"task_id": "T05"},
            )
            owner = ownership.owner_of(
                "DRW-9001", "src/codist/demo.py", root=root,
                blocks=[source, receiver],
            )
            self.assertEqual((owner.drawing, owner.name), ("DRW-9002", "T01"))

    def test_corrupt_ledger_fails_closed_for_handover(self) -> None:
        """账本存在但不可验证时不能把移交当有效（fail-closed）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = block("DRW-9001")
            source["milestone"] = "M9"
            source["tasks"] = [{"task_id": "T05", "kind": "integration",
                               "declarations": {"authority_of": ["demo#main"]}}]
            source["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            receiver = block("DRW-9002")
            receiver["milestone"] = "M9"
            (root / "ledger").mkdir()
            (root / "ledger" / "HEAD.json").write_text("{not-json", encoding="utf-8")
            with self.assertRaises(ownership.OwnershipError) as caught:
                ownership.owner_of(
                    "DRW-9001", "src/codist/demo.py", root=root,
                    blocks=[source, receiver],
                )
            self.assertEqual(caught.exception.code, "E_OWNER_DUPLICATE")

    def test_archive_only_ledger_fails_closed_for_handover(self) -> None:
        """只剩 archive 段、current/HEAD 缺失：账本存在但不可验证，不能放行移交。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = block("DRW-9001")
            source["milestone"] = "M9"
            source["tasks"] = [{"task_id": "T05", "kind": "integration",
                               "declarations": {"authority_of": ["demo#main"]}}]
            source["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            receiver = block("DRW-9002")
            receiver["milestone"] = "M9"
            (root / "ledger" / "archive").mkdir(parents=True)
            (root / "ledger" / "archive" / "0001.jsonl").write_text("{}\n", encoding="utf-8")
            with self.assertRaises(ownership.OwnershipError) as caught:
                ownership.owner_of(
                    "DRW-9001", "src/codist/demo.py", root=root,
                    blocks=[source, receiver],
                )
            self.assertEqual(caught.exception.code, "E_OWNER_DUPLICATE")

    def test_owner_of_uses_the_target_root_milestone_fact(self) -> None:
        """root 指向的仓库有 milestone.closed 时移交生效，不读当前 cwd 的账本。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = block("DRW-9001")
            source["milestone"] = "M9"
            source["tasks"] = [{"task_id": "T05", "kind": "integration",
                               "declarations": {"authority_of": ["demo#main"]}}]
            source["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            receiver = block("DRW-9002")
            receiver["milestone"] = "M9"
            Ledger(root).append(
                "milestone.closed",
                {"role": "validator", "id": "codist.closure"},
                {"kind": "milestone", "id": "M9"},
                {"milestone_id": "M9", "evidence_digest": "0" * 64},
            )
            owner = ownership.owner_of(
                "DRW-9001", "src/codist/demo.py", root=root,
                blocks=[source, receiver],
            )
            self.assertEqual((owner.drawing, owner.name), ("DRW-9002", "T01"))

    def test_unregistered_receiver_does_not_take_the_module(self) -> None:
        source = block("DRW-9001")
        receiver = block("DRW-9002")
        source["handover"] = [{
            "module": "demo",
            "to_drawing": "DRW-9002",
            "to_task": "T01",
            "capability_ref": "operator@fixture#handover",
        }]
        resolved = ownership.handover_map([source], registered={"DRW-9001"})
        self.assertNotIn("demo", resolved)
        resolved = ownership.handover_map([source, receiver], registered={"DRW-9001", "DRW-9002"})
        self.assertEqual((resolved["demo"].to_drawing, resolved["demo"].to_task),
                         ("DRW-9002", "T01"))

    def test_registered_receiver_owns_the_module_and_source_constants_do_not_matter(self) -> None:
        source = block("DRW-9001")
        receiver = block("DRW-9002")
        source["handover"] = [{
            "module": "demo",
            "to_drawing": "DRW-9002",
            "to_task": "T01",
            "capability_ref": "operator@fixture#handover",
        }]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # 源码里放一个“移交常量”，属主派生不得读它（REQ-73 / AC-92）。
            (root / "src" / "codist").mkdir(parents=True)
            (root / "src" / "codist" / "demo.py").write_text(
                "HANDOVER = {'demo': ('DRW-9999', 'T01')}\n", encoding="utf-8"
            )
            owner = ownership.owner_of(
                "DRW-9001", "src/codist/demo.py", root=root,
                blocks=[source, receiver],
            )
            self.assertEqual((owner.drawing, owner.name), ("DRW-9002", "T01"))
            # 注册产物保持不变，只改源码常量：属主派生仍不变。
            (root / "src" / "codist" / "demo.py").write_text(
                "HANDOVER = {'demo': ('DRW-9998', 'T02')}\n", encoding="utf-8"
            )
            self.assertEqual(
                ownership.owner_of(
                    "DRW-9001", "src/codist/demo.py", root=root,
                    blocks=[source, receiver],
                ),
                owner,
            )
            # 只改块里的 handover 才会改属主；源码常量改动不参与。
            source["handover"][0]["to_task"] = "T02"
            self.assertEqual(
                ownership.handover_map([source, receiver], registered={"DRW-9002"})["demo"].to_task,
                "T02",
            )

    def test_two_declarations_without_handover_are_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            receiver = block("DRW-9002")
            write_registry(root, [receiver])
            (root / "drawings" / "DRW-9002.md").write_text(
                "# fixture\n\n```codist-drawing\n"
                + json.dumps(receiver, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8",
            )
            candidate = block("DRW-9003")
            findings: list[dict[str, str]] = []
            ownership.check_registration(candidate, findings, root)
            self.assertIn("E_OWNER_DUPLICATE", [item["code"] for item in findings], findings)

            candidate["handover"] = [{
                "module": "demo",
                "to_drawing": "DRW-9002",
                "to_task": "T01",
                "capability_ref": "operator@fixture#handover",
            }]
            findings = []
            ownership.check_registration(candidate, findings, root)
            self.assertNotIn("E_OWNER_DUPLICATE", [item["code"] for item in findings], findings)


class ScopeDriftConsumerTest(unittest.TestCase):
    """F-12：冲突必须经 scope_drift.check 的消费面变成阻断，不只看 owner_of。"""

    def _root(self, tmp: Path, *, corrupt: bool, created: str | None = None,
              closed: bool = False, module_prefix: str = "src/codist/demo.py") -> Path:
        root = tmp
        source = block("DRW-9001")
        source["milestone"] = "M9"
        source["architecture"]["modules"][0]["path_prefix"] = module_prefix
        source["tasks"] = [{
            "task_id": "T05", "kind": "integration",
            "declarations": {"authority_of": ["demo#main"]},
        }]
        if created is not None:
            source["tasks"][0]["declarations"]["created"] = [
                {"path": created, "reason": "fixture created"}
            ]
        source["handover"] = [{
            "module": "demo",
            "to_drawing": "DRW-9002",
            "to_task": "T01",
            "capability_ref": "operator@fixture#handover",
        }]
        receiver = block("DRW-9002")
        receiver["milestone"] = "M9"
        receiver["architecture"]["modules"][0]["path_prefix"] = module_prefix
        for value in (source, receiver):
            path = root / "drawings" / f"{value['drawing_id']}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "# fixture\n\n```codist-drawing\n"
                + json.dumps(value, ensure_ascii=False)
                + "\n```\n",
                encoding="utf-8",
            )
        write_registry(root, [source, receiver])
        (root / "base.txt").write_text("src/codist/demo.py\n", encoding="utf-8")
        if corrupt:
            (root / "ledger").mkdir()
            (root / "ledger" / "HEAD.json").write_text("{not-json", encoding="utf-8")
        elif closed:
            Ledger(root).append(
                "milestone.closed",
                {"role": "validator", "id": "codist.closure"},
                {"kind": "milestone", "id": "M9"},
                {"milestone_id": "M9", "evidence_digest": "0" * 64},
            )
        else:
            # 账本存在但没有 M9 的收口事实：不能当成“无账本夹具”放行。
            Ledger(root).append(
                "drawing.validated",
                {"role": "validator", "id": "codist.drawing"},
                {"kind": "drawing", "id": "DRW-9001", "rev": 1},
                {
                    "drawing_id": "DRW-9001",
                    "revision": 1,
                    "drawing_hash": drawing_hash(source),
                    "json_hash": "0" * 64,
                    "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
                    "task_ids": ["T05"],
                },
            )
        return root

    def _diff(self, root: Path, path: str, *, new: bool = False) -> None:
        if new:
            text = (
                f"diff --git a/{path} b/{path}\nnew file mode 100644\n"
                f"--- /dev/null\n+++ b/{path}\n@@ -0,0 +1 @@\n+x\n"
            )
        else:
            text = (
                f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
                "@@ -1 +1 @@\n-old\n+new\n"
            )
        (root / "change.diff").write_text(text, encoding="utf-8")

    def _findings(self, root: Path) -> list[dict]:
        return scope_drift.check(
            "change.diff", "drawings/DRW-9001.md", "T05",
            root=str(root), baseline="base.txt",
        )

    def _codes(self, root: Path) -> list[str]:
        return [item["code"] for item in self._findings(root)]

    def test_archive_only_ledger_modification_is_a_blocking_duplicate(self) -> None:
        """只剩 archive 段（current/HEAD 缺失）时，scope_drift.check 也必须阻断。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(Path(tmp), corrupt=False)
            (root / "ledger" / "current.jsonl").unlink()
            (root / "ledger" / "HEAD.json").unlink(missing_ok=True)
            (root / "ledger" / "archive").mkdir(parents=True, exist_ok=True)
            (root / "ledger" / "archive" / "0001.jsonl").write_text("{}\n", encoding="utf-8")
            self._diff(root, "src/codist/demo.py")
            findings = self._findings(root)
            self.assertTrue(any(
                item["code"] == "E_OWNER_DUPLICATE" for item in findings
            ), findings)

    def test_corrupt_ledger_modification_is_a_blocking_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(Path(tmp), corrupt=True)
            self._diff(root, "src/codist/demo.py")
            self.assertIn("E_OWNER_DUPLICATE", self._codes(root))

    def test_unclosed_handover_modification_is_a_blocking_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(Path(tmp), corrupt=False)  # M9 未收口
            self._diff(root, "src/codist/demo.py")
            self.assertIn("E_OWNER_DUPLICATE", self._codes(root))

    def test_closed_milestone_handover_changes_the_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(Path(tmp), corrupt=False, closed=True)
            self._diff(root, "src/codist/demo.py")
            codes = self._codes(root)
            self.assertNotIn("E_OWNER_DUPLICATE", codes)
            self.assertIn("E_SCOPE_DRIFT", codes)

    def test_file_created_conflict_is_a_blocking_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(
                Path(tmp), corrupt=True, created="src/codist/demo/new.py",
                module_prefix="src/codist/demo/",
            )
            self._diff(root, "src/codist/demo/new.py", new=True)
            findings = self._findings(root)
            self.assertTrue(any(
                item["code"] == "E_OWNER_DUPLICATE"
                and item["path"] == "src/codist/demo/new.py"
                and item["line"] == 0
                for item in findings
            ), findings)

    def test_directory_created_conflict_is_a_blocking_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._root(
                Path(tmp), corrupt=True, created="src/codist/",
                module_prefix="src/codist/",
            )
            self._diff(root, "src/codist/new.py", new=True)
            findings = self._findings(root)
            self.assertTrue(any(
                item["code"] == "E_OWNER_DUPLICATE"
                and item["path"] == "src/codist/demo.py"
                and item["line"] == 0
                for item in findings
            ), findings)


if __name__ == "__main__":
    unittest.main()
