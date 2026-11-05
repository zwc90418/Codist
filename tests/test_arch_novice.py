"""AC-108 / REQ-89：非专家架构问答（DRW-0013 T06）。

- 问超过 5 个问题、无成本卡、无 driver 上高档、minimal 无豁免各自被拒；
- 用户说“全按推荐”时可落默认并记录假设与推翻条件；
- 同一输入两次输出一致。
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.arch_review import MAX_QUESTIONS, minimal_mode, novice_choice

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "arch-novice"


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _valid() -> dict:
    return {
        "questions": [
            {"domain": "scale", "question": "规模？"},
            {"domain": "concurrency", "question": "并发？"},
            {"domain": "integration", "question": "集成？"},
            {"domain": "deploy", "question": "部署？"},
            {"domain": "future", "question": "未来变化？"},
        ],
        "recommendation": {"name": "monolith"},
        "alternatives": [{"name": "modular-monolith"}],
        "cost_card": {"easy": "部署简单", "hard": "扩展受限", "revisit": "当 QPS > 1000 时"},
        "unknown_answer": False,
        "assumptions": [],
        "high_tier": [],
        "mode": "minimal",
        "components": ["cli", "store"],
        "concurrency": False,
        "deployments": 1,
        "waiver_reason": "单机工具，无并发",
    }


class NoviceChoiceTest(unittest.TestCase):
    def test_complete_record_passes(self) -> None:
        self.assertEqual(novice_choice(_valid()), [])

    def test_more_than_five_questions_is_rejected(self) -> None:
        record = _valid()
        record["questions"].append({"domain": "scale", "question": "第六问？"})
        record["questions"].append({"domain": "scale", "question": "第七问？"})
        findings = novice_choice(record)
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(findings))
        self.assertIn(str(MAX_QUESTIONS), findings[0]["message"])

    def test_unknown_domain_is_rejected(self) -> None:
        record = _valid()
        record["questions"][0]["domain"] = "budget"
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(novice_choice(record)))

    def test_missing_recommendation_is_rejected(self) -> None:
        record = _valid()
        record.pop("recommendation")
        self.assertIn("E_DECISION_MISSING", _codes(novice_choice(record)))

    def test_two_alternatives_are_rejected(self) -> None:
        record = _valid()
        record["alternatives"].append({"name": "microservices"})
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(novice_choice(record)))

    def test_missing_cost_card_is_rejected(self) -> None:
        record = _valid()
        record.pop("cost_card")
        self.assertIn("E_DECISION_MISSING", _codes(novice_choice(record)))

    def test_missing_cost_card_field_is_rejected(self) -> None:
        record = _valid()
        record["cost_card"].pop("hard")
        findings = novice_choice(record)
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/hard") for item in findings))

    def test_unknown_answer_without_defaults_is_rejected(self) -> None:
        record = _valid()
        record["unknown_answer"] = True
        findings = novice_choice(record)
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertIn("REQ-89", findings[0]["message"])

    def test_all_recommended_defaults_with_revisit_pass(self) -> None:
        record = _valid()
        record["unknown_answer"] = True
        record["assumptions"] = [
            {"assumption": "规模按单机处理", "revisit": "当 QPS > 1000 时重新评估"},
        ]
        self.assertEqual(novice_choice(record), [])

    def test_high_tier_without_driver_is_rejected(self) -> None:
        record = _valid()
        record["high_tier"] = [{"pattern": "service", "driver": "", "cost": "高",
                                "adr": "ADR-001"}]
        findings = novice_choice(record)
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/driver") for item in findings))

    def test_high_tier_in_recommendation_needs_a_pattern_entry(self) -> None:
        record = _valid()
        record["recommendation"] = {"name": "service"}
        findings = novice_choice(record)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertIn("service", findings[-1]["message"])

    def test_high_tier_with_driver_cost_and_adr_passes(self) -> None:
        record = _valid()
        record["recommendation"] = {"name": "service"}
        record["high_tier"] = [{"pattern": "service", "driver": "独立扩缩容",
                                "cost": "运维复杂", "adr": "ADR-001"}]
        self.assertEqual(novice_choice(record), [])

    def test_output_is_deterministic(self) -> None:
        record = _valid()
        record.pop("cost_card")
        first = json.dumps(novice_choice(record), ensure_ascii=False, sort_keys=True)
        second = json.dumps(novice_choice(copy.deepcopy(record)), ensure_ascii=False, sort_keys=True)
        self.assertEqual(first, second)


class MinimalModeTest(unittest.TestCase):
    def test_valid_minimal_passes(self) -> None:
        self.assertEqual(minimal_mode(_valid()), [])

    def test_more_than_three_components_is_rejected(self) -> None:
        record = _valid()
        record["components"] = ["cli", "store", "queue", "worker"]
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(minimal_mode(record)))

    def test_concurrency_is_rejected(self) -> None:
        record = _valid()
        record["concurrency"] = True
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(minimal_mode(record)))

    def test_multiple_deployments_are_rejected(self) -> None:
        record = _valid()
        record["deployments"] = 2
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(minimal_mode(record)))

    def test_missing_concurrency_is_rejected(self) -> None:
        record = _valid()
        record.pop("concurrency")
        findings = minimal_mode(record)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/concurrency") for item in findings))

    def test_missing_deployments_is_rejected(self) -> None:
        record = _valid()
        record.pop("deployments")
        findings = minimal_mode(record)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/deployments") for item in findings))

    def test_no_concurrency_may_be_explicitly_named(self) -> None:
        record = _valid()
        record["concurrency"] = "single"
        record["deployments"] = "single"
        self.assertEqual(minimal_mode(record), [])

    def test_invalid_types_are_rejected(self) -> None:
        record = _valid()
        record["concurrency"] = {"value": False}
        record["deployments"] = True
        findings = minimal_mode(record)
        self.assertEqual(set(_codes(findings)), {"E_TYPE_MISMATCH"})
        paths = {item["path"] for item in findings}
        self.assertTrue(any(path.endswith("/concurrency") for path in paths))
        self.assertTrue(any(path.endswith("/deployments") for path in paths))

    def test_missing_waiver_reason_is_rejected(self) -> None:
        record = _valid()
        record.pop("waiver_reason")
        findings = minimal_mode(record)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertIn("豁免理由", findings[0]["message"])

    def test_standard_mode_is_not_judged_here(self) -> None:
        record = _valid()
        record["mode"] = "standard"
        record["concurrency"] = True
        self.assertEqual(minimal_mode(record), [])


class RegistrationGateTest(unittest.TestCase):
    def _copy_root(self, tmp: str, mutate) -> tuple[Path, dict]:
        import shutil

        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "drawings", "docs"):
            shutil.copytree(FIXTURES / name, root / name)
        (root / "reviews").mkdir()
        record = json.loads((FIXTURES / "record.json").read_text(encoding="utf-8"))
        mutate(record)
        (root / "reviews" / "PRD-9401.rev1.review.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        drawing = json.loads(
            (root / "drawings" / "DRW-9401.md").read_text(encoding="utf-8")
            .split("```codist-drawing\n", 1)[1].split("\n```", 1)[0]
        )
        return root, drawing

    def test_gate_rejects_record_without_cost_card(self) -> None:
        def mutate(record: dict) -> None:
            record["architecture_novice"].pop("cost_card")

        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, mutate)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any("REQ-89" in item["message"] for item in findings))

    def test_gate_rejects_six_questions(self) -> None:
        def mutate(record: dict) -> None:
            record["architecture_novice"]["questions"] = [
                {"domain": "scale", "question": f"问题 {number}？"} for number in range(6)
            ]

        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, mutate)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_FIELD_OUT_OF_RANGE", _codes(findings))

    def test_gate_accepts_valid_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, lambda record: None)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertEqual(findings, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
