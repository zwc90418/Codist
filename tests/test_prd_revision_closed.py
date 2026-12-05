"""P2 清账 A：已收口图不追溯（REQ-37 / A5 D4）的机器出口。

判据（与 ``src/codist/prd_revision.py`` 的 ``_stale_verdict`` 同一口径）：

- 某图 ``(id, rev, drawing_hash)`` 已被收口——显式 ``drawing.closed`` 精确命中，
  或它所属的 ``milestone`` 已有 ``milestone.closed``——**并且**它的 ``prd`` pin
  正是注册时 ``drawing.validated`` 的历史 pin，这条 pin 是历史事实，不报
  ``E_PRD_HASH_MISMATCH``；它只出现在 ``--json`` 的 ``historical`` 段。
- 没收口、收口 hash 对不上、或 pin 不是注册时的 pin，仍照旧报错并退 2。

夹具全部在临时目录自建（复用 ``tests.test_prd_revision`` 的构造器），不读真仓库、
不联网、不读墙钟。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist.canonical import prd_hash
from codist.drawing_schema import drawing_hash
from codist.ledger_store import Ledger
from codist.prd_revision import main

from tests.test_prd_revision import (
    _base_root,
    _drawing_block,
    _register,
    _write_drawing,
)


def _append_milestone_closed(root: Path, milestone_id: str) -> None:
    """写入一条**可通过验证**的 ``milestone.closed``（不是裸手写 JSON 行）。"""
    Ledger(root).append(
        "milestone.closed",
        {"role": "validator", "id": "codist.closure"},
        {"kind": "milestone", "id": milestone_id},
        {"milestone_id": milestone_id, "evidence_digest": "0" * 64},
    )


def _append_drawing_closed(root: Path, block: dict, *, digest: str | None = None) -> None:
    """写入一条可通过验证的 ``drawing.closed``；``digest`` 可故意写成对不上的值。"""
    Ledger(root).append(
        "drawing.closed",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": drawing_hash(block) if digest is None else digest,
            "reason": "夹具：已收口",
            "capability_ref": "operator@fixture#close",
            "scope": [],
            "handover": [],
        },
    )


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


def _json_run(root: Path) -> tuple[int, dict]:
    code, out, err = _run(["scan", "--root", str(root), "--json"])
    if code == 3:
        raise AssertionError(err)
    return code, json.loads(out)


def _root_with_stale_drawing(tmp: str) -> tuple[Path, dict]:
    """建一个图：钉 PRD rev1、scope 命中 rev1→rev2 的 REQ-42；未收口时必报。"""
    root = Path(tmp)
    machines = _base_root(root)
    block = _drawing_block(
        prd_hash_value=prd_hash(machines["rev1"]),
        req_refs=("REQ-41", "REQ-42"),
    )
    _write_drawing(root, block)
    _register(root, block)
    return root, block


class ClosedDrawingNotRetroactiveTest(unittest.TestCase):
    def test_unclosed_drawing_still_fails(self) -> None:
        """没收口：照旧报 E_PRD_HASH_MISMATCH、退 2，historical 为空。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, _block = _root_with_stale_drawing(tmp)
            code, report = _json_run(root)
        self.assertEqual(code, 2, report)
        codes = [item["code"] for item in report["findings"]]
        self.assertIn("E_PRD_HASH_MISMATCH", codes)
        self.assertEqual(report["historical"], [])
        self.assertEqual(len(report["stale_drawings"]), 1)
        self.assertEqual(report["stale_drawings"][0]["drawing_id"], "DRW-9990")

    def test_closed_milestone_is_historical_not_a_gap(self) -> None:
        """里程碑已收口：图不追溯，列进 historical，findings / stale_drawings 都不出现。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _root_with_stale_drawing(tmp)
            _append_milestone_closed(root, block["milestone"])
            code, report = _json_run(root)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["stale_drawings"], [])
        self.assertEqual(len(report["historical"]), 1)
        record = report["historical"][0]
        self.assertEqual(record["drawing_id"], "DRW-9990")
        self.assertEqual(record["closure"], "milestone.closed")
        self.assertEqual(record["prd"]["rev"], 1)
        self.assertIn("REQ-42", record["changed_refs"])

    def test_explicit_drawing_closed_is_historical(self) -> None:
        """显式 drawing.closed 精确命中 (id,rev,hash)：同样不追溯。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _root_with_stale_drawing(tmp)
            _append_drawing_closed(root, block)
            code, report = _json_run(root)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["findings"], [])
        self.assertEqual(len(report["historical"]), 1)
        self.assertEqual(report["historical"][0]["closure"], "drawing.closed")

    def test_closed_with_wrong_hash_still_fails(self) -> None:
        """收口 hash 对不上：不是这条内容的收口事实，照旧报错。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _root_with_stale_drawing(tmp)
            _append_drawing_closed(root, block, digest="b" * 64)
            code, report = _json_run(root)
        self.assertEqual(code, 2, report)
        self.assertEqual([item["code"] for item in report["findings"]],
                         ["E_PRD_HASH_MISMATCH"])
        self.assertEqual(report["historical"], [])
        self.assertEqual(len(report["stale_drawings"]), 1)

    def test_closed_milestone_does_not_exempt_a_rewritten_pin(self) -> None:
        """里程碑已收口，但磁盘块的 pin 不是注册时的 pin（内容被改写）→ 仍报错。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _root_with_stale_drawing(tmp)
            _append_milestone_closed(root, block["milestone"])
            rewritten = json.loads(json.dumps(block))
            rewritten["prd"]["hash"] = "0" * 64
            self.assertNotEqual(drawing_hash(rewritten), drawing_hash(block))
            _write_drawing(root, rewritten)
            code, report = _json_run(root)
        self.assertEqual(code, 2, report)
        self.assertEqual([item["code"] for item in report["findings"]],
                         ["E_PRD_HASH_MISMATCH"])
        self.assertEqual(report["historical"], [])

    def test_text_output_lists_historical_section(self) -> None:
        """人读输出也有 historical 段（与 --json 同一判据），干净时仍是 pass。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _root_with_stale_drawing(tmp)
            _append_milestone_closed(root, block["milestone"])
            code, out, _err = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertEqual(lines[0], "pass")
        self.assertIn("historical: 1 张已收口图不追溯", lines[1])
        self.assertIn("DRW-9990", lines[2])
        self.assertIn("closure=milestone.closed", lines[2])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
