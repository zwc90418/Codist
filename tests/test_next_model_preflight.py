"""AC-126 / T02：五类缺口与一次列全的内容断言。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist import next as next_cli
from codist import next_model


def _facts(*, reviews=True, dry_run=False, impact=False, pins=None):
    facts = {
        "prd": {"id": "PRD-0001", "revision": 2},
        "arch": {"id": "ARCH-0001", "revision": 1},
        "milestones": {"prd_rev": 2, "arch": {"id": "ARCH-0001", "rev": 1}},
        "drawing": {
            "id": "DRW-0009",
            "revision": 1,
            "milestone": "M1",
            "tasks": [{"task_id": "T01", "title": "第一件", "kind": "build"}],
        },
        "milestone": "M1",
        "task_states": {},
        "milestone_closed": False,
        "reviews": {
            "drawing": {
                "id": "DRW-0009",
                "revision": 1,
                "record": reviews,
                "placeholder": reviews,
            }
        },
        "dry_run": dry_run,
        "impact_record": impact,
        "pins": pins if pins is not None else {"prd": None, "arch": None},
        "prd_document": "prd/PRD-0001.md",
    }
    return facts


class PreflightContentTest(unittest.TestCase):
    def test_all_five_missing_kinds_are_listed_at_once(self) -> None:
        document = next_model.preflight_document(
            _facts(reviews=False, pins={"prd": False, "arch": False})
        )
        kinds = {item["kind"] for item in document["missing"]}
        self.assertEqual(kinds, set(next_model.MISSING_KINDS))
        self.assertEqual(document["schema"], next_model.PREFLIGHT_SCHEMA)
        self.assertEqual(document["stage"], "dispatch")
        self.assertTrue(document["blocked_by"])
        # 一次列全：评审记录与占位是两类，不能只报第一类。
        self.assertTrue(any(item["kind"] == "review_record" for item in document["missing"]))
        self.assertTrue(any(item["kind"] == "placeholder" for item in document["missing"]))
        self.assertTrue(any(item["kind"] == "dry_run" for item in document["missing"]))
        self.assertTrue(any(item["kind"] == "upstream_pin" for item in document["missing"]))
        self.assertTrue(any(item["kind"] == "impact_record" for item in document["missing"]))

    def test_missing_list_is_stably_sorted(self) -> None:
        first = next_model.preflight_document(
            _facts(reviews=False, pins={"prd": False, "arch": False})
        )
        second = next_model.preflight_document(
            _facts(reviews=False, pins={"prd": False, "arch": False})
        )
        self.assertEqual(first, second)
        keys = [(item["kind"], item["object"], item["reason"]) for item in first["missing"]]
        self.assertEqual(keys, sorted(keys))

    def test_review_record_satisfies_the_review_or_placeholder_alternative(self) -> None:
        facts = _facts(reviews=False, dry_run=True, impact=True, pins={"prd": True, "arch": True})
        facts["reviews"] = {
            "drawing": {
                "id": "DRW-0009",
                "revision": 1,
                "record": True,
                "placeholder": False,
            }
        }
        document = next_model.preflight_document(facts)
        kinds = [item["kind"] for item in document["missing"]]
        self.assertNotIn("review_record", kinds)
        self.assertNotIn("placeholder", kinds)

    def test_placeholder_satisfies_the_alternative(self) -> None:
        facts = _facts(reviews=False, dry_run=True, impact=True, pins={"prd": True, "arch": True})
        facts["reviews"] = {
            "drawing": {
                "id": "DRW-0009",
                "revision": 1,
                "record": False,
                "placeholder": True,
            }
        }
        document = next_model.preflight_document(facts)
        self.assertEqual(document["missing"], [])

    def test_candidate_drawing_with_dry_run_is_not_a_gap(self) -> None:
        facts = _facts(dry_run=True, impact=True, pins={"prd": True, "arch": True})
        facts["drawing"] = None
        facts["drawing_candidate"] = {
            "id": "DRW-0009",
            "revision": 1,
        }
        document = next_model.preflight_document(facts)
        self.assertEqual(document["stage"], "drawing")
        kinds = [item["kind"] for item in document["missing"]]
        self.assertNotIn("dry_run", kinds)

    def test_bad_upstream_pin_is_an_explicit_gap(self) -> None:
        facts = _facts(dry_run=True, impact=True, pins={"prd": False, "arch": True})
        kinds = [item["kind"] for item in next_model.missing_artifacts(facts)]
        self.assertIn("upstream_pin", kinds)

    def test_unregistered_prd_document_still_reports_review_gap(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "prd").mkdir()
            block = {
                "schema": "codist/prd@2",
                "prd_id": "PRD-0001",
                "revision": 1,
                "title": "fixture",
                "requirements": [],
                "acceptance": [],
            }
            (root / "prd" / "PRD-0001.md").write_text(
                "# fixture\n\n```codist-prd\n"
                + json.dumps(block, ensure_ascii=False, indent=2)
                + "\n```\n",
                encoding="utf-8",
                newline="\n",
            )
            facts = next_cli.collect_facts(root)
            document = next_model.preflight_document(facts)
            kinds = {item["kind"] for item in document["missing"]}
            self.assertEqual(document["stage"], "prd")
            self.assertIn("review_record", kinds)
            self.assertIn("placeholder", kinds)

    def test_blocked_reasons_are_not_empty_and_deterministic(self) -> None:
        facts = _facts(reviews=False, pins={"prd": False, "arch": False})
        first = next_model.blocked_reasons("dispatch", facts)
        second = next_model.blocked_reasons("dispatch", facts)
        self.assertEqual(first, second)
        self.assertTrue(first)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
