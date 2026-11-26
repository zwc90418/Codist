"""REQ-63 补充：子命令认领必须绑定完整命令短语，不能被通用词洗白。"""

from __future__ import annotations

import unittest
from unittest import mock

from codist import checklist
from tests.support import ROOT


class SubcommandClaimBindingTest(unittest.TestCase):
    def test_generic_subcommand_word_does_not_claim_a_new_capability(self) -> None:
        inventory = checklist.enumerate_inventory(ROOT)
        probe = "cli:codist.next#check"
        with mock.patch.object(
            checklist, "enumerate_inventory", return_value=inventory + [probe]
        ):
            claims = checklist.repo_capability_claims(ROOT)
        self.assertNotIn(probe, claims)

    def test_real_subcommands_are_claimed_by_their_command_phrase(self) -> None:
        claims = checklist.repo_capability_claims(ROOT)
        for capability, ref in (
            ("cli:codist.prd#confirm", "AC-129"),
            ("cli:codist.impact#prd-candidates", "AC-131"),
            ("cli:codist.__main__#init", "AC-127"),
        ):
            with self.subTest(capability=capability):
                self.assertIn(ref, claims[capability]["refs"])


class MigratedBaselineRatchetTest(unittest.TestCase):
    """W3：8 项迁回基线文件后，棘轮对真实清单仍为 0，凭空注入仍逐条拒绝。"""

    def test_real_inventory_has_no_unclaimed_capability(self) -> None:
        items, error = checklist.load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        inventory = checklist.enumerate_inventory(ROOT)
        baseline = [item["capability"] for item in items]
        # DRW-0016 T02/T03 新增 4 个 prd confirm 开关（--by/--authorized-by/--at/--resign），
        # 已逐条登记进冻结基线；总数与清单都必须跟着涨，不能只改一边。
        # DRW-0017 T01 再加 8.21 的九个码（含 warning 码 W_ARCH_REQ_UNCOVERED）。
        # G1 给 closure/drawing 各加 --now（REQ-98 通道④的时钟注入），两条都登记进基线。
        # M6（A+B）再加 8.22 的六个码（red 真测试 / wiring 负例绑码 / AC case 证据）。
        # M6-fix N2 再加 W_E2E_COVERS_DECLARED（e2e.covers 出口的 warning）。
        # DRW-0019 T01 再加 codist.findings 的模块入口与 --open/--root/--severity（AC-26）。
        # DRW-0019 T03 再加 codist.rules 的模块/check/--root（AC-41）与 doctor 的
        # --skills/--rules/--confirmed/--root（AC-47/48、AC-40），共 7 条。
        # DRW-0016 T07 再加 codist.review 的模块/7 子命令/16 旗标（AC-152），共 24 条。
        # P2 清账 A 再加 codist.prd_revision 的 --json（已收口图不追溯的机器出口，AC-54）。
        # C8-C 给 portability/prd 各加 --now（REQ-84 的入口时钟注入），共两条。
        # M7（DRW-0021/T03）再加 codist.dispatch 的模块/activate/--drawing-id/--revision/--at/--root（REQ-150），共 6 条。
        # M7B/T1 再加 3 个公开码（E_DEBT_DUE_BINDS_REV / E_LEGACY_TASK_MODIFIED /
        # W_ARCH_PLANNED_MATERIALIZED），能力基线 399 → 402；两边必须同步。
        # M8 收口：+31 条（config/worker/ledger view/scaffold skeleton/review delta 开关/preflight 码），基线 428→459，摘要同步。
        # M9a T01：+4 条 supervisor CLI 能力（模块 + --json/--project/--root），基线 459→463。
        # M9a T02：+7 条 supervisor CLI 能力（check-config/run/logs 子命令 + --max-ticks/--tail/--since/--level），基线 463→470。
        # M9a T04 新增 2 条（REQ-173）：queue 与 --repair（470 → 472），M9 T05 再 +2（REQ-174），M9 T06 再 +7（REQ-176），M9b T01 再 +5（REQ-169：query --task/--object/--type/--since-seq 与 view --tier 3）。
        self.assertEqual(len(inventory), 486)
        self.assertEqual(len(baseline), 486)
        claims = checklist.repo_capability_claims(ROOT)
        self.assertEqual(
            checklist.unclaimed_capabilities(inventory, baseline, claims), []
        )

    def test_injected_capabilities_each_report_no_req(self) -> None:
        probes = [
            "cli:codist.next#check",
            "cli:codist.__main__#frobnicate",
            "cli:codist.next_extra",
        ]
        items, error = checklist.load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        baseline = [item["capability"] for item in items]
        inventory = checklist.enumerate_inventory(ROOT)
        with mock.patch.object(
            checklist, "enumerate_inventory", return_value=inventory + probes
        ):
            claims = checklist.repo_capability_claims(ROOT)
        findings = checklist.unclaimed_capabilities(
            inventory + probes, baseline, claims
        )
        self.assertEqual(len(findings), len(probes), findings)
        self.assertEqual({item["code"] for item in findings},
                         {"E_DELIVERABLE_NO_REQ"})
        self.assertEqual({item["path"] for item in findings},
                         {f"/capability/{probe}" for probe in probes})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
