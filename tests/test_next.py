"""AC-49 / T01：``codist.next`` 的 CLI 内容与确定性。"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from codist import next as next_cli
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

ROOT = Path(__file__).resolve().parents[1]


def _run(args: tuple[str, ...], cwd: Path = ROOT) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        [sys.executable, "-m", "codist.next", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


class NextCliTest(unittest.TestCase):
    def test_default_output_is_deterministic_and_has_four_fields(self) -> None:
        first = _run(())
        second = _run(())
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn("阶段:", first.stdout)
        self.assertIn("建议动作:", first.stdout)
        self.assertIn("skill:", first.stdout)
        self.assertIn("阻塞原因:", first.stdout)
        self.assertEqual(first.stdout.count("建议动作:"), 1)
        # 不取墙钟：输出里不能出现 ISO-8601 时间。
        self.assertIsNone(re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", first.stdout))

    def test_preflight_json_is_deterministic_and_readonly(self) -> None:
        before_ledger = {
            path.relative_to(ROOT).as_posix(): path.read_bytes()
            for path in sorted((ROOT / "ledger").rglob("*"))
            if path.is_file()
        }
        before_registries = {
            path: path.read_bytes()
            for path in (
                ROOT / "prd" / "REGISTRY.json",
                ROOT / "drawings" / "REGISTRY.json",
            )
        }
        before_root = {path.name for path in ROOT.iterdir()}

        first = _run(("--preflight", "--json"))
        second = _run(("--preflight", "--json"))
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertIn('"stage"', first.stdout)
        self.assertIn('"missing"', first.stdout)
        self.assertIn('"blocked_by"', first.stdout)

        after_ledger = {
            path.relative_to(ROOT).as_posix(): path.read_bytes()
            for path in sorted((ROOT / "ledger").rglob("*"))
            if path.is_file()
        }
        self.assertEqual(after_ledger, before_ledger)
        for path, before in before_registries.items():
            self.assertEqual(path.read_bytes(), before, path)
        self.assertEqual({path.name for path in ROOT.iterdir()}, before_root)

    def test_bad_flag_exits_two(self) -> None:
        result = _run(("--bad-flag",))
        self.assertEqual(result.returncode, 2, result.stderr)

    def test_empty_root_still_exits_zero_and_reports_prd_stage(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            result = _run((), cwd=Path(name))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("阶段: prd", result.stdout)
            self.assertIn("阻塞原因:", result.stdout)

    def test_init_skeleton_with_empty_ledger_still_reports_prd_stage(self) -> None:
        # AC-127 的骨架不写账本事件（ledger/ 目录在、当前段不在）。
        # 空骨架必须被当成"还没有事件"，而不是"账本损坏"。
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            env = os.environ.copy()
            env["PYTHONPATH"] = str(ROOT / "src")
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"
            created = subprocess.run(
                [sys.executable, "-m", "codist", "init", "demo"],
                cwd=root,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                check=False,
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertTrue((root / "ledger").is_dir())
            self.assertFalse(Ledger(root).path.exists())

            result = _run((), cwd=root)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("阶段: prd", result.stdout)

    def test_corrupt_ledger_still_exits_three(self) -> None:
        # 修复"空骨架"不得顺手放过真损坏：段里不是合法 JSON 必须退 3。
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "ledger").mkdir()
            Ledger(root).path.write_text("{not json}\n", encoding="utf-8")
            result = _run((), cwd=root)
            self.assertEqual(result.returncode, 3, result.stdout)
            self.assertIn("E_LEDGER", result.stderr)

    def test_main_returns_zero_and_writes_nothing(self) -> None:
        buffer = StringIO()
        current = os.getcwd()
        try:
            os.chdir(ROOT)
            with redirect_stdout(buffer):
                code = next_cli.main(())
        finally:
            os.chdir(current)
        self.assertEqual(code, 0)
        self.assertIn("阶段:", buffer.getvalue())

    def test_next_read_drawing_bounded(self) -> None:
        from unittest.mock import patch
        from codist import drawing_parse, supervisor_preview

        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "drawings").mkdir(parents=True)
            drw_path = root / "drawings" / "DRW-0001.md"
            drw_path.write_text(
                "```codist-drawing\n" + '{"drawing_id":"DRW-0001","revision":1,"pad":"' + ("x" * 256) + '"}\n```\n',
                encoding="utf-8",
            )
            parse_calls: list[str] = []
            real_parse = drawing_parse.parse_document

            def _spy_parse(text: str):
                parse_calls.append(text)
                return real_parse(text)

            payload = {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": "a" * 64}
            with (
                patch.object(supervisor_preview, "MAX_DRAWING_BYTES", 64),
                patch.object(drawing_parse, "parse_document", side_effect=_spy_parse),
            ):
                with self.assertRaises(next_cli.NextError) as err:
                    next_cli._read_drawing(root, payload)
                self.assertIn("E_FIELD_OUT_OF_RANGE", str(err.exception))
                self.assertIn("exceeds", str(err.exception))
                self.assertEqual(parse_calls, [], "_read_drawing must reject oversized drawing before parse_document")

                events = [{
                    "seq": 1,
                    "type": "drawing.validated",
                    "actor": {"role": "validator", "id": "codist.validator"},
                    "object": {"kind": "drawing", "id": "DRW-0001", "rev": 1},
                    "payload": payload,
                    "at": "2026-11-29T10:00:00+08:00",
                }]
                with self.assertRaises(next_cli.NextError) as cf_err:
                    next_cli.collect_facts(root, events=events)
                self.assertIn("exceeds", str(cf_err.exception))
                self.assertEqual(parse_calls, [], "collect_facts must not parse oversized drawing")

                # F-06: CLI stderr reports E_FIELD_OUT_OF_RANGE once without duplicating the error code prefix.
                fixture_append(Ledger(root),
                    "drawing.validated",
                    {"role": "validator", "id": "codist.validator"},
                    {"kind": "drawing", "id": "DRW-0001", "rev": 1},
                    {
                        "drawing_id": "DRW-0001",
                        "revision": 1,
                        "drawing_hash": "a" * 64,
                        "json_hash": "b" * 64,
                        "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64},
                        "milestone": "M9",
                        "task_ids": ["T01"],
                    },
                    at="2026-11-29T10:00:00+08:00",
                )
                err_buf = StringIO()
                prev_cwd = os.getcwd()
                try:
                    os.chdir(root)
                    from contextlib import redirect_stderr
                    with redirect_stderr(err_buf):
                        rc = next_cli.main([])
                finally:
                    os.chdir(prev_cwd)
                self.assertEqual(rc, 3)
                self.assertEqual(err_buf.getvalue().count("E_FIELD_OUT_OF_RANGE:"), 1, err_buf.getvalue())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
