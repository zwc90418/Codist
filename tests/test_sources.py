"""L0 覆盖检查：锚点切分、判定闭集、双向核对与注册门禁。"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist.sources import main
from codist import sources_inputs
from codist.sources_model import (
    SOURCE_CODES,
    check,
    check_prd,
    document_anchors,
    gate_findings,
    load_coverage,
    prd_requirements,
    prd_undecided,
    project_anchors,
    skeleton,
)

ROOT = Path(__file__).resolve().parents[1]
BASELINE_MISSING = ROOT / "tests" / "fixtures" / "sources" / "baseline-missing.json"

DOC = """# 需求记录

## 背景

正文。

### 待确认

- 无

```text
## 这不是标题
```

## 讨论结论

| 项 | 值 |
|---|---|
"""

A1 = "demo/sample#01"
A2 = "demo/sample#02"
A3 = "demo/sample#03"


def build_repo(root: Path) -> Path:
    directory = root / "reqdiscuss" / "demo"
    directory.mkdir(parents=True)
    (directory / "sample.md").write_text(DOC, encoding="utf-8")
    (root / "reqdiscuss" / "README.md").write_text("# 说明\n", encoding="utf-8")
    return directory


def write_prd(path: Path, requirements: list[dict]) -> None:
    body = json.dumps({"requirements": requirements}, ensure_ascii=False, indent=2)
    path.write_text(f"# 样例\n\n```codist-prd\n{body}\n```\n", encoding="utf-8")


def run_cli(root: Path, *argv: str) -> tuple[int, str]:
    """真 CLI（子进程）收据：走 ``python -m codist.sources`` 而不是进程内 main。"""
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        [sys.executable, "-m", "codist.sources", *argv, "--root", str(root)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    return completed.returncode, (completed.stdout or "") + (completed.stderr or "")


class AnchorTest(unittest.TestCase):
    def test_headings_are_numbered_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = build_repo(Path(tmp))
            anchors = project_anchors(directory)
            self.assertEqual([anchor["id"] for anchor in anchors], [A1, A2, A3])
            self.assertEqual(
                [anchor["title"] for anchor in anchors],
                ["背景", "待确认", "讨论结论"],
            )
            # 围栏里的 ## 不算章节
            self.assertEqual(len(anchors), 3)

    def test_levels_are_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = build_repo(Path(tmp))
            levels = [anchor["level"] for anchor in project_anchors(directory)]
            self.assertEqual(levels, [2, 3, 2])

    def test_anchor_id_carries_the_project(self) -> None:
        """同名文件在不同项目里必须区分开，否则 source_refs 会指向别人。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            other = root / "reqdiscuss" / "other"
            other.mkdir(parents=True)
            (other / "sample.md").write_text(DOC, encoding="utf-8")
            ids = {anchor["id"] for anchor in project_anchors(other)}
            self.assertIn("other/sample#01", ids)
            self.assertNotIn(A1, ids)

    def test_readme_at_root_is_not_a_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            self.assertEqual([path.name for path in (root / "reqdiscuss").iterdir() if path.is_dir()], ["demo"])

    def test_document_anchors_reload_replaced_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.md"
            path.write_text("## first\n", encoding="utf-8")
            first = document_anchors(path, "demo")
            path.write_text("## second\n", encoding="utf-8")
            second = document_anchors(path, "demo")
        self.assertEqual(first[0]["title"], "first")
        self.assertEqual(second[0]["title"], "second")


class InputTest(unittest.TestCase):
    def test_coverage_reader_distinguishes_missing_and_null(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.assertEqual(sources_inputs.read_coverage_json(directory), (False, None))
            (directory / "coverage.json").write_text("null", encoding="utf-8")
            self.assertEqual(sources_inputs.read_coverage_json(directory), (True, None))

    def test_bad_coverage_json_is_left_as_json_error_for_service(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "coverage.json").write_text("{", encoding="utf-8")
            with self.assertRaises(json.JSONDecodeError):
                sources_inputs.read_coverage_json(directory)
            with self.assertRaisesRegex(ValueError, "coverage.json"):
                load_coverage(directory)


class SkeletonTest(unittest.TestCase):
    def test_new_anchors_start_as_pending(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = build_repo(Path(tmp))
            data = skeleton(project_anchors(directory), {})
            verdicts = {entry["verdict"] for entry in data["anchors"].values()}
            self.assertEqual(verdicts, {"pending"})

    def test_existing_verdict_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = build_repo(Path(tmp))
            anchors = project_anchors(directory)
            existing = {A1: {"verdict": "out_of_scope", "reason": "背景不算需求"}}
            data = skeleton(anchors, existing)
            self.assertEqual(data["anchors"][A1]["verdict"], "out_of_scope")


class CheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = build_repo(Path(self.tmp.name))
        self.anchors = project_anchors(self.directory)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _codes(self, coverage: dict) -> list[str]:
        return [finding["code"] for finding in check(self.anchors, coverage)]

    def test_silence_is_an_error(self) -> None:
        self.assertEqual(set(self._codes({})), {"E_SRC_NO_DISPOSITION"})

    def test_pending_is_still_silence(self) -> None:
        coverage = {anchor["id"]: {"verdict": "pending"} for anchor in self.anchors}
        self.assertEqual(set(self._codes(coverage)), {"E_SRC_NO_DISPOSITION"})

    def test_prd_needs_a_target(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A1] = {"verdict": "prd"}
        self.assertIn("E_SRC_NO_TARGET", self._codes(coverage))

    def test_out_of_scope_needs_a_reason(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A2] = {"verdict": "out_of_scope"}
        self.assertIn("E_SRC_NO_REASON", self._codes(coverage))

    def test_undecided_needs_an_owner(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage[A3] = {"verdict": "undecided"}
        self.assertIn("E_SRC_NO_OWNER", self._codes(coverage))

    def test_to_prd_needs_a_group(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A1] = {"verdict": "to_prd"}
        self.assertIn("E_SRC_NO_GROUP", self._codes(coverage))

    def test_to_prd_with_group_counts_as_decided(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A1] = {"verdict": "to_prd", "group": "G01"}
        self.assertEqual(self._codes(coverage), [])

    def test_undecided_needs_u_ids(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A3] = {"verdict": "undecided", "owner": "operator"}
        self.assertIn("E_SRC_NO_UNDECIDED_ID", self._codes(coverage))

    def test_bad_verdict_is_rejected(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage[A1] = {"verdict": "looks_fine"}
        self.assertIn("E_SRC_BAD_VERDICT", self._codes(coverage))

    def test_renamed_heading_forces_redoing(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage[A1]["title"] = "旧标题"
        self.assertIn("E_SRC_TITLE_DRIFT", self._codes(coverage))

    def test_orphan_entry_is_reported(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage["gone#09"] = {"verdict": "prd", "target": "REQ-01"}
        self.assertIn("E_SRC_UNKNOWN_ANCHOR", self._codes(coverage))

    def test_complete_coverage_passes(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        self.assertEqual(self._codes(coverage), [])

    def test_merged_target_must_exist(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage[A1] = {"verdict": "merged", "target": "demo/gone#09"}
        self.assertIn("E_SRC_TARGET_UNKNOWN", self._codes(coverage))

    def test_every_code_carries_a_fix(self) -> None:
        for code, fix in SOURCE_CODES.items():
            with self.subTest(code=code):
                self.assertTrue(fix.strip(), f"{code} 缺 fix")


class PrdCrossCheckTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = build_repo(Path(self.tmp.name))
        self.anchors = project_anchors(self.directory)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _coverage(self, **verdicts: dict) -> dict:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "背景"} for anchor in self.anchors}
        coverage.update(verdicts)
        return coverage

    def _codes(self, coverage: dict, requirements: dict[str, list[str]]) -> list[str]:
        return [finding["code"] for finding in check_prd(self.anchors, coverage, requirements)]

    def _codes_with_undecided(
        self, coverage: dict, requirements: dict[str, list[str]], undecided: list[str]
    ) -> list[str]:
        return [
            finding["code"]
            for finding in check_prd(self.anchors, coverage, requirements, undecided)
        ]

    def test_both_directions_agree_passes(self) -> None:
        coverage = self._coverage(**{A1: {"verdict": "prd", "target": "REQ-01"}})
        self.assertEqual(self._codes(coverage, {"REQ-01": [A1]}), [])

    def test_target_must_exist_in_prd(self) -> None:
        coverage = self._coverage(**{A1: {"verdict": "prd", "target": "REQ-99"}})
        self.assertIn("E_SRC_TARGET_UNKNOWN", self._codes(coverage, {"REQ-01": [A1]}))

    def test_requirement_without_anchor_is_rejected(self) -> None:
        coverage = self._coverage()
        self.assertIn("E_SRC_REQ_UNMAPPED", self._codes(coverage, {"REQ-07": [A2]}))

    def test_source_ref_must_be_a_real_anchor(self) -> None:
        coverage = self._coverage(**{A1: {"verdict": "prd", "target": "REQ-01"}})
        codes = self._codes(coverage, {"REQ-01": [A1, "demo/sample#99"]})
        self.assertIn("E_SRC_SOURCE_UNKNOWN", codes)

    def test_backref_missing_is_rejected(self) -> None:
        """锚点说"进了 REQ-01"，REQ-01 却没说来自它 —— 这就是单向假覆盖。"""
        coverage = self._coverage(**{A1: {"verdict": "prd", "target": "REQ-01"}})
        codes = self._codes(coverage, {"REQ-01": [A2]})
        self.assertIn("E_SRC_BACKREF_MISSING", codes)

    def test_merged_into_pending_is_still_silence(self) -> None:
        coverage = self._coverage(**{A1: {"verdict": "merged", "target": A2}})
        coverage[A2] = {"verdict": "pending"}
        self.assertIn("E_SRC_TARGET_UNKNOWN", self._codes(coverage, {}))

    def test_merged_chain_is_followed_to_the_end(self) -> None:
        """父章节 → 子章节 → 另一个章节，走得到头就不再纠缠。"""
        coverage = self._coverage(
            **{
                A1: {"verdict": "prd", "target": "REQ-01"},
                A2: {"verdict": "merged", "target": A3},
                A3: {"verdict": "merged", "target": A1},
            }
        )
        self.assertEqual(self._codes(coverage, {"REQ-01": [A1]}), [])

    def test_merged_cycle_is_rejected(self) -> None:
        coverage = self._coverage(
            **{
                A2: {"verdict": "merged", "target": A3},
                A3: {"verdict": "merged", "target": A2},
            }
        )
        self.assertIn("E_SRC_TARGET_UNKNOWN", self._codes(coverage, {}))

    def test_merged_to_decided_anchor_passes(self) -> None:
        coverage = self._coverage(
            **{
                A1: {"verdict": "prd", "target": "REQ-01"},
                A2: {"verdict": "merged", "target": A1},
            }
        )
        self.assertEqual(self._codes(coverage, {"REQ-01": [A1]}), [])

    def test_prd_requirements_reads_source_refs(self) -> None:
        block = {"requirements": [{"req_id": "REQ-01", "source_refs": ["x/y#01"]}]}
        self.assertEqual(prd_requirements(block), {"REQ-01": ["x/y#01"]})

    def test_prd_undecided_reads_ids(self) -> None:
        block = {"undecided": [{"id": "U-01"}, {"no_id": True}, "junk"]}
        self.assertEqual(prd_undecided(block), ["U-01"])

    def test_to_prd_must_resolve_once_the_prd_exists(self) -> None:
        """写 PRD 阶段允许 to_prd；PRD 出来了就必须换成 prd + target。"""
        coverage = self._coverage(**{A1: {"verdict": "to_prd", "group": "G01"}})
        self.assertIn("E_SRC_UNRESOLVED", self._codes(coverage, {}))

    def test_undecided_dropped_is_reported(self) -> None:
        coverage = self._coverage(
            **{A2: {"verdict": "undecided", "owner": "operator", "u_ids": ["U-01", "U-02"]}}
        )
        codes = self._codes_with_undecided(coverage, {}, ["U-01"])
        self.assertIn("E_SRC_UNDECIDED_DROPPED", codes)
        self.assertNotIn("E_SRC_UNDECIDED_UNKNOWN", codes)

    def test_undecided_unknown_is_reported(self) -> None:
        coverage = self._coverage(
            **{A2: {"verdict": "undecided", "owner": "operator", "u_ids": ["U-01"]}}
        )
        codes = self._codes_with_undecided(coverage, {}, ["U-01", "U-09"])
        self.assertIn("E_SRC_UNDECIDED_UNKNOWN", codes)

    def test_undecided_set_equal_passes(self) -> None:
        coverage = self._coverage(
            **{A2: {"verdict": "undecided", "owner": "operator", "u_ids": ["U-01"]}}
        )
        self.assertEqual(self._codes_with_undecided(coverage, {}, ["U-01"]), [])


class GateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_project_without_reqdiscuss_is_not_gated(self) -> None:
        self.assertEqual(gate_findings(self.root, {"requirements": []}), [])

    def test_pending_anchor_blocks_registration(self) -> None:
        directory = build_repo(self.root)
        (directory / "coverage.json").write_text(
            json.dumps({"schema": "codist/source-coverage@1", "anchors": {}}),
            encoding="utf-8",
        )
        codes = [item["code"] for item in gate_findings(self.root, {"requirements": []})]
        self.assertEqual(set(codes), {"E_SRC_NO_DISPOSITION"})

    def test_aligned_ledger_passes_the_gate(self) -> None:
        directory = build_repo(self.root)
        data = {
            "schema": "codist/source-coverage@1",
            "anchors": {
                A1: {"title": "背景", "verdict": "prd", "target": "REQ-01"},
                A2: {"title": "待确认", "verdict": "out_of_scope", "reason": "无未决"},
                A3: {"title": "讨论结论", "verdict": "merged", "target": A1},
            },
        }
        (directory / "coverage.json").write_text(json.dumps(data), encoding="utf-8")
        block = {"requirements": [{"req_id": "REQ-01", "source_refs": [A1]}]}
        self.assertEqual(gate_findings(self.root, block), [])


class CommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.directory = build_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _decide(self, verdicts: dict[str, dict]) -> None:
        path = self.directory / "coverage.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for anchor_id, entry in verdicts.items():
            data["anchors"][anchor_id].update(entry)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def _baseline_payload(self) -> dict:
        return {
            "schema": "codist/anchors-baseline@1",
            "anchors": {
                A1: {"verdict": "prd", "target": "REQ-01"},
                A2: {"verdict": "out_of_scope", "target": ""},
                A3: {"verdict": "out_of_scope", "target": ""},
            },
        }

    def _write_baseline(self) -> Path:
        path = self.root / "docs" / "anchors.baseline.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self._baseline_payload(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return path

    def _aligned(self) -> None:
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        self._decide(
            {
                A1: {"verdict": "prd", "target": "REQ-01"},
                A2: {"verdict": "out_of_scope", "reason": "无未决"},
                A3: {"verdict": "merged", "target": A1},
            }
        )

    def test_init_then_check_reports_pending(self) -> None:
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        self.assertTrue((self.directory / "coverage.json").exists())
        self.assertEqual(main(["check", "--root", str(self.root)]), 2)

    def test_check_passes_after_every_anchor_is_decided(self) -> None:
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        path = self.directory / "coverage.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for anchor in data["anchors"].values():
            anchor.update({"verdict": "prd", "target": "REQ-01"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(main(["check", "--root", str(self.root)]), 0)
        self.assertEqual(load_coverage(self.directory)[A1]["verdict"], "prd")

    def test_claims_findings_are_printed_not_crashing(self) -> None:
        """claims gate 的 finding 只有 path、没有 anchor；打印时不得 KeyError。"""
        self._aligned()
        self._write_baseline()
        (self.directory / "claims.json").write_text(
            json.dumps({"schema": "codist/source-claims@2", "claims": {}}),
            encoding="utf-8",
        )
        prd = self.root / "prd" / "PRD-0001.md"
        prd.parent.mkdir(parents=True, exist_ok=True)
        write_prd(prd, [{"req_id": "REQ-01", "source_refs": [A1]}])
        code, output = run_cli(self.root, "check", "--prd", "prd/PRD-0001.md")
        self.assertEqual(code, 2, output)
        self.assertIn("E_CLAIM_UNDECIDED", output)

    def test_index_lists_anchors(self) -> None:
        self.assertEqual(main(["index", "--root", str(self.root)]), 0)

    def test_unknown_project_is_an_internal_error(self) -> None:
        self.assertEqual(main(["check", "--root", str(self.root), "--project", "nope"]), 3)

    def test_prd_cross_check_passes_when_both_sides_agree(self) -> None:
        self._aligned()
        self._write_baseline()
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_prd(path, [{"req_id": "REQ-01", "source_refs": [A1]}])
        self.assertEqual(main(["check", "--root", str(self.root), "--prd", str(path)]), 0)

    def test_prd_cross_check_catches_missing_backref(self) -> None:
        self._aligned()
        self._write_baseline()
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_prd(path, [{"req_id": "REQ-01", "source_refs": [A2]}])
        self.assertEqual(main(["check", "--root", str(self.root), "--prd", str(path)]), 2)

    def test_baseline_missing_an_anchor_does_not_reject_a_new_anchor(self) -> None:
        self._aligned()
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_prd(path, [{"req_id": "REQ-01", "source_refs": [A1]}])
        baseline = self.root / "docs" / "anchors.baseline.json"
        baseline.parent.mkdir(parents=True, exist_ok=True)
        baseline.write_bytes(BASELINE_MISSING.read_bytes())
        code = main(["check", "--root", str(self.root), "--prd", str(path)])
        self.assertEqual(code, 0)

    def test_prd_check_rejects_when_default_baseline_is_missing(self) -> None:
        self._aligned()
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_prd(path, [{"req_id": "REQ-01", "source_refs": [A1]}])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["check", "--root", str(self.root), "--prd", str(path)])
        self.assertEqual(code, 2)
        self.assertIn("E_ANCHOR_MISSING", out.getvalue())
        self.assertFalse((self.root / "docs" / "anchors.baseline.json").exists())

    def test_prd_check_accepts_an_explicit_baseline(self) -> None:
        self._aligned()
        path = self.root / "prd" / "PRD-0001.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_prd(path, [{"req_id": "REQ-01", "source_refs": [A1]}])
        explicit = self.root / "explicit-baseline.json"
        explicit.write_text(
            json.dumps(self._baseline_payload(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        code = main(
            [
                "check",
                "--root",
                str(self.root),
                "--prd",
                str(path),
                "--baseline",
                str(explicit),
            ]
        )
        self.assertEqual(code, 0)

    def test_unreadable_prd_is_a_calling_error(self) -> None:
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        path = self.root / "broken.md"
        path.write_text("# 没有机器块\n", encoding="utf-8")
        self.assertEqual(main(["check", "--root", str(self.root), "--prd", str(path)]), 3)

    def test_project_scope_does_not_report_other_projects_anchors(self) -> None:
        alpha = self.root / "reqdiscuss" / "alpha"
        alpha.mkdir(parents=True)
        (alpha / "sample.md").write_text(DOC, encoding="utf-8")
        (alpha / "coverage.json").write_text(
            json.dumps(
                {
                    "schema": "codist/source-coverage@1",
                    "anchors": {
                        "alpha/sample#01": {"verdict": "prd", "target": "REQ-01"},
                        "alpha/sample#02": {"verdict": "out_of_scope", "reason": "无未决"},
                        "alpha/sample#03": {"verdict": "merged", "target": "alpha/sample#01"},
                    },
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        baseline = self.root / "repo-baseline.json"
        baseline.write_text(
            json.dumps(
                {
                    "schema": "codist/anchors-baseline@1",
                    "anchors": {
                        "alpha/sample#01": {"verdict": "prd", "target": "REQ-01"},
                        "alpha/sample#02": {"verdict": "out_of_scope", "target": ""},
                        "alpha/sample#03": {"verdict": "out_of_scope", "target": ""},
                        "beta/sample#01": {"verdict": "prd", "target": "REQ-09"},
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        code = main(
            [
                "check",
                "--root",
                str(self.root),
                "--project",
                "alpha",
                "--baseline",
                str(baseline),
            ]
        )
        self.assertEqual(code, 0)


class RetiredCliTest(unittest.TestCase):
    """R1.4：retired 的形状校验走 check()，端到端 CLI 必须成对。"""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.directory = build_repo(self.root)
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        self.prd = self.root / "prd" / "PRD-0001.md"
        self.prd.parent.mkdir(parents=True, exist_ok=True)
        write_prd(self.prd, [{"req_id": "REQ-01", "source_refs": [A1]}])
        baseline = self.root / "docs" / "anchors.baseline.json"
        baseline.parent.mkdir(parents=True, exist_ok=True)
        baseline.write_text(
            json.dumps(
                {
                    "schema": "codist/anchors-baseline@1",
                    "anchors": {
                        A1: {"verdict": "prd", "target": "REQ-01"},
                        A2: {"verdict": "out_of_scope", "target": ""},
                        A3: {"verdict": "out_of_scope", "target": ""},
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _retire(self, record: dict) -> None:
        self._retire_value([record])

    def _retire_value(self, value: object) -> None:
        path = self.directory / "coverage.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["anchors"][A1].update({"verdict": "prd", "target": "REQ-01"})
        data["anchors"][A2].update({"verdict": "out_of_scope", "reason": "无未决"})
        data["anchors"][A3].update({"verdict": "retired", "retired": value})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_retired_with_four_fields_is_accepted_by_cli(self) -> None:
        self._retire(
            {
                "id": A3,
                "reason": "章节并入 A1",
                "by": "supervisor",
                "at": "2026-11-01T00:00:00+08:00",
            }
        )
        code, output = run_cli(self.root, "check", "--prd", str(self.prd))
        self.assertEqual(code, 0, output)

    def test_retired_without_four_fields_is_rejected_by_cli(self) -> None:
        self._retire(
            {"id": A3, "reason": "章节并入 A1", "by": "supervisor"}
        )
        code, output = run_cli(self.root, "check", "--prd", str(self.prd))
        self.assertEqual(code, 2, output)
        self.assertIn("E_SRC_RETIRED_INCOMPLETE", output)

    def test_retired_dict_instead_of_list_is_rejected_by_cli(self) -> None:
        self._retire_value(
            {
                "id": A3,
                "reason": "章节并入 A1",
                "by": "supervisor",
                "at": "2026-11-01T00:00:00+08:00",
            }
        )
        code, output = run_cli(self.root, "check", "--prd", str(self.prd))
        self.assertEqual(code, 2, output)
        self.assertIn("E_SRC_RETIRED_INCOMPLETE", output)


class VerdictTypeGateTest(unittest.TestCase):
    """R3：verdict 非字符串时不得 TypeError 崩溃；check 与 baseline --write 都退 2。"""

    VALUES = (None, 7, True, "", "   ", [], {})

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.directory = build_repo(self.root)
        self.assertEqual(main(["init", "--root", str(self.root)]), 0)
        self.baseline = self.root / "docs" / "anchors.baseline.json"
        self.baseline.parent.mkdir(parents=True, exist_ok=True)
        self.baseline.write_text(
            json.dumps(
                {
                    "schema": "codist/anchors-baseline@1",
                    "anchors": {
                        A1: {"verdict": "prd", "target": "REQ-01"},
                        A2: {"verdict": "out_of_scope", "target": ""},
                        A3: {"verdict": "out_of_scope", "target": ""},
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _set_verdict(self, value: object) -> None:
        path = self.directory / "coverage.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["anchors"][A1].update({"verdict": value, "target": "REQ-01"})
        data["anchors"][A2].update({"verdict": "out_of_scope", "reason": "无未决"})
        data["anchors"][A3].update({"verdict": "out_of_scope", "reason": "无未决"})
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_check_returns_2_for_non_string_verdicts(self) -> None:
        for value in self.VALUES:
            with self.subTest(value=repr(value)):
                self._set_verdict(value)
                code, output = run_cli(self.root, "check")
                self.assertEqual(code, 2, output)
                self.assertIn("E_SRC_BAD_VERDICT", output)

    def test_write_returns_2_and_keeps_bytes_for_non_string_verdicts(self) -> None:
        before = self.baseline.read_bytes()
        for value in self.VALUES:
            with self.subTest(value=repr(value)):
                self._set_verdict(value)
                code, output = run_cli(self.root, "baseline", "--write")
                self.assertEqual(code, 2, output)
                self.assertIn("E_ANCHOR_MISSING", output)
                self.assertEqual(self.baseline.read_bytes(), before)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
