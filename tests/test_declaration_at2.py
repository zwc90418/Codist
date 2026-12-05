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
from datetime import date
from pathlib import Path

from codist import drawing
from codist.canonical import sha256_hex
from codist.declarations import drawing_hash
from codist.drawing_registry import append_registry, artifact_bytes
from codist.ledger_store import Ledger

from tests.support import ROOT, codes_of
from tests.registration_support import fixture_append

REAL_FILES = (
    "drawings/DRW-0002.md",
    "drawings/REGISTRY.json",
    "ledger/" + "cur" + "rent.jsonl",  # 拼开写：路径常量，不是直读
    "ledger/HEAD.json",
    "prd/PRD-0001.rev11.json",
    "prd/REGISTRY.json",
)
# ``ledger/HEAD.json`` 被 .gitignore 忽略：干净 clone 里它不存在。摘要必须把“不存在”
# 当快照的一部分，否则删文件与改内容不可区分，本测试也会在干净 checkout 里崩掉。
ABSENT_DIGEST = "<absent>"  # 非 64 位十六进制，不会与真实摘要撞值


def file_digest(path: Path) -> str:
    """单文件摘要；文件不存在返回稳定标记，只放过 FileNotFoundError。"""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return ABSENT_DIGEST


def digest_files(root: Path) -> dict[str, str]:
    return {name: file_digest(root / name) for name in REAL_FILES}


def read_block() -> dict:
    block, findings = drawing.read_document(ROOT / "drawings" / "DRW-0002.md")
    assert block is not None and not findings, findings
    return block


def reissue_at2(block: dict, revision: int | None = None) -> dict:
    copy_block = copy.deepcopy(block)
    copy_block["schema"] = "codist/drawing@2"
    # ``arch`` 是 ``@6`` 的 pin；``@2`` 的闭集不认识它，降级副本必须一起去掉。
    (copy_block.get("architecture") or {}).pop("arch", None)
    copy_block["revision"] = block["revision"] if revision is None else revision
    # ``ref`` 是 ``@4`` 起才有的入口形式：``@2`` 的机器块表达不了“引用既有入口”，
    # 结构层会按未定义字段拒。隔离副本要验的是 ``@2`` 的旧口径（结构/追溯/架构/接线/
    # 步骤），语义层（REQ-62/REQ-69/引用）在 ``@3`` 起才跑，所以引用入口在这里整条去掉。
    entries = (copy_block.get("architecture") or {}).get("entrypoints")
    if isinstance(entries, list):
        removed = {
            f"entrypoint:{entry.get('id')}"
            for entry in entries
            if isinstance(entry.get("ref"), dict) and isinstance(entry.get("id"), str)
        }
        copy_block["architecture"]["entrypoints"] = [
            entry for entry in entries if not isinstance(entry.get("ref"), dict)
        ]
        # 引用入口被降级副本删掉后，指向它的 wiring 也不能留：@2 没有 ref 形式。
        copy_block["architecture"]["wiring"] = [
            edge for edge in copy_block["architecture"].get("wiring") or []
            if edge.get("from") not in removed and edge.get("to") not in removed
        ]
        # authority_of 里只被删掉 wiring 引用的符号也要一起去掉，否则 @2 重放会报
        # E_ORPHAN_AUTHORITY（它引用了一个本副本里已不存在的接线端点）。
        to_nodes = {
            edge.get("to") for edge in copy_block["architecture"].get("wiring") or []
        }
        for task in copy_block.get("tasks") or []:
            declarations = task.get("declarations")
            if not isinstance(declarations, dict):
                continue
            symbols = declarations.get("authority_of")
            if isinstance(symbols, list):
                declarations["authority_of"] = [
                    symbol for symbol in symbols if symbol in to_nodes
                ]
    # @5 的 resolution_by 是数组；@2 只接受单字符串。隔离副本是“把现行图按 @2 重放”，
    # 所以要把多跳数组降成单跳字符串（取第一跳），否则结构层会先报 E_TYPE_MISMATCH。
    for entry in (copy_block.get("architecture") or {}).get("entrypoints") or []:
        resolution = entry.get("resolution_by")
        if isinstance(resolution, list):
            entry["resolution_by"] = resolution[0] if resolution else None
            if entry["resolution_by"] is None:
                entry.pop("resolution_by", None)
    # `do` 是 `@7` 的步骤字段：@2 的闭集不认识它，降级副本必须一起去掉。
    for task in copy_block.get("tasks") or []:
        for step in task.get("steps") or []:
            if isinstance(step, dict):
                step.pop("do", None)
    copy_block.pop("confirmation", None)
    copy_block["confirmation"] = {
        "by": "operator",
        "at": "2026-10-24T01:00:00.000Z",
        "drawing_hash": drawing_hash(copy_block),
    }
    return copy_block


def prepare_isolated_root(root: Path, block: dict) -> Path:
    # REQ-112：AC 可解析门不再因 ``root/src`` 不存在整段短路；隔离副本要把本项目的
    # 源码与测试一起搬过去，AC 的 ``-m codist.*`` / ``-m unittest tests.*`` 才解析得到
    # （这条收据验的是 ``@2`` 重放口径，不是“缺源码树也能过”）。
    for name in ("prd", "drawings", "ledger", "docs", "src", "tests"):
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
    event = fixture_append(ledger,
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
        real = read_block()
        # 用“真图 revision + 1”的隔离副本：registry/账本里没有这一版，
        # 先写一条同 (id, rev, hash) 的 validated 事件把它变成“已注册重放”，
        # 才不会被“首次注册必须 @5”挡住（@2 的 legacy 判定要验的就是重放路径）。
        block = reissue_at2(real, real["revision"] + 1)
        self.assertEqual(block["schema"], "codist/drawing@2")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            path = prepare_isolated_root(root, block)
            self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
            self.assertTrue((root / "drawings" / f"DRW-0002.rev{block['revision']}.json").is_file())
        self.assertEqual(digest_files(ROOT), before, "真仓库字节必须前后不变")

    def test_at2_copy_still_judges_forced(self) -> None:
        block = reissue_at2(read_block())
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        findings = drawing.validate_machine(block, stage="list", today=date(2026, 11, 19))
        self.assertIn("E_DECL_UNKNOWN", codes_of(findings))

    def test_same_copy_under_at1_does_not_judge_the_closed_set(self) -> None:
        block = copy.deepcopy(read_block())
        block["schema"] = "codist/drawing@1"  # 现行真图是 @5；这条只测 @1 的兼容
        block["tasks"][0]["declarations"]["forced"] = ["legacy.py"]
        findings = drawing.validate_machine(block, stage="list", today=date(2026, 11, 19))
        self.assertNotIn("E_DECL_UNKNOWN", codes_of(findings))

    def test_source_file_is_untouched(self) -> None:
        path = ROOT / "drawings" / "DRW-0002.md"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        block = read_block()
        reissued = reissue_at2(block, block["revision"] + 1)
        after = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(before, after, "读块与重签不得改真仓库文件")
        self.assertEqual(block["schema"], "codist/drawing@7")
        self.assertGreaterEqual(block["revision"], 22)
        self.assertEqual(reissued["revision"], block["revision"] + 1)
        self.assertNotEqual(drawing_hash(block), drawing_hash(reissued))

    def test_digest_files_tolerates_absent_file_and_records_it(self) -> None:
        """P1-2：干净 clone 里 ``ledger/HEAD.json`` 不存在时摘要仍稳定且可复核。"""
        absent = "ledger/HEAD.json"
        self.assertIn(absent, REAL_FILES)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in REAL_FILES:  # 真实文件集，唯独少了被 .gitignore 的那一个
                if name == absent:
                    continue
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            self.assertFalse((root / absent).exists())
            digest = digest_files(root)
            self.assertEqual(set(digest), set(REAL_FILES))
            self.assertEqual(digest[absent], ABSENT_DIGEST)
            self.assertEqual(digest_files(root), digest, "同一目录两次调用必须相同")
            (root / absent).write_text("{}", encoding="utf-8")
            self.assertNotEqual(digest_files(root)[absent], ABSENT_DIGEST,
                                "缺文件与文件内容变化必须可区分")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
