"""DRW-0016/T06（N1）：影响面通道④在 ``milestone_confirm`` 可达。

三组正反例（图纸 D-02 的口径）：

1. 有效授权命中 → 里程碑确认通过，并把 ``gate=grant`` / ``grant_id`` / 授权来源 /
   到期写进确认留痕（**不得**记成「影响面为 none」）；
2. 过期授权 → 仍 fail-closed 拒，且报错说明是「授权未命中」；
3. 里程碑不匹配 → 拒；同一份授权换一个命中的里程碑就放行（scope 不放水）。

夹具授权文件在 ``tests/fixtures/audit/grant-channel`` / ``grant-expired`` /
``grant-bad-shape``；测试把它们复制进临时根，不碰真实 ``arch/grants``。
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import arch_impact, milestones
from codist.canonical import content_hash, prd_hash

from tests import design_chain_support as support

NOW = "2026-11-08T21:00:00+08:00"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "audit"


class GrantChannelBase(unittest.TestCase):
    """临时根：PRD rev19 + ARCH rev4 + 一条 major 影响面 + 一份可确认的 plan（M6）。"""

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
        self.plan = support.milestones_block(
            {"id": "ARCH-0001", "rev": 4, "hash": self.installed["digest"]},
            {"hash": self.digest},
            groups=[["REQ-01", "REQ-02"]],
        )
        self.plan["milestones"][0]["id"] = "M6"
        support.write_impact(
            self.root, level="major", prd_rev=19, arch_rev=4,
            affected={"components": [], "modules": [],
                      "milestones": ["M6"], "drawings": []},
        )

    def install_grant(self, fixture: str) -> None:
        source = FIXTURES / fixture / "arch" / "grants" / "GRANT-001.json"
        target = self.root / "arch" / "grants" / "GRANT-001.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    def draft_plan(self) -> None:
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "MILESTONES.draft.md").write_text(
            support.milestones_markdown(self.plan), encoding="utf-8", newline="\n"
        )
        support.write_placeholder(
            self.root, kind="milestones", artifact_id="MILESTONES", revision=1,
            digest=content_hash(milestones.plan_document(self.plan)),
        )

    def confirm(self, *extra: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = milestones.main(
                ["confirm", "--root", str(self.root), "--now", NOW, *extra]
            )
        return code, out.getvalue() + err.getvalue()

    def confirm_stdout(self, *extra: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = milestones.main(
                ["confirm", "--root", str(self.root), "--now", NOW, *extra]
            )
        return code, out.getvalue()

    def events(self):
        return support.events(self.root)

    def verdict(self, milestones_ctx):
        return arch_impact.point_verdict(
            self.root, "milestone_confirm", events=self.events(),
            prd_id="PRD-0001", prd_rev=19, arch_id="ARCH-0001", arch_rev=4,
            milestones=milestones_ctx, now=NOW,
        )

    def plan_path(self) -> Path:
        return self.root / "docs" / "plan.milestones.json"


class GrantHitTest(GrantChannelBase):
    def test_grant_hit_confirms_and_records_the_grant(self) -> None:
        self.draft_plan()
        # 先证明没有授权时确实被挡：否则后面的「通过」证明不了通道④。
        code, text = self.confirm()
        self.assertEqual(code, 2, text)
        self.assertIn("E_MS_ARCH_HOLD", text)
        # 一条授权都没有时不许报「授权未命中」：两种失败必须可区分。
        self.assertNotIn("E_IMPACT_GRANT_MISS", text)
        self.assertFalse(self.plan_path().exists())

        self.install_grant("grant-channel")
        code, text = self.confirm()
        self.assertEqual(code, 0, text)
        self.assertIn("gate=grant", text)
        self.assertIn("G-0001", text)
        self.assertIn("2026-12-31T23:59:59+08:00", text)
        self.assertIn("operator@2026-11-08:authorize-DRW-0016#independent-task", text)
        self.assertIn("命中里程碑=['M6']", text)
        # 授权放行时影响面仍是 major：不得把它记成「影响面为 none」。
        self.assertIn("影响面等级 major", text)
        self.assertNotIn("gate=none", text)

    def test_json_confirmation_carries_the_gate_facts(self) -> None:
        """``--json`` 的确认报告里，``gate`` 是机器可读的留痕：kind/grant_id/来源/到期。"""
        self.draft_plan()
        self.install_grant("grant-channel")
        code, text = self.confirm_stdout("--json")
        self.assertEqual(code, 0, text)
        document = json.loads(text)
        self.assertEqual(document["gate"]["kind"], "grant")
        self.assertEqual(document["gate"]["grant_id"], "G-0001")
        self.assertEqual(document["gate"]["source"],
                         "operator@2026-11-08:authorize-DRW-0016#independent-task")
        self.assertEqual(document["gate"]["expires_at"], "2026-12-31T23:59:59+08:00")
        self.assertEqual(document["gate"]["impact"], "major")
        self.assertEqual(document["gate"]["milestones"], ["M6"])
        self.assertEqual(document["event"]["type"], "milestones.confirmed")

        plan = json.loads(self.plan_path().read_text(encoding="utf-8"))
        self.assertEqual([item["id"] for item in plan["milestones"]], ["M6"])
        event = self.events()[-1]
        self.assertEqual(event["type"], "milestones.confirmed")
        self.assertEqual(event["payload"]["arch"]["rev"], 4)


class ExpiredGrantTest(GrantChannelBase):
    def test_expired_grant_is_refused_as_a_miss(self) -> None:
        self.draft_plan()
        self.install_grant("grant-expired")
        code, text = self.confirm()
        self.assertEqual(code, 2, text)
        self.assertIn("E_MS_ARCH_HOLD", text)
        self.assertIn("授权未命中", text)
        self.assertIn("到期", text)
        self.assertIn("2026-11-07T00:00:00+08:00", text)
        self.assertFalse(self.plan_path().exists())
        verdict = self.verdict(["M6"])
        self.assertEqual(verdict["hold"][0]["code"], "E_IMPACT_HOLD")
        self.assertIn("E_IMPACT_GRANT_MISS", [item["code"] for item in verdict["hold"]])
        self.assertIsNone(verdict["gate"])


class MilestoneMismatchTest(GrantChannelBase):
    def test_grant_for_another_milestone_is_refused(self) -> None:
        self.draft_plan()
        support.write_grant(self.root, task="M9/T01", drawings=[], milestones=["M9"])
        code, text = self.confirm()
        self.assertEqual(code, 2, text)
        self.assertIn("授权未命中", text)
        self.assertIn("M9", text)
        self.assertIn("不覆盖 ['M6']", text)
        self.assertFalse(self.plan_path().exists())

    def test_matching_grant_and_mismatched_grant_differ(self) -> None:
        """同一份授权：上下文命中才放行，换一个不命中的里程碑仍挡（scope 不放水）。"""
        self.install_grant("grant-channel")
        hit = self.verdict(["M6"])
        self.assertEqual(hit["hold"], [])
        self.assertEqual(hit["gate"]["kind"], "grant")
        self.assertEqual(hit["gate"]["grant_id"], "G-0001")
        self.assertEqual(hit["gate"]["milestones"], ["M6"])
        miss = self.verdict(["M9"])
        self.assertIn("E_IMPACT_HOLD", [item["code"] for item in miss["hold"]])
        self.assertIsNone(miss["gate"])
        # status 与 check_hold 同源：通道④ 可用，授权表里就是这同一条。
        document = arch_impact.status(self.root, now=NOW)
        channels = {item["id"]: item for item in document["channels"]}
        self.assertTrue(channels["④"]["available"])
        self.assertEqual([item["grant_id"] for item in document["grants"]], ["G-0001"])


class BadShapeGrantTest(GrantChannelBase):
    def test_bad_shape_grant_is_refused(self) -> None:
        self.draft_plan()
        self.install_grant("grant-bad-shape")
        code, text = self.confirm()
        self.assertEqual(code, 2, text)
        self.assertIn("E_MS_ARCH_HOLD", text)
        self.assertIn("形状不合法", text)
        self.assertFalse(self.plan_path().exists())


class InjectedClockTest(GrantChannelBase):
    def test_naive_clock_is_refused_instead_of_crashing(self) -> None:
        """``--now`` 不是带时区的 ISO-8601：判不了过期就拒，且不抛 traceback。"""
        self.draft_plan()
        self.install_grant("grant-channel")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = milestones.main(
                ["confirm", "--root", str(self.root), "--now", "2026-11-08T21:00:00"]
            )
        text = out.getvalue() + err.getvalue()
        self.assertEqual(code, 2, text)
        self.assertIn("不是带时区的 ISO-8601", text)
        self.assertFalse(self.plan_path().exists())


class GrantAllowsApiTest(GrantChannelBase):
    def test_single_milestone_and_milestone_list_are_equivalent(self) -> None:
        self.install_grant("grant-channel")
        grants, findings = arch_impact.active_grants(self.root, NOW)
        self.assertEqual(findings, [])
        self.assertEqual(arch_impact.grant_allows(grants, milestone="M6")["grant_id"], "G-0001")
        self.assertEqual(arch_impact.grant_allows(grants, milestones=["M6"])["grant_id"], "G-0001")
        self.assertIsNone(arch_impact.grant_allows(grants, milestones=["M9"]))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
