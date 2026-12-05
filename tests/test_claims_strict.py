"""条款级严判收据（REQ-76 / A2）：strict 判据、id/digest 稳定性与 CLI 出口。

strict 与 v1 非 strict 共用同一份 ``claims`` / ``documents`` / ``requirements``；
差别只在判据：strict 拒 merged/waived、空/多 target、摘要漂移、未判定与
REQ 无人认领。本文件同时锁住本仓 ``dispatch/M3/A2/claims.proposed.json`` 的
真实回填结果（文件不存在时 skip，避免把施工产物当运行时依赖）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from codist import anchor_claims, claims_check, claims_store

from tests.support import ROOT

REQ = {"REQ-1": ["p/doc#01"], "REQ-2": ["p/doc#02"]}


def documents() -> list[dict]:
    return [
        {"id": "p/doc#01#c01", "anchor": "p/doc#01", "digest": "d1"},
        {"id": "p/doc#01#c02", "anchor": "p/doc#01", "digest": "d2"},
        {"id": "p/doc#02#c01", "anchor": "p/doc#02", "digest": "d3"},
    ]


def entry(verdict: str, **fields) -> dict:
    return {"verdict": verdict, **fields}


def codes(findings) -> list[str]:
    return [item["code"] for item in findings]


class StrictCheckTest(unittest.TestCase):
    def test_positive_all_clauses_decided_and_every_req_claimed(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="背景叙述", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        self.assertEqual(claims_check.check_strict(claims, documents(), REQ), [])

    def test_missing_clause_is_undecided_and_leaves_req_unclaimed(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="背景叙述", digest="d2"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_UNDECIDED", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_explicit_undecided_is_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("undecided", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_UNDECIDED", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_prd_without_target_is_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_NO_TARGET", found)

    def test_unknown_target_is_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-9", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_TARGET_UNKNOWN", found)

    def test_multiple_targets_are_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", targets=["REQ-1", "REQ-2"], digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_MULTI_TARGET", found)

    def test_comma_separated_targets_are_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1, REQ-2", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_MULTI_TARGET", found)

    def test_digest_drift_invalidates_verdict_and_claim(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="old"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_STALE", found)
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_missing_digest_is_stale(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_out_of_scope_needs_reason(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_NO_REASON", found)

    def test_out_of_scope_must_not_carry_a_target(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="背景", digest="d2",
                                  target="REQ-1"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_SHAPE", found)

    def test_merged_is_rejected_by_strict_but_allowed_by_v1(self) -> None:
        claims = {
            "p/doc#01#c01": entry("merged", target="p/doc#01#c02", digest="d1"),
            "p/doc#01#c02": entry("prd", target="REQ-1", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        self.assertEqual(claims_check.check(claims, documents(), REQ), [])
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_VERDICT", found)

    def test_waived_anchor_is_rejected_by_strict(self) -> None:
        claims = {
            "p/doc#01": entry("waived", digest="d1",
                              atomic={"owner": "supervisor", "due_milestone": "M3"}),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_VERDICT", found)

    def test_extra_claim_is_unknown(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
            "p/doc#99#c01": entry("out_of_scope", reason="gone", digest="d9"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_UNKNOWN", found)

    def test_target_and_targets_together_are_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", targets=["REQ-2"], digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_MULTI_TARGET", found)

    def test_single_element_targets_array_is_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", targets=["REQ-1"], digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_MULTI_TARGET", found)

    def test_target_with_trailing_separator_is_rejected(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1,", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_MULTI_TARGET", found)

    def test_kind_must_match_the_splitter(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "kind": "bullet"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", kind="heading"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_SHAPE", found)

    def test_recorded_text_must_be_a_string(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", text={"bad": True}),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_SHAPE", found)

    def test_metadata_closed_sets(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1",
                                  kind="invented", basis="invented"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertEqual(found.count("E_CLAIM_SHAPE"), 2, found)

    def test_full_digest_must_match(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "full_digest": "f1"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", full_digest="f2"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_section_digest_must_match(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "section_digest": "s1"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", section_digest="s2"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_heading_body_digest_is_document_driven(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "body_digest": "b1", "text": "标题"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1",
                                  kind="sentence", body_digest="b2"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_heading_body_digest_must_match(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "body_digest": "b1", "text": "标题"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1",
                                  kind="heading", body_digest="b1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        self.assertEqual(claims_check.check_strict(claims, docs, REQ), [])
        claims["p/doc#01#c01"]["body_digest"] = "b2"
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_STALE", found)

    def test_recorded_text_must_match_the_document(self) -> None:
        docs = documents()
        docs[0] = {**docs[0], "text": "必须记录"}
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", text="被篡改的正文"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, docs, REQ))
        self.assertIn("E_CLAIM_SHAPE", found)

    def test_anchor_mismatch_is_shape_error(self) -> None:
        claims = {
            "p/doc#01#c01": entry("prd", target="REQ-1", digest="d1", anchor="p/doc#02"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_CLAIM_SHAPE", found)

    def test_to_prd_does_not_claim_the_requirement(self) -> None:
        claims = {
            "p/doc#01#c01": entry("to_prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("out_of_scope", reason="x", digest="d2"),
            "p/doc#02#c01": entry("out_of_scope", reason="y", digest="d3"),
        }
        found = codes(claims_check.check_strict(claims, documents(), REQ))
        self.assertIn("E_REQ_NO_CLAIM", found)

    def test_to_prd_with_a_real_target_is_shape_ok(self) -> None:
        claims = {
            "p/doc#01#c01": entry("to_prd", target="REQ-1", digest="d1"),
            "p/doc#01#c02": entry("prd", target="REQ-1", digest="d2"),
            "p/doc#02#c01": entry("prd", target="REQ-2", digest="d3"),
        }
        self.assertEqual(claims_check.check_strict(claims, documents(), REQ), [])
        self.assertEqual(claims_check.check(claims, documents(), REQ), [])


class IdAndDigestTest(unittest.TestCase):
    def test_blank_lines_do_not_drift_ids(self) -> None:
        before = anchor_claims.split("## 甲\n\n- 必须一\n\n## 乙\n\n- 必须二\n")
        after = anchor_claims.split("\n\n## 甲\n\n\n- 必须一\n\n## 乙\n\n- 必须二\n")
        self.assertEqual([item["id"] for item in before], [item["id"] for item in after])

    def test_earlier_section_addition_does_not_shift_later_section(self) -> None:
        before = anchor_claims.split("## 甲\n\n- 必须一\n\n## 乙\n\n- 必须二\n")
        after = anchor_claims.split("## 甲\n\n- 必须一\n- 必须加\n\n## 乙\n\n- 必须二\n")
        self.assertEqual(
            [item["id"] for item in before if item["anchor"] == "#02"],
            [item["id"] for item in after if item["anchor"] == "#02"],
        )

    def test_digest_changes_when_body_changes(self) -> None:
        before = anchor_claims.split("## 甲\n\n- 必须一\n")
        after = anchor_claims.split("## 甲\n\n- 必须一。\n")
        self.assertNotEqual(before[0]["digest"], after[0]["digest"])

    def test_heading_fallback_binds_the_section_body(self) -> None:
        before = anchor_claims.split("## 标题\n\n正文第一段。\n\n正文第二段。\n")
        after = anchor_claims.split("## 标题\n\n正文第一段。\n\n正文第二段改了。\n")
        self.assertEqual(len(before), 1)
        self.assertTrue(before[0]["body_digest"])
        self.assertNotEqual(before[0]["body_digest"], after[0]["body_digest"])
        self.assertEqual(before[0]["digest"], after[0]["digest"], "标题 digest 不变")

    def test_full_digest_binds_continuation_lines(self) -> None:
        before = anchor_claims.split("## 一\n\n- 必须记录\n  续行说明一\n")
        after = anchor_claims.split("## 一\n\n- 必须记录\n  续行说明二\n")
        self.assertEqual(before[0]["digest"], after[0]["digest"], "首行 digest 不变")
        self.assertNotEqual(before[0]["full_digest"], after[0]["full_digest"])

    def test_full_digest_binds_the_paragraph_prefix(self) -> None:
        before = anchor_claims.split("## 一\n\n事件流水是唯一真值。\n快照不得回写。\n")
        after = anchor_claims.split("## 一\n\n缓存是唯一真值。\n快照不得回写。\n")
        self.assertEqual(before[0]["digest"], after[0]["digest"], "规范句首行不变")
        self.assertNotEqual(before[0]["full_digest"], after[0]["full_digest"])

    def test_full_digest_binds_indented_continuation_after_blank(self) -> None:
        before = anchor_claims.split("## 一\n\n- 必须记录\n\n  用户姓名\n")
        after = anchor_claims.split("## 一\n\n- 必须记录\n\n  用户密码\n")
        self.assertEqual(before[0]["digest"], after[0]["digest"], "列表首行不变")
        self.assertNotEqual(before[0]["full_digest"], after[0]["full_digest"])

    def test_heading_body_digest_binds_code_blocks(self) -> None:
        before = anchor_claims.split("## 一\n\n```\ncode-1\n```\n")
        after = anchor_claims.split("## 一\n\n```\ncode-2\n```\n")
        self.assertEqual(len(before), 1)
        self.assertNotEqual(before[0]["body_digest"], after[0]["body_digest"])

    def test_section_digest_binds_code_indentation_and_blank_lines(self) -> None:
        before = anchor_claims.split(
            "## 一\n\n```python\nif approved:\n    publish()\n```\n")
        unindented = anchor_claims.split(
            "## 一\n\n```python\nif approved:\npublish()\n```\n")
        blank_removed = anchor_claims.split(
            "## 一\n\n```python\nif approved:\n\n    publish()\n```\n")
        self.assertNotEqual(before[0]["section_digest"], unindented[0]["section_digest"])
        self.assertNotEqual(before[0]["section_digest"], blank_removed[0]["section_digest"])

    def test_section_digest_binds_code_blocks_and_unsplit_prose(self) -> None:
        before = anchor_claims.split(
            "## 一\n\n- 必须记录\n\n说明段落。\n\n```\nundeclared = changed - declared\n```\n")
        after = anchor_claims.split(
            "## 一\n\n- 必须记录\n\n说明段落改了。\n\n```\nundeclared = declared - changed\n```\n")
        self.assertEqual(before[0]["digest"], after[0]["digest"], "条款首行不变")
        self.assertNotEqual(before[0]["section_digest"], after[0]["section_digest"])

    def test_digest_is_trim_only(self) -> None:
        self.assertEqual(anchor_claims.digest(" 必须一 "), anchor_claims.digest("必须一"))
        self.assertNotEqual(anchor_claims.digest("必须一"), anchor_claims.digest("必须 一"))

    def test_tilde_fence_is_not_a_clause(self) -> None:
        claims = anchor_claims.split(
            "## 一\n\n~~~\n- 必须不算\n~~~\n- 必须算\n")
        self.assertEqual([item["text"] for item in claims], ["必须算"])

    def test_mixed_fence_markers_do_not_close_each_other(self) -> None:
        claims = anchor_claims.split(
            "## 一\n\n```text\n~~~\n- 必须不算\n```\n- 必须算\n")
        self.assertEqual([item["text"] for item in claims], ["必须算"])


DOC = """# demo

## 一

- 必须记录每个判定。

## 二

- 必须记录第二项。
"""


class StrictCliTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "prd").mkdir()
        (self.root / "reqdiscuss" / "demo").mkdir(parents=True)
        (self.root / "reqdiscuss" / "demo" / "doc.md").write_text(DOC, encoding="utf-8")
        block = {
            "schema": "codist/prd@2",
            "requirements": [
                {"req_id": "REQ-1", "source_refs": ["demo/doc#01"]},
                {"req_id": "REQ-2", "source_refs": ["demo/doc#02"]},
            ],
            "acceptance": [],
        }
        (self.root / "prd" / "PRD-0001.md").write_text(
            "```codist-prd\n" + json.dumps(block) + "\n```\n", encoding="utf-8")
        self.claims_path = self.root / "claims.json"

    def write_claims(self, data: dict) -> None:
        self.claims_path.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "src")
        env["PYTHONIOENCODING"] = "utf-8"
        return subprocess.run(
            [sys.executable, "-m", "codist.claims", *args],
            cwd=self.root, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60, check=False)

    def _entries(self) -> tuple[dict, dict]:
        docs = claims_store.document_claims(self.root / "reqdiscuss" / "demo")
        entries = {}
        for item in docs:
            if item["anchor"].endswith("#01"):
                entries[item["id"]] = {"verdict": "prd", "target": "REQ-1",
                                       "digest": item["digest"],
                                       "full_digest": item["full_digest"],
                                       "section_digest": item["section_digest"],
                                       "kind": item["kind"],
                                       "anchor": item["anchor"]}
            else:
                entries[item["id"]] = {"verdict": "prd", "target": "REQ-2",
                                       "digest": item["digest"],
                                       "full_digest": item["full_digest"],
                                       "section_digest": item["section_digest"],
                                       "kind": item["kind"],
                                       "anchor": item["anchor"]}
        return docs, entries

    def test_strict_cli_green_then_red(self) -> None:
        _, entries = self._entries()
        self.write_claims({"schema": claims_store.SCHEMA_V2,
                           "project": "reqdiscuss/demo", "claims": entries})
        green = self.run_cli("check", "--prd", "prd/PRD-0001.md",
                             "--claims", "claims.json", "--strict")
        self.assertEqual(green.returncode, 0, green.stdout + green.stderr)

        first = next(iter(entries))
        entries[first] = {"verdict": "undecided", "digest": entries[first]["digest"],
                          "full_digest": entries[first]["full_digest"],
                          "section_digest": entries[first]["section_digest"],
                          "kind": entries[first]["kind"]}
        self.write_claims({"schema": claims_store.SCHEMA_V2,
                           "project": "reqdiscuss/demo", "claims": entries})
        red = self.run_cli("check", "--prd", "prd/PRD-0001.md",
                           "--claims", "claims.json", "--strict")
        self.assertEqual(red.returncode, 2, red.stdout + red.stderr)
        self.assertIn("E_CLAIM_UNDECIDED", red.stdout)

    def test_missing_project_directory_is_an_input_error(self) -> None:
        self.write_claims({"schema": claims_store.SCHEMA_V2,
                           "project": "reqdiscuss/nope", "claims": {}})
        result = self.run_cli("check", "--prd", "prd/PRD-0001.md",
                              "--claims", "claims.json", "--strict")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)


PROPOSED = ROOT / "dispatch" / "M3" / "A2" / "claims.proposed.json"


@unittest.skipUnless(PROPOSED.is_file(), "A2 proposed 文件不在本工作区")
class RepositoryProposedTest(unittest.TestCase):
    def setUp(self) -> None:
        self.data = claims_store.load(PROPOSED)
        # A2 的 proposed 是历史收据：它判定的是当轮存在的文档。之后新增的文档
        # （例如 2026-11-05 的架构/里程碑讨论）不进这个快照，否则会把“历史收据”
        # 与“当前全量”混在一起。
        covered = {
            entry.get("anchor") for entry in self.data["claims"].values()
            if isinstance(entry.get("anchor"), str)
        }
        self.documents = [
            item for item in claims_store.document_claims(ROOT / self.data["project"])
            if item["anchor"] in covered
        ]
        block = json.loads((ROOT / "prd/PRD-0001.rev17.json").read_text(encoding="utf-8"))["machine"]
        self.requirements = {
            item["req_id"]: [ref for ref in item.get("source_refs") or [] if isinstance(ref, str)]
            for item in block["requirements"]
        }

    def test_strict_is_clean(self) -> None:
        self.assertEqual(
            claims_check.check_strict(self.data["claims"], self.documents, self.requirements), []
        )

    def test_non_strict_is_clean_too(self) -> None:
        self.assertEqual(
            claims_check.check(self.data["claims"], self.documents, self.requirements), []
        )

    def test_no_undecided_and_every_req_claimed(self) -> None:
        verdicts = [entry.get("verdict") for entry in self.data["claims"].values()]
        self.assertNotIn("undecided", verdicts)
        claimed = {
            entry.get("target") for entry in self.data["claims"].values()
            if entry.get("verdict") == "prd"
        }
        self.assertEqual(claimed, set(self.requirements))

    def test_digests_match_current_text(self) -> None:
        digests = {item["id"]: item["digest"] for item in self.documents}
        stale = [
            key for key, entry in self.data["claims"].items()
            if entry.get("digest") != digests.get(key)
        ]
        self.assertEqual(stale, [])


if __name__ == "__main__":
    unittest.main()
