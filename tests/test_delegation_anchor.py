"""Offline verification for R1 delegation anchors, worker prompt guard, rules v2, and wake push integrity."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch

from codist import (
    doctor,
    dsh_bridge,
    ledger_view,
    next as next_tool,
    rules,
    supervisor,
    supervisor_loop,
    supervisor_queue,
    supervisor_wake,
    worker,
)
from codist.canonical import canonical_bytes, sha256_hex
from tests import test_supervisor_wake as wake_mod
from tests import test_worker_entry as worker_mod
from tests.support import ROOT

EXPECTED_ANCHOR = {
    "delegated_to": "codist.supervisor",
    "next_agent_action": "end_turn_and_wait_for_wake_without_host_goal",
}


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _FakeHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False


class DelegationAnchorTests(unittest.TestCase):
    def test_ac1_supervisor_queue_list_includes_anchor_and_preserves_schema(self) -> None:
        self.assertTrue(hasattr(supervisor_queue, "delegate_anchor"), "missing supervisor_queue.delegate_anchor")
        self.assertEqual(supervisor_queue.delegate_anchor(), EXPECTED_ANCHOR)
        self.assertIsNot(supervisor_queue.delegate_anchor(), supervisor_queue.delegate_anchor())

        expected_queue_doc = {
            "schema": "codist/supervisor-queue@1",
            "epoch": 0,
            "updated_at": None,
            "pending": [],
        }
        raw_doc = supervisor_queue.QueueState().document()
        self.assertEqual(canonical_bytes(raw_doc), canonical_bytes(expected_queue_doc))
        self.assertNotIn("delegated_to", raw_doc)
        self.assertNotIn("next_agent_action", raw_doc)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            out, err = io.StringIO(), io.StringIO()
            with patch.dict(os.environ, {"CODIST_HOME": str(root / "home")}), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = supervisor.main(["queue", "list", "--root", str(root), "--json"])
            self.assertEqual(code, 0, err.getvalue())
            lines = [line for line in out.getvalue().splitlines() if line.strip()]
            self.assertEqual(len(lines), 1, f"expected single JSON object, got: {out.getvalue()!r}")
            data = json.loads(lines[0])
            expected_payload = {**expected_queue_doc, **EXPECTED_ANCHOR, "active": None, "ok": True}
            self.assertEqual(canonical_bytes(data), canonical_bytes(expected_payload))

    def test_ac2_dispatch_session_new_and_dispatch_worker_include_anchor(self) -> None:
        session_mod = _load_module("dispatch_session_test", ROOT / "scripts" / "dispatch_session.py")
        calls: list[tuple[str, dict]] = []

        class FakeOpener:
            def open(self, req, timeout=60):
                body = json.loads(req.data.decode("utf-8"))
                method = body["method"]
                calls.append((method, body["payload"]["args"]))
                if method == "session/create":
                    return _FakeHTTPResponse({"result": {"ok": True, "value": {"sessionId": "S-offline-1"}}})
                return _FakeHTTPResponse({"result": {"ok": True, "value": {}}})

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            prompt = tmp_dir / "prompt.md"
            prompt.write_text("offline probe prompt\n", encoding="utf-8")
            dsh_home = tmp_dir / "dsh-home"
            dsh_home.mkdir()
            (dsh_home / ".credentials.yaml").write_text("placeholder\n", encoding="utf-8")
            out = io.StringIO()
            with (patch.dict(os.environ, {"DSH_WEB_URL": "http://127.0.0.1:1", "DSH_HOME": str(dsh_home)}),
                  patch.object(session_mod.bridge, "_read_secret", return_value=b"0" * 32),
                  patch.object(session_mod.bridge, "sign_cookie", return_value="dsh-auth-test=v1.a.b"),
                  patch.object(session_mod, "build_opener", return_value=FakeOpener()),
                  contextlib.redirect_stdout(out)):
                code = session_mod.main([
                    "new", "--title", "offline-test", "--prompt-file", str(prompt), "--workspace", "WS-1",
                ])
            self.assertEqual(code, 0)
            self.assertEqual([m for m, _ in calls], ["session/create", "session/selectModel", "session/prompt"])
            payload = json.loads(out.getvalue())
            self.assertEqual(payload, {
                "sessionId": "S-offline-1",
                "workspaceId": "WS-1",
                "provider": session_mod.DEFAULT_PROVIDER,
                "model": session_mod.DEFAULT_MODEL,
                "effort": session_mod.DEFAULT_EFFORT,
                **EXPECTED_ANCHOR,
            })

            dispatch_worker_mod = _load_module("dispatch_worker_test", ROOT / "dispatch" / "M9" / "dispatch_worker.py")
            out_path = tmp_dir / "worker-out.md"
            worker_stdout = io.StringIO()
            with (patch.object(dispatch_worker_mod, "probe", return_value=(True, "OK")),
                  patch.object(dispatch_worker_mod, "run", return_value=0),
                  patch("sys.argv", ["dispatch_worker.py", "--prompt-file", str(prompt), "--out", str(out_path)]),
                  contextlib.redirect_stdout(worker_stdout)):
                wcode = dispatch_worker_mod.main()
            self.assertEqual(wcode, 0)
            channel_record = json.loads(Path(str(out_path) + ".channel.json").read_text(encoding="utf-8"))
            dispatch_lines = [line for line in worker_stdout.getvalue().splitlines() if line.startswith("[dispatch] ")]
            self.assertEqual(len(dispatch_lines), 1, worker_stdout.getvalue())
            dispatch_tokens = dispatch_lines[0].split()
            for key, value in EXPECTED_ANCHOR.items():
                self.assertEqual(channel_record.get(key), value)
                self.assertIn(f"{key}={value}", dispatch_tokens)
            self.assertEqual(channel_record["schema"], "codist/worker-dispatch@1")

    def test_ac3_doctor_rules_v2_and_stale_check(self) -> None:
        self.assertEqual(doctor.RULES_VERSION, 2)
        body = doctor.rules_body()
        self.assertIn("宿主 Goal", body)
        self.assertIn("结束 Turn", body)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old_block = (
                f"{doctor.RULES_BEGIN}\n"
                f"{doctor.RULES_VERSION_KEY}: 1\n"
                f"{doctor.RULES_DIGEST_KEY}: {doctor.rules_digest()}\n\n"
                f"{body}\n"
                f"{doctor.RULES_END}\n"
            )
            (root / "AGENTS.md").write_text("# 项目\n\n" + old_block, encoding="utf-8", newline="\n")
            status = doctor.check_rules(root)
            self.assertEqual(status.state, "STALE")
            self.assertEqual(status.version, 1)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = rules.main(["check", "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertTrue(err.getvalue().startswith("STALE:"), err.getvalue())

            doctor.inject_rules(root, confirmed=True)
            out2, err2 = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out2), contextlib.redirect_stderr(err2):
                code2 = rules.main(["check", "--root", str(root)])
            self.assertEqual(code2, 0, err2.getvalue())

    def test_ac4_worker_prompt_first_line_bans_host_goal_and_keeps_rest(self) -> None:
        fixture = worker_mod.WorkerEntry("test_code_context_excludes_unrelated_tasks")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.code_fixture()
        prepared = worker.prepare(fixture.root, lambda: worker_mod.NOW, dispatch_id=None, run_id="r-host-goal")

        facts = next_tool.collect_facts(fixture.root, events=next_tool._events(fixture.root))
        route = {key: value for key, value in next_tool.recommendation(facts).items()
                 if key in (*worker._AXES, "task_kind")}
        l1 = ledger_view.build_tier(fixture.root, 1, now=worker_mod.NOW)
        l2 = ledger_view.build_tier(fixture.root, 2, now=worker_mod.NOW)
        evidence = worker._context(fixture.root, route, facts, json.loads(l1))
        sections = [("Route", canonical_bytes(route)), ("L1", l1), ("L2", l2), ("Authority", canonical_bytes(evidence))]
        expected_rest = (
            "Follow the tool-provided route. Do not alter the ledger, registries, or registered confirmations. "
            "Do not change the current task or declare acceptance. If blocked, propose(repair | fix-only | continue).\n"
            + "".join(f"{key}: {value.decode()}\n" for key, value in sections if value is not None)
        )

        first_line, rest = prepared.prompt.split("\n", 1)
        self.assertIn("宿主 Goal", first_line)
        self.assertEqual(first_line, "禁止启用宿主 Goal / 自循环；本会话写完 report.md 就收尾。")
        self.assertEqual(rest, expected_rest)

    def test_ac6_dsh_transport_push_includes_root_at_sha256_and_guard(self) -> None:
        fixture = wake_mod.PushDelivery("test_dsh_push_success_fallback_and_non_dsh_skip")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        now = datetime(2026, 11, 26, 3, 0, 0, tzinfo=timezone.utc)
        packet = {
            "schema": "codist/supervisor-wake@1",
            "stage": "dispatch",
            "trigger": "duty_breaker",
            "at": now.isoformat(),
            "target": "DRW-0001/T01",
            "reason": "offline push check",
            "actions": ["inspect"],
            "evidence": ["run/supervisor/ops.jsonl"],
        }
        # Write pretty-printed JSON so disk bytes differ from canonical_bytes(packet) + b"\n",
        # proving dsh_transport hashes actual on-disk wake_packet.json bytes.
        wake_file = fixture.root / supervisor_wake.WAKE_PATH
        wake_file.parent.mkdir(parents=True, exist_ok=True)
        pretty_bytes = (json.dumps(packet, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        wake_file.write_bytes(pretty_bytes)
        expected_sha = sha256_hex(pretty_bytes)
        self.assertNotEqual(expected_sha, sha256_hex(canonical_bytes(packet) + b"\n"))

        with (patch.object(dsh_bridge, "_read_secret", return_value=b"0" * 32),
              patch.object(dsh_bridge, "sign_cookie", return_value="dsh-auth-test=v1.a.b"),
              patch.object(dsh_bridge, "send_prompt") as send,
              patch.dict(os.environ, {
                  "DSH_WEB_URL": "http://127.0.0.1:1",
                  "DSH_HOME": str(fixture.fixture.home),
                  "DSH_SESSION_ID": "offline-session",
              })):
            push = supervisor_wake.dsh_transport(fixture.root)
            self.assertIsNotNone(push)
            push(packet)
            self.assertEqual(send.call_count, 1)
            message = send.call_args.args[3]
            self.assertIn(str(fixture.root.resolve()), message)
            self.assertIn(packet["at"], message)
            self.assertIn(f"sha256:{expected_sha}", message)
            self.assertIn("校验不过就别动", message)

            # Missing wake_packet.json must fail closed and never send a fabricated digest.
            wake_file.unlink()
            send.reset_mock()
            with self.assertRaises(supervisor_loop.SupervisorLoopError):
                push(packet)
            self.assertEqual(send.call_count, 0)

            # Replaced wake_packet.json (disk != packet) must fail closed without mixing old metadata and new hash.
            replaced = dict(packet, trigger="other_trigger", reason="replaced")
            wake_file.write_bytes(canonical_bytes(replaced) + b"\n")
            with self.assertRaises(supervisor_loop.SupervisorLoopError):
                push(packet)
            self.assertEqual(send.call_count, 0)

            # JSON type mismatch (bool False vs int 0) must also fail closed, not pass Python dict equality.
            bool_packet = dict(packet, stream_tail_truncated=False)
            int_packet = dict(packet, stream_tail_truncated=0)
            wake_file.write_bytes(canonical_bytes(int_packet) + b"\n")
            with self.assertRaises(supervisor_loop.SupervisorLoopError):
                push(bool_packet)
            self.assertEqual(send.call_count, 0)

            # WakeService binds root when dsh_transport() is called without explicit root.
            wake_file.unlink()
            send.reset_mock()
            wake = fixture.service(push=supervisor_wake.dsh_transport())
            wake.pause("duty_breaker", now, "DRW-0001/T01", "offline wake service check")
            wake.delivery.result(timeout=5)
            self.assertEqual(send.call_count, 1)
            msg2 = send.call_args.args[3]
            disk_sha = sha256_hex((fixture.root / supervisor_wake.WAKE_PATH).read_bytes())
            self.assertIn(str(fixture.root.resolve()), msg2)
            self.assertIn(now.isoformat(), msg2)
            self.assertIn(f"sha256:{disk_sha}", msg2)
            self.assertIn("校验不过就别动", msg2)

            # One-arg Mock push double must stay compatible (auto-created Mock._bind_root must not trigger 2-arg call).
            wake_file.unlink()
            seen: list[dict] = []
            mock_push = Mock(side_effect=lambda pkt: seen.append(pkt))
            wake.push = mock_push
            wake.pause("mock_one_arg", now, "DRW-0001/T01", "verify 1-arg mock compatibility")
            wake.delivery.result(timeout=5)
            self.assertEqual(len(seen), 1)
            self.assertEqual(seen[0]["trigger"], "mock_one_arg")
            events = [row["event"] for row in supervisor_loop.read_ops_logs(fixture.root)]
            self.assertEqual(events[-1], "supervisor.wake.pushed")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
