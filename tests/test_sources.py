"""L0 覆盖检查：锚点切分、判定闭集与沉默检测。"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from codist.sources import main
from codist.sources_model import (
    check,
    document_anchors,
    load_coverage,
    project_anchors,
    skeleton,
)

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


def build_repo(root: Path) -> Path:
    directory = root / "reqdiscuss" / "demo"
    directory.mkdir(parents=True)
    (directory / "sample.md").write_text(DOC, encoding="utf-8")
    (root / "reqdiscuss" / "README.md").write_text("# 说明\n", encoding="utf-8")
    return directory


class AnchorTest(unittest.TestCase):
    def test_headings_are_numbered_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = build_repo(Path(tmp))
            anchors = project_anchors(directory)
            self.assertEqual(
                [anchor["id"] for anchor in anchors],
                ["sample#01", "sample#02", "sample#03"],
            )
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

    def test_readme_at_root_is_not_a_project(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_repo(root)
            self.assertEqual([path.name for path in (root / "reqdiscuss").iterdir() if path.is_dir()], ["demo"])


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
            existing = {"sample#01": {"verdict": "out_of_scope", "reason": "背景不算需求"}}
            data = skeleton(anchors, existing)
            self.assertEqual(data["anchors"]["sample#01"]["verdict"], "out_of_scope")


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
        coverage["sample#01"] = {"verdict": "prd"}
        self.assertIn("E_SRC_NO_TARGET", self._codes(coverage))

    def test_out_of_scope_needs_a_reason(self) -> None:
        coverage = {anchor["id"]: {"verdict": "out_of_scope", "reason": "x"} for anchor in self.anchors}
        coverage["sample#02"] = {"verdict": "out_of_scope"}
        self.assertIn("E_SRC_NO_REASON", self._codes(coverage))

    def test_undecided_needs_an_owner(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage["sample#03"] = {"verdict": "undecided"}
        self.assertIn("E_SRC_NO_OWNER", self._codes(coverage))

    def test_bad_verdict_is_rejected(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage["sample#01"] = {"verdict": "looks_fine"}
        self.assertIn("E_SRC_BAD_VERDICT", self._codes(coverage))

    def test_renamed_heading_forces_redoing(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage["sample#01"]["title"] = "旧标题"
        self.assertIn("E_SRC_TITLE_DRIFT", self._codes(coverage))

    def test_orphan_entry_is_reported(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        coverage["gone#09"] = {"verdict": "prd", "target": "REQ-01"}
        self.assertIn("E_SRC_UNKNOWN_ANCHOR", self._codes(coverage))

    def test_complete_coverage_passes(self) -> None:
        coverage = {anchor["id"]: {"verdict": "prd", "target": "REQ-01"} for anchor in self.anchors}
        self.assertEqual(self._codes(coverage), [])


class CommandTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.directory = build_repo(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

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
        self.assertEqual(load_coverage(self.directory)["sample#01"]["verdict"], "prd")

    def test_index_lists_anchors(self) -> None:
        self.assertEqual(main(["index", "--root", str(self.root)]), 0)

    def test_unknown_project_is_an_internal_error(self) -> None:
        self.assertEqual(main(["check", "--root", str(self.root), "--project", "nope"]), 3)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
