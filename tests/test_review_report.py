"""Offline checks for the report service and its CLI seam."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from codist import code_bundle, review_lenses, review_record_gate, review_schema
from codist.codes import CODE_REVIEW_FINDING_CODES, OTHER_CODES, REVIEW_BLOCK_CODES


ROOT = Path(__file__).resolve().parents[1]
REPORT = Path("reviews/RV-0007.json")
VIEW = Path("reviews/views/RV-0007.json/review.md")
HISTORY = Path("reviews/PRD-0001.rev34.review.json")
FROZEN = Path("tests/fixtures/arch-history/RV-0007.json")


def check(root, *args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "codist.review", "check", *args],
        cwd=root, capture_output=True, check=False,
    )


def repository_bytes(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


class ReviewReport(unittest.TestCase):
    def fixture(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / REPORT.parent).mkdir()
        shutil.copyfile(ROOT / REPORT, root / REPORT)
        document = json.loads((root / REPORT).read_bytes())
        manifest = document["input"]["artifact"]["path"]
        bundle, _ = code_bundle.verify_bundle(ROOT, manifest, report_input=document["input"])
        candidate, answer, _, _ = review_lenses.pins(document)
        base = Path(candidate).parent
        sources = (base / "sources" / item.sha256 for item in bundle.files if item.path in bundle.changed)
        for relative in (manifest, *(item.path for item in bundle.files), candidate, answer["path"],
                         base / "code-bundle.json", *sources):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        return root, document, bundle

    def assert_rejected(self, result, code):
        self.assertEqual(result.returncode, 2, (result.stdout, result.stderr))
        self.assertTrue(result.stderr.startswith(code.encode("ascii") + b":"), result.stderr)

    @staticmethod
    def write_report(root, document):
        (root / REPORT).write_bytes(review_schema.serialize_report(document))

    def test_single_json_source_of_truth(self):
        report = ROOT / REPORT
        self.assertEqual(review_schema.validate_report(json.loads(report.read_bytes()))[0], [])
        result = check(ROOT, "reviews/RV-0007", "--blast")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "reviews").mkdir()
            (root / "reviews/review.md").write_text("pass\n", encoding="utf-8")
            self.assert_rejected(check(root, "reviews/review"), "E_REVIEW_FILE_MISSING")
            self.assertTrue(review_record_gate.gate(root, kind="prd", artifact_id="PRD-0001", revision=1, digest="0" * 64))
        root, _, _ = self.fixture()
        prohibited = root / "reviews/archive/review.jsonl"
        prohibited.parent.mkdir()
        prohibited.touch()
        self.assert_rejected(check(root, "reviews/RV-0007", "--blast"), "E_REVIEW_JSONL_FORBIDDEN")
        legacy_content = b'{"legacy":true}\n'
        prohibited.write_bytes(legacy_content)
        original = (root / REPORT).read_bytes()
        args = (REPORT.as_posix(), "--blast", "--root", str(root))
        self.assert_rejected(check(root, *args), "E_REVIEW_JSONL_FORBIDDEN")
        archived = prohibited.rename(root / "historical-review.jsonl")
        restored = check(root, *args)
        self.assertEqual(restored.returncode, 0, (restored.stdout, restored.stderr))
        self.assertEqual(archived.read_bytes(), legacy_content)
        self.assertEqual((root / REPORT).read_bytes(), original)

    def test_derived_view_regenerates_identically(self):
        root, _, _ = self.fixture()
        before = repository_bytes(root)
        args = ("reviews/RV-0007", "--blast", "--view")
        result = check(root, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        view = root / VIEW
        generated = result.stdout
        self.assertIn(b"F-001", generated)
        self.assertNotIn(b"\r", generated)
        self.assertFalse(generated.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(repository_bytes(root), before)
        view.parent.mkdir(parents=True)
        view.write_bytes(generated)
        view.unlink()
        result = check(root, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, generated)
        self.assertFalse(view.exists())
        self.assertEqual(repository_bytes(root), before)

    def test_block_codes_code_only_allowlist_and_history_compat(self):
        self.assertEqual(set(REVIEW_BLOCK_CODES), set("""
            E_REVIEW_FILE_MISSING E_REVIEW_LINE_NOT_JSON E_REVIEW_SEQ_GAP E_REVIEW_NO_START E_REVIEW_NO_END
            E_REVIEW_PASS_ORDER E_REVIEW_PASS_UNCLOSED E_REVIEW_FINDING_OUTSIDE_PASS E_REVIEW_DUP_FID
            E_REVIEW_SEVERITY_INVALID E_REVIEW_PASS_FIELD_MISSING E_REVIEW_LOCUS_INVALID E_REVIEW_CODE_UNKNOWN
            E_REVIEW_BLAST_UNREPORTED E_REVIEW_FORBIDDEN_HIT E_REVIEW_VERDICT_MISMATCH E_REVIEW_PACKAGE_MISMATCH
        """.split()))
        self.assertEqual(CODE_REVIEW_FINDING_CODES, frozenset("""
            BIZ_NOT_IMPLEMENTED BIZ_AC_MISMATCH BIZ_WIRING_MISSING BIZ_WIRING_STRICT_PARSE_MISSING
            BREAK_UNDECLARED_FILE BREAK_API_CHANGED BREAK_TEST_REMOVED BREAK_FORBIDDEN_HIT
            ARCH_LAYER_VIOLATION ARCH_GOD_TYPE ARCH_DUPLICATE_TRUTH ARCH_NAMING
        """.split()))
        for code, spec in REVIEW_BLOCK_CODES.items():
            self.assertEqual(spec.severity, "block")
            self.assertTrue(spec.fix.strip(), code)
            self.assertEqual(OTHER_CODES[code]["fix"], spec.fix)
        root, document, _ = self.fixture()
        document["findings"][0]["code"] = "P2-JOINT-AC"
        self.write_report(root, document)
        result = check(root, "reviews/RV-0007", "--json")
        self.assert_rejected(result, "E_REVIEW_CODE_UNKNOWN")
        self.assertEqual(json.loads(result.stdout)[0]["severity"], "block")
        self.assert_rejected(check(root, "--type", "code"), "E_REVIEW_CODE_UNKNOWN")
        document["findings"][0]["code"] = "BREAK_UNDECLARED_FILE"
        document["rubric"]["lenses"]["answer"]["findings"][0]["code"] = "P2-JOINT-AC"
        self.write_report(root, document)
        self.assert_rejected(check(root, "reviews/RV-0007"), "E_REVIEW_CODE_UNKNOWN")

        raw = (ROOT / HISTORY).read_bytes()
        history = json.loads(raw)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), "57442f4cc5871676fc42fc8fd3cce6ef1a98ec741e0d8c193085561f1d8d7142")
        self.assertEqual(history["conclusion"], "pass")
        self.assertEqual(history["findings"][0]["code"], "P2-JOINT-AC")
        self.assertEqual(review_schema.check_release_basis(history), [])
        (root / HISTORY).write_bytes(raw)
        for args in (("--type", "prd"), (HISTORY.as_posix(),)):
            result = check(root, *args)
            self.assertEqual(result.returncode, 0, result.stderr)
            newline = os.linesep.encode("ascii") if args[0] == "--type" else b"\n"
            self.assertEqual(result.stdout, b"review check: type=prd root=. records=ok" + newline)
            self.assertEqual((root / HISTORY).read_bytes(), raw)
        frozen_raw = (ROOT / FROZEN).read_bytes()
        self.assertEqual(hashlib.sha256(frozen_raw).hexdigest(), "dd1734fa56b63380d1328bf240ad949e15cdef68b988e6edb6c91d9b4a39aadb")
        (root / FROZEN.parent).mkdir(parents=True)
        (root / FROZEN).write_bytes(frozen_raw)
        self.assertEqual(check(root, FROZEN.as_posix()).returncode, 0)
        self.assert_rejected(check(root, FROZEN.as_posix(), "--blast"), "E_REVIEW_RECORD_STALE")
        (root / FROZEN).write_bytes(frozen_raw + b"\n")
        self.assert_rejected(check(root, FROZEN.as_posix()), "E_CAPABILITY")
        (root / REPORT).write_bytes(frozen_raw)
        self.assert_rejected(check(root, REPORT.as_posix()), "E_REVIEW_RECORD_STALE")

    def test_deterministic_check_and_no_failed_artifacts(self):
        root, document, _ = self.fixture()
        args = ("reviews/RV-0007", "--blast", "--json")
        before = repository_bytes(root)
        first, second = check(root, *args), check(root, *args)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual((first.returncode, first.stdout, first.stderr), (second.returncode, second.stdout, second.stderr))
        self.assertEqual(repository_bytes(root), before)

        document["rubric"]["lenses"]["answer"]["findings"] = []
        self.write_report(root, document)
        before = repository_bytes(root)
        first, second = check(root, *args, "--view"), check(root, *args, "--view")
        self.assert_rejected(first, "E_REVIEW_BLAST_UNREPORTED")
        self.assertEqual((first.returncode, first.stdout, first.stderr), (second.returncode, second.stdout, second.stderr))
        self.assertEqual(repository_bytes(root), before)
        self.assertFalse((root / VIEW).exists())

    def test_cli_blast_rejects_unreported(self):
        root, document, bundle = self.fixture()
        self.assertFalse(bundle.declared)
        self.assertTrue(bundle.changed)
        self.assertEqual(check(root, "reviews/RV-0007", "--blast").returncode, 0)
        _, receipt, _, stored = review_lenses.pins(document)
        raw_answer = (root / receipt["path"]).read_bytes()
        lenses = review_lenses.ReviewLenses(
            rules=[], code_facts=bundle.code_facts, changed=bundle.changed, declared=bundle.declared,
            diff=(root / bundle.code_facts["diff_path"]).read_text(encoding="utf-8"), diff_hash=bundle.diff_hash,
            sources={path: (root / path).read_bytes() for path in bundle.changed}, old_sources={},
            task=bundle.task, artifact=document["input"]["artifact"]["path"], round_number=1,
            dispatch=stored["dispatch_id"],
        )
        self.assertEqual(lenses.evaluate(review_lenses.answer_object(raw_answer)),
                         {key: value for key, value in stored.items() if key != "channel"})
        answer = document["rubric"]["lenses"]["answer"]
        findings = answer["findings"]
        self.assertEqual([item["path"] for item in findings if item["lens"] == "break"], list(bundle.changed))
        for update in ({"lens": "biz"}, {"path": "another.py"}):
            with self.subTest(update=update):
                original = findings[0]
                findings[0] = {**original, **update}
                self.write_report(root, document)
                self.assert_rejected(check(root, "reviews/RV-0007"), "E_REVIEW_BLAST_UNREPORTED")
                self.assert_rejected(check(root, "reviews/RV-0007", "--blast"), "E_REVIEW_BLAST_UNREPORTED")
                findings[0] = original
        document["findings"] = []
        self.write_report(root, document)
        self.assert_rejected(check(root, "reviews/RV-0007", "--blast"), "E_REVIEW_BLAST_UNREPORTED")
        findings[0]["lens"] = "biz"
        document["findings"] = findings
        answer["lenses"]["break"]["finding_ids"] = [findings[0]["id"]]
        candidate, receipt, _, _ = review_lenses.pins(document)
        alternative = json.dumps(answer).encode("utf-8")
        (root / receipt["path"]).write_bytes(alternative)
        document["input"]["lens_answer"] = review_lenses.receipt(receipt["path"], alternative)
        (root / candidate).write_bytes(review_schema.serialize_report(document))
        self.write_report(root, document)
        self.assertEqual(check(root, "reviews/RV-0007", "--blast").returncode, 0)
        answer["lenses"]["break"]["finding_ids"] = []
        alternative = json.dumps(answer).encode("utf-8")
        (root / receipt["path"]).write_bytes(alternative)
        document["input"]["lens_answer"] = review_lenses.receipt(receipt["path"], alternative)
        (root / candidate).write_bytes(review_schema.serialize_report(document))
        self.write_report(root, document)
        self.assert_rejected(check(root, "reviews/RV-0007", "--blast"), "E_REVIEW_BLAST_UNREPORTED")

    def test_changed_reviewed_byte_is_stale(self):
        root, document, bundle = self.fixture()
        candidate, _, _, _ = review_lenses.pins(document)
        source_hash = bundle.materials()[f"file:{bundle.changed[0]}"]
        source = (root / candidate).parent / "sources" / source_hash
        source.write_bytes(source.read_bytes().replace(b"42", b"43"))
        self.assert_rejected(check(root, "reviews/RV-0007", "--view"), "E_REVIEW_RECORD_STALE")
        self.assertFalse((root / VIEW).exists())

    def test_cli_check_marks_stale_fixture(self):
        root, document, bundle = self.fixture()
        relative = document["input"]["artifact"]["path"]
        diff = root / bundle.code_facts["diff_path"]
        diff.write_bytes(diff.read_bytes() + b"\n")
        replacement = code_bundle.build_bundle(root, bundle.drawing_id, bundle.task_id, bundle.changed,
                                               bundle.declared, bundle.code_facts, bundle.at)
        self.assertNotEqual(replacement.diff_hash, bundle.diff_hash)
        (root / relative).write_bytes(replacement.to_bytes())
        self.assertEqual(check(root, REPORT.as_posix(), "--blast").returncode, 0)
        self.assertEqual(check(root, "--type", "code").returncode, 0)
        candidate, _, _, _ = review_lenses.pins(document)
        (root / candidate).with_name("code-bundle.json").unlink()
        self.assert_rejected(check(ROOT, "--root", str(root), str(root / REPORT.with_suffix("")), "--blast"),
                             "E_REVIEW_RECORD_STALE")
        self.assertEqual((root / REPORT).read_bytes(), (ROOT / REPORT).read_bytes())
