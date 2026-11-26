"""AC-82 / REQ-63：公共能力覆盖棘轮（DRW-0013 T01）。

断言全部离线、确定性：

1. 冻结基线集合 == 当前枚举集合（码表 + 各 CLI subparsers/开关）；
2. 每条基线都要有可复核的 ``claimed_by``：REQ/AC 必须真实存在于 PRD rev17 且被
   acceptance 链接覆盖，或指向已注册图纸的 produces/infrastructure；
3. 新增未认领能力被拒（认领索引从**真实 PRD/已注册图纸**派生，不用测试夹具冒充）；
4. 本图引入的未认领开关/子命令被拒，登记 infrastructure 后放行；
5. 把冻结基线整批再登记成 infrastructure 被拒；
6. 同一 owner 第 11 条 infrastructure 被拒；
7. 基线内既有条目与旧图只写 owner/reason 的交付物不影响注册。
"""

from __future__ import annotations

import contextlib
import io
import json
import unittest
from pathlib import Path

from codist import drawing
from codist.canonical import content_hash
from codist.checklist import (
    BASELINE_SCHEMA,
    capability_claim_issues,
    capability_ratchet,
    check_capabilities,
    enumerate_inventory,
    load_baseline,
    registered_drawings,
    repo_capability_claims,
    unclaimed_capabilities,
)
from codist.drawing_parse import parse_document
from codist.prd_parse import parse_document as parse_prd

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "capability-trace"
#: 冻结快照：任何条目的增删改（含 claimed_by/owner/due）都必须同时改这个常量。
#: 这样“新增能力 + 同步追加基线”不可能悄悄通过，至少会在测试 diff 里留下第二处修改。
#: M7B T1 新增 E_DEBT_DUE_BINDS_REV / E_LEGACY_TASK_MODIFIED / W_ARCH_PLANNED_MATERIALIZED。
#: M8 收口新增 31 条（428 → 459）。
#: M9a T01 新增 4 条 supervisor CLI 能力（459 → 463）。
#: M9a T02 新增 7 条 supervisor CLI 能力（463 → 470）。
#: M9a T04 新增 2 条（REQ-173）：queue 与 --repair（470 → 472）。
#: M9 T05：新增 2 条 supervisor Pull 栈能力（472 → 474）。
#: M9 T06：新增 intervene 子命令与 6 个开关（REQ-176），logs 的 3 个开关恢复显式声明（474 → 481）。
FROZEN_BASELINE_DIGEST = "f118d74c485845418407691feba63515ed7b903a9cb707f7e80bc4a407493640"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _block(path: Path) -> dict:
    block, findings = parse_document(path.read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


def _prd() -> dict:
    block, findings = parse_prd((ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8"))
    assert block is not None and not findings, findings
    return block


class BaselineMatchesEnumerationTest(unittest.TestCase):
    def test_baseline_is_exactly_the_current_inventory(self) -> None:
        items, error = load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        baseline = {item["capability"] for item in items}
        current = set(enumerate_inventory())
        self.assertEqual(baseline, current, "基线必须与当前枚举逐条相等，不能随手加条目洗掉新能力")

    def test_every_baseline_item_has_owner_due_and_claimed_by(self) -> None:
        data = _json(ROOT / "docs" / "capability-baseline.json")
        self.assertEqual(data["schema"], BASELINE_SCHEMA)
        self.assertEqual(data["ratchet"]["total"], len(data["items"]))
        for item in data["items"]:
            self.assertIn(item["kind"], {"code", "cli"})
            self.assertTrue(item["owner"].strip())
            self.assertTrue(item["due"].strip())
            self.assertTrue(item["claimed_by"].strip(), item["capability"])

    def test_baseline_is_frozen_snapshot(self) -> None:
        data = _json(ROOT / "docs" / "capability-baseline.json")
        self.assertEqual(
            content_hash(data["items"]), FROZEN_BASELINE_DIGEST,
            "基线是冻结快照：加条目/改 claimed_by 都必须显式更新冻结摘要",
        )
        grown = data["items"] + [{
            "capability": "code:E_SNEAKED", "claimed_by": "REQ-01",
            "due": "M4", "kind": "code", "owner": "supervisor",
        }]
        self.assertNotEqual(content_hash(grown), FROZEN_BASELINE_DIGEST)

    def test_every_claimed_by_resolves_to_real_prd_or_registered_drawing(self) -> None:
        items, error = load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        issues = capability_claim_issues(items, _prd(), registered_drawings(ROOT))
        self.assertEqual(issues, [], issues)

    def test_claim_resolution_rejects_unknown_and_unregistered_targets(self) -> None:
        prd = _prd()
        drawings = registered_drawings(ROOT)
        bad = [
            {"capability": "code:E_SAMPLE", "claimed_by": "REQ-9999"},
            {"capability": "code:E_SAMPLE", "claimed_by": "AC-9999"},
            {"capability": "code:E_SAMPLE", "claimed_by": "infrastructure:DRW-9999/T01"},
            {"capability": "code:E_SAMPLE", "claimed_by": "nowhere"},
            {"capability": "code:E_SAMPLE", "claimed_by": ""},
        ]
        issues = capability_claim_issues(bad, prd, drawings)
        self.assertEqual(len(issues), len(bad))
        self.assertTrue(all(item["code"] in {
            "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE", "E_DELIVERABLE_NO_REQ",
        } for item in issues))

    def test_infrastructure_claim_must_be_produced_by_that_task(self) -> None:
        drawings = registered_drawings(ROOT)
        ok = [{"capability": "codist.flow_model",
               "claimed_by": "infrastructure:DRW-0011/T01"}]
        self.assertEqual(capability_claim_issues(ok, _prd(), drawings), [])
        wrong = [{"capability": "codist.flow_model",
                  "claimed_by": "infrastructure:DRW-0011/T05"}]
        self.assertEqual(_codes(capability_claim_issues(wrong, _prd(), drawings)),
                         ["E_DELIVERABLE_NO_REQ"])


class RepoLevelRatchetTest(unittest.TestCase):
    """码表级枚举：认领索引来自真实 PRD + 已注册图纸，不用夹具冒充。"""

    def setUp(self) -> None:
        self.inventory = enumerate_inventory(ROOT)
        items, error = load_baseline(ROOT)
        self.assertEqual(error, "")
        assert items is not None
        self.items = items
        self.baseline = [item["capability"] for item in items]
        self.claims = repo_capability_claims(ROOT)

    def test_real_claims_leave_the_frozen_baseline_green(self) -> None:
        findings = unclaimed_capabilities(self.inventory, self.baseline, self.claims)
        self.assertEqual(findings, [])

    def test_new_code_without_a_real_claim_is_rejected(self) -> None:
        findings = unclaimed_capabilities(
            self.inventory + ["code:E_NEW_UNCLAIMED"], self.baseline, self.claims
        )
        self.assertEqual(_codes(findings), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("code:E_NEW_UNCLAIMED", findings[0]["message"])

    def test_real_req_claim_makes_a_removed_baseline_item_pass(self) -> None:
        claimed = next(
            capability for capability in self.claims
            if self.claims[capability].get("refs") and capability in self.baseline
        )
        baseline = [item for item in self.baseline if item != claimed]
        findings = unclaimed_capabilities(self.inventory, baseline, self.claims)
        self.assertEqual(findings, [], claimed)

    def test_registered_drawing_infrastructure_claim_counts(self) -> None:
        capability = "codist.flow_model"
        self.assertEqual(
            _codes(unclaimed_capabilities([capability], [], {})),
            ["E_DELIVERABLE_NO_REQ"],
        )
        self.assertEqual(
            unclaimed_capabilities([capability], [], self.claims), [],
            self.claims.get(capability),
        )

    def test_new_flag_is_not_claimed_by_module_name_only(self) -> None:
        probe = "cli:codist.drawing#opt:--unapproved-b1c-probe"
        self.assertNotIn(probe, self.claims,
                         "模块名在 PRD 里出现，不能给同模块下任意新开关兜底")
        self.assertEqual(
            _codes(unclaimed_capabilities([probe], self.baseline, self.claims)),
            ["E_DELIVERABLE_NO_REQ"],
        )

    def test_unrelated_real_req_does_not_claim_a_new_code(self) -> None:
        probe = "code:E_B1CFIX_UNCLAIMED"
        self.assertNotIn(probe, self.claims)
        self.assertEqual(
            _codes(unclaimed_capabilities([probe], self.baseline, self.claims)),
            ["E_DELIVERABLE_NO_REQ"],
        )

    def test_fixture_claims_are_not_a_repo_claim(self) -> None:
        fixture = _json(FIXTURES / "claims.json")["claims"]
        fake = "code:E_NEW"  # 只在夹具 claims.json 里被认领
        self.assertNotIn(fake, self.claims)
        self.assertEqual(
            _codes(unclaimed_capabilities([fake], [], fixture)),
            [],  # 夹具确实能让它过——正因如此不能拿夹具当仓库消费者
        )
        self.assertEqual(
            _codes(unclaimed_capabilities([fake], [], self.claims)),
            ["E_DELIVERABLE_NO_REQ"],
        )


class DrawingRatchetTest(unittest.TestCase):
    def test_bulk_reregistration_of_the_baseline_is_rejected(self) -> None:
        infrastructure = [
            {"capability": capability, "owner": "supervisor", "reason": "整批登记"}
            for capability in self._baseline()
        ]
        findings = capability_ratchet(self._baseline(), self._baseline(), infrastructure)
        self.assertEqual(len(findings), len(infrastructure))
        self.assertEqual(set(_codes(findings)), {"E_DECISION_REOPENED"})
        for finding in findings:
            self.assertIn("冻结基线", finding["message"])

    def test_eleventh_infrastructure_for_one_owner_is_rejected(self) -> None:
        inventory = [f"code:E_BULK{number:02d}" for number in range(1, 12)]
        infrastructure = [
            {"capability": capability, "owner": "supervisor", "reason": "批量"}
            for capability in inventory
        ]
        findings = capability_ratchet(inventory, [], infrastructure)
        self.assertEqual(_codes(findings), ["E_FIELD_OUT_OF_RANGE"])
        self.assertIn("超过 10 条", findings[0]["message"])
        self.assertIn("code:E_BULK11", findings[0]["message"])

    def test_baseline_entries_do_not_block_registration(self) -> None:
        block = {
            "schema": "codist/drawing@7",
            "tasks": [
                {
                    "task_id": "T01",
                    "deliverables": [
                        {
                            "id": "D-01",
                            "kind": "artifact",
                            "name": "src/codist/legacy.py",
                            "infrastructure": {"owner": "supervisor", "reason": "存量交付物"},
                        }
                    ],
                }
            ],
        }
        findings: list[dict[str, str]] = []
        check_capabilities(block, findings, ROOT)
        self.assertEqual(findings, [])

    def test_unclaimed_capability_in_a_drawing_is_rejected(self) -> None:
        block = _block(FIXTURES / "bad" / "drawings" / "DRW-9001.md")
        findings: list[dict[str, str]] = []
        check_capabilities(block, findings, FIXTURES / "bad")
        self.assertEqual(_codes(findings), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("code:E_NOT_IN_BASELINE", findings[0]["message"])

    def test_bad_drawing_fixture_is_rejected_by_the_cli(self) -> None:
        path = FIXTURES / "bad" / "drawings" / "DRW-9001.md"
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = drawing.main([
                "check", "--stage", "list", str(path), "--root", str(FIXTURES / "bad")
            ])
        self.assertEqual(code, 2)
        self.assertIn("E_DELIVERABLE_NO_REQ", out.getvalue())

    def _baseline(self) -> list[str]:
        data = _json(FIXTURES / "baseline.json")
        return [item["capability"] for item in data["items"]]


if __name__ == "__main__":  # pragma: no cover
    unittest.main()

