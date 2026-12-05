"""AC-05：越权拒绝必须留痕（``capability.denied``）。

反例（worker 试图追加 ``prd.registered``）必须同时满足：
① 调用方仍然拿到 ``E_CAPABILITY``（拒绝不因留痕而放松）；
② 账本多出**恰好一条** ``capability.denied``，且 payload 点名被尝试的类型与角色；
③ 账本链仍然自洽（``verify --full`` 退 0），seq 连续。
"""

from __future__ import annotations

import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from codist.ledger_core import CapabilityError
from codist.ledger_store import Ledger

ROOT = Path(__file__).resolve().parents[1]


def make_root(temporary: str) -> Path:
    root = Path(temporary) / "repo"
    (root / "ledger").mkdir(parents=True, exist_ok=True)
    (root / "ledger" / "current.jsonl").write_bytes(b"")
    return root


class CapabilityDeniedTest(unittest.TestCase):
    def test_worker_denied_prd_registered_is_recorded(self) -> None:
        with TemporaryDirectory() as temporary:
            root = make_root(temporary)
            ledger = Ledger(root)
            before = ledger.verified_events()
            with self.assertRaises(CapabilityError):
                ledger.append(
                    "prd.registered",
                    {"role": "worker", "id": "worker-1"},
                    {"kind": "prd", "id": "PRD-0001"},
                    {"prd_id": "PRD-0001"},
                )
            events = ledger.verified_events()
            self.assertEqual(len(events), len(before) + 1)
            denial = events[-1]
            self.assertEqual(denial["type"], "capability.denied")
            self.assertEqual(denial["actor"]["role"], "validator")
            self.assertEqual(denial["payload"]["attempted_type"], "prd.registered")
            self.assertEqual(denial["payload"]["actor_role"], "worker")
            self.assertEqual(denial["payload"]["actor_id"], "worker-1")
            self.assertEqual(denial["seq"], events[-2]["seq"] + 1 if len(events) > 1 else 1)

    def test_unregistered_event_type_is_recorded(self) -> None:
        with TemporaryDirectory() as temporary:
            root = make_root(temporary)
            ledger = Ledger(root)
            with self.assertRaises(CapabilityError):
                ledger.append(
                    "prd.invented",
                    {"role": "validator", "id": "codist.prd"},
                    {"kind": "prd", "id": "PRD-0001"},
                    {},
                )
            denial = ledger.verified_events()[-1]
            self.assertEqual(denial["type"], "capability.denied")
            self.assertEqual(denial["payload"]["attempted_type"], "prd.invented")
            self.assertEqual(denial["payload"]["reason"], "unregistered event type")

    def test_allowed_append_writes_no_denial(self) -> None:
        with TemporaryDirectory() as temporary:
            root = make_root(temporary)
            ledger = Ledger(root)
            ledger.append(
                "capability.denied",
                {"role": "validator", "id": "codist.ledger"},
                {"kind": "system", "id": "probe"},
                {"attempted_type": "x", "actor_role": "worker", "actor_id": "w", "reason": "probe"},
            )
            types = [event["type"] for event in ledger.verified_events()]
            self.assertEqual(types.count("capability.denied"), 1)

    def test_denial_payload_does_not_carry_values(self) -> None:
        """留痕只写类型/角色/id，不写被拒绝的 payload 内容。"""
        with TemporaryDirectory() as temporary:
            root = make_root(temporary)
            ledger = Ledger(root)
            secret = "AC05_SHOULD_NOT_APPEAR"
            with self.assertRaises(CapabilityError):
                ledger.append(
                    "prd.registered",
                    {"role": "worker", "id": "worker-1"},
                    {"kind": "prd", "id": "PRD-0001"},
                    {"prd_id": "PRD-0001", "note": secret},
                )
            denial = ledger.verified_events()[-1]
            self.assertNotIn(secret, str(denial["payload"]))
            self.assertFalse(copy.deepcopy(denial["payload"]).get("note"))


class ImpersonationTest(unittest.TestCase):
    """F-04 的负例：``capability.denied`` 只能由 validator 写。

    留痕的写者只能是工具自身；发起角色（worker）直接写这条事件就是冒充写者，
    必须被 ``E_CAPABILITY`` 拒绝——否则任何被拒者都能伪造自己的留痕。
    """

    def test_initiator_cannot_forge_the_denial(self) -> None:
        with TemporaryDirectory() as temporary:
            root = make_root(temporary)
            ledger = Ledger(root)
            with self.assertRaises(CapabilityError) as caught:
                ledger.append(
                    "capability.denied",
                    {"role": "worker", "id": "worker-1"},
                    {"kind": "system", "id": "probe"},
                    {"attempted_type": "prd.registered", "actor_role": "worker",
                     "actor_id": "worker-1", "reason": "forged"},
                )
            self.assertEqual(caught.exception.code, "E_CAPABILITY")
            denials = [event for event in ledger.verified_events()
                       if event["type"] == "capability.denied"]
            self.assertEqual(len(denials), 1)
            self.assertEqual(denials[0]["actor"], {"role": "validator", "id": "codist.ledger"})
            self.assertEqual(denials[0]["payload"]["attempted_type"], "capability.denied")
            self.assertEqual(denials[0]["payload"]["actor_role"], "worker")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
