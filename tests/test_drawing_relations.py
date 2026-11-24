"""T07 / AC-59/AC-60: relation layer, dry-run gate and baseline constraints."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

from codist import drawing_inputs
from codist.drawing_parse import parse_document
from codist.drawing_relations import check_relations
from codist.drawing_schema import drawing_hash
from codist.dry_run import _format_record, _report

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "relations"
NAMES = (
    "step-uses-later-entrypoint.md",
    "entrypoint-created-twice.md",
    "module-unreachable.md",
    "baseline-without-mustnot.md",
    "baseline-with-mustnot.md",
    "milestone-not-ready.md",
)


def load(name: str) -> dict:
    block, errors = parse_document((FIXTURES / name).read_text(encoding="utf-8"))
    assert block is not None and not errors, errors
    return copy.deepcopy(block)


def codes(block: dict, root: Path = ROOT) -> list[str]:
    findings: list[dict[str, str]] = []
    check_relations(block, findings, root)
    return [item["code"] for item in findings]


def findings_for(block: dict, root: Path = ROOT) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    check_relations(block, findings, root)
    return findings


def dry_run(root: Path, block: dict, text: str) -> None:
    write_dry_run_text(root, block, f"drawing_hash: {drawing_hash(block)}\nat: 2026-11-24T20:00:00+08:00\n{text}")


def write_dry_run_text(root: Path, block: dict, text: str) -> None:
    path = root / "dispatch" / str(block["drawing_id"]) / "dry-run.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def registry(root: Path, block: dict) -> None:
    path = root / "drawings" / "REGISTRY.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": "codist/drawing-registry@1",
        "entries": [{
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": drawing_hash(block),
        }],
    }), encoding="utf-8")


def repo_drawing(root: Path, block: dict) -> None:
    path = root / "drawings" / f"{block['drawing_id']}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# repo drawing\n\n```codist-drawing\n{body}\n```\n", encoding="utf-8")


class RelationTest(unittest.TestCase):
    def test_all_six_fixtures_are_loadable_and_judged(self) -> None:
        expected = {
            "step-uses-later-entrypoint.md": "E_STEP_USES_LATER_ENTRYPOINT",
            "entrypoint-created-twice.md": "E_ENTRY_CREATED_TWICE",
            "module-unreachable.md": "E_MODULE_UNREACHABLE",
            "baseline-without-mustnot.md": "E_BASELINE_MUST_NOT",
        }
        for name in NAMES:
            with self.subTest(name=name):
                block = load(name)
                result = codes(block)
                if name in expected:
                    self.assertIn(expected[name], result)
                if name == "baseline-with-mustnot.md":
                    self.assertNotIn("E_BASELINE_MUST_NOT", result)

    def test_later_entrypoint_names_entry_and_creator(self) -> None:
        findings = findings_for(load("step-uses-later-entrypoint.md"))
        message = next(item["message"] for item in findings
                       if item["code"] == "E_STEP_USES_LATER_ENTRYPOINT")
        self.assertIn("EP-02", message)
        self.assertIn("T02", message)

    def test_entrypoint_in_closure_is_allowed(self) -> None:
        for mode in ("dependency", "prerequisite"):
            block = load("step-uses-later-entrypoint.md")
            if mode == "dependency":
                block["tasks"][0]["depends_on"] = ["T02"]
            else:
                block["tasks"][0]["depends_on"] = []
                block["tasks"][0]["prerequisite"] = ["task_accepted(T02)"]
            with self.subTest(mode=mode):
                self.assertNotIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_entrypoint_creator_is_not_value_semantics(self) -> None:
        block = load("step-uses-later-entrypoint.md")
        block["architecture"]["entrypoints"][1]["created_by"] = "T01"
        block["tasks"][0]["depends_on"] = []
        self.assertNotIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_entrypoint_created_twice_names_both_creators(self) -> None:
        findings = findings_for(load("entrypoint-created-twice.md"))
        message = next(item["message"] for item in findings
                       if item["code"] == "E_ENTRY_CREATED_TWICE")
        self.assertIn("EP-01", message)
        self.assertIn("T01", message)
        self.assertIn("T02", message)

    def test_module_reachable_by_module_attr_is_allowed(self) -> None:
        block = load("baseline-with-mustnot.md")
        self.assertNotIn("E_MODULE_UNREACHABLE", codes(block))

    def test_entrypoint_endpoint_does_not_make_module_reachable(self) -> None:
        findings = findings_for(load("module-unreachable.md"))
        self.assertTrue(any(item["code"] == "E_MODULE_UNREACHABLE"
                            and "demo.t07" in item["message"] for item in findings))

    def test_command_signature_strips_optional_segments(self) -> None:
        block = load("step-uses-later-entrypoint.md")
        block["architecture"]["entrypoints"][1]["invoke"] = (
            "{python} -m codist.demo_t07 follow [--json]")
        self.assertIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_different_subcommand_does_not_match(self) -> None:
        block = load("step-uses-later-entrypoint.md")
        block["architecture"]["entrypoints"][1]["invoke"] = (
            "{python} -m codist.demo_t07 other")
        self.assertNotIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_same_subcommand_different_flags_does_not_match(self) -> None:
        block = load("step-uses-later-entrypoint.md")
        block["architecture"]["entrypoints"][1]["invoke"] = (
            "{python} -m codist.demo_t07 follow --json")
        self.assertNotIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_same_subcommand_same_flags_still_matches(self) -> None:
        block = load("step-uses-later-entrypoint.md")
        command = "{python} -m codist.demo_t07 follow --json"
        block["architecture"]["entrypoints"][1]["invoke"] = command
        block["tasks"][0]["steps"][0]["run"]["cmd"] = command
        self.assertIn("E_STEP_USES_LATER_ENTRYPOINT", codes(block))

    def test_baseline_missing_must_not_names_task(self) -> None:
        findings = findings_for(load("baseline-without-mustnot.md"))
        message = next(item["message"] for item in findings
                       if item["code"] == "E_BASELINE_MUST_NOT")
        self.assertIn("T01", message)
        self.assertIn("不得改实现", message)

    def test_baseline_at1_is_judged(self) -> None:
        block = load("baseline-without-mustnot.md")
        block["schema"] = "codist/drawing@1"
        self.assertIn("E_BASELINE_MUST_NOT", codes(block))

    def test_baseline_at1_gets_both_findings(self) -> None:
        block = load("baseline-without-mustnot.md")
        block["schema"] = "codist/drawing@1"
        block["tasks"][0]["must_not"] = []
        block["tasks"][0]["deliverables"][0]["kind"] = "command"
        result = [code for code in codes(block) if code == "E_BASELINE_MUST_NOT"]
        self.assertEqual(len(result), 2)

    def test_shared_prefix_module_is_reachable(self) -> None:
        block = load("baseline-with-mustnot.md")
        block["architecture"]["modules"].append({
            "id": "demo.cli",
            "layer": "cli",
            "path_prefix": "src/codist/demo_t07.py",
            "responsibility": "同文件入口",
            "change_reason": "入口面变化",
        })
        self.assertNotIn("E_MODULE_UNREACHABLE", codes(block))

    def test_two_unwired_modules_with_different_prefixes_are_both_reported(self) -> None:
        block = load("module-unreachable.md")
        block["architecture"]["modules"].append({
            "id": "demo.extra",
            "layer": "io",
            "path_prefix": "src/codist/demo_extra.py",
            "responsibility": "另一个未接线模块",
            "change_reason": "新增模块",
        })
        result = [code for code in codes(block) if code == "E_MODULE_UNREACHABLE"]
        self.assertEqual(len(result), 2)

    def test_baseline_command_deliverable_is_rejected(self) -> None:
        block = load("baseline-with-mustnot.md")
        block["tasks"][0]["deliverables"][0]["kind"] = "command"
        findings = findings_for(block)
        self.assertTrue(any(item["code"] == "E_BASELINE_MUST_NOT"
                            and "可执行命令" in item["message"] for item in findings))


class DryRunGate(unittest.TestCase):
    def block(self) -> dict:
        block = load("baseline-with-mustnot.md")
        block["drawing_id"] = "DRW-9991"
        block["revision"] = 1
        block.pop("confirmation", None)
        return block

    def test_missing_dry_run_is_reported(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            self.assertIn("E_DRY_RUN_MISSING", codes(block, root))

    def test_dry_run_input_returns_none_for_invalid_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "dispatch" / "DRW-9991" / "dry-run.md"
            path.parent.mkdir(parents=True)
            path.write_bytes(b"\xff")
            self.assertEqual(drawing_inputs.dry_run_input(root, "DRW-9991"), (path, None))

    def test_drawing_inputs_reloads_replaced_files_without_cache(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            first = drawing_inputs.read_repo_drawing(root, block["drawing_id"])
            (root / "drawings" / f"{block['drawing_id']}.md").write_text(
                "# replaced\n", encoding="utf-8"
            )
            second = drawing_inputs.read_repo_drawing(root, block["drawing_id"])
        self.assertEqual(first, block)
        self.assertIsNone(second)

    def test_not_a_repo_drawing_skips_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            self.assertFalse(any(code.startswith("E_DRY_RUN") for code in
                                 codes(self.block(), Path(temporary))))

    def test_different_repo_drawing_hash_skips_dry_run(self) -> None:
        block = self.block()
        other = copy.deepcopy(block)
        other["revision"] = 2
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, other)
            self.assertFalse(any(code.startswith("E_DRY_RUN") for code in codes(block, root)))

    def test_registered_missing_dry_run_is_skipped(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            registry(root, block)
            self.assertNotIn("E_DRY_RUN_MISSING", codes(block, root))

    def test_open_gap_is_reported(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 未处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "缺口 1" in item["message"] for item in findings))

    def test_duplicate_disposition_rows_use_the_strictest(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n"
                "| 1 | open |\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "缺口 1" in item["message"] for item in findings))

    def test_duplicate_gap_numbers_are_reported(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. x\n1. y\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "编号重复" in item["message"] for item in findings))

    def test_two_tables_any_open_row_wins(self) -> None:
        for first, second in (("已处置", "open"), ("open", "已处置")):
            block = self.block()
            with self.subTest(first=first, second=second), \
                    tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                repo_drawing(root, block)
                dry_run(root, block, (
                    "# dry-run\n\nrev1\n\n## 缺口\n\n1. gap one\n\n"
                    "## 处置\n\n| # | 处置 |\n|---|---|\n"
                    f"| 1 | {first} |\n\n"
                    "## 处置\n\n| # | 处置 |\n|---|---|\n"
                    f"| 1 | {second} |\n"))
                findings = findings_for(block, root)
            self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                                and "缺口 1" in item["message"] for item in findings))

    def test_two_tables_with_separate_gaps_are_clean(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. one\n2. two\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 2 | 已处置 |\n"))
            self.assertNotIn("E_DRY_RUN_OPEN", codes(block, root))

    def test_gap_two_without_disposition_is_reported(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. one\n2. two\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "缺口 2" in item["message"] for item in findings))

    def test_rev10_does_not_match_rev1(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, (
                "# dry-run\n\nrev10\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "不是这一稿" in item["message"] for item in findings))

    def test_uppercase_current_hash_prefix_is_fresh(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, (
                f"drawing_hash: {drawing_hash(block).upper()}\n"
                "at: 2026-11-24T20:00:00+08:00\n"
                "# dry-run\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            self.assertNotIn("E_DRY_RUN_OPEN", codes(block, root))

    def test_dry_run_header_requires_full_hash_and_tz_at(self) -> None:
        block = self.block()
        digest = drawing_hash(block)
        wrong_hash = ("0" if digest[0] != "0" else "1") + digest[1:]
        cases = (
            ("short_8_prefix_only", f"drawing_hash: {digest[:8]}\nat: 2026-11-24T20:00:00+08:00\n", True),
            ("wrong_64_hash", f"drawing_hash: {wrong_hash}\nat: 2026-11-24T20:00:00+08:00\n", True),
            ("full_hash_missing_at", f"drawing_hash: {digest}\n", True),
            ("full_hash_naive_at", f"drawing_hash: {digest}\nat: 2026-11-24T20:00:00\n", True),
            ("full_hash_and_tz_at", f"drawing_hash: {digest}\nat: 2026-11-24T20:00:00+08:00\n", False),
        )
        for label, header, expect_open in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                repo_drawing(root, block)
                write_dry_run_text(root, block, header + "# 干跑结论：无缺口\n")
                found = codes(block, root)
                if expect_open:
                    self.assertIn("E_DRY_RUN_OPEN", found)
                else:
                    self.assertNotIn("E_DRY_RUN_OPEN", found)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            registry(root, block)
            write_dry_run_text(root, block, f"drawing_hash: {digest[:8]}\n# 干跑结论：无缺口\n")
            self.assertNotIn("E_DRY_RUN_OPEN", codes(block, root))

    def test_rev_dash_one_does_not_match_rev1(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, (
                "# dry-run\n\nrev-1\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "不是这一稿" in item["message"] for item in findings))

    def test_disposed_gap_is_clean(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, (
                "# dry-run\n\nrev1\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            self.assertNotIn("E_DRY_RUN_OPEN", codes(block, root))
            self.assertNotIn("E_DRY_RUN_MISSING", codes(block, root))

    def test_wrong_draft_is_reported(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, (
                "# dry-run\n\nrev2\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 已处置 |\n"))
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "不是这一稿" in item["message"] for item in findings))

    def test_registered_repeat_skips_freshness_but_keeps_gap_status(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            registry(root, block)
            write_dry_run_text(root, block, (
                "# dry-run\n\n## 缺口\n\n1. gap one\n\n"
                "## 处置\n\n| # | 处置 |\n|---|---|\n| 1 | 未处置 |\n"))
            findings = findings_for(block, root)
        self.assertFalse(any("不是这一稿" in item["message"] for item in findings))
        self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                            and "缺口 1" in item["message"] for item in findings))

    def test_stale_hash_with_revision_token_only_is_rejected(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, "# dry-run\n\nrev1\n")
            self.assertIn("E_DRY_RUN_OPEN", codes(block, root))

    def test_missing_file_uses_root_not_cwd(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            findings = findings_for(block, root)
        self.assertTrue(any(item["code"] == "E_DRY_RUN_MISSING"
                            and item["path"].startswith(str(root)) for item in findings))

    def test_conclusion_with_gaps_under_p1_heading_is_not_silently_empty(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, "# 干跑结论：有缺口\n\n## P1（必须改）\n\n1. a\n2. b\n")
            findings = findings_for(block, root)
        self.assertEqual(
            [item["message"] for item in findings if item["code"] == "E_DRY_RUN_OPEN"],
            ["干跑缺口 1 没有有效处置", "干跑缺口 2 没有有效处置"],
        )

    def test_hash_prefix_of_previous_revision_is_stale(self) -> None:
        previous = self.block()
        block = {**previous, "revision": previous["revision"] + 1}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            write_dry_run_text(root, block, f"drawing_hash: {drawing_hash(previous)[:8]}\n")
            self.assertIn("E_DRY_RUN_OPEN", codes(block, root))

    def test_no_gap_conclusion_is_accepted(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            for conclusion in (
                "无缺口", "没有缺口", "不存在缺口", "无缺口，未处置项为 0", "无缺口，未处置项为 0.",
                "无缺口，不存在未处置项", "无缺口，未处置项为 0.0",
                "所有缺口均已关闭，未处置项为 0", "未处置：0 个 P0，0 个 P1",
                "未处置项为 0.0，所有缺口均已关闭", "未处置：0 个 P0；\n0 个 P1",
                "所有缺口均已关闭，未关闭的缺口为 0", "未处置：0 个 P0；\n- 0 个 P1",
                "未处置：\n- 0 个 P0\n- 0 个 P1", "未处置：P0：0 件，P1：0 个",
                "仍有 0 个缺口",
                "未处置：\n- P0：0 个。\n- P1：0 个",
            ):
                with self.subTest(conclusion=conclusion):
                    dry_run(root, block, f"# 干跑结论：{conclusion}\n")
                    self.assertFalse(any(code.startswith("E_DRY_RUN_") for code in codes(block, root)))

    def test_open_word_in_disposition_is_rejected(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            for disposition in ("待定", "未处置"):
                with self.subTest(disposition=disposition):
                    dry_run(root, block, (
                        "## p2（建议改）\n\n3. gap\n\n"
                        "## 逐条处置\n\n| # | 处置 |\n|---|---|\n"
                        f"| 3 | {disposition} |\n"))
                    self.assertEqual(
                        [item["message"] for item in findings_for(block, root)
                         if item["code"] == "E_DRY_RUN_OPEN"],
                        ["干跑缺口 3 没有有效处置"],
                    )

    def test_structured_record_with_no_gaps_is_accepted(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            dry_run(root, block, "\n## gaps\n\nNo gaps reported by the runner.\n")
            self.assertFalse(any(code.startswith("E_DRY_RUN_") for code in codes(block, root)))

    def test_runner_metadata_is_not_a_conclusion_or_disposition(self) -> None:
        block = self.block()
        boundaries = [{"task_id": task["task_id"], "must_not": "未处置时不得继续"} for task in block["tasks"]]
        criteria = [{"task_id": task["task_id"], "expected": ["有缺口时应拒绝注册"]} for task in block["tasks"]]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            for gaps, expected in (([], []), (["实际缺口"], ["干跑缺口 1 没有有效处置"])):
                with self.subTest(gaps=gaps):
                    report = _report(json.dumps({
                        "task_boundaries": boundaries,
                        "criteria_map": [
                            *criteria, "有缺口时应拒绝注册",
                            "示例\u2028## P1\u20281. 有缺口时应拒绝注册",
                            "示例\u2028| 编号 | 处置 |\u2028| 1 | 已修复 |\u2028",
                        ],
                        "gaps": gaps,
                    }), block)
                    write_dry_run_text(root, block, _format_record(block, "2026-11-24T00:00:00Z", report))
                    self.assertEqual(
                        [item["message"] for item in findings_for(block, root)
                         if item["code"].startswith("E_DRY_RUN_")],
                        expected,
                    )

    def test_conclusion_with_gaps_but_no_parseable_list_is_rejected(self) -> None:
        block = self.block()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            repo_drawing(root, block)
            for conclusion in (
                "有缺口", "存在缺口", "未处置", "存在未处置项", "存在未处置项 1",
                "未处置项为 1", "未处置项为 0.5", "存在未处置项 0.5",
                "未处置：0 个 P0，2 个 P1",
                "未处置：0 个 P0；\n2 个 P1", "所有缺口均未关闭",
                "未处置：0 个 P0；\n- 2 个 P1", "所有缺口都未关闭",
                "未关闭的缺口为 1",
                "未处置：0 个 P0；\n- P1：2 个", "仍有 2 个缺口", "存在两个缺口",
                "未处置：\n- P0：0 个。\n- P1：2 个",
            ):
                with self.subTest(conclusion=conclusion):
                    dry_run(root, block, (
                        f"# 干跑结论：{conclusion}\n\n## gaps\n\n"
                        "No gaps reported by the runner.\n"))
                    self.assertTrue(any(item["code"] == "E_DRY_RUN_OPEN"
                                        and "没有可解析的缺口清单" in item["message"]
                                        for item in findings_for(block, root)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
