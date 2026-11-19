"""X-09：注册事实来自账本，registry 只是索引（五条断言，DRW-0002 / T01 D-03、D-05）。

① 只有 registry 条目、没有事件 → 拒；
② 只有 ``drawing.validated`` 事件 → 重复校验放行；
③ 两者 hash 冲突 → ``E_REGISTRY_MISMATCH``（以账本为准）；
④ 同 rev 改内容 → ``E_REVISION_REWRITTEN``；
⑤ 已注册版本带 ``--require-checks`` 且缺一项检查器 → 退 2 并报 ``E_CHECK_MISSING``。

⑤ 的两条门禁用例测的是「检查器缺席即拒」。期望缺项由 ``drawing.CHECK_MODULES``
与**现场可导入**的检查器派生（``EXPECTED_MISSING``），随 T03/T05/T07 每落一项自动
缩小；不写死任何模块名。``ownership`` 由 T02 交付，缺项集合里不应再出现它。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import types
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, ownership, prd_parse
from codist.canonical import sha256_hex
from codist.declarations import drawing_hash
from codist.drawing_registry import append_registry, artifact_bytes
from codist.ledger_store import Ledger

from tests.drawing_support import compliant_drawing, upgrade_to_v7
from tests.support import ROOT, codes_of, drop_closed_milestone
from tests import arch_support

# 门禁用例的沙箱：这些模块用桩顶上，避免真实检查器在最小图纸上产生额外 findings。
# 它不是“缺项集合”的事实源——缺项由下面的 DELIVERED / EXPECTED_MISSING 派生。
STUBS = {
    "checklist": "check",
    "decision": "check",
    "drawing_relations": "check_relations",
    "prd_revision": "check_milestone",
    "ownership": "check_registration",
}

# 期望缺项 = CHECK_MODULES 减去“现场可导入”的检查器（STUBS 的补集方向）。
# T03 落 checklist、T05 落 prd_revision、T07 落 drawing_relations 后，这里自动变小。
ALL_CHECKERS = frozenset(spec.module for spec in drawing.CHECK_MODULES)
DELIVERED = frozenset(
    spec.module for spec in drawing.CHECK_MODULES if drawing.load_checker(spec) is not None
)
EXPECTED_MISSING = ALL_CHECKERS - DELIVERED


def missing_names(messages: list[str]) -> set[str]:
    """从 ``E_CHECK_MISSING`` 的 message 里取出模块名（格式：…：缺 <module>）。"""
    return {message.rsplit("缺 ", 1)[1].strip() for message in messages if "缺 " in message}


def real_prd() -> dict:
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block, findings = prd_parse.parse_document(text)
    assert block is not None and not findings, findings
    return block


def write_stub_modules(modules: dict[str, str]):
    stubs = {}
    for module_name, attribute in modules.items():
        module = types.ModuleType(f"codist.{module_name}")
        setattr(module, attribute, lambda block, findings, root=None: None)
        stubs[f"codist.{module_name}"] = module
    return mock.patch.dict(sys.modules, stubs)


def all_checkers():
    return write_stub_modules(STUBS)


def hidden_checker(module_name: str):
    """让指定模块“缺席”：load_checker 对它返回 None，其余照旧。"""
    real = drawing.load_checker

    def fake(spec):
        return None if spec.module == module_name else real(spec)

    return mock.patch.object(drawing, "load_checker", fake)


def others_than(module_name: str) -> dict[str, str]:
    """除指定模块外的全部检查器 → 桩；与 hidden_checker 合用可精确构造“只缺一项”。"""
    return {spec.module: spec.attr for spec in drawing.CHECK_MODULES if spec.module != module_name}


def registered_block(*, revision: int = 1) -> dict:
    block = compliant_drawing(real_prd())
    block["drawing_id"] = "DRW-9999"
    block["revision"] = revision
    block["tasks"][0]["prerequisite"] = ["prd_registered(PRD-0001,11)"]
    arch_support.pin(block)
    upgrade_to_v7(block)
    block.pop("confirmation", None)
    block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-24T01:00:00.000Z",
        "drawing_hash": drawing_hash(block),
    }
    return block


def make_root(directory: Path) -> Path:
    root = directory / "repo"
    root.mkdir()
    # docs/ 也要复制：drawing.check_file 的里程碑门要读 docs/plan.milestones.json。
    for name in ("prd", "ledger", "docs"):
        shutil.copytree(
            ROOT / name,
            root / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
        )
    # T04 的冻结门会拦住 M1 已收口后的新注册；这组夹具要验证的是收口前的注册语义。
    drop_closed_milestone(root)
    # @7 首次注册要核 ARCH pin；测试 ARCH 覆盖夹具模块，事件写进同一临时账本。
    arch_support.install(root)
    (root / "drawings").mkdir()
    return root


def write_block(root: Path, block: dict) -> Path:
    path = root / "drawings" / f"{block['drawing_id']}.md"
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# 注册门禁夹具\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")
    return path


def add_event(root: Path, block: dict, *, hash_value: str | None = None) -> None:
    payload = {
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": hash_value or drawing_hash(block),
        "json_hash": sha256_hex(artifact_bytes(block)),
        "prd": block["prd"],
        "task_ids": sorted(task["task_id"] for task in block["tasks"]),
    }
    Ledger(root).append(
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        payload,
    )


def add_registry(root: Path, block: dict, *, hash_value: str | None = None) -> None:
    append_registry(
        root,
        {
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": hash_value or drawing_hash(block),
            "prd_hash": block["prd"]["hash"],
            "at": "2026-10-24T00:00:00.000Z",
        },
    )


def run_main(argv: list[str]) -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = drawing.main(argv)
    return code, out.getvalue() + err.getvalue()


class CheckRegistryTest(unittest.TestCase):
    def test_registry_only_is_rejected(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_registry(root, block)
            path = write_block(root, block)
            with all_checkers():
                findings = drawing.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(findings))
            self.assertEqual([item["code"] for item in findings], ["E_REGISTRY_MISMATCH"])
            self.assertFalse((root / "drawings" / "DRW-9999.rev1.json").exists())

    def test_first_registration_without_checkers_is_rejected_by_default(self) -> None:
        """默认门禁（不加 --require-checks）就要求六项齐全；只隐藏一项，缺项集合派生式比对。"""
        target = sorted(spec.module for spec in drawing.CHECK_MODULES)[0]
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            path = write_block(root, block)
            with write_stub_modules(others_than(target)), hidden_checker(target):
                findings = drawing.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertIn("E_CHECK_MISSING", codes_of(findings))
            reported = missing_names(
                [item["message"] for item in findings if item["code"] == "E_CHECK_MISSING"]
            )
            self.assertEqual(reported, {target})
            output = " ".join(item["message"] for item in findings)
            self.assertIn(target, output)
            # T02 的第六项已就位：被隐藏的是派生出来的 target，ownership 不应出现在缺项里。
            if target != "ownership":
                self.assertNotIn("ownership", reported)
            self.assertFalse((root / "drawings" / "DRW-9999.rev1.json").exists())

    def test_checker_derivation_is_self_consistent(self) -> None:
        """不模拟：T02 交付的 ownership 在 DELIVERED 里；缺项集合由代码表现场派生。"""
        self.assertIn("ownership", DELIVERED)
        self.assertEqual(ALL_CHECKERS - DELIVERED, EXPECTED_MISSING)

    def test_event_only_is_accepted(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            path = write_block(root, block)
            before = len(Ledger(root).verified_events())
            self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
            # 重放逐字幂等：旧事件缺 milestone 也不许往账本追加（真账本不能因校验长胖）。
            self.assertEqual(len(Ledger(root).verified_events()), before, "重复校验不追加事件")
            self.assertTrue((root / "drawings" / "DRW-9999.rev1.json").is_file())
            registry = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(len(registry["entries"]), 1)

    def test_hash_conflict_is_a_registry_mismatch(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            add_registry(root, block, hash_value="0" * 64)
            path = write_block(root, block)
            findings = drawing.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(findings))
            self.assertEqual([item["code"] for item in findings], ["E_REGISTRY_MISMATCH"])

    def test_same_revision_with_new_content_is_rejected(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block, hash_value="0" * 64)
            path = write_block(root, block)
            findings = drawing.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertIn("E_REVISION_REWRITTEN", codes_of(findings))

    def test_require_checks_rejects_one_missing_checker(self) -> None:
        """已注册版本 + --require-checks：只隐藏一项，缺项集合必须恰为 {target}。"""
        target = sorted(spec.module for spec in drawing.CHECK_MODULES)[0]
        block = registered_block(revision=12)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            add_registry(root, block)
            path = write_block(root, block)
            with write_stub_modules(others_than(target)), hidden_checker(target):
                code, output = run_main(
                    ["check", str(path), "--root", str(root), "--require-checks"]
                )
        self.assertEqual(code, 2, output)
        self.assertIn("E_CHECK_MISSING", output)
        reported = {
            line.rsplit("缺 ", 1)[1].strip()
            for line in output.splitlines()
            if line.startswith("E_CHECK_MISSING") and "缺 " in line
        }
        self.assertEqual(reported, {target})
        if target != "ownership":
            self.assertNotIn("ownership", reported)

    def test_single_drawing_check_does_not_shrink_global_owners(self) -> None:
        """单图 check 写仓库级 OWNERS：跑前跑后条目数不得减少（A4 复核发现的回归）。"""
        block = registered_block()
        block["tasks"][0]["declarations"]["owners"] = [
            {"path": "docs/PROGRESS.md", "owner": "DRW-9999/T01", "reason": "进度表"}
        ]
        block["confirmation"]["drawing_hash"] = drawing_hash(block)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            path = write_block(root, block)
            (root / "OWNERS.json").write_text(
                json.dumps(
                    {
                        "schema": "codist/owners@1",
                        "entries": [
                            {"path": "AGENTS.md", "owner": "DRW-0002/T06", "reason": "规则"},
                            {"path": "docs/HANDOFF.md", "owner": "DRW-0002/T06", "reason": "交接"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            before = {entry.path for entry in ownership.load_owners(root)}
            self.assertEqual(len(before), 2)
            findings = drawing.check_file(path, root=root, today=date(2026, 11, 19))
            self.assertEqual(findings, [])
            after = {entry.path: entry.owner for entry in ownership.load_owners(root)}
        self.assertEqual(len(after), 3)
        self.assertTrue(before <= set(after))
        self.assertEqual(after["docs/PROGRESS.md"], "DRW-9999/T01")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
