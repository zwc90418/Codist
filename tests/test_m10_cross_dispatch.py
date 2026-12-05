import json
import shutil
import unittest
from copy import deepcopy
from unittest.mock import patch

from codist import dispatch, review, review_lenses, review_schema, submit
from codist.canonical import sha256_hex
from tests.test_code_bundle import _BundleFixture


class CrossDispatch(_BundleFixture, unittest.TestCase):
    def _spec(self, dispatch_id):
        return dispatch.parse_spec({
            "dispatch_id": dispatch_id, "kind": "worker", "target": self.task,
            "runner": {"channel": "local", "vendor": "fixture", "model": "offline"},
            "timeout_s": 10, "prompt": "draft.txt",
        }, self.root)

    def _history(self):
        early, latest = "D-z-early", "D-a-latest"
        self._submission(stage="build", dispatch_id=early)
        first = self._run_report(early)
        self._run_report(early, 2, first)
        self.latest_draft = self._submission(stage="build", dispatch_id=latest)
        return first, self._run_report(latest)

    def _run_report(self, owner, number=1, prior=None):
        path = f"reviews/{owner}{f'-r{number}' if number > 1 else ''}.json"
        flags = ["--prior-review", prior] if prior else []
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)):
            self._run_ok("--task", self.task, "--dispatch-id", owner, "--self-review-round", str(number),
                         "--report", path, *flags)
        return path

    def _candidate(self, owner, number):
        base = review_lenses.run_base(self.bundle, owner)
        return self.root / base / str(number) / "candidate.json"

    def _publish_delta(self, template, owner, number, prior):
        """Emit fixture evidence in the producer's format, including for rejected chains."""
        report = json.loads((self.root / template).read_bytes())
        original = report["rubric"]["lenses"]
        source = self._candidate(original["dispatch_id"], original["round"])
        candidate = self._candidate(owner, number)
        shutil.copytree(source.parent, candidate.parent)
        old = json.loads((self.root / prior).read_bytes())
        answer_path = self.root / old["input"]["lens_answer"]["path"]
        binding = review_lenses.prior_binding(prior, (self.root / prior).read_bytes(), answer_path.read_bytes())
        current_answer = candidate.with_name(review_lenses.ANSWER_FILE)
        run_report = f"reviews/{owner}-r{number}.json"
        report["mode"] = "delta"
        report["input"].update(
            run_report=run_report, prior=binding,
            lens_answer=review_lenses.receipt(current_answer.relative_to(self.root).as_posix(),
                                            current_answer.read_bytes()),
        )
        original.update(dispatch_id=owner, round=number, trace_coverage="out-of-scope",
                        prior_report_sha256=binding["report_sha256"],
                        delta_diff_sha256=report["input"]["materials"]["diff"])
        raw = review_schema.serialize_report(report)
        self.assertNotEqual(raw, b"")
        candidate.write_bytes(raw)
        (self.root / run_report).write_bytes(raw)
        return report

    def _write_report(self, stage, report):
        run = report["rubric"]["lenses"]
        return super()._write_report(f"{stage}-{run['dispatch_id']}-r{run['round']}", report)

    def _reviewed(self, draft, report):
        completed = submit.accept_code(self.root, draft, actor=self.worker)
        reviewing = submit.begin_code_review(self.root, {**draft, **completed}, actor=self.supervisor)
        signed = deepcopy(report)
        signed.update(at=self.at, conclusion="pass", exits=["fixture business exit"])
        signed["reviewer"].update(by="fixture-reviewer", independence_declared=True)
        return self._with_report({**draft, **reviewing}, signed)

    def _reports(self):
        paths = [*(self.root / "reviews").glob("*.json"), *(self.root / "dispatch").rglob("candidate.json")]
        return {path.relative_to(self.root).as_posix(): path.read_bytes() for path in paths}

    def _assert_stale(self, reviewed, detail):
        with self.assertRaises(submit.SubmitError) as caught:
            submit.accept_code(self.root, reviewed, actor=self.supervisor)
        self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(detail, caught.exception.detail)

    def test_accept_latest_persisted_same_task_report(self):
        spec = self._spec("D-new")
        self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, spec))
        _, latest = self._history()
        self._run_report("D-unverified")
        before = self._reports()
        earlier = dispatch.select_cross_dispatch_prior(self.root, self._spec("D-a-latest"))
        self.assertEqual((earlier["path"], earlier["round"]), ("reviews/D-z-early-r2.json", 2))
        selected = dispatch.select_cross_dispatch_prior(self.root, spec)
        answer = self._candidate("D-a-latest", 1).with_name(review_lenses.ANSWER_FILE)
        self.assertEqual(selected, {
            "path": latest, "report_sha256": sha256_hex(before[latest]), "dispatch_id": "D-a-latest",
            "round": 1, "answer_sha256": sha256_hex(answer.read_bytes()),
        })
        self.assertEqual(self._reports(), before)

        draft = self._submission(stage="build", dispatch_id=spec.dispatch_id)
        report = self._publish_delta(latest, spec.dispatch_id, 2, selected["path"])
        self.assertEqual(report["input"]["prior"],
                         {key: selected[key] for key in ("path", "report_sha256", "answer_sha256")})
        reviewed = self._reviewed(draft, report)
        before = self._reports()
        self.assertEqual(submit.accept_code(self.root, reviewed, actor=self.supervisor),
                         {"status": "accepted", "report_sha256": sha256_hex(before[reviewed["report_path"]])})
        signed = json.loads(before[reviewed["report_path"]])
        self.assertEqual(set(signed["rubric"]["lenses"]["answer"]["lenses"]), {"biz", "break", "arch"})
        self.assertEqual(signed["exits"], ["fixture business exit"])
        self.assertEqual(self._reports(), before)

        # Change the same one byte in both fixture copies, preserving valid JSON and publication equality.
        changed = before[latest].replace(b'"by":"codist.review"', b'"by":"codist.reviev"', 1)
        self.assertEqual(sum(a != b for a, b in zip(changed, before[latest], strict=True)), 1)
        self.assertEqual(json.loads(changed)["reviewer"]["by"], "codist.reviev")
        self.assertNotEqual(sha256_hex(changed), selected["report_sha256"])
        (self.root / latest).write_bytes(changed)
        self._candidate("D-a-latest", 1).write_bytes(changed)
        altered = self._reports()
        self._assert_stale(reviewed, "/input/prior")
        self.assertEqual(self._reports(), altered)

    def test_selects_same_prior_before_and_after_dispatch_started(self):
        early = "D-early"
        self._submission(stage="build", dispatch_id=early)
        prior = self._run_report(early)

        spec = self._spec("D-current")
        requested = dispatch.request(self.store, spec, self.at, actor=self.supervisor)
        late = "D-late"
        self._submission(stage="build", dispatch_id=late)
        self._run_report(late)
        reports = self._reports()

        before = dispatch.select_cross_dispatch_prior(self.root, spec)
        self.store.append(dispatch.STARTED, self.supervisor, requested["object"], {
            "dispatch_id": spec.dispatch_id, "prompt_sha256": spec.prompt_sha256,
        }, at=self.at)
        after = dispatch.select_cross_dispatch_prior(self.root, spec)

        fields = ("path", "report_sha256", "dispatch_id", "round")
        expected = (prior, sha256_hex(reports[prior]), early, 1)
        self.assertEqual((tuple(before[key] for key in fields), tuple(after[key] for key in fields)),
                         (expected, expected))
        self.assertEqual(self._reports(), reports)

    def test_reject_explicit_older_report(self):
        early, latest = self._history()
        spec = self._spec("D-new")
        before = self._reports()
        self.assertEqual(dispatch.select_cross_dispatch_prior(self.root, spec, explicit_path=latest)["path"], latest)
        with self.assertRaises(review_lenses.LensError) as caught:
            dispatch.select_cross_dispatch_prior(self.root, spec, explicit_path=early)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(latest, caught.exception.detail)
        self.assertEqual(self._reports(), before)

        draft = self._submission(stage="build", dispatch_id=spec.dispatch_id)
        reviewed = self._reviewed(draft, self._publish_delta(latest, spec.dispatch_id, 2, early))
        before = self._reports()
        self._assert_stale(reviewed, "skipped")
        self.assertEqual(self._reports(), before)

    def test_reject_skipped_intermediate_round(self):
        early, latest = self._history()
        spec = self._spec("D-new")
        self.assertEqual(dispatch.select_cross_dispatch_prior(self.root, spec)["path"], latest)
        for case, draft, number, prior, detail in (
            ("cross-dispatch", self._submission(stage="build", dispatch_id=spec.dispatch_id), 2, early, "skipped"),
            ("same-dispatch", self.latest_draft, 3, latest, "immediately preceding round"),
        ):
            with self.subTest(case=case):
                report = self._publish_delta(latest, draft["dispatch_id"], number, prior)
                reviewed = self._reviewed(draft, report)
                before = self._reports()
                self._assert_stale(reviewed, detail)
                self.assertEqual(self._reports(), before)
