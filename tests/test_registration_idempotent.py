"""X-03：注册幂等——同 rev 重复校验前后账本事件数相等（+0）。

首次注册 +1 只在隔离夹具里证：临时 root 里一份 ``@7`` 新图、六项检查器齐全
（五项用空实现占位），先 full 一次 +1，再 full 一次 +0，产物与 registry 字节不变。
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import drawing, prd_parse
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger

from tests.drawing_support import compliant_drawing, upgrade_to_v7
from tests.support import ROOT
from tests.test_check_registry import all_checkers, make_root, write_block
from tests import arch_support


def real_prd() -> dict:
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block, findings = prd_parse.parse_document(text)
    assert block is not None and not findings, findings
    return block


def fresh_block() -> dict:
    block = compliant_drawing(real_prd())
    block["drawing_id"] = "DRW-9999"
    block["revision"] = 1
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


class RegistrationIdempotentTest(unittest.TestCase):
    def test_first_registration_adds_one_then_repeat_adds_zero(self) -> None:
        block = fresh_block()
        with tempfile.TemporaryDirectory() as tmp:
            root = make_root(Path(tmp))
            # R-04 fail-closed: copied real ledger requires matching historical drawing snapshots & bound archives.
            shutil.copytree(
                ROOT / "drawings",
                root / "drawings",
                dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("REGISTRY.json", ".lock", "*.tmp"),
            )
            path = write_block(root, block)
            before = len(Ledger(root).verified_events())
            with all_checkers():
                self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
                after_first = len(Ledger(root).verified_events())
                self.assertEqual(after_first, before + 1, "首次注册 +1")
                artifact = root / "drawings" / "DRW-9999.rev1.json"
                first = artifact.read_bytes()
                registry = (root / "drawings" / "REGISTRY.json").read_bytes()
                self.assertEqual(drawing.check_file(path, root=root, today=date(2026, 11, 19)), [])
            self.assertEqual(len(Ledger(root).verified_events()), after_first, "重复校验 +0")
            self.assertEqual(artifact.read_bytes(), first)
            self.assertEqual((root / "drawings" / "REGISTRY.json").read_bytes(), registry)
            document = json.loads(first)
            self.assertEqual(document["drawing_hash"], drawing_hash(block))
            self.assertEqual(document["schema"], "codist/drawing-json@1")

    def test_real_drawing_registered_revisions_are_still_present(self) -> None:
        events = Ledger(ROOT).verified_events()
        revisions = {
            event["payload"]["revision"]
            for event in events
            if event["type"] == "drawing.validated"
            and event["payload"].get("drawing_id") == "DRW-0002"
        }
        block, findings = drawing.read_document(ROOT / "drawings" / "DRW-0002.md")
        self.assertEqual(findings, [])
        self.assertEqual(revisions, set(range(1, block["revision"] + 1)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
