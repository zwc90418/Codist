import json
import shutil
import unittest
from copy import deepcopy
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review, review_schema, submit
from codist.canonical import sha256_hex
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_worker_contract import CODE_TASK, REUSE_CONFIG, _SubmissionFixture, _call


class _BundleFixture(_SubmissionFixture):
    task = CODE_TASK
    bundle = f"dispatch/{task}/code-bundle.json"
    evidence = f"dispatch/{task}/task.diff"
    source = "example.py"
    support = "support.py"
    fake = {"ok": True, "payload": {"config_sha256": "a" * 64, "probe_sha256": "b" * 64, "actual_group_index": 0,
            "actual_group": dict(kind="fixture", provider="offline", model="fake-1", effort="high", priority=1, timeout_s=10)}}

    def setUp(self):
        super().setUp()
        confirm_discipline(self.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copy2(REUSE_CONFIG / name, self.root / name)
        configure_readonly(self.root)
        self.bundle_path = self.root / self.bundle
        self.bundle_path.parent.mkdir(parents=True)
        (self.root / self.evidence).write_bytes(
            b"--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 0\n+value = 1\n"
            b"--- /dev/null\n+++ b/support.py\n@@ -0,0 +1 @@\n+enabled = True\n"
        )
        (self.root / self.source).write_bytes(b"value = 1\n")
        (self.root / self.support).write_bytes(b"enabled = True\n")
        self.changed = [self.source, self.support]
        self.bundle_path.write_bytes(self._build(self.changed, {"compile": True, "lint": True}).to_bytes())

    def _build(self, paths, facts):
        drawing_id, task_id = self.task.split("/")
        return code_bundle.build_bundle(self.root, drawing_id, task_id, paths, self.changed,
                                        {**facts, "diff_path": self.evidence, "arch_check": {"exit": 0}, "tests": {"exit": 0}}, self.at)

    def _run(self, flag, value, *extra):
        with patch.object(channel_adapter, "_default", FakeAdapter(baseline_answer())):
            return _call(["run", "--type", "code", flag, value, "--root", str(self.root), "--json", *extra])

    def _run_ok(self, flag, value, *extra):
        code, output, error = self._run(flag, value, *extra)
        self.assertEqual(code, 0, f"review run must locate the code-bundle: {error}")
        payload = json.loads(output)
        path = self.root / "reviews" / payload["report"]
        return payload, path, json.loads(path.read_bytes())


class CodeBundle(_BundleFixture, unittest.TestCase):
    def test_reproducible_bundle_and_locator(self):
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)):
            explicit, report_path, report = self._run_ok("--artifact", self.bundle)
            by_task, task_path, task_report = self._run_ok("--task", self.task)

        rebuild = self._build(reversed(self.changed), {"lint": True, "compile": True})
        data = self.bundle_path.read_bytes()
        self.assertEqual(rebuild.to_bytes(), data)
        self.assertEqual(data.count(b"\n"), 1)
        self.assertTrue(data.endswith(b"\n"))
        self.assertNotIn(b"\r", data)
        self.assertFalse(data.startswith(b"\xef\xbb\xbf"))
        self.assertEqual(explicit, by_task)
        self.assertEqual((report_path, report), (task_path, task_report))
        self.assertEqual(report["input"]["artifact"], {
            "kind": "code", "id": self.task, "rev": 1, "label": self.bundle,
            "path": self.bundle, "sha256": sha256_hex(data), "bytes_len": len(data),
        })
        self.assertEqual(report["input"]["materials"], rebuild.materials())
        print(f"bundle_sha256={explicit['sha256']} rebuilt_sha256={sha256_hex(rebuild.to_bytes())}")
        print(f"--artifact == --task {self.task}: {explicit['artifact']} diff_hash={rebuild.diff_hash}")

    def test_changed_reviewed_byte_is_stale(self):
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)) as channel:
            draft = self._submission(stage="build")
            _, run_report_path, report = self._run_ok("--artifact", self.bundle, "--dispatch-id",
                                                     draft["dispatch_id"], "--self-review-round", "1")
            report["coverage"].update(req_refs=["REQ-159"], ac_refs=["AC-185"], tasks=[self.task])
            report.update(at=self.at, conclusion="pass")
            report["reviewer"].update(by="fixture-reviewer", role="reviewer", independence_declared=True)
            binding = report["input"]["artifact"]
            self.assertEqual(draft["artifact"], {field: binding[field] for field in ("path", "sha256")})
            completed = submit.accept_code(self.root, draft, actor=self.worker)
            reviewing = submit.begin_code_review(self.root, {**draft, **completed}, actor=self.supervisor)
            reviewed = self._with_report({**draft, **reviewing}, report)
            self.assertEqual(submit.accept_code(self.root, reviewed, actor=self.supervisor)["status"], "accepted")
            immutable = [self.bundle_path, run_report_path, self.root / reviewed["report_path"]]
            original = {path: path.read_bytes() for path in immutable}
            for relative in (self.source, self.evidence):
                with self.subTest(material=relative):
                    path = self.root / relative
                    before = path.read_bytes()
                    offset = before.index(b"-value = 0") + len(b"-value = ") if relative == self.evidence else 0
                    path.write_bytes(before[:offset] + bytes([before[offset] ^ 2]) + before[offset + 1:])
                    try:
                        if relative == self.evidence:
                            old = json.loads(original[self.bundle_path])
                            rebuilt = self._build(self.changed, {"compile": True, "lint": True})
                            self.assertEqual([item.path for item in rebuilt.files if item.path != self.evidence],
                                             self.changed)
                            self.assertEqual({item.path: item.sha256 for item in rebuilt.files if item.path != self.evidence},
                                             {row["path"]: row["sha256"] for row in old["files"] if row["path"] != self.evidence})
                            self.assertEqual(old["diff_hash"], sha256_hex(before))
                            self.assertEqual(rebuilt.diff_hash, sha256_hex(path.read_bytes()))
                            self.assertNotEqual(rebuilt.diff_hash, old["diff_hash"])
                        channel.reset_mock()
                        code, _, error = self._run("--artifact", self.bundle)
                        self.assertEqual(code, 2, error)
                        self.assertIn("E_REVIEW_RECORD_STALE", error)
                        self.assertIn(relative, error)
                        channel.assert_not_called()
                        with self.assertRaises(submit.SubmitError) as caught:
                            submit.accept_code(self.root, reviewed, actor=self.supervisor)
                        self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")
                        self.assertIn(relative, str(caught.exception))
                        self.assertEqual({item: item.read_bytes() for item in immutable}, original)
                        print(f"{relative}: review run=2, accept_code=refused, both E_REVIEW_RECORD_STALE")
                    finally:
                        path.write_bytes(before)
            for field, replacement in (("path", "other/code-bundle.json"), ("sha256", "0" * 64), ("id", "DRW-9901/T02"),
                                       ("bytes_len", binding["bytes_len"] + 1), ("materials", {"diff": "0" * 64})):
                with self.subTest(report_binding=field):
                    tampered = deepcopy(report)
                    target = tampered["input"] if field == "materials" else tampered["input"]["artifact"]
                    target[field] = replacement
                    relative = f"reviews/changed-{field}.json"
                    raw = review_schema.serialize_report(tampered)
                    (self.root / relative).write_bytes(raw)
                    rejected = deepcopy(reviewed)
                    rejected.update(report_path=relative, report=tampered)
                    rejected["receipt"]["review"]["report_sha256"] = sha256_hex(raw)
                    with self.assertRaises(submit.SubmitError) as caught:
                        submit.accept_code(self.root, rejected, actor=self.supervisor)
                    self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")
                    self.assertIn("/input/materials" if field == "materials" else "/input/artifact", str(caught.exception))
            self.assertEqual({item: item.read_bytes() for item in immutable}, original)


class CodeBundleBoundary(_BundleFixture, unittest.TestCase):
    def test_case_aliases_cannot_cover_or_duplicate_files(self):
        drawing_id, task_id = self.task.split("/")
        facts = {"diff_path": self.evidence}
        alias = self.source.upper()
        for changed, declared in (([self.source], [alias]), ([self.source, alias], [self.source])):
            with self.subTest(changed=changed, declared=declared):
                with self.assertRaises(code_bundle.BundleError) as caught:
                    code_bundle.build_bundle(self.root, drawing_id, task_id, changed, declared, facts, self.at)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertIn("case aliases", str(caught.exception))

    def test_bare_file_cannot_start_review_or_reserve_dispatch(self):
        draft = self._submission(stage="build")
        linked = deepcopy(draft)
        digest = sha256_hex((self.root / self.source).read_bytes())
        linked.update(status="completed", artifact={"path": self.source, "sha256": digest})
        linked["receipt"]["artifact"]["hash"] = digest
        before = self.store.verified_events()
        with patch.object(review, "_invoke_channel") as channel:
            code, _, error = self._run("--artifact", self.source)
        self.assertEqual(code, 2, error)
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        channel.assert_not_called()
        with self.assertRaises(submit.SubmitError) as caught:
            submit.begin_code_review(self.root, linked, actor=self.supervisor)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(self.store.verified_events(), before)
        completed = submit.accept_code(self.root, draft, actor=self.worker)
        self.assertEqual(submit.begin_code_review(self.root, {**draft, **completed},
                                                  actor=self.supervisor)["status"], "reviewing")

    def test_acceptance_binds_task_to_dispatch_and_receipt(self):
        other_task = "DRW-9901/T02"
        for mismatch in ("dispatch", "receipt"):
            with self.subTest(mismatch=mismatch):
                dispatch_id = f"D-wrong-{mismatch}"
                draft = self._submission(stage="build", dispatch_id=dispatch_id,
                                         code_target=other_task if mismatch == "dispatch" else self.task)
                if mismatch == "receipt":
                    draft["receipt"]["artifact"]["id"] = other_task
                review_id = f"code:{dispatch_id}"
                self.store.append("review.requested", self.supervisor, {"kind": "review", "id": review_id}, {
                    "review_id": review_id, "dispatch_id": dispatch_id, "package": {"artifact": draft["artifact"]},
                    "rubric": review_schema.RUBRIC, "channels": [], "checklist": {},
                }, at=self.at)
                before = self.store.verified_events()
                reviewed = self._with_report(dict(draft, status="reviewing"), self._report("code"))
                with self.assertRaises(submit.SubmitError) as caught:
                    submit.accept_code(self.root, reviewed, actor=self.supervisor)
                self.assertEqual(caught.exception.code, "E_RECEIPT_DISPATCH_MISMATCH")
                self.assertIn(self.task, str(caught.exception))
                self.assertEqual(self.store.verified_events(), before)
