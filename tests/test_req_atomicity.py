"""AC-97 / REQ-78：原子性候选与结论门（DRW-0013 T04）。

候选清单按 REQ 排序、可复现；每条候选没有结论时注册被拒；明确写
「不需要拆分/合并 + 理由」时放行；把该合并的 REQ 漏成候选不出现也算失败。
注册被拒的证据直接调 ``prd_revision.review_gate``（与注册口同一个函数）。
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.canonical import prd_hash
from codist.prd_duplicates import atomicity_candidates


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _req(req_id: str, *, anchors: list[str], acceptance: list[str], statement: str = "夹具需求。") -> dict:
    return {"req_id": req_id, "statement": statement, "origin": "user",
            "source_refs": anchors, "acceptance": acceptance}


def _prd() -> dict:
    return {
        "schema": "codist/prd@2", "prd_id": "PRD-9202", "revision": 1,
        "title": "原子性夹具", "goal": "夹具",
        "requirements": [
            _req("REQ-41", anchors=["demo/atom#01", "demo/atom#02"], acceptance=["AC-41"]),
            _req("REQ-42", anchors=["demo/atom#03"], acceptance=["AC-42", "AC-43", "AC-44"]),
            _req("REQ-43", anchors=["demo/atom#05"], acceptance=["AC-45"]),
        ],
        "acceptance": [
            {"ac_id": f"AC-{number}", "criterion": "夹具验收。",
             "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_req_atomicity",
                        "expect_exit": 0}}
            for number in range(41, 46)
        ],
        "out_of_scope": [], "undecided": [],
    }


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")


def _write_root(root: Path) -> dict:
    prd = _prd()
    (root / "prd").mkdir(parents=True)
    (root / "prd" / "PRD-9202.md").write_text(
        "# PRD-9202\n\n```codist-prd\n" + json.dumps(prd, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8", newline="\n")
    _write_json(root / "docs" / "plan.milestones.json",
                {"schema": "codist/plan-milestones@1",
                 "prd": {"id": "PRD-9202", "rev": 1, "hash": "0" * 64},
                 "milestones": [{"id": "M3", "scope": "夹具", "after": [],
                                 "from_state": "空", "to_state": "就绪"}]})
    (root / "drawings").mkdir()
    drawing = {"schema": "codist/drawing@2", "drawing_id": "DRW-9202", "revision": 1,
               "title": "夹具图", "milestone": "M3",
               "prd": {"id": "PRD-9202", "rev": 1, "hash": prd_hash(prd)},
               "scope": {"req_refs": ["REQ-41"], "ac_refs": ["AC-41"]}}
    (root / "drawings" / "DRW-9202.md").write_text(
        "# DRW-9202\n\n```codist-drawing\n" + json.dumps(drawing, ensure_ascii=False, indent=2) + "\n```\n",
        encoding="utf-8", newline="\n")
    (root / "reviews").mkdir()
    return {"prd": prd, "drawing": drawing}


def _record(prd: dict, candidates: list[dict]) -> dict:
    return {
        "schema": "codist/prd-review@1",
        "artifact": {"kind": "prd", "id": "PRD-9202", "rev": 1, "hash": prd_hash(prd)},
        "reviewer": {"by": "codex", "read_prd": False, "read_first_extraction": False},
        "atomicity": {"candidates": candidates},
        "architecture": {"verdicts": [
            {"req_id": "REQ-41", "rules": ["R2"], "conclusion": "fit"},
            {"req_id": "REQ-42", "rules": ["R3"], "conclusion": "fit"},
            {"req_id": "REQ-43", "rules": ["R5"], "conclusion": "fit"},
        ]},
        "capabilities": [],
        "blind_extraction": {"at": "2026-10-01T00:00:00Z",
                             "independence_declared": True, "diff": []},
        "architecture_novice": {
            "questions": [{"domain": "scale", "question": "规模？"}],
            "recommendation": {"name": "monolith"}, "alternatives": [],
            "cost_card": {"easy": "简单", "hard": "扩展", "revisit": "当 QPS > 1000"},
            "unknown_answer": False, "assumptions": [], "high_tier": [],
        },
    }


def _write_record(root: Path, record: dict) -> None:
    _write_json(root / "reviews" / "PRD-9202.rev1.review.json", record)


class CandidateGenerationTest(unittest.TestCase):
    def test_candidates_are_sorted_and_reproducible(self) -> None:
        first = atomicity_candidates(_prd()["requirements"])
        second = atomicity_candidates(_prd()["requirements"])
        self.assertEqual(first, second)
        self.assertEqual([row["req_id"] for row in first], ["REQ-41", "REQ-42"])

    def test_each_signal_is_reported(self) -> None:
        rows = {row["req_id"]: row["signals"] for row in atomicity_candidates(_prd()["requirements"])}
        self.assertIn("source_refs", rows["REQ-41"])
        self.assertIn("acceptance", rows["REQ-42"])
        self.assertNotIn("REQ-43", rows)

    def test_compound_long_sentence_is_a_candidate(self) -> None:
        requirements = [_req("REQ-50", anchors=["a#1"], acceptance=["AC-50"],
                             statement="评估器必须只读已存在的产物并且按 id 排序，同时不得写盘，且报告必须可复现。")]
        rows = atomicity_candidates(requirements)
        self.assertEqual([row["req_id"] for row in rows], ["REQ-50"])
        self.assertIn("compound_sentence", rows[0]["signals"])


class RegistrationGateTest(unittest.TestCase):
    def _gate(self, candidates: list[dict], *, record: bool = True) -> list[dict[str, str]]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = _write_root(root)
            if record:
                _write_record(root, _record(data["prd"], candidates))
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(data["drawing"], findings, root)
        return findings

    def test_missing_conclusion_is_rejected(self) -> None:
        findings = self._gate([
            {"req_id": "REQ-41", "signals": ["source_refs"], "conclusion": "", "reason": ""},
            {"req_id": "REQ-42", "signals": ["acceptance"], "conclusion": "keep", "reason": "不需要"},
        ])
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        self.assertTrue(any("REQ-78" in item["message"] for item in findings))

    def test_missing_candidate_is_rejected(self) -> None:
        findings = self._gate([
            {"req_id": "REQ-41", "signals": ["source_refs"], "conclusion": "keep", "reason": "不需要"}
        ])
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-42", findings[0]["message"])

    def test_keep_with_reason_passes(self) -> None:
        findings = self._gate([
            {"req_id": "REQ-41", "signals": ["source_refs"], "conclusion": "keep",
             "reason": "两个锚点指向同一决定，不需要拆分"},
            {"req_id": "REQ-42", "signals": ["acceptance"], "conclusion": "split",
             "reason": "三条验收可独立验收", "owner": "supervisor", "due": "M4"},
        ])
        self.assertEqual(findings, [])

    def test_split_without_owner_or_due_is_rejected(self) -> None:
        findings = self._gate([
            {"req_id": "REQ-41", "signals": ["source_refs"], "conclusion": "split", "reason": "可拆"},
            {"req_id": "REQ-42", "signals": ["acceptance"], "conclusion": "keep", "reason": "不需要"},
        ])
        self.assertEqual(set(_codes(findings)), {"E_DECISION_INCOMPLETE"})
        self.assertTrue(any(item["path"].endswith("/owner") for item in findings))

    def test_missing_record_is_rejected(self) -> None:
        findings = self._gate([], record=False)
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("评审记录", findings[0]["message"])


class ProductionCallTest(unittest.TestCase):
    """W-09/W-10：review_gate_atomicity 必须调用候选生成与结论门。"""

    def test_wrapper_calls_candidate_generator_and_conclusion_gate(self) -> None:
        from unittest import mock

        from codist import evaluate

        requirements = _prd()["requirements"]
        # REQ-42 是机器候选（3 条验收），记录只给 REQ-41 结论 → 必须报缺结论。
        record = {"atomicity": {"candidates": [
            {"req_id": "REQ-41", "signals": ["source_refs"],
             "conclusion": "keep", "reason": "单一判定"}]}}
        findings = evaluate.review_gate_atomicity(record, requirements)
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-42", findings[0]["message"])
        with mock.patch("codist.evaluate.atomicity_candidates", return_value=[]):
            patched = evaluate.review_gate_atomicity(record, requirements)
        self.assertEqual(patched, [])

    def test_wrapper_calls_review_record_atomicity(self) -> None:
        from unittest import mock

        from codist import evaluate

        requirements = _prd()["requirements"]
        record = {"atomicity": {"candidates": [
            {"req_id": "REQ-41", "signals": ["source_refs"],
             "conclusion": "", "reason": ""}]}}
        findings = evaluate.review_gate_atomicity(record, requirements)
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))
        with mock.patch("codist.evaluate.review_record_atomicity", return_value=[]):
            patched = evaluate.review_gate_atomicity(record, requirements)
        self.assertEqual(patched, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
