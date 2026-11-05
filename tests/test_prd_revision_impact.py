"""AC-85 / REQ-66：PRD 升版影响面七类（DRW-0013 T02）。

- ``changed_refs`` 既有三类（statement / criterion / verify）语义不变；
- 新增四类（acceptance 链接 / source_refs / glossary / out_of_scope）任一变化都非空并点名 REQ；
- 只改正文措辞（机器块不变）不产生 changed_refs，也不标失效；
- scope 命中的图失效、未命中的图不动；扫描只读、确定性。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import unittest
from pathlib import Path

from codist import prd_revision
from codist.prd_revision import changed_refs, impact_report, main, scan_impact, stale_drawings

from tests.support import ROOT

FIXTURES = ROOT / "tests" / "fixtures" / "prd-revision-impact"


def _prd() -> dict:
    return {
        "schema": "codist/prd@2",
        "prd_id": "PRD-9001",
        "revision": 1,
        "title": "影响面测试",
        "requirements": [
            {"req_id": "REQ-41", "statement": "扫描必须只读。", "origin": "user",
             "source_refs": ["demo/impact#01"], "acceptance": ["AC-41"]},
            {"req_id": "REQ-42", "statement": "报告必须按 id 排序。", "origin": "user",
             "source_refs": ["demo/impact#02"], "acceptance": ["AC-42"]},
        ],
        "acceptance": [
            {"ac_id": "AC-41", "criterion": "只读。",
             "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_prd_revision_impact",
                        "expect_exit": 0}},
            {"ac_id": "AC-42", "criterion": "排序。",
             "verify": {"kind": "command", "cmd": "{python} -m unittest tests.test_prd_revision_impact",
                        "expect_exit": 0}},
        ],
        "out_of_scope": [],
        "undecided": [],
    }


def _run(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class SevenCategoriesTest(unittest.TestCase):
    def _report(self, mutate) -> dict:
        old = _prd()
        new = copy.deepcopy(old)
        mutate(new)
        return impact_report(old, new)

    def test_source_refs_change_names_the_req(self) -> None:
        new = _prd()
        new["requirements"][1]["source_refs"].append("demo/impact#09")
        diff = changed_refs(_prd(), new)
        self.assertEqual(diff["req_refs"], ["REQ-42"])
        report = self._report(
            lambda block: block["requirements"][1]["source_refs"].append("demo/impact#09")
        )
        self.assertEqual(report["categories"]["source_refs"], ["REQ-42"])

    def test_acceptance_link_change_names_the_req(self) -> None:
        report = self._report(
            lambda block: (block["requirements"][1].__setitem__("acceptance", ["AC-42", "AC-43"]))
        )
        self.assertEqual(report["categories"]["acceptance"], ["REQ-42"])

    def test_glossary_change_names_the_req_that_mentions_the_term(self) -> None:
        def mutate(block: dict) -> None:
            block["requirements"][0]["statement"] = "扫描必须只读，按棘轮处理。"
            block["glossary"] = [{"term": "棘轮", "definition": "只判新增", "writer": "supervisor",
                                  "when": "注册", "fields": "capability", "empty_state": "无",
                                  "source_refs": ["demo/impact#05"]}]

        report = self._report(mutate)
        self.assertEqual(report["categories"]["glossary"], ["REQ-41"])

    def test_out_of_scope_change_is_prd_level(self) -> None:
        report = self._report(
            lambda block: block.__setitem__(
                "out_of_scope", [{"item": "全量重写", "reason": "不做"}]
            )
        )
        self.assertEqual(report["categories"]["out_of_scope"], ["REQ-41", "REQ-42"])
        self.assertEqual(report["req_refs"], ["REQ-41", "REQ-42"])

    def test_existing_three_categories_semantics_are_unchanged(self) -> None:
        statement = _prd()
        statement["requirements"][1]["statement"] = "改写过的一句话"
        self.assertEqual(changed_refs(_prd(), statement), {"req_refs": ["REQ-42"], "ac_refs": []})

        criterion = _prd()
        criterion["acceptance"][0]["criterion"] = "改写判据"
        self.assertEqual(changed_refs(_prd(), criterion)["ac_refs"], ["AC-41"])

        verify = _prd()
        verify["acceptance"][1]["verify"]["expect_exit"] = 2
        self.assertEqual(changed_refs(_prd(), verify)["ac_refs"], ["AC-42"])

    def test_unchanged_machine_block_has_no_impact(self) -> None:
        self.assertEqual(
            changed_refs(_prd(), copy.deepcopy(_prd())),
            {"req_refs": [], "ac_refs": []},
        )

    def test_wording_only_change_in_prose_is_not_stale(self) -> None:
        # 机器块之外的正文措辞不进 hash，也不产生 changed_refs / 失效。
        import shutil
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            for name in ("prd", "drawings", "docs", "reviews"):
                shutil.copytree(ROOT / "tests" / "fixtures" / "evaluate" / name, root / name)
            prd_path = root / "prd" / "PRD-9101.md"
            prd_path.write_text(
                prd_path.read_text(encoding="utf-8") + "\n正文解释改写过，但判据没动。\n",
                encoding="utf-8", newline="\n",
            )
            code, out, err = _run(["scan", "--root", str(root)])
        self.assertEqual(code, 0, out + err)
        self.assertEqual(out.strip(), "pass")


class FixtureScanTest(unittest.TestCase):
    def test_scan_impact_reports_pending_version(self) -> None:
        report = scan_impact(FIXTURES)
        assert report is not None
        self.assertEqual(report["prd_id"], "PRD-9001")
        self.assertEqual((report["from_rev"], report["to_rev"]), (2, 3))
        self.assertEqual(report["categories"]["source_refs"], ["REQ-902"])
        self.assertEqual(report["categories"]["acceptance"], ["REQ-901"])
        self.assertEqual(report["categories"]["glossary"], ["REQ-901", "REQ-902", "REQ-903"])
        self.assertEqual(report["categories"]["out_of_scope"], ["REQ-901", "REQ-902", "REQ-903"])

    def test_root_fixture_passes_and_prints_impact(self) -> None:
        code, out, err = _run(["scan", "--root", str(FIXTURES)])
        self.assertEqual(code, 0, out + err)
        self.assertIn("impact: PRD-9001 rev2→rev3", out)
        self.assertIn("source_refs: REQ-902", out)

    def test_bad_fixture_marks_the_scope_hit_drawing_stale(self) -> None:
        code, out, err = _run(["scan", "--root", str(FIXTURES / "bad")])
        self.assertEqual(code, 2, out + err)
        first = out.splitlines()[0]
        self.assertTrue(first.startswith("E_PRD_HASH_MISMATCH /prd:"), first)
        self.assertIn("DRW-9002", first)
        self.assertIn("REQ-901", first)

    def test_root_has_no_stale_drawing(self) -> None:
        self.assertEqual(stale_drawings(FIXTURES), [])

    def test_scan_is_read_only(self) -> None:
        before = {
            path.relative_to(FIXTURES).as_posix(): path.read_bytes()
            for path in sorted(FIXTURES.rglob("*")) if path.is_file()
        }
        _run(["scan", "--root", str(FIXTURES), "--impact"])
        after = {
            path.relative_to(FIXTURES).as_posix(): path.read_bytes()
            for path in sorted(FIXTURES.rglob("*")) if path.is_file()
        }
        self.assertEqual(before, after)

    def test_impact_flag_on_a_clean_root_says_none(self) -> None:
        code, out, _ = _run(["scan", "--root", str(FIXTURES), "--impact"])
        self.assertEqual(code, 0)
        self.assertIn("impact:", out)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
