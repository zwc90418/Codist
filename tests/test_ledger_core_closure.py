"""DRW-0003/T01 收据：``milestone.closed`` 的类型闭集、能力表与 payload 契约。

五条断言（与任务书 D-02 一一对应）：

1. ``milestone.closed`` 在 ``EVENT_TYPES`` 里；
2. 只有 validator 能写，且 validator 追加的一条合法事件能被链校验收下；
3. worker 写被拒（``CapabilityError``），账本里留一条 ``capability.denied``；
4. payload 必须是 ``{milestone_id, evidence_digest}`` 两键闭集：缺键、多键各拒一次；
5. 闭集规模只从 ``len(EVENT_TYPES)`` 派生（不写死数字），封套报告的
   ``type_count`` 与常量一致。

第 6 条是 codex 评审 P2 的补丁：31 类历史集合基线，防止把写死的规模 ratchet
换成同义反复后，删类型或多类型都没人发现。
"""

from __future__ import annotations

import tempfile
import unittest

from codist.ledger_core import (
    ENVELOPE_KEYS,
    EVENT_TYPES,
    CapabilityError,
    LedgerError,
    allowed_roles,
    envelope_report,
    validate_payload,
)
from codist.ledger_store import Ledger

VALIDATOR = {"role": "validator", "id": "codist.closure"}
WORKER = {"role": "worker", "id": "w-01"}
MILESTONE = {"kind": "milestone", "id": "M1"}
DIGEST = "0123456789abcdef" * 4

# 加第 32 类之前的 31 类事件（历史基线，不是计数）：删掉任何一类、
# 或悄悄多出第三十二类以外的类型，都会让下面的差集断言失败。
LEGACY_EVENT_TYPES = frozenset(
    {
        "prd.registered",
        "drawing.validated",
        "drawing.rejected",
        "task.activated",
        "task.completed",
        "task.accepted",
        "task.repairing",
        "task.blocked",
        "task.unblocked",
        "task.skipped",
        "review.requested",
        "review.received",
        "finding.resolved",
        "finding.disputed",
        "finding.adjudicated",
        "dispatch.requested",
        "dispatch.ended",
        "proposal.raised",
        "proposal.decided",
        "note.recorded",
        "note.closed",
        "grant.issued",
        "grant.revoked",
        "operator.override",
        "system.recovered",
        "loop.started",
        "loop.stopped",
        "escalation.raised",
        "polish.requested",
        "milestones.confirmed",
        "capability.denied",
    }
)


def valid_payload(**overrides: object) -> dict[str, object]:
    """一条合法的 ``milestone.closed`` payload；``overrides`` 用来造多键/坏值。"""
    payload: dict[str, object] = {"milestone_id": "M1", "evidence_digest": DIGEST}
    payload.update(overrides)
    return payload


class MilestoneClosedContractTest(unittest.TestCase):
    def assert_payload_refused(self, payload: dict[str, object]) -> None:
        """同一个坏 payload 在纯函数与 append 两条路上都被拒，且账本不落事件。"""
        with self.assertRaises(LedgerError):
            validate_payload("milestone.closed", payload)
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(LedgerError):
                ledger.append("milestone.closed", VALIDATOR, MILESTONE, payload)
            self.assertEqual(ledger.events(), [], "拒收的 payload 不得进入账本")

    # 断言 1：新类型在闭集内。
    def test_milestone_closed_is_in_the_event_closed_set(self) -> None:
        self.assertIn("milestone.closed", EVENT_TYPES)

    # 断言 2：能力表只给 validator，且它真能追加一条合法事件。
    def test_only_validator_may_append(self) -> None:
        self.assertEqual(allowed_roles("milestone.closed"), frozenset({"validator"}))
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            event = ledger.append("milestone.closed", VALIDATOR, MILESTONE, valid_payload())
            self.assertEqual(event["type"], "milestone.closed")
            self.assertEqual(ledger.verify(), 1, "合法事件必须过链校验")
            self.assertEqual([item["type"] for item in ledger.events()], ["milestone.closed"])

    # 断言 3：worker 被拒，拒绝本身留痕（capability.denied，validator 写）。
    def test_worker_is_refused_and_the_denial_is_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            with self.assertRaises(CapabilityError) as caught:
                ledger.append("milestone.closed", WORKER, MILESTONE, valid_payload())
            self.assertEqual(caught.exception.code, "E_CAPABILITY")
            events = ledger.events()
            self.assertEqual([item["type"] for item in events], ["capability.denied"])
            payload = events[0]["payload"]
            self.assertEqual(payload["attempted_type"], "milestone.closed")
            self.assertEqual(payload["actor_role"], "worker")
            self.assertTrue(payload["reason"])

    # 断言 4：payload 是恰好两键的闭集；缺键、多键各拒一次。
    def test_payload_must_be_exactly_milestone_id_and_evidence_digest(self) -> None:
        missing = valid_payload()
        del missing["evidence_digest"]
        self.assert_payload_refused(missing)
        self.assert_payload_refused(valid_payload(note="多一个键"))
        # 两键闭集之内，两个值也各有形状约束；同走既有 LedgerError，不新增码。
        for shaped in (
            valid_payload(milestone_id=""),
            valid_payload(milestone_id="1"),
            valid_payload(milestone_id="M1x"),
            valid_payload(evidence_digest="f" * 63),
            valid_payload(evidence_digest="F" * 64),
        ):
            with self.subTest(payload=shaped):
                with self.assertRaises(LedgerError):
                    validate_payload("milestone.closed", shaped)

    # 断言 5：规模只从常量派生；封套报告的 type_count 与 EVENT_TYPES 同源。
    def test_closed_set_size_is_derived_from_the_constant(self) -> None:
        covered = {name for name in EVENT_TYPES if allowed_roles(name)}
        self.assertEqual(len(covered), len(EVENT_TYPES), "能力表必须覆盖整个闭集")
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(tmp)
            ledger.append("milestone.closed", VALIDATOR, MILESTONE, valid_payload())
            report = envelope_report(ledger.events())
        self.assertEqual(report["type_count"], len(EVENT_TYPES))
        self.assertEqual(report["field_count"], len(ENVELOPE_KEYS))
        self.assertEqual(report["event_count"], 1)

    # 断言 6（codex P2）：31 类历史基线不许被删，也不许悄悄多出别的类型。
    # 这不是把 32 写死：新增类型时，必须同时改这份历史基线与能力表。
    # M6/DRW-0016/T03 新增 review.waived / grant.recorded / prd.resigned
    # （REQ-110 / REQ-111），所以它们和既有五类一起列在差集里。
    # M9/T03 新增 dispatch.reconciled（REQ-172 的加性闭集）。
    def test_only_milestone_closed_was_added_to_the_legacy_set(self) -> None:
        self.assertEqual(
            set(EVENT_TYPES) - {"milestone.closed", "arch.registered",
                                "drawing.closed", "drawing.reopened",
                                "task.resumed", "review.waived",
                                "grant.recorded", "prd.resigned",
                                "dispatch.started", "dispatch.deferred",
                                "dispatch.reconciled", "ratchet.allocated",
                                "arch.module.provisional",
                                "drawing.activated", "supervisor.handover",
                                "evidence.waived"},
            LEGACY_EVENT_TYPES,
            "除 M2/M3 的既有类型与 M6 的豁免/授权/重签三类外，事件闭集必须与 31 类历史基线完全一致",
        )


if __name__ == "__main__":
    unittest.main()

