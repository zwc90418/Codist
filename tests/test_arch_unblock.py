"""REQ-98 / AC-120：四条解除通道；独立任务只放行自身、不清除全局 hold；越权通道拒绝。"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from codist import arch_impact, closure, drawing, impact

from tests import design_chain_support as support
from tests.support import ROOT
from tests.test_m5b_checks import _at7_block_of, _clean_at7_root, _rewrite_at7

NOW = "2026-11-06T00:00:00+08:00"
EXPIRED = "2027-01-01T00:00:00+08:00"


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
        history = support.write_prd_history(self.root, revisions=(19, 20), different_at=20)
        support.append_arch(self.root, support.arch_block(
            revision=5, prd={"id": "PRD-0001", "rev": 20, "hash": support.prd_hash(history)},
        ))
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
        support.write_impact(self.root, level="none", prd_rev=20, arch_rev=4, revert_of=19)
        artifact = self.root / "prd" / "PRD-0001.rev19.json"
        data = json.loads(artifact.read_text(encoding="utf-8"))
        data["machine"]["revision"] = 999          # 正文自报的 revision 被改
        artifact.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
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
        support.write_prd_history(self.root, revisions=(19, 20), different_at=20)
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


def _closure_data(milestone: str = "M4") -> dict:
    """``closure check`` 的最小可序列化数据；本组测试只验证影响面 hold 的接线。"""
    return {
        "milestone": milestone,
        "findings": [],
        "gaps": [],
        "entries": [],
        "digest": "0" * 64,
        "content_digest": None,
        "event": None,
        "previous": {},
        "deferred": {},
        "red_control_flipped": [],
        "self_skipped": [],
        "counts": {"reqs": 0, "acs": 0, "task_evidence": 0, "ac_evidence": 0,
                   "case_evidence": 0, "setup_evidence": 0},
    }


class ClockInjectionTest(unittest.TestCase):
    """REQ-98 通道④：CLI 的 ``--now`` 必须真的传到 ``check_hold``。

    判定入口缺省取系统时钟；domain 不自行读钟。``--now`` 非法是 usage 错误。
    """

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        support.write_prd_history(self.root, revisions=(19,))
        support.append_arch(self.root, support.arch_block(revision=4))
        support.write_impact(self.root, level="minor", arch_rev=4,
                             affected={"components": [], "modules": [],
                                       "milestones": ["M4"], "drawings": []})

    def closure_check(self, now: str) -> tuple[int, dict]:
        output = io.StringIO()
        with mock.patch.object(closure, "_collect", lambda *_a, **_k: _closure_data()):
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                code = closure.main(["check", "--milestone", "M4", "--root",
                                     str(self.root), "--now", now, "--json"])
        return code, json.loads(output.getvalue())

    def closure_codes(self, now: str) -> set[str]:
        code, document = self.closure_check(now)
        if document.get("gaps") is None:  # pragma: no cover - 解析失败时直接暴露
            self.fail(f"closure check 没有给出 JSON：code={code}")
        return {item["code"] for item in document["gaps"]}

    def test_unexpired_grant_removes_the_close_hold(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        code, document = self.closure_check(NOW)
        self.assertEqual(code, 0, document)
        self.assertEqual(document["gaps"], [])

    def test_expired_grant_still_holds(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        codes = self.closure_codes(EXPIRED)
        self.assertIn("E_IMPACT_HOLD", codes)
        self.assertIn("E_IMPACT_GRANT_EXPIRED", codes)

    def test_bad_grant_shape_still_holds_and_is_reported(self) -> None:
        support.write_grant(self.root, capability_ref="", milestones=["M4"])
        codes = self.closure_codes(NOW)
        self.assertIn("E_IMPACT_HOLD", codes)
        self.assertIn("E_IMPACT_GRANT_SHAPE", codes)

    def test_no_grant_directory_keeps_the_old_verdict(self) -> None:
        """没有 ``arch/grants/``：注入时钟不得放宽任何既有判据。"""
        self.assertFalse((self.root / arch_impact.GRANT_DIR).exists())
        with_now = arch_impact.check_hold(
            self.root, "milestone_close", events=support.events(self.root),
            milestone="M4", now=NOW,
        )
        without = arch_impact.check_hold(
            self.root, "milestone_close", events=support.events(self.root),
            milestone="M4",
        )
        self.assertEqual(support.codes(with_now), ["E_IMPACT_HOLD"])
        self.assertEqual(support.codes(with_now), support.codes(without))
        self.assertEqual(self.closure_codes(NOW), {"E_IMPACT_HOLD"})

    def test_invalid_now_is_a_usage_error(self) -> None:
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = closure.main(["check", "--milestone", "M4", "--now", "not-a-time"])
        self.assertEqual(code, 3, error.getvalue())
        self.assertIn("E_USAGE", error.getvalue())
        self.assertFalse((self.root / arch_impact.GRANT_DIR).exists())

    def test_check_and_confirm_share_local_date_for_explicit_and_default_clock(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        instant = datetime.fromisoformat("2026-11-19T16:30:00Z")
        for command in ("check", "confirm"):
            for now in (None, "2026-11-19T16:30:00Z", "2026-11-20T00:30:00+08:00"):
                argv = [command, "--milestone", "M4", "--root", str(self.root)]
                with (self.subTest(command=command, now=now), contextlib.redirect_stdout(io.StringIO()),
                      mock.patch.object(closure, "clock") as read_clock,
                      mock.patch.object(closure, "_collect", return_value=_closure_data()) as collect):
                    read_clock.utc_now.return_value = instant
                    self.assertEqual(closure.main(argv if now is None else [*argv, "--now", now]), 0)
                    self.assertEqual(read_clock.utc_now.call_count, int(now is None))
                    collect.assert_called_once_with(self.root, "M4", today=instant.astimezone().date())

    def test_confirm_blocks_before_collecting_evidence_when_expired(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        with mock.patch.object(closure, "_collect",
                               side_effect=AssertionError("hold 必须在证据收集之前判")), \
                contextlib.redirect_stderr(io.StringIO()):
            code = closure.main(["confirm", "--milestone", "M4", "--root",
                                 str(self.root), "--now", EXPIRED])
        self.assertEqual(code, 2)

    def test_impact_status_uses_the_default_clock(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        output = io.StringIO()
        with mock.patch.object(impact, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(NOW)
            with contextlib.redirect_stdout(output):
                self.assertEqual(
                    impact.main(["status", "--root", str(self.root), "--json"]), 0)
            self.assertEqual(read_clock.utc_now.call_count, 1)
        document = json.loads(output.getvalue())
        self.assertEqual([item["grant_id"] for item in document["grants"]], ["G-0001"])
        self.assertTrue(next(item for item in document["channels"]
                             if item["id"] == "④")["available"])

    def test_impact_check_uses_default_and_explicit_clock(self) -> None:
        support.write_grant(self.root, milestones=["M4"])
        with mock.patch.object(impact, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(NOW)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    impact.main(["check", "--root", str(self.root), "--json"]), 0)
            self.assertEqual(read_clock.utc_now.call_count, 1)
        # 显式有效时钟：不读系统时钟，授权仍可用。
        with mock.patch.object(impact, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(EXPIRED)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    impact.main(["check", "--root", str(self.root), "--now", NOW,
                                 "--json"]), 0)
            self.assertEqual(read_clock.utc_now.call_count, 0)
        # 显式过期时钟：不读系统时钟，授权按过期处理。
        output = io.StringIO()
        with mock.patch.object(impact, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(NOW)
            with contextlib.redirect_stdout(output):
                code = impact.main(["check", "--root", str(self.root),
                                    "--now", EXPIRED, "--json"])
            self.assertEqual(read_clock.utc_now.call_count, 0)
        self.assertEqual(code, 2)
        self.assertIn("E_IMPACT_GRANT_EXPIRED",
                      {item["code"] for item in json.loads(output.getvalue())})


class DrawingClockInjectionTest(unittest.TestCase):
    """图纸注册路径：``drawing check --now`` 同样传到 ``check_impact_gate``。"""

    MODULES = (
        {"id": "demo.domain", "layer": "domain", "path_prefix": "src/codist/demo",
         "responsibility": "纯函数", "change_reason": "夹具模块"},
        {"id": "demo.cli", "layer": "cli", "path_prefix": "src/codist/demo",
         "responsibility": "入口", "change_reason": "夹具模块"},
    )

    def setUp(self) -> None:
        self._root = _clean_at7_root()
        self.root, self.path = self._root.__enter__()
        self.addCleanup(lambda: self._root.__exit__(None, None, None))
        arch = support.arch_block(revision=4,
                                  modules=[dict(item) for item in self.MODULES])
        installed = support.append_arch(self.root, arch)
        block = _at7_block_of(self.path)
        block["architecture"]["modules"] = [dict(item) for item in self.MODULES]
        block["architecture"]["arch"] = {
            "arch_id": "ARCH-0001", "revision": 4, "hash": installed["digest"],
        }
        _rewrite_at7(self.root, self.path, block)
        support.write_impact(
            # 随 1bd233c 更新：minor 已钉头会直接放行；用 major 隔离验证授权时钟。
            self.root, level="major", prd_rev=1, arch_rev=4,
            affected={"components": [], "modules": ["demo.domain"],
                      "milestones": ["M1"], "drawings": []},
        )

    def check_codes(self, now: str) -> list[str]:
        findings = drawing.check_file(self.path, stage="list", root=self.root, now=now)
        return support.codes(findings)

    def cli_codes(self, stage: str, now: str) -> list[str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            drawing.main(["check", str(self.path), "--stage", stage, "--root",
                          str(self.root), "--now", now, "--json"])
        return support.codes(json.loads(output.getvalue()))

    def test_grant_removes_the_drawing_hold_until_it_expires(self) -> None:
        support.write_grant(self.root, drawings=["DRW-0001"], milestones=["M1"])
        self.assertNotIn("E_IMPACT_HOLD", self.check_codes(NOW))
        expired = self.check_codes(EXPIRED)
        self.assertIn("E_IMPACT_HOLD", expired)
        self.assertIn("E_IMPACT_GRANT_EXPIRED", expired)

    def test_bad_grant_shape_keeps_the_hold_and_its_code(self) -> None:
        support.write_grant(self.root, drawings=["DRW-0001"], milestones=["M1"],
                            capability_ref="")
        codes = self.check_codes(NOW)
        self.assertIn("E_IMPACT_HOLD", codes)
        self.assertIn("E_IMPACT_GRANT_SHAPE", codes)

    def test_cli_list_and_full_branches_both_inject_the_clock(self) -> None:
        support.write_grant(self.root, drawings=["DRW-0001"], milestones=["M1"])
        for stage in ("list", "full"):
            with self.subTest(stage=stage):
                self.assertNotIn("E_IMPACT_HOLD", self.cli_codes(stage, NOW))
                codes = self.cli_codes(stage, EXPIRED)
                self.assertIn("E_IMPACT_HOLD", codes)
                self.assertIn("E_IMPACT_GRANT_EXPIRED", codes)

    def test_default_clock_is_taken_once_and_explicit_now_skips_it(self) -> None:
        with mock.patch.object(drawing, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(NOW)
            self.cli_codes("list", NOW)  # 显式 --now：不读系统时钟
            self.assertEqual(read_clock.utc_now.call_count, 0)
        output = io.StringIO()
        with mock.patch.object(drawing, "clock") as read_clock:
            read_clock.utc_now.return_value = datetime.fromisoformat(NOW)
            with contextlib.redirect_stdout(output), \
                    contextlib.redirect_stderr(io.StringIO()):
                drawing.main(["check", str(self.path), "--stage", "list",
                              "--root", str(self.root), "--json"])
            self.assertEqual(read_clock.utc_now.call_count, 1)

    def test_invalid_now_is_a_usage_error(self) -> None:
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = drawing.main(["check", str(self.path), "--root", str(self.root),
                                 "--now", "not-a-time"])
        self.assertEqual(code, 3, error.getvalue())


class ImpactClockInjectionTest(unittest.TestCase):
    def test_invalid_now_is_a_usage_error(self) -> None:
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            code = impact.main(["check", "--now", "not-a-time"])
        self.assertEqual(code, 3, error.getvalue())


class WidenedRepoRecordTest(unittest.TestCase):
    """G1 的数据修复要有回归保护：r2 仍是 minor，且历史记录不随上游升版重算。"""

    def test_g1_record_is_frozen_against_later_upstream_versions(self) -> None:
        value = arch_impact.pair("PRD-0001", 30, "ARCH-0001", 16)
        records = {record["revision"]: record
                   for record in arch_impact.records_for(ROOT, value)}
        self.assertEqual(sorted(records), [1, 2])
        first, second = records[1], records[2]
        # 历史记录不随上游升版重算：r2 的 affected 是 2026-11-11 按当时的
        # PRD rev30 候选集 + 当时的 ARCH（rev16）与已注册图（≤DRW-0018）算出的。
        # 现在 ARCH rev17 多了 plan/tooling、DRW-0019 注册后候选集又多出
        # doctor/review_debt 等模块；用今天的上游重算历史记录会永远漂移，所以
        # 这里冻结记录值（仍逐键精确比较，不放宽成子集）。
        expected_affected = {
            "components": [
                "adapters", "closure", "dispatch", "gates", "ledger", "ownership",
                "review", "spec-arch", "spec-drawing", "spec-prd",
            ],
            "drawings": ["DRW-0016", "DRW-0018"],
            "milestones": ["M5C", "M6"],
            "modules": [
                "arch_impact", "closure", "closure_model", "declarations", "dispatch",
                "drawing", "drawing_checks", "drawing_schema", "drawing_selfproof",
                "ledger_core", "milestones", "prd", "prd_registration", "prd_schema",
                "review", "review_channel", "review_checks", "review_model",
                "review_placeholder", "review_rubric", "review_schema", "review_store",
            ],
        }
        self.assertEqual(second["affected"], expected_affected)
        self.assertEqual(second["level"], "minor")
        self.assertEqual(second["decided_by"], "supervisor")
        self.assertEqual(second["capability_ref"], first["capability_ref"])
        self.assertTrue(arch_impact.is_iso_at(second["at"]))
        self.assertEqual(arch_impact.validate_record(second, value=value), [])
        self.assertEqual(arch_impact.validate_against_record(second), [])
        self.assertEqual(
            arch_impact.verify_content(ROOT, second, support.events(ROOT)), []
        )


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
