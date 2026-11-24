import json
import unittest
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from codist import review_checks, review_record_gate, review_rubric, review_schema
from tests.test_review_record_gate import report_of, write_report


ANCHOR = "codist/2026-11-23-m8-worker-review-channels#02"
DESIGN = {"module": "boot", "observation": "The design describes the CLI and local store boundary"}
ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/arch-history-45.json"
LENS_CODE = "E_RUBRIC_ARCH_LENS"
LENS_PATH = "/rubric/lenses/arch"
GUARDS = {
    "entry_smoke": {"real_entry_e2e": True, "offline_external_isolation": True},
    "startup_config": {"centralized": True, "startup_validated": True},
    "narrow_design": {"narrow_flat": True, "responsibility_sliced": True,
                      "io_separated": True, "speculative_framework": False},
    "simple_stack": {"overlapping_libraries": False, "unneeded_reimplementation": False,
                     "unneeded_distributed_components": False},
    "shared_writes": {"concurrent_shared_writes": False, "protected": False},
}


def report():
    return {
        "schema": "codist/review@2", "type": "arch", "conclusion": "pass",
        "coverage": {"lines": {
            line: {"focus": list(focus), "conclusion": "pass", "evidence": [ANCHOR]}
            for line, focus in review_rubric.ARCH_LINE_FOCUS.items()
        }},
        "rubric": {"lenses": {
            "biz": {"evidence": "Design covers starting the service and persisting its state"},
            "break": {"evidence": "Boot failure leaves local storage unchanged"},
            "arch": {"guards": {
                guard: {**answers, "evidence": [dict(DESIGN)]} for guard, answers in GUARDS.items()
            }},
        }},
        "findings": [],
    }


def guards(document):
    return document["rubric"]["lenses"]["arch"]["guards"]


def issue(code, evidence, severity="P1", **extra):
    return {"code": code, "path": "/architecture/modules/boot", "severity": severity,
            "message": "Observed a design defect in boot", "evidence": evidence, **extra}


def lens_paths(findings):
    return {item["path"] for item in findings if item["code"] == LENS_CODE}


class ArchRubric(unittest.TestCase):
    def test_arch_lenses_read_from_report_and_evidenced_p1(self):
        result = review_rubric.arch_review(report())
        self.assertEqual(GUARDS, result["payload"].get("arch_guards"), result)
        self.assertTrue(result["ok"], result)
        self.assertEqual({"entry_smoke", "simple_stack"}, set(review_rubric.arch_macro(report())["payload"]["arch_guards"]))
        self.assertEqual({"startup_config", "narrow_design", "shared_writes"}, set(review_rubric.arch_micro(report())["payload"]["arch_guards"]))
        for key, field, bad, code in (
            ("entry_smoke", "real_entry_e2e", False, "E_RUBRIC_ARCH_SMOKE"),
            ("entry_smoke", "offline_external_isolation", False, "E_RUBRIC_ARCH_SMOKE"),
            ("startup_config", "centralized", False, "E_RUBRIC_ARCH_CONFIG"),
            ("startup_config", "startup_validated", False, "E_RUBRIC_ARCH_CONFIG"),
            ("narrow_design", "speculative_framework", True, "E_RUBRIC_ARCH_NARROW"),
            ("narrow_design", "narrow_flat", False, "E_RUBRIC_ARCH_NARROW"),
            ("narrow_design", "responsibility_sliced", False, "E_RUBRIC_ARCH_NARROW"),
            ("narrow_design", "io_separated", False, "E_RUBRIC_ARCH_NARROW"),
        ):
            with self.subTest(field=field):
                self._check_required_finding(key, {field: bad}, code)
        missing = report()
        del missing["rubric"]["lenses"]
        for check in (review_rubric.arch_macro, review_rubric.arch_micro, review_rubric.arch_review,
                      lambda document: review_checks.check_arch_review(ROOT, document)):
            self.assertIn(LENS_PATH, lens_paths(check(missing)["findings"]))
        for lens in ("arch", "biz", "break"):
            with self.subTest(lens=lens):
                empty = report()
                empty["rubric"]["lenses"][lens] = {}
                self.assertIn(f"/rubric/lenses/{lens}", lens_paths(self._gate(empty)))
        for lens, evidence in (("biz", "  "), ("break", [])):
            with self.subTest(lens=lens, empty_evidence=evidence):
                unanswered = report()
                unanswered["rubric"]["lenses"][lens]["evidence"] = evidence
                self.assertIn(f"/rubric/lenses/{lens}", lens_paths(self._gate(unanswered)))
        omitted = report()
        del omitted["rubric"]["lenses"]["arch"]
        self.assertIn(LENS_PATH, lens_paths(self._gate(omitted)))
        self.assertEqual([], self._gate(report()))
        self._replay_history()

    def test_arch_rejects_unsupported_escalation(self):
        document = report()
        finding = issue("E_BOOT", [])
        document["findings"] = [finding]
        for evidence in ([], [ANCHOR], [{"module": "boot"}], [{"module": "boot", "observation": "boot"}]):
            with self.subTest(evidence=evidence):
                finding["evidence"] = evidence
                for problems in (review_rubric.arch_review(document)["findings"], self._gate(document)):
                    self.assertIn(("E_FIELD_MISSING", "/findings/0/evidence"), {
                        (item["code"], item["path"]) for item in problems
                    })
        finding["evidence"] = [{"design_point": "Boot transition", "observation": "failed launch leaves the ready flag set"}]
        self.assertTrue(review_rubric.arch_review(document)["ok"])
        gate_problems = self._gate(document)
        self.assertFalse(lens_paths(gate_problems), gate_problems)
        self.assertIn("E_MILESTONE_NOT_READY", {item["code"] for item in gate_problems})
        finding.update(action="add-abstraction", basis="hypothetical", severity="P3", rule="R16")
        self.assertIn("/findings/0/basis", lens_paths(self._gate(document)))
        finding["basis"] = "observed"
        self.assertFalse(lens_paths(self._gate(document)))

    def test_code_review_not_required_five_guards(self):
        document = report()
        document["type"] = "code"
        del document["rubric"]
        result = review_checks.gates(ROOT, report=document)["registration"]
        self.assertFalse(lens_paths(result["findings"]), result)
        findings = self._gate(document, preserve_type=True)
        self.assertIn("E_RUBRIC_SCOPE", {item["code"] for item in findings}, findings)

    def test_overlapping_libraries_and_p1_triggers(self):
        for field, code in (
            ("overlapping_libraries", "E_RUBRIC_ARCH_OVERLAP"),
            ("unneeded_reimplementation", "E_RUBRIC_ARCH_REINVENT"),
            ("unneeded_distributed_components", "E_RUBRIC_ARCH_DISTRIBUTED"),
        ):
            with self.subTest(field=field):
                self._check_required_finding("simple_stack", {field: True}, code)

    def test_unprotected_concurrent_write_is_p0_or_p1(self):
        command = {"concurrent_shared_writes": True, "protected": False}
        code = "E_RUBRIC_ARCH_SHARED_WRITE"
        for severity in ("P0", "P1"):
            with self.subTest(severity=severity):
                self._check_required_finding("shared_writes", command, code, severity)
        guarded = report()
        guards(guarded)["shared_writes"].update(command, protected=True)
        self.assertEqual([], review_rubric.arch_review(guarded)["findings"])
        live_defect = report()
        answer = guards(live_defect)["shared_writes"]
        answer.update(command, evidence=[{"design_point": "write-once record",
                                         "observation": "Two writers overwrite the same record via read-then-write"}])
        for closed in ("closed", "fixed", "resolved", "cleared"):
            with self.subTest(closed=closed):
                live_defect["findings"] = [issue(code, answer["evidence"], status=closed)]
                self.assertIn(f"{LENS_PATH}/guards/shared_writes", lens_paths(self._gate(live_defect)))
        live_defect["findings"] = [issue(code, answer["evidence"], status="waived",
                                         waiver={"expires_at": "2026-12-31T23:59:59+08:00"})]
        self.assertIn(f"{LENS_PATH}/guards/shared_writes", lens_paths(self._gate(
            live_defect, now="2026-11-24T04:30:00+08:00",
        )))

    def test_frozen_history_requires_exact_path_and_single_read_bytes(self):
        fixture = json.loads(FIXTURE.read_bytes())
        entry = next(item for item in fixture["pre_gate_entries"] if item["type"] == "arch")
        raw = (ROOT / entry["path"]).read_bytes()
        document = json.loads(raw)
        self.assertTrue(review_checks.check_arch_review(ROOT, document, report_source=(entry["path"], entry["sha256"]))["ok"])
        for relative, edited in (("reviews/ARCH-9001.rev30.review.json", raw), (entry["path"], raw + b"\n")):
            with self.subTest(relative=relative):
                identity = relative, sha256(edited).hexdigest()
                self.assertIn(LENS_PATH, lens_paths(review_checks.check_arch_review(ROOT, json.loads(edited), report_source=identity)["findings"]))
        for altered in (False, True):
            with TemporaryDirectory() as directory:
                root = Path(directory)
                review_path = root / entry["path"]
                review_path.parent.mkdir()
                review_path.write_bytes(raw + (b"\n" if altered else b""))
                target = root / "ARCH-0001.md"
                target.write_bytes(b"test")
                seen = []
                read_bytes = Path.read_bytes

                def read_once(path):
                    if path == review_path:
                        seen.append(path)
                        self.assertEqual(1, len(seen))
                    return read_bytes(path)

                with patch.object(Path, "read_bytes", read_once):
                    problems = review_record_gate.gate(
                        root, kind="arch", artifact_id="ARCH-0001", revision=30,
                        path=target, pins=[], scope=document["coverage"],
                    )
                self.assertEqual([review_path], seen)
                self.assertIn(LENS_PATH, lens_paths(problems), problems)
                seen.clear()
                with patch.object(review_checks, "_arch_history", side_effect=AssertionError("registration read replay data")), patch.object(Path, "read_bytes", read_once):
                    without_history = review_record_gate.gate(
                        root, kind="arch", artifact_id="ARCH-0001", revision=30,
                        path=target, pins=[], scope=document["coverage"],
                    )
                self.assertEqual([review_path], seen)
                self.assertEqual(without_history, problems)

    def _replay_history(self):
        fixture = json.loads(FIXTURE.read_bytes())
        entries = fixture["entries"]
        self.assertEqual(47, fixture["count"])
        self.assertEqual(47, len({entry["path"] for entry in entries}))
        self.assertEqual(45, fixture["ac_reference"])
        self.assertEqual(381, fixture["source"]["seq"])
        cutoff = datetime.fromisoformat(fixture["source"]["at"])
        pre_gate = fixture["pre_gate_entries"]
        self.assertEqual(set(fixture["pre_gate"]), {entry["path"] for entry in pre_gate})
        self.assertEqual({"tests/fixtures/arch-history/RV-0007.json", "reviews/ARCH-0001.rev30.review.json"}, set(fixture["pre_gate"]))
        missing_arch = 0
        for entry in entries + pre_gate:
            with self.subTest(replay=entry["path"]):
                raw = (ROOT / entry["path"]).read_bytes()
                digest = sha256(raw).hexdigest()
                self.assertEqual(entry["sha256"], digest)
                document = json.loads(raw)
                has_arch = "arch" in document.get("rubric", {}).get("lenses", {})
                self.assertEqual(review_schema.SCHEMA, document["schema"])
                self.assertEqual((entry["type"], entry["at"], entry["has_lenses_arch"]), (document["type"], document["at"], has_arch))
                self.assertEqual(entry in entries, datetime.fromisoformat(entry["at"]) <= cutoff)
                replay = review_checks.check_arch_review(ROOT, document, report_source=(entry["path"], digest))
                old = entry["old"]
                self.assertEqual(old["validation"], replay["findings"])
                self.assertEqual({"conclusion": old["conclusion"], "findings": old["findings"]}, replay["payload"])
                if entry in entries and entry["type"] == "arch" and not has_arch:
                    missing_arch += 1
                    self.assertTrue(replay["ok"], replay)
        self.assertGreaterEqual(missing_arch, 8)
        self.assertEqual(9, missing_arch)
        self.assertEqual(fixture["arch_without_lenses"], missing_arch)

    def _check_required_finding(self, key, changes, code, severity="P1"):
        document = report()
        self.assertEqual([], review_rubric.arch_review(document)["findings"])
        answer = guards(document)[key]
        answer.update(changes)
        answer["evidence"] = [{"module": "boot", "design_point": "launch path",
                               "observation": f"Design review observed {changes}"}]
        path = f"{LENS_PATH}/guards/{key}"
        for findings in ([], [issue(code, answer["evidence"], "P2")],
                         [issue(code, [{"module": "unrelated", "observation": "unrelated fact"}])],
                         [issue(code, [{"module": "boot", "observation": "unrelated fact in boot"}])],
                         [issue(code, [{**answer["evidence"][0], "design_point": "shutdown path"}])]):
            document["findings"] = findings
            result = review_rubric.arch_review(document)
            self.assertFalse(result["ok"], result)
            self.assertIn(path, lens_paths(result["findings"]))
            self.assertIn((code, "P1", answer["evidence"]), [
                (item["code"], item["severity"], item.get("evidence")) for item in result["findings"]
            ])
        document["conclusion"] = "fail"
        for line in document["coverage"]["lines"].values():
            line["conclusion"] = "fail"
        document["findings"] = [issue(code, answer["evidence"], severity)]
        result = review_rubric.arch_review(document)
        self.assertTrue(result["ok"], result)
        self.assertEqual([(code, severity, answer["evidence"])], [
            (item["code"], item["severity"], item["evidence"]) for item in result["findings"]
        ])

    def _gate(self, overrides, *, preserve_type=False, now=None):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "arch.md"
            target.write_bytes(b"architecture scope under review")
            scope = {"anchors": [ANCHOR], "req_refs": ["REQ-158"], "ac_refs": ["AC-184"], "tasks": []}
            document = report_of(root, kind="arch", artifact_id="ARCH-9001", revision=1,
                                 path=target, pins=[], scope=scope)
            document.update({key: value for key, value in overrides.items() if key != "coverage"})
            if not preserve_type:
                self.assertEqual("arch", document["type"])
            document["coverage"].update(overrides["coverage"])
            write_report(root, "ARCH-9001", 1, document)
            return review_record_gate.gate(root, kind="arch", artifact_id="ARCH-9001", revision=1,
                                           path=target, pins=[], scope=scope, now=now)
