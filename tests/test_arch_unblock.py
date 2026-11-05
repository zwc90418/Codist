"""REQ-98 / AC-120：四条解除通道；独立任务只放行自身、不清除全局 hold；越权通道拒绝。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_impact

from tests import design_chain_support as support

NOW = "2026-11-06T00:00:00+08:00"


def codes(findings):
    return support.codes(findings)


class ChannelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        support.write_prd_history(self.root, revisions=(19,))
        support.append_arch(self.root, support.arch_block(revision=4))
        support.write_impact(self.root, level="major", arch_rev=4)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def channels(self, held=None):
        return {item["id"]: item for item in arch_impact.channel_states(
            self.root, support.events(self.root), now=NOW, held=held)}

    def test_no_channel_is_available_while_major(self) -> None:
        states = self.channels()
        self.assertFalse(states["①"]["available"])
        self.assertFalse(states["②"]["available"])
        self.assertFalse(states["③"]["available"])
        self.assertFalse(states["④"]["available"])

    def test_channel_one_new_prd_and_new_arch(self) -> None:
        support.append_prd(self.root, 20, digest="b" * 64)
        support.append_arch(self.root, support.arch_block(revision=5))
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=5)
        states = self.channels(held={"prd_rev": 19, "arch_rev": 4})
        self.assertTrue(states["①"]["available"], states)
        self.assertEqual(arch_impact.check_hold(
            self.root, "milestone_confirm", events=support.events(self.root),
            prd_rev=20, arch_id="ARCH-0001", arch_rev=5), [])

    def test_channel_two_prd_revert(self) -> None:
        support.write_prd_history(self.root, revisions=(19, 20))
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=4, revert_of=19)
        states = self.channels()
        self.assertTrue(states["②"]["available"], states)
        self.assertEqual(arch_impact.check_hold(
            self.root, "milestone_confirm", events=support.events(self.root),
            prd_rev=20, arch_id="ARCH-0001", arch_rev=4), [])

    def test_channel_two_requires_the_same_content(self) -> None:
        support.write_prd_history(self.root, revisions=(19, 20), different_at=20)
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=4, revert_of=19)
        states = self.channels()
        self.assertFalse(states["②"]["available"], states)
        value = arch_impact.pair("PRD-0001", 20, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, support.events(self.root), value)
        self.assertIn("E_IMPACT_SHAPE", support.codes(state.get("problems") or []))

    def test_channel_two_rejects_a_fake_body(self) -> None:
        """正文的 revision 与注册 hash 对不上：伪回滚不能解除 hold。"""
        support.write_prd_history(self.root, revisions=(19, 20))
        artifact = self.root / "prd" / "PRD-0001.rev19.json"
        data = json.loads(artifact.read_text(encoding="utf-8"))
        data["machine"]["revision"] = 999          # 正文自报的 revision 被改
        artifact.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=4, revert_of=19)
        self.assertFalse(self.channels()["②"]["available"])

    def test_channel_two_requires_the_record_to_bind_the_latest_prd(self) -> None:
        support.write_prd_history(self.root, revisions=(18, 19, 20))
        support.write_impact(self.root, level="none", prd_rev=19, arch_rev=4, revert_of=18)
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, support.events(self.root), value)
        self.assertIn("E_IMPACT_SHAPE", support.codes(state.get("problems") or []))

    def test_revert_with_major_level_is_a_contradiction(self) -> None:
        support.write_prd_history(self.root, revisions=(19, 20))
        support.write_impact(self.root, level="major", prd_rev=20, arch_rev=4, revert_of=19,
                             affected={"components": [], "modules": [],
                                       "milestones": [], "drawings": []})
        value = arch_impact.pair("PRD-0001", 20, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, support.events(self.root), value)
        self.assertEqual(state["level"], "major")
        self.assertIn("E_IMPACT_SHAPE",
                      support.codes(state.get("problems") or []))

    def test_channel_three_reversion_of_prd_only(self) -> None:
        support.append_prd(self.root, 20, digest="b" * 64)
        support.write_impact(self.root, level="minor", prd_rev=20, arch_rev=4,
                             affected={"milestones": ["M4"], "modules": ["arch_impact"]})
        states = self.channels(held={"prd_rev": 19, "arch_rev": 4})
        self.assertTrue(states["③"]["available"], states)
        self.assertEqual(arch_impact.check_hold(
            self.root, "drawing_register", events=support.events(self.root),
            prd_rev=20, arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0001"), [])

    def test_channel_four_independent_task_only_opens_itself(self) -> None:
        support.write_grant(self.root, task="DRW-0009/T01", drawings=["DRW-0009"])
        states = self.channels()
        self.assertTrue(states["④"]["available"], states)
        events = support.events(self.root)
        self.assertEqual(arch_impact.check_hold(
            self.root, "drawing_register", events=events, prd_rev=19,
            arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009",
            task="DRW-0009/T01", now=NOW), [])
        # 别的图仍然被挡：授权不清除全局 hold。
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "drawing_register", events=events, prd_rev=19,
            arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0001",
            task="DRW-0001/T01", now=NOW)))
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "milestone_confirm", events=events, prd_rev=19,
            arch_id="ARCH-0001", arch_rev=4, now=NOW)))

    def test_expired_grant_does_not_unblock(self) -> None:
        support.write_grant(self.root, expires_at="2026-11-05T00:00:00+08:00")
        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual(grants, [])
        self.assertIn("E_IMPACT_GRANT_EXPIRED", codes(findings))
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "drawing_register", events=support.events(self.root),
            prd_rev=19, arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009", now=NOW)))

    def test_incomplete_grant_is_rejected(self) -> None:
        support.write_grant(self.root, capability_ref="")
        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual(grants, [])
        self.assertIn("E_IMPACT_GRANT_SHAPE", codes(findings))

    def test_revert_of_an_unregistered_revision_is_refused(self) -> None:
        support.write_prd_history(self.root, revisions=(19, 20))
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=4, revert_of=17)
        value = arch_impact.pair("PRD-0001", 20, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, support.events(self.root), value)
        self.assertEqual(state["level"], "major")
        self.assertIn("E_IMPACT_SHAPE", support.codes(state.get("problems") or []))

    def test_grant_for_one_task_does_not_allow_another(self) -> None:
        """授权 ``DRW-0009/T01`` 不能顺手放行同图的 ``DRW-0009/T02``。"""
        support.write_grant(self.root, task="DRW-0009/T01", drawings=["DRW-0009"])
        events = support.events(self.root)
        self.assertEqual(arch_impact.check_hold(
            self.root, "dispatch_request", events=events, prd_rev=19,
            arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009",
            task="DRW-0009/T01", now=NOW), [])
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "dispatch_request", events=events, prd_rev=19,
            arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009",
            task="DRW-0009/T02", now=NOW)))

    def test_unqualified_task_target_is_fail_closed(self) -> None:
        """``T03`` 这种写法定位不到图：minor 下不能证明"不受影响"，按挡住处理。"""
        support.write_impact(self.root, level="minor", arch_rev=4, revision=2,
                             affected={"components": [], "modules": ["arch_impact"],
                                       "milestones": ["M4"], "drawings": ["DRW-0009"]})
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            self.root, "dispatch_request", events=support.events(self.root),
            prd_rev=19, arch_id="ARCH-0001", arch_rev=4, task="T03")))

    def test_grant_needs_a_clock_and_is_unusable_without_one(self) -> None:
        support.write_grant(self.root)
        grants, findings = arch_impact.active_grants(self.root, None)
        self.assertEqual(grants, [])
        self.assertIn("E_IMPACT_GRANT_SHAPE", codes(findings))


class UnblockMutationTest(unittest.TestCase):
    def test_removing_grant_lookup_removes_the_unblock(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            support.append_prd(root, 19, digest="a" * 64)
            support.append_arch(root, support.arch_block(revision=4))
            support.write_impact(root, level="major", arch_rev=4)
            support.write_grant(root, drawings=["DRW-0009"])
            events = support.events(root)
            self.assertEqual(arch_impact.check_hold(
                root, "drawing_register", events=events, prd_rev=19,
                arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009", now=NOW), [])
            original = arch_impact.grant_allows
            try:
                arch_impact.grant_allows = lambda *_a, **_k: None
                self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
                    root, "drawing_register", events=events, prd_rev=19,
                    arch_id="ARCH-0001", arch_rev=4, drawing_id="DRW-0009", now=NOW)))
            finally:
                arch_impact.grant_allows = original


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
