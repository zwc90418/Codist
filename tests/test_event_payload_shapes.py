"""事件闭集每一类 payload 形状的收据（M4.5 A7；M6/DRW-0016/T03 增三类）。

三条硬断言：

1. **totality**：``EVENT_TYPES`` 与 ``ledger_shapes.SHAPES`` 的键集合完全一致；
   每类都至少有 1 个必填键（否则「缺键」反例无从谈起）。
2. **逐类正反例**：每类一条最小合法 payload + 缺必填键 / 多未知键 / 类型错各一条；
   反例必须被 ``validate_payload`` 拒绝，不许静默放过。
3. **历史必须全过**：真实账本（基线 175 条）逐条 ``validate_payload`` 通过，
   ``ledger verify --full`` 退 0；变异测试把某类从表里拿掉后，它的正例也必须被拒——
   证明「表里没有 ≠ 只查对象」。

规模不抄字面量：``set(GOOD) == set(EVENT_TYPES)``，新增/删除事件类型必须同步改这里
（M6 新增的三类是 ``review.waived`` / ``grant.recorded`` / ``prd.resigned``，REQ-110 / REQ-111）。
"""

from __future__ import annotations

import copy
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from codist import ledger_shapes
from codist.ledger_core import (
    EVENT_TYPES,
    LedgerError,
    PayloadSchemaError,
    validate_payload,
)
from codist.ledger_shapes import SHAPES, Shape
from codist.ledger_store import Ledger

from tests.support import ROOT

#: 每一类的最小合法 payload。键集合必须与 ``SHAPES`` 的 required 对齐；
#: 深校验（drawing.validated / task.skipped / task.resumed / milestone.closed /
#: arch.registered / milestones.confirmed / prd.registered / prd.resigned /
#: review.waived / grant.recorded）在形状之后还要过一遍。
GOOD: dict[str, dict] = {
    "prd.registered": {
        "prd_id": "PRD-0001",
        "revision": 1,
        "prd_hash": "a" * 64,
        "digest": "b" * 64,
        "title": "夹具 PRD",
        "req_count": 1,
        "ac_count": 1,
        "confirmed_by": "operator",
        "confirmed_at": "2026-10-20T00:00:00.000Z",
    },
    "prd.resigned": {
        "prd_id": "PRD-0001",
        "revision": 2,
        "prd_hash": "a" * 64,
        "digest": "b" * 64,
        "confirmed_by": "agent",
        "confirmed_at": "2026-11-08T19:00:00+08:00",
        "superseded": {"digest": "c" * 64, "at": "2026-11-07T00:00:00+08:00"},
        "validator": "codist.prd",
    },
    "drawing.validated": {
        "drawing_id": "DRW-0001",
        "revision": 1,
        "drawing_hash": "a" * 64,
        "json_hash": "b" * 64,
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "c" * 64},
        "task_ids": ["T01"],
    },
    "drawing.activated": {"drawing": {"id": "DRW-0001", "rev": 1}},
    "drawing.rejected": {
        "drawing_id": "DRW-0001",
        "revision": 1,
        "reason": "结构错，拒绝注册",
    },
    "drawing.closed": {
        "drawing_id": "DRW-0001",
        "revision": 1,
        "drawing_hash": "a" * 64,
        "reason": "收口",
        "capability_ref": "operator@2026-11-06#close",
        "scope": ["T01"],
        "handover": [],
    },
    "drawing.reopened": {
        "drawing_id": "DRW-0001",
        "revision": 1,
        "reason": "重开",
        "approved_by": "operator",
        "capability_ref": "operator@2026-11-06#reopen",
        "scope": ["T01"],
    },
    "task.activated": {"task_id": "T01", "drawing_id": "DRW-0001"},
    "task.completed": {"task_id": "T01", "drawing_id": "DRW-0001", "commit": "abc123"},
    "task.accepted": {"task_id": "T01", "drawing_id": "DRW-0001"},
    "task.repairing": {"task_id": "T01", "findings": []},
    "task.blocked": {
        "task_id": "T01",
        "code": "BLOCK_CONFIRM_REQUIRED",
        "suggested_action": "补签图纸",
        "default_if_ignored": "保持 paused",
    },
    "task.unblocked": {"task_id": "T01", "to": "current"},
    "task.skipped": {
        "task_id": "T01",
        "capability_ref": "operator@2026-11-06#skip",
        "reason": "跳过该任务",
        "kind": "deferred",
    },
    "task.resumed": {
        "task_id": "T01",
        "capability_ref": "operator@2026-11-06#resume",
        "reason": "恢复该任务",
    },
    "review.requested": {
        "review_id": "RV-0001",
        "dispatch_id": "D-0001",
        "package": {
            "commit_range": "a..b",
            "files": [],
            "commands": [],
            "drawing_task_hash": "d" * 64,
        },
        "channels": ["codex"],
        "rubric": "三遍评审",
        "checklist": {"source": "docs/x.md", "hash": "e" * 64},
    },
    "review.received": {
        "review_id": "RV-0001",
        "dispatch_id": "D-0001",
        "verdict": "pass",
        "counts": {"p0": 0, "p1": 0},
        "findings": [],
        "report": {"path": "reviews/RV-0001/review.json", "sha256": "f" * 64},
    },
    "review.waived": {
        "object": {"kind": "ac", "id": "AC-134", "revision": 28},
        "reason": "占位放行：M6 首轮未评审，登记为债务",
        "expires_at": "2026-12-31T00:00:00+08:00",
        "authorization": "operator@2026-11-08T19:05:00+08:00:操作员同意占位放行（夹具）",
    },
    "evidence.waived": {
        "finding_code": "E_RUN_DEBT_EXPIRED",
        "artifact": {"kind": "drawing", "id": "DRW-0057", "rev": 5, "hash": "a" * 64},
        "finding_hash": "b" * 64,
        "conclusion": "discipline_only",
        "review_id": "RV-0001",
        "decision_by": "operator",
        "review_grant_seq": 1,
        "authorization_seq": 3,
        "review_digest": "c" * 64,
        "rerun_digest": "d" * 64,
    },
    "finding.resolved": {"fid": "F-01", "reason": "已修"},
    "finding.disputed": {"fid": "F-01", "reason": "证据有异议"},
    "finding.adjudicated": {"fid": "F-01", "verdict": "upheld", "reason": "证据充分"},
    "dispatch.requested": {
        "dispatch_id": "D-0001",
        "kind": "worker",
        "target": "DRW-0001/T01",
        "runner": {"channel": "codex", "vendor": "openai", "model": "gpt"},
        "timeout_s": 600,
        "prompt": {"path": "dispatch/DRW-0001/T01/prompt.md", "sha256": "a" * 64},
        "fingerprint": "b" * 64,
    },
    "dispatch.started": {
        "dispatch_id": "D-0001",
        "prompt_sha256": "a" * 64,
    },
    "dispatch.deferred": {
        "dispatch_id": "D-0001",
        "worker_type": "code",
        "artifact_kind": "code",
        "stage": "build",
        "tried_groups": ["b" * 64],
        "reason": "all probes failed",
    },
    "dispatch.ended": {
        "dispatch_id": "D-0001",
        "outcome": "returned",
        "exit_code": 0,
        "error_class": None,
        "excerpt": {"stdout": "", "stderr": ""},
        "tier": None,
        "blocked_code": None,
    },
    "dispatch.reconciled": {
        "dispatch_id": "D-0001",
        "reason": "supervisor_interrupted",
    },
    "proposal.raised": {
        "proposal_id": "P-0001",
        "kind": "continue",
        "reason": "继续本轮",
    },
    "proposal.decided": {
        "proposal_id": "P-0001",
        "decision": "accepted",
        "reason": "批准",
    },
    "note.recorded": {
        "note_id": "N-0001",
        "kind": "risk",
        "affects_current": False,
        "text": "只记录，不收口",
    },
    "note.closed": {"note_seq": 1, "disposition": "fixed", "reason": "已处理"},
    "grant.issued": {
        "grant_id": "G-0001",
        "task": "T01",
        "scope": {"drawings": ["DRW-0001"], "milestones": ["M4"]},
        "owner": "operator",
        "capability_ref": "operator@2026-11-06#grant",
        "expires_at": "2026-12-01T00:00:00Z",
        "reason": "扩权",
    },
    "grant.revoked": {
        "grant_id": "G-0001",
        "reason": "到期",
        "capability_ref": "operator@2026-11-06#revoke",
    },
    "grant.recorded": {
        "object": {"kind": "task", "id": "T03", "revision": 1},
        "reason": "operator 授权本轮任务扩权",
        "expires_at": "2026-12-01T00:00:00+08:00",
        "authorization": "operator@2026-11-06#grant:扩权（夹具）",
    },
    "ratchet.allocated": {"file": "src/codist/agents_config.py", "from": 400, "to": 405,
                          "grant_seq": 1397, "milestone": "M10A"},
    "operator.override": {
        "capability_ref": "operator@2026-11-06#override",
        "reason": "显式豁免",
        "scope": {"drawing_id": "DRW-0001", "revision": 1},
    },
    "system.recovered": {
        "head_seq": 3,
        "head_last_hash": "f" * 64,
        "chain_len": 3,
    },
    "loop.started": {"degraded": False},
    "loop.stopped": {"reason": "正常停止"},
    "escalation.raised": {
        "reason": "channels_degraded",
        "object": {"kind": "system", "id": "loop"},
        "detail": "通道全挂",
        "suggested_action": "等通道恢复",
    },
    "polish.requested": {"scope": "all", "findings": [], "by": "operator"},
    "milestones.confirmed": {
        "prd_id": "PRD-0001",
        "prd_rev": 1,
        "milestone_count": 4,
        "requirement_count": 10,
    },
    "milestone.closed": {"milestone_id": "M1", "evidence_digest": "0" * 64},
    "arch.module.provisional": {"module": "new_module", "layer": "domain", "reason": "fixture"},
    "arch.registered": {
        "arch_id": "ARCH-0001",
        "revision": 1,
        "arch_hash": "a" * 64,
    },
    "capability.denied": {
        "attempted_type": "task.completed",
        "actor_role": "worker",
        "actor_id": "w-01",
        "reason": "role not allowed",
    },
    "supervisor.handover": {
        "from_session": "sup-01",
        "to_session": "sup-02",
        "epoch": 2,
        "mode": "warm",
        "reason": "交接班",
    },
}


def _first_required(shape: Shape) -> str:
    return next(iter(shape.required))


def _wrong_value(expected) -> object:
    """给某个类型声明造一个确定不匹配的值（``bool`` 与 ``int`` 不互换）。"""
    choices = expected if isinstance(expected, tuple) else (expected,)
    first = choices[0]
    return {
        int: "not-an-int",
        str: 123,
        bool: 1,
        list: {},
        dict: [],
        type(None): "not-null",
    }[first]


class ShapeTableTotalityTest(unittest.TestCase):
    def test_shapes_cover_the_event_closed_set(self) -> None:
        self.assertEqual(set(SHAPES), set(EVENT_TYPES))
        for name in EVENT_TYPES:
            with self.subTest(event_type=name):
                self.assertIn(name, SHAPES)

    def test_every_shape_declares_required_and_typed_keys(self) -> None:
        for name, shape in SHAPES.items():
            with self.subTest(event_type=name):
                self.assertTrue(shape.required, f"{name} 至少要有一个必填键")
                self.assertFalse(
                    set(shape.required) & set(shape.optional),
                    f"{name} 的 required / optional 不许重键",
                )
                for key, expected in {**shape.required, **shape.optional}.items():
                    choices = expected if isinstance(expected, tuple) else (expected,)
                    self.assertTrue(
                        all(choice in (str, int, bool, list, dict, type(None)) for choice in choices),
                        f"{name}.{key} 声明了未登记类型 {expected!r}",
                    )

    def test_event_type_names_are_domain_dot_action(self) -> None:
        self.assertEqual(ledger_shapes.invalid_names(), [])


class PerTypeShapeTest(unittest.TestCase):
    def test_ratchet_approval_measurement_is_optional_nonnegative_integer(self) -> None:
        event_type = "ratchet.allocated"
        original = GOOD[event_type]
        for for_write in (False, True):
            validate_payload(event_type, original, for_write=for_write)
            for value in (0, 400):
                validate_payload(event_type, original | {"measured_from": value}, for_write=for_write)
            for value in (-1, True, "400", 400.0, None):
                with self.subTest(value=value, for_write=for_write), self.assertRaises(PayloadSchemaError):
                    validate_payload(event_type, original | {"measured_from": value}, for_write=for_write)

    def test_ratchet_allocation_limit_is_optional_positive_integer_in_history(self) -> None:
        event_type = "ratchet.allocated"
        original = GOOD[event_type]
        validate_payload(event_type, original, for_write=False)
        validate_payload(event_type, original | {"limit": 400}, for_write=False)
        for value in (0, -1, True, "400", 400.0, None):
            with self.subTest(value=value), self.assertRaises(PayloadSchemaError):
                validate_payload(event_type, original | {"limit": value}, for_write=False)

    def test_headroom_single_grant_requires_exact_intent_except_legacy_reads(self) -> None:
        original = GOOD["grant.recorded"]
        scope = {"kind": "ratchet_headroom@1", "milestone": "M10A"}
        intent = {"file": "src/codist/agents_config.py", "to": 700}
        validate_payload("grant.recorded", original | {"scope": scope})
        validate_payload("grant.recorded", original | {"scope": scope | {"single_grant": intent}})
        for flag in (False, True):
            payload = original | {"scope": scope | {"single_grant": flag}}
            validate_payload("grant.recorded", payload, for_write=False)
            with self.assertRaises(PayloadSchemaError):
                validate_payload("grant.recorded", payload)
        for value in (1, "true", [], None, {}, {"file": intent["file"]}, {"to": 700}, intent | {"extra": 1},
                      *(intent | {"file": path} for path in ("other.py", "src/codist/sub/a.py", 1)),
                      *(intent | {"to": target} for target in (0, -1, True, 700.0, "700"))):
            for for_write in (True, False):
                with self.subTest(value=value, for_write=for_write), self.assertRaises(PayloadSchemaError):
                    validate_payload("grant.recorded", original | {"scope": scope | {"single_grant": value}},
                                     for_write=for_write)

    def test_every_type_has_a_positive_example(self) -> None:
        self.assertEqual(
            set(GOOD), set(EVENT_TYPES),
            "事件闭集每一类都必须各有一条正例（规模由常量派生，不抄字面量）",
        )
        for name in sorted(GOOD):
            with self.subTest(event_type=name):
                validate_payload(name, copy.deepcopy(GOOD[name]))

    def test_missing_required_key_is_refused(self) -> None:
        for name, shape in sorted(SHAPES.items()):
            with self.subTest(event_type=name):
                payload = copy.deepcopy(GOOD[name])
                del payload[_first_required(shape)]
                with self.assertRaises(LedgerError):
                    validate_payload(name, payload)

    def test_missing_required_key_code_is_segment_tampered(self) -> None:
        """W-02 负例要能证明声明的拒绝码，不只证明“抛了异常”。"""
        for name, shape in sorted(SHAPES.items()):
            with self.subTest(event_type=name):
                payload = copy.deepcopy(GOOD[name])
                del payload[_first_required(shape)]
                with self.assertRaises(LedgerError) as caught:
                    validate_payload(name, payload)
                code = "E_LEDGER_SCHEMA" if name in ("drawing.activated", "evidence.waived", "finding.adjudicated") else "E_SEGMENT_TAMPERED"
                self.assertEqual(caught.exception.code, code)

    def test_evidence_waived_rejects_expires_at_and_missing_binding_with_ledger_schema(self) -> None:
        base = copy.deepcopy(GOOD["evidence.waived"])
        cases = (
            ("expires_at", base | {"expires_at": "2027-01-01T00:00:00+08:00"}),
            ("missing_artifact_hash", base | {"artifact": {"kind": "drawing", "id": "DRW-0057", "rev": 5}}),
            ("missing_finding_hash", {k: v for k, v in base.items() if k != "finding_hash"}),
            ("affects_project", base | {"conclusion": "affects_project"}),
        )
        for label, bad in cases:
            with self.subTest(case=label), self.assertRaises(PayloadSchemaError) as caught:
                validate_payload("evidence.waived", bad)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

    def test_unknown_key_is_refused(self) -> None:
        for name in sorted(SHAPES):
            with self.subTest(event_type=name):
                payload = copy.deepcopy(GOOD[name])
                payload["__unknown_key__"] = "reject me"
                with self.assertRaises(LedgerError):
                    validate_payload(name, payload)

    def test_wrong_type_is_refused(self) -> None:
        for name, shape in sorted(SHAPES.items()):
            with self.subTest(event_type=name):
                key = _first_required(shape)
                payload = copy.deepcopy(GOOD[name])
                payload[key] = _wrong_value(shape.required[key])
                with self.assertRaises(LedgerError):
                    validate_payload(name, payload)

    def test_non_object_payload_is_refused(self) -> None:
        for name in sorted(SHAPES):
            with self.subTest(event_type=name):
                with self.assertRaises(LedgerError):
                    validate_payload(name, ["not", "an", "object"])


class HistoricalEventsTest(unittest.TestCase):
    def test_real_ratchet_allocations_with_measurement_pass_shape_table(self) -> None:
        events = [event for event in Ledger(ROOT).verified_events()
                  if event["type"] == ledger_shapes.RATCHET_ALLOCATED
                  and ledger_shapes.RATCHET_MEASURED_FROM in event["payload"]]
        self.assertTrue(events)
        for event in events:
            with self.subTest(seq=event["seq"]):
                validate_payload(event["type"], event["payload"])

    def test_all_real_events_pass_the_shape_table_one_by_one(self) -> None:
        events = Ledger(ROOT).verified_events()
        # 175 是 M4.5 开工基线；只许增长，不许因为用例变少而“变绿”。
        self.assertGreaterEqual(len(events), 175)
        for event in events:
            with self.subTest(seq=event.get("seq"), event_type=event.get("type")):
                validate_payload(event["type"], event["payload"])

    def test_ledger_verify_full_is_zero(self) -> None:
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        env["PYTHONPATH"] = str(ROOT / "src")
        result = subprocess.run(
            [sys.executable, "-m", "codist.ledger", "verify", "--full", "--root", str(ROOT)],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class MutationTest(unittest.TestCase):
    """删一类 / 放宽成“只查对象”后，对应反例必须失败——证明表真的有牙齿。"""

    def test_removing_a_shape_makes_its_positive_example_fail(self) -> None:
        mutated = {name: shape for name, shape in SHAPES.items() if name != "loop.started"}
        with mock.patch.object(ledger_shapes, "SHAPES", mutated):
            with self.assertRaises(LedgerError):
                validate_payload("loop.started", copy.deepcopy(GOOD["loop.started"]))

    def test_a_dropped_shape_is_not_treated_as_any_object(self) -> None:
        with mock.patch.object(ledger_shapes, "SHAPES", {}):
            for name in sorted(GOOD):
                with self.subTest(event_type=name):
                    with self.assertRaises(LedgerError):
                        validate_payload(name, copy.deepcopy(GOOD[name]))

    def test_shape_error_is_structurally_classified(self) -> None:
        # 消费者不解析文案也能区分「payload 输入错误」与「链损坏」：
        # 类型是 PayloadSchemaError，error_class 是固定分类；码仍是既有账本码。
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload("loop.started", {})
        self.assertEqual(caught.exception.error_class, "payload_schema")
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
        self.assertIn("E_PAYLOAD_SCHEMA", caught.exception.detail)

    def test_deep_validation_rejection_is_also_structurally_classified(self) -> None:
        with self.assertRaises(PayloadSchemaError):
            validate_payload(
                "milestone.closed",
                {"milestone_id": "M1", "evidence_digest": "not-hex"},
            )

    def test_milestone_id_accepts_the_m5b_suffix(self) -> None:
        """M5B 是真实里程碑 id：``milestone.closed`` 的深校验必须接受字母后缀。"""
        validate_payload(
            "milestone.closed",
            {"milestone_id": "M5B", "evidence_digest": "0" * 64},
        )
        with self.assertRaises(PayloadSchemaError):
            validate_payload(
                "milestone.closed",
                {"milestone_id": "M5B2", "evidence_digest": "0" * 64},
            )

    def test_append_input_error_and_chain_corruption_are_distinguishable(self) -> None:
        """两条读路径：``append`` 的坏 payload 是 PayloadSchemaError；
        段被改则是普通 ``LedgerError``（``E_SEGMENT_TAMPERED``），不需要解析文案。"""
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(PayloadSchemaError):
                ledger.append(
                    "loop.started",
                    {"role": "supervisor", "id": "sup"},
                    {"kind": "system", "id": "loop"},
                    {},
                )
            ledger.append(
                "loop.started",
                {"role": "supervisor", "id": "sup"},
                {"kind": "system", "id": "loop"},
                {"degraded": False},
            )
            raw = bytearray(ledger.path.read_bytes())
            raw[len(raw) // 2] = raw[len(raw) // 2] ^ 0x01
            ledger.path.write_bytes(bytes(raw))
            with self.assertRaises(LedgerError) as caught:
                ledger.verified_events()
            self.assertNotIsInstance(caught.exception, PayloadSchemaError)
            self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")

    def test_relaxing_a_shape_to_object_only_is_caught_by_missing_key(self) -> None:
        # 把 loop.started 放宽成「空 required / 空 optional」仍会拒绝未知键；
        # 这里直接构造「不检查任何键」的退化实现，证明缺键反例确实依赖表。
        relaxed = dict(SHAPES)
        relaxed["loop.started"] = Shape(required={}, optional={})
        with mock.patch.object(ledger_shapes, "SHAPES", relaxed):
            with self.assertRaises(LedgerError):
                validate_payload("loop.started", {"anything": 1})


if __name__ == "__main__":
    unittest.main()
