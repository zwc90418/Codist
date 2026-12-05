"""AC-98 / REQ-79：架构契合 warning 与 rule/结论门（DRW-0013 T04）。

- REQ 显式引用不存在的模块/层/码只给 warning（不拒）；
- 评审记录缺 rule 编号或结论时注册被拒；
- 架构冲突被驳回但既未改也未立欠账的 REQ 不得注册；
- 驳回时改（changed）或立欠账（owner+due）放行。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.arch_review import fit_findings
from codist.canonical import prd_hash
from codist.checklist import review_record_arch_fit

from tests.support import ROOT

PRD_REVIEW = ROOT / "tests" / "fixtures" / "prd-review"

KNOWN_MODULES = {"checklist", "prd_revision", "evaluate", "drawing"}
KNOWN_LAYERS = {"domain", "service", "io", "cli", "adapter", "agent"}
KNOWN_CODES = {"E_FIELD_MISSING", "E_DECISION_MISSING"}


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _req(req_id: str, statement: str) -> dict:
    return {"req_id": req_id, "statement": statement, "origin": "user",
            "source_refs": ["demo/fit#01"], "acceptance": ["AC-41"]}


class FitWarningTest(unittest.TestCase):
    def test_unknown_module_layer_and_code_are_warnings(self) -> None:
        requirements = [
            _req("REQ-41", "规则在模块 `codist.not_a_module` 的 `bogus` 层，"
                            "以 `E_NOT_A_CODE` 拒绝，并且模块 `checklist` 已存在。")
        ]
        findings = fit_findings(requirements, KNOWN_MODULES, KNOWN_LAYERS, KNOWN_CODES)
        self.assertEqual(set(_codes(findings)), {"E_REQ_REF_UNKNOWN"})
        self.assertTrue(all(item["severity"] == "warn" for item in findings))
        messages = " ".join(item["message"] for item in findings)
        self.assertIn("REQ-79", messages)
        self.assertIn("codist.not_a_module", messages)
        self.assertIn("bogus", messages)
        self.assertIn("E_NOT_A_CODE", messages)
        self.assertNotIn("checklist", messages)

    def test_known_references_have_no_findings(self) -> None:
        requirements = [_req("REQ-41", "规则在模块 `codist.checklist` 的 `domain` 层，"
                                       "以 `E_FIELD_MISSING` 拒绝。")]
        self.assertEqual(fit_findings(requirements, KNOWN_MODULES, KNOWN_LAYERS, KNOWN_CODES), [])


class RecordGateTest(unittest.TestCase):
    def _record(self) -> dict:
        return {"architecture": {"verdicts": [
            {"req_id": "REQ-41", "rules": ["R2", "R5"], "conclusion": "fit"},
            {"req_id": "REQ-42", "rules": ["R3"], "conclusion": "rejected",
             "debt": {"owner": "supervisor", "due": "M4"}},
            {"req_id": "REQ-43", "rules": ["R1"], "conclusion": "rejected", "changed": True},
        ]}}

    def test_complete_record_passes(self) -> None:
        self.assertEqual(
            review_record_arch_fit(self._record(), ["REQ-41", "REQ-42", "REQ-43"]), []
        )

    def test_missing_rule_is_rejected(self) -> None:
        record = self._record()
        record["architecture"]["verdicts"][0]["rules"] = []
        findings = review_record_arch_fit(record, ["REQ-41", "REQ-42", "REQ-43"])
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertIn("R1–R22", findings[0]["message"])

    def test_unknown_rule_number_is_rejected(self) -> None:
        record = self._record()
        record["architecture"]["verdicts"][0]["rules"] = ["R99"]
        findings = review_record_arch_fit(record, ["REQ-41", "REQ-42", "REQ-43"])
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))

    def test_missing_conclusion_is_rejected(self) -> None:
        record = self._record()
        record["architecture"]["verdicts"][0]["conclusion"] = ""
        findings = review_record_arch_fit(record, ["REQ-41", "REQ-42", "REQ-43"])
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))

    def test_rejected_without_change_or_debt_is_rejected(self) -> None:
        record = self._record()
        record["architecture"]["verdicts"][1].pop("debt")
        findings = review_record_arch_fit(record, ["REQ-41", "REQ-42", "REQ-43"])
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-42", findings[0]["message"])

    def test_missing_verdict_for_a_req_is_rejected(self) -> None:
        findings = review_record_arch_fit(self._record(), ["REQ-41", "REQ-42", "REQ-43", "REQ-44"])
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-44", findings[0]["message"])


class RegistrationGateTest(unittest.TestCase):
    def _root(self, tmp: str, *, rules: list[str]) -> tuple[Path, dict, dict]:
        root = Path(tmp)
        prd = {"schema": "codist/prd@2", "prd_id": "PRD-9203", "revision": 1,
               "title": "架构契合夹具", "goal": "夹具",
               "requirements": [_req("REQ-41", "夹具需求。")],
               "acceptance": [{"ac_id": "AC-41", "criterion": "夹具验收。",
                               "verify": {"kind": "command",
                                          "cmd": "{python} -m unittest tests.test_req_architecture_fit",
                                          "expect_exit": 0}}],
               "out_of_scope": [], "undecided": []}
        (root / "prd").mkdir()
        (root / "prd" / "PRD-9203.md").write_text(
            "# PRD-9203\n\n```codist-prd\n" + json.dumps(prd, ensure_ascii=False, indent=2) + "\n```\n",
            encoding="utf-8", newline="\n")
        (root / "docs").mkdir()
        (root / "docs" / "plan.milestones.json").write_text(
            json.dumps({"milestones": [{"id": "M3", "after": []}]}), encoding="utf-8")
        (root / "drawings").mkdir()
        drawing = {"schema": "codist/drawing@2", "drawing_id": "DRW-9203", "revision": 1,
                   "title": "夹具图", "milestone": "M3",
                   "prd": {"id": "PRD-9203", "rev": 1, "hash": prd_hash(prd)},
                   "scope": {"req_refs": ["REQ-41"], "ac_refs": ["AC-41"]}}
        (root / "drawings" / "DRW-9203.md").write_text(
            "# DRW-9203\n\n```codist-drawing\n" + json.dumps(drawing, ensure_ascii=False, indent=2) + "\n```\n",
            encoding="utf-8", newline="\n")
        (root / "reviews").mkdir()
        record = {
            "artifact": {"kind": "prd", "id": "PRD-9203", "rev": 1, "hash": prd_hash(prd)},
            "reviewer": {"by": "codex", "read_prd": False, "read_first_extraction": False},
            "atomicity": {"candidates": []},
            "architecture": {"verdicts": [
                {"req_id": "REQ-41", "rules": rules, "conclusion": "fit"}]},
            "capabilities": [],
            "blind_extraction": {"at": "2026-10-01T00:00:00Z",
                                 "independence_declared": True, "diff": []},
            "architecture_novice": {
                "questions": [{"domain": "scale", "question": "规模？"}],
                "recommendation": {"name": "monolith"}, "alternatives": [],
                "cost_card": {"easy": "简单", "hard": "扩展", "revisit": "当 QPS > 1000"},
                "unknown_answer": False, "assumptions": [], "high_tier": []},
        }
        (root / "reviews" / "PRD-9203.rev1.review.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        return root, drawing, record

    def test_missing_rule_blocks_registration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing, _ = self._root(tmp, rules=[])
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertTrue(any("REQ-79" in item["message"] for item in findings))

    def test_complete_record_passes_the_same_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing, _ = self._root(tmp, rules=["R2", "R5"])
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertEqual(findings, [])


class ProductionCallTest(unittest.TestCase):
    """W-11/W-12：包装函数必须真的调用 fit_findings 与 review_record_arch_fit。"""

    def _record(self, *, rules: list[str]) -> dict:
        return {
            "architecture": {"verdicts": [
                {"req_id": "REQ-41", "rules": rules, "conclusion": "fit"}]},
            "architecture_novice": {
                "questions": [{"domain": "scale", "question": "规模？"}],
                "recommendation": {"name": "monolith"}, "alternatives": [],
                "cost_card": {"easy": "简单", "hard": "扩展", "revisit": "当 QPS > 1000"},
                "unknown_answer": False, "assumptions": [], "high_tier": [],
                "mode": "standard",
            },
        }

    def test_wrapper_consumes_fit_findings(self) -> None:
        from unittest import mock

        from codist import evaluate

        requirements = [_req("REQ-41", "模块 `codist.not_a_module` 的 `bogus` 层，"
                                        "以 `E_NOT_A_CODE` 拒绝。")]
        drawings = [{"architecture": {
            "modules": [{"id": "checklist"}], "layers": [{"id": "domain"}]}}]
        result = evaluate.review_gate_architecture(
            self._record(rules=["R2"]), requirements, drawings
        )
        self.assertTrue(result["warnings"])
        with mock.patch("codist.arch_review.fit_findings", return_value=[]):
            patched = evaluate.review_gate_architecture(
                self._record(rules=["R2"]), requirements, drawings
            )
        self.assertEqual(patched["warnings"], [])

    def test_wrapper_calls_review_record_arch_fit(self) -> None:
        from unittest import mock

        from codist import evaluate

        requirements = [_req("REQ-41", "夹具需求。")]
        drawings = [{"architecture": {
            "modules": [{"id": "checklist"}], "layers": [{"id": "domain"}]}}]
        record = self._record(rules=[])
        findings = evaluate.review_gate_architecture(record, requirements, drawings)["findings"]
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        with mock.patch("codist.evaluate.review_record_arch_fit", return_value=[]):
            patched = evaluate.review_gate_architecture(
                record, requirements, drawings
            )["findings"]
        self.assertNotIn("E_DECISION_INCOMPLETE", _codes(patched))


    def test_report_consumes_fit_warnings(self) -> None:
        from unittest import mock

        from codist import evaluate

        report = evaluate.run_chain(PRD_REVIEW, PRD_REVIEW / "record.json")
        warnings = report["review"]["architecture_warnings"]
        self.assertTrue(warnings)
        self.assertTrue(all(item["severity"] == "warn" for item in warnings))
        with mock.patch("codist.arch_review.fit_findings", return_value=[]):
            patched = evaluate.run_chain(PRD_REVIEW, PRD_REVIEW / "record.json")
        self.assertEqual(patched["review"]["architecture_warnings"], [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
