"""DRW-0057/T02: exercise the closure, unittest, wake and doctor entrypoints."""

from __future__ import annotations

import builtins
import io
import json
import os
import ssl
import subprocess
import sys
import tempfile
import unittest
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch

from codist import agents_config, channel_adapter, channel_probe, closure, closure_model, doctor, ledger_store, next_model
from codist import next as next_cli
from codist import supervisor_close_packet, supervisor_loop, supervisor_queue, supervisor_wake, test_isolation
from codist.canonical import canonical_bytes, content_hash, sha256_hex
from tests import test_milestone_close as closure_fixture
from tests import test_next_stage as next_fixture
from tests import test_supervisor_queue as queue_fixture
from tests.registration_support import fixture_append


class RuntimeDefects(unittest.TestCase):
    def test_digest_reproducible(self):
        root = closure_fixture.build_root(self.enterContext(tempfile.TemporaryDirectory()))
        drawing = closure_fixture.read_drawing(root)
        gate = drawing["tasks"][0]["steps"][0]["run"]
        gate["cmd"] = "{python} -c print(__import__('os').environ['CODIST_FIXTURE_NOISE'])"
        closure_fixture.write_drawing(root, drawing)

        def check():
            code, stdout, stderr = closure_fixture.run(root, "check", "--milestone", "M1", "--json")
            self.assertEqual(code, 0, stdout + stderr)
            return stdout

        with patch.dict(os.environ, CODIST_FIXTURE_NOISE="relative-random-a/output-one"):
            first = check()
            run = closure._collect(root, "M1", today=date(2026, 12, 1))
        with patch.dict(os.environ, CODIST_FIXTURE_NOISE="relative-random-b/output-two"):
            self.assertEqual(check(), first)
            other = closure._collect(root, "M1", today=date(2026, 12, 1))
        self.assertNotIn("output_sha256", first)
        self.assertNotIn("relative-random", first)
        for receipt in (run, other):
            self.assertTrue(any(entry.get("raw_output_sha256") for entry in receipt["entries"]))
        self.assertNotEqual([entry.get("raw_output_sha256") for entry in run["entries"]],
                            [entry.get("raw_output_sha256") for entry in other["entries"]])
        self.assertNotEqual(run["legacy_digest"], other["legacy_digest"])

        legacy = [{"kind": entry.get("kind") or "", "drawing": entry.get("drawing") or "",
                   "task": entry.get("task") or "", "id": entry.get("id") or "", "cmd": entry.get("cmd"),
                   "expect_exit": entry.get("expect_exit"), "actual_exit": entry.get("actual_exit"),
                   "self_skipped": bool(entry.get("self_skipped")), "output_sha256": entry.get("output_sha256")}
                  for entry in run["entries"]]
        legacy.sort(key=lambda entry: json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        frozen = sha256_hex(canonical_bytes(legacy))
        ledger_store.Ledger(root).append("milestone.closed", closure.ACTOR, {"kind": "milestone", "id": "M1"},
                                        {"milestone_id": "M1", "evidence_digest": frozen})
        before = closure_fixture.events(root)
        old_projection = closure_fixture.projection(root)
        with patch.dict(os.environ, CODIST_FIXTURE_NOISE="relative-random-a/output-one"):
            replay = json.loads(check())
            self.assertTrue(replay["event_digest_matches"])
            self.assertEqual(replay["event"]["evidence_digest"], frozen)
            code, stdout, stderr = closure_fixture.run(root, "confirm", "--milestone", "M1", "--json")
            self.assertEqual(code, 0, stdout + stderr)
        self.assertEqual(closure_fixture.events(root), before)
        self.assertEqual(closure_fixture.projection(root), old_projection)

        gate["cmd"] = "{python} -c print(123)"
        closure_fixture.write_drawing(root, drawing)
        self.assertNotEqual(json.loads(check())["digest"], json.loads(first)["digest"])
        code, stdout, stderr = closure_fixture.run(root, "confirm", "--milestone", "M1", "--json")
        self.assertEqual(code, 0, stdout + stderr)
        self.assertNotIn("raw_output_sha256", stdout)
        projection = closure_fixture.projection(root)
        self.assertEqual(projection["schema"], "codist/closure@2")
        self.assertEqual(projection["digest_basis"], "decision@2")
        self.assertTrue(any(entry.get("raw_output_sha256") for entry in projection["evidence"]))
        self.assertEqual(closure_fixture.events(root)[:-1], before)

    def test_test_isolation_gate(self):
        scratch = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = scratch / "fixture"
        for folder in ("ledger", "drawings"):
            (fixture / folder).mkdir(parents=True)
            (fixture / folder / "fixture.txt").write_text("offline", encoding="utf-8")
        project = test_isolation.PROJECT
        module = scratch / "test_isolation_probe.py"
        fixture_read = "import pathlib,sys; assert pathlib.Path(sys.argv[1]).read_text() == 'offline'"
        child_read = f"open({str(project / 'ledger' / 'current.jsonl')!r}, 'rb').close()"
        swallowed = f"try: {child_read}\nexcept PermissionError: pass"
        false_success = f"{swallowed}\n__import__('os')._exit(0)"
        module.write_text(f'''\
import subprocess, sys, unittest
from pathlib import Path
from codist import test_isolation
from codist.ledger_store import Ledger

class Probe(unittest.TestCase):
    def test_direct(self):
        try:
            Path({str(project / 'drawings' / 'REGISTRY.json')!r}).read_bytes()
        except PermissionError:
            pass

    def test_indirect(self):
        Ledger(Path({str(project)!r})).verified_events()

    def test_child(self):
        subprocess.run([sys.executable, '-c', {child_read!r}], check=True)

    def test_child_ignored_exit(self):
        subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', {swallowed!r}],
                       check=False, capture_output=True)

    def _scoped_probe(self):
        return test_isolation.command([sys.executable, '-m', 'unittest',
                                      'test_isolation_probe.Probe.test_direct'], Path.cwd())

    def test_scoped_child_ignored_exit(self):
        subprocess.run(self._scoped_probe(), check=False, capture_output=True)

    def test_child_bare_denial_ignored(self):
        subprocess.run([sys.executable, '-c', 'raise SystemExit(42)'], check=False)

    def test_child_false_success(self):
        done = subprocess.run([sys.executable, '-c', {false_success!r}], capture_output=True)
        self.assertEqual(done.returncode, 0)

    def test_child_declared_denial(self):
        argv = [sys.executable, '-c', {swallowed!r}]
        with test_isolation.expect_denial(argv):
            done = subprocess.run(argv, capture_output=True)
            self.assertEqual(done.returncode, test_isolation.DENIED_EXIT)

    def test_scoped_ack_not_reused(self):
        argv = self._scoped_probe()
        with test_isolation.expect_denial(argv):
            done = subprocess.run(argv, capture_output=True)
            self.assertEqual(done.returncode, test_isolation.DENIED_EXIT)
        subprocess.run(argv, check=False, capture_output=True)

    def test_metadata(self):
        Path({str(project / 'drawings' / 'REGISTRY.json')!r}).stat()

    def test_shell(self):
        subprocess.run('exit 0', shell=True, check=True)

    def test_fixture(self):
        for folder in ('drawings', 'ledger'):
            path = Path({str(fixture)!r}) / folder / 'fixture.txt'
            self.assertEqual(path.read_text(encoding='utf-8'), 'offline')
            subprocess.run([sys.executable, '-c', {fixture_read!r}, str(path)], check=True)
''', encoding="utf-8")
        for executable, options, case in (
            (sys.executable, (), "direct"), ("python", ("-B",), "direct"),
            ("python3.13.exe", ("-O", "-X", "utf8", "-B"), "direct"),
            ("python3.12", ("-Xutf8", "-BO"), "direct"),
            *((sys.executable, (), case) for case in (
                "indirect", "child", "child_ignored_exit", "scoped_child_ignored_exit", "child_bare_denial_ignored",
                "child_false_success", "child_declared_denial", "scoped_ack_not_reused", "metadata", "shell", "fixture",
            )),
        ):
            with self.subTest(case=case, options=options):
                code = 0 if case in {"fixture", "child_declared_denial"} else test_isolation.DENIED_EXIT
                target = f"test_isolation_probe.Probe.test_{case}"
                argv = [executable, *options, "-m", "unittest", target]
                command = test_isolation.command(argv, scratch)
                with test_isolation.expect_denial(command) if code else nullcontext():
                    result = subprocess.run(command, cwd=scratch, capture_output=True, text=True,
                                            encoding="utf-8", timeout=20)
                    self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                    if code:
                        self.assertIn(test_isolation.DENIED, result.stderr)
                    if case in {"child_ignored_exit", "scoped_child_ignored_exit", "child_bare_denial_ignored",
                                "child_false_success", "scoped_ack_not_reused"}:
                        self.assertIn("\nOK\n", result.stderr)
                name = "{python}" if executable == sys.executable else executable
                cmd = " ".join([name, *options, "-m", "unittest", target])
                with test_isolation.expect_denial(command) if code else nullcontext():
                    result = closure._run_command({"cmd": cmd}, scratch, {})
                    self.assertEqual(result["actual_exit"], code)
                    if code:
                        self.assertEqual(result["actual_code"], test_isolation.DENIED)
                if code:
                    for expected in ({"expect_exit": 1}, {"expect_exit": code},
                                     {"expect_exit": code, "expect_code": test_isolation.DENIED}):
                        declared = {"ac_id": "AC-222", "cases": [{"id": "c2", "cmd": cmd, **expected}]}
                        scored = closure_model.case_results(declared, {"cases": {"c2": result}})
                        self.assertTrue(scored["entries"][0]["executed"])
                        self.assertFalse(scored["entries"][0]["ok"])
                        self.assertTrue(scored["findings"][0]["gap"])
                        self.assertIn(test_isolation.DENIED, scored["findings"][0]["detail"])
                if case == "direct" and not options:
                    evidence = {"id": "C-01", "cmd": cmd, "expect_exit": code, "expect_code": test_isolation.DENIED}
                    task = {"drawing": "DRW-0001", "task": "T01", "evidence": [evidence]}
                    command = {"ac_id": "AC-222", "kind": "command", **evidence}
                    findings = closure_model.l1_closure({"tasks": [task], "acs": [command]}, {
                        "tasks": {"DRW-0001/T01/C-01": result}, "acs": {"AC-222": result},
                    })
                    self.assertEqual({row["subject"] for row in findings}, {"DRW-0001/T01/C-01", "AC-222"})
                    self.assertTrue(all(row["gap"] and test_isolation.DENIED in row["detail"] for row in findings))
        self.assertEqual(sorted(p.relative_to(scratch).as_posix() for p in scratch.rglob("*")),
                         ["fixture", "fixture/drawings", "fixture/drawings/fixture.txt", "fixture/ledger",
                          "fixture/ledger/fixture.txt", "test_isolation_probe.py"])

    def test_c07_runs_through_closure(self):
        target = f"{__name__}.{type(self).__name__}.test_test_isolation_gate"
        receipt = closure._run_command({"cmd": f"{{python}} -m unittest {target}"}, test_isolation.PROJECT, {})
        self.assertEqual(receipt["actual_exit"], 0, receipt)
        self.assertFalse(receipt["isolation_violation"])

    def test_close_evidence_uses_staged_unwrapped_while_ordinary_stays_isolated(self):
        scratch = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (scratch / "seam_probe.py").write_text(
            "import subprocess, unittest\n"
            "class Probe(unittest.TestCase):\n"
            "    def test_git_version(self):\n"
            "        self.assertEqual(subprocess.run(['git', '--version'], capture_output=True).returncode, 0)\n",
            encoding="utf-8",
        )
        cmd = "{python} -m unittest seam_probe.Probe.test_git_version"
        ordinary = closure._run_command({"cmd": cmd}, scratch, {})
        self.assertEqual(ordinary["actual_exit"], test_isolation.DENIED_EXIT, ordinary)
        self.assertEqual(ordinary["actual_code"], test_isolation.DENIED)
        self.assertTrue(ordinary["isolation_violation"])
        close_res = closure._run_command({"cmd": cmd}, scratch, {"close_evidence": True})
        self.assertEqual(close_res["actual_exit"], 0, close_res)
        self.assertFalse(close_res["isolation_violation"])

    def test_align_rejects_isolation_receipts(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        task = {"task_id": "T01", "kind": "align", "traces": {"ac_refs": ["AC-222"]},
                "declarations": {"retires": [{"kind": "absent_file", "path": "retired.py"}]}}
        blocks = [{"drawing_id": "DRW-0057", "milestone": "M10A", "tasks": [task]}]
        for kind in ("command", "cases"):
            for expect_code in ({}, {"expect_code": test_isolation.DENIED}):
                with self.subTest(kind=kind, **expect_code):
                    declaration = {"cmd": "{python} -m unittest probe", "expect_exit": test_isolation.DENIED_EXIT,
                                   **expect_code}
                    verify = declaration if kind == "command" else {"cases": [{"id": "c2", **declaration}]}
                    prd = {"acceptance": [{"ac_id": "AC-222", "verify": {"kind": kind, **verify}}]}
                    for violation in (False, True):
                        receipt = {"actual_exit": test_isolation.DENIED_EXIT, "actual_code": test_isolation.DENIED,
                                   "isolation_violation": violation}
                        result = receipt if kind == "command" else {"cases": {"c2": receipt}}
                        gaps = closure.check_align_retires(root, "M10A", prd, blocks, {"AC-222": result})
                        self.assertEqual([(gap["code"], gap["subject"]) for gap in gaps],
                                         [("E_ALIGNMENT_REQUIRED", "DRW-0057/T01/AC-222")] if violation else [])

    def test_unittest_options_preserved(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "warning_probe.py").write_text(
            "import unittest, warnings\nwarnings.warn('probe warning')\n"
            "class Probe(unittest.TestCase):\n    def test_pass(self): pass\n", encoding="utf-8")
        target = "-m unittest warning_probe"
        for options, expected in (("", 0), ("-W error", 1), ("-Werror", 1)):
            with self.subTest(options=options):
                receipt = closure._run_command({"cmd": f"{{python}} {options} {target}"}, root, {})
                self.assertEqual(receipt["actual_exit"], expected)
                self.assertFalse(receipt["isolation_violation"])
        argv = [sys.executable, "-X", "presite=warning_probe", *target.split()]
        rejected = subprocess.run(test_isolation.command(argv, root), cwd=root, capture_output=True, timeout=20)
        self.assertEqual(rejected.returncode, test_isolation.DENIED_EXIT)
        self.assertIn(b"E_TEST_ISOLATION: unsupported Python options", rejected.stderr)
        self.assertIn(b"presite=warning_probe", rejected.stderr)

    def _assert_active_close_packet(self, drawing):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        fixture = next_fixture.StageBoundaryTest()
        hashes = fixture._build_projection_root(root, (drawing,))
        events = fixture._projection_events(hashes, [(step, drawing) for step in ("validated", "activated", "accepted")])
        pin = supervisor_queue.drawing_facts(events).active
        at = queue_fixture.NOW
        loop = Mock(config=agents_config.resolve(root).supervisor)
        wake = self.enterContext(supervisor_wake.WakeService(
            root, loop, None, start=Mock(side_effect=AssertionError("no dispatch")), prepare=None,
            collect_facts=next_cli.collect_facts, gate_receipts=None))
        with patch.object(wake, "publish", side_effect=lambda packet, _at, **_options: packet):
            packet = wake.tick(at, events, drawing_active=pin)
            self.assertEqual(packet["target"], {"kind": "drawing", "id": drawing, "revision": 1})
            self.assertEqual(packet["argv"][2:5], ["codist.drawing", "close", f"drawings/{drawing}.md"])
            self.assertIn("drawing.closed", packet["reason"])
            facts = next_cli.collect_facts(root, events=events)
            self.assertEqual(packet["gaps"], next_model.missing_artifacts(facts) + [
                {"kind": "event", "object": drawing, "reason": "drawing.closed is absent"},
                {"kind": "operator_input", "object": drawing, "reason": "supply the close reason and capability reference"},
            ])
            self.assertNotIn("REQ-169", json.dumps(packet))
            self.assertFalse((root / "ledger").exists())
            bad = facts | {"milestone": None}
            with self.assertRaises(supervisor_loop.SupervisorLoopError) as caught:
                supervisor_close_packet.build(events, at, facts=bad, pin=pin)
            self.assertEqual(caught.exception.code, "E_SUPERVISOR_WAKE_INVALID")
            with patch.object(wake, "collect_facts", return_value=bad):
                rejected = wake.tick(at, events, drawing_active=pin)
            self.assertEqual(rejected["trigger"], "E_SUPERVISOR_WAKE_INVALID")
            self.assertNotEqual(rejected["stage"], "close")
            self.assertNotIn("argv", rejected)

    def test_close_packet_not_hardcoded(self):
        for drawing in ("DRW-0007", "DRW-0008"):
            with self.subTest(drawing=drawing):
                self._assert_active_close_packet(drawing)

        queue = queue_fixture.QueueFixture()
        self.addCleanup(queue.doCleanups)
        queue.setUp()
        queue.seed_drawing(queue_fixture.FIRST, reqs=("REQ-001",))
        queue.activate(queue_fixture.FIRST)
        queue.close(queue_fixture.FIRST)
        plan = {"schema": "codist/milestone-plan@1", "prd": queue_fixture.PRD,
                "milestones": [{"id": "M9"}], "requirement_milestone": {"REQ-001": "M9"}}
        (queue.root / "docs").mkdir()
        (queue.root / "docs/plan.milestones.json").write_text(json.dumps(plan), encoding="utf-8")
        fixture_append(queue.store, "milestones.confirmed", queue_fixture.VALIDATOR,
                       {"kind": "milestone", "id": "M9", "rev": 1}, {"prd_id": queue_fixture.PRD["id"],
                        "prd_rev": 1, "milestone_count": 1, "requirement_count": 1,
                        "plan_digest": content_hash(plan)}, at=queue_fixture.AT)
        before = queue.store.verified_events()
        self.assertEqual(queue.tick()["action"], "close")
        exhausted = json.loads((queue.root / supervisor_wake.WAKE_PATH).read_bytes())
        self.assertEqual(exhausted["target"], {"kind": "milestone", "id": "M9"})
        self.assertEqual(exhausted["argv"][2:], ["codist.closure", "confirm", "--milestone", "M9"])
        self.assertIn("milestone.closed", exhausted["reason"])
        self.assertEqual(exhausted["gaps"], [{"kind": "event", "object": "M9",
                                             "reason": "milestone.closed is absent; run the synchronous closure check first"}])
        self.assertNotIn("REQ-169", json.dumps(exhausted))
        self.assertEqual(queue.store.verified_events(), before)

    def test_tls_diagnosed_not_fixed(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        credentials = home / ".credentials.yaml"
        credentials.write_text("fixture: credential-sentinel", encoding="utf-8")
        credential_bytes = credentials.read_bytes()
        bridge = home / "bridge.py"
        bridge.touch()
        group = {"channel": "dsh", "model": "offline-tls", "provider": "fixture", "effort": "high",
                 "timeout_s": 10, "project": str(root)}
        original_resolve = agents_config.resolve(root)
        probe = root / "run/channel-probes.jsonl"
        trust = root / "trust.pem"
        trust.write_text("fixture trust stays untouched", encoding="utf-8")

        def tls_state():
            context = ssl._create_default_https_context()
            return (ssl._create_default_https_context, ssl.create_default_context, ssl._create_unverified_context,
                    context.verify_mode, context.check_hostname, context.verify_flags, ssl.get_default_verify_paths())

        path_is_file, path_open, io_open, builtin_open = Path.is_file, Path.open, io.open, builtins.open

        def track(operation, original):
            def traced(path, *args, **kwargs):
                if isinstance(path, (str, bytes, os.PathLike)) and Path(os.fsdecode(path)).name == credentials.name:
                    credential_access.append((operation, Path(os.fsdecode(path)).resolve()))
                return original(path, *args, **kwargs)
            return traced

        for message, diagnosis in (("Invalid peer certificate: UnknownIssuer", "UnknownIssuer"),
                                   ("TLS alert: certificate expired", "other TLS failure")):
            with self.subTest(diagnosis=diagnosis):
                channel_probe.record_probe(probe, channel="dsh", model=group["model"],
                                           group_id=channel_adapter._identify(group), attempt=1, verdict="failed",
                                           exit_code=1, latency_ms=1, excerpt=message + " token=fixture-secret")
                before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
                credential_access = []
                with patch.object(channel_adapter, "_PROBE_LOG", probe), patch.object(channel_adapter, "_DSH_BRIDGE", bridge), patch.object(agents_config, "resolve", return_value=Mock(
                        review={"code": (group,)}, worker=original_resolve.worker,
                        supervisor=original_resolve.supervisor)), patch.dict(
                        os.environ, DSH_HOME=str(home), DSH_WEB_URL="http://127.0.0.1:1", SSL_CERT_FILE=str(trust)), patch.object(
                        Path, "is_file", track("is_file", path_is_file)), patch.object(
                        Path, "open", track("Path.open", path_open)), patch.object(io, "open", track("io.open", io_open)), patch.object(
                        builtins, "open", track("builtins.open", builtin_open)):
                    env = dict(os.environ)
                    before_tls = tls_state()
                    self.assertEqual(before_tls[3:5], (ssl.CERT_REQUIRED, True))
                    self.assertFalse(channel_adapter.ChannelAdapter()._availability(group)["ok"])
                    self.assertEqual(credential_access, [("is_file", credentials)])
                    credential_access.clear()
                    with redirect_stdout(out := io.StringIO()), redirect_stderr(io.StringIO()):
                        self.assertEqual(doctor.main(["--preflight", "worker", "--root", str(root), "--json"]), 2)
                    self.assertEqual(dict(os.environ), env)
                    self.assertEqual(tls_state(), before_tls)
                    self.assertEqual(credential_access, [("is_file", credentials)])
                result = next(row for row in json.loads(out.getvalue())["checks"] if row["id"] == "review-model")
                self.assertFalse(result["ok"])
                self.assertIn(f"last recorded review probe: {diagnosis}", result["detail"])
                self.assertIn("read-only reviewer on a trusted host", result["detail"])
                self.assertNotIn("fixture-secret", out.getvalue())
                self.assertNotIn("credential-sentinel", out.getvalue())
                self.assertEqual({p: p.read_bytes() for p in root.rglob("*") if p.is_file()}, before)
                self.assertEqual(credentials.read_bytes(), credential_bytes)
