"""PRE-M6 / W1：minor 在里程碑确认点不再自锁；受影响里程碑改由收口挡。

主场景（回归）：

- ``minor`` + ``affected.milestones`` 非空时，``milestones confirm`` 必须退 0；
- 同一状态带受影响里程碑去 ``closure confirm --milestone`` 必须退 2，首行
  ``E_IMPACT_HOLD``；
- ``impact status`` 的通道可用性与 ``check_hold`` 同源：通道「可用」必须真的放行它
  负责的那一项，通道「不可用」不能偷偷放行。

四条通道各有一组正/反例：① 新 PRD+新 ARCH、② PRD 回滚、③ 单边再升版（含 ARCH
回滚；REQ-98 的原文是「再升版后判定非 major」）、④ operator 授权。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist import arch_impact, closure, milestones
from codist.canonical import content_hash, prd_hash

from tests import design_chain_support as support

NOW = "2026-11-07T00:00:00+08:00"
MINOR = {"components": [], "modules": [], "milestones": ["M1"], "drawings": []}
MAJOR = {"components": [], "modules": [], "milestones": [], "drawings": []}


def codes(findings):
    return support.codes(findings)


class HoldBase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.prd = support.write_prd_doc(self.root)
        self.digest = prd_hash(self.prd)
        self.arch = dict(
            support.arch_block(revision=4),
            prd={"id": "PRD-0001", "rev": 19, "hash": self.digest},
        )
        self.installed = support.append_arch(self.root, self.arch)
        support.append_prd(self.root, 19, digest=self.digest)

    def events(self):
        return support.events(self.root)

    def hold(self, point, **kwargs):
        return arch_impact.check_hold(
            self.root, point, events=self.events(), now=NOW, **kwargs
        )

    def channels(self, root: Path | None = None):
        document = arch_impact.status(root or self.root, now=NOW)
        return {item["id"]: item for item in document["channels"]}

    def assert_channel_point_consistent(self, root: Path, channel: str, point: str,
                                        **kwargs) -> None:
        """status 说通道可用 → 它负责的点必须放行；这是同源的机器证据。"""
        states = self.channels(root)
        self.assertTrue(states[channel]["available"], states[channel])
        self.assertEqual(
            arch_impact.check_hold(root, point, events=support.events(root), now=NOW,
                                   **kwargs),
            [],
            f"status 说 {channel} 可用，但 {point} 仍被 check_hold 挡住",
        )


class MainScenarioTest(HoldBase):
    def draft_plan(self) -> None:
        block = support.milestones_block(
            {"id": "ARCH-0001", "rev": 4, "hash": self.installed["digest"]},
            {"hash": self.digest},
        )
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(
            support.milestones_markdown(block), encoding="utf-8", newline="\n"
        )
        support.write_placeholder(
            self.root, kind="milestones", artifact_id="MILESTONES", revision=1,
            digest=content_hash(milestones.plan_document(block)),
        )

    def test_minor_with_affected_milestone_confirms_but_cannot_close(self) -> None:
        support.write_impact(self.root, level="minor", prd_rev=19, arch_rev=4,
                             affected=MINOR)
        # 同源：这一对没有任何通道可用，确认与收口按基础规则分开判。
        self.assertFalse(any(item["available"] for item in self.channels().values()))
        self.assertEqual(self.hold("milestone_confirm", prd_rev=19, arch_rev=4), [])
        self.assertIn("E_IMPACT_HOLD",
                      codes(self.hold("milestone_close", milestone="M1")))
        self.assertEqual(self.hold("milestone_close", milestone="M2"), [])

        self.draft_plan()
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = milestones.main(["confirm", "--root", str(self.root)])
        self.assertEqual(code, 0, stdout.getvalue())

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            close_code = closure.main(
                ["confirm", "--milestone", "M1", "--root", str(self.root)]
            )
        self.assertEqual(close_code, 2)
        self.assertTrue(stderr.getvalue().splitlines()[0].startswith("E_IMPACT_HOLD"),
                        stderr.getvalue())


class ChannelOneTest(HoldBase):
    """① 新 PRD + 新 ARCH：只解除里程碑确认，受影响项仍由收口/图纸门挡。"""

    def add_new_pair(self, level: str) -> None:
        support.append_prd(self.root, 20, digest="b" * 64)
        support.append_arch(self.root, dict(
            support.arch_block(revision=5),
            prd={"id": "PRD-0001", "rev": 20, "hash": "b" * 64},
        ))
        support.write_impact(self.root, level=level, prd_rev=20, arch_rev=5,
                             affected=MINOR if level == "minor" else MAJOR)

    def test_channel_one_is_available_and_opens_confirmation_only(self) -> None:
        self.add_new_pair("minor")
        self.assert_channel_point_consistent(self.root, "①", "milestone_confirm")
        states = self.channels()
        self.assertFalse(states["③"]["available"], states)
        self.assertIn("E_IMPACT_HOLD",
                      codes(self.hold("milestone_close", milestone="M1")))

    def test_channel_one_is_unavailable_for_major(self) -> None:
        self.add_new_pair("major")
        self.assertFalse(self.channels()["①"]["available"])
        self.assertIn("E_IMPACT_HOLD", codes(self.hold("milestone_confirm")))


class ChannelTwoTest(HoldBase):
    """② PRD 回滚：``revert_of`` 可核验才可用；可用时四个点全放行。"""

    def revert_root(self, *, different: bool) -> Path:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        support.write_prd_history(root, revisions=(18, 19),
                                  different_at=18 if different else None)
        support.append_arch(root, support.arch_block(revision=4))
        support.write_impact(root, level="minor", prd_rev=19, arch_rev=4,
                             affected=MINOR, revert_of=18)
        return root

    def test_channel_two_is_available_and_opens_the_hold(self) -> None:
        root = self.revert_root(different=False)
        state = arch_impact.level_state(
            root, support.events(root), arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        )
        self.assertEqual(state["level"], "minor", state.get("problems"))
        self.assert_channel_point_consistent(
            root, "②", "milestone_close", milestone="M1"
        )

    def test_channel_two_is_unavailable_when_the_content_did_not_return(self) -> None:
        root = self.revert_root(different=True)
        self.assertFalse(self.channels(root)["②"]["available"])
        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
            root, "milestone_close", events=support.events(root), now=NOW,
            milestone="M1",
        )))

    def _corrupt_record(self, root: Path, mutate) -> None:
        path = next((root / arch_impact.DIR).glob("*.json"))
        data = json.loads(path.read_text(encoding="utf-8"))
        mutate(data)
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8", newline="\n",
        )

    def test_channel_two_requires_a_fully_valid_record(self) -> None:
        """回滚内容对、但记录形状/证据坏了：记录已被降为 major，②不得替它放行。"""
        cases = {
            "bad diff_sha256": lambda record: record["evidence"].__setitem__(
                "diff_sha256", "0" * 64),
            "empty decided_by": lambda record: record.__setitem__("decided_by", ""),
        }
        points = {
            "milestone_confirm": {},
            "milestone_close": {"milestone": "M1"},
            "drawing_register": {"drawing_id": "DRW-0009", "modules": []},
            "dispatch_request": {"drawing_id": "DRW-0009", "modules": [],
                                 "task": "DRW-0009/T01"},
        }
        for label, mutate in cases.items():
            with self.subTest(case=label):
                root = self.revert_root(different=False)
                self._corrupt_record(root, mutate)
                value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
                state = arch_impact.level_state(root, support.events(root), value)
                self.assertEqual(state["level"], "major", state.get("problems"))
                self.assertFalse(self.channels(root)["②"]["available"])
                for point, kwargs in points.items():
                    with self.subTest(case=label, point=point):
                        self.assertIn("E_IMPACT_HOLD", codes(arch_impact.check_hold(
                            root, point, events=support.events(root), now=NOW,
                            **kwargs,
                        )))


class ChannelThreeTest(HoldBase):
    """③ 单边再升版（REQ-98）：PRD 再升版或 ARCH 回滚成新 revision，判定非 major 即放行。"""

    def test_channel_three_is_available_for_an_arch_rollback(self) -> None:
        """ARCH 回滚 = 新 revision + rollback_of；PRD 不动也能解除。"""
        support.append_arch(self.root, dict(
            support.arch_block(revision=5),
            prd={"id": "PRD-0001", "rev": 19, "hash": self.digest},
            rollback_of=4,
        ))
        support.write_impact(self.root, level="minor", prd_rev=19, arch_rev=5,
                             affected=MINOR)
        states = self.channels()
        self.assertTrue(states["③"]["available"], states)
        self.assertFalse(states["①"]["available"], states)
        self.assert_channel_point_consistent(
            self.root, "③", "milestone_close", milestone="M1"
        )

    def test_channel_three_is_unavailable_when_both_sides_are_new(self) -> None:
        support.append_prd(self.root, 20, digest="b" * 64)
        support.append_arch(self.root, dict(
            support.arch_block(revision=5),
            prd={"id": "PRD-0001", "rev": 20, "hash": "b" * 64},
        ))
        support.write_impact(self.root, level="minor", prd_rev=20, arch_rev=5,
                             affected=MINOR)
        self.assertFalse(self.channels()["③"]["available"])
        self.assertIn("E_IMPACT_HOLD",
                      codes(self.hold("milestone_close", milestone="M1")))

    def test_channel_three_uses_the_previous_registered_pair(self) -> None:
        """参照是上一份记录绑的对 (20,5)，不是自举对 (19,4)：单边 PRD 升到 21 仍是③。"""
        support.append_prd(self.root, 20, digest="b" * 64)
        support.append_arch(self.root, dict(
            support.arch_block(revision=5),
            prd={"id": "PRD-0001", "rev": 20, "hash": "b" * 64},
        ))
        support.write_impact(self.root, level="minor", prd_rev=20, arch_rev=5,
                             affected=MINOR)
        support.append_prd(self.root, 21, digest="c" * 64)
        support.write_impact(self.root, level="minor", prd_rev=21, arch_rev=5,
                             affected=MINOR)
        states = self.channels()
        self.assertTrue(states["③"]["available"], states)
        self.assertFalse(states["①"]["available"], states)
        self.assert_channel_point_consistent(
            self.root, "③", "milestone_close", milestone="M1"
        )


class ChannelFourTest(HoldBase):
    """④ operator 授权：只放行授权 scope，且过期即不可用。"""

    def test_grant_opens_only_the_authorized_milestone(self) -> None:
        affected = {"components": [], "modules": [], "milestones": ["M1", "M9"],
                    "drawings": []}
        support.write_impact(self.root, level="minor", prd_rev=19, arch_rev=4,
                             affected=affected)
        support.write_grant(self.root, task="M1/T01", drawings=[], milestones=["M1"])
        self.assert_channel_point_consistent(
            self.root, "④", "milestone_close", milestone="M1"
        )
        self.assertIn("E_IMPACT_HOLD",
                      codes(self.hold("milestone_close", milestone="M9")))

    def test_expired_grant_is_unavailable(self) -> None:
        support.write_impact(self.root, level="minor", prd_rev=19, arch_rev=4,
                             affected=MINOR)
        support.write_grant(self.root, task="M1/T01", drawings=[], milestones=["M1"],
                            expires_at="2026-11-06T00:00:00+08:00")
        self.assertFalse(self.channels()["④"]["available"])
        self.assertIn("E_IMPACT_HOLD",
                      codes(self.hold("milestone_close", milestone="M1")))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
