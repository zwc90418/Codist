"""DRW-0016 rev5 / F2：被评对象是含 ``confirmation`` 的完整文件。

合同（见 ``drawings/DRW-0016.md`` T09 D-01）：

- 评审前先把 ``confirmation`` 写进机器块；被评字节是**含 confirmation 的完整文件**；
- 注册门按完整文件算 ``sha256``/``bytes_len``，不改口径；
- 因此「只改 confirmation 的提交也会 stale」「改正文当然 stale」；
- 按「先签后评」流程产生的报告是有效的。

本文件只新增证据，不改既有断言。镜像路径：``tests/test_drw0016_rev5_contracts.py``
↔ ``tests.test_drw0016_rev5_contracts.ConfirmationBinding``。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import review_checks
from tests.test_m6_review import (
    _SCOPE,
    _input_report,
    _ledger_event,
    _seed_registries,
    _sha,
    _write_artifact,
)


def _confirmed_root(directory: str) -> tuple[Path, dict, dict]:
    """已注册的 PRD/ARCH/图纸 + 一份材料 + 图纸机器块里**先写好** confirmation。"""
    root = Path(directory) / "repo"
    root.mkdir()
    bindings = _seed_registries(
        root, prd_revisions=(1,), arch_revisions=(1,), drawing_revisions=(1,),
    )
    material = _write_artifact(root, "docs/material.md", b"material v1\n")
    target = root / "drawings" / "DRW-0001.rev1.json"
    document = json.loads(target.read_text(encoding="utf-8"))
    document["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-16T20:00:00+08:00",
        "capability_ref": "operator@2026-11-15T23:40+08:00",
        "drawing_hash": bindings["drawing:1"]["content"],
    }
    data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    target.write_bytes(data)
    bindings["drawing:1"].update({
        "label": "drawings/DRW-0001.rev1.json",
        "sha256": _sha(data),
        "bytes_len": len(data),
        "path": "drawings/DRW-0001.rev1.json",
    })
    _ledger_event(root, "drawing.validated", {
        "drawing_id": "DRW-0001", "revision": 1,
        "drawing_hash": bindings["drawing:1"]["content"], "json_hash": _sha(data),
        "prd": {"id": "PRD-0001", "rev": 1,
                "hash": bindings["prd:1"]["content"]},
        "task_ids": ["T01"], "milestone": "M1",
    })
    return root, bindings, material


class ConfirmationBinding(unittest.TestCase):
    """c1 先签后评有效；c2 只改 confirmation 也 stale；c3 改正文 stale。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root, self.bindings, self.material = _confirmed_root(temporary.name)
        self.target = self.root / "drawings" / "DRW-0001.rev1.json"
        self.report = _input_report(self.bindings, self.material)

    def _rewrite(self, mutate) -> bytes:
        document = json.loads(self.target.read_text(encoding="utf-8"))
        mutate(document)
        data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        self.target.write_bytes(data)
        return data

    def test_c1_sign_then_review_is_valid(self) -> None:
        """c1：confirmation 先写进机器块，评审绑定含 confirmation 的完整文件 → 有效。"""
        raw = self.target.read_bytes()
        self.assertIn(b'"confirmation"', raw)
        self.assertEqual(self.report["input"]["artifact"]["sha256"], _sha(raw))
        self.assertEqual(self.report["input"]["artifact"]["bytes_len"], len(raw))
        result = review_checks.bind_inputs(self.root, self.report, _SCOPE)
        self.assertEqual(result["findings"], [])
        self.assertTrue(result["ok"])
        self.assertFalse(result["stale"])

    def test_c2_confirmation_only_change_is_stale(self) -> None:
        """c2：只改 confirmation（正文逐字不动）也会让被评字节变化 → stale。"""
        before = self.target.read_bytes()
        self.assertTrue(
            review_checks.bind_inputs(self.root, self.report, _SCOPE)["ok"],
        )
        data = self._rewrite(lambda document: document["confirmation"].__setitem__(
            "at", "2026-11-17T00:00:00+08:00",
        ))
        self.assertIn(b'"confirmation"', data)
        self.assertNotEqual(_sha(before), _sha(data), "只改 confirmation 也必须改变字节哈希")
        result = review_checks.bind_inputs(self.root, self.report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertEqual(result["code"], "E_REVIEW_RECORD_STALE")
        self.assertEqual(result["findings"][0]["severity"], "block")

    def test_c3_body_change_is_stale(self) -> None:
        """c3：改正文当然 stale；不能把 confirmation 排除在绑定之外。"""
        before = self.target.read_bytes()
        self.assertTrue(
            review_checks.bind_inputs(self.root, self.report, _SCOPE)["ok"],
        )
        data = self._rewrite(lambda document: document.__setitem__(
            "fixture_note", "body changed",
        ))
        self.assertNotEqual(_sha(before), _sha(data))
        result = review_checks.bind_inputs(self.root, self.report, _SCOPE)
        self.assertFalse(result["ok"])
        self.assertTrue(result["stale"])
        self.assertEqual(result["code"], "E_REVIEW_RECORD_STALE")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
