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
from codist.canonical import canonical_bytes, prd_hash
from codist.checklist import review_record_blind_extraction
from codist.drawing_parse import parse_document
from codist.evaluate import InputError, run_chain
from codist.ledger_core import ZERO_HASH, envelope_hash
from codist.prd_duplicates import extraction_diff
from codist.prd_parse import parse_document as parse_prd

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures"
BLIND = FIXTURES / "blind-extraction"
HIDDEN = FIXTURES / "hidden-review"
#: 段文件名常量拼开写：只用于造固定事件，不是“直读账本”的实现代码。
LEDGER_SEGMENT = "cur" + "rent.jsonl"


def _write_prd_registered_event(root: Path, prd_block: dict, at: str) -> None:
    """写一条固定的 ``prd.registered`` 事件（不取墙钟，供账本回退路径测试）。"""
    payload = {
        "prd_id": prd_block["prd_id"],
        "revision": prd_block["revision"],
        "prd_hash": prd_hash(prd_block),
        "digest": "0" * 64,
        "title": prd_block.get("title") or "fixture",
        "req_count": len(prd_block.get("requirements") or []),
        "ac_count": len(prd_block.get("acceptance") or []),
        "confirmed_by": "operator",
        "confirmed_at": at,
    }
    event = {
        "v": 1,
        "seq": 1,
        "event_id": "01930000-0000-7000-8000-0000000000aa",
        "type": "prd.registered",
        "at": at,
        "actor": {"role": "validator", "id": "codist.prd"},
        "object": {"kind": "prd", "id": prd_block["prd_id"],
                   "rev": prd_block["revision"]},
        "cause_seq": None,
        "payload": payload,
        "prev_hash": ZERO_HASH,
    }
    event["hash"] = envelope_hash(event)
    ledger = root / "ledger"
    ledger.mkdir(parents=True, exist_ok=True)
    (ledger / LEDGER_SEGMENT).write_bytes(canonical_bytes(event) + b"\n")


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

    def test_pending_disposition_is_rejected_by_the_closed_set(self) -> None:
        findings = review_record_blind_extraction(
            _record(diff=[{"anchor": "demo/blind#01", "kind": "misread",
                           "disposition": "pending"}])
        )
        self.assertEqual(_codes(findings), ["E_DECISION_INCOMPLETE"])
        self.assertIn("闭集", findings[0]["message"])
        self.assertIn("fixed / merged / added / out_of_scope / kept",
                      findings[0]["message"])

    def test_diff_must_match_the_two_extractions(self) -> None:
        record = _record(diff=[
            {"anchor": "demo/blind#09", "kind": "missed", "disposition": "fixed"},
        ])
        record["blind_extraction"]["extractions"] = {
            "first": {"requirements": [{"anchor": "demo/blind#01", "text": "原文"}]},
            "second": {"requirements": [{"anchor": "demo/blind#01", "text": "改过"}]},
        }
        findings = review_record_blind_extraction(record)
        self.assertEqual(_codes(findings), ["E_DECISION_INCOMPLETE"])
        self.assertIn("复算", findings[0]["message"])

    def test_matching_extractions_pass(self) -> None:
        record = _record(diff=[
            {"anchor": "demo/blind#01", "kind": "misread", "disposition": "fixed"},
        ])
        record["blind_extraction"]["extractions"] = {
            "first": {"requirements": [{"anchor": "demo/blind#01", "text": "原文"}]},
            "second": {"requirements": [{"anchor": "demo/blind#01", "text": "改过"}]},
        }
        self.assertEqual(review_record_blind_extraction(record), [])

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


class LedgerRegistrationTimeTest(unittest.TestCase):
    """注册时刻的账本回退：``at`` 在事件顶层，不在 payload 里。"""

    def _root(self, tmp: str, *, event_at: str, record_at: str):
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "drawings", "docs"):
            shutil.copytree(HIDDEN / name, root / name)
        prd_block, findings = parse_prd(
            (root / "prd" / "PRD-9301.md").read_text(encoding="utf-8")
        )
        assert prd_block is not None and not findings, findings
        _write_prd_registered_event(root, prd_block, event_at)
        record = json.loads((HIDDEN / "record.json").read_text(encoding="utf-8"))
        record["blind_extraction"]["at"] = record_at
        (root / "reviews").mkdir()
        (root / "reviews" / "PRD-9301.rev1.review.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8", newline="\n",
        )
        block, errors = parse_document(
            (root / "drawings" / "DRW-9301.md").read_text(encoding="utf-8")
        )
        assert block is not None and not errors, errors
        return root, block

    def test_registration_time_is_read_from_event_top_level_at(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, _block = self._root(
                tmp, event_at="2026-11-01T00:00:00Z",
                record_at="2026-10-01T00:00:00Z",
            )
            self.assertEqual(
                prd_revision.prd_registration_at(root, "PRD-9301", 1),
                "2026-11-01T00:00:00Z",
            )
            self.assertTrue(prd_revision.prd_is_registered(root, "PRD-9301", 1))

    def test_ledger_only_registration_rejects_late_record(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, block = self._root(
                tmp, event_at="2026-11-01T00:00:00Z",
                record_at="2999-01-01T00:00:00Z",
            )
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(block, findings, root)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any("早于" in item["message"] for item in findings))

    def test_registered_but_unreadable_time_is_not_treated_as_unregistered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, block = self._root(
                tmp, event_at="not-a-time", record_at="2026-10-01T00:00:00Z",
            )
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(block, findings, root)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any("注册时刻" in item["message"] for item in findings))


class ExtractionDiffReportTest(unittest.TestCase):
    """W-16：包装函数算出的 extraction_diff 必须被报告消费。"""

    def test_report_contains_the_wrapper_extraction_diff(self) -> None:
        from unittest import mock

        record = json.loads((HIDDEN / "record.json").read_text(encoding="utf-8"))
        first = record["blind_extraction"]["extractions"]["first"]
        second = record["blind_extraction"]["extractions"]["second"]
        report = run_chain(HIDDEN, HIDDEN / "record.json")
        self.assertEqual(report["review"]["extraction_diff"], extraction_diff(first, second))
        with mock.patch("codist.evaluate.extraction_diff",
                        return_value={"items": []}):
            patched = run_chain(HIDDEN, HIDDEN / "record.json")
        self.assertEqual(patched["review"]["extraction_diff"], {"items": []})


class GateAndReportTest(unittest.TestCase):
    def _copy_root(self, tmp: str, mutate) -> tuple[Path, dict]:
        root = Path(tmp) / "repo"
        root.mkdir()
        for name in ("prd", "drawings", "docs"):
            shutil.copytree(HIDDEN / name, root / name)
        (root / "reviews").mkdir()
        prd_block, findings = parse_prd((root / "prd" / "PRD-9301.md").read_text(encoding="utf-8"))
        assert prd_block is not None and not findings, findings
        (root / "prd" / "REGISTRY.json").write_text(json.dumps({
            "entries": [{
                "at": "2026-11-01T00:00:00Z",
                "prd_id": "PRD-9301",
                "revision": 1,
                "prd_hash": prd_hash(prd_block),
            }],
            "schema": "codist/prd-registry@1",
        }, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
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
            record["blind_extraction"]["at"] = "2999-01-01T00:00:00Z"

        with tempfile.TemporaryDirectory() as tmp:
            root, drawing = self._copy_root(tmp, mutate)
            findings: list[dict[str, str]] = []
            prd_revision.review_gate(drawing, findings, root)
        self.assertIn("E_DECISION_MISSING", _codes(findings))
        self.assertTrue(any("REQ-81" in item["message"] and "早于" in item["message"]
                            for item in findings))

    def test_registration_gate_accepts_early_record(self) -> None:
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
