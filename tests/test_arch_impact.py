"""REQ-97 / AC-117：``impact@1`` 记录形状、成对生效、最新一条、缺记录按 major。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import arch_impact

from tests import design_chain_support as support


def codes(findings):
    return support.codes(findings)


def valid_record(**overrides):
    record = arch_impact.make_record(
        value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
        level="minor",
        affected={"components": ["review"], "modules": ["arch_impact"],
                  "milestones": ["M4"], "drawings": []},
        diff=support.empty_diff(3, 4),
        summary="rev4 只增模块",
        rationale="模块只增不删，M4/M5 的需求归属重切",
        decided_by="supervisor",
        at=support.FIXED_AT,
        capability_ref="operator@2026-11-05:authorize-M4.2#arch-rev4",
    )
    record.update(overrides)
    return record


class RecordShapeTest(unittest.TestCase):
    def test_valid_record_passes(self) -> None:
        self.assertEqual(arch_impact.validate_record(valid_record()), [])

    def test_level_is_a_closed_set(self) -> None:
        for level in ("catastrophic", "", None, "MAJOR"):
            with self.subTest(level=level):
                self.assertIn("E_IMPACT_LEVEL",
                              codes(arch_impact.validate_record(valid_record(level=level))))

    def test_missing_field_is_rejected(self) -> None:
        record = valid_record()
        del record["evidence"]
        self.assertIn("E_IMPACT_SHAPE", codes(arch_impact.validate_record(record)))
        record = valid_record()
        record["extra"] = 1
        self.assertIn("E_IMPACT_SHAPE", codes(arch_impact.validate_record(record)))

    def test_pair_must_match_the_judged_pair(self) -> None:
        other = arch_impact.pair("PRD-0001", 18, "ARCH-0001", 4)
        self.assertIn("E_IMPACT_SHAPE",
                      codes(arch_impact.validate_record(valid_record(), value=other)))

    def test_affected_must_be_sorted_and_unique(self) -> None:
        record = valid_record()
        record["affected"]["modules"] = ["zeta", "alpha"]
        self.assertIn("E_IMPACT_AFFECTED_UNSORTED", codes(arch_impact.validate_record(record)))
        record["affected"]["modules"] = ["alpha", "alpha"]
        self.assertIn("E_IMPACT_AFFECTED_UNSORTED", codes(arch_impact.validate_record(record)))

    def test_affected_needs_all_four_keys(self) -> None:
        record = valid_record()
        del record["affected"]["drawings"]
        self.assertIn("E_IMPACT_SHAPE", codes(arch_impact.validate_record(record)))

    def test_supervisor_decision_needs_capability_ref(self) -> None:
        record = valid_record()
        del record["capability_ref"]
        self.assertIn("E_IMPACT_SHAPE", codes(arch_impact.validate_record(record)))

    def test_at_must_carry_a_timezone(self) -> None:
        self.assertIn("E_IMPACT_SHAPE",
                      codes(arch_impact.validate_record(valid_record(at="2026-11-05"))))

    def test_bootstrap_is_only_allowed_for_the_bootstrap_pair(self) -> None:
        record = valid_record(bootstrap=True)
        record["pair"] = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 5)
        self.assertIn("E_IMPACT_SHAPE", codes(arch_impact.validate_record(record)))
        bootstrap = arch_impact.make_record(
            value=arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4),
            level="minor", affected={}, diff=support.empty_diff(3, 4),
            summary="自举", rationale="自举对", decided_by="supervisor",
            at=support.FIXED_AT, capability_ref="operator@x", bootstrap=True,
        )
        self.assertEqual(arch_impact.validate_record(bootstrap), [])

    def test_revert_of_must_be_a_positive_integer(self) -> None:
        self.assertIn("E_IMPACT_SHAPE",
                      codes(arch_impact.validate_record(valid_record(revert_of=0))))


class LatestRecordTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_latest_revision_wins_and_does_not_accumulate(self) -> None:
        support.write_impact(self.root, level="major", arch_rev=4, revision=1)
        support.write_impact(self.root, level="none", arch_rev=4, revision=2)
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        record, findings = arch_impact.latest_record(self.root, value)
        self.assertEqual(findings, [])
        self.assertEqual(record["revision"], 2)
        state = arch_impact.level_state(self.root, [], value)
        self.assertEqual(state["level"], "none")

    def test_record_paths_are_deterministic(self) -> None:
        first = support.write_impact(self.root, arch_rev=4, revision=1)
        second = support.write_impact(self.root, arch_rev=4, revision=2)
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        self.assertEqual(arch_impact.record_name(value, 1),
                         "PRD-0001.rev19__ARCH-0001.rev4.json")
        self.assertEqual(arch_impact.record_name(value, 2),
                         "PRD-0001.rev19__ARCH-0001.rev4.r2.json")
        self.assertEqual(first["revision"], 1)
        self.assertEqual(second["revision"], 2)

    def test_duplicate_revision_is_rejected(self) -> None:
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        support.write_impact(self.root, level="none", arch_rev=4, revision=1)
        source = arch_impact.record_path(self.root, value, 1)
        duplicate = source.with_name("PRD-0001.rev19__ARCH-0001.rev4.dup.json")
        duplicate.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        record, findings = arch_impact.latest_record(self.root, value)
        self.assertIsNotNone(record)
        self.assertIn("E_IMPACT_DUP_REVISION", codes(findings))

    def test_missing_record_is_major(self) -> None:
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, [], value)
        self.assertEqual(state["level"], "major")
        self.assertTrue(state["missing"])
        self.assertIn("E_IMPACT_MISSING", codes(state["findings"]))

    def test_invalid_revision_does_not_let_the_older_record_win(self) -> None:
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        support.write_impact(self.root, level="none", arch_rev=4, revision=1)
        newer, _ = arch_impact.latest_record(self.root, value)
        newer["revision"] = "2"          # 最新的一条被改成非法 revision
        newer["level"] = "major"
        arch_impact.write_record(self.root, newer)
        state = arch_impact.level_state(self.root, [], value)
        self.assertEqual(state["level"], "major", "非法 revision 不能让更宽松的旧记录生效")
        self.assertIn("E_IMPACT_SHAPE", codes(state["findings"]))

    def test_unparseable_record_file_taints_the_level(self) -> None:
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        support.write_impact(self.root, level="none", arch_rev=4, revision=1)
        (arch_impact.record_path(self.root, value, 1).parent / "broken.json").write_text(
            "{not json", encoding="utf-8")
        state = arch_impact.level_state(self.root, [], value)
        self.assertEqual(state["level"], "major")
        self.assertIn("E_IMPACT_SHAPE", codes(state["findings"]))

    def test_unknown_schema_record_is_not_silently_dropped(self) -> None:
        """把最新的 major 记录改成不认识的 schema：不能让更宽松的旧记录重新生效。"""
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        support.write_impact(self.root, level="none", arch_rev=4, revision=1)
        support.write_impact(self.root, level="major", arch_rev=4, revision=2)
        path = arch_impact.record_path(self.root, value, 2)
        data = json.loads(path.read_text(encoding="utf-8"))
        data["schema"] = "codist/impact@2"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        state = arch_impact.level_state(self.root, [], value)
        self.assertEqual(state["level"], "major")
        self.assertIn("E_IMPACT_SHAPE", codes(state["findings"]))

    def test_bootstrap_pair_does_not_block(self) -> None:
        support.write_impact(self.root, level="minor", arch_rev=4, bootstrap=True,
                             affected={"milestones": ["M4"]})
        value = arch_impact.pair("PRD-0001", 19, "ARCH-0001", 4)
        state = arch_impact.level_state(self.root, [], value)
        self.assertTrue(state["bootstrap"])
        self.assertEqual(arch_impact.check_hold(self.root, "milestone_confirm",
                                                events=[], now=None), [])


class ImpactMutationTest(unittest.TestCase):
    def test_removing_the_validator_removes_the_code(self) -> None:
        record = valid_record(level="catastrophic")
        self.assertIn("E_IMPACT_LEVEL", codes(arch_impact.validate_record(record)))
        with mock.patch.object(arch_impact, "validate_record", lambda *_a, **_k: []):
            self.assertNotIn("E_IMPACT_LEVEL", codes(arch_impact.validate_record(record)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
