"""Offline native-stream fixtures and review transport regressions."""

from __future__ import annotations

import copy
import json
import subprocess
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import register_drw0065 as reg
import run_agy_review_evidence as carbon
from drw0065_test_scratch import Scratch

SESSION = "01a00000-0000-7000-8000-0000000000ff"
TEST_BUDGET = reg.PRD_BASELINE_BUDGET_S


def request_hash(stdin):
    return carbon.input_messages(stdin)[-1].split(b"\n", 1)[0].removeprefix(carbon.REQUEST_LINE).decode("ascii")


def answer_bytes(stdin, answer):
    return carbon.json_bytes({**answer, "request_hash": request_hash(stdin)})


def step(step_type, index, state="DONE", *, session=SESSION, **extra):
    return {"event": "step_update", "step_update": {
        "conversation_id": session, "step_index": index, "step_type": step_type, "state": state, **extra,
    }}


def stream_events(root, stdin, answer, *, parts, session=SESSION):
    init = {"model": carbon.MODEL, "cwd": str(root), "permission_mode": "always-proceed"}
    rows = [{"event": "init", "conversation_id": session, "init": init}]
    messages = carbon.input_messages(stdin)
    merged = json.loads(answer)
    material_count = len(messages) - len(parts)
    for turn, content in enumerate(messages, start=1):
        index = 4 * (turn - 1)
        rows.append(step("user_input", index, session=session))
        rows.append(step("checkpoint", index + 1, session=session))
        rows.append(step("agent_response", index + 2, "ACTIVE", session=session, text_delta="{"))
        rows.append(step("agent_response", index + 2, "ACTIVE", session=session, text_delta="..."))
        rows.append(step("agent_response", index + 2, session=session, text_delta="}"))
        rows.append(step("finish", index + 3, session=session))
        value = {"request_hash": carbon._hash_line(content)}
        if turn > material_count:
            part_index = turn - material_count
            value.update(part_index=part_index, materials_read=list(merged["materials_read"]))
            for group, keys in parts[part_index - 1].items():
                value[group] = {key: merged[group][key] for key in keys}
            if part_index == len(parts):
                value.update({key: merged[key] for key in carbon.FINAL_FIELDS | {"request_hash"}})
        rows.append({"event": "result", "result": {
            "conversation_id": session, "status": "SUCCESS", "num_turns": turn,
            "response": '{broken twice}{broken twice}', "structured_output": value,
            "json_schema": carbon.answer_schema(parts),
        }})
    return rows


def encode_events(events):
    return b"".join(carbon.json_bytes(event) for event in events)


def fixture(root, stdin, answer, *, parts, budget=TEST_BUDGET, session=SESSION):
    stream = encode_events(stream_events(root, stdin, answer, parts=parts, session=session))
    log_path = reg.outside_repo_temp(root, code="E_FIXTURE") / "carbon-fixture" / "cli.log"
    argv = carbon.command(str(log_path.with_name("agy.exe")), log_path, budget, parts)
    snap = {key: "a" * 64 for key in carbon.SNAPSHOTS}
    execution = {"argv": argv, "cwd": str(root), "budget_s": budget, "exit_code": 0, "elapsed_ms": 10,
                 "before": snap, "after": snap, "error": None, "process_exited": True,
                 **carbon.input_facts(stdin, carbon.input_messages(stdin))}
    log = (f'Print mode: starting (promptLength=0, model="{carbon.MODEL}", conversationID="")\n'
           "Print mode: enabling terminal sandbox for this session\n"
           "Print mode: applying agent mode plan\n"
           + f"Print mode: conversation={session}, sending message\n" * execution["message_count"]).encode("utf-8")
    terminal = carbon.capture(stream)
    return {"input.ndjson": stdin, "answer.json": answer, "stream.jsonl": stream, "cli.log": log,
            "stderr.log": b"", "execution.json": carbon.json_bytes(execution), "terminal.jsonl": b"".join(terminal),
            carbon.REVIEW_PARTS_FILE: b"".join(terminal[-len(parts):])}


class CarbonTests(unittest.TestCase):
    def test_shared_schema_declares_review_part_index(self):
        schema = carbon.answer_schema(self.parts)
        self.assertEqual(len(schema["oneOf"]), 6)
        self.assertEqual(schema["oneOf"][1]["properties"]["part_index"], {"const": 1})
        self.assertEqual(schema["oneOf"][1]["properties"]["requirements"]["propertyNames"]["enum"],
                         list(self.parts[0]["requirements"]))

    def setUp(self):
        scratch = Scratch()
        self.addCleanup(scratch.cleanup)
        self.root = scratch.path
        self.prompt = "逐字绑定\n".encode()
        # Force a four-byte character to straddle the nominal first chunk edge.
        offset = carbon.MAX_MESSAGE_BYTES - len(carbon._chunk_header(1, b""))
        header_len = len(f"BEGIN material a.md bytes={offset + 20} sha256=") + 65
        prefix = b"a" * (offset - header_len - 1)
        self.materials = {"a.md": prefix + "🌱中文\r\nEND material a.md\n".encode(), "b.md": b"good\0"}
        self.supplements = {"sidecar.json": b'{"raw": true}\r\n', "empty": b""}
        self.parts = carbon.part_keys({
            "requirements": [{"req_id": key} for key in ("REQ-3", "REQ-1", "REQ-2")],
            "acceptance": [{"ac_id": key} for key in ("AC-2", "AC-1")],
        })
        self.stdin = self.build_input(self.materials, self.supplements)
        self.answer = answer_bytes(self.stdin, {
            "findings": [], "conclusion": "pass", "brief": "test",
            "rubric": {"questions": {"q1": {"evidence": ["REQ-1"]}}},
            "requirements": {key: {"evidence": ["a.md:1"]} for key in ("REQ-1", "REQ-2", "REQ-3")},
            "acceptance": {key: {"evidence": ["b.md:1"]} for key in ("AC-1", "AC-2")},
            "materials_read": list(self.materials),
        })
        self.artifacts = fixture(self.root, self.stdin, self.answer, parts=self.parts)

    def build_input(self, materials, supplements):
        return carbon.build_input(self.prompt, materials, supplements, parts=self.parts)

    def events(self, answer=None):
        return stream_events(self.root, self.stdin, self.answer if answer is None else answer, parts=self.parts)

    def replay(self, artifacts=None):
        return carbon.replay(artifacts or self.artifacts, self.prompt, self.materials, root=self.root,
                             budget_s=TEST_BUDGET, parts=self.parts, supplements=self.supplements)

    def with_events(self, events):
        stream = encode_events(events)
        terminal = carbon.capture(stream)
        return {**self.artifacts, "stream.jsonl": stream, "terminal.jsonl": b"".join(terminal),
                carbon.REVIEW_PARTS_FILE: b"".join(terminal[-carbon.PART_COUNT:])}

    def test_multiple_results_text_delta_finish_and_structured_answer(self):
        proof = self.replay()
        self.assertEqual(proof["session"], SESSION)
        self.assertEqual(proof["binding"]["coverage_mode"], "stream-json-stdin")
        self.assertEqual(proof["binding"]["tool_calls"], 0)
        self.assertIn(b"{broken twice}{broken twice}", self.artifacts["terminal.jsonl"])
        self.assertEqual(len(self.artifacts["terminal.jsonl"].splitlines()), 7)
        self.assertEqual(proof["binding"]["terminal_sha256"], reg.sha(self.artifacts["terminal.jsonl"]))
        with self.assertRaisesRegex(ValueError, "differs from the original stream"):
            self.replay({**self.artifacts, "answer.json": self.answer.replace(b'"test"', b'"changed"')})
        with self.assertRaisesRegex(ValueError, "original stream"):
            self.replay({**self.artifacts, "terminal.jsonl": b""})

    def test_identity_and_turn_fences(self):
        normal = self.events()
        for key, value in (("model", "gemini-4-neon-high"), ("cwd", str(self.root.parent)),
                           ("permission_mode", "default"), ("expanded_commands", [])):
            events = copy.deepcopy(normal)
            events[0]["init"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.replay(self.with_events(events))
        first = next(i for i, event in enumerate(normal) if event["event"] == "result")
        for events in ([normal[0], *normal], [*normal, normal[-1]], normal[:-1],
                       [*normal[:first], normal[first + 1], *normal[first:]],
                       [*normal[:first + 1], normal[first], *normal[first + 1:]]):
            with self.assertRaises(ValueError):
                self.replay(self.with_events(events))
        for key, value in (("status", "ERROR"), ("conversation_id", "wrong"), ("structured_output", {})):
            events = copy.deepcopy(normal)
            events[first]["result"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.replay(self.with_events(events))
        events = copy.deepcopy(normal)
        events[2]["step_update"]["conversation_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "conversation"):
            self.replay(self.with_events(events))

    def test_request_hash_prompt_length_and_argv(self):
        for original, wrong in ((b"promptLength=0", b"promptLength=1"), (b"mode plan", b"mode normal"),
                                (b"enabling terminal sandbox", b"disabling terminal sandbox")):
            cli = self.artifacts["cli.log"].replace(original, wrong)
            with self.assertRaisesRegex(ValueError, "CLI log"):
                self.replay({**self.artifacts, "cli.log": cli})
        record = json.loads(self.artifacts["execution.json"])
        original = record["argv"]
        self.assertNotIn("--effort", original)
        schema = json.loads(original[original.index("--json-schema") + 1])
        self.assertEqual(len(schema["oneOf"]), 6)
        self.assertEqual(schema["oneOf"][0]["required"], ["request_hash"])
        self.assertEqual(schema["oneOf"][-1]["properties"]["part_index"], {"const": 5})
        for replacement in ([*original[:-1], "--print=changed"], [*original, "--effort", "high"]):
            record["argv"] = replacement
            with self.assertRaisesRegex(ValueError, "approved argv"):
                self.replay({**self.artifacts, "execution.json": carbon.json_bytes(record)})
        for mutate in (lambda answer: answer.pop("requirements"),
                       lambda answer: answer.update(request_hash="0" * 64)):
            events = self.events()
            mutate(events[-1]["result"]["structured_output"])
            with self.assertRaisesRegex(ValueError, "structured_output"):
                self.replay(self.with_events(events))

    def test_any_tool_step_is_rejected(self):
        normal = self.events()
        for tool in ("run_command", "read_file"):
            for state in ("ACTIVE", "DONE"):
                events = [*normal[:2], step("tool", 1, state, tool_name=tool), *normal[2:]]
                with self.subTest(tool=tool, state=state), self.assertRaisesRegex(ValueError, "zero tool calls"):
                    self.replay(self.with_events(events))
        events = [*normal[:2], step("agent_response", 1, tool_info={}), *normal[2:]]
        with self.assertRaisesRegex(ValueError, "zero tool calls"):
            self.replay(self.with_events(events))
        later = self.events()
        later[-2]["step_update"]["tool_info"] = {}
        with self.assertRaisesRegex(ValueError, "zero tool calls"):
            self.replay(self.with_events(later))

    def test_native_zero_duration_continuation_stays_in_the_same_message(self):
        events = self.events()
        for event in events[6:]:
            if event["event"] == "step_update":
                event["step_update"]["step_index"] += 2
        continuation = step("user_input", 3, duration_seconds=0)
        events[6:6] = [continuation, step("agent_response", 4, text_delta="{}")]
        self.assertEqual(self.replay(self.with_events(events))["binding"]["review_part_count"], 5)
        additional_send = f"Print mode: conversation={SESSION}, sending message\n".encode()
        with self.assertRaisesRegex(ValueError, "each stdin message"):
            self.replay({**self.with_events(events), "cli.log": self.artifacts["cli.log"] + additional_send})
        continuation["step_update"]["text_delta"] = "unsent user content"
        with self.assertRaisesRegex(ValueError, "unexpected Carbon stream step"):
            self.replay(self.with_events(events))

    def test_content_free_diagnostics_can_precede_a_successful_result(self):
        for kind, duration in (("error_message", 0), ("system_message", 0.0005)):
            events = self.events()
            for event in events[2:]:
                if event["event"] == "step_update":
                    event["step_update"]["step_index"] += 1
            events[2:2] = [step(kind, 1, duration_seconds=duration)]
            self.assertEqual(self.replay(self.with_events(events))["binding"]["review_part_count"], 5)
            events[2]["step_update"]["duration_seconds"] = -1
            with self.assertRaisesRegex(ValueError, "error diagnostic"):
                self.replay(self.with_events(events))

    def test_finish_error_diagnostic_can_precede_a_successful_retry(self):
        events = self.events()
        for event in events[2:]:
            if event["event"] == "step_update":
                event["step_update"]["step_index"] += 2
        events[2:2] = [step("finish", 1, "ERROR", duration_seconds=0.1),
                       step("agent_response", 2, text_delta="{}")]
        self.assertEqual(self.replay(self.with_events(events))["binding"]["review_part_count"], 5)

    def test_resumed_cli_segment_must_reuse_the_same_conversation(self):
        record = json.loads(self.artifacts["execution.json"])
        log_path = Path(record["argv"][record["argv"].index("--log-file") + 1])
        resume_path = log_path.with_name("resume") / "cli.log"
        record["resume"] = {
            "argv": carbon.command(str(log_path.with_name("agy.exe")), resume_path, TEST_BUDGET, self.parts) + ["--conversation", SESSION],
            "elapsed_ms": 5,
            "message_count": 2,
            "part_indices": [4, 5],
        }
        events = self.events()
        last_index = max(event["step_update"]["step_index"] for event in events if event["event"] == "step_update")
        for offset, part_index in enumerate((4, 5), start=1):
            base = last_index + 1 + (offset - 1) * 3
            events.extend([
                step("user_input", base),
                step("agent_response", base + 1, text_delta="{}"),
                step("finish", base + 2),
                copy.deepcopy(next(event for event in self.events() if event["event"] == "result"
                                   and event["result"]["structured_output"].get("part_index") == part_index)),
            ])
        stream = encode_events(events)
        terminal = carbon.capture(stream)
        selected = carbon.select_part_rows(terminal, carbon.input_messages(self.stdin), (4, 5))
        second = (f'Print mode: starting (promptLength=0, model="{carbon.MODEL}", conversationID="{SESSION}")\n'
                  "Print mode: enabling terminal sandbox for this session\n"
                  "Print mode: applying agent mode plan\n"
                  + f"Print mode: conversation={SESSION}, sending message\n" * 2).encode("utf-8")
        artifacts = {**self.artifacts, "stream.jsonl": stream, "terminal.jsonl": b"".join(terminal),
                     carbon.REVIEW_PARTS_FILE: b"".join(selected),
                     "cli.log": self.artifacts["cli.log"] + second,
                     "execution.json": carbon.json_bytes(record)}
        self.assertEqual(self.replay(artifacts)["binding"]["review_part_count"], 5)
        record["resume"]["argv"][-1] = "01a00000-0000-7000-8000-000000000001"
        with self.assertRaisesRegex(ValueError, "same approved conversation"):
            self.replay({**artifacts, "execution.json": carbon.json_bytes(record)})

    def test_part_fields_indices_keys_and_material_consistency_are_enforced(self):
        changes = (
            (0, lambda out: out.update(part_index=True), "wrong part_index"),
            (0, lambda out: out.update(part_index=2), "wrong part_index"),
            (0, lambda out: out.update(findings=[]), "turn fields"),
            (0, lambda out: out["requirements"].clear(), "assigned keys"),
            (1, lambda out: out["requirements"].update({"REQ-1": {}}), "duplicates requirements"),
            (2, lambda out: out["requirements"].update({"REQ-900": {}}), "assigned keys"),
            (3, lambda out: out["acceptance"].update({"AC-2": {}}), "assigned keys"),
            (3, lambda out: out.update(materials_read=["a.md", "sidecar.json"]), "materials_read differs"),
            (3, lambda out: out["materials_read"].reverse(), "materials_read differs"),
            (4, lambda out: out.pop("rubric"), "turn fields"),
        )
        for index, mutate, error in changes:
            events = self.events()
            results = [event for event in events if event["event"] == "result"][-carbon.PART_COUNT:]
            mutate(results[index]["result"]["structured_output"])
            with self.subTest(part=index + 1, error=error), self.assertRaisesRegex(ValueError, error):
                self.replay(self.with_events(events))

        events = self.events()
        del events[-14:-7]  # Drop a complete intermediate turn.
        with self.assertRaisesRegex(ValueError, "request_hash"):
            self.replay(self.with_events(events))
        duplicate = self.artifacts["stream.jsonl"].replace(b'"part_index": 1', b'"part_index": 1, "part_index": 1', 1)
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            self.replay({**self.artifacts, "stream.jsonl": duplicate})

    def test_part_request_chain_and_merged_answer_binding(self):
        proof = self.replay()["binding"]
        messages = carbon.input_messages(self.stdin)
        self.assertEqual(proof["review_part_count"], 5)
        self.assertEqual(proof["merged_answer_sha256"], reg.sha(self.answer))
        self.assertEqual(proof["request_hash"], request_hash(self.stdin))
        self.assertEqual(set(json.loads(self.answer)), reg.REVIEW_ANSWER_FIELDS)
        raw_parts = self.artifacts[carbon.REVIEW_PARTS_FILE]
        self.assertTrue(self.artifacts["terminal.jsonl"].endswith(raw_parts))
        for position, (row, raw) in enumerate(zip(proof["review_parts"], raw_parts.splitlines(), strict=True),
                                               start=len(messages) - 5):
            message = messages[position]
            instruction = message.split(b"\n\n", 1)[1]
            digest = reg.sha(carbon.json_bytes({
                "prior_message_sha256": [reg.sha(prefix) for prefix in messages[:position]],
                "instruction_sha256": reg.sha(instruction),
            }))
            value = json.loads(raw)["result"]["structured_output"]
            self.assertEqual(row, {"part_index": value["part_index"], "keys": self.parts[value["part_index"] - 1],
                                   "message_sha256": reg.sha(message), "request_hash": digest,
                                   "structured_output_sha256": reg.sha(carbon.json_bytes(value))})
            self.assertEqual(value["request_hash"], digest)
        altered = list(messages)
        altered[-4] = altered[-4].replace(b"request_hash: ", b"request_hash: " + b"a", 1)
        with self.assertRaisesRegex(ValueError, "request_hash chain"):
            self.replay({**self.artifacts, "input.ndjson": b"".join(map(carbon._message, altered))})
        with self.assertRaisesRegex(ValueError, "review part originals"):
            self.replay({**self.artifacts, carbon.REVIEW_PARTS_FILE: raw_parts + b"\n"})

    def test_utf8_limit_framing_and_input_binding(self):
        proof = self.replay()["binding"]
        messages = carbon.input_messages(self.stdin)
        self.assertTrue(all(len(message.decode("utf8").encode("utf8")) <= 160_000 for message in messages))
        self.assertEqual(messages[1].split(b"\n\n", 1)[1][:4], "🌱".encode())
        self.assertEqual(proof["message_sha256"], [reg.sha(message) for message in messages])
        self.assertEqual(proof["input_sha256"], reg.sha(self.stdin))
        self.assertEqual(proof["message_count"], 7)
        self.assertEqual(proof["material_coverage"], reg.manifest_for(self.materials))
        self.assertEqual(proof["supplemental_coverage"], reg.manifest_for(self.supplements))
        with self.assertRaisesRegex(ValueError, "160,000"):
            carbon.build_input(b"a" * 160_000, self.materials, parts=self.parts)
        for key, value in (("input_sha256", "0" * 64), ("input_bytes", 1), ("message_count", 1),
                           ("message_sha256", list(reversed(proof["message_sha256"])))):
            execution = json.loads(self.artifacts["execution.json"])
            execution[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "stdin"):
                self.replay({**self.artifacts, "execution.json": carbon.json_bytes(execution)})

    def test_input_coverage_rejects_self_consistent_replacements_and_unread_paths(self):
        for materials, supplements in (
            (dict(reversed(list(self.materials.items()))), self.supplements),
            ({**self.materials, "b.md": b"new"}, self.supplements),
            ({"a.md": self.materials["a.md"]}, self.supplements),
            (self.materials, {**self.supplements, "empty": b"new"}),
        ):
            wrong = self.build_input(materials, supplements)
            artifacts = fixture(self.root, wrong, answer_bytes(wrong, json.loads(self.answer)), parts=self.parts)
            with self.assertRaisesRegex(ValueError, "coverage differs"):
                self.replay(artifacts)
        wrong = carbon.json_bytes({**json.loads(self.answer), "materials_read": ["a.md"]})
        with self.assertRaisesRegex(reg.RegistrationError, "answer materials differ"):
            self.replay({**self.with_events(self.events(wrong)), "answer.json": wrong})
        with self.assertRaisesRegex(ValueError, "noncanonical"):
            self.replay({**self.artifacts, "input.ndjson": self.stdin.replace(b'{"event":', b'{ "event":', 1)})

    def test_snapshot_covers_repo_excluded_ledger_and_temp_workspace(self):
        workspace = self.root / "fixture-workspace"
        workspace.mkdir()
        for relative, key in (("dispatch/DRW-0065/model-write.md", "excluded"), ("ledger/model-write", "excluded"),
                              ("unexpected.txt", "repo"), ("fixture-workspace/new", "workspace")):
            node = self.root / relative
            node.parent.mkdir(parents=True, exist_ok=True)
            before = carbon.snapshot(self.root, workspace)
            node.write_bytes(b"changed")
            after = carbon.snapshot(self.root, workspace)
            self.assertNotEqual(after[key], before[key])
            node.unlink()

    def test_review_budget_zero_writes_and_failed_originals(self):
        budget = TEST_BUDGET
        case = self.root / str(budget)
        real = case / "repo"
        real.mkdir(parents=True)
        scratch = case / "os-temp"
        scratch.mkdir()
        attempt = real / "attempt"
        attempt.mkdir()
        paths = fixture(real, self.stdin, self.answer, parts=self.parts, budget=budget)

        def fake(argv, *, root, stdin, stream, stderr, deadline_ns, budget_s, execution):
            self.assertEqual(list(attempt.iterdir()), [])
            self.assertEqual((budget_s, deadline_ns), (budget, budget * 1_000_000_000))
            self.assertFalse(stream.is_relative_to(real))
            self.assertEqual(stdin.read_bytes(), self.stdin)
            self.assertIn("--input-format", argv)
            stream.write_bytes(paths["stream.jsonl"])
            stderr.write_bytes(b"original stderr")
            Path(argv[argv.index("--log-file") + 1]).write_bytes(paths["cli.log"])
            execution.update(exit_code=0, process_exited=True)
            (root / "model-write").write_bytes(b"changed")

        temp_dir = Mock()
        temp_dir.__enter__ = Mock(return_value=scratch)
        temp_dir.__exit__ = Mock(return_value=False)
        temp_dir.cleanup.side_effect = lambda: self.assertTrue((attempt / "execution.json").is_file())

        with (patch.object(carbon, "run_process", side_effect=fake),
              patch.object(carbon.time, "monotonic_ns", return_value=0),
              patch.object(carbon.shutil, "which", return_value=str(case / "agy.exe")),
              patch.object(carbon.tempfile, "TemporaryDirectory", return_value=temp_dir),
              patch.object(reg, "outside_repo_temp", return_value=case)):
            with self.assertRaisesRegex(ValueError, "wrote to a protected"):
                carbon.run_model(self.stdin, attempt, root=real, budget_s=budget, deadline_ns=carbon.review_deadline(budget),
                                 code="E_TEST", parts=self.parts)
        for name in ("input.ndjson", "stream.jsonl", "terminal.jsonl", carbon.REVIEW_PARTS_FILE, "cli.log"):
            self.assertEqual((attempt / name).read_bytes(), paths[name])
        self.assertFalse((attempt / "answer.json").exists())
        self.assertEqual((attempt / "stderr.log").read_bytes(), b"original stderr")
        record = json.loads((attempt / "execution.json").read_bytes())
        self.assertEqual(record["exit_code"], 0)
        self.assertNotEqual(record["before"], record["after"])

    def test_unconfirmed_exit_keeps_scratch_and_defers_attempt_writes(self):
        root = self.root / "repo"
        root.mkdir()
        attempt = root / "attempt"
        attempt.mkdir()

        def fake(argv, *, root, stdin, stream, stderr, deadline_ns, budget_s, execution):
            stream.write_bytes(b"partial stream")
            stderr.write_bytes(b"partial stderr")
            execution["process_exited"] = False
            raise ValueError("executor did not exit")

        scratch = self.root / "codist-carbon-review-fixture"
        scratch.mkdir()
        temp_dir = Mock()
        temp_dir.__enter__ = Mock(return_value=scratch)
        temp_dir.__exit__ = Mock(return_value=False)
        with (patch.object(carbon, "run_process", side_effect=fake),
              patch.object(carbon.shutil, "which", return_value=str(self.root / "agy.exe")),
              patch.object(carbon.tempfile, "TemporaryDirectory", return_value=temp_dir),
              patch.object(reg, "outside_repo_temp", return_value=self.root),
              self.assertRaisesRegex(ValueError, "did not exit")):
            carbon.run_model(self.stdin, attempt, root=root, budget_s=TEST_BUDGET,
                             deadline_ns=carbon.review_deadline(TEST_BUDGET), code="E_TEST", parts=self.parts)
        self.assertEqual(list(attempt.iterdir()), [])
        temp_dir.cleanup.assert_not_called()
        self.assertEqual((scratch / "workspace/input.ndjson").read_bytes(), self.stdin)
        self.assertEqual((scratch / "stream.jsonl").read_bytes(), b"partial stream")
        execution = json.loads((scratch / "execution.json").read_bytes())
        self.assertFalse(execution["process_exited"])
        self.assertIsNone(execution["after"])

    def test_run_model_persists_exact_parts_on_complete_and_partial_streams(self):
        for complete, budget in ((True, TEST_BUDGET), (False, reg.REVIEW_BUDGET_S)):
            with self.subTest(complete=complete):
                case = self.root / ("complete" if complete else "partial")
                root, scratch = case / "repo", case / "os-temp"
                attempt = root / "attempt"
                attempt.mkdir(parents=True)
                scratch.mkdir()
                events = stream_events(root, self.stdin, self.answer, parts=self.parts)
                if not complete:
                    events = events[:-7]  # The fifth part never returned.
                stream_bytes = encode_events(events)

                def fake(argv, *, root, stdin, stream, stderr, deadline_ns, budget_s, execution):
                    self.assertEqual((budget_s, deadline_ns), (budget, budget * 1_000_000_000))
                    stream.write_bytes(stream_bytes)
                    execution.update(exit_code=0 if complete else 124, process_exited=True)
                    if not complete:
                        raise ValueError(f"review exceeded {budget}s budget")

                temp_dir = Mock()
                temp_dir.__enter__ = Mock(return_value=scratch)
                temp_dir.__exit__ = Mock(return_value=False)
                with (patch.object(carbon, "run_process", side_effect=fake),
                      patch.object(carbon.time, "monotonic_ns", return_value=0),
                      patch.object(carbon.shutil, "which", return_value=str(case / "agy.exe")),
                      patch.object(carbon.tempfile, "TemporaryDirectory", return_value=temp_dir),
                      patch.object(reg, "outside_repo_temp", return_value=case)):
                    def run():
                        return carbon.run_model(self.stdin, attempt, root=root, budget_s=budget,
                                                deadline_ns=carbon.review_deadline(budget), code="E_TEST", parts=self.parts)

                    if complete:
                        self.assertEqual(run()["answer.json"], self.answer)
                    else:
                        with self.assertRaisesRegex(ValueError, f"{budget}s budget"):
                            run()
                results = carbon.capture(stream_bytes)
                self.assertEqual((attempt / "terminal.jsonl").read_bytes(), b"".join(results))
                self.assertEqual((attempt / carbon.REVIEW_PARTS_FILE).read_bytes(), b"".join(results[2:]))
                self.assertEqual(len(results[2:]), 5 if complete else 4)
                self.assertEqual((attempt / "answer.json").exists(), complete)
                self.assertFalse((attempt / "report.json").exists())

    def test_host_replay_cannot_complete_after_the_remaining_budget(self):
        with (patch.object(carbon.time, "monotonic_ns", side_effect=[0, 1]),
              self.assertRaisesRegex(ValueError, f"{TEST_BUDGET}s budget")):
            carbon.replay(self.artifacts, self.prompt, self.materials, root=self.root, budget_s=TEST_BUDGET,
                          supplements=self.supplements, parts=self.parts, deadline_ns=1)

    def test_current_full_prd_and_first_pin_packs_fit_stdin_and_argv(self):
        import run_drw0065_review as first_pin
        import run_prd_rev54_baseline_legalization as baseline

        root = reg.ROOT
        prd = json.loads((root / "prd/PRD-0001.rev54.json").read_bytes())["machine"]
        parts = carbon.part_keys(prd)
        self.assertEqual(carbon.part_keys({name: prd[name][::-1] for name in carbon.DEFINITION_FIELDS}), parts)
        self.assertEqual([tuple(map(len, part.values())) for part in parts], [(72, 0), (71, 0), (71, 0), (0, 120), (0, 120)])
        for field, keys in reg.review_keys(prd).items():
            assigned = [key for part in parts for key in part[field]]
            self.assertEqual(sorted(assigned), keys)
            self.assertEqual(assigned, sorted(assigned, key=lambda key: int(key.split("-")[1])))
        prd_materials = baseline.approved_bytes(root)
        self.assertEqual(len(prd_materials), 58)
        # The two unpublished baseline outputs are represented only in this fixture.
        pin_materials = {
            path: (root / path).read_bytes()
            if path not in {reg.LEGALIZATION_REPORT_PATH, reg.LEGALIZATION_BINDING_PATH} else b"offline fixture"
            for path in reg.MATERIAL_PATHS
        }
        dry = {"materials": reg.manifest_for(pin_materials), "sha256": "a" * 64}
        dry_supplements = {path: f"{path} 原字节\r\n".encode() for path in first_pin.SUPPLEMENTAL}
        final_pin = first_pin.supplement_prompt(first_pin.build_prompt(dry, prd).decode(), dry, dry_supplements)
        for prompt, materials, sidecar in (
            (baseline.build_prompt(prd_materials, prd), prd_materials,
             carbon.line_views(prd_materials, baseline.override.PRD_PATH, prd)),
            (final_pin, pin_materials, first_pin.review_supplements(pin_materials, prd, dry_supplements)),
        ):
            with self.subTest(material_count=len(materials)):
                originals = list(materials.items())
                stdin = carbon.build_input(prompt, materials, sidecar, parts=parts)
                messages = carbon.input_messages(stdin)
                self.assertGreater(len(messages), 16)
                self.assertTrue(all(len(message) <= 160_000 for message in messages))
                self.assertIn(carbon.LINE_VIEW_INSTRUCTIONS.encode("utf-8"), messages[-5])
                for keys, message in zip(parts, messages[-5:], strict=True):
                    self.assertIn(carbon.json_bytes(keys), message)
                self.assertEqual(carbon.check_input(stdin, messages, prompt, materials, sidecar, parts=parts),
                                 (reg.manifest_for(materials), reg.manifest_for(sidecar)))
                self.assertEqual(list(materials.items()), originals)
        for budget in (baseline.BUDGET_S, reg.REVIEW_BUDGET_S):
            argv = carbon.command(str(self.root / "agy.exe"), self.root / "cli.log", budget, parts)
            self.assertIn(f"{budget}s", argv)
            self.assertLess(len(subprocess.list2cmdline(argv).encode("utf-16-le")) // 2, 32767)

    def test_line_views_cover_all_registered_definitions_and_match_byte_line_counts(self):
        prd_path = "prd/PRD-0001.md"
        prd_raw = (reg.ROOT / prd_path).read_bytes()
        machine = json.loads((reg.ROOT / "prd/PRD-0001.rev54.json").read_bytes())["machine"]
        materials = {
            "mixed.md": "甲\r\n乙\n丙\r丁\v戊\u2028己".encode(),
            "empty.md": b"",
            prd_path: prd_raw,
        }
        views = carbon.line_views(materials, prd_path, machine)
        self.assertEqual(views, carbon.line_views(dict(materials), prd_path, copy.deepcopy(machine)))
        self.assertEqual(list(views), ["host/material-line-counts.json", "host/prd-definition-lines.json"])
        counts = json.loads(views[carbon.LINE_COUNTS_PATH])
        expected = [{**row, "line_count": count}
                    for row, count in zip(reg.manifest_for(materials), (4, 0, len(prd_raw.splitlines())), strict=True)]
        self.assertEqual(counts, expected)
        line_index = json.loads(views[carbon.DEFINITION_LINES_PATH])
        self.assertEqual(line_index["path"], prd_path)
        self.assertEqual(line_index["sha256"], reg.sha(prd_raw))
        lines = prd_raw.splitlines()
        for group, id_field, text_field, count in (
            ("requirements", "req_id", "statement", 214), ("acceptance", "ac_id", "criterion", 240),
        ):
            spans = line_index[group]
            self.assertEqual(len(spans), count)
            self.assertEqual(set(spans), {row[id_field] for row in machine[group]})
            previous_end = 0
            for row in machine[group]:
                key = row[id_field]
                with self.subTest(key=key):
                    first, last = spans[key]["start_line"], spans[key]["end_line"]
                    self.assertTrue(previous_end < first < last <= len(lines))
                    for pos, field in ((first, id_field), (last, text_field)):
                        self.assertEqual(json.loads(b"{" + lines[pos - 1].strip().removesuffix(b",") + b"}"),
                                         {field: row[field]})
                    previous_end = last
        with self.assertRaisesRegex(ValueError, "differs from the registered snapshot"):
            carbon.line_views({**materials, prd_path: prd_raw.replace(b'"REQ-01"', b'"REQ-00"', 1)},
                              prd_path, machine)

    def test_dry_run_and_upstream_facts_document_current_contract(self):
        import build_drw0065_dry_run_prompt as dry_prompt
        import build_drw0065_upstream_evidence as upstream

        raw = (reg.ROOT / reg.CANDIDATE_PATH).read_bytes()
        block, findings = reg.drawing.parse_document_bytes(raw)
        self.assertEqual(findings, [])
        manifest = reg.manifest_for({reg.CANDIDATE_PATH: raw})
        prompt = dry_prompt.build_prompt(block, manifest).decode()
        paths = (reg.REVIEW_HOST, reg.CARBON_HOST, reg.LEGALIZATION_BINDING_PATH)
        facts = upstream.first_pin_review_facts({path: {"path": path} for path in paths})
        self.assertEqual(facts["budget_seconds"], 5400)
        self.assertEqual(facts["prd_baseline_budget_seconds"], reg.PRD_BASELINE_BUDGET_S)
        self.assertEqual(facts["author_logs"], list(reg.AUTHOR_LOGS))
        self.assertEqual(len(facts["author_logs"]), 15)
        for token in ("gemini-4-neon-high", "3600 秒", "8192", "5400 秒", "15 份原始作者日志", "5 个评审部分",
                      "唯一 init", "唯一 SUCCESS result", "全程零工具", "160,000", "structured_output",
                      "input.ndjson", "terminal.jsonl", carbon.REVIEW_PARTS_FILE, carbon.LINE_COUNTS_PATH,
                      carbon.DEFINITION_LINES_PATH):
            self.assertIn(token, prompt)
        for name in carbon.ATTEMPT_FILES:
            self.assertIn(name, facts["raw_evidence"])
        self.assertIn("sealed originals", facts["prompt"])
        self.assertIn("160,000", facts["prompt"])
        for token in ("zero tool calls", "request_hash", "structured_output", "supplemental_coverage",
                      carbon.LINE_COUNTS_PATH, carbon.DEFINITION_LINES_PATH):
            self.assertIn(token, facts["raw_evidence"])
        for token in ("900 秒", "唯一 init/result", "工具白名单", "LF-only", "prompt.md", "read-receipts.log"):
            self.assertNotIn(token, prompt + facts["prompt"] + facts["raw_evidence"])
        excerpts = upstream.review_source_contracts()
        for row in excerpts:
            lines = (reg.ROOT / row["path"]).read_bytes().splitlines()
            self.assertEqual(row["text"], b"\n".join(lines[row["first_line"] - 1:row["last_line"]]).decode())
        self.assertTrue(any(row["text"].startswith("def replay(") and '"supplemental_coverage"' in row["text"]
                            for row in excerpts))
        self.assertTrue(any(row["text"].startswith("def replay_attempt(") and "review_supplements(" in row["text"]
                            for row in excerpts))
        candidate = raw.decode().split("\n```codist-drawing", 1)[0]
        for token in ("十五份作者日志", "十五份有序原始作者日志", "3600 秒", "5400 秒", "5 个评审部分",
                      carbon.REVIEW_PARTS_FILE, carbon.LINE_COUNTS_PATH, carbon.DEFINITION_LINES_PATH, "supplemental_coverage"):
            self.assertIn(token, candidate)
        for token in ("十二份", "十三份", "十四份", "900 秒", "1800 秒", "TEMP 提示词密封"):
            self.assertNotIn(token, candidate)

    def test_suspended_windows_tree_is_attached_before_resume_and_killed_on_timeout(self):
        scratch = self.root
        stdin = scratch / "input.ndjson"
        stdin.write_bytes(self.stdin)
        for budget in (3600, 5400):
            job, process = Mock(), Mock(returncode=None)
            process.wait.side_effect = [subprocess.TimeoutExpired(["agy"], budget), 124]
            with (self.subTest(budget=budget), patch.object(carbon, "_ReviewJob", return_value=job),
                  patch.object(carbon.subprocess, "Popen", return_value=process) as spawn,
                  patch.object(carbon.time, "monotonic_ns", return_value=0),
                  self.assertRaisesRegex(ValueError, f"{budget}s budget")):
                carbon.run_process(["agy"], root=scratch, stdin=stdin, stream=scratch / f"out-{budget}",
                                   stderr=scratch / f"err-{budget}", deadline_ns=budget * 1_000_000_000,
                                   budget_s=budget, execution={})
            self.assertTrue(spawn.call_args.kwargs["creationflags"] & 0x4)
            self.assertEqual([item[0] for item in job.method_calls], ["attach", "resume", "terminate", "close"])
            self.assertEqual([call.kwargs["timeout"] for call in process.wait.call_args_list], [budget, carbon.KILL_WAIT_S])

    def test_expired_job_does_not_create_process_and_cleanup_failure_is_bounded(self):
        stdin = self.root / "input.ndjson"
        stdin.write_bytes(self.stdin)
        spec = dict(root=self.root, stdin=stdin, stream=self.root / "out", stderr=self.root / "err",
                    deadline_ns=0, budget_s=1800, execution={})
        with (patch.object(carbon, "_ReviewJob") as constructor,
              self.assertRaisesRegex(ValueError, "1800s budget")):
            carbon.run_process(["agy"], **spec)
        constructor.assert_not_called()
        job, process = Mock(), Mock(returncode=None)
        job.terminate.side_effect = OSError("fixture terminate failure")
        job.close.side_effect = OSError("fixture close failure")
        process.wait.side_effect = subprocess.TimeoutExpired(["agy"], 1800)
        spec["deadline_ns"] = 1800_000_000_000
        with (patch.object(carbon, "_ReviewJob", return_value=job),
              patch.object(carbon.subprocess, "Popen", return_value=process),
              patch.object(carbon.time, "monotonic_ns", return_value=0),
              self.assertRaisesRegex(ValueError, "TerminateJobObject failed.*CloseHandle failed.*within 5s")):
            carbon.run_process(["agy"], **spec)
        self.assertEqual(process.wait.call_args.kwargs["timeout"], 5)

    def test_review_config_uses_carbon_and_preserves_workers(self):
        config = json.loads((reg.ROOT / ".codist/agents.json").read_bytes())
        for name in ("code", "prd"):
            group, = config["review"][name]
            self.assertEqual([group[k] for k in ("channel", "provider", "model", "effort")],
                             ["agy", "google", carbon.MODEL, "high"])
            self.assertTrue(group["read_only"])
        self.assertEqual([g["model"] for g in config["worker"]["code"]], ["gpt-6.2-sol", "gemini-4-neon-high"])


if __name__ == "__main__":
    unittest.main()
