"""``codist.drawing close / reopen`` 的离线 CLI 收据（REQ-74 / AC-93）。

全部用临时 root + 假账本：不碰仓库的 ``ledger/``、不写 ``drawings/``。
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from codist import drawing
from codist.declarations import drawing_hash
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

BLOCK = {"drawing_id": "DRW-9001", "revision": 1}


def prepare(root: Path, block: dict | None = None) -> Path:
    block = dict(block or BLOCK)
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# fixture\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")
    fixture_append(Ledger(root),
        "drawing.validated",
        {"role": "validator", "id": "codist.drawing"},
        {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
        {"drawing_id": block["drawing_id"], "revision": block["revision"],
         "drawing_hash": drawing_hash(block), "json_hash": "0" * 64,
         "prd": {"id": "PRD-0001", "rev": 16, "hash": "0" * 64}, "task_ids": []},
    )
    return path


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = drawing.main(argv)
    return code, out.getvalue(), err.getvalue()


class CloseCliTest(unittest.TestCase):
    def test_close_writes_event_and_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            code, out, err = run([
                "close", str(path), "--reason", "完成", "--capability-ref", "op@1#a",
                "--scope", "T01", "--root", str(root),
            ])
            self.assertEqual(code, 0, err)
            self.assertEqual(err, "")
            self.assertIn("drawing.closed", out)
            events = Ledger(root).verified_events()
            self.assertEqual([event["type"] for event in events],
                             ["drawing.validated", "drawing.closed"])
            payload = events[-1]["payload"]
            self.assertEqual(payload["drawing_id"], "DRW-9001")
            self.assertEqual(payload["scope"], ["T01"])
            self.assertEqual(payload["capability_ref"], "op@1#a")
            self.assertIn("handover", payload)

    def test_close_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            argv = ["close", str(path), "--reason", "完成", "--capability-ref", "op@1#a",
                    "--root", str(root)]
            self.assertEqual(run(argv)[0], 0)
            self.assertEqual(run(argv)[0], 0)
            self.assertEqual(
                [event["type"] for event in Ledger(root).verified_events()].count(
                    "drawing.closed"),
                1,
            )

    def test_close_unregistered_drawing_exits_two_with_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "drawings" / "DRW-9002.md"
            path.parent.mkdir(parents=True)
            path.write_text(
                f"# fixture\n\n```codist-drawing\n{json.dumps({'drawing_id': 'DRW-9002', 'revision': 1})}\n```\n",
                encoding="utf-8",
            )
            code, _out, err = run([
                "close", str(path), "--reason", "完成", "--capability-ref", "op@1#a",
                "--root", str(root),
            ])
            self.assertEqual(code, 2)
            self.assertTrue(err.splitlines()[0].startswith("E_SCOPE_FROZEN:"), err)
            self.assertEqual(list((root / "ledger").glob("*.jsonl")), [])

    def test_close_missing_required_flag_exits_three(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            code, _out, err = run(["close", str(path), "--root", str(root)])
            self.assertEqual(code, 3)
            self.assertIn("codist.drawing:", err)


class ReopenCliTest(unittest.TestCase):
    def test_reopen_writes_event_and_exits_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            self.assertEqual(run([
                "close", str(path), "--reason", "收口", "--capability-ref", "op@1#a",
                "--root", str(root),
            ])[0], 0)
            code, out, err = run([
                "reopen", str(path), "--reason", "repair T01",
                "--approved-by", "operator", "--capability-ref", "op@2#b",
                "--scope", "T01", "--root", str(root),
            ])
            self.assertEqual(code, 0, err)
            self.assertIn("drawing.reopened", out)
            payload = Ledger(root).verified_events()[-1]["payload"]
            self.assertEqual(payload["approved_by"], "operator")
            self.assertEqual(payload["scope"], ["T01"])
            self.assertEqual(payload["capability_ref"], "op@2#b")

    def test_reopen_requires_closed_state_and_exits_two(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            code, _out, err = run([
                "reopen", str(path), "--reason", "repair",
                "--approved-by", "operator", "--capability-ref", "op@2#b",
                "--scope", "T01", "--root", str(root),
            ])
            self.assertEqual(code, 2)
            self.assertTrue(err.splitlines()[0].startswith("E_SCOPE_FROZEN:"), err)

    def test_reopen_requires_at_least_one_scope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            code, _out, err = run([
                "reopen", str(path), "--reason", "repair",
                "--approved-by", "operator", "--capability-ref", "op@2#b",
                "--root", str(root),
            ])
            self.assertEqual(code, 3)
            self.assertIn("codist.drawing:", err)

    def test_reopen_budget_exhaustion_exits_two_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = prepare(root)
            close = ["close", str(path), "--reason", "收口", "--capability-ref", "op@1#a",
                     "--root", str(root)]
            self.assertEqual(run(close)[0], 0)
            for index in range(3):
                if index:
                    self.assertEqual(run(close)[0], 0)
                reopen = [
                    "reopen", str(path), "--reason", f"repair {index}",
                    "--approved-by", "operator", "--capability-ref", f"op@2#r{index}",
                    "--scope", "T01", "--root", str(root),
                ]
                self.assertEqual(run(reopen)[0], 0)
            self.assertEqual(run(close)[0], 0)
            before = len(Ledger(root).verified_events())
            code, _out, err = run([
                "reopen", str(path), "--reason", "repair 3",
                "--approved-by", "operator", "--capability-ref", "op@3#r3",
                "--scope", "T01", "--root", str(root),
            ])
            self.assertEqual(code, 2)
            self.assertIn("预算", err)
            self.assertEqual(len(Ledger(root).verified_events()), before)


if __name__ == "__main__":
    unittest.main()
