import hashlib
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from difflib import unified_diff
import unittest
from unittest.mock import patch

from codist import channel_adapter, code_bundle, review_channel, review_lenses, review_model, review_schema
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

    def _example_lenses(self):
        return review_lenses.ReviewLenses(
            rules=["M1", "R1"], code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": []},
            changed=("src/example.py",), declared=("src/example.py",), diff=self.diff, diff_hash="0" * 64,
            sources={}, old_sources={}, task=self.task, artifact=code_bundle.task_path(self.task),
            round_number=1, dispatch=self.dispatch, traces={"req_refs": ["REQ-101"], "ac_refs": ["AC-101", "AC-102"]},
        )

    def test_prompt_example_passes_evaluate_without_relaxing_rules(self):
        lenses = self._example_lenses()
        prompt_text = lenses.prompt("lens-answer.json")
        rendered_example = json.dumps(review_lenses.ANSWER_EXAMPLE, ensure_ascii=False, sort_keys=True)
        self.assertIn(rendered_example, prompt_text)
        for phrase in ("REQ-101", "AC-101", "AC-102", "必须替换为本任务", "逐字相同", "不得出现 defect 键",
                       "写 null 也算带了", "不许以“:数字”结尾", "绝不能带 test 字段", "空串或 null 也算带了", "不许写 resolved"):
            self.assertIn(phrase, prompt_text)
        result = lenses.evaluate(deepcopy(review_lenses.ANSWER_EXAMPLE))
        self.assertEqual(result["verdict"], {"biz": "accepted", "break": "accepted", "arch": "accepted"})
        self.assertEqual(result["trace_coverage"], "verified")
        self.assertEqual(review_channel._structural_problem(deepcopy(review_lenses.ANSWER_EXAMPLE),
                                                            ctx=lenses.context, evaluator=lenses.evaluate), "")

    def test_prompt_example_rejects_mismatched_observed_and_malformed_answers(self):
        lenses = self._example_lenses()
        mismatched = deepcopy(review_lenses.ANSWER_EXAMPLE)
        mismatched["lenses"]["biz"]["coverage"][0]["observed"] = "mismatch"
        with self.assertRaises(review_lenses.LensError) as caught:
            lenses.evaluate(mismatched)
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(caught.exception.path, "/lenses/biz/coverage")
        for label, mutate, expected_path in (
            ("not_applicable_with_test", lambda d: d["lenses"]["biz"]["coverage"][1].__setitem__("test", "N/A"), "/lenses/biz/coverage"),
            ("verified_location_only_evidence", lambda d: d["lenses"]["biz"]["coverage"][0].__setitem__("evidence", "见 tests/test_example.py:12"), "/lenses/biz/coverage"),
            ("invalid_ac_format", lambda d: d["lenses"]["biz"]["coverage"][0].__setitem__("ac", "AC-101 c1,c2"), "/lenses/biz/coverage"),
            ("baseline_resolved_finding", lambda d: d["findings"][0].__setitem__("status", "resolved"), "/findings"),
            ("invalid_assertion_chinese", lambda d: d["lenses"]["biz"]["coverage"][0].__setitem__("assertion", "已验证"), "/lenses/biz/coverage"),
        ):
            with self.subTest(case=label):
                bad = deepcopy(review_lenses.ANSWER_EXAMPLE)
                mutate(bad)
                with self.assertRaises(review_lenses.LensError) as err:
                    lenses.evaluate(bad)
                self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(err.exception.path, expected_path)

    def test_r23_f03_forbidden_coverage_keys_reject_null_and_empty_string(self):
        """R23 F-03: verified rows must omit defect key entirely and not-applicable rows must omit test key entirely (null and empty string are both rejected)."""
        lenses = self._example_lenses()
        # Positive control: example without forbidden keys passes.
        self.assertEqual(lenses.evaluate(deepcopy(review_lenses.ANSWER_EXAMPLE))["verdict"],
                         {"biz": "accepted", "break": "accepted", "arch": "accepted"})
        for label, row_idx, key, val in (
            ("verified_defect_null", 0, "defect", None),
            ("verified_defect_empty", 0, "defect", ""),
            ("verified_defect_str", 0, "defect", "tautology"),
            ("not_applicable_test_null", 1, "test", None),
            ("not_applicable_test_empty", 1, "test", ""),
            ("not_applicable_test_na", 1, "test", "N/A"),
        ):
            with self.subTest(case=label):
                bad = deepcopy(review_lenses.ANSWER_EXAMPLE)
                bad["lenses"]["biz"]["coverage"][row_idx][key] = val
                with self.assertRaises(review_lenses.LensError) as err:
                    lenses.evaluate(bad)
                self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(err.exception.path, "/lenses/biz/coverage")

    def _prompt_snapshot(self, prompt_text):
        snap, is_delta = review_channel._prompt_context(prompt_text)
        self.assertIsNotNone(snap, "prompt must contain parseable 输入快照（JSON）")
        return snap, is_delta

    def test_large_baseline_diff_prompt_links_file_without_mutating_context(self):
        sentinel = "UNIQUE_LARGE_BASELINE_DIFF_BODY_SENTINEL"
        large_diff = (
            "--- a/src/example.py\n+++ b/src/example.py\n@@ -1,2 +1,2 @@\n"
            f"-# {sentinel}\n+# {sentinel}\n"
            + ("+value = 1\n" * 6500)
        )
        raw_bytes = large_diff.encode("utf-8")
        self.assertGreater(len(raw_bytes), 65536)
        diff_sha = hashlib.sha256(raw_bytes).hexdigest()
        lenses = review_lenses.ReviewLenses(
            rules=["M1", "R1"],
            code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": [],
                        "diff_path": "dispatch/DRW-0064/T01/task.diff"},
            changed=("src/example.py",), declared=("src/example.py",),
            diff=large_diff, diff_hash=diff_sha,
            sources={}, old_sources={}, task="DRW-0064/T01",
            artifact="dispatch/DRW-0064/T01/code-bundle.json",
            round_number=1, dispatch=self.dispatch,
            traces={"req_refs": ["REQ-101"], "ac_refs": ["AC-101", "AC-102"]},
        )
        prompt_text = lenses.prompt("lens-answer.json")
        self.assertNotIn(sentinel, prompt_text)
        self.assertLess(len(prompt_text), len(large_diff))
        snap, is_delta = self._prompt_snapshot(prompt_text)
        self.assertFalse(is_delta)
        self.assertIsInstance(snap["diff"], dict)
        self.assertEqual(set(snap["diff"]), {"path", "sha256", "bytes_len", "instruction"})
        self.assertEqual(snap["diff"]["path"], "dispatch/DRW-0064/T01/task.diff")
        self.assertEqual(snap["diff"]["sha256"], diff_sha)
        self.assertEqual(snap["diff"]["bytes_len"], len(raw_bytes))
        instruction = snap["diff"]["instruction"]
        for phrase in ("dispatch/DRW-0064/T01/task.diff", "SHA-256", "不得仅凭链接名判断",
                       "dispatch/DRW-0064/T01/review-brief.md"):
            self.assertIn(phrase, instruction)
        self.assertEqual(lenses.context["diff"], large_diff)
        valid = deepcopy(review_lenses.ANSWER_EXAMPLE)
        verdict = lenses.evaluate(valid)
        self.assertEqual(verdict["verdict"], {"biz": "accepted", "break": "accepted", "arch": "accepted"})
        self.assertEqual(verdict["trace_coverage"], "verified")
        self.assertEqual(review_channel._structural_problem(valid, ctx=snap, is_delta=False), "")
        self.assertEqual(review_channel._structural_problem(valid, ctx=lenses.context, evaluator=lenses.evaluate), "")
        mismatched = deepcopy(review_lenses.ANSWER_EXAMPLE)
        mismatched["lenses"]["biz"]["coverage"][0]["observed"] = "mismatch"
        with self.assertRaises(review_lenses.LensError) as caught:
            lenses.evaluate(mismatched)
        self.assertEqual((caught.exception.code, caught.exception.path), ("E_FIELD_OUT_OF_RANGE", "/lenses/biz/coverage"))
        resolved_baseline = deepcopy(review_lenses.ANSWER_EXAMPLE)
        resolved_baseline["findings"][0]["status"] = "resolved"
        with self.assertRaises(review_lenses.LensError) as caught_resolved:
            lenses.evaluate(resolved_baseline)
        self.assertEqual((caught_resolved.exception.code, caught_resolved.exception.path),
                         ("E_FIELD_OUT_OF_RANGE", "/findings"))
        root = self._fixture()
        (root / "example.py").write_bytes((f"# {sentinel}\n" + ("value = 1\n" * 6500)).encode("utf-8"))
        (root / "task.diff").write_bytes(raw_bytes)
        self._bundle(root)
        answer = baseline_answer()
        result = self._run(root, answer)
        _, document, _ = self._assert_report(root, result, answer, retain=True)
        self.assertEqual(document["input"]["materials"]["diff"], diff_sha)
        req_prompt = result[3][0][1].prompt
        self.assertNotIn(sentinel, req_prompt)
        req_snap, req_delta = self._prompt_snapshot(req_prompt)
        self.assertFalse(req_delta)
        self.assertEqual(req_snap["diff"]["path"], "task.diff")
        self.assertEqual(req_snap["diff"]["sha256"], diff_sha)
        self.assertEqual(req_snap["diff"]["bytes_len"], len(raw_bytes))
        self.assertIn("dispatch/DRW-9901/T01/review-brief.md", req_snap["diff"]["instruction"])
        undeclared_root = self._fixture(declared=())
        (undeclared_root / "task.diff").write_bytes(raw_bytes)
        self._bundle(undeclared_root, declared=())
        self._assert_refused(self._run(undeclared_root, baseline_answer()), "undeclared 路径缺 break finding")

    def test_baseline_diff_threshold_65536_bytes_boundary_and_utf8_bytes(self):
        header = "--- a/src/example.py\n+++ b/src/example.py\n@@ -1,1 +1,1 @@\n+"
        at_limit = header + ("a" * (65536 - len(header.encode("utf-8"))))
        over_limit = at_limit + "b"
        utf8_over = header + ("中" * 22000)
        self.assertEqual(len(at_limit.encode("utf-8")), 65536)
        self.assertEqual(len(over_limit.encode("utf-8")), 65537)
        self.assertLess(len(utf8_over), 65536)
        self.assertGreater(len(utf8_over.encode("utf-8")), 65536)

        def make(diff_text, *, with_path=True):
            facts = {"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": []}
            if with_path:
                facts["diff_path"] = "dispatch/DRW-9901/T01/task.diff"
            raw = diff_text.encode("utf-8")
            return review_lenses.ReviewLenses(
                rules=["M1", "R1"], code_facts=facts,
                changed=("src/example.py",), declared=("src/example.py",),
                diff=diff_text, diff_hash=hashlib.sha256(raw).hexdigest(),
                sources={}, old_sources={}, task=self.task,
                artifact=code_bundle.task_path(self.task),
                round_number=1, dispatch=self.dispatch,
                traces={"req_refs": ["REQ-101"], "ac_refs": ["AC-101", "AC-102"]},
            )

        lenses_at = make(at_limit)
        snap_at, _ = self._prompt_snapshot(lenses_at.prompt("lens-answer.json"))
        self.assertIsInstance(snap_at["diff"], str)
        self.assertEqual(snap_at["diff"], at_limit)
        self.assertEqual(snap_at, json.loads(json.dumps(lenses_at.context, ensure_ascii=False, sort_keys=True)))

        for label, body in (("ascii_65537", over_limit), ("utf8_multibyte_over_65536", utf8_over)):
            with self.subTest(case=label):
                lenses_over = make(body)
                raw = body.encode("utf-8")
                prompt_over = lenses_over.prompt("lens-answer.json")
                snap_over, _ = self._prompt_snapshot(prompt_over)
                self.assertIsInstance(snap_over["diff"], dict)
                self.assertEqual(set(snap_over["diff"]), {"path", "sha256", "bytes_len", "instruction"})
                self.assertEqual(snap_over["diff"]["path"], "dispatch/DRW-9901/T01/task.diff")
                self.assertEqual(snap_over["diff"]["sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(snap_over["diff"]["bytes_len"], len(raw))
                self.assertEqual(lenses_over.context["diff"], body)
                self.assertEqual(lenses_over.evaluate(deepcopy(review_lenses.ANSWER_EXAMPLE))["trace_coverage"], "verified")

        lenses_no_path = make(over_limit, with_path=False)
        snap_no_path, _ = self._prompt_snapshot(lenses_no_path.prompt("lens-answer.json"))
        self.assertIsInstance(snap_no_path["diff"], str)
        self.assertEqual(snap_no_path["diff"], over_limit)

    def test_small_baseline_and_large_delta_prompts_keep_inline_diff_unchanged(self):
        small = review_lenses.ReviewLenses(
            rules=["M1", "R1"],
            code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": [], "diff_path": "task.diff"},
            changed=("example.py",), declared=("example.py",),
            diff=self.diff, diff_hash=hashlib.sha256(self.diff.encode("utf-8")).hexdigest(),
            sources={}, old_sources={}, task=self.task,
            artifact=code_bundle.task_path(self.task),
            round_number=1, dispatch=self.dispatch,
            traces={"req_refs": ["REQ-101"], "ac_refs": ["AC-101", "AC-102"]},
        )
        small_prompt = small.prompt("lens-answer.json")
        small_snap, small_delta = self._prompt_snapshot(small_prompt)
        self.assertFalse(small_delta)
        self.assertIsInstance(small_snap["diff"], str)
        self.assertEqual(small_snap["diff"], self.diff)
        self.assertEqual(small_snap, json.loads(json.dumps(small.context, ensure_ascii=False, sort_keys=True)))
        self.assertNotIn("不得仅凭链接名判断", small_prompt)

        root = self._fixture()
        base_lines = [f"line_{idx} = {idx}\n" for idx in range(1, 5001)]
        base_source = "".join(base_lines)
        base_diff = (
            f"--- /dev/null\n+++ b/example.py\n@@ -0,0 +1,{len(base_lines)} @@\n"
            + "".join(f"+{line}" for line in base_lines)
        )
        self.assertGreater(len(base_diff.encode("utf-8")), 65536)
        (root / "example.py").write_bytes(base_source.encode("utf-8"))
        (root / "task.diff").write_bytes(base_diff.encode("utf-8"))
        self._bundle(root)
        r1_answer = baseline_answer()
        r1_result = self._run(root, r1_answer)
        _, r1_doc, first = self._assert_report(root, r1_result, r1_answer, retain=True)
        self.assertEqual(r1_doc["mode"], "baseline")
        r1_snap, r1_is_delta = self._prompt_snapshot(r1_result[3][0][1].prompt)
        self.assertFalse(r1_is_delta)
        self.assertIsInstance(r1_snap["diff"], dict)
        self.assertNotIn("line_2500 = 2500", r1_result[3][0][1].prompt)

        prior = self._second_round(root, first)
        delta_sentinel = "UNIQUE_LARGE_DELTA_SENTINEL"
        r2_lines = [*base_lines, f"# {delta_sentinel}\n"]
        r2_source = "".join(r2_lines)
        r2_diff = (
            f"--- /dev/null\n+++ b/example.py\n@@ -0,0 +1,{len(r2_lines)} @@\n"
            + "".join(f"+{line}" for line in r2_lines)
        )
        self.assertGreater(len(r2_diff.encode("utf-8")), 65536)
        (root / "example.py").write_bytes(r2_source.encode("utf-8"))
        (root / "task.diff").write_bytes(r2_diff.encode("utf-8"))
        self._bundle(root)

        bad_delta = baseline_answer()
        bad_delta["lenses"]["biz"]["coverage"] = []
        bad_delta["findings"] = [self._finding(identity="NEW_OLD_LINE", severity="P1", line=1)]
        self._assert_refused(self._run(root, bad_delta, *prior), "/findings/line")

        good_delta = baseline_answer()
        good_delta["lenses"]["biz"]["coverage"] = []
        good_delta["findings"] = [self._finding(identity="NEW_ADDED_LINE", severity="P1", line=len(r2_lines))]
        r2_result = self._run(root, good_delta, *prior)
        _, r2_doc, _ = self._assert_report(root, r2_result, good_delta, retain=True)
        self.assertEqual(r2_doc["mode"], "delta")
        r2_prompt = r2_result[3][0][1].prompt
        self.assertIn(delta_sentinel, r2_prompt)
        self.assertNotIn("不得仅凭链接名判断", r2_prompt)
        r2_snap, r2_is_delta = self._prompt_snapshot(r2_prompt)
        self.assertTrue(r2_is_delta)
        self.assertIsInstance(r2_snap["diff"], str)
        self.assertEqual(r2_snap["diff"], r2_diff)

class CrossDispatchPriorTest(unittest.TestCase):
    """R30 F-03：前报必须绑定同一任务、同一派发、紧邻上一轮；保留 prior_path 既定形状。"""

    ARTIFACT = "dispatch/DRW-9901/T01/code-bundle.json"

    def test_prior_path_accepts_review_record_for_earlier_round(self):
        base = "dispatch/DRW-9901/T01/review-runs/D-new"
        self.assertEqual(review_lenses.prior_path("reviews/D-old.json", base, 2), "reviews/D-old.json")
        self.assertEqual(review_lenses.prior_path(f"{base}/1/candidate.json", base, 2), f"{base}/1/candidate.json")
        for bad in ("reviews/D-old.json", "dispatch/DRW-9901/T01/other.json", "../reviews/D-old.json"):
            with self.subTest(path=bad):
                with self.assertRaises(review_lenses.LensError):
                    review_lenses.prior_path(bad, base, 1 if bad.startswith("reviews/") else 2)

    def test_r30_f03_prior_findings_requires_same_task_same_dispatch_and_adjacent_round(self):
        prior = {
            "schema": "codist/review@2", "type": "code",
            "input": {"artifact": {"id": "T01", "path": self.ARTIFACT}},
            "rubric": {"lenses": {"round": 1, "dispatch_id": "D-cur"}},
            "findings": [
                {"id": "F-01", "lens": "break", "severity": "P2", "status": "open",
                 "code": "BREAK_API_CHANGED", "path": "src/example.py", "line": 1,
                 "message": "旧未结项", "evidence": "src/example.py:1 旧证据"},
                {"id": "F-02", "lens": "break", "severity": "P3", "status": "resolved",
                 "code": "BREAK_API_CHANGED", "path": "src/example.py", "line": 2,
                 "message": "已核销", "evidence": "src/example.py:2 已解决"},
            ],
        }
        kept = review_lenses._prior_findings(prior, "T01", self.ARTIFACT, 2, "D-cur")
        self.assertEqual([item["id"] for item in kept], ["F-01"])
        kept_r3 = review_lenses._prior_findings(
            {**prior, "rubric": {"lenses": {"round": 2, "dispatch_id": "D-cur"}}}, "T01", self.ARTIFACT, 3, "D-cur",
        )
        self.assertEqual([item["id"] for item in kept_r3], ["F-01"])
        for label, doc, rnd, disp, expected_msg in (
            ("different_dispatch", {**prior, "rubric": {"lenses": {"round": 1, "dispatch_id": "D-old"}}}, 2, "D-cur", "同一派发"),
            ("empty_dispatch", prior, 2, "", "同一派发"),
            ("skipped_round_1_to_3", prior, 3, "D-cur", "上一轮"),
            ("same_round_2_to_2", {**prior, "rubric": {"lenses": {"round": 2, "dispatch_id": "D-cur"}}}, 2, "D-cur", "上一轮"),
            ("round_one_current", prior, 1, "D-cur", "上一轮"),
            ("bool_round", {**prior, "rubric": {"lenses": {"round": True, "dispatch_id": "D-cur"}}}, 2, "D-cur", "上一轮"),
            ("wrong_task", {**prior, "input": {"artifact": {"id": "T02", "path": self.ARTIFACT}}}, 2, "D-cur", "同一任务"),
            ("wrong_artifact", {**prior, "input": {"artifact": {"id": "T01", "path": "dispatch/DRW-9901/T02/code-bundle.json"}}}, 2, "D-cur", "同一任务"),
        ):
            with self.subTest(case=label):
                with self.assertRaises(review_lenses.LensError) as caught:
                    review_lenses._prior_findings(doc, "T01", self.ARTIFACT, rnd, disp)
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(caught.exception.path, "/prior-review")
                self.assertIn(expected_msg, caught.exception.detail)


class DeltaRound(unittest.TestCase):
    """DRW-0036 T01：delta 复审七字段逐字保留契约与点名失配字段拒收。"""

    TASK = "DRW-9901/T01"
    ARTIFACT = "dispatch/DRW-9901/T01/code-bundle.json"
    DISPATCH = "D-delta-contract"

    def _delta_case(self):
        pending = {
            "id": "F-01",
            "lens": "arch",
            "severity": "P1",
            "status": "open",
            "code": "ARCH_LAYER_VIOLATION",
            "path": "src/example.py",
            "line": 1,
            "end_line": 2,
            "message": "domain 层直接依赖 service 模块",
            "rule": "R1",
            "basis": "observed",
            "observation": "src/example.py 第 1-2 行导入了编排层符号",
            "reproduction": "检查 src/example.py 第 1-2 行导入语句即可复现",
            "evidence": "src/example.py:1-2 违规导入高层依赖",
        }
        prior = {
            "schema": "codist/review@2",
            "type": "code",
            "input": {"artifact": {"id": self.TASK, "path": self.ARTIFACT}},
            "rubric": {"lenses": {"round": 1, "dispatch_id": self.DISPATCH}},
            "findings": [pending],
        }
        prior_raw = json.dumps(prior, ensure_ascii=False).encode("utf-8")
        diff = "--- a/src/example.py\n+++ b/src/example.py\n@@ -1,2 +1,2 @@\n-old = 1\n+new = 1\n keep = 2\n"
        lenses = review_lenses.ReviewLenses(
            rules=["M1", "R1", "R2"],
            code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": []},
            changed=("src/example.py",),
            declared=("src/example.py",),
            diff=diff,
            diff_hash="1" * 64,
            sources={"src/example.py": b"new = 1\nkeep = 2\n"},
            old_sources={"src/example.py": b"old = 1\nkeep = 2\n"},
            task=self.TASK,
            artifact=self.ARTIFACT,
            round_number=2,
            dispatch=self.DISPATCH,
            prior_raw=prior_raw,
            prior_sha=hashlib.sha256(prior_raw).hexdigest(),
        )
        answer = baseline_answer()
        answer["lenses"]["biz"]["coverage"] = []
        return lenses, pending, answer

    def test_delta_refusal_names_the_drifted_field(self):
        lenses, pending, answer = self._delta_case()
        mutated = {**pending, "message": "已顺手改写的说明", "status": "resolved", "recheck": "已核对修复完成"}
        with self.assertRaises(review_lenses.LensError) as caught:
            lenses.evaluate({**answer, "findings": [mutated]})
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertEqual(caught.exception.path, "/findings")
        self.assertIn("旧未结 finding 被替换而不是核对：F-01", caught.exception.detail)
        self.assertIn("message", caught.exception.detail)
        self.assertIn("失配字段：message）", caught.exception.detail)
        for label, updates, expected_fields in (
            ("lens", {"lens": "break"}, "lens"),
            ("path", {"path": "src/other.py"}, "path"),
            ("line", {"line": 2}, "line"),
            ("end_line", {"end_line": 3}, "end_line"),
            ("code", {"code": "ARCH_OTHER"}, "code"),
            ("rule", {"rule": "R2"}, "rule"),
            ("code_and_message", {"code": "ARCH_OTHER", "message": "改写"}, "code, message"),
        ):
            with self.subTest(drifted=label):
                item = {**pending, **updates, "status": "resolved", "recheck": "已核对"}
                with self.assertRaises(review_lenses.LensError) as err:
                    lenses.evaluate({**answer, "findings": [item]})
                self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")
                self.assertEqual(err.exception.path, "/findings")
                self.assertIn(f"失配字段：{expected_fields}）", err.exception.detail)
        prompt_text = lenses.prompt("lens-answer.json")
        for token in ("lens", "path", "line", "end_line", "code", "message", "rule", "逐字保留", "recheck", "status"):
            self.assertIn(token, prompt_text)

    def test_delta_accepts_verbatim_seven_fields_with_recheck_and_resolved(self):
        lenses, pending, answer = self._delta_case()
        resolved = {**pending, "status": "resolved", "recheck": "核对增量 diff 第 1 行已移除违规导入，问题已消除"}
        result = lenses.evaluate({**answer, "findings": [resolved]})
        self.assertEqual(result["verdict"], {"biz": "accepted", "break": "accepted", "arch": "accepted"})
        self.assertEqual(result["trace_coverage"], "out-of-scope")
        self.assertEqual(result["round"], 2)

    def _delta_break_case(self, *, include_null_rule: bool):
        pending = {
            "id": "F-01",
            "lens": "break",
            "severity": "P2",
            "status": "open",
            "code": "BREAK_API_CHANGED",
            "path": "src/example.py",
            "line": 1,
            "message": "调用边界未覆盖空输入",
            "evidence": "src/example.py:1 缺少空输入检查",
        }
        if include_null_rule:
            pending["rule"] = None
        prior = {
            "schema": "codist/review@2",
            "type": "code",
            "input": {"artifact": {"id": self.TASK, "path": self.ARTIFACT}},
            "rubric": {"lenses": {"round": 1, "dispatch_id": self.DISPATCH}},
            "findings": [pending],
        }
        prior_raw = json.dumps(prior, ensure_ascii=False).encode("utf-8")
        diff = "--- a/src/example.py\n+++ b/src/example.py\n@@ -1,2 +1,2 @@\n-old = 1\n+new = 1\n keep = 2\n"
        lenses = review_lenses.ReviewLenses(
            rules=["M1", "R1", "R2"],
            code_facts={"arch_check": {"exit": 0}, "tests": {"exit": 0}, "undeclared": []},
            changed=("src/example.py",),
            declared=("src/example.py",),
            diff=diff,
            diff_hash="1" * 64,
            sources={"src/example.py": b"new = 1\nkeep = 2\n"},
            old_sources={"src/example.py": b"old = 1\nkeep = 2\n"},
            task=self.TASK,
            artifact=self.ARTIFACT,
            round_number=2,
            dispatch=self.DISPATCH,
            prior_raw=prior_raw,
            prior_sha=hashlib.sha256(prior_raw).hexdigest(),
        )
        answer = baseline_answer()
        answer["lenses"]["biz"]["coverage"] = []
        return lenses, pending, answer

    def test_delta_missing_key_vs_explicit_null(self):
        """D-5c37a92c F-01：delta 复核同时比较键存在性与值，缺 rule 与显式 rule:null 双向增删均拒，保持原样则通过。"""
        # 1) 旧 finding 缺 rule：新增 rule:null 必拒；同样缺 rule 且带 recheck 通过。
        lenses_absent, pending_absent, answer_absent = self._delta_break_case(include_null_rule=False)
        added_null = {**pending_absent, "rule": None, "status": "resolved", "recheck": "核对第 1 行已补检查"}
        with self.assertRaises(review_lenses.LensError) as err_add:
            lenses_absent.evaluate({**answer_absent, "findings": [added_null]})
        self.assertEqual((err_add.exception.code, err_add.exception.path), ("E_FIELD_OUT_OF_RANGE", "/findings"))
        self.assertIn("失配字段：rule）", err_add.exception.detail)
        ok_absent = {**pending_absent, "status": "resolved", "recheck": "核对第 1 行已补检查"}
        self.assertEqual(lenses_absent.evaluate({**answer_absent, "findings": [ok_absent]})["round"], 2)

        # 2) 旧 finding 显式带 rule:null：删除 rule 键必拒；保留 rule:null 且带 recheck 通过。
        lenses_null, pending_null, answer_null = self._delta_break_case(include_null_rule=True)
        removed_null = {k: v for k, v in pending_null.items() if k != "rule"} | {"status": "resolved", "recheck": "核对第 1 行已补检查"}
        with self.assertRaises(review_lenses.LensError) as err_del:
            lenses_null.evaluate({**answer_null, "findings": [removed_null]})
        self.assertEqual((err_del.exception.code, err_del.exception.path), ("E_FIELD_OUT_OF_RANGE", "/findings"))
        self.assertIn("失配字段：rule）", err_del.exception.detail)
        ok_null = {**pending_null, "status": "resolved", "recheck": "核对第 1 行已补检查"}
        self.assertEqual(lenses_null.evaluate({**answer_null, "findings": [ok_null]})["round"], 2)

    def test_delta_prompt_lists_seven_protected_fields_outside_snapshot(self):
        """D-5c37a92c F-02：在输入快照与样例之外单独断言 delta 指令本身列全七个受保护字段。"""
        for label, lenses in (
            ("arch_with_end_line_and_rule", self._delta_case()[0]),
            ("break_without_end_line_or_rule", self._delta_break_case(include_null_rule=False)[0]),
        ):
            with self.subTest(case=label):
                prompt_text = lenses.prompt("lens-answer.json")
                instructions_only = prompt_text.split("合格作答样例", 1)[0]
                self.assertNotIn("输入快照（JSON）：", instructions_only)
                delta_lines = [line for line in instructions_only.splitlines() if "delta 下旧未结项" in line]
                self.assertEqual(len(delta_lines), 1)
                delta_clause = delta_lines[0].split("delta 下旧未结项", 1)[1]
                match = re.search(r"其\s*([A-Za-z_]+(?:、[A-Za-z_]+)*)\s*七个字段", delta_clause)
                self.assertIsNotNone(match, f"delta 指令缺少七字段显式枚举：{delta_clause}")
                listed_fields = match.group(1).split("、")
                self.assertEqual(listed_fields, ["lens", "path", "line", "end_line", "code", "message", "rule"])
                for token in ("逐字保留", "不得改写或增删", "recheck", "status"):
                    self.assertIn(token, delta_clause)
