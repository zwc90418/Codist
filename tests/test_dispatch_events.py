"""REQ-09 / AC-14：dispatch 三事件生命周期、字段、幂等、失败四档与耗时派生。

所有用例只用临时根（复制入口夹具或直接新建），不写仓库账本、不取墙钟：
``now`` 是注入的假时钟，runner 是离线假实现；只有 CLI e2e 在临时复制根上跑
真实子进程。
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import dispatch, flow_model, worker_runtime
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "dispatch-once"
ACTOR = {"role": "supervisor", "id": "tests.dispatch"}
LIFECYCLE = [dispatch.REQUESTED, dispatch.STARTED, dispatch.ENDED]


class Clock:
    """按给定序列返回 UTC ISO-8601；序列耗尽后重复最后一个值。"""

    def __init__(self, *values: str) -> None:
        self.values = list(values)
        self.index = 0

    def __call__(self) -> str:
        value = self.values[min(self.index, len(self.values) - 1)]
        self.index += 1
        return value


class RootCase(unittest.TestCase):
    def new_root(self, prompt: str = "prompt body\n") -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        (root / "prompt.md").write_text(prompt, encoding="utf-8")
        return root


def spec_for(root: Path, **overrides) -> dispatch.DispatchSpec:
    data = {
        "schema": dispatch.SCHEMA,
        "dispatch_id": "D-TEST-0001",
        "kind": "worker",
        "target": "T03",
        "runner": {"channel": "local", "vendor": "offline", "model": "fake-worker"},
        "timeout_s": 30,
        "prompt": {"path": "prompt.md"},
        "command": ["{python}", "-c", "print('ok')"],
    }
    data.update(overrides)
    return dispatch.parse_spec(data, root)


def success_runner(calls: list | None = None):
    def run(spec: dispatch.DispatchSpec, root: Path) -> dispatch.RawResult:
        if calls is not None:
            calls.append(spec.dispatch_id)
        return dispatch.RawResult(0, "worker returned\n")
    return run


def events_of(root: Path) -> list[dict]:
    return Ledger(root).events()


def keys_with_duration(value, path: str = "") -> list[str]:
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if "duration" in str(key).lower():
                found.append(f"{path}/{key}")
            found.extend(keys_with_duration(item, f"{path}/{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(keys_with_duration(item, f"{path}/{index}"))
    return found


class DispatchAuthorityTest(unittest.TestCase):
    def test_declared_authorities_are_real_symbols(self) -> None:
        from codist import flow

        for module, names in (
            (dispatch, ("request", "end", "once")),
            (flow, ("dispatch", "note_post", "note_poll")),
        ):
            for name in names:
                with self.subTest(module=module.__name__, name=name):
                    self.assertTrue(callable(getattr(module, name, None)))


class DispatchPairTest(RootCase):
    def test_code_target_with_whitespace_or_case_variants_requires_stage(self):
        for target in (" DRW-0022/T03", "drw-0022/T03", "DrW-0022/T03"):
            with self.subTest(target=target):
                root = self.new_root()
                store = Ledger(root)
                spec = spec_for(root, target=target)
                calls = []
                with self.assertRaisesRegex(dispatch.DispatchError, "E_DISPATCH_NO_STAGE"):
                    dispatch.once(root, spec=spec, ledger=store, runner=success_runner(calls),
                                  now=Clock("2026-11-20T00:00:00Z"))
                self.assertEqual(calls, [])
                self.assertEqual(store.verified_events(), [])

    def test_drawing_target_variants_without_axes_do_not_dispatch(self):
        for target, code in (
            ("C" + ":DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("C" + ":\\DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("file:DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("./DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            (r".\DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("././DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            (".offline", "E_FIELD_OUT_OF_RANGE"),
            ("//DRW-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022//T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/T03/", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/./T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/../T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/.", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/..", "E_FIELD_OUT_OF_RANGE"),
            ("nested/drw-0022/T03", "E_FIELD_OUT_OF_RANGE"),
            ("..", "E_FIELD_OUT_OF_RANGE"),
            (r"DRW-0022\T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022 /T03", "E_FIELD_OUT_OF_RANGE"),
            ("DRW-0022/T03/extra", "E_DISPATCH_NO_STAGE"),
        ):
            with self.subTest(target=target):
                root = self.new_root()
                store = Ledger(root)
                spec = spec_for(root, target=target)
                calls = []
                with self.assertRaisesRegex(dispatch.DispatchError, code):
                    dispatch.once(root, spec=spec, ledger=store, runner=success_runner(calls),
                                  now=Clock("2026-11-20T00:00:00Z"))
                self.assertEqual(calls, [])
                self.assertEqual(store.verified_events(), [])

    def test_legacy_targets_dispatch_without_stage(self):
        for target in ("T01", "offline"):
            with self.subTest(target=target):
                root = self.new_root()
                spec = spec_for(root, target=target)
                calls = []
                result = dispatch.once(root, spec=spec, runner=success_runner(calls),
                                       now=Clock("2026-11-20T00:00:00Z"))
                self.assertEqual(result.status, "recorded")
                self.assertEqual(calls, [spec.dispatch_id])
                events = events_of(root)
                self.assertEqual([event["type"] for event in events], LIFECYCLE)
                self.assertEqual(events[0]["payload"]["target"], target)

    def setUp(self) -> None:
        self.root = self.new_root()
        self.spec = spec_for(self.root)
        self.clock = Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:05.000Z", "2026-11-05T00:00:17.500Z")

    def record(self, **kwargs):
        return dispatch.once(
            self.root, spec=self.spec, runner=success_runner(), now=self.clock, **kwargs
        )

    def test_once_records_exactly_one_pair(self) -> None:
        result = self.record()
        self.assertEqual(result.status, "recorded")
        self.assertEqual(result.outcome, "returned")
        self.assertEqual(result.exit_code, 0)
        events = events_of(self.root)
        self.assertEqual([event["type"] for event in events], LIFECYCLE)

    def test_requested_payload_has_required_fields(self) -> None:
        self.record()
        requested = events_of(self.root)[0]
        payload = requested["payload"]
        self.assertEqual(set(payload), {"dispatch_id", "kind", "target", "runner",
                                        "timeout_s", "prompt", "fingerprint"})
        self.assertRegex(payload["fingerprint"], r"^[0-9a-f]{64}$")
        self.assertEqual(payload["dispatch_id"], self.spec.dispatch_id)
        self.assertEqual(payload["kind"], "worker")
        self.assertEqual(payload["target"], "T03")
        self.assertEqual(payload["runner"],
                         {"channel": "local", "vendor": "offline", "model": "fake-worker"})
        self.assertEqual(payload["timeout_s"], 30)
        expected = hashlib.sha256((self.root / "prompt.md").read_bytes()).hexdigest()
        self.assertEqual(payload["prompt"], {"path": "prompt.md", "sha256": expected})

    def test_ended_payload_has_outcome_and_no_duration(self) -> None:
        self.record()
        events = events_of(self.root)
        ended = events[2]["payload"]
        self.assertEqual(ended["outcome"], "returned")
        self.assertEqual(ended["exit_code"], 0)
        self.assertIsNone(ended["error_class"])
        self.assertIsNone(ended["tier"])
        self.assertIsNone(ended["blocked_code"])
        self.assertEqual(set(ended["excerpt"]), {"path", "sha256"})
        self.assertEqual(keys_with_duration(events), [])

    def test_pair_shares_dispatch_id_in_payload_and_object(self) -> None:
        self.record()
        for event in events_of(self.root):
            self.assertEqual(event["payload"]["dispatch_id"], self.spec.dispatch_id)
            self.assertEqual(event["object"], {"kind": "dispatch", "id": self.spec.dispatch_id})

    def test_duration_is_derived_from_event_at(self) -> None:
        result = self.record()
        _, started, ended = events_of(self.root)
        self.assertEqual(worker_runtime.dispatch_duration(started, ended, anchor=dispatch.STARTED), 12.5)
        self.assertEqual(result.duration_s, 12.5)
        replayed = self.record()
        self.assertEqual((replayed.status, replayed.duration_s), ("duplicate", 12.5))
        shifted = copy.deepcopy(ended)
        shifted["at"] = "2026-11-05T00:00:19.500Z"
        self.assertEqual(worker_runtime.dispatch_duration(started, shifted, anchor=dispatch.STARTED), 14.5,
                         "耗时必须从事件的 at 派生，不能取缓存值")

    def test_reversed_pair_is_rejected(self) -> None:
        self.record()
        _, started, ended = events_of(self.root)
        swapped_start = copy.deepcopy(started)
        swapped_start["at"] = ended["at"]
        swapped_ended = copy.deepcopy(ended)
        swapped_ended["at"] = started["at"]
        with self.assertRaises(dispatch.DispatchError) as caught:
            worker_runtime.dispatch_duration(swapped_start, swapped_ended, anchor=dispatch.STARTED)
        self.assertEqual(caught.exception.kind, "invalid_input")
        self.assertIn("倒序", caught.exception.detail)

    def test_backwards_clock_records_no_events(self) -> None:
        store = Ledger(self.root)
        store.path.parent.mkdir()
        store.path.touch()
        clock = Clock("2026-11-05T00:00:10.000Z", "2026-11-05T00:00:09.000Z", "2026-11-05T00:00:11.000Z")
        calls = []
        with self.assertRaisesRegex(dispatch.DispatchError, "started.at 早于 requested.at"):
            dispatch.once(self.root, spec=self.spec, runner=success_runner(calls), now=clock, ledger=store)
        self.assertEqual(events_of(self.root), [])
        self.assertEqual(calls, [])

        clock = Clock("2026-11-05T00:00:10.000Z", "2026-11-05T00:00:12.000Z", "2026-11-05T00:00:11.000Z")
        with self.assertRaisesRegex(dispatch.DispatchError, "ended.at 早于 started.at"):
            dispatch.once(self.root, spec=self.spec, runner=success_runner(calls), now=clock, ledger=store)
        self.assertEqual([event["type"] for event in store.verified_events()], LIFECYCLE[:2])
        self.assertEqual(calls, [self.spec.dispatch_id])

    def test_different_dispatch_ids_are_not_paired(self) -> None:
        self.record()
        _, started, ended = events_of(self.root)
        ended["payload"]["dispatch_id"] = "D-TEST-OTHER"
        with self.assertRaises(dispatch.DispatchError) as caught:
            worker_runtime.dispatch_duration(started, ended, anchor=dispatch.STARTED)
        self.assertEqual(caught.exception.kind, "conflict")

    def test_pair_passes_ledger_chain_verification(self) -> None:
        self.record()
        self.assertEqual(Ledger(self.root).verify(), 3)

    def test_excerpt_is_truncated_to_100_lines_and_hashed(self) -> None:
        output = "\n".join(f"line-{number}" for number in range(250)) + "\n"
        dispatch.once(
            self.root, spec=self.spec,
            runner=lambda _spec, _root: dispatch.RawResult(0, output),
            now=self.clock,
        )
        ended = events_of(self.root)[2]["payload"]["excerpt"]
        excerpt_path = self.root / ended["path"]
        data = excerpt_path.read_bytes()
        self.assertEqual(len(data.decode("utf-8").splitlines()), 100)
        self.assertEqual(ended["sha256"], hashlib.sha256(data).hexdigest())
        self.assertTrue(data.decode("utf-8").startswith("line-0"))


class DispatchIdempotencyTest(RootCase):
    def setUp(self) -> None:
        self.root = self.new_root()
        self.spec = spec_for(self.root)

    def test_second_once_is_noop_and_does_not_run_runner(self) -> None:
        clock = Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z")
        dispatch.once(self.root, spec=self.spec, runner=success_runner(), now=clock)
        calls: list = []
        second = dispatch.once(
            self.root, spec=self.spec, runner=success_runner(calls),
            now=Clock("2026-11-05T00:00:05.000Z"),
        )
        self.assertEqual(second.status, "duplicate")
        self.assertEqual(calls, [], "幂等跳过不得再启动 runner")
        self.assertEqual([event["type"] for event in events_of(self.root)], LIFECYCLE)

    def test_same_id_with_different_request_is_conflict(self) -> None:
        dispatch.once(self.root, spec=self.spec, runner=success_runner(),
                      now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z"))
        other = spec_for(self.root, target="T04")
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(self.root, spec=other, runner=success_runner(),
                          now=Clock("2026-11-05T00:00:02.000Z"))
        self.assertEqual(caught.exception.kind, "conflict")
        self.assertEqual([event["type"] for event in events_of(self.root)], LIFECYCLE)

    def test_half_pair_is_conflict_and_not_repaired(self) -> None:
        ledger = Ledger(self.root)
        ledger.append(dispatch.REQUESTED, ACTOR,
                      {"kind": "dispatch", "id": self.spec.dispatch_id},
                      dispatch.requested_payload(self.spec))
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(self.root, spec=self.spec, runner=success_runner(),
                          now=Clock("2026-11-05T00:00:01.000Z"))
        self.assertEqual(caught.exception.kind, "conflict")
        self.assertEqual(len(events_of(self.root)), 1)

    def test_new_dispatch_id_writes_a_new_pair(self) -> None:
        dispatch.once(self.root, spec=self.spec, runner=success_runner(),
                      now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z"))
        retry = spec_for(self.root, dispatch_id="D-TEST-0002")
        dispatch.once(self.root, spec=retry, runner=success_runner(),
                      now=Clock("2026-11-05T00:00:02.000Z", "2026-11-05T00:00:03.000Z"))
        grouped: dict[str, list[str]] = {}
        for event in events_of(self.root):
            grouped.setdefault(event["payload"]["dispatch_id"], []).append(event["type"])
        self.assertEqual(set(grouped), {"D-TEST-0001", "D-TEST-0002"})
        self.assertTrue(all(types == LIFECYCLE for types in grouped.values()))

    def test_same_id_with_different_command_is_conflict(self) -> None:
        dispatch.once(self.root, spec=self.spec, runner=success_runner(),
                      now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z"))
        other = spec_for(self.root, command=["{python}", "-c", "print('different')"])
        self.assertNotEqual(dispatch.requested_payload(self.spec),
                            dispatch.requested_payload(other))
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(self.root, spec=other, runner=success_runner(),
                          now=Clock("2026-11-05T00:00:02.000Z"))
        self.assertEqual(caught.exception.kind, "conflict")
        self.assertEqual([event["type"] for event in events_of(self.root)], LIFECYCLE)

    def test_same_id_with_different_classify_is_conflict(self) -> None:
        dispatch.once(self.root, spec=self.spec, runner=success_runner(),
                      now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z"))
        other = spec_for(self.root, classify={"2": "auth"})
        self.assertNotEqual(dispatch.requested_payload(self.spec),
                            dispatch.requested_payload(other))
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.once(self.root, spec=other, runner=success_runner(),
                          now=Clock("2026-11-05T00:00:02.000Z"))
        self.assertEqual(caught.exception.kind, "conflict")

    def test_lock_recheck_blocks_a_second_pair(self) -> None:
        inner_calls = []

        def outer_runner(spec, root):
            before = Ledger(root).verified_events()
            self.assertEqual([event["type"] for event in before], LIFECYCLE[:2])
            with self.assertRaises(dispatch.DispatchError) as caught:
                dispatch.once(root, spec=spec, runner=success_runner(inner_calls))
            self.assertEqual(caught.exception.kind, "conflict")
            self.assertEqual(Ledger(root).verified_events(), before)
            return dispatch.RawResult(0, "outer run")

        result = dispatch.once(
            self.root, spec=self.spec, runner=outer_runner,
            now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z", "2026-11-05T00:00:03.000Z"),
        )
        self.assertEqual((result.status, result.outcome), ("recorded", "returned"))
        self.assertEqual(inner_calls, [])
        events = Ledger(self.root).verified_events()
        self.assertEqual([event["type"] for event in events], LIFECYCLE)
        excerpt = events[2]["payload"]["excerpt"]
        data = (self.root / excerpt["path"]).read_bytes()
        self.assertEqual(data, b"outer run")
        self.assertEqual(hashlib.sha256(data).hexdigest(), excerpt["sha256"])


class DispatchSpecTest(RootCase):
    def setUp(self) -> None:
        self.root = self.new_root()

    def test_missing_required_field_is_rejected(self) -> None:
        data = {
            "dispatch_id": "D-TEST-0001", "kind": "worker",
            "runner": {"channel": "local", "vendor": "offline", "model": "m"},
            "timeout_s": 5, "prompt": "prompt.md",
        }
        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.parse_spec(data, self.root)
        self.assertEqual(caught.exception.kind, "invalid_input")
        self.assertIn("target", caught.exception.detail)

    def test_unknown_fields_are_rejected(self) -> None:
        data = {"dispatch_id": "D-TEST-0001", "kind": "worker", "target": "T03",
                "runner": {"channel": "local", "vendor": "offline", "model": "m"},
                "timeout_s": 5, "prompt": "prompt.md", "duration": 3}
        with self.assertRaises(dispatch.DispatchError):
            dispatch.parse_spec(data, self.root)

    def test_bad_kind_and_timeout_are_rejected(self) -> None:
        for overrides in ({"kind": "sprint"}, {"timeout_s": 0}, {"timeout_s": True}):
            with self.subTest(overrides=overrides), self.assertRaises(dispatch.DispatchError):
                spec_for(self.root, **overrides)

    def test_missing_prompt_file_is_rejected(self) -> None:
        with self.assertRaises(dispatch.DispatchError) as caught:
            spec_for(self.root, prompt={"path": "missing.md"})
        self.assertEqual(caught.exception.kind, "invalid_input")

    def test_absolute_prompt_path_is_rejected(self) -> None:
        drive_path = "C" + ":/tmp/prompt.md"
        absolute_path = "/" + "tmp/prompt.md"
        for value in (drive_path, absolute_path, "../prompt.md"):
            with self.subTest(value=value), self.assertRaises(dispatch.DispatchError):
                spec_for(self.root, prompt={"path": value})

    def test_bad_classify_is_rejected(self) -> None:
        for classify in ({"2": "banana"}, {"two": "auth"}):
            with self.subTest(classify=classify), self.assertRaises(dispatch.DispatchError):
                spec_for(self.root, classify=classify)

    def test_spec_without_command_needs_injected_runner(self) -> None:
        spec = spec_for(self.root, command=[])
        with self.assertRaises(dispatch.DispatchError):
            dispatch.once(self.root, spec=spec, now=Clock("2026-11-05T00:00:00.000Z"))


class DispatchFailureTest(RootCase):
    def setUp(self) -> None:
        self.root = self.new_root()

    def run_with(self, raw: dispatch.RawResult, **overrides):
        spec = spec_for(self.root, **overrides)
        result = dispatch.once(
            self.root, spec=spec, runner=lambda _spec, _root: raw,
            now=Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:02.000Z"),
        )
        events = events_of(self.root)
        self.assertEqual([event["type"] for event in events], LIFECYCLE)
        return result, events[2]["payload"]

    def test_timeout_is_tier_one_without_blocked_code(self) -> None:
        result, payload = self.run_with(dispatch.RawResult(None, "slow", timed_out=True))
        self.assertEqual((payload["outcome"], payload["tier"]), ("timeout", 1))
        self.assertIsNone(payload["blocked_code"])
        self.assertEqual(result.exit_code, 1)

    def test_crash_is_tier_two(self) -> None:
        _, payload = self.run_with(dispatch.RawResult(None, "boom", failure="crash"))
        self.assertEqual((payload["outcome"], payload["error_class"], payload["tier"]),
                         ("error", "crash", 2))
        self.assertIsNone(payload["blocked_code"])

    def test_provider_overload_is_tier_three(self) -> None:
        _, payload = self.run_with(
            dispatch.RawResult(7, "overloaded"), classify={"7": "provider_overload"}
        )
        self.assertEqual(payload["tier"], 3)
        self.assertIsNone(payload["blocked_code"])

    def test_auth_failure_is_tier_four_and_uses_closed_code(self) -> None:
        _, payload = self.run_with(dispatch.RawResult(2, "denied"), classify={"2": "auth"})
        self.assertEqual((payload["outcome"], payload["error_class"], payload["tier"]),
                         ("error", "auth", 4))
        self.assertEqual(payload["blocked_code"], "BLOCK_AUTH_REQUIRED")
        self.assertIn(payload["blocked_code"], flow_model.BLOCKED_CODES)

    def test_only_tier_four_carries_a_blocked_code(self) -> None:
        cases = (
            dispatch.RawResult(None, "", timed_out=True),
            dispatch.RawResult(1, "crash"),
            dispatch.RawResult(2, "overload"),
        )
        for raw in cases:
            with self.subTest(exit_code=raw.exit_code, timed_out=raw.timed_out):
                outcome = dispatch.classify_result(
                    spec_for(self.root, classify={"2": "provider_overload"}), raw
                )
                self.assertIn(outcome.tier, (1, 2, 3))
                self.assertIsNone(outcome.blocked_code)

    def test_unknown_error_class_is_rejected(self) -> None:
        with self.assertRaises(dispatch.DispatchError):
            dispatch.failure_tier("banana")


def run_flow(*arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    environment = dict(
        os.environ,
        PYTHONPATH=str(ROOT / "src"),
        PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
    )
    return subprocess.run(
        [sys.executable, "-m", "codist.flow", *arguments],
        cwd=cwd or ROOT, env=environment, capture_output=True, text=True,
        encoding="utf-8", timeout=120, check=False,
    )


def copy_fixture(destination: Path) -> Path:
    """复制入口夹具的输入文件；运行产物（ledger/dispatch-runs）永不复制。"""
    return shutil.copytree(
        FIXTURE, destination,
        ignore=shutil.ignore_patterns("ledger", "dispatch-runs", "__pycache__"),
    )


class DispatchCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = copy_fixture(Path(self.temporary.name) / "root")

    def assert_operator_dispatch_denied(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(result.stderr.startswith("E_CAPABILITY"), result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        events = Ledger(self.root).verified_events()
        self.assertEqual([event["type"] for event in events], ["capability.denied"])
        denial = events[0]
        self.assertEqual(denial["actor"]["role"], "validator")
        self.assertEqual(denial["payload"]["actor_role"], "operator")
        self.assertEqual(denial["payload"]["attempted_type"], dispatch.REQUESTED)

    def test_dispatch_once_denies_operator_and_audits_attempt(self) -> None:
        result = run_flow("dispatch", "--once", "--root", str(self.root))
        self.assert_operator_dispatch_denied(result)

    def test_operator_denial_precedes_multi_artifact_validation(self) -> None:
        fixture = ROOT / "tests" / "fixtures" / "worker" / "dispatch" / "two-artifacts.json"
        shutil.copyfile(fixture, self.root / dispatch.SPEC_FILE)

        result = run_flow("dispatch", "--once", "--root", str(self.root))
        self.assert_operator_dispatch_denied(result)
        store = Ledger(self.root)
        audited = store.verified_events()
        self.assertEqual(audited[0]["object"], {"kind": "dispatch", "id": "D-stage-two-artifacts"})

        calls = []
        with self.assertRaisesRegex(dispatch.DispatchError, "E_DISPATCH_MULTI_ARTIFACT"):
            dispatch.once(self.root, actor=ACTOR, expected_stage="prd", runner=success_runner(calls))
        self.assertEqual(calls, [])
        self.assertEqual(store.verified_events(), audited)

    def test_relative_root_matches_drawing_e2e(self) -> None:
        parent = Path(self.temporary.name)
        result = run_flow("dispatch", "--once", "--root", "root", cwd=parent)
        self.assert_operator_dispatch_denied(result)

    def test_dispatch_failure_has_its_own_exit_code(self) -> None:
        data = json.loads((self.root / dispatch.SPEC_FILE).read_text(encoding="utf-8"))
        data["command"] = ["{python}", "-c", "import sys; sys.exit(3)"]
        data["classify"] = {"3": "auth"}
        spec = dispatch.parse_spec(data, self.root)
        clock = Clock("2026-11-05T00:00:00.000Z", "2026-11-05T00:00:01.000Z")
        result = dispatch.once(self.root, spec=spec, now=clock)
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.outcome, "error")
        events = Ledger(self.root).verified_events()
        self.assertEqual([event["type"] for event in events], LIFECYCLE)
        payload = events[2]["payload"]
        self.assertEqual((payload["tier"], payload["blocked_code"]),
                         (4, "BLOCK_AUTH_REQUIRED"))

    def test_bad_flag_and_missing_spec_are_usage_or_input_errors(self) -> None:
        bad_flag = run_flow("dispatch", "--bogus")
        self.assertEqual(bad_flag.returncode, 2)
        self.assertIn("E_USAGE", bad_flag.stderr)
        missing = Path(self.temporary.name) / "empty"
        missing.mkdir()
        result = run_flow("dispatch", "--once", "--root", str(missing))
        self.assertEqual(result.returncode, 2)
        self.assertIn("dispatch", result.stderr)
        self.assertFalse((missing / "ledger").exists(), "规格错误不得先写账本")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

