"""图纸自证与产物闭包收据（AC-88 / REQ-69、AC-90 / REQ-71）。

14 组反例夹具在 ``tests/fixtures/executability/``：每组是一份完整 ``@3`` 机器块，
逐组经“附挂检查器 + 语义检查”跑一遍，必须给出对应的判据码；另有三组放行对照
（正常图、``resolution_by`` 双属主、``e2e`` 可选段）。01/03 属产物闭包层（L1.5），
其余 12 组属于自证层。``@2`` 及更早只读兼容，不跑这两层，所以同一份图降到 ``@2``
必须不再报严判码。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.drawing import run_attached_checks, validate_machine
from codist.drawing_checks import run_checks
from codist.drawing_selfproof import check_selfproof

from tests.drawing_support import (
    STRICT_ENTRY2_CMD,
    strict_drawing,
    strict_prd_block,
    two_task_drawing,
)
from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "executability"
PRD = json.loads((FIXTURES / "prd.json").read_text(encoding="utf-8"))
#: 本层（REQ-62 / REQ-69 / REQ-71）的判据码；附挂检查器报的别的层不参与夹具比对。
STRICT_CODES = frozenset({
    "E_DELIVERABLE_NO_REQ",
    "E_AC_NOT_EXECUTED",
    "E_ENTRY_CREATOR_UNKNOWN",
    "E_ENTRY_CREATOR_NOT_AUTHORITY",
    "E_ENTRY_CROSS_AUTHORITY",
    "E_STEP_CMD_UNRESOLVED",
    "E_WIRING_UNWALKED",
    "E_E2E_MISMATCH",
    "E_STEP_USES_LATER_ENTRYPOINT",
    "E_DEPENDS_CYCLE",
    "E_PREREQUISITE_UNKNOWN",
    "E_ARTIFACT_UNPRODUCED",
    "E_CONSUME_OUTSIDE_DEPENDENCY",
    "E_STEP_CONSUMES_BEFORE_PRODUCE",
    "E_ARTIFACT_UNUSED",
    "W_ARTIFACT_UNUSED_EXEMPT",
    "E_TRACE_WITHOUT_ARTIFACT",
    "W_ORDER_DECLARED_ONLY",
})

#: 14 组夹具的固定清单（对应设计 §1.1 的场景名；01/03 属 REQ-71 产物层，
#: 07 属 REQ-65 里程碑层）。
FIXTURE_NAMES = (
    "01-missing-producer",
    "02-later-symbol",
    "03-unused-deliverable",
    "04-req-without-deliverable",
    "04b-ac-not-executed",
    "05a-hidden-cycle",
    "05b-self-accept",
    "05c-fake-version",
    "06a-wiring-unwalked",
    "06b-step-without-edge",
    "07-scope-m2-req",
    "08-unknown-creator",
    "10-e2e-mismatch",
    "11-creator-relabeled",
)
MILESTONE_CODES = frozenset({"E_TRACE_OUT_OF_SCOPE"})


def fixture_codes(block: dict, plan: dict | None = None) -> list[str]:
    findings: list[dict[str, str]] = []
    if plan is not None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "plan.milestones.json").write_text(json.dumps({
                "milestones": [{"id": "M1", "after": []}, {"id": "M2", "after": ["M1"]}],
                "requirement_milestone": plan,
            }, ensure_ascii=False), encoding="utf-8")
            prd_revision.check_milestone(block, findings, root)
    else:
        run_attached_checks(block, findings, root=FIXTURES)
        run_checks(block, PRD, findings)
    allowed = STRICT_CODES | MILESTONE_CODES
    return sorted(item["code"] for item in findings if item["code"] in allowed)


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


class ExecutabilityFixtureTest(unittest.TestCase):
    def test_fourteen_fixtures_are_rejected_with_expected_codes(self) -> None:
        names = sorted(
            path.stem for path in FIXTURES.glob("[0-9][0-9]*.json")
        )
        self.assertEqual(tuple(names), FIXTURE_NAMES)
        for name in names:
            item = fixture(name)
            with self.subTest(fixture=name):
                codes = fixture_codes(item["block"], item.get("plan"))
                self.assertEqual(codes, sorted(item["expected_codes"]))
                self.assertTrue(codes, "每组反例都必须被拒并给出判据")

    def test_fixtures_pin_this_prd_and_are_at3(self) -> None:
        for path in sorted(FIXTURES.glob("[0-9][0-9]*.json")):
            item = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(fixture=path.stem):
                self.assertEqual(item["block"]["prd"]["id"], PRD["prd_id"])
                self.assertEqual(item["block"]["prd"]["rev"], PRD["revision"])
                self.assertEqual(item["block"]["schema"], "codist/drawing@3")

    def test_valid_drawing_passes_the_strict_layer(self) -> None:
        self.assertEqual(fixture_codes(strict_drawing()), [])

    def test_resolution_by_allows_non_owner_creator(self) -> None:
        block = two_task_drawing()
        entry = block["architecture"]["entrypoints"][1]
        entry["created_by"] = "T01"  # demo.late#run 的属主是 T02
        self.assertIn(
            "E_ENTRY_CREATOR_NOT_AUTHORITY",
            fixture_codes(block),
            "改 created_by 不留 resolution_by 必须被拒",
        )
        entry["resolution_by"] = "T02"
        self.assertEqual(fixture_codes(block), [])

    def test_resolution_by_must_name_a_real_task(self) -> None:
        block = two_task_drawing()
        block["architecture"]["entrypoints"][1]["created_by"] = "T01"
        block["architecture"]["entrypoints"][1]["resolution_by"] = "T02 负责解析"
        self.assertIn("E_ENTRY_CREATOR_NOT_AUTHORITY", fixture_codes(block))
        block["architecture"]["entrypoints"][1]["resolution_by"] = "T99"
        self.assertIn("E_ENTRY_CREATOR_NOT_AUTHORITY", fixture_codes(block))

    def test_e2e_optional_segment_is_same_signature(self) -> None:
        block = strict_drawing()
        block["architecture"]["entrypoints"][0]["e2e"]["cmd"] = (
            "{python} -m codist.demo run [--json]"
        )
        self.assertEqual(fixture_codes(block), [])

    def test_at2_is_read_only_and_not_judged(self) -> None:
        block = strict_drawing()
        block["schema"] = "codist/drawing@2"
        self.assertEqual(fixture_codes(block), [])

    def test_entrypoint_e2e_must_match_invoke(self) -> None:
        block = strict_drawing()
        block["architecture"]["entrypoints"][0]["e2e"]["cmd"] = STRICT_ENTRY2_CMD
        self.assertEqual(fixture_codes(block), ["E_E2E_MISMATCH"])

    def test_public_validator_runs_the_strict_layer(self) -> None:
        """证明判定接进了 ``validate_machine``，不是只存在于测试辅助函数里。"""
        block = strict_drawing()
        block["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_unrelated"
        findings = validate_machine(block, stage="list", prd_block=PRD, root=FIXTURES)
        self.assertIn("E_AC_NOT_EXECUTED", [item["code"] for item in findings])

    def test_prd_version_may_come_from_the_registry(self) -> None:
        block = strict_drawing()
        block["tasks"][0]["prerequisite"] = ["prd_registered(PRD-0001,999)"]
        findings: list[dict[str, str]] = []
        check_selfproof(block, PRD, findings, prd_versions={999})
        self.assertNotIn("E_PREREQUISITE_UNKNOWN", [item["code"] for item in findings])


class ModuleResolutionTest(unittest.TestCase):
    """``E_STEP_CMD_UNRESOLVED`` 的“已声明模块 path_prefix”口径。

    判定实现早先只把目录前缀翻成点号模块名；单文件前缀会拼成 ``codist.plan.py``，
    于是“已声明模块”的命令永远解析不到。§8.16 的口径是“已声明模块 path_prefix
    下的模块”，两种前缀都算已声明；这里锁住文件前缀能解析、未声明模块仍被拒。
    """

    def _block(self, prefix: str, command: str) -> dict:
        block = strict_drawing()
        for module in block["architecture"]["modules"]:
            module["path_prefix"] = prefix
        block["tasks"][0]["steps"].append({
            "n": 99,
            "action": "在已声明模块上跑一条命令",
            "run": {"id": "C-99", "cmd": command, "expect_exit": 0},
        })
        return block

    def test_file_prefix_resolves_its_module_command(self) -> None:
        block = self._block("src/codist/demo.py", "{python} -m codist.demo other")
        self.assertNotIn("E_STEP_CMD_UNRESOLVED", fixture_codes(block))

    def test_directory_prefix_still_resolves(self) -> None:
        block = self._block("src/codist/demo", "{python} -m codist.demo other")
        self.assertNotIn("E_STEP_CMD_UNRESOLVED", fixture_codes(block))

    def test_undeclared_module_is_still_rejected(self) -> None:
        block = self._block("src/codist/demo.py", "{python} -m codist.unknown other")
        self.assertIn("E_STEP_CMD_UNRESOLVED", fixture_codes(block))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
