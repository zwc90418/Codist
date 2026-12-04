"""REQ-98 / AC-119：三档 × 四个阻塞点；已完工图纸豁免、重开后恢复、复验债务。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_impact
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.registration_support import fixture_append


def codes(findings):
    return support.codes(findings)


MINOR_AFFECTED = {"components": [], "modules": ["arch_impact"],
                  "milestones": ["M4"], "drawings": ["DRW-0009"]}


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.append_prd(self.root, 19)
        support.append_arch(self.root, support.arch_block(revision=4))
        self.events = support.events(self.root)
        self.value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def hold(self, point, **kwargs):
        return arch_impact.check_hold(
            self.root, point, events=self.events, arch_id="ARCH-0001",
            arch_rev=4, prd_rev=19, **kwargs,
        )

    def test_none_never_blocks(self) -> None:
        support.write_impact(self.root, level="none", arch_rev=4)
        for point in arch_impact.POINTS:
            with self.subTest(point=point):
                self.assertEqual(self.hold(point, milestone="M4", drawing_id="DRW-0009",
                                           modules=["arch_impact"], task="DRW-0009/T01"), [])

    def test_minor_blocks_only_the_affected_set(self) -> None:
        support.write_impact(self.root, level="minor", arch_rev=4,
                             affected=MINOR_AFFECTED)
        # 里程碑确认是对新对的合法响应：minor 不再在这里自锁。
        self.assertEqual(self.hold("milestone_confirm"), [])
        # 收口：只挡受影响的那个里程碑。
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("milestone_close", milestone="M4")))
        self.assertEqual(self.hold("milestone_close", milestone="M5"), [])
        # 图纸注册：点名受影响 / 引用受影响模块才挡。
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("drawing_register",
                                                       drawing_id="DRW-0009")))
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("drawing_register",
                                                       drawing_id="DRW-0014",
                                                       modules=["arch_impact"])))
        self.assertEqual(self.hold("drawing_register", drawing_id="DRW-0001",
                                   modules=["plan_model"]), [])
        # 派工请求：目标受影响才挡。
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("dispatch_request",
                                                       drawing_id="DRW-0009")))
        self.assertEqual(self.hold("dispatch_request", drawing_id="DRW-0001"), [])

    def test_major_blocks_all_four_points(self) -> None:
        support.write_impact(self.root, level="major", arch_rev=4,
                             affected={"components": [], "modules": [],
                                       "milestones": [], "drawings": []})
        for point in arch_impact.POINTS:
            with self.subTest(point=point):
                self.assertIn("E_IMPACT_HOLD", codes(self.hold(
                    point, milestone="M4", drawing_id="DRW-0001", modules=[],
                    task="DRW-0001/T01")))

    def test_closed_drawing_is_exempt_and_reopened_restores(self) -> None:
        support.write_impact(self.root, level="major", arch_rev=4)
        Ledger(self.root).append(
            "drawing.closed", {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": "DRW-0009"},
            {"drawing_id": "DRW-0009", "revision": 1, "drawing_hash": "a" * 64,
             "reason": "夹具：已收口", "capability_ref": "op@fixture#close",
             "scope": [], "handover": []})
        events = support.events(self.root)
        self.assertEqual(arch_impact.closed_drawings(events), {"DRW-0009"})
        self.assertEqual(arch_impact.check_hold(
            self.root, "drawing_register", events=events, arch_id="ARCH-0001",
            arch_rev=4, prd_rev=19, drawing_id="DRW-0009", drawing_closed=True), [])
        Ledger(self.root).append(
            "drawing.reopened", {"role": "supervisor", "id": "codist.dispatch"},
            {"kind": "drawing", "id": "DRW-0009"},
            {"drawing_id": "DRW-0009", "revision": 1, "reason": "夹具：重开",
             "approved_by": "operator", "capability_ref": "op@fixture#reopen",
             "scope": []})
        events = support.events(self.root)
        self.assertEqual(arch_impact.closed_drawings(events), set())
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "drawing_register", events=events, arch_id="ARCH-0001",
            arch_rev=4, prd_rev=19, drawing_id="DRW-0009", drawing_closed=False)))

    def test_missing_record_blocks_as_major(self) -> None:
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("milestone_confirm")))

    def test_legacy_ledger_is_not_judged(self) -> None:
        other = Path(self.tmp.name) / "legacy"
        other.mkdir()
        support.append_legacy_arch(other, support.arch_block(schema="codist/arch@2",
                                                             revision=3))
        self.assertEqual(arch_impact.adoption_seq(support.events(other)), None)
        self.assertEqual(arch_impact.check_hold(other, "milestone_confirm",
                                                events=support.events(other)), [])

    def test_reverify_debt_is_required_for_exempted_drawings(self) -> None:
        support.write_impact(self.root, level="major", arch_rev=4,
                             affected={"components": [], "modules": ["arch_impact"],
                                       "milestones": ["M4"], "drawings": []})
        record, _ = arch_impact.latest_record(self.root, self.value)
        drawings = {"DRW-0009": ["arch_impact"]}
        exempted = arch_impact.exempted_drawings(record, drawings, {"DRW-0009"})
        self.assertEqual(exempted, ["DRW-0009"])
        found = arch_impact.debt_findings(self.root, exempted=exempted,
                                         drawings=drawings, record=record)
        self.assertIn("E_IMPACT_DEBT_MISSING", codes(found))
        support.write_debt(self.root, [{
            "drawing_id": "DRW-0009", "revision": 1, "owner": "supervisor",
            "due": "2026-12-31", "reason": "ARCH rev4 影响，已完工豁免，M5 复验",
        }])
        self.assertEqual(arch_impact.debt_findings(
            self.root, exempted=exempted, drawings=drawings, record=record), [])


class UpgradedDrawingTest(unittest.TestCase):
    """升版时沿用旧 pin：生效点豁免不能靠"同图的旧 revision"，hold 必须看**当前对**。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.append_prd(self.root, 19, digest="a" * 64)
        support.write_prd_registry(self.root)
        support.append_arch(self.root, support.arch_block(revision=4))
        next_arch = support.arch_block(revision=5)
        next_arch["components"][0]["rejects"] = ["禁止新增 I/O"]
        support.append_arch(self.root, next_arch)
        support.write_impact(self.root, level="minor", arch_rev=4,
                             affected={"components": [], "modules": ["arch_impact"],
                                       "milestones": ["M4"], "drawings": []},
                             bootstrap=True)
        support.write_impact(self.root, level="major", arch_rev=5)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def block(self, revision: int = 2) -> dict:
        rev4 = [event["payload"]["arch_hash"] for event in support.events(self.root)
                if event["type"] == "arch.registered"
                and event["payload"].get("revision") == 4][0]
        return {
            "schema": "codist/drawing@7",
            "drawing_id": "DRW-0001",
            "revision": revision,
            "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 4, "hash": rev4},
                "layers": [{"id": "domain"}],
                "modules": [{"id": "core_rule", "component": "core", "layer": "domain"}],
            },
        }

    def test_old_pin_on_a_new_revision_still_hits_the_current_hold(self) -> None:
        from codist.drawing_arch_pin import check_arch_pin, check_impact_gate

        block = self.block()
        findings: list[dict[str, str]] = []
        check_arch_pin(block, findings, self.root, events=support.events(self.root))
        check_impact_gate(block, findings, self.root, events=support.events(self.root))
        codes = support.codes(findings)
        self.assertIn("E_ARCH_STALE", codes)       # 内容变了 + 本图在生效点之后
        self.assertIn("E_IMPACT_HOLD", codes)      # 当前对 (19,5) 是 major

    def test_registered_replay_is_not_gated(self) -> None:
        from codist.ledger_store import Ledger
        from codist.drawing_arch_pin import check_impact_gate

        block = self.block(revision=1)
        fixture_append(Ledger(self.root),
            "drawing.validated", {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": "DRW-0001", "rev": 1},
            {
                "drawing_id": "DRW-0001", "revision": 1,
                "drawing_hash": __import__("codist.drawing_schema", fromlist=["drawing_hash"])
                .drawing_hash(block),
                "json_hash": "0" * 64,
                "prd": {"id": "PRD-0001", "rev": 19, "hash": "a" * 64},
                "task_ids": [],
            },
        )
        findings: list[dict[str, str]] = []
        check_impact_gate(block, findings, self.root, events=support.events(self.root))
        self.assertNotIn("E_IMPACT_HOLD", support.codes(findings))
        self.assertNotIn("E_PLACEHOLDER_MISSING", support.codes(findings))


class GateMutationTest(unittest.TestCase):
    def test_removing_hold_check_removes_the_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.append_prd(root, 19)
            support.append_arch(root, support.arch_block(revision=4))
            events = support.events(root)
            support.write_impact(root, level="major", arch_rev=4)
            self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
                root, "milestone_confirm", events=events, prd_rev=19,
                arch_id="ARCH-0001", arch_rev=4)))
            with mock.patch.object(arch_impact, "level_state",
                                   lambda *_a, **_k: {"level": "none", "record": None,
                                                      "bootstrap": False, "missing": False,
                                                      "findings": []}):
                self.assertNotIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
                    root, "milestone_confirm", events=events, prd_rev=19,
                    arch_id="ARCH-0001", arch_rev=4)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
