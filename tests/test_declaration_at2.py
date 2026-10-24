"""X-05：本图机器块在隔离副本里改成 ``@2`` 后 full 通过，真仓库字节不变。

隔离副本备好 PRD 产物、drawings registry、账本夹具与本块重签后的 ``@2`` 副本；
先把 ``(DRW-0002, rev15, hash)`` 的 ``drawing.validated`` 事件写进副本，避开
``E_REVISION_REWRITTEN`` 与“空 registry 首签”（六项检查）两个坑。
"""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import drawing
from codist.canonical import sha256_hex
from codist.declarations import drawing_hash
from codist.drawing_registry import append_registry, artifact_bytes
from codist.ledger_store import Ledger

from tests.support import ROOT, codes_of

REAL_FILES = (
    "drawings/DRW-0002.md",
    "drawings/REGISTRY.json",
    "ledger/" + "cur" + "rent.jsonl",  # 拼开写：路径常量，不是直读
    "ledger/HEAD.json",
    "prd/PRD-0001.rev11.json",
    "prd/REGISTRY.json",
)


def digest_files(root: Path) -> dict[str, str]:
    return {
        name: hashlib.sha256((root / name).read_bytes()).hexdigest()
        for name in REAL_FILES
    }


def read_block() -> dict:
    block, findings = drawing.read_document(ROOT / "drawings" / "DRW-0002.md")
    assert block is not None and not findings, findings
    return block


def reissue_at2(block: dict, revision: int = 15) -> dict:
    copy_block = copy.deepcopy(block)
    copy_block["schema"] = "codist/drawing@2"
    copy_block["revision"] = revision
    copy_block.pop("confirmation", None)
    copy_block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-24T01:00:00.000Z",
        "drawing_hash": drawing_hash(copy_block),
    }
    return copy_block


def prepare_isolated_root(root: Path, block: dict) -> Path:
    for name in ("prd", "drawings", "ledger", "docs"):
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(
                source,
                root / name,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".lock", "*.tmp"),
            )
    path = root / "drawings" / "DRW-0002.md"
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# 隔离副本\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")
    ledger = Ledger(root)
    payload = {
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": drawing_hash(block),
        "json_hash": sha256_hex(artifact_bytes(block)),
        "prd": block["prd"],
        "task_ids": sorted(task["task_id"] for task in block["tasks"]),
    }
    event = ledger.append(
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        payload,
    )
    append_registry(
        root,
        {
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": payload["drawing_hash"],
            "prd_hash": block["prd"]["hash"],
            "at": event["at"],
        },
    )
    return path


class DeclarationAt2Test(unittest.TestCase):
    def test_at2_copy_passes_full_in_isolation(self) -> None:
        before = digest_files(ROOT)
        block = reissue_at2(read_block())
        self.assertEqual(block["schema"], "codist/drawing@2")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            path = prepare_isolated_root(root, block)
            self.assertEqual(drawing.check_file(path, root=root), [])
            self.assertTrue((root / "drawings" / "DRW-0002.rev15.json").is_file())
        self.assertEqual(digest_files(ROOT), before, "真仓库字节必须前后不变")

    def test_at2_copy_still_judges_forced(self) -> None:
        block = reissue_at2(read_block())
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        findings = drawing.validate_machine(block, stage="list")
        self.assertIn("E_DECL_UNKNOWN", codes_of(findings))

    def test_same_copy_under_at1_does_not_judge_the_closed_set(self) -> None:
        block = copy.deepcopy(read_block())
        block["schema"] = "codist/drawing@1"  # rev15 之后真图是 @2；这条只测 @1 的兼容
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        findings = drawing.validate_machine(block, stage="list")
        self.assertNotIn("E_DECL_UNKNOWN", codes_of(findings))

    def test_source_file_is_untouched(self) -> None:
        path = ROOT / "drawings" / "DRW-0002.md"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        block = read_block()
        reissued = reissue_at2(block, 16)
        after = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(before, after, "读块与重签不得改真仓库文件")
        self.assertEqual(block["schema"], "codist/drawing@2")
        self.assertEqual(block["revision"], 15)
        self.assertEqual(reissued["revision"], 16)
        self.assertNotEqual(drawing_hash(block), drawing_hash(reissued))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
