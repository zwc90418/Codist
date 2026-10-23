"""X-09：注册事实来自账本，registry 只是索引（五条断言，DRW-0002 / T01 D-03、D-05）。

① 只有 registry 条目、没有事件 → 拒；
② 只有 ``drawing.validated`` 事件 → 重复校验放行；
③ 两者 hash 冲突 → ``E_REGISTRY_MISMATCH``（以账本为准）；
④ 同 rev 改内容 → ``E_REVISION_REWRITTEN``；
⑤ 已注册版本带 ``--require-checks`` 且缺一项检查器 → 退 2 并报 ``E_CHECK_MISSING``。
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
from pathlib import Path
from unittest import mock

from codist import drawing, prd_parse
from codist.canonical import sha256_hex
from codist.declarations import drawing_hash
from codist.drawing_registry import append_registry, artifact_bytes
from codist.ledger_store import Ledger

from tests.drawing_support import minimal_drawing
from tests.support import ROOT, codes_of

STUBS = {
    "checklist": "check",
    "decision": "check",
    "drawing_relations": "check_relations",
    "prd_revision": "check_milestone",
    "ownership": "check_registration",
}


def real_prd() -> dict:
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block, findings = prd_parse.parse_document(text)
    assert block is not None and not findings, findings
    return block


def write_stub_modules(modules: dict[str, str]):
    stubs = {}
    for module_name, attribute in modules.items():
        module = types.ModuleType(f"codist.{module_name}")
        setattr(module, attribute, lambda block, findings: None)
        stubs[f"codist.{module_name}"] = module
    return mock.patch.dict(sys.modules, stubs)


def all_checkers():
    return write_stub_modules(STUBS)


def registered_block(*, revision: int = 1) -> dict:
    block = minimal_drawing(real_prd(), schema="codist/drawing@2")
    block["drawing_id"] = "DRW-0009"
    block["revision"] = revision
    block["tasks"][0]["prerequisite"] = ["prd_registered(PRD-0001,11)"]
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
    for name in ("prd", "ledger"):
        shutil.copytree(
            ROOT / name,
            root / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
        )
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
                findings = drawing.check_file(path, root=root)
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(findings))
            self.assertEqual([item["code"] for item in findings], ["E_REGISTRY_MISMATCH"])
            self.assertFalse((root / "drawings" / "DRW-0009.rev1.json").exists())

    def test_first_registration_without_checkers_is_rejected_by_default(self) -> None:
        """默认门禁（不加 --require-checks）就要求六项齐全。"""
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            path = write_block(root, block)
            findings = drawing.check_file(path, root=root)
            self.assertIn("E_CHECK_MISSING", codes_of(findings))
            messages = " ".join(item["message"] for item in findings)
            self.assertIn("checklist", messages)
            self.assertIn("ownership", messages)
            self.assertFalse((root / "drawings" / "DRW-0009.rev1.json").exists())

    def test_event_only_is_accepted(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            path = write_block(root, block)
            before = len(Ledger(root).verified_events())
            self.assertEqual(drawing.check_file(path, root=root), [])
            self.assertEqual(len(Ledger(root).verified_events()), before, "重复校验不追加事件")
            self.assertTrue((root / "drawings" / "DRW-0009.rev1.json").is_file())
            registry = json.loads((root / "drawings" / "REGISTRY.json").read_text(encoding="utf-8"))
            self.assertEqual(len(registry["entries"]), 1)

    def test_hash_conflict_is_a_registry_mismatch(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            add_registry(root, block, hash_value="0" * 64)
            path = write_block(root, block)
            findings = drawing.check_file(path, root=root)
            self.assertIn("E_REGISTRY_MISMATCH", codes_of(findings))
            self.assertEqual([item["code"] for item in findings], ["E_REGISTRY_MISMATCH"])

    def test_same_revision_with_new_content_is_rejected(self) -> None:
        block = registered_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block, hash_value="0" * 64)
            path = write_block(root, block)
            findings = drawing.check_file(path, root=root)
            self.assertIn("E_REVISION_REWRITTEN", codes_of(findings))

    def test_require_checks_rejects_one_missing_checker(self) -> None:
        block = registered_block(revision=12)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            add_event(root, block)
            add_registry(root, block)
            path = write_block(root, block)
            present = {name: attr for name, attr in STUBS.items() if name != "ownership"}
            with write_stub_modules(present):
                code, output = run_main(
                    ["check", str(path), "--root", str(root), "--require-checks"]
                )
            self.assertEqual(code, 2, output)
            self.assertIn("E_CHECK_MISSING", output)
            self.assertIn("ownership", output)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
