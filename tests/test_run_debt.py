"""``drawings/RUN-DEBT.json``：枚举豁免、到期强制与 fail-closed 自校验。

豁免只抑制 ``E_MACHINE_RUN_NOT_ASSERTING``，身份是
``(drawing, rev, task, run, cmd)`` 逐字段全等；rev/cmd 漂移都不放行。
``today`` 由调用方注入，测试不读真实时钟。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

from codist import drawing, prd, run_debt
from codist.drawing_task import check_task_contracts

from tests.drawing_support import drawing_markdown, minimal_drawing
from tests.support import sample_markdown, signed_sample

NEW_CODE = "E_MACHINE_RUN_NOT_ASSERTING"


def debt_block(
    *, drawing_id: str = "DRW-0005", rev: int = 5,
    cmd: str = "{python} -m codist.closure --help",
) -> dict:
    block = minimal_drawing()
    block["drawing_id"] = drawing_id
    block["revision"] = rev
    run = block["tasks"][0]["steps"][0]["run"]
    run["cmd"] = cmd
    run["expect_exit"] = 0
    return block


def item(**overrides) -> dict:
    base = {
        "drawing": "DRW-0005",
        "rev": 5,
        "task": "T01",
        "run": "C-01",
        "expected": "X-01",
        "cmd": "{python} -m codist.closure --help",
        "reason": "存量 help-flag",
        "target_milestone": "M5",
    }
    base.update(overrides)
    return base


def write_debt(root: Path, entries: list[dict], **top) -> Path:
    (root / "drawings").mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": run_debt.SCHEMA,
        "owner": "supervisor",
        "due": "2026-12-31",
        "items": entries,
    }
    payload.update(top)
    path = root / "drawings" / "RUN-DEBT.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def prepare_prd(root: Path) -> None:
    """``read_prd_block`` 在 PRD 不可读时会短路，advisory 就没机会跑。"""
    (root / "prd").mkdir(exist_ok=True)
    path = root / "prd" / "PRD-0001.md"
    path.write_text(sample_markdown(signed_sample()), encoding="utf-8")
    assert prd.register_file(path, root=root)["ok"]


def frozen_clock():
    """CLI 路径没有 today 参数；测试把它固定在到期当天，避免墙钟翻转。"""
    return mock.patch(
        "codist.drawing_task.date",
        mock.Mock(today=lambda: date(2026, 12, 31)),
    )


def run_check(
    block: dict, root: Path, today: date = date(2026, 12, 31)
) -> tuple[list[dict[str, str]], list[str]]:
    findings: list[dict[str, str]] = []
    advisories: list[str] = []
    check_task_contracts(
        block, findings, root=root, advisories=advisories, today=today
    )
    return findings, advisories


def codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


class ExemptionTest(unittest.TestCase):
    def test_three_legacy_items_exempt_and_advisory(self) -> None:
        cases = (
            ("DRW-0005", 5, "T05", "C-03", "X-03", "{python} -m codist.closure --help"),
            ("DRW-0005", 5, "T05", "C-05", "X-05", "{python} -m codist.doctor"),
            ("DRW-0007", 3, "T07", "C-02", "X-02", "{python} -m codist.claims --help"),
        )
        for drawing_id, rev, task, run, expected, cmd in cases:
            with self.subTest(drawing=drawing_id, run=run), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_debt(root, [item(
                    drawing=drawing_id, rev=rev, task=task, run=run,
                    expected=expected, cmd=cmd,
                )])
                block = debt_block(drawing_id=drawing_id, rev=rev, cmd=cmd)
                block["tasks"][0]["task_id"] = task
                block["tasks"][0]["steps"][0]["run"]["id"] = run
                block["tasks"][0]["expected"][0]["run"] = run
                block["tasks"][0]["done_when"]["evidence"] = [run]
                findings, advisories = run_check(block, root)
                self.assertNotIn(NEW_CODE, codes(findings))
                self.assertEqual(codes(findings), [])
                self.assertEqual(len(advisories), 1)
                self.assertIn(
                    f"advisory: RUN-DEBT {drawing_id} rev{rev} {task}/{run}:",
                    advisories[0],
                )

    def test_rev_mismatch_not_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(rev=4)])
            findings, advisories = run_check(debt_block(rev=5), root)
            self.assertIn(NEW_CODE, codes(findings))
            self.assertEqual(advisories, [])
            self.assertNotIn("E_RUN_DEBT_MALFORMED", codes(findings))

    def test_cmd_mismatch_is_malformed_and_not_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(cmd="{python} -m codist.closure --help --json")])
            findings, advisories = run_check(debt_block(), root)
            self.assertIn("E_RUN_DEBT_MALFORMED", codes(findings))
            self.assertIn(NEW_CODE, codes(findings))
            self.assertEqual(advisories, [])

    def test_other_drawing_not_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(drawing="DRW-0007", rev=3)])
            findings, advisories = run_check(debt_block(), root)
            self.assertIn(NEW_CODE, codes(findings))
            self.assertEqual(advisories, [])


class ExpiryTest(unittest.TestCase):
    def test_due_day_still_usable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()])
            findings, advisories = run_check(
                debt_block(), root, today=date(2026, 12, 31)
            )
            self.assertEqual(codes(findings), [])
            self.assertEqual(len(advisories), 1)

    def test_next_day_expired_even_if_green(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()])
            findings, _ = run_check(
                debt_block(), root, today=date(2027, 1, 1)
            )
            self.assertIn("E_RUN_DEBT_EXPIRED", codes(findings))


class MalformedTest(unittest.TestCase):
    def assertMalformed(self, root: Path) -> None:
        findings, _ = run_check(debt_block(), root)
        self.assertIn("E_RUN_DEBT_MALFORMED", codes(findings))

    def test_missing_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            broken = item()
            del broken["reason"]
            write_debt(root, [broken])
            self.assertMalformed(root)

    def test_duplicate_identity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(), item()])
            self.assertMalformed(root)

    def test_duplicate_identity_ignores_expected(self) -> None:
        # 豁免身份不含 expected；同一身份换 expected 仍是重复条目。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(), item(expected="X-02")])
            self.assertMalformed(root)

    def test_duplicate_json_member(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "drawings").mkdir()
            (root / "drawings" / "RUN-DEBT.json").write_text(
                '{"schema": "codist/run-debt@1", "owner": "supervisor", '
                '"due": "2025-01-01", "due": "2099-01-01", "items": []}',
                encoding="utf-8",
            )
            self.assertMalformed(root)

    def test_unknown_top_level_field(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()], extra=True)
            self.assertMalformed(root)

    def test_rev_not_positive_int(self) -> None:
        for bad in (0, -1, "5", True):
            with self.subTest(rev=bad), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_debt(root, [item(rev=bad)])
                self.assertMalformed(root)

    def test_due_not_iso_date(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()], due="2026/12/31")
            self.assertMalformed(root)

    def test_schema_wrong(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()], schema="codist/run-debt@2")
            self.assertMalformed(root)

    def test_items_not_array(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [], items={"nope": 1})
            self.assertMalformed(root)

    def test_not_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "drawings").mkdir()
            (root / "drawings" / "RUN-DEBT.json").write_text("{", encoding="utf-8")
            self.assertMalformed(root)

    def test_unknown_task_or_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item(task="T99")])
            self.assertMalformed(root)

    def test_no_file_means_no_debt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            findings, advisories = run_check(
                debt_block(cmd="{python} -m unittest tests.test_demo"), root
            )
            self.assertEqual(findings, [])
            self.assertEqual(advisories, [])


class CliAdvisoryTest(unittest.TestCase):
    def test_check_cli_prints_advisory_on_stdout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()])
            prepare_prd(root)
            (root / "drawings").mkdir(exist_ok=True)
            path = root / "drawings" / "DRW-0005.md"
            path.write_text(drawing_markdown(debt_block()), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with frozen_clock(), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                drawing.main(
                    ["check", str(path), "--stage", "list", "--root", str(root)]
                )
            self.assertIn(
                "advisory: RUN-DEBT DRW-0005 rev5 T01/C-01:",
                out.getvalue(),
            )

    def test_check_file_collects_advisory_without_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_debt(root, [item()])
            prepare_prd(root)
            (root / "drawings").mkdir(exist_ok=True)
            path = root / "drawings" / "DRW-0005.md"
            path.write_text(drawing_markdown(debt_block()), encoding="utf-8")
            advisories: list[str] = []
            with frozen_clock():
                findings = drawing.check_file(
                    path, stage="list", root=root, advisories=advisories
                )
            self.assertEqual(len(advisories), 1)
            self.assertNotIn(NEW_CODE, codes(findings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
