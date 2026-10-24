"""T-R1 修正轮的六条必改，每条一个能证伪的反例（F1…F6）。

| F | 修的是什么 | 谁证明 |
|---|---|---|
| F1 | 账本已确认时 registry 缺失不得要求 rev1 | ``F1RegistryIndexTest`` |
| F2 | 旧图任务改已移交模块必须红 | ``F2GlobalOwnerTest`` |
| F3 | ``writes`` 的目录前缀不得吃掉 OWNERS 别人的具体文件 | ``F3WritesPrefixTest`` |
| F4 | ``decisions`` 数组里的非对象必须拒 | ``F4NonRecordTest`` |
| F5 | 跨版本改写 ``decision`` 段接进 full 注册链 | ``F5PreviousArtifactTest`` |
| F6 | ``--root`` 必须传进检查器链，不看进程 cwd | ``F6RootTest`` |

每个用例都先在修复前真红过（见 ``dispatch/DRW-0002/T-R1/receipt.md`` 的“修前”列）。
"""

from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import decision, drawing, ownership
from codist.drawing_parse import parse_document
from codist.drawing_schema import drawing_hash
from codist.scope_drift import ChangedLine, FileDiff, judge

from tests.drawing_support import minimal_drawing
from tests.support import ROOT

OLD_DRAWING = ROOT / "drawings" / "DRW-0001.md"
NEW_DRAWING = ROOT / "drawings" / "DRW-0002.md"


def read_block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def file_diff(path: str, line: int = 1, text: str = "x = 2") -> FileDiff:
    return FileDiff(path, (ChangedLine(line, "+", text),))


def sample_record(identity: str = "DEC-01", *, decision_text: str = "①先做 A",
                  gap: str = "缺口 A") -> dict:
    return {
        "id": identity,
        "gap": gap,
        "options": "①先做 A ②先做 B",
        "decision": decision_text,
        "owner": "supervisor",
        "revisit": "下一轮复核",
    }


def block_with(records: list, *, drawing_id: str = "DRW-0010", revision: int = 2) -> dict:
    block = minimal_drawing(schema="codist/drawing@2")
    block["drawing_id"] = drawing_id
    block["revision"] = revision
    block["tasks"][0]["declarations"] = {
        "authority_of": ["decision#check"],
        "decisions": copy.deepcopy(records),
        "decision_refs": [record["id"] for record in records if isinstance(record, dict)],
    }
    return block


class F1RegistryIndexTest(unittest.TestCase):
    """registry 只是索引：账本确认同一 (id, rev, hash) 时，缺 registry 不是版本错。"""

    def event(self, block: dict, hash_value: str | None = None) -> dict:
        return {
            "type": "drawing.validated",
            "payload": {
                "drawing_id": block["drawing_id"],
                "revision": block["revision"],
                "drawing_hash": hash_value or drawing_hash(block),
            },
        }

    def block(self) -> dict:
        block = minimal_drawing(schema="codist/drawing@2")
        block["drawing_id"] = "DRW-0002"
        block["revision"] = 14
        return block

    def test_empty_registry_with_ledger_event_has_no_monotonic_error(self) -> None:
        block = self.block()
        findings: list[dict[str, str]] = []
        confirmed = drawing._check_ledger_revision(block, [self.event(block)], findings)
        self.assertTrue(confirmed)
        self.assertEqual(findings, [])
        drawing.check_revision(block, [], findings, ledger_confirms=confirmed)
        self.assertEqual(findings, [], "账本已确认的版本不因 registry 为空被要求 rev1")

    def test_ledger_hash_mismatch_is_still_reported(self) -> None:
        block = self.block()
        findings: list[dict[str, str]] = []
        confirmed = drawing._check_ledger_revision(block, [self.event(block, "0" * 64)], findings)
        self.assertFalse(confirmed)
        drawing.check_revision(block, [], findings, ledger_confirms=confirmed)
        self.assertIn("E_REVISION_REWRITTEN", [item["code"] for item in findings])
        self.assertIn("E_REVISION_NOT_MONOTONIC", [item["code"] for item in findings])

