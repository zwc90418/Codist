"""AC-76 锚点基线：默认加载、单调性规则与 ``sources baseline --write`` 语义。

负例全部落在临时目录，不污染仓库；真仓库的落盘由 C-02 证明。
"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from codist.sources import check_baseline, main

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "anchors"
SCHEMA = "codist/source-coverage@1"

A1 = "demo/sample#01"
A2 = "demo/sample#02"
A3 = "demo/sample#03"
A4 = "demo/sample#04"

DOC = """# 样例需求记录

## 背景

正文。

## 讨论结论

正文。

## 待确认

- 无。

## 附录

正文。
"""

DOC_WITHOUT_A4 = DOC.replace("## 附录\n\n正文。\n", "")

PRD = """# 样例 PRD

```codist-prd
{
  "requirements": [
    {"req_id": "REQ-01", "statement": "第一条。", "source_refs": ["demo/sample#01"]},
    {"req_id": "REQ-02", "statement": "第二条。", "source_refs": ["demo/sample#02"]}
  ],
  "acceptance": [],
  "undecided": []
}
```
"""

COVERAGE_OK = {
    A1: {"verdict": "prd", "target": "REQ-01"},
    A2: {"verdict": "prd", "target": "REQ-02"},
    A3: {"verdict": "out_of_scope", "reason": "无未决"},
    A4: {"verdict": "merged", "target": A1},
}


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def baseline_anchors() -> dict:
    return load_fixture("baseline.json")["anchors"]


def prd_baseline() -> dict:
    return {
        A1: {"verdict": "prd", "target": "REQ-01"},
        A2: {"verdict": "prd", "target": "REQ-02"},
        A3: {"verdict": "out_of_scope", "target": ""},
        A4: {"verdict": "out_of_scope", "target": ""},
    }


def all_anchors() -> list[dict]:
    return [{"id": anchor_id} for anchor_id in (A1, A2, A3, A4)]


def build_repo(
    root: Path, *, doc: str = DOC, coverage: dict | None = None, prd: bool = True
) -> Path:
    directory = root / "reqdiscuss" / "demo"
    directory.mkdir(parents=True)
    (directory / "sample.md").write_text(doc, encoding="utf-8")
    data = {"schema": SCHEMA, "anchors": COVERAGE_OK if coverage is None else coverage}
    (directory / "coverage.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if prd:
        (root / "prd").mkdir(parents=True, exist_ok=True)
        (root / "prd" / "PRD-0001.md").write_text(PRD, encoding="utf-8")
    return directory


def write_baseline(root: Path, anchors: dict | None = None) -> Path:
    path = root / "docs" / "anchors.baseline.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    if anchors is None:
        path.write_bytes((FIXTURES / "baseline.json").read_bytes())
    else:
        payload = {"schema": "codist/anchors-baseline@1", "anchors": anchors}
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return path


def run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CheckBaselineTest(unittest.TestCase):
    def _anchors(self, coverage: dict) -> list[dict]:
        return [{"id": anchor_id} for anchor_id in coverage]

    def _prd_baseline(self) -> dict:
        return prd_baseline()

    def test_new_anchor_and_target_change_are_allowed(self) -> None:
        coverage = load_fixture("current-ok.json")
        self.assertEqual(check_baseline(baseline_anchors(), self._anchors(coverage), coverage), [])

    def test_dropped_anchor_is_rejected(self) -> None:
        coverage = load_fixture("current-missing-anchor.json")
        findings = check_baseline(baseline_anchors(), self._anchors(coverage), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn(A4, findings[0]["message"])

    def test_prd_downgraded_to_undecided_is_rejected(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"verdict": "undecided", "owner": "operator", "u_ids": ["U-01"]}
        findings = check_baseline(self._prd_baseline(), self._anchors(coverage), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])
        self.assertIn(A2, findings[0]["message"])

    def test_prd_downgraded_to_pending_is_rejected(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"verdict": "pending"}
        findings = check_baseline(self._prd_baseline(), self._anchors(coverage), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])

    def test_prd_with_missing_coverage_entry_is_rejected(self) -> None:
        coverage = dict(COVERAGE_OK)
        del coverage[A2]
        findings = check_baseline(self._prd_baseline(), all_anchors(), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])
        self.assertIn(A2, findings[0]["message"])

    def test_prd_with_missing_verdict_is_rejected(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"target": "REQ-02"}
        findings = check_baseline(self._prd_baseline(), all_anchors(), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])

    def test_prd_with_invalid_verdict_is_rejected(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"verdict": "looks_fine", "target": "REQ-02"}
        findings = check_baseline(self._prd_baseline(), all_anchors(), coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])

    def test_retired_with_four_fields_is_allowed(self) -> None:
        coverage = load_fixture("current-missing-anchor.json")
        anchors = self._anchors(coverage)
        coverage[A4] = {
            "verdict": "retired",
            "retired": [
                {
                    "id": A4,
                    "reason": "章节并入 #01",
                    "by": "supervisor",
                    "at": "2026-11-01T00:00:00+08:00",
                }
            ],
        }
        self.assertEqual(check_baseline(baseline_anchors(), anchors, coverage), [])

    def test_retired_without_all_four_fields_is_rejected(self) -> None:
        coverage = load_fixture("current-missing-anchor.json")
        anchors = self._anchors(coverage)
        coverage[A4] = {
            "verdict": "retired",
            "retired": [{"id": A4, "reason": "章节并入 #01", "by": "supervisor"}],
        }
        findings = check_baseline(baseline_anchors(), anchors, coverage)
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn(A4, findings[0]["message"])


class VerdictRankTest(unittest.TestCase):
    """REQ-114 / AC-138 c4：判定只许升不许降（``prd`` → ``to_prd`` / ``out_of_scope`` 都拒）。

    ``check_baseline`` 是**唯一**判据：``sources check --prd``、``sources baseline --write``
    与 ``prd register`` 都读它（B4：以前注册门根本没接上）。
    """

    ANCHORS = [{"id": A1}, {"id": A2}]

    def _baseline(self, verdict: str) -> dict:
        return {A1: {"verdict": verdict, "target": "REQ-01"},
                A2: {"verdict": "out_of_scope", "target": ""}}

    def _coverage(self, verdict: str, **extra: object) -> dict:
        entry: dict = {"verdict": verdict}
        entry.update(extra)
        return {A1: entry, A2: {"verdict": "out_of_scope", "reason": "无未决"}}

    def _assert_downgrade(self, old: str, new: str, **extra: object) -> None:
        findings = check_baseline(self._baseline(old), self.ANCHORS,
                                  self._coverage(new, **extra))
        self.assertEqual([item["code"] for item in findings], ["E_ANCHOR_MISSING"])
        self.assertIn("降级", findings[0]["message"])
        self.assertIn(f"{old} 降级为 {new}", findings[0]["message"])

    def test_prd_downgraded_to_out_of_scope_is_rejected(self) -> None:
        self._assert_downgrade("prd", "out_of_scope", reason="改主意了")

    def test_prd_downgraded_to_to_prd_is_rejected(self) -> None:
        self._assert_downgrade("prd", "to_prd", group="G07")

    def test_prd_downgraded_to_merged_is_rejected(self) -> None:
        self._assert_downgrade("prd", "merged", target=A2)

    def test_to_prd_downgraded_to_out_of_scope_is_rejected(self) -> None:
        self._assert_downgrade("to_prd", "out_of_scope", reason="改主意了")

    def test_upgrade_is_allowed(self) -> None:
        findings = check_baseline(
            self._baseline("out_of_scope"),
            self.ANCHORS,
            {A1: {"verdict": "prd", "target": "REQ-01"},
             A2: {"verdict": "merged", "target": A1}},
        )
        self.assertEqual(findings, [], "out_of_scope → prd / merged 是升级，不是降级")

    def test_same_verdict_with_a_new_target_is_allowed(self) -> None:
        findings = check_baseline(
            self._baseline("prd"),
            self.ANCHORS,
            {A1: {"verdict": "prd", "target": "REQ-09"},
             A2: {"verdict": "out_of_scope", "reason": "无未决"}},
        )
        self.assertEqual(findings, [], "PRD 升版会移动 target，target 变化不算降级")

    def test_baseline_entry_without_a_verdict_does_not_constrain(self) -> None:
        findings = check_baseline(
            {A1: {"target": "REQ-01"}, A2: {"verdict": "out_of_scope", "target": ""}},
            self.ANCHORS,
            {A1: {"verdict": "out_of_scope", "reason": "无未决"},
             A2: {"verdict": "out_of_scope", "reason": "无未决"}},
        )
        self.assertEqual(findings, [], "旧基线没有 verdict 时没有可比的强度")


class CheckCommandTest(unittest.TestCase):
    def test_missing_baseline_is_a_hard_reject(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            code, out, _ = run(["check", "--root", str(root), "--prd", str(root / "prd" / "PRD-0001.md")])
            self.assertEqual(code, 2)
            self.assertIn("E_ANCHOR_MISSING", out)
            self.assertIn("docs/anchors.baseline.json", out)
            self.assertFalse((root / "docs" / "anchors.baseline.json").exists())

    def test_dropped_anchor_is_rejected_by_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root, doc=DOC_WITHOUT_A4, coverage=load_fixture("current-missing-anchor.json"))
            write_baseline(root)
            code, out, _ = run(["check", "--root", str(root), "--prd", str(root / "prd" / "PRD-0001.md")])
            self.assertEqual(code, 2)
            self.assertIn("E_ANCHOR_MISSING", out)
            self.assertIn(A4, out)

    def test_explicit_baseline_overrides_the_default_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            path = str(FIXTURES / "baseline.json")
            code, out, _ = run(
                ["check", "--root", str(root), "--prd", str(root / "prd" / "PRD-0001.md"), "--baseline", path]
            )
            self.assertEqual(code, 0, out)


class BaselineWriteTest(unittest.TestCase):
    def test_first_create_writes_real_file_and_check_reads_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            code, out, err = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 0, out + err)
            path = root / "docs" / "anchors.baseline.json"
            self.assertTrue(path.is_file())
            text = path.read_text(encoding="utf-8")
            data = json.loads(text)
            self.assertEqual(data["schema"], "codist/anchors-baseline@1")
            self.assertEqual(set(data["anchors"]), {A1, A2, A3, A4})
            self.assertEqual(data["anchors"][A1], {"target": "REQ-01", "verdict": "prd"})
            self.assertTrue(text.endswith("\n"))
            self.assertNotIn(str(root), text)
            prd_path = root / "prd" / "PRD-0001.md"
            self.assertEqual(run(["check", "--root", str(root), "--prd", str(prd_path)])[0], 0)

    def test_same_content_does_not_produce_new_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            self.assertEqual(run(["baseline", "--write", "--root", str(root)])[0], 0)
            path = root / "docs" / "anchors.baseline.json"
            before = path.read_bytes()
            code, out, _ = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 0)
            self.assertIn("无变化", out)
            self.assertEqual(path.read_bytes(), before)

    def test_dropped_anchor_is_rejected_and_old_bytes_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root, doc=DOC_WITHOUT_A4, coverage=load_fixture("current-missing-anchor.json"))
            path = write_baseline(root)
            before = path.read_bytes()
            code, out, _ = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertIn("E_ANCHOR_MISSING", out)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn(A4, json.loads(path.read_text(encoding="utf-8"))["anchors"])

    def test_downgrade_is_rejected_and_old_bytes_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            coverage = dict(COVERAGE_OK)
            coverage[A2] = {"verdict": "undecided", "owner": "operator", "u_ids": ["U-01"]}
            build_repo(root, coverage=coverage)
            path = write_baseline(
                root,
                {
                    A1: {"verdict": "prd", "target": "REQ-01"},
                    A2: {"verdict": "prd", "target": "REQ-02"},
                    A3: {"verdict": "out_of_scope", "target": ""},
                    A4: {"verdict": "out_of_scope", "target": ""},
                },
            )
            before = path.read_bytes()
            code, out, _ = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertIn("降级", out)
            self.assertEqual(path.read_bytes(), before)

    def test_retired_allows_write_and_drops_the_anchor_from_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            coverage = load_fixture("current-missing-anchor.json")
            coverage[A4] = {
                "verdict": "retired",
                "retired": [
                    {
                        "id": A4,
                        "reason": "章节并入 #01",
                        "by": "supervisor",
                        "at": "2026-11-01T00:00:00+08:00",
                    }
                ],
            }
            build_repo(root, doc=DOC_WITHOUT_A4, coverage=coverage)
            write_baseline(root)
            code, out, err = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 0, out + err)
            path = root / "docs" / "anchors.baseline.json"
            self.assertNotIn(A4, json.loads(path.read_text(encoding="utf-8"))["anchors"])

    def _assert_write_rejected(self, coverage: dict) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root, coverage=coverage)
            path = write_baseline(root, prd_baseline())
            before = path.read_bytes()
            code, out, _ = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 2, out)
            self.assertIn("E_ANCHOR_MISSING", out)
            self.assertEqual(path.read_bytes(), before)

    def test_write_rejects_missing_coverage_entry_and_keeps_bytes(self) -> None:
        coverage = dict(COVERAGE_OK)
        del coverage[A2]
        self._assert_write_rejected(coverage)

    def test_write_rejects_missing_verdict_and_keeps_bytes(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"target": "REQ-02"}
        self._assert_write_rejected(coverage)

    def test_write_rejects_invalid_verdict_and_keeps_bytes(self) -> None:
        coverage = dict(COVERAGE_OK)
        coverage[A2] = {"verdict": "looks_fine", "target": "REQ-02"}
        self._assert_write_rejected(coverage)

    def test_write_rejects_incomplete_retired(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            coverage = dict(COVERAGE_OK)
            coverage[A3] = {
                "verdict": "retired",
                "retired": [{"id": A3, "reason": "章节并入 #01", "by": "supervisor"}],
            }
            build_repo(root, coverage=coverage)
            path = write_baseline(root)
            before = path.read_bytes()
            code, out, _ = run(["baseline", "--write", "--root", str(root)])
            self.assertEqual(code, 2)
            self.assertIn("E_SRC_RETIRED_INCOMPLETE", out)
            self.assertEqual(path.read_bytes(), before)

    def test_canonical_output_is_sorted_and_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            coverage = dict(COVERAGE_OK)
            coverage[A3] = {"verdict": "out_of_scope", "reason": "x", "target": "中文目标"}
            build_repo(root, coverage=coverage)
            self.assertEqual(run(["baseline", "--write", "--root", str(root)])[0], 0)
            text = (root / "docs" / "anchors.baseline.json").read_text(encoding="utf-8")
            keys = list(json.loads(text)["anchors"])
            self.assertEqual(keys, sorted(keys))
            self.assertIn("中文目标", text)
            self.assertNotIn("\\u", text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
