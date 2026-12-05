"""REQ-100 / AC-122：注册时「占位或评审记录」二者必居其一；提示词返回当前会话。"""

from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from codist import note, prd, review_placeholder

from tests import design_chain_support as support
from tests.test_prd_registration import RegistrationRoot, prd_block

ARTIFACT = {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "a" * 64}


def codes(findings):
    return support.codes(findings)


class PlaceholderShapeTest(unittest.TestCase):
    def test_round_trip(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 4, "a" * 64,
            reason="rev4 尚未评审", target_milestone="M4",
            created_by="supervisor", at=support.FIXED_AT)
        self.assertEqual(review_placeholder.validate_placeholder(
            data, expect=ARTIFACT), [])
        self.assertEqual(data["schema"], "codist/placeholder@1")
        self.assertEqual(data["prompt"],
                         review_placeholder.prompt_for("arch", "ARCH-0001", 4))

    def test_prompt_is_a_fixed_template(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 4, "a" * 64, reason="r", target_milestone="M4",
            created_by="supervisor", at=support.FIXED_AT)
        data["prompt"] = "我自己写的提示词"
        self.assertIn("E_PLACEHOLDER_SHAPE",
                      codes(review_placeholder.validate_placeholder(data)))

    def test_creator_is_a_closed_set(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 4, "a" * 64, reason="r", target_milestone="M4",
            created_by="worker", at=support.FIXED_AT)
        self.assertIn("E_PLACEHOLDER_CREATOR",
                      codes(review_placeholder.validate_placeholder(data)))

    def test_artifact_must_match_the_registration(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 5, "a" * 64, reason="r", target_milestone="M4",
            created_by="supervisor", at=support.FIXED_AT)
        self.assertIn("E_PLACEHOLDER_SHAPE", codes(
            review_placeholder.validate_placeholder(data, expect=ARTIFACT)))

    def test_missing_field_is_rejected(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 4, "a" * 64, reason="r", target_milestone="M4",
            created_by="supervisor", at=support.FIXED_AT)
        del data["reason"]
        self.assertIn("E_PLACEHOLDER_SHAPE",
                      codes(review_placeholder.validate_placeholder(data)))


class RegisterGateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def require(self):
        return review_placeholder.require_record(
            self.root, kind="arch", artifact_id="ARCH-0001", revision=4,
            digest="a" * 64)

    def test_neither_placeholder_nor_review_is_refused(self) -> None:
        self.assertIn("E_PLACEHOLDER_MISSING", codes(self.require()))

    def test_placeholder_satisfies_the_gate(self) -> None:
        support.write_placeholder(self.root, kind="arch", artifact_id="ARCH-0001",
                                  revision=4, digest="a" * 64)
        self.assertEqual(self.require(), [])

    def test_review_record_satisfies_the_gate(self) -> None:
        path = review_placeholder.review_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "a" * 64},
            "conclusion": "pass",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": "2026-11-08T19:00:00+08:00",
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        }), encoding="utf-8")
        self.assertEqual(self.require(), [])

    def test_pass_with_notes_with_only_p2_is_releasing(self) -> None:
        """REQ-108 rev30：pass-with-notes 在只剩 P2/P3 时可放行（P2 记收口债）。"""
        path = review_placeholder.review_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "a" * 64},
            "conclusion": "pass-with-notes",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": "2026-11-08T19:00:00+08:00",
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
            "issues": [
                {"id": "RV-01", "severity": "p1", "status": "resolved"},
                {"id": "RV-02", "severity": "p2", "status": "open"},
            ],
        }), encoding="utf-8")
        self.assertEqual(self.require(), [])

    def test_pass_with_notes_with_open_p1_is_refused(self) -> None:
        """P0/P1 未清时 pass-with-notes 不得放行。"""
        path = review_placeholder.review_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "a" * 64},
            "conclusion": "pass-with-notes",
            "reviewer": {"id": "codex-independent-r8", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": "2026-11-08T19:00:00+08:00",
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
            "issues": [{"id": "RV-03", "severity": "p1", "status": "open"}],
        }), encoding="utf-8")
        self.assertIn("E_REVIEW_NOT_PASSING", codes(self.require()))

    def test_stub_review_record_is_refused(self) -> None:
        """A1：只写结论的 stub 不得再被当成评审放行依据（REQ-108 / AC-132）。"""
        path = review_placeholder.review_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "a" * 64},
            "conclusion": "pass",
        }), encoding="utf-8")
        self.assertIn("E_REVIEW_RECORD_INCOMPLETE", codes(self.require()))

    def test_stale_review_record_is_refused(self) -> None:
        path = review_placeholder.review_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 4, "hash": "b" * 64},
        }), encoding="utf-8")
        self.assertIn("E_REVIEW_RECORD_STALE", codes(self.require()))

    def test_broken_placeholder_json_is_refused(self) -> None:
        path = review_placeholder.placeholder_path(self.root, "ARCH-0001", 4)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json", encoding="utf-8")
        self.assertIn("E_PLACEHOLDER_SHAPE", codes(self.require()))


class PrdRegisterGateTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        support.append_arch(self.root, support.arch_block(revision=4))
        self.path = RegistrationRoot(self.root).write_prd(prd_block())

    def assert_prd_registration_refused(self, expected_code: str) -> None:
        before = support.events(self.root)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exit_code = prd.main(["register", str(self.path), "--root", str(self.root)])
        self.assertEqual(exit_code, 2)
        self.assertEqual(codes(json.loads(stdout.getvalue())), [expected_code])
        self.assertEqual(support.events(self.root), before, "不得新增 prd.registered")

    def test_prd_register_refuses_missing_review(self) -> None:
        self.assert_prd_registration_refused("E_PLACEHOLDER_MISSING")

    def test_prd_register_refuses_stale_review(self) -> None:
        path = review_placeholder.review_path(self.root, "PRD-0001", 1)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({
            "schema": "codist/prd-review@1",
            "artifact": {"kind": "prd", "id": "PRD-0001", "rev": 1, "hash": "b" * 64},
            "conclusion": "pass",
            "reviewer": {"id": "offline-reviewer", "role": "independent-reviewer",
                         "independence_declared": True},
            "at": support.FIXED_AT,
            "scope": {"requirements": ["REQ-01"], "acceptance": ["AC-01"]},
        }), encoding="utf-8")
        self.assert_prd_registration_refused("E_REVIEW_RECORD_STALE")


class PromptAndWakeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def placeholder_file(self) -> Path:
        return support.write_placeholder(
            self.root, kind="arch", artifact_id="ARCH-0001", revision=4,
            digest="a" * 64)

    def test_show_prints_the_prompt_to_stdout(self) -> None:
        path = self.placeholder_file()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = review_placeholder.main(["show", str(path), "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(buffer.getvalue().strip(),
                         review_placeholder.prompt_for("arch", "ARCH-0001", 4))

    def test_check_reports_shape(self) -> None:
        path = self.placeholder_file()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(review_placeholder.main(["check", str(path)]), 0)

    def test_wake_posts_a_review_note_without_a_new_session(self) -> None:
        path = self.placeholder_file()
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = review_placeholder.main([
                "wake", str(path), "--root", str(self.root),
                "--at", support.FIXED_AT, "--note-id", "N-M4-0001",
            ])
        self.assertEqual(code, 0)
        self.assertIn("已唤醒", buffer.getvalue())
        polled = note.poll(self.root)
        self.assertEqual([item.kind for item in polled.notes], ["review"])
        self.assertTrue(polled.notes[0].affects_current)
        self.assertEqual(polled.notes[0].text,
                         review_placeholder.prompt_for("arch", "ARCH-0001", 4))
        self.assertEqual(len(note.pending(self.root)), 1)


class PlaceholderMutationTest(unittest.TestCase):
    def test_removing_the_shape_check_removes_the_code(self) -> None:
        data = review_placeholder.make_placeholder(
            "arch", "ARCH-0001", 4, "a" * 64, reason="r", target_milestone="M4",
            created_by="worker", at=support.FIXED_AT)
        self.assertIn("E_PLACEHOLDER_CREATOR",
                      codes(review_placeholder.validate_placeholder(data)))
        with mock.patch.object(review_placeholder, "validate_placeholder",
                               lambda *_a, **_k: []):
            self.assertNotIn("E_PLACEHOLDER_CREATOR",
                             codes(review_placeholder.validate_placeholder(data)))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
