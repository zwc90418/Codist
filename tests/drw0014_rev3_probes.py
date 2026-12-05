from __future__ import annotations

import contextlib
import io
import json
import runpy
import sys
import tempfile
import unittest
from importlib import import_module
from pathlib import Path
from unittest.mock import Mock, patch

from codist.plan import main as plan_main
from tests.test_plan import build_repo

PROBE = (Path(__file__).resolve().parents[1]
         / "dispatch/A1-DRW-0014-rev3/run/probe.py")


class Evidence(unittest.TestCase):
    def run_probe(self, name, *args, expected=0):
        self.assertEqual(runpy.run_path(str(PROBE))[name](*args), expected)

    def test_rebuild(self):
        self.run_probe("rebuild")

    def test_claims_baseline(self):
        self.run_probe("claims")

    def test_findings(self):
        self.run_probe("findings")

    def test_prd_pin(self):
        self.run_probe("prd_pin")

    def test_dispatch_replay(self):
        self.run_probe("dispatch_case", "green")

    def test_dispatch_hold(self):
        self.run_probe("dispatch_case", "hold", expected=2)

    def test_closure_pass(self):
        self.run_probe("closure_case", "green")

    def test_closure_hold(self):
        self.run_probe("closure_case", "hold", expected=2)

    def test_ledger_full(self):
        cli = runpy.run_path(str(PROBE))["cli"]
        self.assertEqual(cli("codist.ledger", "verify", "--full").returncode, 0)

    def test_plan_fixture(self):
        cli = runpy.run_path(str(PROBE))["cli"]
        self.assertEqual(cli("codist.plan", "--check", "--root", "tests/fixtures/plan/clean").returncode, 0)


class PlanTest(unittest.TestCase):
    def test_rev2_registered_then_rev3_draft(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_repo(root)
            active = (root / "drawings/DRW-9001.md").rename(root / "drawings/DRW-0001.md")
            active.write_text(active.read_text(encoding="utf-8").replace("DRW-9001", "DRW-0001"),
                              encoding="utf-8")
            ledger = root / "ledger/current.jsonl"
            events = [json.loads(line) for line in ledger.read_bytes().splitlines()]
            events[1]["payload"]["drawing_id"] = "DRW-0001"
            events.append({"seq": 3, "type": "drawing.validated",
                           "payload": {"drawing_id": "DRW-0014", "revision": 2}})
            ledger.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
            milestones = root / "docs/plan.milestones.json"
            editorial = json.loads(milestones.read_bytes())
            editorial["milestones"].append({"id": "M4", "scope": "plan probe"})
            milestones.write_text(json.dumps(editorial), encoding="utf-8")
            drawing = {"schema": "codist/drawing@7", "drawing_id": "DRW-0014", "revision": 2,
                       "milestone": "M4", "entry": "T03", "tasks": [{"task_id": "T03"}]}
            draft = root / "drawings/DRW-0014.md"
            draft.write_text(f"```codist-drawing\n{json.dumps(drawing)}\n```\n", encoding="utf-8")

            args = ["--root", str(root)]
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                self.assertEqual(plan_main([*args, "--write"]), 0, stderr.getvalue())
                self.assertEqual(plan_main([*args, "--check"]), 0, stderr.getvalue())
            progress = root / "docs/PROGRESS.md"
            existing = progress.read_bytes()

            drawing["revision"] = 3
            draft.write_text(f"```codist-drawing\n{json.dumps(drawing)}\n```\n", encoding="utf-8")
            stderr, derived = io.StringIO(), io.StringIO()
            with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(derived):
                self.assertEqual(plan_main([*args, "--check"]), 2, stderr.getvalue())
                self.assertTrue(stderr.getvalue().startswith("E_PROGRESS_STALE:"), stderr.getvalue())
                self.assertEqual(plan_main([*args, "--stdout"]), 0, stderr.getvalue())

            old_lines = existing.decode("utf-8").splitlines(keepends=True)
            new_lines = derived.getvalue().splitlines(keepends=True)
            self.assertEqual(len(old_lines), len(new_lines))
            self.assertEqual([(old, new) for old, new in zip(old_lines, new_lines, strict=True) if old != new], [
                ("| M4 | plan probe | DRW-0014 rev2 | 0 / 2 | 0 / 3 | 已注册 |\n",
                 "| M4 | plan probe | 无 | 0 / 2 | 0 / 3 | 未出图 |\n"),
                ("| DRW-0014 | M4 | rev2 | 已注册（账本 seq 3） | — | 1 个，全部未开工 | T03 |\n",
                 "| DRW-0014 | M4 | rev3 | 未注册 | — | 1 个，全部未开工 | T03 |\n"),
            ])
            self.assertEqual(progress.read_bytes(), existing)


class Closeout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(PROBE.parent), *sys.path]):
            cls.steps = import_module("run_steps")
            cls.builder = import_module("build_rev3")

    def test_plan_baseline_rejects_any_other_byte_change(self):
        changes = [{"before": "| M4 | rev2 |", "after": "| M4 | none |"},
                   {"before": "| DRW-0014 | rev2 |", "after": "| DRW-0014 | rev3 |"}]
        existing = b"| M4 | rev2 |\nunchanged\n| DRW-0014 | rev2 |\n"
        derived = b"| M4 | none |\nunchanged\n| DRW-0014 | rev3 |\n"
        self.assertTrue(self.steps.matches_plan_baseline(existing, derived, changes))
        for other in (existing, derived.replace(b"unchanged", b"drift"), derived.rstrip(b"\n")):
            self.assertFalse(self.steps.matches_plan_baseline(existing, other, changes))

    def test_review_pending_never_masks_structural_findings(self):
        row = {"pending": "review-not-landed", "ok": False, "exit": 2, "expect_exit": 0,
               "review_codes": ["E_PLACEHOLDER_MISSING"]}
        self.assertTrue(self.steps.review_is_pending(row))
        row["review_codes"].append("E_STEP_RED_NOT_TEST")
        self.assertFalse(self.steps.review_is_pending(row))
        with self.assertRaises(ValueError):
            self.steps.selected_steps("T03-C-04", frozenset({self.steps.REVIEW_STEP}), "--pending")

    def test_signed_md_is_never_rebuilt_and_tampering_is_reported(self):
        original = b"signed Markdown"
        digest = self.builder.sha256(original)
        state = Mock()
        state.read_bytes.return_value = f'{{"md_sha256": "{digest}"}}'.encode("ascii")
        markdown = Mock()
        with patch.object(self.builder, "SIGN_STATE", state), patch.object(self.builder, "MD", markdown):
            markdown.read_bytes.return_value = original
            with self.assertRaisesRegex(ValueError, "refusing to overwrite signed Markdown"):
                self.builder.check_unsigned()
            markdown.read_bytes.return_value = original + b"\n"
            with self.assertRaisesRegex(ValueError, "SHA-256 differs"):
                self.builder.check_unsigned()
        markdown.write_bytes.assert_not_called()
