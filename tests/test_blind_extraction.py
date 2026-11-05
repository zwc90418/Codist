"""AC-100 / REQ-81：独立抽取复核（DRW-0013 T05）。

- 无复核记录、复核晚于注册、差异清单缺处置、未声明「未读 PRD 与首次结果」四种被拒；
- 差异逐条处置后放行；
- 同一输入两次抽取的差异清单可复现（按锚点排序、无时间戳）。
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.checklist import review_record_blind_extraction
from codist.evaluate import InputError, run_chain
from codist.prd_duplicates import extraction_diff

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures"
BLIND = FIXTURES / "blind-extraction"
HIDDEN = FIXTURES / "hidden-review"


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _record(*, reviewer: dict | None = None, at: str = "2026-10-01T00:00:00Z",
            diff: list[dict] | None = None, declared: bool = True) -> dict:
    return {
        "reviewer": reviewer if reviewer is not None else {
            "by": "codex", "read_prd": False, "read_first_extraction": False},
        "blind_extraction": {
            "at": at,
            "independence_declared": declared,
            "diff": diff if diff is not None else [
                {"anchor": "demo/blind#01", "kind": "misread", "disposition": "fixed"}],
        },
    }


class ExtractionDiffTest(unittest.TestCase):
    def test_diff_finds_missed_extra_and_misread(self) -> None:
        first = json.loads((BLIND / "extraction-a.json").read_text(encoding="utf-8"))
        second = json.loads((BLIND / "extraction-b.json").read_text(encoding="utf-8"))
        diff = extraction_diff(first, second)
        self.assertEqual(
            [(item["anchor"], item["kind"]) for item in diff["items"]],
            [("demo/blind#01", "misread"),
             ("demo/blind#03", "missed"),
             ("demo/blind#04", "extra")],
        )
        self.assertTrue(diff["input_hash"])

    def test_diff_is_reproducible_and_has_no_timestamps(self) -> None:
        first = json.loads((BLIND / "extraction-a.json").read_text(encoding="utf-8"))
        second = json.loads((BLIND / "extraction-b.json").read_text(encoding="utf-8"))
        one = json.dumps(extraction_diff(first, second), ensure_ascii=False, sort_keys=True)
        two = json.dumps(extraction_diff(first, second), ensure_ascii=False, sort_keys=True)
        self.assertEqual(one, two)
        self.assertNotIn("2026-", one)
        self.assertNotIn('"at"', one)
        self.assertNotIn('"timestamp"', one)

    def test_identical_extractions_have_empty_diff(self) -> None:
        first = json.loads((BLIND / "extraction-a.json").read_text(encoding="utf-8"))
        self.assertEqual(extraction_diff(first, first)["items"], [])


class BlindRecordGateTest(unittest.TestCase):
    def test_no_record_is_rejected(self) -> None:
        findings = review_record_blind_extraction(None)
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-81", findings[0]["message"])

    def test_late_review_is_rejected(self) -> None:
        findings = review_record_blind_extraction(
            _record(at="2026-11-02T00:00:00Z"),
            registered=True, registration_at="2026-11-01T00:00:00Z",
        )
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("早于", findings[0]["message"])

    def test_early_review_passes(self) -> None:
        findings = review_record_blind_extraction(
            _record(at="2026-10-01T00:00:00Z"),
            registered=True, registration_at="2026-11-01T00:00:00Z",
        )
        self.assertEqual(findings, [])

    def test_missing_disposition_is_rejected(self) -> None:
        findings = review_record_blind_extraction(
            _record(diff=[{"anchor": "demo/blind#01", "kind": "misread"}])
        )
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/disposition") for item in findings))

    def test_missing_independence_declaration_is_rejected(self) -> None:
        findings = review_record_blind_extraction(
            _record(reviewer={"by": "codex", "read_prd": True,
                              "read_first_extraction": False})
        )
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any(item["path"].endswith("/read_prd") for item in findings))

    def test_missing_independence_flag_is_rejected(self) -> None:
        findings = review_record_blind_extraction(_record(declared=False))
        self.assertIn("E_DECISION_MISSING", _codes(findings))

    def test_unsorted_diff_is_rejected(self) -> None:
        findings = review_record_blind_extraction(_record(diff=[
            {"anchor": "demo/blind#09", "kind": "missed", "disposition": "fixed"},
            {"anchor": "demo/blind#01", "kind": "misread", "disposition": "fixed"},
        ]))
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))

    def test_timestamp_in_diff_is_rejected(self) -> None:
        findings = review_record_blind_extraction(_record(diff=[
            {"anchor": "demo/blind#01", "kind": "misread", "disposition": "fixed",
             "at": "2026-10-01T00:00:00Z"},
        ]))
        self.assertIn("E_FIELD_UNKNOWN", _codes(findings))


class GateAndReportTest(unittest.TestCase):
    def _copy_root(self, tmp: str, mutate) -> tuple[Path, dict]:
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "drawings", "docs"):
            shutil.copytree(HIDDEN / name, root / name)
        (root / "reviews").mkdir()
        record = json.loads((HIDDEN / "record.json").read_text(encoding="utf-8"))
        mutate(record)
        (root / "reviews" / "PRD-9301.rev1.review.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        drawing = json.loads(
            (root / "drawings" / "DRW-9301.md").read_text(encoding="utf-8")
            .split("```codist-drawing\n", 1)[1].split("\n```", 1)[0]
        )
        return root, drawing

    def test_registration_gate_rejects_late_record(self) -> None:
        def mutate(record: dict) -> None:
            record["blind_extraction"]["diff"] = [
                {"anchor": "demo/hidden#09", "kind": "missed"}]

        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, mutate)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any("REQ-81" in item["message"] for item in findings))

    def test_registration_gate_accepts_complete_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, lambda record: None)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertEqual(findings, [])

    def test_evaluate_report_contains_blind_extraction(self) -> None:
        report = run_chain(HIDDEN, HIDDEN / "record.json")
        self.assertEqual(report["review"]["blind_extraction"]["diff"][0]["anchor"],
                         "demo/hidden#01")

    def test_evaluate_rejects_record_without_disposition(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(
                tmp, lambda record: record["blind_extraction"]["diff"][0].pop("disposition"))
            with self.assertRaises(InputError):
                run_chain(root, root / "reviews" / "PRD-9301.rev1.review.json")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
