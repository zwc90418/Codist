"""DRW-0016/T05 / REQ-114 / AC-138 c1·c2·c5·c6：里程碑确认只认账本里的上游 pin。

三段判据（图纸 T05 的 D-01）：

1. **纯判定**（不读盘）：:func:`codist.milestones.registered_prd` 建索引、
   :func:`codist.milestones.upstream_pin_findings` 逐条反例——无注册、版本未注册、
   hash 与账本不符、工作稿漂移、ARCH 侧 prd pin 缺失/不一致；
2. **``check`` 读账本**：一致放行；工作稿或账本任一不一致即拒；半账本按不可证拒；
3. **``confirm`` fail-closed**：pin 不一致时一条事件都不写、产物不留；一致时写盘。

所有夹具都是临时根：不碰真实 ``ledger/``、``prd/``、``docs/``。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from codist import clock, milestones
from codist.canonical import prd_hash
from codist.ledger_store import Ledger

from tests import design_chain_support as support
from tests.registration_support import fixture_append


CLAIMED_BEFORE_EXPIRY = "2026-11-08T21:00:00-05:00"
LOCKED_AFTER_EXPIRY = "2026-11-10T02:00:00+00:00"


def codes(findings: list[dict[str, str]]) -> list[str]:
    return sorted({item["code"] for item in findings})


def paths(findings: list[dict[str, str]]) -> list[str]:
    return [item["path"] for item in findings]


def messages(findings: list[dict[str, str]]) -> str:
    return "；".join(item["message"] for item in findings)


class PinBase(unittest.TestCase):
    """可确认的 plan 夹具根：PRD rev19 已注册、ARCH rev1 已注册、三方 pin 一致。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat("2026-11-08T00:00:00+00:00")):
            fixture = support.milestones_confirm_root(self.root)
        self.prd = fixture["prd"]
        self.plan = fixture["plan"]
        self.digest = fixture["digest"]

    def events(self) -> list[dict]:
        return Ledger(self.root).verified_events()

    def findings(self) -> list[dict[str, str]]:
        return milestones.upstream_pin_findings(self.plan, self.prd, self.events())

    def plan_block(self, *, prd_hash_value: str | None = None, prd_rev: int = 19,
                   arch_rev: int = 1) -> dict:
        block = json.loads(json.dumps(self.plan))
        block["prd"] = {
            "id": "PRD-0001",
            "rev": prd_rev,
            "hash": prd_hash_value if prd_hash_value is not None else self.digest,
        }
        block["arch"]["rev"] = arch_rev
        return block

    def run_main(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = milestones.main(argv)
        return code, out.getvalue(), err.getvalue()


class RegisteredPrdTest(unittest.TestCase):
    """账本索引：只数 ``prd.registered``，按 revision 归位，同版本以最后一条为准。"""

    def test_indexes_only_the_named_prd(self) -> None:
        events = [
            {"type": "arch.registered",
             "payload": {"arch_id": "ARCH-0001", "revision": 1, "prd": {"id": "PRD-0001"}}},
            {"type": "prd.registered", "payload": {"prd_id": "PRD-0001", "revision": 19,
                                                   "prd_hash": "a" * 64}},
            {"type": "prd.registered", "payload": {"prd_id": "PRD-0002", "revision": 19,
                                                   "prd_hash": "b" * 64}},
            {"type": "prd.registered", "payload": {"prd_id": "PRD-0001", "revision": 20,
                                                   "prd_hash": "c" * 64}},
        ]
        indexed = milestones.registered_prd(events, "PRD-0001")
        self.assertEqual(sorted(indexed), [19, 20])
        self.assertEqual(indexed[19]["prd_hash"], "a" * 64)
        self.assertEqual(indexed[20]["prd_hash"], "c" * 64)

    def test_same_revision_keeps_the_last_event(self) -> None:
        events = [
            {"type": "prd.registered", "payload": {"prd_id": "PRD-0001", "revision": 19,
                                                   "prd_hash": "a" * 64}},
            {"type": "prd.registered", "payload": {"prd_id": "PRD-0001", "revision": 19,
                                                   "prd_hash": "b" * 64}},
        ]
        self.assertEqual(
            milestones.registered_prd(events, "PRD-0001")[19]["prd_hash"], "b" * 64)

    def test_non_integer_revision_is_ignored(self) -> None:
        events = [{"type": "prd.registered",
                   "payload": {"prd_id": "PRD-0001", "revision": "19", "prd_hash": "a" * 64}}]
        self.assertEqual(milestones.registered_prd(events, "PRD-0001"), {})


class PinFindingsTest(PinBase):
    """逐条反例：每条只改一个事实，其余保持三方一致。"""

    def test_consistent_three_way_passes(self) -> None:
        self.assertEqual(self.findings(), [])

    def test_missing_registration_is_refused(self) -> None:
        # 账本里一条 prd.registered 都没有：不得回退工作稿，按不可证拒。
        events = [event for event in self.events() if event["type"] != "prd.registered"]
        findings = milestones.upstream_pin_findings(self.plan, self.prd, events)
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/prd"])
        self.assertIn("不可证", messages(findings))
        self.assertIn("工作稿", messages(findings))

    def test_pinned_revision_must_be_registered(self) -> None:
        findings = milestones.upstream_pin_findings(
            self.plan_block(prd_rev=20), self.prd, self.events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/prd/rev"])
        self.assertIn("rev20", messages(findings))
        self.assertIn("[19]", messages(findings))

    def test_plan_hash_must_match_the_ledger(self) -> None:
        findings = milestones.upstream_pin_findings(
            self.plan_block(prd_hash_value="0" * 64), self.prd, self.events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/prd/hash"])
        self.assertIn("prd.registered", messages(findings))

    def test_working_draft_must_match_the_registered_version(self) -> None:
        # 工作稿改了内容但没升版：rev 相同、hash 不同 → 拒（B5 / c2）。
        drifted = json.loads(json.dumps(self.prd))
        drifted["title"] = "工作稿改了正文却没升版"
        findings = milestones.upstream_pin_findings(self.plan, drifted, self.events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/prd/hash"])
        self.assertIn("工作稿", messages(findings))
        self.assertIn("已注册的 rev19", messages(findings))

    def test_working_draft_revision_must_match_the_pin(self) -> None:
        drifted = json.loads(json.dumps(self.prd))
        drifted["revision"] = 20
        findings = milestones.upstream_pin_findings(self.plan, drifted, self.events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/prd/rev"])
        self.assertIn("rev20", messages(findings))

    def test_arch_registration_without_prd_pin_is_refused(self) -> None:
        # ARCH 注册事件没有 prd pin：三方核不出，判不了即拒。
        root = Path(self._tmp.name) / "no-arch-pin"
        prd = support.prd_block()
        support.write_prd_block(root, prd)
        digest = prd_hash(prd)
        support.append_prd(root, 19, digest=digest)
        fixture_append(Ledger(root),
            "arch.registered",
            {"role": "validator", "id": "codist.arch"},
            {"kind": "arch", "id": "ARCH-0001", "rev": 1},
            {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": "d" * 64},
        )
        plan = support.milestones_block(
            {"id": "ARCH-0001", "rev": 1, "hash": "d" * 64}, {"hash": digest})
        findings = milestones.upstream_pin_findings(
            plan, prd, Ledger(root).verified_events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/arch"])
        self.assertIn("没有 prd pin", messages(findings))

    def test_three_way_mismatch_is_refused(self) -> None:
        # 计划与 PRD 账本一致，ARCH 注册事件钉的是另一份 hash：三方不一致 → 拒。
        root = Path(self._tmp.name) / "arch-mismatch"
        prd = support.prd_block()
        support.write_prd_block(root, prd)
        digest = prd_hash(prd)
        installed = support.append_arch(
            root, dict(support.arch_block(revision=1),
                       prd={"id": "PRD-0001", "rev": 19, "hash": "f" * 64}))
        support.append_prd(root, 19, digest=digest)
        plan = support.milestones_block(
            {"id": "ARCH-0001", "rev": 1, "hash": installed["digest"]}, {"hash": digest})
        findings = milestones.upstream_pin_findings(
            plan, prd, Ledger(root).verified_events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/arch"])
        self.assertIn("三方 pin 不一致", messages(findings))
        self.assertIn("ARCH", messages(findings))

    def test_arch_pinning_an_unregistered_prd_revision_is_refused(self) -> None:
        root = Path(self._tmp.name) / "arch-old-prd"
        prd = support.prd_block()
        support.write_prd_block(root, prd)
        digest = prd_hash(prd)
        installed = support.append_arch(
            root, dict(support.arch_block(revision=1),
                       prd={"id": "PRD-0001", "rev": 20, "hash": "e" * 64}))
        support.append_prd(root, 19, digest=digest)
        plan = support.milestones_block(
            {"id": "ARCH-0001", "rev": 1, "hash": installed["digest"]}, {"hash": digest})
        findings = milestones.upstream_pin_findings(
            plan, prd, Ledger(root).verified_events())
        self.assertEqual(codes(findings), ["E_MS_PRD_MISMATCH"])
        self.assertEqual(paths(findings), ["/arch"])
        self.assertIn("没有注册", messages(findings))


class CheckCommandTest(PinBase):
    """``codist.milestones check``：只读，但必须从账本取 pin。"""

    def test_consistent_pins_pass(self) -> None:
        code, out, err = self.run_main(["check", "--root", str(self.root)])
        self.assertEqual(code, 0, out + err)
        self.assertNotIn("E_MS_PRD_MISMATCH", out)
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists(),
                         "check 只读")

    def test_drifted_draft_repinned_in_the_plan_is_refused(self) -> None:
        # c2 的核心：计划跟着未注册的工作稿重钉，旧判据（计划 vs 工作稿）会放行，
        # 只有账本能说「这一版没注册」。
        drifted = json.loads(json.dumps(self.prd))
        drifted["goal"] = "工作稿擅自改了目标"
        support.write_prd_block(self.root, drifted)
        repinned = self.plan_block(prd_hash_value=prd_hash(drifted))
        support.write_plan_draft(self.root, repinned)
        before = (self.root / "docs" / "MILESTONES.draft.md").read_bytes()
        code, out, err = self.run_main(["check", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_MS_PRD_MISMATCH", out)
        self.assertIn("工作稿", out)
        self.assertEqual((self.root / "docs" / "MILESTONES.draft.md").read_bytes(), before)
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())

    def test_ledger_pin_beats_a_matching_draft(self) -> None:
        # c5：计划与工作稿互相吻合，但账本登记的是另一份内容 → 拒。
        support.append_prd(self.root, 19, digest="a" * 64)
        code, out, err = self.run_main(["check", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_MS_PRD_MISMATCH", out)
        self.assertIn("prd.registered", out)

    def test_half_ledger_is_a_coded_refusal(self) -> None:
        ledger = Ledger(self.root)
        self.assertTrue(ledger.head_path.is_file(), "前提：HEAD 已存在")
        ledger.path.unlink()
        code, out, err = self.run_main(["check", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertTrue(err.splitlines()[0].startswith("E_SEGMENT_TAMPERED:"),
                        err)
        self.assertEqual(out, "", "拒绝前不得输出成功消息")

    def test_three_way_mismatch_is_refused(self) -> None:
        # ARCH rev2 注册事件钉的是 PRD rev20（账本里没有），计划钉 rev19：三方不一致 → 拒。
        installed = support.append_arch(
            self.root, dict(support.arch_block(revision=2),
                            prd={"id": "PRD-0001", "rev": 20, "hash": "e" * 64}))
        block = json.loads(json.dumps(self.plan))
        block["arch"] = {"id": "ARCH-0001", "rev": 2, "hash": installed["digest"]}
        support.write_plan_draft(self.root, block)
        code, out, err = self.run_main(["check", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_MS_PRD_MISMATCH", out)
        self.assertIn("三方 pin 不一致", out)


class ConfirmCommandTest(PinBase):
    """``codist.milestones confirm``：pin 不一致时一条事件都不写。"""

    def _snapshot(self) -> dict[str, bytes]:
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file() and path.name != ".lock"
        }

    def test_confirm_passes_when_the_three_pins_agree(self) -> None:
        support.write_plan_placeholder(self.root, self.plan)
        code, out, err = self.run_main(["confirm", "--root", str(self.root)])
        self.assertEqual(code, 0, out + err)
        plan = json.loads(
            (self.root / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["prd"], {"id": "PRD-0001", "rev": 19, "hash": self.digest})
        self.assertEqual(self.events()[-1]["type"], "milestones.confirmed")

    def test_confirm_refuses_to_backdate_an_expired_impact_grant(self) -> None:
        support.write_plan_placeholder(self.root, self.plan)
        milestone_ids = [item["id"] for item in self.plan["milestones"]]
        support.write_impact(self.root, level="major", revision=2,
                             affected={"milestones": milestone_ids})
        support.write_grant(self.root, milestones=milestone_ids,
                            expires_at="2026-11-09T18:00:00+00:00")
        findings, gate = milestones.arch_gate_report(
            self.plan, self.root, self.events(), now=CLAIMED_BEFORE_EXPIRY,
        )
        self.assertEqual(findings, [])
        self.assertEqual(gate["kind"], "grant")

        before = self._snapshot()
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(LOCKED_AFTER_EXPIRY)):
            code, out, err = self.run_main([
                "confirm", "--root", str(self.root), "--now", CLAIMED_BEFORE_EXPIRY,
            ])
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_MS_ARCH_HOLD", out)
        self.assertIn("到期", out)
        self.assertEqual(self._snapshot(), before, "拒绝不得留下产物或事件")

    def test_confirm_records_the_locked_clock(self) -> None:
        support.write_plan_placeholder(self.root, self.plan)
        claimed = "2026-11-11T02:00:00+00:00"
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(LOCKED_AFTER_EXPIRY)):
            code, out, err = self.run_main([
                "confirm", "--root", str(self.root), "--now", claimed,
            ])
        self.assertEqual(code, 0, out + err)
        event = self.events()[-1]
        self.assertEqual(event["type"], "milestones.confirmed")
        self.assertEqual(event["at"], LOCKED_AFTER_EXPIRY)
        self.assertNotEqual(event["at"], CLAIMED_BEFORE_EXPIRY)

    def test_confirm_distinguishes_empty_clock_from_missing_clock(self) -> None:
        support.write_plan_placeholder(self.root, self.plan)
        milestone_ids = [item["id"] for item in self.plan["milestones"]]
        support.write_impact(self.root, level="major", revision=2,
                             affected={"milestones": milestone_ids})
        support.write_grant(self.root, milestones=milestone_ids)
        before = self._snapshot()
        args = ["confirm", "--root", str(self.root)]
        for options, diagnostic in (([], "未注入时钟"), (["--now", ""], "注入时钟 '' 不可判定")):
            with self.subTest(options=options):
                code, out, err = self.run_main([*args, *options])
                self.assertEqual(code, 2, out + err)
                self.assertIn("E_MS_ARCH_HOLD", out)
                self.assertIn(diagnostic, out)
                self.assertEqual(self._snapshot(), before)

    def test_confirm_refuses_when_the_ledger_pin_differs(self) -> None:
        support.write_plan_placeholder(self.root, self.plan)
        support.append_prd(self.root, 19, digest="a" * 64)
        before = self._snapshot()
        code, out, err = self.run_main(["confirm", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertIn("E_MS_PRD_MISMATCH", out)
        self.assertEqual(self._snapshot(), before, "拒绝不得留下产物或事件")
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())

    def test_confirm_refuses_a_drifted_working_draft(self) -> None:
        drifted = json.loads(json.dumps(self.prd))
        drifted["title"] = "未注册的工作稿"
        support.write_prd_block(self.root, drifted)
        support.write_plan_draft(
            self.root, self.plan_block(prd_hash_value=prd_hash(drifted)))
        support.write_plan_placeholder(self.root, self.plan_block(
            prd_hash_value=prd_hash(drifted)))
        code, out, err = self.run_main(["confirm", "--root", str(self.root)])
        self.assertEqual(code, 2, out + err)
        self.assertIn("工作稿", out)
        self.assertFalse((self.root / "docs" / "plan.milestones.json").exists())
        self.assertNotIn("milestones.confirmed",
                         [event["type"] for event in self.events()])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
