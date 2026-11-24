import json
import os
import unittest
from copy import deepcopy
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review, review_channel, review_checks, review_lenses, review_report, review_schema, submit
from tests.review_fakes import FakeAdapter, baseline_answer
from tests.test_code_bundle import _BundleFixture
from tests.test_review_report import ROOT, check, repository_bytes
from tests.test_worker_contract import _call


class SubmitReviewReport(_BundleFixture, unittest.TestCase):
    dispatch_id = "D-submit-build"

    def run_review(self, answer, *flags):
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)) as invoke, patch.object(
            channel_adapter, "_default", FakeAdapter(answer),
        ):
            self.channel_invocation = invoke
            return _call(["run", "--type", "code", "--task", self.task, "--root", str(self.root), "--json", *flags])

    def published(self, answer, *flags):
        if "--dispatch-id" not in flags:
            flags = (*flags, "--dispatch-id", self.dispatch_id, "--self-review-round", "1")
        code, output, error = self.run_review(answer, *flags)
        self.assertEqual(code, 0, (output, error))
        relative = f"reviews/{json.loads(output)['report']}"
        self.assertTrue(relative.endswith(".json"), relative)
        raw = (self.root / relative).read_bytes()
        self.assertEqual(check(self.root, relative, "--blast").returncode, 0)
        return relative, json.loads(raw)

    def reviewing(self):
        draft = self._submission(stage="build")
        draft.update(submit.accept_code(self.root, draft, actor=self.worker))
        return draft | submit.begin_code_review(self.root, draft, actor=self.supervisor)

    def independent(self, document):
        approved = deepcopy(document)
        approved.update(at=self.at, conclusion="pass")
        approved["reviewer"].update(by="independent-fixture", independence_declared=True)
        approved["coverage"]["tasks"] = [self.task]
        self.assertEqual(review_schema.check_release_basis(approved), [])
        return approved

    def assert_same_rejection(self, submission, code):
        result = check(self.root, submission["report_path"], "--blast")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(result.stderr.startswith(code.encode() + b":"), result.stderr)
        self._reject(submit, code, submit.accept_code, self.root, submission, actor=self.supervisor)

    def test_json_publication_is_not_release_and_view_cannot_replace_it(self):
        relative, document = self.published(baseline_answer(), "--report", "reviews/RV-code-fixture.json")
        draft = self.reviewing()
        self.assertFalse(list((self.root / "reviews").glob("*.report.md")))
        raw_review = self._with_report(draft, document) | {"report_path": relative}
        self._reject(submit, "E_FIELD_MISSING", submit.accept_code, self.root, raw_review, actor=self.supervisor)
        reviewed = self._with_report(draft, self.independent(document))
        result = check(self.root, reviewed["report_path"], "--view")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(submit.accept_code(self.root, reviewed, actor=self.supervisor)["status"], "accepted")
        view = self.root / "reviews/views/build.json/review.md"
        self.assertFalse(view.exists())
        view.parent.mkdir(parents=True)
        view.write_bytes(result.stdout)
        (self.root / reviewed["report_path"]).unlink()
        self.assertTrue(view.is_file())
        self._reject(submit, "E_SUBMIT_NO_REVIEW", submit.accept_code, self.root, reviewed, actor=self.supervisor)
        self.assertTrue((self.root / relative).is_file())

    def test_unknown_finding_refused_before_run_publication_and_at_both_gates(self):
        answer = baseline_answer()
        finding = {"id": "F-01", "lens": "break", "path": self.source, "line": 1,
                   "severity": "P3", "code": "UNREGISTERED", "message": "changed value", "evidence": "value = 1"}
        answer["findings"] = [finding]
        before = repository_bytes(self.root)
        code, output, error = self.run_review(answer)
        self.assertEqual(code, 2, (output, error))
        self.assertEqual(json.loads(output)[0]["code"], "E_REVIEW_CODE_UNKNOWN")
        self.assertEqual(repository_bytes(self.root), before)

        finding["code"] = "BREAK_API_CHANGED"
        _, document = self.published(answer)
        document = self.independent(document)
        document["findings"][0]["code"] = "UNREGISTERED"
        self.assert_same_rejection(self._with_report(self.reviewing(), document), "E_REVIEW_CODE_UNKNOWN")

    def test_tampered_answer_removed_receipts_and_live_materials_refused_at_both_gates(self):
        relative, document = self.published(baseline_answer())
        draft = self.reviewing()
        accepted = self.independent(document)
        reviewed = self._with_report(draft, accepted)
        answer = self.root / document["input"]["lens_answer"]["path"]
        source_sha = document["input"]["materials"][f"file:{self.source}"]
        for path in (answer, answer.parent / "sources" / source_sha, answer.parent / "code-bundle.json"):
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                path.write_bytes(raw + b"\n")
                try:
                    self.assert_same_rejection(reviewed, "E_REVIEW_RECORD_STALE")
                    result = check(self.root, relative, "--blast", "--view")
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertTrue(result.stderr.startswith(b"E_REVIEW_RECORD_STALE:"), result.stderr)
                    self.assertFalse((self.root / "reviews/views").exists())
                finally:
                    path.write_bytes(raw)
        for path in (self.root / self.source, self.root / self.evidence):
            raw = path.read_bytes()
            path.write_bytes(raw + b"\n")
            try:
                self.assertEqual(check(self.root, relative, "--blast").returncode, 0)
                self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, reviewed, actor=self.supervisor)
            finally:
                path.write_bytes(raw)
        for field in ("lens_answer", "run_report"):
            del accepted["input"][field]
        del accepted["rubric"]["lenses"]["round"]
        self.assert_same_rejection(self._with_report(draft, accepted), "E_REVIEW_RECORD_STALE")
        for file in answer.parent.iterdir():
            if file.is_file():
                file.unlink()
        self.assert_same_rejection(self._with_report(draft, accepted), "E_REVIEW_RECORD_STALE")

    def test_publication_commit_point_controls_latest_round(self):
        answer = baseline_answer()
        first, first_document = self.published(answer)
        draft = self.reviewing()
        first_submission = self._with_report(draft, self.independent(first_document))
        artifact = first_document["input"]["artifact"]["path"]
        candidate = self.root / review_lenses.run_base(artifact, self.dispatch_id) / "2/candidate.json"
        formal = "reviews/RV-second.json"
        formal_path = self.root / formal
        answer["lenses"]["biz"]["coverage"] = []
        flags = ("--dispatch-id", self.dispatch_id, "--self-review-round", "2", "--prior-review", first, "--report", formal)
        publish = review._publish_run_file

        def latest():
            return review_report.latest_completed_round(self.root, artifact, self.dispatch_id)

        def stop_before_commit(root, relative, data, created, *, parent_identity=None):
            if relative == formal:
                self.assertTrue(candidate.is_file(), "candidate must be staged before the formal report")
                self.assertEqual(candidate.read_bytes(), data)
                self.assertTrue(candidate.with_name("code-bundle.json").is_file())
                self.assertFalse(formal_path.exists())
                candidate_relative = candidate.relative_to(root).as_posix()
                with self.assertRaises(review_lenses.LensError) as conflict:
                    review_channel.publish_run_files(root, candidate_relative, review._run_path,
                                                     lambda: self.fail("round lock was not held"))
                self.assertEqual(conflict.exception.code, "E_CAPABILITY")
                self.assertEqual(conflict.exception.path, candidate_relative)
                self.assertEqual(latest(), 1)
                self.assertEqual(_call(["check", "--type", "code", "--root", str(root)])[0], 0)
                self.assertEqual(submit.accept_code(self.root, first_submission, actor=self.supervisor)["status"], "accepted")
                raise KeyboardInterrupt
            publish(root, relative, data, created, parent_identity=parent_identity)

        with patch.object(review, "_publish_run_file", side_effect=stop_before_commit), self.assertRaises(KeyboardInterrupt):
            self.run_review(answer, *flags)
        self.assertFalse(formal_path.exists())
        self.assertEqual([path.name for path in candidate.parent.rglob("*") if path.is_file()], [".publish.lock"])

        collision_bytes = {
            first: (self.root / first).read_bytes(),
            "reviews/RV-occupied-prd.json": (ROOT / "reviews/PRD-0001.rev34.review.json").read_bytes(),
            "reviews/RV-occupied-empty.json": b"{}",
            "reviews/RV-occupied-text.json": b"not JSON",
        }
        with patch.object(review, "_publish_run_file") as write:
            for occupied, raw in collision_bytes.items():
                (self.root / occupied).write_bytes(raw)
                self.assertEqual(latest(), 1)
                self.assertEqual(submit.accept_code(self.root, first_submission, actor=self.supervisor)["status"], "accepted")
                code, output, error = self.run_review(answer, *flags[:-1], occupied)
                self.assertEqual(code, 2, (output, error))
                self.assertEqual(json.loads(output)[0]["code"], "E_CAPABILITY")
                write.assert_not_called()
                self.assertEqual(latest(), 1)
                self.assertEqual(submit.accept_code(self.root, first_submission, actor=self.supervisor)["status"], "accepted")
                self.assertEqual((self.root / occupied).read_bytes(), raw)
                self.assertFalse(candidate.exists())
                if occupied != first:
                    (self.root / occupied).unlink()

        rename = review_channel.rename_no_clobber
        observed = []

        def interrupt_before_rename(source, target):
            if target == formal_path:
                self.assertTrue(candidate.is_file())
                self.assertEqual(latest(), 1)
                raise KeyboardInterrupt
            rename(source, target)

        with patch.object(review_channel, "rename_no_clobber", side_effect=interrupt_before_rename), self.assertRaises(KeyboardInterrupt):
            self.run_review(answer, *flags)
        self.assertFalse(formal_path.exists())
        self.assertFalse(candidate.exists())
        self.assertEqual([path.name for path in candidate.parent.rglob("*") if path.is_file()], [".publish.lock"])

        class InterruptAtRegistration(list):
            def append(self, entry):
                super().append(entry)
                raise KeyboardInterrupt

        def interrupt_at_registration(root, relative, data, created, *, parent_identity=None):
            if relative != formal:
                return publish(root, relative, data, created, parent_identity=parent_identity)
            journal = InterruptAtRegistration(created)
            try:
                publish(root, relative, data, journal, parent_identity=parent_identity)
            finally:
                created[:] = journal

        with patch.object(review, "_publish_run_file", side_effect=interrupt_at_registration), self.assertRaises(KeyboardInterrupt):
            self.run_review(answer, *flags)
        self.assertFalse(formal_path.exists())
        self.assertEqual([path.name for path in candidate.parent.rglob("*") if path.is_file()], [".publish.lock"])

        def staging_removed(source, target):
            if target == formal_path:
                source.unlink()
                source.parent.rmdir()
            rename(source, target)

        with patch.object(review_channel, "rename_no_clobber", side_effect=staging_removed):
            code, output, error = self.run_review(answer, *flags)
        self.assertEqual(code, 2, (output, error))
        self.assertFalse(formal_path.exists())
        self.assertEqual(latest(), 1)
        self.assertEqual([path.name for path in candidate.parent.rglob("*") if path.is_file()], [".publish.lock"])

        def observe_commit(source, target):
            rename(source, target)
            if target == formal_path:
                self.assertEqual(candidate.read_bytes(), formal_path.read_bytes())
                self.assertEqual(latest(), 2)
                self.assertEqual(check(self.root, formal, "--blast").returncode, 0)
                self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
                observed.append(target)
                raise KeyboardInterrupt

        with patch.object(review_channel, "rename_no_clobber", side_effect=observe_commit), self.assertRaises(KeyboardInterrupt):
            self.run_review(answer, *flags)
        self.assertEqual(observed, [formal_path])
        self.assertEqual(latest(), 2)
        original = formal_path.read_bytes()
        formal_path.write_bytes(collision_bytes[first])
        self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
        formal_path.write_bytes(original)
        for field, value in (("round", True), ("round", 1), ("dispatch_id", None), ("dispatch_id", "D-foreign"),
                             ("run_report", None), ("run_report", first), ("run_report", "reviews/RV-absent.json"),
                             ("schema", None), ("type", "prd")):
            damaged = json.loads(original)
            fields = {"run_report": damaged["input"], "schema": damaged, "type": damaged}.get(field, damaged["rubric"]["lenses"])
            if value is None:
                del fields[field]
            else:
                fields[field] = value
            formal_path.write_bytes(json.dumps(damaged, ensure_ascii=False).encode("utf-8"))
            self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
            candidate.unlink()
            self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
            candidate.write_bytes(original)
        candidate.unlink()
        formal_path.write_bytes(original)
        self.assertEqual(latest(), 2)
        self.assertEqual(_call(["check", "--type", "code", "--root", str(self.root)])[0], 2)
        self.assertEqual(check(self.root, first_submission["report_path"], "--blast").returncode, 0)
        self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)

    def test_post_commit_directory_checks_cannot_roll_back(self):
        formal = "reviews/RV-post-commit.json"
        original_identity = review._dir_identity
        problems = []

        def fail_after_commit(path):
            if path == self.root / "reviews" and (self.root / formal).is_file() and len(problems) < 2:
                problems.append(path)
                return None
            return original_identity(path)

        with patch.object(review, "_dir_identity", side_effect=fail_after_commit):
            code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                  "--self-review-round", "1", "--report", formal)
        self.assertNotEqual(code, 0, (output, error))
        self.assertTrue(problems)
        self.assertEqual(check(self.root, formal, "--blast").returncode, 0)
        artifact = code_bundle.task_path(self.task)
        self.assertEqual(review_report.latest_completed_round(self.root, artifact, self.dispatch_id), 1)

    def test_valid_json_name_is_not_mistaken_for_a_staging_directory(self):
        first, _ = self.published(baseline_answer(), "--report", "reviews/.publish-result.json")
        second, _ = self.published(baseline_answer(), "--dispatch-id", "D-other", "--self-review-round", "1")
        self.assertNotEqual(second, first)
        self.assertEqual(check(self.root, first, "--blast").returncode, 0)

    def test_post_commit_residue_is_rejected_without_rollback(self):
        formal = "reviews/RV-residue.json"
        publish = review._publish_run_file
        residue = self.root / "reviews" / ".publish-residue"

        def leave_link(root, relative, data, created, *, parent_identity=None):
            publish(root, relative, data, created, parent_identity=parent_identity)
            if relative == formal:
                os.link(root / relative, residue)

        with patch.object(review, "_publish_run_file", side_effect=leave_link):
            code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                  "--self-review-round", "1", "--report", formal)
        self.assertNotEqual(code, 0, (output, error))
        self.assertIn("/publish", error)
        self.assertEqual(residue.read_bytes(), (self.root / formal).read_bytes())
        residue.unlink()
        self.assertEqual(check(self.root, formal, "--blast").returncode, 0)

    def test_missing_publish_primitive_is_rejected_at_startup(self):
        original = repository_bytes(self.root)

        def reject_link(*_args):
            review._invoke_channel.assert_not_called()
            raise OSError("hard links disabled")

        with patch.object(os, "link", side_effect=reject_link) as link:
            code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                  "--self-review-round", "1")
        self.assertEqual(code, 2, (output, error))
        problem = json.loads(output)[0]
        self.assertEqual((problem["code"], problem["path"]), ("E_CAPABILITY", "/publish"))
        self.assertIn("os.link", error)
        self.assertEqual(link.call_count, 1)
        self.assertEqual(repository_bytes(self.root), original)
        for unavailable in (AttributeError, NotImplementedError):
            with self.subTest(unavailable=unavailable), patch.object(os, "link", side_effect=unavailable("unavailable")):
                if unavailable is AttributeError:
                    del os.link
                code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                      "--self-review-round", "1")
                self.assertEqual(code, 2, (output, error))
                problem = json.loads(output)[0]
                self.assertEqual((problem["code"], problem["path"]), ("E_CAPABILITY", "/publish"))
                self.assertIn("os.link", error)
                self.channel_invocation.assert_not_called()
                self.assertEqual(repository_bytes(self.root), original)

    def test_mutated_candidate_is_refused_before_run_can_report_success(self):
        formal = "reviews/RV-candidate-race.json"
        rename = review_channel.rename_no_clobber

        def tamper_after_commit(source, target):
            rename(source, target)
            if target == self.root / formal:
                candidate, _, _, _ = review_lenses.pins(json.loads(target.read_bytes()))
                (self.root / candidate).write_bytes(target.read_bytes() + b"\n")

        with patch.object(review_channel, "rename_no_clobber", side_effect=tamper_after_commit):
            code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                  "--self-review-round", "1", "--report", formal)
        self.assertNotEqual(code, 0, (output, error))
        self.assertIn("/publish", error)
        self.assertTrue((self.root / formal).is_file())
        result = check(self.root, formal, "--blast")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertTrue(result.stderr.startswith(b"E_REVIEW_RECORD_STALE:"), result.stderr)

    def test_post_commit_temporary_directory_is_rejected_without_rollback(self):
        formal = "reviews/RV-stage-residue.json"
        cleanup = review.tempfile.TemporaryDirectory.cleanup
        verify = review_report.verify_publication
        retained = []

        def leave_stage(stage):
            if (self.root / formal).is_file() and stage.name.startswith(str(self.root / "reviews")):
                retained.append(stage)
                return
            cleanup(stage)

        def verify_with_residue(*args):
            self.assertTrue(any((self.root / "reviews").glob(".publish-*")))
            return verify(*args)

        with patch.object(review.tempfile.TemporaryDirectory, "cleanup", leave_stage), patch.object(
            review_report, "verify_publication", side_effect=verify_with_residue,
        ):
            code, output, error = self.run_review(baseline_answer(), "--dispatch-id", self.dispatch_id,
                                                  "--self-review-round", "1", "--report", formal)
        self.assertNotEqual(code, 0, (output, error))
        self.assertIn("/publish", error)
        self.assertTrue(list((self.root / "reviews").glob(".publish-*")))
        self.assertEqual(check(self.root, formal, "--blast").returncode, 0)
        for stage in retained:
            cleanup(stage)

    def test_reviews_directory_replaced_between_candidate_and_commit(self):
        formal = "reviews/RV-replacement.json"
        publish = review._publish_run_file
        original = repository_bytes(self.root)
        swapped = []

        def replace_directory(root, relative, data, created, *, parent_identity=None):
            if relative == formal:
                self.assertTrue(any(root.glob("dispatch/**/candidate.json")))
                (root / "reviews").rename(root / "reviews-old")
                (root / "reviews").mkdir()
                swapped.append(relative)
            publish(root, relative, data, created, parent_identity=parent_identity)

        with patch.object(review, "_publish_run_file", side_effect=replace_directory):
            code, output, error = self.run_review(baseline_answer(), "--report", formal)
        self.assertEqual(code, 2, (output, error))
        self.assertEqual(json.loads(output)[0]["code"], "E_CAPABILITY")
        self.assertEqual(swapped, [formal])
        self.assertFalse(list((self.root / "reviews").iterdir()))
        self.assertFalse((self.root / "reviews-old" / "RV-replacement.json").exists())
        self.assertEqual({path: data for path, data in repository_bytes(self.root).items() if path.name != ".publish.lock"}, original)

    def test_prior_with_matching_digests_from_another_dispatch_is_not_accepted(self):
        answer = baseline_answer()
        first, first_document = self.published(answer)
        foreign, foreign_document = self.published(answer, "--dispatch-id", "D-foreign", "--self-review-round", "1")
        draft = self.reviewing()
        wrong_dispatch = self._with_report(draft, self.independent(foreign_document))
        self.assertEqual(check(self.root, wrong_dispatch["report_path"], "--blast").returncode, 0)
        self._reject(submit, "E_RECEIPT_DISPATCH_MISMATCH", submit.accept_code, self.root, wrong_dispatch, actor=self.supervisor)
        first_release = self.independent(first_document)
        first_submission = self._with_report(draft, first_release)
        self.assertEqual(submit.accept_code(self.root, first_submission, actor=self.supervisor)["status"], "accepted")
        approved_prior = "reviews/RV-approved-first.json"
        (self.root / approved_prior).write_bytes(review_schema.serialize_report(first_release))
        copied_prior = "reviews/RV-unsigned-copy.json"
        (self.root / copied_prior).write_bytes((self.root / first).read_bytes())
        (self.root / "reviews/unrelated.json").write_bytes(b"[]")
        pending = self.root / review_lenses.run_base(first_document["input"]["artifact"]["path"], self.dispatch_id) / "2"
        pending.mkdir()
        (pending / ".publish.lock").touch()
        self.assertEqual(submit.accept_code(self.root, first_submission, actor=self.supervisor)["status"], "accepted")
        answer["lenses"]["biz"]["coverage"] = []
        flags = ("--dispatch-id", self.dispatch_id, "--self-review-round", "2", "--prior-review")
        code, _, err = self.run_review(answer, *flags, copied_prior)
        self.assertEqual(code, 2, err)
        self.assertIn("/input/run_report", err)
        _, delta = self.published(answer, *flags, approved_prior)
        self.assertEqual(delta["mode"], "delta")
        accepted = self.independent(delta)
        self.assertEqual(check(self.root, first_submission["report_path"], "--blast").returncode, 0)
        self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
        reviewed = self._with_report(draft, accepted)
        self.assertEqual(submit.accept_code(self.root, reviewed, actor=self.supervisor)["status"], "accepted")
        candidate, _, _, _ = review_lenses.pins(delta)
        candidate_path = self.root / candidate
        candidate_bytes = candidate_path.read_bytes()
        candidate_path.unlink()
        try:
            self.assert_same_rejection(reviewed, "E_REVIEW_RECORD_STALE")
            self._reject(submit, "E_REVIEW_RECORD_STALE", submit.accept_code, self.root, first_submission, actor=self.supervisor)
        finally:
            candidate_path.write_bytes(candidate_bytes)
        baseline = deepcopy(accepted)
        baseline["mode"] = "baseline"
        del baseline["input"]["prior"]
        for field in ("prior_report_sha256", "delta_diff_sha256"):
            del baseline["rubric"]["lenses"][field]
        self.assert_same_rejection(self._with_report(draft, baseline), "E_REVIEW_RECORD_STALE")
        foreign_answer = self.root / foreign_document["input"]["lens_answer"]["path"]
        prior = review_lenses.prior_binding(foreign, (self.root / foreign).read_bytes(), foreign_answer.read_bytes())
        accepted["input"]["prior"] = prior
        accepted["rubric"]["lenses"]["prior_report_sha256"] = prior["report_sha256"]
        self.assert_same_rejection(self._with_report(draft, accepted), "E_REVIEW_RECORD_STALE")

    def test_candidate_and_report_path_checks_match_and_do_not_read_history(self):
        answer = baseline_answer()
        answer["findings"] = [{"id": "F-01", "lens": "break", "path": self.source, "line": 1,
                              "severity": "P3", "code": "BREAK_API_CHANGED", "message": "changed value",
                              "evidence": "value = 1"}]
        run_report, document = self.published(answer)
        submission = self._with_report(self.reviewing(), self.independent(document))
        published = self.root / run_report
        published_raw = published.read_bytes()
        altered = deepcopy(document)
        altered["rubric"]["lenses"]["round"] = True
        published.write_bytes(review_schema.serialize_report(altered))
        try:
            self.assertEqual(check(self.root, run_report, "--blast").returncode, 2)
            self.assert_same_rejection(submission, "E_REVIEW_RECORD_STALE")
        finally:
            published.write_bytes(published_raw)
        published.write_bytes(published_raw + b"\n")
        try:
            self.assertEqual(check(self.root, run_report, "--blast").returncode, 2)
            self.assert_same_rejection(submission, "E_REVIEW_RECORD_STALE")
        finally:
            published.write_bytes(published_raw)
        relative, _, _, _ = review_lenses.pins(document)
        candidate = self.root / relative
        raw = candidate.read_bytes()
        missing_schema = deepcopy(document)
        del missing_schema["schema"]
        unknown = deepcopy(document)
        unknown["findings"][0]["code"] = "UNREGISTERED"
        schema_code = review_schema.validate_report(missing_schema)[0][0]["code"]
        self.assertIn(schema_code, ("E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE"))
        for changed, expected in ((missing_schema, "E_REVIEW_RECORD_STALE" if schema_code == "E_FIELD_MISSING" else schema_code),
                                  (unknown, "E_REVIEW_CODE_UNKNOWN")):
            with self.subTest(expected=expected):
                candidate.write_text(json.dumps(changed), encoding="utf-8")
                try:
                    self.assert_same_rejection(submission, expected)
                    self.assertEqual(_call(["check", "--type", "code", "--root", str(self.root)])[0], 2)
                finally:
                    candidate.write_bytes(raw)
        link = self.root / "extra-hardlink.json"
        os.link(self.root / submission["report_path"], link)
        try:
            self.assert_same_rejection(submission, "E_CAPABILITY")
            self.assertEqual(_call(["check", "--type", "code", "--root", str(self.root)])[0], 2)
        finally:
            link.unlink()
        with patch.object(review_checks, "_arch_history", side_effect=AssertionError("formal check read replay data")):
            self.assertEqual(_call(["check", "--root", str(self.root), submission["report_path"], "--blast"])[0], 0)
            self.assertEqual(submit.accept_code(self.root, submission, actor=self.supervisor)["status"], "accepted")

    def test_run_report_suffix_and_nested_path_do_not_bypass_shared_checks(self):
        _, document = self.published(baseline_answer())
        accepted = self.independent(document)
        draft = self.reviewing()
        valid = self._with_report(draft, accepted)
        nested = self.root / "reviews/nested/build.json"
        nested.parent.mkdir()
        nested.write_bytes((self.root / valid["report_path"]).read_bytes())
        self.assert_same_rejection({**valid, "report_path": "reviews/nested/build.json"}, "E_CAPABILITY")
        accepted["input"]["run_report"] = "reviews/old.report.md"
        accepted["rubric"]["run_channel"]["probe"]["actual_group_index"] = 99
        self.assert_same_rejection(self._with_report(draft, accepted), "E_REVIEW_RECORD_STALE")
