"""Offline dispatch gate, using registered facts and no worker channel."""

import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from codist import next as next_tool
from dispatch.M8.tools import run_worker
from tests import test_worker_entry as fixtures


class NextPreflight(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.WorkerEntry()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.root = self.fixture.root

    def register(self, *, activated=True):
        append = self.fixture.add
        with patch.object(self.fixture, "add", side_effect=lambda event, *args, **kwargs:
                          append(event, *args, **kwargs) if activated or event != "task.activated" else None):
            self.fixture.code_fixture(task_paths=("tests/test_inside.py",))

    def prompt(self, *, task=fixtures.TARGET, authority="drawing=DRW-0001", stage="build",
               write="src/thing.py", body=""):
        return self.fixture.put("dispatch/prompt.md", f"<!-- preflight: task={task} {authority} "
                                f"stage={stage} write={write} -->\n{body}")

    def result(self, **kwargs):
        return next_tool.preflight(self.prompt(**kwargs).relative_to(self.root), self.root)

    def assert_blocks(self, result, *codes):
        self.assertFalse(result["ok"])
        self.assertEqual([item["code"] for item in result["blocks"]], list(codes))

    def test_preflight_blocks_task_not_current(self):
        self.register(activated=False)
        result = self.result()
        self.assert_blocks(result, "BLOCK_ROUTE_MISMATCH")
        self.assertIsNone(result["route"]["target"])

    def test_preflight_blocks_stage_mismatch(self):
        self.register()
        result = self.result(stage="drawing")
        self.assert_blocks(result, "BLOCK_ROUTE_MISMATCH")
        self.assertEqual((result["route"]["stage"], result["route"]["target"]), ("dispatch", fixtures.TARGET))

    def test_preflight_blocks_unknown_unittest_module(self):
        self.register()
        self.fixture.put("tests/test_inside.py", "")
        result = self.result(body="py -m unittest tests.test_inside.Case\n不要运行tests.test_review_checks")
        self.assert_blocks(result, "E_PREFLIGHT_TEST_MISSING")
        self.assertIn("tests.test_review_checks", result["blocks"][0]["message"])
        self.assertNotIn("tests.test_inside", result["blocks"][0]["message"])

    def test_preflight_blocks_write_outside_declarations(self):
        self.register()
        result = self.result(write="src/thing.py,src/nope.py")
        self.assert_blocks(result, "E_PREFLIGHT_WRITE_UNAUTHORIZED")
        self.assertIn("src/nope.py", result["blocks"][0]["message"])
        self.assertIn("src/thing.py", result["blocks"][0]["message"])

    def test_preflight_warns_affected_test_outside_writes(self):
        self.register()
        for name in ("inside", "outside"):
            self.fixture.put(f"tests/test_{name}.py", "COMMAND = 'py -m codist.review run --json'\n")
        self.fixture.put("tests/test_other.py", "COMMAND = 'py -m codist.review runner --json'\n")
        (self.root / "tests/test_folder.py").mkdir()
        result = self.result(write="tests/test_inside.py", body="(py -m codist.review run)")
        self.assertTrue(result["ok"], result)
        self.assertEqual([(warn["code"], warn["path"]) for warn in result["warns"]],
                         [("W_AFFECTED_TEST_OUTSIDE_WRITES", "tests/test_outside.py")])

    def test_preflight_is_read_only(self):
        self.register()
        self.fixture.put("drawings/REGISTRY.json", {"untouched": True})
        self.fixture.put("dispatch/prior/done.json", {"untouched": True})
        prompt = self.prompt()

        def snapshot():
            return {path.relative_to(self.root): path.read_bytes() for path in self.root.rglob("*") if path.is_file()}

        before = snapshot()
        run = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "codist.next", "preflight",
                              "--prompt-file", str(prompt), "--json"], cwd=self.root, capture_output=True, check=False)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(json.loads(run.stdout)["ok"])
        self.assertEqual(snapshot(), before)

    def repair_order(self, **overrides):
        task = "REPAIR-01/F05"
        order = {"schema": "codist/repair-order@1", "task": task, "write": ["src/thing.py"],
                 "no_write": ["ledger/**"], "spec": "dispatch/SPEC.md"}
        self.fixture.put("dispatch/order.json", {**order, **overrides})
        return {"task": task, "authority": "order=dispatch/order.json"}

    def test_preflight_accepts_repair_order_mode(self):
        self.register(activated=False)
        args = self.repair_order()
        result = self.result(**args)
        self.assertTrue(result["ok"], result)
        self.assertIsNone(result["route"]["target"])
        self.assert_blocks(self.result(**args, write="src/nope.py"), "E_PREFLIGHT_WRITE_UNAUTHORIZED")
        self.repair_order(task="REPAIR-01/F04")
        self.assert_blocks(self.result(**args), "E_FIELD_OUT_OF_RANGE")

    def test_repair_order_cannot_launch_on_terminal_route(self):
        self.register(activated=False)
        args = self.repair_order()
        facts = {**next_tool.collect_facts(self.root), "milestone_closed": True}
        prompt = self.prompt(**args, stage="done")
        out = self.root / "dispatch/report.md"
        with (patch.object(next_tool, "collect_facts", return_value=facts),
              patch.object(run_worker.subprocess, "Popen") as launch):
            code = run_worker.main(["--repo", str(self.root), "--prompt-file", str(prompt), "--out", str(out)])
            launch.assert_not_called()
        self.assertEqual(code, 2)
        done = json.loads(out.with_suffix(".md.done.json").read_bytes())
        self.assertEqual(done["preflight"]["route"]["stage"], "done")
        self.assert_blocks(done["preflight"], "BLOCK_ROUTE_MISMATCH")

    def test_repair_orders_with_conflicting_denies_cannot_launch(self):
        self.register(activated=False)
        out = self.root / "dispatch/report.md"
        for pattern in ("ledger/current.jsonl", "ledger/**"):
            with self.subTest(pattern=pattern):
                path = "ledger/current.jsonl"
                prompt = self.prompt(**self.repair_order(write=[path], no_write=[pattern]), write=path)
                with patch.object(run_worker.subprocess, "Popen") as launch:
                    code = run_worker.main(["--repo", str(self.root), "--prompt-file", str(prompt), "--out", str(out)])
                    launch.assert_not_called()
                self.assertEqual(code, 2)
                done = json.loads(out.with_suffix(".md.done.json").read_bytes())
                self.assert_blocks(done["preflight"], "E_FIELD_OUT_OF_RANGE")
                self.assertIn("no_write", done["preflight"]["blocks"][0]["message"])

    def test_missing_and_invalid_headers(self):
        late = self.fixture.put("dispatch/late.md", "\n" * 10 + self.prompt().read_text(encoding="utf-8"))
        self.assert_blocks(next_tool.preflight(late, self.root), "E_PREFLIGHT_HEADER_MISSING")
        drive_absolute = "C" + ":/abs.py"  # 盘符绝对路径；拆开写是为了不把机器路径写进源码（portability）
        for field in ({"stage": "bogus"}, {"write": "src/../escape.py"}, {"write": "/abs.py"},
                      {"write": drive_absolute}, {"authority": "drawing=DRW-0002"}):
            with self.subTest(field=field):
                self.assert_blocks(self.result(**field), "E_FIELD_OUT_OF_RANGE")

    def test_run_worker_blocks_before_channel_launch(self):
        self.register()
        prompt = self.prompt(task="DRW-0001/T99", write="src/nope.py")
        out = self.fixture.put("dispatch/report.md", "stale report from a previous run")
        with patch.object(run_worker.subprocess, "Popen") as launch:
            code = run_worker.main(["--repo", str(self.root), "--prompt-file", str(prompt), "--out", str(out)])
        launch.assert_not_called()
        self.assertEqual(code, 2)
        self.assertFalse(out.exists())
        log = out.with_suffix(".md.log").read_text(encoding="utf-8")
        self.assertEqual(len(log.splitlines()), 1)
        self.assertTrue(log.startswith("[preflight] "), log)
        done = json.loads(out.with_suffix(".md.done.json").read_bytes())
        self.assertEqual(done["exit"], 2)
        self.assert_blocks(done["preflight"], "BLOCK_ROUTE_MISMATCH", "E_PREFLIGHT_WRITE_UNAUTHORIZED")

    def test_run_worker_records_skip_reason(self):
        prompt = self.fixture.put("dispatch/legacy.md", "old prompt")
        out = self.root / "dispatch" / "report.md"
        done_file = self.fixture.put("dispatch/report.md.done.json", {"exit": 0, "note": "stale"})

        def attempt_offline(*args):
            self.assertFalse(done_file.exists())
            return 0, "offline"

        with patch.object(run_worker, "_attempt", side_effect=attempt_offline) as attempt:
            code = run_worker.main(["--repo", str(self.root), "--prompt-file", str(prompt), "--out", str(out),
                                    "--skip-preflight", "operator-authorized legacy fixture"])
        self.assertEqual(code, 0)
        attempt.assert_called_once()
        done = json.loads(out.with_suffix(".md.done.json").read_bytes())
        self.assertEqual(done["preflight"], {"skipped": True, "reason": "operator-authorized legacy fixture"})

    def test_run_worker_receipts_prompt_read_errors(self):
        broken = self.fixture.put("dispatch/bad.md", "")
        broken.write_bytes(b"\xff")
        for prompt, skip in ((broken, []), (broken.with_name("missing.md"), ["--skip-preflight", "test reason"])):
            with self.subTest(prompt=prompt.name):
                out = self.fixture.put("dispatch/report.md", "stale")
                with patch.object(run_worker.subprocess, "Popen") as launch:
                    code = run_worker.main(["--repo", str(self.root), "--prompt-file", str(prompt), "--out", str(out), *skip])
                    launch.assert_not_called()
                self.assertEqual(code, 2)
                self.assertFalse(out.exists())
                self.assertIn("E_FIELD_OUT_OF_RANGE", out.with_suffix(".md.log").read_text(encoding="utf-8"))
                done = json.loads(out.with_suffix(".md.done.json").read_bytes())
                self.assert_blocks(done["preflight"], "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(done["prompt_sha256"] is not None, prompt == broken)
