"""AC-99 / REQ-80：中间能力清单与归宿（DRW-0013 T05）。

- 评审记录必须列出 ``capabilities[]``，每条给归宿（new_req / merge / infrastructure）；
- ``infrastructure`` 必须有 owner 与理由；
- 能力必须出现在某张图的 ``produces[]`` 或 infrastructure 索引里，否则收口被拒；
- 评估器输出含这些条目的待评审清单。
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from codist import prd_revision
from codist.checklist import review_record_capabilities
from codist.evaluate import InputError, run_chain

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "hidden-review"


def _codes(findings: list[dict[str, str]]) -> list[str]:
    return [item["code"] for item in findings]


def _record() -> dict:
    return {
        "capabilities": [
            {"id": "cache", "name": "缓存", "disposition": "infrastructure",
             "owner": "supervisor", "reason": "由 DRW-9301 produces 登记"},
            {"id": "queue", "name": "队列", "disposition": "new_req", "ref": "REQ-941"},
        ]
    }


def _block(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    return json.loads(text.split("```codist-prd\n", 1)[1].split("\n```", 1)[0])


class CapabilityRecordTest(unittest.TestCase):
    def test_complete_list_passes_when_produced(self) -> None:
        self.assertEqual(review_record_capabilities(_record(), {"cache", "queue"}), [])

    def test_missing_capability_segment_is_rejected(self) -> None:
        findings = review_record_capabilities({"capabilities": None}, set())
        self.assertEqual(_codes(findings), ["E_DECISION_MISSING"])
        self.assertIn("REQ-80", findings[0]["message"])

    def test_invalid_disposition_is_rejected(self) -> None:
        record = _record()
        record["capabilities"][0]["disposition"] = "maybe"
        findings = review_record_capabilities(record, {"cache", "queue"})
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))

    def test_infrastructure_without_owner_or_reason_is_rejected(self) -> None:
        record = _record()
        record["capabilities"][0].pop("owner")
        record["capabilities"][0].pop("reason")
        findings = review_record_capabilities(record, {"cache", "queue"})
        self.assertEqual(set(_codes(findings)), {"E_DECISION_INCOMPLETE"})
        self.assertTrue(any(item["path"].endswith("/owner") for item in findings))

    def test_new_req_without_requirement_ref_is_rejected(self) -> None:
        record = _record()
        record["capabilities"][1].pop("ref")
        findings = review_record_capabilities(record, {"cache", "queue"})
        self.assertIn("E_DECISION_INCOMPLETE", _codes(findings))

    def test_capability_without_producer_is_rejected(self) -> None:
        findings = review_record_capabilities(_record(), {"cache"})
        self.assertEqual(_codes(findings), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("queue", findings[0]["message"])

    def test_infrastructure_still_needs_a_producer_registration(self) -> None:
        findings = review_record_capabilities(_record(), {"queue"})
        self.assertEqual(_codes(findings), ["E_DELIVERABLE_NO_REQ"])
        self.assertIn("cache", findings[0]["message"])


class GateAndReportTest(unittest.TestCase):
    def _copy_root(self, tmp: str, *, mutate_record=None) -> tuple[Path, dict]:
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "drawings", "docs"):
            shutil.copytree(FIXTURES / name, root / name)
        (root / "reviews").mkdir()
        record = json.loads((FIXTURES / "record.json").read_text(encoding="utf-8"))
        if mutate_record is not None:
            mutate_record(record)
        (root / "reviews" / "PRD-9301.rev1.review.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        drawing = json.loads(
            (root / "drawings" / "DRW-9301.md").read_text(encoding="utf-8")
            .split("```codist-drawing\n", 1)[1].split("\n```", 1)[0]
        )
        return root, drawing

    def test_gate_rejects_a_capability_without_a_producer(self) -> None:
        def mutate(record: dict) -> None:
            record["capabilities"] = [{"id": "queue", "name": "队列",
                                       "disposition": "infrastructure",
                                       "owner": "supervisor", "reason": "未生产"}]

        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, mutate_record=mutate)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_DELIVERABLE_NO_REQ", _codes(findings))
        self.assertTrue(any("REQ-80" in item["message"] for item in findings))

    def test_gate_accepts_a_complete_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertEqual(findings, [])

    def test_evaluate_report_carries_the_capability_list(self) -> None:
        report = run_chain(FIXTURES, FIXTURES / "record.json")
        self.assertEqual([row["id"] for row in report["review"]["capabilities"]], ["cache"])
        self.assertEqual(report["machine"]["failed"], 0)

    def test_evaluate_rejects_a_bad_capability_record(self) -> None:
        with self.assertRaises(InputError):
            run_chain(FIXTURES, FIXTURES / "bad" / "record.json")


class ProductionCallTest(unittest.TestCase):
    """W-14/W-15：review_gate_capabilities 必须调用两个纯函数。"""

    def test_wrapper_calls_capability_and_blind_validators(self) -> None:
        from unittest import mock

        from codist import evaluate

        drawings = [{"drawing_id": "DRW-9301", "tasks": [{
            "task_id": "T01", "deliverables": [{
                "id": "D-01", "produces": [{"kind": "capability", "ref": "cache"}]}]}]}]
        record = {
            "capabilities": [{"id": "queue", "name": "队列",
                              "disposition": "infrastructure",
                              "owner": "supervisor", "reason": "未生产"}],
            "blind_extraction": {
                "at": "2026-10-01T00:00:00Z",
                "independence_declared": True,
                "diff": [{"anchor": "demo/hidden#01", "kind": "misread",
                          "disposition": "pending"}],
            },
        }
        findings = evaluate.review_gate_capabilities(record, drawings)["findings"]
        codes = _codes(findings)
        self.assertIn("E_DELIVERABLE_NO_REQ", codes)
        self.assertIn("E_DECISION_INCOMPLETE", codes)
        with mock.patch("codist.evaluate.review_record_capabilities", return_value=[]), \
                mock.patch("codist.evaluate.review_record_blind_extraction", return_value=[]):
            patched = evaluate.review_gate_capabilities(record, drawings)["findings"]
        self.assertEqual(patched, [])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
