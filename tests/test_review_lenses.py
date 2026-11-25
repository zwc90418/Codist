import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from difflib import unified_diff
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review_channel, review_model, review_schema
from codist.ledger_store import Ledger
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_review_channel import SEED_AT, _TempFixture, _call, _reset_ledger


class ReviewLenses(_TempFixture):
    task = "DRW-9901/T01"
    dispatch = "D-lenses-fixture"
    diff = "--- a/example.py\n+++ b/example.py\n@@ -1,2 +1,2 @@\n-value = 0\n+value = 1\n stable = 2\n"

    def setUp(self):
        super().setUp()
        temporary = self.enterContext(TemporaryDirectory())
        self.codist_home = Path(temporary).resolve() / "codist-home"
        self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}))
        self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))

    def _fixture(self, *, facts=None, declared=("example.py",)):
        root = self.copy_fixture("reuse-config")
        confirm_discipline(root)
        configure_readonly(root)
        (root / "example.py").write_bytes(b"value = 1\nstable = 2\n")
        (root / "task.diff").write_bytes(self.diff.encode())
        bundle_path = root / code_bundle.task_path(self.task)
        bundle_path.parent.mkdir(parents=True)
        self._bundle(root, facts=facts, declared=declared)
        return root

    def _bundle(self, root, *, facts=None, declared=("example.py",), changed=("example.py",)):
        if facts is None:
            facts = {"arch_check": {"exit": 0}, "tests": {"exit": 0}}
        bundle = code_bundle.build_bundle(root, *self.task.split("/"), changed, declared,
                                          {"diff_path": "task.diff", **facts}, SEED_AT)
        (root / code_bundle.task_path(self.task)).write_bytes(bundle.to_bytes())
        return bundle

    def _run(self, root, answer, *extra):
        adapter = FakeAdapter(answer)
        with patch.object(channel_adapter, "_default", adapter):
            code, output, error = _call(["run", "--type", "code", "--task", self.task, "--json",
                                         "--root", str(root), "--dispatch-id", self.dispatch,
                                         "--self-review-round", "1", *extra])
        return code, output, error, adapter.calls

    def _assert_report(self, root, result, answer, *, retain=False):
        code, output, error, calls = result
        self.assertEqual(code, 0, error)
        self.assertEqual(len(calls), 1, "review run must call Adapter.execute once for the three lenses")
        request = calls[0][1]
        self.assertIs(request.read_only, True)
        self.assertIn(str(request.log_dir / "lens-answer.json"), request.prompt.splitlines()[0])
        self.assertIn("不得运行测试命令", request.prompt)
        payload = json.loads(output)
        self.assertEqual(set(payload["channel"]), {"reuse", "probe"})
        path = root / "reviews" / payload["report"]
        document = json.loads(path.read_bytes())
        self.assertEqual(document["rubric"]["lenses"]["answer"], answer)
        self.assertEqual(document["rubric"]["lenses"]["verdict"], dict.fromkeys(("biz", "break", "arch"), "accepted"))
        self.assertCountEqual(document["findings"], answer["findings"])
        self.assertFalse(document["reviewer"]["independence_declared"])
        check, _, error = _call(["check", "--type", "code", "--root", str(root)])
        self.assertEqual(check, 0, error)
        pins = document["input"]
        receipt = pins["lens_answer"]
        saved = root / receipt["path"]
        self.assertEqual(json.loads(saved.read_bytes()), answer)
        self.assertEqual(receipt["sha256"], hashlib.sha256(saved.read_bytes()).hexdigest())
        self.assertEqual(receipt["bytes_len"], saved.stat().st_size)
        candidate = saved.parent / "candidate.json"
        snapshot = saved.parent / "code-bundle.json"
        self.assertEqual(saved.parent.parent.name, document["rubric"]["lenses"]["dispatch_id"])
        self.assertEqual(snapshot.read_bytes(),
                         (root / code_bundle.task_path(self.task)).read_bytes())
        self.assertEqual(json.loads(candidate.read_bytes()), document)
        self.assertEqual(document["reviewer"]["channel"], document["rubric"]["lenses"]["channel"])
        if not retain:
            for artifact in (path, saved, candidate, snapshot):
                artifact.unlink()
        return path, document, candidate

    def _assert_refused(self, result, fragment, *, calls=1, error_code="E_FIELD_OUT_OF_RANGE"):
        code, output, error, executions = result
        self.assertEqual(code, 2, (output, error))
        self.assertIn(fragment, error)
        self.assertEqual(json.loads(output)[0]["code"], error_code)
        self.assertEqual(len(executions), calls)

    def _second_round(self, root, first):
        _reset_ledger(root)
        self._request(root, self.dispatch)
        return ("--prior-review", first.relative_to(root).as_posix())

    def _request(self, root, dispatch):
        manifest = code_bundle.task_path(self.task)
        Ledger(root).append("review.requested", {"role": "supervisor", "id": "fixture"},
                            {"kind": "review", "id": "code-lens-fixture"}, {
            "review_id": "code-lens-fixture", "dispatch_id": dispatch,
            "package": {"artifact": {"path": manifest, "sha256": hashlib.sha256((root / manifest).read_bytes()).hexdigest()}},
            "channels": [], "rubric": review_schema.RUBRIC, "checklist": {},
        }, at=SEED_AT)

    def _finding(self, *, identity="F1", lens="break", path="example.py", line=1, severity="P3", **fields):
        return dict(id=identity, lens=lens, path=path, line=line, severity=severity,
                    code={"biz": "BIZ_AC_MISMATCH", "break": "BREAK_API_CHANGED", "arch": "ARCH_LAYER_VIOLATION"}[lens],
                    message="reviewed the changed value", evidence="value = 1 on line 1", **fields)

    def test_baseline_single_call_three_lenses_boundaries_no_tests_and_fake_assertions(self):
        root = self._fixture()
        answer = baseline_answer()
        _, document, _ = self._assert_report(root, self._run(root, answer), answer)
        self.assertEqual(document["mode"], "baseline")
        self.assertEqual(document["rubric"]["lenses"]["trace_coverage"], "unverifiable")
        source = "def get_value(authorized):\n    return 1 if authorized else 0\n"
        tests = ("from example import get_value\n\ndef test_verified():\n    assert get_value(True) == 1\n"
                 "    assert get_value(False) == 0\n\ndef test_tautology():\n    assert True\n"
                 "\ndef test_not_called():\n    assert get_value is not None\n"
                 "\ndef test_missing_condition():\n    assert get_value(True) == 1\n")
        paths = ("example.py", "test_example.py")
        parts = []
        for path, body in zip(paths, (source, tests), strict=True):
            file = root / path
            previous = file.read_bytes().decode() if file.exists() else ""
            file.write_bytes(body.encode())
            parts.extend(unified_diff(previous.splitlines(keepends=True), body.splitlines(keepends=True),
                                      fromfile=f"a/{path}", tofile=f"b/{path}"))
        (root / "task.diff").write_bytes("".join(parts).encode())
        self._bundle(root, changed=paths, declared=paths)
        answer["lenses"] = dict(reversed(list(answer["lenses"].items())))
        verified = dict(req="REQ-12", ac="AC-18", assertion="verified", test="test_example.py:4",
                        call="example.get_value(authorized)", expected="True -> 1, False -> 0", observed="True -> 1, False -> 0",
                        evidence="test compares both results in the patch: ```assert get_value(True) == 1```")
        answer["lenses"]["biz"]["coverage"] = [verified]
        self._assert_report(root, self._run(root, answer), answer)
        for defect, line in (("tautology", 8), ("not-called", 11), ("missing-condition", 14)):
            with self.subTest(defect=defect):
                self._bundle(root, changed=paths, declared=paths, facts={
                    "arch_check": {"exit": 0}, "tests": {"exit": 0},
                    "known_defects": [{"kind": defect, "path": "test_example.py", "line": line}],
                })
                honest = {**verified, "assertion": defect, "test": f"test_example.py:{line}",
                          "evidence": tests.splitlines()[line - 1].strip(), "reason": f"{defect}: AC-18 not verified"}
                answer["lenses"]["biz"]["coverage"] = [honest]
                self._assert_report(root, self._run(root, answer), answer)
                answer["lenses"]["biz"]["coverage"] = [{**honest, "assertion": "verified"}]
                self._assert_refused(self._run(root, answer), "/lenses/biz/coverage")
                answer["lenses"]["biz"]["coverage"] = [verified]
                self._assert_refused(self._run(root, answer), "已知断言缺陷须逐条处置")
        self._bundle(root, changed=paths, declared=paths)
        answer["lenses"]["biz"]["coverage"] = [{**verified, "evidence": "test_example.py:12"}]
        self._assert_refused(self._run(root, answer), "/lenses/biz/coverage")
        answer = baseline_answer()
        del answer["lenses"]["break"]["boundaries"]["concurrency"]["evidence"]
        self._assert_refused(self._run(root, answer), "/lenses/break/boundaries/concurrency")
        answer = baseline_answer()
        answer["findings"] = [self._finding(lens="arch", rule="R1", severity="P1", basis="hypothetical")]
        self._assert_refused(self._run(root, answer), "/findings/basis")
        answer["findings"][0]["basis"] = "observed"
        self._assert_refused(self._run(root, answer), "/findings/basis")
        answer["findings"][0].update(observation="fixture module contains two implementations of the same rule",
                                     reproduction="compare both functions on the zero-input case")
        self._assert_report(root, self._run(root, answer), answer)
        answer["findings"][0].update(severity="P3", action="add-abstraction", basis="hypothetical")
        self._assert_refused(self._run(root, answer), "/findings/basis")
        drawing = root / "drawings" / "DRW-9901.md"
        drawing.parent.mkdir(exist_ok=True)
        drawing.write_text('\x60\x60\x60codist-drawing\n{"tasks":[]}\n\x60\x60\x60\n', encoding="utf-8")
        self._assert_refused(self._run(root, baseline_answer()), "覆盖不可核")
        contract = {"tasks": [{"task_id": "T01", "traces": {"req_refs": ["REQ-12", "REQ-13"], "ac_refs": ["AC-18", "AC-19"]}}]}
        drawing.write_text(f"```codist-drawing\n{json.dumps(contract)}\n```\n", encoding="utf-8")
        answer = baseline_answer()
        self._assert_refused(self._run(root, answer), "全部 REQ/AC")
        coverage = answer["lenses"]["biz"]["coverage"]
        coverage.append({**coverage[0], "req": "REQ-13", "ac": "AC-19"})
        self._assert_report(root, self._run(root, answer), answer)

    def test_baseline_rejects_each_missing_lens(self):
        root = self._fixture()
        for missing in ("biz", "break", "arch"):
            answer = baseline_answer()
            del answer["lenses"][missing]
            with self.subTest(missing=missing):
                self._assert_refused(self._run(root, answer), "通道没提供结构化作答", error_code="E_FIELD_MISSING")
        for malformed in (None, '{"lenses":', "not JSON", "[]"):
            with self.subTest(malformed=malformed):
                self._assert_refused(self._run(root, malformed), "/lenses", error_code="E_FIELD_MISSING")
        self.assertFalse(list((root / "reviews").glob("RV-*.json")))
        answer = baseline_answer()
        occupied = root / "reviews" / "occupied.json"
        occupied.parent.mkdir(exist_ok=True)
        occupied.write_bytes(b"existing report")
        self._assert_refused(self._run(root, answer, "--report", "reviews/occupied.json"), "不得覆盖", error_code="E_CAPABILITY")
        self.assertEqual(occupied.read_bytes(), b"existing report")
        self.assertFalse(list(root.glob("dispatch/**/candidate.json")))
        failed_root = self._fixture()
        blocked_answer = failed_root / "dispatch/DRW-9901/T01/review-runs" / self.dispatch / "1/lens-answer.json"
        blocked_answer.mkdir(parents=True)
        self._assert_refused(self._run(failed_root, answer), "不得覆盖", error_code="E_CAPABILITY")
        self.assertFalse(list((failed_root / "reviews").glob("RV-*.json")))
        self.assertFalse(list(failed_root.glob("dispatch/**/candidate.json")))
        blocked_answer.rmdir()
        retry = {**answer, "findings": [self._finding()]}
        self._assert_report(failed_root, self._run(failed_root, retry), retry, retain=True)
        publish_root = self._fixture()
        rename = review_channel.rename_no_clobber
        target = publish_root / "reviews" / "publish.json"
        contenders = []
        def fail_commit(source, destination):
            if destination == target:
                contenders.append(self._run(publish_root, answer, "--report", "reviews/competing.json"))
                raise OSError("fixture pre-commit failure")
            return rename(source, destination)

        with patch.object(review_channel, "rename_no_clobber", side_effect=fail_commit):
            failed = self._run(publish_root, answer, "--report", "reviews/publish.json")
        self.assertEqual((failed[0], len(failed[3])), (2, 1), failed[2])
        contender, = contenders
        self._assert_refused(contender, "同一派发轮次正在发布", error_code="E_CAPABILITY")
        self.assertIn("fixture pre-commit failure", failed[2])
        self.assertFalse(target.exists())
        self.assertFalse(list(publish_root.glob("dispatch/**/lens-answer.json")))
        self.assertFalse(list(publish_root.glob("dispatch/**/candidate.json")))
        self._assert_report(publish_root, self._run(publish_root, retry, "--report", "reviews/publish.json"), retry, retain=True)
        cleanup_root = self._fixture()
        cleanup_target = cleanup_root / "reviews" / "cleanup.json"
        cleanup = TemporaryDirectory.__exit__
        def fail_after_commit(staging, *exc):
            result = cleanup(staging, *exc)
            if Path(staging.name).parent == cleanup_target.parent and cleanup_target.exists():
                raise OSError("fixture stage cleanup failure after commit")
            return result

        with patch.object(TemporaryDirectory, "__exit__", fail_after_commit):
            committed = self._run(cleanup_root, answer, "--report", "reviews/cleanup.json")
        self._assert_refused(committed, "fixture stage cleanup failure", error_code="E_CAPABILITY", calls=1)
        self.assertEqual(_call(["check", "reviews/cleanup.json", "--blast", "--root", str(cleanup_root)])[0], 0)
        stat_root = self._fixture()
        stat_target = stat_root / "reviews" / "stat.json"
        published = []
        original_stat = Path.stat
        def mark_commit(source, destination):
            rename(source, destination)
            if destination == stat_target:
                published.append(destination.parent)

        def fail_stat(path, *args, **kwargs):
            if published and path == published[-1] and kwargs.get("follow_symlinks") is False:
                published.pop()
                raise OSError("fixture transient directory stat failure")
            return original_stat(path, *args, **kwargs)

        with patch.object(review_channel, "rename_no_clobber", side_effect=mark_commit), patch.object(Path, "stat", fail_stat):
            committed = self._run(stat_root, answer, "--report", "reviews/stat.json")
        self.assertTrue(stat_target.exists())
        self._assert_refused(committed, "正式报告已提交，不撤回", error_code="E_CAPABILITY", calls=1)
        self.assertEqual(_call(["check", "reviews/stat.json", "--blast", "--root", str(stat_root)])[0], 0)
        for options, fragment in (({"declared": False}, "read_only: true"),
                                  ({"declared": True, "argv": ["fixture", "--sandbox=workspace-write"]}, "read_only: true"),
                                  ({"model": "not-the-probed-model"}, "实际送审组与探针不一致")):
            configure_readonly(root, **options)
            self._assert_refused(self._run(root, answer), fragment, calls=0)
        for options, proof in (({}, "declared"), ({"argv": ["fixture", "-s", "read-only"]}, "argv")):
            configure_readonly(root, **options)
            _, document, _ = self._assert_report(root, self._run(root, answer), answer)
            self.assertEqual(document["reviewer"]["channel"], {
                "provider": "offline", "model": "fake-1", "group_index": 0, "read_only": proof,
            })
        settings = root / ".codist" / "agents.json"
        settings.write_text(json.dumps({"defaults": {"review": {"read_only": True}}}), encoding="utf-8")
        _, document, _ = self._assert_report(root, self._run(root, answer), answer)
        self.assertEqual(document["reviewer"]["channel"]["read_only"], "declared")
        result = self._run(root, answer, "--report", "reviews/custom.json")
        report, document, candidate = self._assert_report(root, result, answer, retain=True)
        check_specific = ["check", "--type", "code", "--root", str(root), "--report"]
        self.assertEqual(_call([*check_specific, "reviews/custom.json"])[0], 0)
        alias = report.with_name("copied.json")
        original = report.read_bytes()
        report.write_bytes(original.replace(code_bundle.task_path(self.task).encode(), b"example.py"))
        code, _, error = _call([*check_specific, "reviews/custom.json"])
        self.assertEqual(code, 2, error)
        self.assertIn("E_REVIEW_RECORD_STALE", error)
        report.write_bytes(original)
        alias.write_bytes(original)
        code, _, error = _call([*check_specific, "reviews/copied.json"])
        self.assertEqual(code, 2, error)
        self.assertIn("E_FIELD_OUT_OF_RANGE", error)
        tampered = deepcopy(document)
        tampered["reviewer"]["channel"]["group_index"] = 99
        tampered["rubric"]["lenses"]["channel"]["group_index"] = 99
        canonical = candidate.read_bytes()
        candidate.write_bytes(review_schema.validate_report(tampered)[1])
        report.write_bytes(review_schema.serialize_report(tampered))
        code, _, error = _call([*check_specific, "reviews/custom.json"])
        self.assertEqual(code, 2, error)
        self.assertIn("声明通道与探针实际选组不一致", error)
        report.write_bytes(original.replace(document["input"]["lens_answer"]["sha256"].encode(), b"0" * 64))
        candidate.write_bytes(canonical)
        for args in (check_specific[:-1], [*check_specific, "reviews/custom.json"]):
            code, _, error = _call(args)
            self.assertEqual(code, 2, error)
            self.assertIn("E_REVIEW_RECORD_STALE", error)
        report.write_bytes(original)
        saved = root / document["input"]["lens_answer"]["path"]
        saved.write_bytes(saved.read_bytes() + b"\n")
        code, _, error = _call(["check", "--type", "code", "--root", str(root)])
        self.assertEqual(code, 2, error)
        self.assertIn("E_REVIEW_RECORD_STALE", error)

    def test_prescreen_failure_exits_without_channel_call(self):
        green = {"arch_check": {"exit": 0}, "tests": {"exit": 0}}
        for gate in green:
            for receipt in ({"exit": 1}, {"exit": False}, None):
                with self.subTest(gate=gate, receipt=receipt):
                    facts = deepcopy(green)
                    if receipt is None:
                        del facts[gate]
                    else:
                        facts[gate] = receipt
                    root = self._fixture(facts=facts)
                    self._assert_refused(self._run(root, baseline_answer()), f"/code_facts/{gate}/exit", calls=0,
                                         error_code="E_FIELD_OUT_OF_RANGE" if receipt == {"exit": 1} else "E_FIELD_MISSING")
                    self.assertFalse((root / "ledger" / "current.jsonl").exists())
                    self.assertFalse(list((root / "reviews").glob("RV-*.json")))
        damaged = self._fixture()
        _reset_ledger(damaged)
        Ledger(damaged).path.write_bytes(b"not a ledger event\n")
        self._assert_refused(self._run(damaged, baseline_answer()), "/ledger", calls=0,
                             error_code="E_SEGMENT_TAMPERED")

    def test_delta_rejects_new_p1_on_unchanged_lines(self):
        root = self._fixture()
        answer = baseline_answer()
        old = self._finding(identity="OLD", severity="P1", line=2)
        note = self._finding(identity="NOTE", severity="P3", line=2)
        answer["findings"] = [old, note]
        _, _, first = self._assert_report(root, self._run(root, answer), answer, retain=True)
        prior = self._second_round(root, first)
        self._assert_refused(self._run(root, baseline_answer()), prior[1], calls=0, error_code="E_FIELD_MISSING")
        original_candidate = first.read_bytes()
        first.unlink()
        self._assert_refused(self._run(root, baseline_answer()), prior[1], calls=0, error_code="E_FIELD_MISSING")
        first.write_bytes(original_candidate)
        repeated = baseline_answer()
        repeated["findings"] = [self._finding(identity="NEW", severity="P1"),
                                *[{**item, "recheck": "the old line remains unchanged"} for item in (old, note)]]
        self._assert_refused(self._run(root, repeated, *prior), "/findings/line")
        isolated = self._run(root, answer, "--dispatch-id", "D-isolated")
        _, _, isolated_candidate = self._assert_report(root, isolated, answer, retain=True)
        self.assertEqual(isolated_candidate.parent.parent.name, "D-isolated")
        self.assertEqual(isolated_candidate.parent.name, first.parent.name)
        self.assertNotEqual(isolated_candidate, first)
        manifest = code_bundle.task_path(self.task)
        with self.assertRaises(review_model.AxisError) as caught:
            review_model.axes(root, "code", manifest, prior_report={"report_sha256": "abc", "round": 2})
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_refused(self._run(root, answer, *prior, "--dispatch-id", "D-wrong"), "/prior-review", calls=0)
        _reset_ledger(root)
        self._request(root, "D-wrong")
        self._assert_refused(self._run(root, answer, *prior), "/prior-review", calls=0)
        self._request(root, self.dispatch)
        original_prior = first.read_bytes()
        fragment = {"type": "code", "input": {"artifact": {"id": self.task, "path": manifest}}, "findings": []}
        self._assert_refused(self._run(root, answer, "--prior-review", json.dumps(fragment)), "/prior-review", calls=0)
        first.write_text(json.dumps(fragment), encoding="utf-8")
        try:
            self._assert_refused(self._run(root, answer, *prior), "schema 必须是 codist/review@2", calls=0)
        finally:
            first.write_bytes(original_prior)
        (root / "example.py").write_bytes(b"value = 2\nstable = 2\n")
        (root / "task.diff").write_bytes(self.diff.replace("-value = 0\n+value = 1", "-value = 1\n+value = 2").encode())
        bundle = self._bundle(root, facts={"arch_check": {"exit": 0}, "tests": {"exit": 0, "cmd": "round-two-receipt"}})
        answer["lenses"]["biz"]["coverage"] = []
        answer["findings"] = [self._finding(identity="NEW", severity="P1", line=2)]
        self._assert_refused(self._run(root, answer, *prior), "/findings/line")
        recycled = {**note, "severity": "P1", "recheck": "issue still present"}
        self._assert_refused(self._run(root, {**answer, "findings": [recycled]}, *prior), "/findings/line")
        self._assert_refused(self._run(root, {**answer, "findings": [{**recycled, "line": 1}]}, *prior), "被替换")
        spanning = self._finding(identity="NEW", severity="P1", end_line=2)
        self._assert_refused(self._run(root, {**answer, "findings": [spanning]}, *prior), "/findings/line")
        answer["findings"] = [self._finding(identity="NEW", severity="P1")]
        self._assert_refused(self._run(root, answer, *prior), "遗漏旧未结 finding：NOTE, OLD")
        self._assert_refused(self._run(root, {**answer, "findings": [old]}, *prior), "/findings/recheck")
        answer["findings"].extend([{**old, "recheck": "the old value on line 2 is unchanged and the P1 still applies"},
                                  {**note, "recheck": "the note on the unchanged line still applies"},
                                  self._finding(identity="CRITICAL", severity="P0", line=2)])
        result = self._run(root, answer, *prior)
        report, document, second = self._assert_report(root, result, answer, retain=True)
        self.assertIn("round-two-receipt", result[3][0][1].prompt)
        self.assertEqual(document["mode"], "delta")
        verdict = document["rubric"]["lenses"]
        self.assertEqual(verdict["round"], 2)
        self.assertEqual(verdict["dispatch_id"], self.dispatch)
        self.assertEqual(verdict["prior_report_sha256"], hashlib.sha256(first.read_bytes()).hexdigest())
        first_answer = first.parent / "lens-answer.json"
        self.assertEqual(document["input"]["prior"], {"path": prior[1], "report_sha256": verdict["prior_report_sha256"],
                         "answer_sha256": hashlib.sha256(first_answer.read_bytes()).hexdigest()})
        self.assertEqual(review_model.check_axes(root, "code", manifest, document,
                         prior_report={"report_sha256": verdict["prior_report_sha256"], "round": 2}), [])
        self.assertEqual(verdict["delta_diff_sha256"], bundle.diff_hash)
        self.assertEqual(bundle.diff_hash, hashlib.sha256((root / "task.diff").read_bytes()).hexdigest())
        original = report.read_bytes()
        for field in ("prior_report_sha256", "delta_diff_sha256"):
            with self.subTest(field=field):
                tampered = json.loads(original)
                tampered["rubric"]["lenses"][field] = "0" * 64
                report.write_text(json.dumps(tampered), encoding="utf-8")
                try:
                    code, _, error = _call(["check", "--type", "code", "--root", str(root)])
                    self.assertEqual(code, 2, error)
                    self.assertIn("E_REVIEW_RECORD_STALE", error)
                finally:
                    report.write_bytes(original)
        saved = root / document["input"]["lens_answer"]["path"]
        for path, altered in ((first, original_prior + b"\n"), (saved, saved.read_bytes() + b"\n"),
                              (report, original.replace(b'"read_only":"declared"', b'"read_only":"argv"', 1))):
            before = path.read_bytes()
            try:
                path.write_bytes(altered)
                code, _, error = _call(["check", "--type", "code", "--root", str(root)])
                self.assertEqual(code, 2, error)
                self.assertIn("E_REVIEW_RECORD_STALE", error)
            finally:
                path.write_bytes(before)
        settings = root / ".codist" / "agents.json"
        original_config = settings.read_bytes()
        settings.write_text(json.dumps({**json.loads(original_config), "max_self_review_rounds": 1}), encoding="utf-8")
        self._assert_refused(self._run(root, answer, *prior), "max_rounds_reached", calls=0)
        settings.write_bytes(original_config)
        self._request(root, self.dispatch)
        second_bytes = second.read_bytes()
        second.unlink()
        self._assert_refused(self._run(root, answer), second.relative_to(root).as_posix(), calls=0,
                             error_code="E_FIELD_MISSING")
        second.write_bytes(second_bytes)
        (root / "example.py").write_bytes(b"value = 3\nstable = 2\n")
        (root / "task.diff").write_bytes(self.diff.replace("-value = 0\n+value = 1", "-value = 2\n+value = 3").encode())
        self.assertNotEqual(self._bundle(root).diff_hash, verdict["delta_diff_sha256"])
        third_answer = deepcopy(answer)
        for finding in third_answer["findings"]:
            finding["recheck"] = "reviewed again against the third-round snapshot"
        third_flags = ("--prior-review", second.relative_to(root).as_posix())
        self._assert_report(root, self._run(root, third_answer, *third_flags), third_answer, retain=True)
        snapshot = second.parent / "code-bundle.json"
        snapshot_bytes = snapshot.read_bytes()
        snapshot.unlink()
        code, _, error = _call(["check", "--type", "code", "--root", str(root)])
        self.assertEqual(code, 2, error)
        self.assertIn("E_REVIEW_RECORD_STALE", error)
        snapshot.write_bytes(snapshot_bytes)
        other = self._fixture()
        base_answer = baseline_answer()
        base_answer["findings"] = [old]
        official, _, prior_candidate = self._assert_report(
            other, self._run(other, base_answer, "--report", "reviews/RV-fixture.json"), base_answer, retain=True,
        )
        official_prior = self._second_round(other, official)
        base_answer["lenses"]["biz"]["coverage"] = []
        erased = json.loads(official.read_bytes())
        erased["findings"] = []
        official.write_text(json.dumps(erased), encoding="utf-8")
        self._assert_refused(self._run(other, base_answer, *official_prior), "内嵌作答已变化", calls=0,
                             error_code="E_REVIEW_RECORD_STALE")
        official.write_bytes(prior_candidate.read_bytes())
        old_answer = prior_candidate.parent / "lens-answer.json"
        old_bytes = old_answer.read_bytes()
        old_answer.unlink()
        self._assert_refused(self._run(other, base_answer, *official_prior), "lens-answer.json", calls=0,
                             error_code="E_FIELD_MISSING")
        old_answer.write_bytes(old_bytes)
        base_answer["findings"] = [{**old, "recheck": "still open on line 2"}]
        _, official_delta, _ = self._assert_report(other, self._run(other, base_answer, *official_prior), base_answer, retain=True)
        self.assertEqual(official_delta["input"]["prior"]["path"], "reviews/RV-fixture.json")
        official.write_bytes(official.read_bytes() + b"\n")
        code, _, error = _call(["check", "--type", "code", "--root", str(other)])
        self.assertEqual(code, 2, error)
        self.assertIn("前报字节或 delta diff 绑定已变化", error)
        quoted_root = self._fixture()
        quoted_base = baseline_answer()
        _, _, quoted_first = self._assert_report(quoted_root, self._run(quoted_root, quoted_base), quoted_base, retain=True)
        quoted_prior = self._second_round(quoted_root, quoted_first)
        quoted_path = "新.py"
        (quoted_root / quoted_path).write_bytes(b"value = 1\n")
        octal = "".join(chr(92) + str(code) for code in (346, 226, 260))  # git 引号路径的 \ooo 文本
        (quoted_root / "task.diff").write_bytes(
            f'--- /dev/null\n+++ "b/{octal}.py"\n@@ -0,0 +1 @@\n+value = 1\n'.encode("utf-8"))
        self._bundle(quoted_root, changed=(quoted_path,), declared=(quoted_path,))
        quoted_base["findings"] = [self._finding(path=quoted_path, severity="P1")]
        self._assert_report(quoted_root, self._run(quoted_root, quoted_base, *quoted_prior), quoted_base, retain=True)
        cumulative = self._fixture()
        source = cumulative / "example.py"
        diff = cumulative / "task.diff"
        source.write_bytes(b"original_addition = 1\n")
        diff.write_bytes(b"--- /dev/null\n+++ b/example.py\n@@ -0,0 +1 @@\n+original_addition = 1\n")
        initial = self._bundle(cumulative)
        base = baseline_answer()
        _, _, baseline = self._assert_report(cumulative, self._run(cumulative, base), base, retain=True)
        flags = self._second_round(cumulative, baseline)
        source.write_bytes(b"original_addition = 1\nnew_addition = 2\n")
        diff.write_bytes(b"--- /dev/null\n+++ b/example.py\n@@ -0,0 +1,2 @@\n+original_addition = 1\n+new_addition = 2\n")
        self._bundle(cumulative)
        previous_source = baseline.parent / "sources" / initial.materials()["file:example.py"]
        previous_bytes = previous_source.read_bytes()
        previous_source.write_bytes(previous_bytes + b"altered\n")
        self._assert_refused(self._run(cumulative, base, *flags), "源文件快照字节已变化", calls=0,
                             error_code="E_REVIEW_RECORD_STALE")
        previous_source.write_bytes(previous_bytes)
        base["findings"] = [self._finding(severity="P1", line=1)]
        self._assert_refused(self._run(cumulative, base, *flags), "/findings/line")
        base["findings"] = [self._finding(severity="P1", line=2)]
        self._assert_report(cumulative, self._run(cumulative, base, *flags), base, retain=True)
        large_tail = b"call()\n" + b"".join(f"line_{index}\n".encode() for index in range(3998)) + b"marker\n"
        repeated_tail = b"call()\n" * 50000 + b"marker\n"
        for before, after, old_line, new_line in ((b"a\rb\nold\nkeep\n", b"a\rb\nnew\nkeep\n", 3, 2),
                                                (b"same\n" * 4000, b"same\n" * 4001, 4000, 4001),
                                                (b"before\n" + large_tail, b"after\n" + large_tail + b"call()\n", 4001, 4002),
                                                (b"before\n" + repeated_tail, b"after\n" + repeated_tail + b"call()\n", 50002, 50003)):
            with self.subTest(old_line=old_line, new_line=new_line):
                fixture = self._fixture()
                answer = baseline_answer()
                for round_source in (before, after):
                    (fixture / "example.py").write_bytes(round_source)
                    lf_lines = round_source.split(b"\n")[:-1]
                    hunk = f"--- /dev/null\n+++ b/example.py\n@@ -0,0 +1,{len(lf_lines)} @@\n".encode()
                    (fixture / "task.diff").write_bytes(hunk + b"".join(b"+" + line + b"\n" for line in lf_lines))
                    self._bundle(fixture)
                    if round_source == before:
                        _, _, prior_candidate = self._assert_report(fixture, self._run(fixture, answer), answer, retain=True)
                        prior_flags = self._second_round(fixture, prior_candidate)
                answer["findings"] = [self._finding(severity="P1", line=old_line)]
                self._assert_refused(self._run(fixture, answer, *prior_flags), "/findings/line")
                answer["findings"] = [self._finding(severity="P1", line=new_line)]
                self._assert_report(fixture, self._run(fixture, answer, *prior_flags), answer, retain=True)
        self._bundle(root, facts={"arch_check": {"exit": 0}, "tests": {"exit": 7}})
        self._assert_refused(self._run(root, answer, *third_flags), "/code_facts/tests/exit", calls=0)

    def test_nonempty_undeclared_requires_finding(self):
        root = self._fixture(declared=())
        valid = baseline_answer()
        outside = self._finding()
        valid["findings"] = [outside]
        _, _, first = self._assert_report(root, self._run(root, valid), valid, retain=True)
        prior = self._second_round(root, first)
        valid["findings"][0]["recheck"] = "line 1 still includes the reviewed scope change"
        for fixture, flags in ((self._fixture(declared=()), ()), (root, prior)):
            for findings in ([], [{**outside, "path": "wrong.py"}], [{**outside, "lens": "biz"}],
                             [{**outside, "lens": "arch", "rule": "R1"}]):
                with self.subTest(delta=bool(flags), findings=findings):
                    invalid = {**valid, "findings": findings}
                    self._assert_refused(self._run(fixture, invalid, *flags), "undeclared 路径缺 break finding")
            if flags:
                self._assert_report(root, self._run(root, valid, *flags), valid)
        referenced = deepcopy(valid)
        referenced["findings"][0]["lens"] = "biz"
        referenced["lenses"]["break"]["finding_ids"] = [outside["id"]]
        fresh = self._fixture(declared=())
        self._assert_report(fresh, self._run(fresh, referenced), referenced)

    def test_arch_requires_confirmed_rules(self):
        root = self._fixture()
        path = root / "arch" / "discipline.json"
        confirmed = json.loads(path.read_text(encoding="utf-8"))
        answer = baseline_answer()
        answer["findings"] = [self._finding(lens="arch", rule="R1")]
        self._assert_report(root, self._run(root, answer), answer)
        before = sorted((root / "reviews").glob("RV-*.json"))
        path.unlink()
        self._assert_refused(self._run(root, answer), "BLOCK_CONFIRM_REQUIRED", calls=0, error_code="BLOCK_CONFIRM_REQUIRED")
        for contents in ("not JSON", json.dumps({**confirmed, "confirmed": False}), json.dumps({**confirmed, "rules": []})):
            path.write_text(contents, encoding="utf-8")
            self._assert_refused(self._run(root, answer), "BLOCK_CONFIRM_REQUIRED", calls=0, error_code="BLOCK_CONFIRM_REQUIRED")
        self.assertEqual(sorted((root / "reviews").glob("RV-*.json")), before)
        confirm_discipline(root)
        answer["findings"][0]["rule"] = "R999"
        self._assert_refused(self._run(root, answer), "/findings/rule")
