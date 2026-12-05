"""``ledger_core`` 的离线合同：豁免/授权两条可核事实、三态 fold、重签事件（REQ-110 / REQ-111）。

这一组是**纯函数面**的收据（``validate_payload`` / ``review_fact_payload`` /
``fold_review_states`` / ``payload_report``），与真实 CLI 侧的
``tests.test_audit_fixes.WaiverGrant`` / ``Resign`` 互补：那边断言退出码与账本副作用，
这边断言判据本身，不经过子进程也不读真实账本。

五条断言：

1. ``review.waived`` / ``grant.recorded`` / ``prd.resigned`` 都在事件闭集与形状表里；
2. 两条豁免/授权事件共用五事实（对象含版本 / 理由 / 到期 / 授权来源），缺一即拒；
3. 值层面的反例（理由空白、到期无时区、来源不是 ``operator@…``）同样拒；
4. fold 三态（评审过 / 豁免放行 / 没有记录）互不相等，豁免优先且不冒充评审过；
5. ``payload_report`` 让「类型在闭集里、payload 不可核」的事件过不了 ``--schema``。
"""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path

from codist.ledger_core import (
    EVENT_TYPES,
    GRANT_RECORDED,
    PRD_RESIGNED,
    REVIEW_FACT_KEYS,
    REVIEWED,
    REVIEW_WAIVED,
    REVIEW_STATES,
    UNRECORDED,
    WAIVED,
    EnvelopeError,
    PayloadSchemaError,
    allowed_roles,
    envelope_report,
    fold_review_states,
    payload_report,
    review_fact_payload,
    review_state,
    validate_payload,
)
from codist.ledger_shapes import SHAPES
from codist.ledger_store import Ledger

AT = "2026-11-08T19:00:00+08:00"
EXPIRES = "2026-12-31T00:00:00+08:00"
AUTHORIZATION = "operator@2026-11-08T19:05:00+08:00:操作员同意本轮豁免（夹具）"
SUPERVISOR = {"role": "supervisor", "id": "supervisor"}
REVIEWER = {"role": "reviewer", "id": "codex-independent-r8"}


def fact_payload(**overrides: object) -> dict:
    facts = {
        "object_kind": "ac",
        "object_id": "AC-134",
        "revision": 28,
        "reason": "占位放行：本轮未评审，登记为豁免",
        "expires_at": EXPIRES,
        "authorization": AUTHORIZATION,
    }
    facts.update(overrides)
    return review_fact_payload(**facts)  # type: ignore[arg-type]


def resign_payload(**overrides: object) -> dict:
    payload: dict = {
        "prd_id": "PRD-0001",
        "revision": 2,
        "prd_hash": "a" * 64,
        "digest": "b" * 64,
        "confirmed_by": "agent",
        "confirmed_at": AT,
        "superseded": {"digest": "c" * 64, "at": "2026-11-07T00:00:00+08:00"},
        "validator": "codist.prd",
    }
    payload.update(overrides)
    return payload


def review_event(seq: int, kind: str, object_id: str, revision: int, verdict: str) -> dict:
    """一条最小 ``review.received`` 事件（只用于 fold，不落盘）。"""
    return {
        "seq": seq,
        "type": "review.received",
        "at": AT,
        "actor": dict(REVIEWER),
        "object": {"kind": kind, "id": object_id, "rev": revision},
        "payload": {
            "review_id": f"RV-{seq:04d}", "dispatch_id": f"D-{seq:04d}",
            "verdict": verdict, "counts": {"p0": 0}, "findings": [], "report": {},
        },
    }


def waiver_event(seq: int, kind: str, object_id: str, revision: int) -> dict:
    return {
        "seq": seq,
        "type": REVIEW_WAIVED,
        "at": AT,
        "actor": dict(SUPERVISOR),
        "object": {"kind": kind, "id": object_id, "rev": revision},
        "payload": fact_payload(object_kind=kind, object_id=object_id, revision=revision),
    }


class EventRegistrationTest(unittest.TestCase):
    """断言 1：三类新事件都在闭集、形状表与能力表里（规模只从常量派生）。"""

    def test_new_event_types_are_registered_everywhere(self) -> None:
        for name in (REVIEW_WAIVED, GRANT_RECORDED, PRD_RESIGNED):
            with self.subTest(event_type=name):
                self.assertIn(name, EVENT_TYPES)
                self.assertIn(name, SHAPES)
                self.assertTrue(allowed_roles(name), "能力表必须覆盖闭集里的每个类型")
        self.assertEqual(
            set(SHAPES["review.waived"].required), set(REVIEW_FACT_KEYS))
        self.assertEqual(
            set(SHAPES["grant.recorded"].required), set(REVIEW_FACT_KEYS),
            "占位与授权是同形的五事实事件")
        # 与 ``review.received`` 是两个方向的事实：评审过 ≠ 豁免放行。
        self.assertNotEqual(REVIEW_WAIVED, "review.received")

    def test_only_supervisor_may_waive_or_record_a_grant(self) -> None:
        for name in (REVIEW_WAIVED, GRANT_RECORDED):
            with self.subTest(event_type=name):
                self.assertEqual(allowed_roles(name), frozenset({"supervisor"}))
                self.assertEqual(allowed_roles(PRD_RESIGNED), frozenset({"validator"}))


class ReviewFactShapeTest(unittest.TestCase):
    """断言 2/3：五事实缺一即拒，值层面的反例同样拒（fail-closed）。"""

    def test_both_events_accept_the_same_five_facts(self) -> None:
        payload = fact_payload()
        self.assertEqual(set(payload), set(REVIEW_FACT_KEYS))
        for name in (REVIEW_WAIVED, GRANT_RECORDED):
            with self.subTest(event_type=name):
                validate_payload(name, copy.deepcopy(payload))

    def test_missing_fact_is_refused_and_named(self) -> None:
        for missing in ("object", "reason", "expires_at", "authorization"):
            with self.subTest(missing=missing):
                broken = fact_payload()
                del broken[missing]
                with self.assertRaises(PayloadSchemaError) as caught:
                    validate_payload(REVIEW_WAIVED, broken)
                self.assertIn(missing, str(caught.exception))

    def test_object_carries_object_and_version(self) -> None:
        identity = fact_payload()["object"]
        self.assertEqual(set(identity), {"kind", "id", "revision"})
        self.assertEqual(identity["revision"], 28, "版本与对象在同一处，不许省略")
        for broken in (
            fact_payload(object_kind="whatever"),
            fact_payload(object_id=""),
            fact_payload(revision=0),
            fact_payload(revision=True),
        ):
            with self.subTest(payload=broken):
                with self.assertRaises(PayloadSchemaError):
                    validate_payload(REVIEW_WAIVED, broken)

    def test_unreadable_values_are_refused(self) -> None:
        cases = {
            "空白理由": fact_payload(reason="  "),
            "到期没有时区": fact_payload(expires_at="2026-12-31T00:00:00"),
            "到期不是 ISO-8601": fact_payload(expires_at="明年"),
            "授权来源不是 operator@": fact_payload(authorization="supervisor 说可以"),
        }
        for label, broken in cases.items():
            with self.subTest(case=label):
                with self.assertRaises(PayloadSchemaError):
                    validate_payload(GRANT_RECORDED, broken)

    def test_unknown_event_type_is_still_refused(self) -> None:
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload("review.waiver", fact_payload())
        self.assertIn("没有登记 payload 形状", str(caught.exception))


class ReviewFoldTest(unittest.TestCase):
    """断言 4：fold 三态互不相等；豁免优先，不得冒充评审过。"""

    def test_three_states_are_distinct(self) -> None:
        events = [
            review_event(1, "drawing", "DRW-0001", 1, "pass"),
            waiver_event(2, "ac", "AC-134", 28),
        ]
        fold = fold_review_states(events)
        self.assertEqual(fold["drawing/DRW-0001@1"]["state"], REVIEWED)
        self.assertEqual(fold["ac/AC-134@28"]["state"], WAIVED)
        self.assertEqual(
            review_state(events, object_kind="drawing", object_id="DRW-0002", revision=1),
            UNRECORDED,
        )
        self.assertEqual(set(REVIEW_STATES), {REVIEWED, WAIVED, UNRECORDED})
        self.assertEqual(len(set(REVIEW_STATES)), 3)
        self.assertNotEqual(REVIEWED, WAIVED)

    def test_waiver_wins_over_a_passing_review(self) -> None:
        events = [
            review_event(1, "ac", "AC-134", 28, "pass"),
            waiver_event(2, "ac", "AC-134", 28),
        ]
        entry = fold_review_states(events)["ac/AC-134@28"]
        self.assertEqual(entry["state"], WAIVED, "豁免放行不得被读成评审过")
        self.assertEqual(len(entry["reviews"]), 1, "评审事件本身仍可读，但不改状态")
        self.assertEqual(entry["waivers"][0]["expires_at"], EXPIRES)
        self.assertEqual(entry["waivers"][0]["authorization"], AUTHORIZATION)

    def test_non_passing_review_is_not_a_release(self) -> None:
        for verdict in ("fail", "pass-with-notes"):
            with self.subTest(verdict=verdict):
                events = [review_event(1, "drawing", "DRW-0001", 1, verdict)]
                self.assertEqual(
                    review_state(events, object_kind="drawing", object_id="DRW-0001",
                                 revision=1),
                    UNRECORDED,
                )

    def test_revision_is_part_of_the_identity(self) -> None:
        events = [waiver_event(1, "prd", "PRD-0001", 28)]
        self.assertEqual(
            review_state(events, object_kind="prd", object_id="PRD-0001", revision=28),
            WAIVED,
        )
        self.assertEqual(
            review_state(events, object_kind="prd", object_id="PRD-0001", revision=29),
            UNRECORDED,
            "上一版的豁免不得顺延到下一版",
        )


class ResignEventShapeTest(unittest.TestCase):
    """``prd.resigned``：前后两条签名都要可核，摘要没变不算重签。"""

    def test_valid_resign_payload(self) -> None:
        validate_payload(PRD_RESIGNED, resign_payload())

    def test_superseded_must_differ_from_the_new_digest(self) -> None:
        with self.assertRaises(PayloadSchemaError) as caught:
            validate_payload(
                PRD_RESIGNED,
                resign_payload(superseded={"digest": "b" * 64, "at": AT}),
            )
        self.assertIn("不算重签", str(caught.exception))

    def test_superseded_must_carry_digest_and_at(self) -> None:
        for broken in ({"digest": "c" * 64}, {"at": AT}, "not-an-object"):
            with self.subTest(superseded=broken):
                with self.assertRaises(PayloadSchemaError):
                    validate_payload(PRD_RESIGNED, resign_payload(superseded=broken))

    def test_signer_and_validator_are_two_fields(self) -> None:
        with self.assertRaises(PayloadSchemaError):
            validate_payload(PRD_RESIGNED, resign_payload(confirmed_by="codist.prd"))
        with self.assertRaises(PayloadSchemaError):
            validate_payload(PRD_RESIGNED, resign_payload(validator="not-a-module"))
        with self.assertRaises(PayloadSchemaError):
            validate_payload(PRD_RESIGNED, resign_payload(confirmed_by="operator"))
        validate_payload(
            PRD_RESIGNED,
            resign_payload(confirmed_by="operator", authorization=AUTHORIZATION),
        )


class PayloadReportTest(unittest.TestCase):
    """断言 5：``--schema`` 也要过 payload 形状（封套过了不等于 payload 可核）。"""

    def test_registered_type_with_a_bad_payload_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp))
            ledger.record_waiver(fact_payload(), actor=SUPERVISOR, at=AT)
            events = ledger.events()
            # 前提：封套本身是合法的（11 字段、类型在闭集、hash 可复算）。
            self.assertEqual(envelope_report(events)["event_count"], 1)
            broken = copy.deepcopy(events)
            del broken[0]["payload"]["expires_at"]
            with self.assertRaises(EnvelopeError) as caught:
                payload_report(broken)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self.assertIn("expires_at", caught.exception.detail)
            self.assertEqual(payload_report(events), 1)

    def test_unknown_type_is_refused_by_the_payload_gate(self) -> None:
        event = waiver_event(1, "ac", "AC-134", 28)
        event["type"] = "review.waiver"
        with self.assertRaises(EnvelopeError) as caught:
            payload_report([event])
        self.assertIn("没有登记 payload 形状", caught.exception.detail)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
