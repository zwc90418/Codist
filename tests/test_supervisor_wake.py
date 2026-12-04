"""Offline receipts for DRW-0025/T05."""

import io
import json
import os
import shutil
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from datetime import timedelta
from threading import Event
from unittest.mock import patch

from codist import agents_config, channel_adapter, code_bundle, next as next_route, process_tree, review, review_channel
from codist import supervisor, supervisor_loop, supervisor_queue, supervisor_reconcile, supervisor_wake, worker, worker_notifier
from codist.canonical import sha256_hex
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.support import DSH_ENV_KEYS, ROOT, assert_no_live_dsh, scrub_dsh_env
from tests.test_worker_contract import REUSE_CONFIG
from tests import test_worker_entry as worker_fixtures
from tests.test_worker_entry import NOW, TARGET
from tests.registration_support import fixture_append

GATE = {"id": "C-01", "cmd": '{python} -c "from pathlib import Path; print(42); raise SystemExit(7 if Path(\'gate-fail\').exists() else 0)"', "expect_exit": 0}
SAME_CMD = '{python} -c "from pathlib import Path; print(42); raise SystemExit(0 if Path(\'example.py\').exists() else 1)"'
RED_GREEN_STEPS = [
    {"intent": "red", "run": {"id": "C-01", "cmd": SAME_CMD, "expect_exit": 1}},
    {"intent": "green", "run": {"id": "C-02", "cmd": SAME_CMD, "expect_exit": 0}},
]


def available(group):
    return channel_adapter.ProbeResult((group,), (), 0)


def _in_process_review_runner(argv, _cwd):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = review.main(list(argv))
    return rc, out.getvalue(), err.getvalue()


class Fixture(unittest.TestCase):
    def setUp(self, *, steps=None):
        self.fixture = worker_fixtures.WorkerEntry()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        write_document = self.fixture.document
        def document(relative, fence, block):
            if fence == "codist-drawing":
                first, second, *_ = block["tasks"]
                first["steps"] = steps or [{"run": GATE}]
                second.update(traces=first["traces"], declarations=first["declarations"])
            return write_document(relative, fence, block)
        with patch.object(self.fixture, "document", side_effect=document):
            self.fixture.code_fixture()
        self.root = self.fixture.root
        self.store = self.fixture.ledger
        self.now = NOW
        self.enterContext(patch.dict(os.environ, {"DSH_SESSION_ID": ""}))

    def service(self, *, push=None, start=None):
        config = agents_config.resolve(self.root).supervisor
        loop = supervisor_loop.SupervisorLoop(self.root, config, now_fn=lambda: self.now, install_signals=False)
        self.enterContext(loop.lock)
        def launch(run, at, pool):
            return supervisor_wake.start_dispatch(self.root, self.store, run, at, pool,
                                                  lambda: self.now, worker.execute_prepared)
        self.wake = self.enterContext(supervisor_wake.WakeService(self.root, loop, self.store, start=start or launch,
                                     prepare=worker.prepare, collect_facts=next_route.collect_facts,
                                     gate_receipts=worker.gate_receipts, push=push))
        return self.wake

    def tick(self, seconds=1):
        self.now += timedelta(seconds=seconds)
        events = self.store.verified_events()
        return self.wake.tick(self.now, events, drawing_active=supervisor_queue.drawing_facts(events).active)

    def events(self, *kinds):
        return [row for row in self.store.verified_events() if row["type"] in kinds]

    def pull(self):
        with redirect_stdout(output := io.StringIO()):
            self.assertEqual(supervisor.main(["wait", "--root", str(self.root), "--json", "--timeout-s", "1"]), 0)
        return json.loads(output.getvalue())

    def enable_host_review(self):
        self._review_adapter = None

        def runner(argv, cwd):
            with patch.object(channel_adapter, "execute", side_effect=self._review_adapter.execute):
                return _in_process_review_runner(argv, cwd)

        self.enterContext(patch.object(
            review_channel.HostReview, "_DEFAULT_RUNNER", staticmethod(runner),
        ))

    def request_host_review(self, dispatch_id, run_id, answer, *, round_number=1):
        adapter = FakeAdapter(answer)
        self._review_adapter = adapter
        req_path = self.root / "dispatch" / TARGET / f"review-request-{round_number}.json"
        rcpt_path = self.root / "dispatch" / TARGET / f"review-result-{round_number}.json"
        req_path.parent.mkdir(parents=True, exist_ok=True)
        req_bytes = json.dumps({
            "task": TARGET, "dispatch_id": dispatch_id, "run_id": run_id, "round": round_number,
        }, sort_keys=True).encode("utf-8")
        req_sha = sha256_hex(req_bytes)
        tmp_path = req_path.with_name(f".{req_path.name}.{os.getpid()}.tmp")
        tmp_path.write_bytes(req_bytes)
        os.replace(tmp_path, req_path)
        deadline, receipt = time.monotonic() + 10.0, None
        while time.monotonic() < deadline:
            if rcpt_path.is_file():
                try:
                    candidate = json.loads(rcpt_path.read_bytes())
                except (OSError, ValueError):
                    candidate = None
                if (isinstance(candidate, dict)
                        and candidate.get("bound_dispatch_id") == dispatch_id
                        and candidate.get("bound_run_id") == run_id
                        and candidate.get("round") == round_number
                        and candidate.get("request_sha256") == req_sha):
                    receipt = candidate
                    break
            time.sleep(0.01)
        self.assertIsNotNone(receipt, f"host bridge did not write matching {rcpt_path.name}")
        self.assertTrue(receipt["ok"], receipt)
        self.assertEqual(receipt["status"], "completed", receipt)
        self.assertEqual(len(adapter.calls), 1)
        return json.loads((self.root / receipt["report"]).read_bytes())


class DirectDispatch(Fixture):
    def publish_fake_review(self, group, request, *, fail=False, red_evidence=None):
        if getattr(request, "read_only", False):
            return self._review_adapter.execute(group, request)
        dispatch_id = next(line.removeprefix("Dispatch ID: ") for line in request.prompt.splitlines()
                           if line.startswith("Dispatch ID: "))
        bundle = code_bundle.task_path(TARGET)
        diff_path = f"dispatch/{TARGET}/task.diff"
        self.fixture.put("example.py", "value = 1\n")
        self.fixture.put(diff_path, "--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 0\n+value = 1\n")
        artifact = code_bundle.build_bundle(self.root, *TARGET.split("/"), ["example.py"], ["example.py"],
                     {"diff_path": diff_path, "arch_check": {"exit": 0}, "tests": {"exit": 0}}, self.now.isoformat())
        (self.root / bundle).write_bytes(artifact.to_bytes())
        gate = subprocess.run((sys.executable, "-c", "print(42)"), cwd=self.root, capture_output=True, timeout=5, check=True)
        (request.log_dir / "gate.out").write_bytes(gate.stdout)
        if red_evidence is not None:
            actual_line = "" if red_evidence == "no_actual_exit" else (
                "actual_exit: 0\n" if red_evidence in ("out_exit_zero", "all_exit_zero") else
                "actual_exit: 2\n" if red_evidence == "out_exit_mismatch" else
                "actual_exit: 1\nactual_exit: invalid\n" if red_evidence == "dup_actual_exit_invalid" else "actual_exit: 1\n"
            )
            red_bytes = (
                f"cmd: {SAME_CMD}\nexpected_exit: 1\n{actual_line}\n"
                "AssertionError: missing implementation before build\n"
            ).encode("utf-8")
            red_sha = sha256_hex(red_bytes)
            recorded_exit = 0 if red_evidence == "all_exit_zero" else 1
            (request.log_dir / "01-C-01.out").write_bytes(red_bytes)
            if red_evidence != "no_receipt_gate":
                (request.log_dir / "gate-results.json").write_text(json.dumps([
                    {"cmd": SAME_CMD, "exit_code": recorded_exit, "output": "01-C-01.out"},
                    {"cmd": SAME_CMD, "exit_code": gate.returncode, "output": "gate.out"},
                ]), encoding="utf-8")
            if red_evidence != "missing":
                impl_mtime = (self.root / "example.py").stat().st_mtime
                out_file = self.root / f"dispatch/{TARGET}/run/01-C-01.out"
                out_file.parent.mkdir(parents=True, exist_ok=True)
                out_file.write_bytes(red_bytes)
                mtime = impl_mtime + 60 if red_evidence == "too_new" else impl_mtime - 60
                os.utime(out_file, (mtime, mtime))
                recorded_sha = "0" * 64 if red_evidence == "bad_hash" else red_sha
                log_line = (
                    f"r1 | {self.now.isoformat()} | {SAME_CMD} | out=run/02-C-02.out sha256={sha256_hex(gate.stdout)} | exit=0\n"
                    if red_evidence == "no_gates_log_line" else
                    f"r1 | {self.now.isoformat()} | {SAME_CMD} | out=run/01-C-01.out sha256={recorded_sha} | exit={recorded_exit}\n"
                )
                (out_file.parent / "gates.log").write_text(log_line, encoding="utf-8")
                report_row = "" if red_evidence == "no_report_row" else (
                    f"| C-01 | `run/01-C-01.out` | {recorded_exit}（预期） | `{recorded_sha}` |\n"
                )
                (self.root / f"dispatch/{TARGET}/report.md").write_text(
                    f"| 步 | 证据 | 退出 | SHA-256 |\n|---|---|---:|---|\n{report_row}",
                    encoding="utf-8",
                )
        else:
            (request.log_dir / "gate-results.json").write_text(json.dumps([{
                "cmd": GATE["cmd"], "exit_code": gate.returncode, "output": "gate.out"}]), encoding="utf-8")
        answer = baseline_answer()
        answer["lenses"]["biz"]["coverage"][0].update(req="REQ-01", ac="AC-01")
        if fail:
            answer["findings"] = [dict(id="F1", lens="break", path="example.py", line=1,
                                      severity="P1", code="BREAK_API_CHANGED", message="restore the original behavior",
                                      evidence="value = 1 on line 1")]
        run_id = getattr(request, "request_id", None) or request.log_dir.name
        self.request_host_review(dispatch_id, run_id, answer, round_number=1)
        return channel_adapter.ExecResult(True, "succeeded", exit_code=0)

    def configure_review(self):
        confirm_discipline(self.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copyfile(REUSE_CONFIG / name, self.root / name)
        configure_readonly(self.root)
        self.enable_host_review()

    def launch_review(self, execute=None):
        self.configure_review()
        worker_fn = execute or self.publish_fake_review
        def dispatch_exec(group, request):
            if request.read_only:
                return self._review_adapter.execute(group, request)
            return worker_fn(group, request)
        with patch.object(channel_adapter, "execute", side_effect=dispatch_exec):
            self.assertEqual(self.tick()["action"], "dispatch")
            self.wake.active.future.result(timeout=10)

    def test_ready_to_accept_without_supervisor(self):
        self.configure_review()
        with (redirect_stdout(io.StringIO()), patch.object(channel_adapter, "execute", side_effect=self.publish_fake_review)):
            self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
        events = self.store.verified_events()
        self.assertIn("dispatch.started", [event["type"] for event in events],
                      "a machine tick must start a worker dispatch without an Agent supervisor")
        requested, started = self.events("dispatch.requested", "dispatch.started")
        runner = requested["payload"]["runner"]
        self.assertEqual(started["payload"]["runner"], runner)
        self.assertTrue((self.root / requested["payload"]["prompt"]["path"]).is_file())
        raw = (self.root / "run" / "inbox" / f"{runner['run_id']}.done.json").read_bytes()
        envelope = json.loads(raw)
        self.assertEqual(envelope["dispatch_id"], requested["payload"]["dispatch_id"])
        self.assertEqual(envelope["report_path"], worker_notifier.report_destination(envelope["dispatch_id"]))
        (self.root / "run" / "supervisor" / "inflight" / f"{envelope['dispatch_id']}.json").unlink()
        with redirect_stdout(io.StringIO()), patch.object(review, "_invoke_channel") as invoke:
            for kind in ("task.completed", "review.requested", "task.accepted"):
                self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
                self.assertEqual(len(self.events(kind)), 1, (kind, self.events("dispatch.ended")))
            invoke.assert_not_called()

    def test_missing_report_is_explained_and_fails_closed(self):
        self.service()
        self.assertEqual(self.tick()["action"], "dispatch")
        self.wake.active.future.result(timeout=5)
        runner = self.events("dispatch.requested")[0]["payload"]["runner"]
        envelope = json.loads((self.root / "run" / "inbox" / f"{runner['run_id']}.done.json").read_bytes())
        self.assertIsNone(envelope["report_path"])
        self.assertTrue(envelope["notes"])
        self.assertEqual(self.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor(self):
        self.fixture.put(f"dispatch/{TARGET}/task_guidance.md", "Use the offline fixture.")
        self.service()
        self.launch_review()
        requested = self.events("dispatch.requested")[0]["payload"]
        prompt = (self.root / requested["prompt"]["path"]).read_bytes()
        self.assertIn(b"Use the offline fixture.", prompt)
        self.assertEqual(sha256_hex(prompt), requested["prompt"]["sha256"])
        report_path = worker_notifier.report_destination(requested["dispatch_id"])
        report_sha = sha256_hex((self.root / report_path).read_bytes())
        with patch.object(channel_adapter, "probe") as probe, patch.object(review, "_invoke_channel") as invoke:
            for action, kind in (("complete", "task.completed"), ("reviewing", "review.requested"), ("accept", "task.accepted")):
                before = len(self.store.verified_events())
                result = self.tick()
                self.assertEqual(result["action"], action, result)
                self.assertEqual([row["type"] for row in self.store.verified_events()[before:] if row["type"] != "dispatch.ended"], [kind])
            self.assertEqual(result["report_sha256"], report_sha)
            self.assertEqual(len(self.events("dispatch.requested")), 1)
            self.assertEqual(self.tick()["action"], "activate_task")
            probe.assert_not_called()
            invoke.assert_not_called()
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        self.assertEqual(self.tick()["action"], "dispatch")
        self.assertEqual(len(self.events("dispatch.requested")), 2)
        ended = self.events("dispatch.ended")[0]["payload"]
        self.assertEqual(ended["review"], report_path)
        self.assertNotIn("run_id", ended)
        self.assertNotIn("run_id", ended["excerpt"])

    def test_unbound_envelope_fails_closed(self):
        self.service()
        worker_notifier.deliver(self.root / "run", worker_notifier.DoneEnvelope(
            "unbound", "ready_to_accept", 0, None, None, "verify", "D-unbound"))
        self.assertEqual(self.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertFalse(self.events("task.completed", "task.accepted", "dispatch.requested"))

    def test_report_changed_after_reviewing_fails_closed(self):
        self.service()
        self.launch_review()
        self.assertEqual(self.tick()["action"], "complete")
        self.assertEqual(self.tick()["action"], "reviewing")
        report_path = self.root / self.events("dispatch.ended")[0]["payload"]["review"]
        report_path.write_bytes(report_path.read_bytes() + b" ")
        self.assertEqual(self.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertFalse(self.events("task.accepted"))

    def test_gate_output_changed_fails_closed(self):
        self.service()
        self.launch_review()
        (self.wake.active.run.run_dir / "gate.out").write_bytes(b"different output")
        self.assertEqual(self.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_real_gate_failure_overrides_worker_exit_zero(self):
        self.service()
        self.fixture.put("gate-fail", "force actual command to exit 7")
        self.launch_review()
        reference = json.loads((self.wake.active.run.run_dir / "receipt.json").read_bytes())
        self.assertEqual(reference["gates"][0]["exit_code"], 0)
        self.assertEqual(self.tick()["trigger"], supervisor_wake.WAKE_INVALID)
        packet = self.pull()
        self.assertEqual(packet["target"], TARGET)
        self.assertIn("exited 7; expected 0", packet["reason"])
        receipt, = [row["data"] for row in supervisor_loop.read_ops_logs(self.root)
                    if row["event"] == "supervisor.gate.executed"]
        self.assertEqual((receipt["exit_code"], receipt["output"].strip()), (7, "42"))
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_cold_start_consumes_envelope_arriving_on_next_tick(self):
        self.configure_review()
        with (redirect_stdout(io.StringIO()), patch.object(channel_adapter, "execute", side_effect=self.publish_fake_review)):
            self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
        requested, = self.events("dispatch.requested")
        run_id = requested["payload"]["runner"]["run_id"]
        path = self.root / "run" / "inbox" / f"{run_id}.done.json"
        envelope = path.read_bytes()
        path.unlink()

        def after_first_tick(loop, _max_ticks):
            self.assertEqual(loop._ticks, 1)
            self.assertFalse(self.events("dispatch.ended", "dispatch.reconciled", "task.completed"))
            path.write_bytes(envelope)

        with (redirect_stdout(io.StringIO()), patch.object(supervisor_loop, "_probe_pid", return_value="alive"),
              patch.object(supervisor_loop.SupervisorLoop, "_wait_next_tick", after_first_tick)):
            self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "2"]), 0)
        self.assertEqual(len(self.events("dispatch.ended", "task.completed")), 2)
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        self.assertFalse(self.events("task.accepted"))

    def test_unrelated_note_between_snapshots_does_not_block_completion(self):
        self.service()

        def publish_with_note(group, request):
            self.fixture.add("note.recorded", {"note_id": "N-control", "kind": "risk", "text": "unrelated",
                             "affects_current": False}, "note", "N-control", role="worker")
            return self.publish_fake_review(group, request)

        self.launch_review(publish_with_note)
        run_dir = self.wake.active.run.run_dir
        self.assertIn("ledger/current.jsonl", json.loads((run_dir / "denylist-before.json").read_bytes()))
        self.assertEqual(json.loads((run_dir / "denylist.json").read_bytes())["changes"], [])
        for action in ("complete", "reviewing", "accept"):
            self.assertEqual(self.tick()["action"], action)
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())

    def test_failed_report_pauses_for_repair_with_task_and_reason(self):
        self.service()
        self.launch_review(lambda group, request: self.publish_fake_review(group, request, fail=True))
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["trigger"], "repair", wake)
        self.assertEqual(wake["target"], TARGET)
        self.assertIn("F1: restore the original behavior", wake["reason"])
        self.assertEqual(wake["evidence"], [self.events("dispatch.ended")[0]["payload"]["review"]])
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_red_and_green_same_command_advances_with_historical_red_evidence(self):
        self.setUp(steps=RED_GREEN_STEPS)
        self.service()
        self.launch_review(lambda group, request: self.publish_fake_review(group, request, red_evidence="valid"))
        for action in ("complete", "reviewing", "accept"):
            self.assertEqual(self.tick()["action"], action)
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
        ops = supervisor_loop.read_ops_logs(self.root)
        executed = {row["data"]["gate"] for row in ops if row["event"] == "supervisor.gate.executed"}
        verified = {row["data"]["gate"] for row in ops if row["event"] == "supervisor.gate.red_verified"}
        self.assertEqual(executed, {"C-02"})
        self.assertEqual(verified, {"C-01"})

    def test_red_step_missing_or_invalid_evidence_wakes(self):
        modes = (
            "missing", "bad_hash", "too_new", "out_exit_zero", "all_exit_zero",
            "out_exit_mismatch", "no_report_row", "no_receipt_gate", "dup_actual_exit_invalid",
        )
        for mode in modes:
            with self.subTest(mode=mode):
                self.setUp(steps=RED_GREEN_STEPS)
                self.service()
                self.launch_review(lambda group, request, m=mode: self.publish_fake_review(group, request, red_evidence=m))
                result = self.tick()
                wake = self.pull()
                self.assertEqual(result["trigger"], "red_evidence_missing", wake)
                self.assertEqual(wake["trigger"], "red_evidence_missing")
                self.assertEqual(wake["target"], TARGET)
                self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_red_evidence_without_optional_annotations_still_advances(self):
        # 仓库里没有任何生产者会写 `actual_exit:` 尾行或 run/gates.log；这两者只作一致性旁证，缺失不得阻断。
        for mode in ("no_actual_exit", "no_gates_log_line"):
            with self.subTest(mode=mode):
                self.setUp(steps=RED_GREEN_STEPS)
                self.service()
                self.launch_review(lambda group, request, m=mode: self.publish_fake_review(group, request, red_evidence=m))
                for action in ("complete", "reviewing", "accept"):
                    self.assertEqual(self.tick()["action"], action, mode)

    def test_red_evidence_same_path_other_command_rejected(self):
        self.setUp(steps=RED_GREEN_STEPS)
        self.service()

        def publish_same_path_other_cmd(group, request):
            result = self.publish_fake_review(group, request, red_evidence="valid")
            run_dir = self.root / f"dispatch/{TARGET}/run"
            out_sha = sha256_hex((run_dir / "01-C-01.out").read_bytes())
            (run_dir / "gates.log").write_text(
                f"r1 | {self.now.isoformat()} | C-02 | out=run/01-C-01.out sha256={out_sha} | exit=0\n",
                encoding="utf-8",
            )
            return result

        self.launch_review(publish_same_path_other_cmd)
        result = self.tick()
        wake = self.pull()
        self.assertEqual(result["action"], "wake", result)
        self.assertEqual(result["trigger"], "red_evidence_missing", wake)
        self.assertEqual(wake["trigger"], "red_evidence_missing")
        self.assertEqual(wake["target"], TARGET)
        self.assertFalse(self.events("task.completed", "task.accepted"))

    def test_unrelated_note_during_validation_still_advances_to_accept(self):
        self.service()
        self.launch_review()
        real_run = process_tree.run_registered_gate
        seq = [0]

        def run_with_note(root, gate, timeout_s):
            seq[0] += 1
            self.fixture.add("note.recorded", {"note_id": f"N-val-{seq[0]}", "kind": "risk",
                             "text": "unrelated during validation", "affects_current": False},
                             "note", f"N-val-{seq[0]}", role="worker")
            return real_run(root, gate, timeout_s)

        with patch.object(process_tree, "run_registered_gate", side_effect=run_with_note):
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(self.tick()["action"], action)
        self.assertEqual(seq[0], 3)
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())

    def test_other_task_grant_issued_and_proposal_decided_during_validation_advance(self):
        drawing_id = TARGET.split("/")[0]
        self.fixture.add("proposal.raised", {
            "proposal_id": "P-other", "kind": "continue", "reason": "other task proposal",
            "drawing_id": drawing_id, "task_id": "T02",
        }, "proposal", "P-other", role="worker")
        self.service()
        self.launch_review()
        real_run = process_tree.run_registered_gate
        seq = [0]

        def run_with_other_task_events(root, gate, timeout_s):
            seq[0] += 1
            self.fixture.add("grant.issued", {
                "grant_id": f"G-other-{seq[0]}", "task": f"{drawing_id}/T02",
                "scope": {"drawings": [drawing_id], "milestones": ["M1"]},
                "owner": "operator", "capability_ref": "offline",
                "expires_at": (self.now + timedelta(hours=1)).isoformat(), "reason": "grant for other task",
            }, "grant", f"G-other-{seq[0]}", role="supervisor")
            if seq[0] == 1:
                self.fixture.add("proposal.decided", {
                    "proposal_id": "P-other", "decision": "continue", "reason": "other task ruling",
                }, "proposal", "P-other", role="supervisor")
            return real_run(root, gate, timeout_s)

        with patch.object(process_tree, "run_registered_gate", side_effect=run_with_other_task_events):
            for action in ("complete", "reviewing", "accept"):
                self.assertEqual(self.tick()["action"], action)
        self.assertEqual(seq[0], 3)
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())

    def test_same_task_event_or_evidence_change_during_validation_pauses(self):
        for kind in ("task_event", "receipt_changed", "proposal_decided", "grant_issued"):
            with self.subTest(kind=kind):
                self.setUp()
                drawing_id, task_id = TARGET.split("/")
                if kind == "proposal_decided":
                    self.fixture.add("proposal.raised", {
                        "proposal_id": "P-this", "kind": "repair", "reason": "current task proposal",
                        "drawing_id": drawing_id, "task_id": task_id,
                    }, "proposal", "P-this", role="worker")
                self.service()
                self.launch_review()
                run_dir = self.wake.active.run.run_dir
                real_run = process_tree.run_registered_gate

                def run_with_drift(root, gate, timeout_s, mode=kind, rdir=run_dir):
                    if mode == "task_event":
                        self.fixture.add("task.blocked", {"drawing_id": drawing_id,
                                         "task_id": task_id, "reason": "concurrent block"},
                                         "task", TARGET, role="supervisor")
                    elif mode == "proposal_decided":
                        self.fixture.add("proposal.decided", {
                            "proposal_id": "P-this", "decision": "repair", "reason": "ruling for current task",
                        }, "proposal", "P-this", role="supervisor")
                    elif mode == "grant_issued":
                        self.fixture.add("grant.issued", {
                            "grant_id": "G-this", "task": TARGET,
                            "scope": {"drawings": [drawing_id], "milestones": ["M1"]},
                            "owner": "operator", "capability_ref": "offline",
                            "expires_at": (self.now + timedelta(hours=1)).isoformat(), "reason": "grant for current task",
                        }, "grant", "G-this", role="supervisor")
                    else:
                        receipt_path = rdir / "receipt.json"
                        receipt_path.write_bytes(receipt_path.read_bytes() + b" ")
                    return real_run(root, gate, timeout_s)

                with patch.object(process_tree, "run_registered_gate", side_effect=run_with_drift):
                    result = self.tick()
                self.assertEqual(result["trigger"], supervisor_wake.WAKE_INVALID, result)
                self.assertEqual(self.pull()["trigger"], supervisor_wake.WAKE_INVALID)
                self.assertFalse(self.events("task.completed", "task.accepted"))


class WakePacket(Fixture):
    def configure_offline_reviewer(self):
        self.fixture.put(".codist/agents.json", {"review": [
            {"channel": "fake", "provider": "offline", "model": "fixture", "effort": "high",
             "timeout_s": 10, "priority": 1, "read_only": True}]})

    def test_cold_start_does_not_use_local_pid_as_remote_termination(self):
        self.configure_offline_reviewer()
        config = {"defaults": [{"channel": "dsh", "provider": "offline", "model": "offline", "effort": "high",
                                "timeout_s": 1200, "priority": 1}]}
        self.fixture.put("isolated-home/agents.json", config)
        with (redirect_stdout(io.StringIO()), patch.object(channel_adapter, "probe", side_effect=available),
              patch.object(worker, "execute_prepared")):
            self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
        request, = self.events("dispatch.requested")
        did, runner = request["payload"]["dispatch_id"], request["payload"]["runner"]
        self.assertEqual(runner["channel"], "dsh")
        inflight = self.root / "run" / "supervisor" / "inflight" / f"{did}.json"
        self.assertNotIn("pid", json.loads(inflight.read_bytes()))
        supervisor_loop.write_inflight_meta(self.root, did, run_id=runner["run_id"], pid=123)
        with redirect_stdout(io.StringIO()), patch.object(supervisor_loop, "_probe_pid", return_value="dead") as probe:
            for _attempt in range(2):
                self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
                self.assertEqual(self.pull()["trigger"], "remote_unconfirmed")
                (self.root / supervisor_wake.WAKE_PATH).unlink()
            probe.assert_not_called()
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        self.assertFalse(self.events("dispatch.reconciled", "dispatch.ended"))
        worker_notifier.deliver(self.root / "run", worker_notifier.DoneEnvelope(
            runner["run_id"], "argue_pending", 0, None, None, "operator input", did))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(supervisor.main(["run", "--root", str(self.root), "--max-ticks", "1"]), 0)
        self.assertEqual(self.pull()["trigger"], "argue_pending")
        self.assertEqual(len(self.events("dispatch.requested")), 1)
        self.assertEqual(len(self.events("dispatch.ended")), 1)

    def test_legacy_channel_records_effective_timeout(self):
        self.configure_offline_reviewer()
        self.fixture.put("isolated-home/agents.json", {})
        self.fixture.put("worker/default.json", {"channels": [
            {"channel": "local", "vendor": "offline", "model": "legacy", "effort": "high"}]})
        self.assertIsNone(agents_config.resolve(self.root).worker["code"][0]["timeout_s"])
        self.service()
        with patch.object(channel_adapter, "probe", side_effect=available), patch.object(worker, "execute_prepared"):
            self.assertEqual(self.tick()["action"], "dispatch")
            self.wake.active.future.result(timeout=5)
        request, = self.events("dispatch.requested")
        self.assertEqual(request["payload"]["timeout_s"], channel_adapter.MAX_WALL_S)

    def test_three_triggers_and_risk_note_with_unrelated_control(self):
        for trigger in ("argue_pending", "propose_pending", "max_rounds_reached"):
            with self.subTest(trigger=trigger):
                self.setUp()
                self.service()
                def declare(_group, request):
                    dispatch_id = self.events("dispatch.requested")[-1]["payload"]["dispatch_id"]
                    (request.log_dir / "terminal.json").write_text(json.dumps({
                        "dispatch_id": dispatch_id, "run_id": request.request_id, "terminal_state": trigger}), encoding="utf-8")
                    return channel_adapter.ExecResult(True, "succeeded", exit_code=0)
                with patch.object(channel_adapter, "execute", side_effect=declare):
                    self.assertEqual(self.tick()["action"], "dispatch")
                    self.wake.active.future.result(timeout=5)
                listening, timer = Event(), Event()
                def waiting(delay):
                    listening.set()
                    timer.wait(delay)
                with ThreadPoolExecutor(max_workers=1) as pool:
                    waiter = pool.submit(supervisor_wake.wait, self.root, timeout_s=5, sleep=waiting)
                    self.assertTrue(listening.wait(2))
                    self.assertFalse(waiter.done())
                    self.assertEqual(self.tick()["trigger"], trigger)
                    self.assertEqual(waiter.result(timeout=5)["trigger"], trigger)
                self.assertEqual(self.pull()["trigger"], trigger)
        self.setUp()
        self.service()
        self.assertEqual(self.tick()["action"], "dispatch")
        for affects, expected in ((False, "in_flight"), (True, "wake")):
            self.fixture.add("note.recorded", {"note_id": f"N-{int(affects)}", "kind": "risk", "text": "fake note",
                             "affects_current": affects}, "note", f"N-{int(affects)}", role="worker")
            with patch.object(self.wake.active.future, "done", return_value=False):
                self.assertEqual(self.tick()["action"], expected)
        self.assertEqual(self.pull()["trigger"], "risk_note")


class PushDelivery(Fixture):
    def test_dsh_push_success_fallback_and_non_dsh_skip(self):
        bridge = supervisor_wake.dsh_bridge
        with (patch.object(bridge, "_read_secret", return_value=b"offline-fixture-only"),
              patch.object(bridge, "sign_cookie", return_value="offline-fixture-cookie"),
              patch.object(bridge, "send_prompt") as send):
            with patch.dict(os.environ, {"DSH_WEB_URL": "http://127.0.0.1:1", "DSH_SESSION_ID": "offline-session",
                                         "DSH_HOME": str(self.fixture.home)}):
                wake = self.service(push=supervisor_wake.dsh_transport())
            self.assertIsNotNone(wake.push)
            for error, event in ((None, "supervisor.wake.pushed"), (OSError("offline failure"), "supervisor.wake.push_fallback")):
                send.side_effect = error
                wake.pause("test_push", self.now, TARGET, "offline push fixture")
                self.assertEqual(self.pull()["trigger"], "test_push")
                wake.delivery.result(timeout=5)
                self.assertIn(event, [row["event"] for row in supervisor_loop.read_ops_logs(self.root)])
                (self.root / supervisor_wake.WAKE_PATH).unlink()
            wake.push = supervisor_wake.dsh_transport()
            self.assertIsNone(wake.push)
            wake.pause("test_push", self.now, TARGET, "offline non-DSH fixture")
            self.assertEqual(self.pull()["trigger"], "test_push")
            self.assertEqual(send.call_count, 2)


class DshIsolation(unittest.TestCase):
    def test_scrubbed_process_env_disables_dsh_transport(self):
        for key in DSH_ENV_KEYS:
            self.assertFalse(os.environ.get(key), f"{key} must be empty in test process")
        assert_no_live_dsh()
        self.assertIsNone(supervisor_wake.dsh_transport())

    def test_tests_package_import_scrubs_inherited_dsh_env_in_fresh_process(self):
        env = os.environ.copy()
        env.update({
            "DSH_WEB_URL": "http://127.0.0.1:1",
            "DSH_HOME": "offline-dsh-home",
            "DSH_SESSION_ID": "offline-dsh-session",
        })
        script = (
            "import os, tests; "
            "from codist import supervisor_wake; "
            "assert all(not os.environ.get(k) for k in ('DSH_WEB_URL', 'DSH_HOME', 'DSH_SESSION_ID')); "
            "assert supervisor_wake.dsh_transport() is None"
        )
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", script],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(proc.returncode, 0, f"stdout={proc.stdout!r} stderr={proc.stderr!r}")

    def test_scrub_dsh_env_filters_in_place_and_assert_catches_leak(self):
        env = {
            "DSH_WEB_URL": "http://127.0.0.1:1",
            "DSH_HOME": "offline-dsh-home",
            "DSH_SESSION_ID": "offline-dsh-session",
            "KEEP_ME": "yes",
        }
        with self.assertRaises(AssertionError):
            assert_no_live_dsh(env)
        returned = scrub_dsh_env(env)
        self.assertIs(returned, env)
        for key in DSH_ENV_KEYS:
            self.assertNotIn(key, env)
        self.assertEqual(env["KEEP_ME"], "yes")
        assert_no_live_dsh(env)


class Stall(Fixture):
    def test_soft_budget_pauses_without_cancelling_inflight_tree(self):
        data = json.loads(self.fixture.home.joinpath("agents.json").read_bytes())
        self.fixture.put("isolated-home/agents.json", data | {"supervisor": {"task_budget_s": 20}})
        self.service()
        self.assertEqual(self.tick()["action"], "dispatch")
        active = self.wake.active
        with patch.object(active.future, "done", return_value=False):
            self.assertEqual(self.tick(seconds=20)["trigger"], "soft_budget")
            self.assertEqual(self.pull()["trigger"], "soft_budget")
            self.assertIsNone(self.wake.loop._stop_cause)
            self.assertFalse(active.control.cancelled.is_set())

    def test_channel_switch(self):
        self.assert_stall_switch()

    def test_soft_budget_pause_still_reclaims_and_cools_silent_channel(self):
        self.assert_stall_switch(soft_budget=True)

    def assert_stall_switch(self, *, soft_budget=False):
        first = {"channel": "fake", "provider": "offline", "model": "first", "effort": "high", "timeout_s": 1200, "priority": 1}
        limits = {"stall_timeout_s": 300}
        if soft_budget:
            limits["task_budget_s"] = 20
        self.fixture.put("isolated-home/agents.json", {"defaults": [dict(first, priority=2, model="second"), first],
                         "supervisor": limits})
        cancelled = []
        execution = []

        def execute(run, _now, *, started, control):
            execution.append(run.group["model"])
            if not control.cancelled.wait(timeout=5):
                raise AssertionError("fake process tree did not receive cancellation")
            cancelled.append(run.group["model"])

        def start(run, at, pool):
            return supervisor_wake.start_dispatch(self.root, self.store, run, at, pool, lambda: self.now, execute)

        self.service(start=start)
        self.assertEqual(self.tick()["action"], "dispatch")
        if soft_budget:
            self.assertEqual(self.tick(seconds=20)["trigger"], "soft_budget")
            self.assertEqual(self.tick(seconds=279)["action"], "paused")
        else:
            self.assertEqual(self.tick(seconds=299)["action"], "in_flight")
        self.assertFalse(self.wake.active.control.cancelled.is_set())
        self.assertEqual(self.tick()["action"], "reclaiming")
        self.wake.active.future.result(timeout=5)
        self.assertEqual(cancelled, ["first"])
        self.assertEqual(self.tick()["action"], "channel_cooled")
        if soft_budget:
            self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
            self.assertEqual(len(self.events("dispatch.requested")), 1)
        self.assertEqual(self.tick()["action"], "dispatch")
        self.assertEqual(self.wake.active.run.group["model"], "second")
        self.assertEqual(self.tick(seconds=300)["action"], "reclaiming")
        self.wake.active.future.result(timeout=5)
        self.assertEqual(self.tick()["trigger"], "E_PROGRESS_STALE")
        self.assertEqual(self.pull()["trigger"], "E_PROGRESS_STALE")
        self.assertEqual(execution, cancelled)
        self.assertEqual(cancelled, ["first", "second"])
        self.assertEqual(supervisor_reconcile.fold_dispatch_states(self.store.verified_events()).attempts_by_task[TARGET], 0)

    def test_consecutive_stalls_persist_across_pause_and_restart(self):
        first = {"channel": "fake", "provider": "offline", "model": "first", "effort": "high", "timeout_s": 1200, "priority": 1}
        groups = [dict(first, priority=3, model="third"), dict(first, priority=2, model="second"), first]
        self.fixture.put("isolated-home/agents.json", {
            "defaults": groups, "supervisor": {"stall_timeout_s": 300, "task_budget_s": 20},
        })
        cancelled, execution = [], []

        def execute(run, _now, *, started, control):
            execution.append(run.group["model"])
            if not control.cancelled.wait(timeout=5):
                raise AssertionError("fake process tree did not receive cancellation")
            cancelled.append(run.group["model"])

        def start(run, at, pool):
            return supervisor_wake.start_dispatch(self.root, self.store, run, at, pool, lambda: self.now, execute)

        self.service(start=start)
        self.assertEqual(self.tick()["action"], "dispatch")
        self.assertEqual(self.tick(seconds=20)["trigger"], "soft_budget")
        self.assertEqual(self.tick(seconds=279)["action"], "paused")
        self.assertEqual(self.tick()["action"], "reclaiming")
        self.wake.active.future.result(timeout=5)
        self.assertEqual(self.tick()["action"], "channel_cooled")
        self.assertFalse((self.root / supervisor_wake.WAKE_PATH).exists())
        self.assertIsNone(self.wake.loop._stop_cause)
        stall_state = json.loads((self.root / supervisor_wake.STALL_PATH).read_bytes())
        self.assertEqual((stall_state["target"], stall_state["count"]), (TARGET, 1))
        self.wake.loop.lock.release()

        self.service(start=start)
        self.assertEqual(self.wake.stalls, 0)
        self.assertEqual(self.tick()["action"], "dispatch")
        self.assertEqual(self.wake.active.run.group["model"], "second")
        self.assertEqual(self.tick(seconds=300)["action"], "reclaiming")
        self.wake.active.future.result(timeout=5)
        self.assertEqual(self.tick()["trigger"], "E_PROGRESS_STALE")
        self.assertEqual(self.pull()["trigger"], "E_PROGRESS_STALE")
        self.assertEqual(execution, ["first", "second"])
        self.assertEqual(cancelled, ["first", "second"])
        self.assertEqual(len(self.events("dispatch.requested")), 2)
        stall_state = json.loads((self.root / supervisor_wake.STALL_PATH).read_bytes())
        self.assertEqual(stall_state["count"], 2)
        self.assertEqual(supervisor_reconcile.fold_dispatch_states(self.store.verified_events()).attempts_by_task[TARGET], 0)


class ReplaceWakeIdentity(unittest.TestCase):
    """DRW-0047/T02 (D-7b71 F-02): replace_wake must verify packet ownership instead of short-circuiting on equality."""

    def test_replace_wake_requires_packet_identity(self):
        import tempfile
        from pathlib import Path
        from codist import dispatch as dispatch_api, ledger_store, supervisor_budget, supervisor_lease

        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as home_dir:
            root = Path(td)
            store = ledger_store.Ledger(root)
            t0 = NOW
            drw_id, tid = TARGET.split("/")
            sup_actor = {"role": "supervisor", "id": "codist.supervisor"}
            val_actor = {"role": "validator", "id": "codist.validator"}
            fixture_append(store, "drawing.validated", val_actor, {"kind": "drawing", "id": drw_id, "rev": 1},
                         {"drawing_id": drw_id, "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
                          "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64}, "milestone": "M9", "task_ids": [tid]},
                         at=(t0 - timedelta(minutes=10)).isoformat())
            store.append("drawing.activated", sup_actor, {"kind": "drawing", "id": drw_id},
                         {"drawing": {"id": drw_id, "rev": 1}}, at=(t0 - timedelta(minutes=9)).isoformat())
            store.append("task.activated", sup_actor, {"kind": "task", "id": TARGET},
                         {"drawing_id": drw_id, "task_id": tid}, at=(t0 - timedelta(minutes=8)).isoformat())
            spec = dispatch_api.DispatchSpec(
                "D-first", "worker", TARGET, dispatch_api.Runner("fake", "offline", "m1", "high", run_id="r1"),
                60, "p.txt", "d" * 64, worker_type="code", artifact_kind="code", stage="build",
                drawing_id=drw_id, drawing_revision=1,
            )
            store.append("dispatch.requested", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         dispatch_api.requested_payload(spec) | {"task_id": tid},
                         at=(t0 - timedelta(minutes=7)).isoformat())
            store.append("dispatch.started", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         {"dispatch_id": "D-first", "prompt_sha256": "d" * 64},
                         at=(t0 - timedelta(minutes=7)).isoformat())
            store.append("dispatch.ended", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         {"dispatch_id": "D-first", "outcome": "error", "exit_code": 1, "error_class": "E_TEST",
                          "excerpt": {"reason": "fail"}, "tier": 1, "blocked_code": None},
                         at=(t0 - timedelta(minutes=6)).isoformat())
            blk1 = store.append("task.blocked", sup_actor, {"kind": "task", "id": TARGET},
                                {"drawing_id": drw_id, "task_id": tid, "code": "BLOCK_VERDICT_CONFLICT",
                                 "suggested_action": "escalate", "default_if_ignored": "stay blocked",
                                 "reason": "first verdict conflict"},
                                at=t0.isoformat())

            with patch.dict(os.environ, {"CODIST_HOME": home_dir}, clear=False):
                guard = supervisor.SupervisorLeaseGuard(root, codist_home=home_dir, now_fn=lambda: t0)
                lease = guard.bind("sup-rw", supervisor_pid=os.getpid(), now=t0)
                sup_env = {
                    supervisor_lease.ENV_ROLE: "supervisor",
                    supervisor_lease.ENV_SESSION: lease.session_id,
                    supervisor_lease.ENV_EPOCH: str(lease.epoch),
                    supervisor_lease.ENV_KEY: lease.lease_key,
                    supervisor_lease.ENV_ACTOR: f"supervisor:{lease.session_id}",
                }
                cli = supervisor.SupervisorDryRunCli(now_fn=lambda: t0)
                first = cli.enforce_convergence_gate(root, target=TARGET, now=t0, env=sup_env)
                self.assertEqual(first["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                first_rcpt = supervisor._wake_receipt(root)
                self.assertEqual(first_rcpt["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])

                # Unblock and re-block at the EXACT SAME timestamp with same code and round_keys.
                store.append("task.unblocked", sup_actor, {"kind": "task", "id": TARGET},
                             {"drawing_id": drw_id, "task_id": tid, "to": "current",
                              "reason": "operator cleared", "capability_ref": "operator@2026-11-29:unblock"},
                             at=t0.isoformat())
                blk2 = store.append("task.blocked", sup_actor, {"kind": "task", "id": TARGET},
                                    {"drawing_id": drw_id, "task_id": tid, "code": "BLOCK_VERDICT_CONFLICT",
                                     "suggested_action": "escalate", "default_if_ignored": "stay blocked",
                                     "reason": "first verdict conflict"},
                                    at=t0.isoformat())

                # Calling with unrelated replace_wake must NOT short-circuit on ex == dict(pkt) or adopt old wake.
                with self.assertRaises(supervisor_budget.BudgetError) as conflict:
                    cli.enforce_convergence_gate(
                        root, target=TARGET, now=t0, replace_wake=("D-other", "W-other"), env=sup_env,
                    )
                self.assertEqual(conflict.exception.kind, "conflict")
                self.assertEqual(supervisor._wake_receipt(root)["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])
                self.assertIsNotNone(supervisor._pending_wake(root, TARGET, block_id=(blk2["seq"], "BLOCK_VERDICT_CONFLICT")))

                # Positive control & F-04: when wake_packet matches replace_wake, write failure MUST NOT update wake-delivered.json;
                # once write succeeds, replacement updates wake-delivered.json to blk2 and clears pending_wake.
                wake_path = root / supervisor_wake.WAKE_PATH
                wake_path.write_text(json.dumps({
                    "schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": "soft_budget",
                    "at": t0.isoformat(), "target": TARGET, "dispatch_id": "D-soft", "run_id": "R-soft",
                    "wake_id": "W-soft", "worker_type": "code", "reason": "soft budget", "actions": ["kill", "extend"],
                    "evidence": ["run/R-soft/status.json"],
                }), encoding="utf-8")
                with patch.object(supervisor_budget, "_write_pinned", side_effect=supervisor_budget.BudgetError(supervisor_budget.ACTION_ERROR, supervisor_budget._WAKE_LOGICAL, "simulated wake write failure", "conflict")):
                    with self.assertRaises(supervisor_budget.BudgetError):
                        cli.enforce_convergence_gate(
                            root, target=TARGET, now=t0, replace_wake=("D-soft", "W-soft"), env=sup_env,
                        )
                self.assertEqual(supervisor._wake_receipt(root)["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])
                self.assertIsNotNone(supervisor._pending_wake(root, TARGET, block_id=(blk2["seq"], "BLOCK_VERDICT_CONFLICT")))

                # F-07: if _write_pinned succeeds replacing D-soft/W-soft with pkt, then final _wake_receipt fails/crashes:
                # 1) wrong replace_wake still conflicts; 2) retrying with original replace_wake recovers cleanly via pending intent.
                real_wr = supervisor._wake_receipt
                wr_calls = {"commit": 0}
                def _fail_commit_once(r, tgt=None, bid=None, p=None, *, pending=None):
                    if tgt is not None and pending is None:
                        wr_calls["commit"] += 1
                        if wr_calls["commit"] == 1:
                            raise OSError("simulated crash after wake write before receipt commit")
                    return real_wr(r, tgt, bid, p, pending=pending)
                with patch.object(supervisor, "_wake_receipt", side_effect=_fail_commit_once):
                    with self.assertRaises(OSError):
                        cli.enforce_convergence_gate(
                            root, target=TARGET, now=t0, replace_wake=("D-soft", "W-soft"), env=sup_env,
                        )
                self.assertEqual(supervisor._wake_receipt(root)["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])
                self.assertIn("pending", supervisor._wake_receipt(root))
                with self.assertRaises(supervisor_budget.BudgetError) as wrong_rw:
                    cli.enforce_convergence_gate(
                        root, target=TARGET, now=t0, replace_wake=("D-other", "W-other"), env=sup_env,
                    )
                self.assertEqual(wrong_rw.exception.kind, "conflict")

                replaced = cli.enforce_convergence_gate(
                    root, target=TARGET, now=t0, replace_wake=("D-soft", "W-soft"), env=sup_env,
                )
                self.assertEqual(replaced["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                final_rcpt = supervisor._wake_receipt(root)
                self.assertEqual(final_rcpt["block_id"], [blk2["seq"], "BLOCK_VERDICT_CONFLICT"])
                self.assertNotIn("pending", final_rcpt)
                self.assertIsNone(supervisor._pending_wake(root, TARGET))

            # F-05: mixed legacy reviewers.json + agents.json with valid code reuse declaration and stale prd declaration
            # must still initialize HostReview for code without config_drift.
            with tempfile.TemporaryDirectory() as td_mix, tempfile.TemporaryDirectory() as home_mix:
                mroot = Path(td_mix)
                (mroot / "dispatch" / TARGET).mkdir(parents=True, exist_ok=True)
                (mroot / ".codist").mkdir(parents=True, exist_ok=True)
                (mroot / ".codist" / "agents.json").write_text(json.dumps({
                    "defaults": [{"channel": "fake", "provider": "offline", "model": "fake-1", "effort": "high", "timeout_s": 60, "priority": 1}],
                }), encoding="utf-8")
                rev_cfg = {
                    "schema": review_channel.CONFIG_SCHEMA,
                    "channels": [{"name": "primary", "kind": "fixture", "provider": "offline", "model": "fake-1", "effort": "high", "timeout_s": 60, "priority": 1}],
                }
                rev_raw = (json.dumps(rev_cfg, indent=2) + "\n").encode("utf-8")
                (mroot / "reviewers.json").write_bytes(rev_raw)
                code_decl = {"config_sha256": sha256_hex(rev_raw), "probe_sha256": review_channel.plan_digest(rev_cfg)}
                (mroot / "review-reuse.json").write_text(json.dumps({
                    "schema": "codist/review-reuse@1",
                    "declarations": {"code": code_decl, "prd": {"config_sha256": "0" * 64, "probe_sha256": "0" * 64}},
                }), encoding="utf-8")
                with patch.dict(os.environ, {"CODIST_HOME": home_mix}, clear=False):
                    bridge = review_channel.HostReview(
                        mroot, task=TARGET, dispatch_id="D-mix-f05", run_id="R-mix-f05", auto_start=False, runner=_in_process_review_runner,
                    )
                self.assertEqual(bridge._init_config_error, "")
                self.assertIn(("fixture", "offline", "fake-1"), bridge._allowed_groups["code"])

    def test_replace_wake_receipt_recovered_after_partial_write(self):
        """DRW-0047/T04 (F-07): partial replacement write (packet written, receipt commit fails) must recover at a new timestamp."""
        import tempfile
        from datetime import datetime
        from pathlib import Path
        from codist import dispatch as dispatch_api, ledger_store, supervisor_budget, supervisor_lease

        with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as home_dir:
            root = Path(td)
            store = ledger_store.Ledger(root)
            t0 = NOW
            t1 = t0 + timedelta(seconds=5)
            t2 = t0 + timedelta(seconds=10)
            t3 = t0 + timedelta(seconds=15)
            t4 = t0 + timedelta(seconds=20)
            t5 = t0 + timedelta(seconds=25)
            drw_id, tid = TARGET.split("/")
            sup_actor = {"role": "supervisor", "id": "codist.supervisor"}
            val_actor = {"role": "validator", "id": "codist.validator"}
            fixture_append(store, "drawing.validated", val_actor, {"kind": "drawing", "id": drw_id, "rev": 1},
                         {"drawing_id": drw_id, "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
                          "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64}, "milestone": "M9", "task_ids": [tid]},
                         at=(t0 - timedelta(minutes=10)).isoformat())
            store.append("drawing.activated", sup_actor, {"kind": "drawing", "id": drw_id},
                         {"drawing": {"id": drw_id, "rev": 1}}, at=(t0 - timedelta(minutes=9)).isoformat())
            store.append("task.activated", sup_actor, {"kind": "task", "id": TARGET},
                         {"drawing_id": drw_id, "task_id": tid}, at=(t0 - timedelta(minutes=8)).isoformat())
            spec = dispatch_api.DispatchSpec(
                "D-first", "worker", TARGET, dispatch_api.Runner("fake", "offline", "m1", "high", run_id="r1"),
                60, "p.txt", "d" * 64, worker_type="code", artifact_kind="code", stage="build",
                drawing_id=drw_id, drawing_revision=1,
            )
            store.append("dispatch.requested", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         dispatch_api.requested_payload(spec) | {"task_id": tid},
                         at=(t0 - timedelta(minutes=7)).isoformat())
            store.append("dispatch.started", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         {"dispatch_id": "D-first", "prompt_sha256": "d" * 64},
                         at=(t0 - timedelta(minutes=7)).isoformat())
            store.append("dispatch.ended", sup_actor, {"kind": "dispatch", "id": "D-first"},
                         {"dispatch_id": "D-first", "outcome": "error", "exit_code": 1, "error_class": "E_TEST",
                          "excerpt": {"reason": "fail"}, "tier": 1, "blocked_code": None},
                         at=(t0 - timedelta(minutes=6)).isoformat())
            blk1 = store.append("task.blocked", sup_actor, {"kind": "task", "id": TARGET},
                                {"drawing_id": drw_id, "task_id": tid, "code": "BLOCK_VERDICT_CONFLICT",
                                 "suggested_action": "escalate", "default_if_ignored": "stay blocked",
                                 "reason": "first verdict conflict"},
                                at=t0.isoformat())

            with patch.dict(os.environ, {"CODIST_HOME": home_dir}, clear=False):
                guard = supervisor.SupervisorLeaseGuard(root, codist_home=home_dir, now_fn=lambda: t0)
                lease = guard.bind("sup-f07", supervisor_pid=os.getpid(), now=t0)
                sup_env = {
                    supervisor_lease.ENV_ROLE: "supervisor",
                    supervisor_lease.ENV_SESSION: lease.session_id,
                    supervisor_lease.ENV_EPOCH: str(lease.epoch),
                    supervisor_lease.ENV_KEY: lease.lease_key,
                    supervisor_lease.ENV_ACTOR: f"supervisor:{lease.session_id}",
                }
                cli = supervisor.SupervisorDryRunCli(now_fn=lambda: t0)
                first = cli.enforce_convergence_gate(root, target=TARGET, now=t0, env=sup_env)
                self.assertEqual(first["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                self.assertEqual(supervisor._wake_receipt(root)["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])

                # Transition blk1 -> blk2 and place an active soft_budget wake to be replaced.
                store.append("task.unblocked", sup_actor, {"kind": "task", "id": TARGET},
                             {"drawing_id": drw_id, "task_id": tid, "to": "current",
                              "reason": "operator cleared", "capability_ref": "operator@2026-11-29:unblock"},
                             at=t0.isoformat())
                blk2 = store.append("task.blocked", sup_actor, {"kind": "task", "id": TARGET},
                                    {"drawing_id": drw_id, "task_id": tid, "code": "BLOCK_VERDICT_CONFLICT",
                                     "suggested_action": "escalate", "default_if_ignored": "stay blocked",
                                     "reason": "second verdict conflict"},
                                    at=t0.isoformat())
                wake_path = root / supervisor_wake.WAKE_PATH
                wake_path.write_text(json.dumps({
                    "schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": "soft_budget",
                    "at": t0.isoformat(), "target": TARGET, "dispatch_id": "D-soft", "run_id": "R-soft",
                    "wake_id": "W-soft", "worker_type": "code", "reason": "soft budget", "actions": ["kill", "extend"],
                    "evidence": ["run/R-soft/status.json"],
                }), encoding="utf-8")

                # First write (wake_packet.json) succeeds, second write (final wake-delivered.json) fails.
                real_wr = supervisor._wake_receipt
                def _fail_commit(r, tgt=None, bid=None, p=None, *, pending=None):
                    if tgt is not None and pending is None:
                        raise OSError("simulated crash during second write (receipt commit)")
                    return real_wr(r, tgt, bid, p, pending=pending)
                with patch.object(supervisor, "_wake_receipt", side_effect=_fail_commit):
                    with self.assertRaises(OSError):
                        cli.enforce_convergence_gate(
                            root, target=TARGET, now=t0, replace_wake=("D-soft", "W-soft"), env=sup_env,
                        )

                disk_pkt = json.loads(wake_path.read_bytes())
                disk_sha = sha256_hex(supervisor._wake_bytes(disk_pkt))
                self.assertEqual(datetime.fromisoformat(disk_pkt["at"]), t0)
                self.assertIsNone(supervisor._pending_wake(root, TARGET))
                mid_rcpt = supervisor._wake_receipt(root)
                self.assertEqual(mid_rcpt["block_id"], [blk1["seq"], "BLOCK_VERDICT_CONFLICT"])
                self.assertEqual(mid_rcpt["pending"], {
                    "block_id": [blk2["seq"], "BLOCK_VERDICT_CONFLICT"],
                    "packet_sha256": disk_sha,
                    "replace_wake": ["D-soft", "W-soft"],
                    "target": TARGET,
                })

                # Wrong replacement identity at t1 must still conflict and leave disk + pending intact.
                with self.assertRaises(supervisor_budget.BudgetError) as wrong_rw:
                    cli.enforce_convergence_gate(
                        root, target=TARGET, now=t1, replace_wake=("D-other", "W-other"), env=sup_env,
                    )
                self.assertEqual(wrong_rw.exception.kind, "conflict")
                self.assertEqual(sha256_hex(supervisor._wake_bytes(json.loads(wake_path.read_bytes()))), disk_sha)

                # Retry at new timestamp t1 (rebuilt packet has at=t1 != t0) with matching replace_wake must recover.
                retry_err = None
                replaced = None
                try:
                    replaced = cli.enforce_convergence_gate(
                        root, target=TARGET, now=t1, replace_wake=("D-soft", "W-soft"), env=sup_env,
                    )
                except supervisor_budget.BudgetError as exc:
                    retry_err = exc
                self.assertIsNone(retry_err, f"partial-write retry must recover receipt instead of conflict: {retry_err}")
                self.assertEqual(replaced["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                self.assertEqual(json.loads(wake_path.read_bytes()), disk_pkt)
                final_rcpt = supervisor._wake_receipt(root)
                self.assertEqual(final_rcpt, {
                    "block_id": [blk2["seq"], "BLOCK_VERDICT_CONFLICT"],
                    "packet_sha256": disk_sha,
                    "target": TARGET,
                })
                self.assertIsNone(supervisor._pending_wake(root, TARGET))

                # Subsequent tick at t2 recognizes delivered receipt without rewriting or conflicting.
                follow = cli.enforce_convergence_gate(root, target=TARGET, now=t2, env=sup_env)
                self.assertEqual(follow["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                self.assertEqual(json.loads(wake_path.read_bytes()), disk_pkt)
                self.assertEqual(supervisor._wake_receipt(root), final_rcpt)

                # Repeated receipt failure at t3 must keep disk packet unchanged so t4 (replace_wake=None) still recovers;
                # already-committed owned packet at t5 with a new timestamp also stays idempotent.
                store.append("task.unblocked", sup_actor, {"kind": "task", "id": TARGET},
                             {"drawing_id": drw_id, "task_id": tid, "to": "current",
                              "reason": "operator cleared 2", "capability_ref": "operator@2026-11-29:unblock-2"},
                             at=t2.isoformat())
                blk3 = store.append("task.blocked", sup_actor, {"kind": "task", "id": TARGET},
                                    {"drawing_id": drw_id, "task_id": tid, "code": "BLOCK_VERDICT_CONFLICT",
                                     "suggested_action": "escalate", "default_if_ignored": "stay blocked",
                                     "reason": "third verdict conflict"},
                                    at=t2.isoformat())
                wake_path.write_text(json.dumps({
                    "schema": "codist/supervisor-wake@1", "stage": "dispatch", "trigger": "soft_budget",
                    "at": t2.isoformat(), "target": TARGET, "dispatch_id": "D-soft-2", "run_id": "R-soft-2",
                    "wake_id": "W-soft-2", "worker_type": "code", "reason": "soft budget 2", "actions": ["kill", "extend"],
                    "evidence": ["run/R-soft-2/status.json"],
                }), encoding="utf-8")
                with patch.object(supervisor, "_wake_receipt", side_effect=_fail_commit):
                    with self.assertRaises(OSError):
                        cli.enforce_convergence_gate(
                            root, target=TARGET, now=t2, replace_wake=("D-soft-2", "W-soft-2"), env=sup_env,
                        )
                disk_pkt3 = json.loads(wake_path.read_bytes())
                disk_sha3 = sha256_hex(supervisor._wake_bytes(disk_pkt3))
                self.assertEqual(datetime.fromisoformat(disk_pkt3["at"]), t2)
                with patch.object(supervisor, "_wake_receipt", side_effect=_fail_commit):
                    with self.assertRaises(OSError):
                        cli.enforce_convergence_gate(
                            root, target=TARGET, now=t3, replace_wake=("D-soft-2", "W-soft-2"), env=sup_env,
                        )
                self.assertEqual(json.loads(wake_path.read_bytes()), disk_pkt3)
                recovered_none = cli.enforce_convergence_gate(root, target=TARGET, now=t4, env=sup_env)
                self.assertEqual(recovered_none["wake_path"], supervisor_wake.WAKE_PATH.as_posix())
                self.assertEqual(json.loads(wake_path.read_bytes()), disk_pkt3)
                rcpt3 = supervisor._wake_receipt(root)
                self.assertEqual(rcpt3, {
                    "block_id": [blk3["seq"], "BLOCK_VERDICT_CONFLICT"],
                    "packet_sha256": disk_sha3,
                    "target": TARGET,
                })
                rebuilt_t5 = dict(disk_pkt3, at=t5.astimezone(datetime.fromisoformat(disk_pkt3["at"]).tzinfo).isoformat())
                out_owned = supervisor._publish_wake(
                    root, TARGET, (blk3["seq"], "BLOCK_VERDICT_CONFLICT"), rebuilt_t5, replace_wake=("D-soft-2", "W-soft-2"),
                )
                self.assertEqual(out_owned, supervisor_wake.WAKE_PATH.as_posix())
                self.assertEqual(json.loads(wake_path.read_bytes()), disk_pkt3)
                self.assertEqual(supervisor._wake_receipt(root), rcpt3)
