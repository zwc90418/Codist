"""Regression coverage for ARCH @4 gates through the shared production entry."""

from __future__ import annotations

import contextlib
import io
import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from codist import arch, arch_ratchet, arch_register
from tests.test_arch_models_declared import case
from tests.test_arch_register import arch_events, write_arch


def codes(rows):
    return {item["code"] for item in rows}


def cli(path, root):
    with contextlib.redirect_stdout(io.StringIO()) as output:
        result = arch.main(["check", str(path), "--root", str(root), "--json"])
    return result, output.getvalue()


def driver_mutations():
    return [
        ("priority", lambda block: block["drivers"][0].pop("priority"), "E_ARCH_DRIVER"),
        ("conflict-rule", lambda block: block.pop("conflict_rule"), "E_ARCH_CONFLICT_RULE"),
        ("empty-drivers-and-no-rule", empty_drivers, "E_ARCH_DRIVER"),
    ]


def empty_drivers(block):
    block["drivers"] = []
    block.pop("conflict_rule")


def evidence(block):
    return block["current_state"][0]["evidence"][0]


def minimal(block):
    block.update(mode="minimal", minimal_waiver=dict(reason="single local deployment", deployments=1,
                                                     concurrency=False))


def minimal_components(block):
    minimal(block)
    block["components"].extend({"id": f"extra-{number}", "req_refs": ["REQ-01"], "rejects": ["extra IO"]}
                               for number in range(3))


def minimal_reason(block):
    minimal(block)
    block["minimal_waiver"].pop("reason")


def minimal_limit(block, key, value):
    minimal(block)
    block["minimal_waiver"][key] = value


def field_mutations():
    return driver_mutations() + [
        ("bad-priority", lambda block: block["drivers"][0].update(priority=True), "E_ARCH_PRIORITY"),
        ("empty-budget", lambda block: block["drivers"][0].update(budget=""), "E_ARCH_BUDGET"),
        ("missing-calibration", lambda block: block["drivers"][0].pop("calibrated"), "E_ARCH_DRIVER"),
        ("missing-evidence", lambda block: block["current_state"][0].pop("evidence"), "E_ARCH_EVIDENCE_MISSING"),
        ("missing-kind", lambda block: block["current_state"][0]["evidence"][0].pop("kind"), "E_ARCH_EVIDENCE_KIND"),
        ("plan-only", lambda block: block["current_state"][0]["evidence"][0].update(kind="plan"), "E_ARCH_PLAN_ONLY_CLAIM"),
        ("fake-path", lambda block: evidence(block).update(path="src/missing.py"), "E_ARCH_EVIDENCE_UNKNOWN"),
        ("empty-current-state", lambda block: block.update(current_state=[]), "E_ARCH_EVIDENCE_MISSING"),
        ("missing-current-state", lambda block: block.pop("current_state"), "E_ARCH_EVIDENCE_MISSING"),
        ("dispatch-as-code", lambda block: evidence(block).update(path="dispatch/C4/prompt.md"), "E_ARCH_EVIDENCE_KIND"),
        ("uppercase-docs-as-code", lambda block: evidence(block).update(path="DOCS/M2-INPUT-GAPS.md"), "E_ARCH_EVIDENCE_KIND"),
        ("missing-mode", lambda block: block.pop("mode"), "E_ARCH_MODE"),
        ("minimal-four-components", minimal_components, "E_ARCH_MINIMAL_LIMIT"),
        ("minimal-missing-reason", minimal_reason, "E_ARCH_MINIMAL_WAIVER"),
        ("minimal-two-deployments", lambda block: minimal_limit(block, "deployments", 2), "E_ARCH_MINIMAL_LIMIT"),
        ("minimal-concurrent", lambda block: minimal_limit(block, "concurrency", True), "E_ARCH_MINIMAL_LIMIT"),
        ("line-out-of-range", lambda block: block["current_state"][0]["evidence"][0].update(line=100), "E_ARCH_EVIDENCE_LINE"),
        ("missing-status", lambda block: block["modules"][0].pop("status"), "E_ARCH_MODULE_STATUS"),
        ("missing-boundary", lambda block: block["components"][0].pop("rejects"), "E_ARCH_BOUNDARY_MISSING"),
        ("missing-target", lambda block: block.pop("target_state"), "E_ARCH_TARGET_MISSING"),
        ("missing-gaps", lambda block: block.pop("gaps"), "E_ARCH_GAP_MISSING"),
        ("missing-owner", lambda block: block["gaps"][0].pop("owner"), "E_ARCH_GAP_INCOMPLETE"),
        ("missing-retirement", lambda block: block["gaps"][0].pop("retire_at"), "E_ARCH_GAP_INCOMPLETE"),
        ("invalid-date", lambda block: block["gaps"][0].update(retire_at="2026-02-30"), "E_ARCH_GAP_INCOMPLETE"),
        ("missing-migrations", lambda block: block.pop("migrations"), "E_ARCH_MIGRATION_STEP"),
        ("migration-step", lambda block: block["migrations"][0].update(step=2), "E_ARCH_MIGRATION_STEP"),
        ("migration-order", lambda block: block["migrations"][1].update(retire_at="M2"), "E_ARCH_MIGRATION_ORDER"),
        ("layer-closed-set", lambda block: block["modules"][0].update(layer="undeclared"), "E_ARCH_LAYER_UNKNOWN"),
        ("unlisted-violation", lambda block: block["violations"].append(
            {"module": "arch_schema", "owner": "supervisor", "due": "M3"}), "E_ARCH_RATCHET_NEW"),
    ]


def put(root: Path, path: str, text: str) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def prepare_clock(root):
    block = case(root)
    source = "src/codist/checklist.py"
    clock = "from datetime import date as day\nnow = day.today()\n"
    put(root, source, clock)
    rows = [dict(path=source, line=2, due="M8@2099-12-31", owner="supervisor", reason="dual-anchor fixture")]
    return write_arch(root, block), source, clock, rows


class ArchV4GatesTest(unittest.TestCase):
    def test_single_field_mutations_via_production_check(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = case(root)
            original["migrations"].append(dict(id="T2", step=2, owner="supervisor", retire_at="M3"))
            original["violations"] = []
            put(root, "dispatch/C4/prompt.md", "fixture prompt\n")
            put(root, "DOCS/M2-INPUT-GAPS.md", "fixture design\n")
            self.assertEqual(cli(write_arch(root, original), root)[0], 0)
            for name, mutate, expected in field_mutations():
                with self.subTest(name=name):
                    block = deepcopy(original)
                    mutate(block)
                    exit_code, raw = cli(write_arch(root, block), root)
                    self.assertEqual(exit_code, 2)
                    self.assertEqual(codes(json.loads(raw)["findings"]), {expected})

    def test_errors_and_warnings_identical_at_both_entries_no_event(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            original = case(root)
            original["migrations"].append(dict(id="T2", step=2, owner="supervisor", retire_at="M3"))
            original["violations"] = []
            original["drivers"][0]["calibrated"] = False
            for name, mutate, expected in field_mutations():
                with self.subTest(name=name):
                    block = deepcopy(original)
                    mutate(block)
                    path = write_arch(root, block)
                    rejections = arch_register.check_file(path, root)
                    result = arch_register.register_file(path, root, require_review_record=False)
                    self.assertFalse(result["ok"])
                    self.assertEqual(result["findings"] + result["warnings"], rejections)
                    self.assertEqual(codes(result["findings"]), {expected})
                    self.assertEqual(arch_events(root), [])
                    self.assertFalse((root / "arch/ARCH-0001.rev1.md").exists())

    def test_minimal_with_waiver_and_materialized_artifact_passes(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            minimal(block)
            put(root, "docs/plan.milestones.json", "{}\n")
            evidence(block).update(path="docs/plan.milestones.json", kind="artifact")
            self.assertEqual(cli(write_arch(root, block), root)[0], 0)

    def test_original_slice_deadlines_are_ordered_on_one_axis(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            block["migrations"] = [dict(id=f"S{step}", step=step, owner="supervisor", retire_at=phase)
                                   for step, phase in enumerate(("A4", "A5", "B2", "B3", "B5", "M3"), 1)]
            block["gaps"][0]["retire_at"] = "A5"
            self.assertEqual(cli(write_arch(root, block), root)[0], 0)
            for deadline in ("A4", "M2", "2026-11-18"):
                with self.subTest(deadline=deadline):
                    block["migrations"][2]["retire_at"] = deadline
                    exit_code, raw = cli(write_arch(root, block), root)
                    self.assertEqual(exit_code, 2)
                    self.assertEqual(codes(json.loads(raw)["findings"]), {"E_ARCH_MIGRATION_ORDER"})

    def test_uncalibrated_warns_does_not_block_and_cli_is_deterministic(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            block["drivers"][0]["calibrated"] = False
            path = write_arch(root, block)
            report = arch_register.check_report(path, root)
            self.assertEqual(report["findings"], [])
            self.assertEqual(codes(report["warnings"]), {"W_ARCH_BUDGET_UNCALIBRATED"})
            first, second = cli(path, root), cli(path, root)
            self.assertEqual(first, second)
            self.assertEqual(first[0], 0)
            self.assertEqual(codes(json.loads(first[1])["warnings"]), {"W_ARCH_BUDGET_UNCALIBRATED"})

    def test_clock_known_added_expired_and_fixed(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, source, clock, rows = prepare_clock(root)
            put(root, "arch/clock-allowlist.json", json.dumps(rows))
            self.assertEqual(cli(path, root)[0], 0)
            put(root, source, clock + "extra = day.today()\n")
            status, raw = cli(path, root)
            self.assertEqual(status, 2, raw)
            rejected = json.loads(raw)["findings"]
            self.assertEqual([(item["code"], item["path"]) for item in rejected],
                             [("E_ARCH_CLOCK_READ", f"{source}:3")])
            put(root, source, clock)
            rows[0]["due"] = "M8@2000-01-01"
            block = case(root)
            block["revision"] = 2
            put(root, "arch/clock-allowlist.json", json.dumps(rows))
            path = write_arch(root, block)
            status, raw = cli(path, root)
            self.assertEqual(status, 2, raw)
            rejected = json.loads(raw)["findings"]
            self.assertEqual([(item["code"], item["path"]) for item in rejected],
                             [("E_ARCH_CLOCK_READ", f"{source}:2")])
            self.assertIn("已到期", rejected[0]["message"])
            put(root, source, "def check(context):\n    return context['today']\n")
            put(root, "arch/clock-allowlist.json", "[]")
            self.assertEqual(cli(path, root)[0], 0)

    def test_clock_invalid_allowlist_rows_cannot_cover_calls(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, source, _, rows = prepare_clock(root)
            row = rows[0]
            invalid = [
                None, {key: value for key, value in row.items() if key != "reason"}, dict(row, extra=True),
                dict(row, path=None), dict(row, path="src/codist/absent.py"),
                dict(row, line=0), dict(row, line=True), dict(row, owner=" "), dict(row, owner=123),
                dict(row, due=0), dict(row, due=True), dict(row, due=None),
                dict(row, reason=" "), dict(row, reason=[]),
            ]
            for entry in invalid:
                with self.subTest(entry=entry):
                    put(root, "arch/clock-allowlist.json", json.dumps([entry]))
                    status, raw = cli(path, root)
                    self.assertEqual(status, 2, raw)
                    expected = ("E_DEBT_DUE_BINDS_REV"
                                if isinstance(entry, dict) and entry.get("due") == 0
                                else "E_ARCH_CLOCK_READ")
                    self.assertEqual([(item["code"], item["path"]) for item in json.loads(raw)["findings"]],
                                     [(expected, "/clock-allowlist/0"),
                                      ("E_ARCH_CLOCK_READ", f"{source}:2")])

    def test_ratchet_listed_new_growth_and_paid(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            path = write_arch(root, block)
            source = "src/codist/sibling.py"
            for name, lines, watermark, expected in [
                ("listed", 401, 401, set()), ("new", 401, None, {"E_ARCH_RATCHET_NEW"}),
                ("growth", 402, 401, {"E_ARCH_RATCHET_GROWTH"}), ("paid", 400, 401, set()),
            ]:
                with self.subTest(name=name):
                    baseline = {} if watermark is None else {source: dict(lines=watermark, owner="supervisor")}
                    put(root, "arch/ratchet.json", json.dumps(baseline))
                    put(root, source, "pass\n" * lines)
                    block["revision"] = 2
                    report = arch_register.check_report(write_arch(root, block), root)
                    self.assertEqual(codes(report["findings"]), expected)

    def test_ratchet_approval_is_bounded(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            source = "src/codist/sibling.py"
            put(root, source, "pass\n" * 402)
            approval = dict(by="operator", at="2026-11-18T19:35+08:00", capability_ref="fixture", lines=402)
            for cap, reference, expected, warnings in [
                (402, "fixture", set(), {"W_ARCH_RATCHET_APPROVED"}),
                (401, "fixture", {"E_ARCH_RATCHET_GROWTH"}, set()),
                (402, " ", {"E_ARCH_RATCHET_GROWTH"}, set()),
                (403, "fixture", set(), {"W_ARCH_RATCHET_APPROVED"}),
            ]:
                with self.subTest(cap=cap, reference=reference):
                    row = dict(lines=401, owner="supervisor",
                               approval=dict(approval, lines=cap, capability_ref=reference))
                    put(root, "arch/ratchet.json", json.dumps({source: row}))
                    block["revision"] = 2
                    report = arch_register.check_report(write_arch(root, block), root)
                    self.assertEqual(codes(report["findings"]), expected)
                    self.assertEqual(codes(report["warnings"]), warnings)

    def test_ratchet_legacy_due_does_not_block_until_source_grows(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = "src/codist/sibling.py"
            baseline = {source: dict(lines=401, owner="supervisor", due="M8@2099-12-31")}
            put(root, "arch/ratchet.json", json.dumps(baseline))
            put(root, source, "pass\n" * 401)
            self.assertEqual(arch_ratchet.check_repository(root, 21), [])
            put(root, source, "pass\n" * 402)
            self.assertEqual(codes(arch_ratchet.check_repository(root, 21)), {"E_ARCH_RATCHET_GROWTH"})

    def test_unsigned_draft_checks_but_cannot_register(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            block = case(root)
            block.pop("confirmation")
            path = write_arch(root, block)
            self.assertEqual(cli(path, root)[0], 0)
            result = arch_register.register_file(path, root, require_review_record=False)
            self.assertFalse(result["ok"])
            self.assertIn("E_ARCH_CONFIRMATION_MISSING", codes(result["findings"]))
            self.assertEqual(arch_events(root), [])


if __name__ == "__main__":
    unittest.main()
