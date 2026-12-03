"""DRW-0058 / T03 离线自证：跨派发 delta 前报选择与连续性校验（REQ-202 / AC-228 c1..c3）。

全部使用隔离临时根、真实账本事件形状与假通道/假时钟夹具，离线可跑、不读仓库真实账本或图纸。
覆盖 P1-1..P1-4 与 P2-1..P2-4 全部正反例。
"""

from __future__ import annotations

import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from codist import (
    channel_adapter,
    closure_policy,
    code_bundle,
    cross_dispatch_prior,
    dispatch,
    review,
    review_schema,
    submit,
)
from codist.canonical import sha256_hex
from tests.review_fakes import FakeAdapter, baseline_answer
from tests.test_code_bundle import _BundleFixture
from tests.test_worker_contract import _call


class CrossDispatch(_BundleFixture, unittest.TestCase):
    """AC-228/c1..c3 与跨派发前报边界回归。"""

    def _write_task_drawing(
        self,
        *,
        req_refs: list[str],
        scope_req_refs: list[str] | None = None,
        task: str | None = None,
    ) -> Path:
        target = task or self.task
        drawing_id, task_id = target.split("/", 1)
        ac_for = lambda req: "AC-228" if req == "REQ-202" else ("AC-221" if req == "REQ-195" else "AC-18")
        task_acs = [ac_for(req) for req in req_refs]
        scope_reqs = list(req_refs if scope_req_refs is None else scope_req_refs)
        scope_acs = [ac_for(req) for req in scope_reqs]
        block = {
            "schema": "codist/drawing@7",
            "drawing_id": drawing_id,
            "revision": 1,
            "title": f"{drawing_id} test drawing",
            "milestone": "M10B",
            "entry": task_id,
            "scope": {"req_refs": scope_reqs, "ac_refs": scope_acs},
            "tasks": [
                {
                    "task_id": task_id,
                    "title": f"{task_id} fixture",
                    "traces": {"req_refs": list(req_refs), "ac_refs": task_acs},
                },
            ],
        }
        path = self.root / "drawings" / f"{drawing_id}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        md = f"# {drawing_id}\n\n```codist-drawing\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n"
        path.write_text(md, encoding="utf-8")
        self._drawing_coverage = list(zip(req_refs, task_acs))
        return path

    def _run_review(self, answer: dict, *flags: str) -> tuple[int, str, str]:
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)), patch.object(
            channel_adapter, "_default", FakeAdapter(answer),
        ):
            return _call(["run", "--type", "code", "--task", self.task, "--root", str(self.root), "--json", *flags])

    def _publish_code_report(
        self, dispatch_id: str, round_number: int, report_rel: str, *, prior_review: str | None = None,
    ) -> tuple[str, dict]:
        answer = baseline_answer()
        if prior_review is not None:
            answer["lenses"]["biz"]["coverage"] = []
        elif getattr(self, "_drawing_coverage", None):
            answer["lenses"]["biz"]["coverage"] = [
                {
                    "req": req,
                    "ac": ac,
                    "evidence": "example.py:1: exported value updated",
                    "assertion": "not-applicable",
                    "reason": "no changed test or callable",
                }
                for req, ac in self._drawing_coverage
            ]
        flags = ["--dispatch-id", dispatch_id, "--self-review-round", str(round_number), "--report", report_rel]
        if prior_review is not None:
            flags.extend(["--prior-review", prior_review])
        code, output, error = self._run_review(answer, *flags)
        self.assertEqual(code, 0, (output, error))
        relative = f"reviews/{json.loads(output)['report']}"
        self.assertEqual(relative, report_rel)
        return relative, json.loads((self.root / relative).read_bytes())

    def _update_source_and_bundle(self, new_value: int, *, task: str | None = None) -> Path:
        target_task = task or self.task
        drawing_id, task_id = target_task.split("/", 1)
        source_path = self.root / self.source
        source_path.write_bytes(f"value = {new_value}\n".encode("utf-8"))
        evidence_rel = f"dispatch/{target_task}/task.diff"
        evidence_path = self.root / evidence_rel
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_bytes(
            f"--- a/{self.source}\n+++ b/{self.source}\n@@ -1 +1 @@\n"
            f"-value = {new_value - 1}\n+value = {new_value}\n".encode("utf-8")
        )
        bundle = code_bundle.build_bundle(
            self.root, drawing_id, task_id, [self.source, self.support], self.changed,
            {"compile": True, "lint": True, "diff_path": evidence_rel, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
            self.at,
        )
        manifest = self.root / code_bundle.task_path(target_task)
        manifest.write_bytes(bundle.to_bytes())
        return manifest

    def _independent(self, document: dict) -> dict:
        approved = deepcopy(document)
        approved.update(at=self.at, conclusion="pass")
        approved["reviewer"].update(by="independent-fixture", independence_declared=True)
        approved["coverage"]["tasks"] = [self.task]
        self.assertEqual(review_schema.check_release_basis(approved), [])
        return approved

    def _record_dispatch(self, dispatch_id: str, *, outcome: str = "returned", exit_code: int | None = 0) -> dict:
        return self._submission(stage="build", dispatch_id=dispatch_id, outcome=outcome, exit_code=exit_code)

    def _begin_review(self, draft: dict) -> dict:
        completed = draft | submit.accept_code(self.root, draft, actor=self.worker)
        return completed | submit.begin_code_review(self.root, completed, actor=self.supervisor)

    def _supervisor_wake_submission(self, draft: dict, approved_report: dict) -> dict:
        """Exact submission shape constructed by ``supervisor_wake.py:282,317`` (no prior fields)."""
        reviewed = self._with_report(draft, approved_report)
        return {
            "dispatch_id": reviewed["dispatch_id"],
            "worker_type": reviewed["worker_type"],
            "artifact_kind": reviewed["artifact_kind"],
            "stage": reviewed["stage"],
            "receipt": reviewed["receipt"],
            "artifact": {
                "path": reviewed["artifact"]["path"],
                "sha256": reviewed["receipt"]["artifact"]["hash"],
            },
            "status": "reviewing",
            "report_path": reviewed["report_path"],
        }

    def _supervisor_adjudicate_submission(self, draft: dict, approved_report: dict) -> dict:
        """Exact submission shape constructed by ``supervisor.py:227`` (no prior fields)."""
        reviewed = self._with_report(draft, approved_report)
        art = approved_report["input"]["artifact"]
        return {
            "worker_type": "code",
            "artifact_kind": "code",
            "stage": "build",
            "dispatch_id": approved_report["rubric"]["lenses"]["dispatch_id"],
            "status": "reviewing",
            "artifact": {"path": art["path"], "sha256": art["sha256"]},
            "report_path": reviewed["report_path"],
            "receipt": reviewed["receipt"],
        }

    def _snapshot_reports(self, *paths: str) -> dict[str, tuple[bytes, str]]:
        snap: dict[str, tuple[bytes, str]] = {}
        for rel in paths:
            raw = (self.root / rel).read_bytes()
            snap[rel] = (raw, sha256_hex(raw))
        return snap

    def _assert_reports_unchanged(self, before: dict[str, tuple[bytes, str]]) -> None:
        for rel, (expected_bytes, expected_sha) in before.items():
            actual = (self.root / rel).read_bytes()
            self.assertEqual(actual, expected_bytes, f"persisted report bytes mutated: {rel}")
            self.assertEqual(sha256_hex(actual), expected_sha, f"persisted report sha256 mutated: {rel}")

    def _expected_summary(self, report_rel: str, document: dict) -> dict:
        raw = (self.root / report_rel).read_bytes()
        answer_raw = (self.root / document["input"]["lens_answer"]["path"]).read_bytes()
        lenses = document["rubric"]["lenses"]
        return {
            "path": report_rel,
            "report_sha256": sha256_hex(raw),
            "answer_sha256": sha256_hex(answer_raw),
            "dispatch_id": lenses["dispatch_id"],
            "round": lenses["round"],
        }

    # ------------------------------------------------------------------ AC-228/c1 (C-06 / X-06 + P1-1)

    def test_accept_latest_persisted_same_task_report(self) -> None:
        """C-06 + P1-1: 拒绝提交方事后补填前报；派发准备期持久化绑定后真实受理通过且报告零改写。"""
        self._write_task_drawing(req_refs=["REQ-202"])

        # Dispatch 1: 两轮已落盘正式报告 (r1 -> r2)
        self._record_dispatch("D-cross-01")
        r1_path, _ = self._publish_code_report("D-cross-01", 1, "reviews/RV-d1-r1.json")
        r2_path, r2_doc = self._publish_code_report("D-cross-01", 2, "reviews/RV-d1-r2.json", prior_review=r1_path)
        expected_d1_latest = self._expected_summary(r2_path, r2_doc)

        # P1-1 反例（原 C-06 漏洞）：D2 未在派发准备期持久化前报绑定，仅产出 baseline 报告后由提交方事后补填摘要/路径 -> 拒绝
        self._update_source_and_bundle(2)
        before_d1 = self._snapshot_reports(r1_path, r2_path)
        queried_only = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-cross-02-posthoc")
        self.assertEqual(queried_only, expected_d1_latest)
        self.assertFalse((self.root / "dispatch-runs" / "D-cross-02-posthoc.json").exists())

        draft_posthoc = self._record_dispatch("D-cross-02-posthoc")
        d2_unprep_path, d2_unprep_doc = self._publish_code_report("D-cross-02-posthoc", 1, "reviews/RV-d2-unprep-r1.json")
        draft_posthoc = self._begin_review(draft_posthoc)
        approved_posthoc = self._independent(d2_unprep_doc)

        for post_hoc_fields in ({"cross_dispatch_prior": queried_only}, {"prior_review": r2_path}):
            with self.subTest(post_hoc=sorted(post_hoc_fields)):
                reviewed_posthoc = self._with_report(draft_posthoc, approved_posthoc) | post_hoc_fields
                with self.assertRaises(submit.SubmitError) as caught_ver:
                    submit.verify_cross_dispatch_prior(
                        self.root, self.task, dispatch_id="D-cross-02-posthoc",
                        submission=reviewed_posthoc, report=approved_posthoc,
                    )
                self.assertEqual(caught_ver.exception.code, "E_REVIEW_RECORD_STALE")
                with self.assertRaises(submit.SubmitError) as caught_acc:
                    submit.accept_code(self.root, reviewed_posthoc, actor=self.supervisor)
                self.assertEqual(caught_acc.exception.code, "E_REVIEW_RECORD_STALE")

        # 事后调用 persist=True 补写已进账派发的前报绑定同样被拒
        with self.assertRaises(dispatch.DispatchError) as caught_late_bind:
            dispatch.select_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-cross-02-posthoc", persist=True,
            )
        self.assertEqual(caught_late_bind.exception.code, "E_REVIEW_RECORD_STALE")
        self._assert_reports_unchanged(before_d1)

        # P1-1 正例：D3 在派发准备期经真实 dispatch.select_cross_dispatch_prior(..., persist=True) 持久化绑定
        self._update_source_and_bundle(3)
        expected_d2_latest = self._expected_summary(d2_unprep_path, d2_unprep_doc)
        before_d3 = self._snapshot_reports(r1_path, r2_path, d2_unprep_path)

        selected_for_d3 = dispatch.select_cross_dispatch_prior(
            self.root, self.task, dispatch_id="D-cross-03", persist=True,
        )
        self.assertEqual(selected_for_d3, expected_d2_latest)
        binding_file = self.root / "dispatch-runs" / "D-cross-03.json"
        self.assertTrue(binding_file.is_file())
        binding_doc = json.loads(binding_file.read_text(encoding="utf-8"))
        self.assertEqual(binding_doc["schema"], cross_dispatch_prior.BINDING_SCHEMA)
        self.assertEqual(binding_doc["prior"], expected_d2_latest)
        # 显式传入与工具判定一致的最近报告也应幂等放行
        self.assertEqual(
            dispatch.select_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-cross-03",
                prior_review=d2_unprep_path, round_number=1, persist=True,
            ),
            expected_d2_latest,
        )
        self._assert_reports_unchanged(before_d3)

        draft_d3 = self._record_dispatch("D-cross-03")
        d3_r1_path, d3_r1_doc = self._publish_code_report("D-cross-03", 1, "reviews/RV-d3-r1.json")
        draft_d3 = self._begin_review(draft_d3)
        approved_d3 = self._independent(d3_r1_doc)
        # 提交体无需自报前报，受理直接从派发准备期持久化运行证据读取并复算核验
        reviewed_d3 = self._supervisor_wake_submission(draft_d3, approved_d3)

        before_accept = self._snapshot_reports(r1_path, r2_path, d2_unprep_path, d3_r1_path)
        verified = submit.verify_cross_dispatch_prior(
            self.root, self.task, dispatch_id="D-cross-03", submission=reviewed_d3, report=approved_d3,
        )
        self.assertEqual(verified, expected_d2_latest)

        accepted = submit.accept_code(self.root, reviewed_d3, actor=self.supervisor)
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(accepted["report_sha256"], sha256_hex((self.root / reviewed_d3["report_path"]).read_bytes()))
        self.assertEqual(accepted["prior"], expected_d2_latest)
        self.assertEqual(set(approved_d3["rubric"]["lenses"]["verdict"]), {"biz", "break", "arch"})
        self.assertEqual(approved_d3["exits"], [])
        self._assert_reports_unchanged(before_accept)

        # Dispatch 4: 跨多次派发后工具按 (dispatch_seq, round) 确定性选出 D-cross-03 r1
        selected_for_d4 = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-cross-04")
        self.assertEqual(selected_for_d4, self._expected_summary(d3_r1_path, d3_r1_doc))
        self._assert_reports_unchanged(before_accept)

    def test_accept_persisted_dispatch_binding_roundtrip(self) -> None:
        """P1-1 独立正例：D1 r1->r2 后 D2 经真实 select_cross_dispatch_prior(persist=True) 绑定并经 accept_code 受理。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        self._record_dispatch("D-bound-01")
        r1_path, _ = self._publish_code_report("D-bound-01", 1, "reviews/RV-bound-d1-r1.json")
        r2_path, r2_doc = self._publish_code_report("D-bound-01", 2, "reviews/RV-bound-d1-r2.json", prior_review=r1_path)
        expected_prior = self._expected_summary(r2_path, r2_doc)

        self._update_source_and_bundle(2)
        bound = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-bound-02", persist=True)
        self.assertEqual(bound, expected_prior)

        draft_d2 = self._record_dispatch("D-bound-02")
        d2_path, d2_doc = self._publish_code_report("D-bound-02", 1, "reviews/RV-bound-d2-r1.json")
        draft_d2 = self._begin_review(draft_d2)
        approved_d2 = self._independent(d2_doc)
        before = self._snapshot_reports(r1_path, r2_path, d2_path)

        # 1) 不带提交自报字段，凭持久化运行证据通过
        wake_sub = self._supervisor_wake_submission(draft_d2, approved_d2)
        accepted = submit.accept_code(self.root, wake_sub, actor=self.supervisor)
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(accepted["prior"], expected_prior)

        # 2) 提交附带一致的断言摘要也通过
        accepted_with_assertion = submit.accept_code(
            self.root, wake_sub | {"cross_dispatch_prior": expected_prior}, actor=self.supervisor,
        )
        self.assertEqual(accepted_with_assertion["status"], "accepted")

        # 3) 提交附带指向更早 r1 的断言仍以 E_FIELD_OUT_OF_RANGE 拒绝
        with self.assertRaises(submit.SubmitError) as caught_bad_assertion:
            submit.accept_code(self.root, wake_sub | {"prior_review": r1_path}, actor=self.supervisor)
        self.assertEqual(caught_bad_assertion.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_reports_unchanged(before)

    # ------------------------------------------------------------------ AC-228/c2 (C-07 / X-07 + P2-3)

    def test_reject_explicit_older_report(self) -> None:
        """C-07 + P2-3: 显式指定更早报告以结构化 E_FIELD_OUT_OF_RANGE 拒绝并指出最近报告。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        self._record_dispatch("D-old-01")
        r1_path, _ = self._publish_code_report("D-old-01", 1, "reviews/RV-old-d1-r1.json")
        r2_path, _ = self._publish_code_report("D-old-01", 2, "reviews/RV-old-d1-r2.json", prior_review=r1_path)

        before_d1 = self._snapshot_reports(r1_path, r2_path)
        with self.assertRaises(dispatch.DispatchError) as caught_d2:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-old-02", prior_review=r1_path)
        self.assertEqual(caught_d2.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(r2_path, caught_d2.exception.detail)
        self._assert_reports_unchanged(before_d1)

        self._update_source_and_bundle(2)
        self._record_dispatch("D-old-02")
        d2_r1_path, _ = self._publish_code_report("D-old-02", 1, "reviews/RV-old-d2-r1.json")

        self._update_source_and_bundle(3)
        draft_d3 = self._record_dispatch("D-old-03")
        d3_r1_path, d3_r1_doc = self._publish_code_report("D-old-03", 1, "reviews/RV-old-d3-r1.json")
        draft_d3 = self._begin_review(draft_d3)
        before_all = self._snapshot_reports(r1_path, r2_path, d2_r1_path, d3_r1_path)

        with self.assertRaises(dispatch.DispatchError) as caught_d3:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-old-04", prior_review=r2_path)
        self.assertEqual(caught_d3.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(d3_r1_path, caught_d3.exception.detail)

        reviewed_d3 = self._with_report(draft_d3, self._independent(d3_r1_doc)) | {"prior_review": r2_path}
        with self.assertRaises(submit.SubmitError) as caught_verify:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-old-03", submission=reviewed_d3)
        self.assertEqual(caught_verify.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(d2_r1_path, caught_verify.exception.detail)

        with self.assertRaises(submit.SubmitError) as caught_submit:
            submit.accept_code(self.root, reviewed_d3, actor=self.supervisor)
        self.assertEqual(caught_submit.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(d2_r1_path, caught_submit.exception.detail)
        self._assert_reports_unchanged(before_all)

    # ------------------------------------------------------------------ AC-228/c3 (C-08 / X-08 + P2-3)

    def test_reject_skipped_intermediate_round(self) -> None:
        """C-08 + P2-3: 跳过中间轮次（同派发漏轮 1→3 与跨派发跳过中间派发轮次）均以结构化 E_REVIEW_RECORD_STALE 拒绝。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        draft_d1 = self._record_dispatch("D-skip-01")
        r1_path, r1_doc = self._publish_code_report("D-skip-01", 1, "reviews/RV-skip-d1-r1.json")
        draft_d1 = self._begin_review(draft_d1)
        prior_d1_r1 = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-02")
        self.assertIsNotNone(prior_d1_r1)
        before_a = self._snapshot_reports(r1_path)

        with self.assertRaises(dispatch.DispatchError) as caught_same_gap:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-01", round_number=3)
        self.assertEqual(caught_same_gap.exception.code, "E_REVIEW_RECORD_STALE")

        skipped_report = deepcopy(r1_doc)
        skipped_report["rubric"]["lenses"]["round"] = 3
        with self.assertRaises(submit.SubmitError) as caught_sub_gap:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-01", report=skipped_report)
        self.assertEqual(caught_sub_gap.exception.code, "E_REVIEW_RECORD_STALE")
        self._assert_reports_unchanged(before_a)

        # 场景 B：跨派发跳过已落盘中间派发 D-skip-02
        self._update_source_and_bundle(2)
        # 在 D-skip-02 之前预绑定 D-skip-03（此时只能绑到 D-skip-01），之后 D-skip-02 落盘 -> D-skip-03 的绑定变为过旧
        dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-03", persist=True)
        self._record_dispatch("D-skip-02")
        d2_r1_path, _ = self._publish_code_report("D-skip-02", 1, "reviews/RV-skip-d2-r1.json")

        self._update_source_and_bundle(3)
        draft_d3 = self._record_dispatch("D-skip-03")
        d3_r1_path, d3_r1_doc = self._publish_code_report("D-skip-03", 1, "reviews/RV-skip-d3-r1.json")
        draft_d3 = self._begin_review(draft_d3)
        before_b = self._snapshot_reports(r1_path, d2_r1_path, d3_r1_path)

        with self.assertRaises(dispatch.DispatchError) as caught_cross_sel:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-04", prior=prior_d1_r1)
        self.assertEqual(caught_cross_sel.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(d3_r1_path, caught_cross_sel.exception.detail)

        approved_d3 = self._independent(d3_r1_doc)
        skipped_bound_sub = self._supervisor_wake_submission(draft_d3, approved_d3)
        with self.assertRaises(submit.SubmitError) as caught_cross_sub:
            submit.accept_code(self.root, skipped_bound_sub, actor=self.supervisor)
        self.assertEqual(caught_cross_sub.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(d2_r1_path, caught_cross_sub.exception.detail)

        # 删除持久化绑定后同样因缺绑定被拒
        (self.root / "dispatch-runs" / "D-skip-03.json").unlink()
        with self.assertRaises(submit.SubmitError) as caught_omitted:
            submit.accept_code(self.root, skipped_bound_sub, actor=self.supervisor)
        self.assertEqual(caught_omitted.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(d2_r1_path, caught_omitted.exception.detail)

        # 回头核验旧派发 D-skip-01 -> E_REVIEW_RECORD_STALE
        old_d1_sub = self._with_report(draft_d1, self._independent(r1_doc))
        with self.assertRaises(submit.SubmitError) as caught_superseded:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-skip-01", submission=old_d1_sub)
        self.assertEqual(caught_superseded.exception.code, "E_REVIEW_RECORD_STALE")
        self._assert_reports_unchanged(before_b)

    # ------------------------------------------------------------------ P1-2: 禁止公开入口注入截断历史

    def test_public_entries_reject_injected_truncated_history(self) -> None:
        """P1-2: 磁盘有 D1、D2 时，公开入口不接受外部 events= 注入且自行读已验证账本拒绝跳过 D2。"""
        self._record_dispatch("D-inj-01")
        d1_path, d1_doc = self._publish_code_report("D-inj-01", 1, "reviews/RV-inj-d1.json")
        d1_summary = self._expected_summary(d1_path, d1_doc)

        self._update_source_and_bundle(2)
        self._record_dispatch("D-inj-02")
        d2_path, _ = self._publish_code_report("D-inj-02", 1, "reviews/RV-inj-d2.json")

        self._update_source_and_bundle(3)
        self._record_dispatch("D-inj-03")
        self._publish_code_report("D-inj-03", 1, "reviews/RV-inj-d3.json")

        # 构造删去 D-inj-02 的伪造事件序列
        all_events = self.store.verified_events()
        truncated_without_d2 = [
            ev for ev in all_events if (ev.get("payload") or {}).get("dispatch_id") != "D-inj-02"
        ]
        self.assertLess(len(truncated_without_d2), len(all_events))

        # 四个公开入口全部拒绝 events= 参数（TypeError）
        with self.assertRaises(TypeError):
            dispatch.select_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-inj-03", prior_review=d1_path, events=truncated_without_d2,  # type: ignore[call-arg]
            )
        with self.assertRaises(TypeError):
            cross_dispatch_prior.select_prior(
                self.root, self.task, dispatch_id="D-inj-03", prior_review=d1_path, events=truncated_without_d2,  # type: ignore[call-arg]
            )
        with self.assertRaises(TypeError):
            submit.verify_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-inj-03", prior_review=d1_path, events=truncated_without_d2,  # type: ignore[call-arg]
            )
        with self.assertRaises(TypeError):
            cross_dispatch_prior.verify_prior_continuity(
                self.root, self.task, dispatch_id="D-inj-03", prior_review=d1_path, events=truncated_without_d2,  # type: ignore[call-arg]
            )

        # 公开入口自行读取已验证账本，发现 D-inj-02 后拒绝指定 D-inj-01
        with self.assertRaises(dispatch.DispatchError) as caught_sel:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-inj-04", prior_review=d1_path)
        self.assertEqual(caught_sel.exception.code, "E_FIELD_OUT_OF_RANGE")

        with self.assertRaises(submit.SubmitError) as caught_ver_ref:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-inj-03", prior_review=d1_path)
        self.assertEqual(caught_ver_ref.exception.code, "E_FIELD_OUT_OF_RANGE")
        self.assertIn(d2_path, caught_ver_ref.exception.detail)

        with self.assertRaises(submit.SubmitError) as caught_ver_sum:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-inj-03", prior=d1_summary)
        self.assertEqual(caught_ver_sum.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(d2_path, caught_ver_sum.exception.detail)

    # ------------------------------------------------------------------ P1-4: 按适用契约启用（真实督导提交形状）

    def test_contract_gated_applicability_with_supervisor_submission_shapes(self) -> None:
        """P1-4: 用真实 supervisor_wake/supervisor 提交形状覆盖旧任务、REQ-202 缺绑定、绑定失配与正常绑定。"""
        # ① 旧任务（图纸未声明 REQ-202、无跨派发绑定）在 D1 已有报告后，D2 按原语义照常 accepted
        self._write_task_drawing(req_refs=["REQ-195"])
        self._record_dispatch("D-app-01")
        d1_path, _ = self._publish_code_report("D-app-01", 1, "reviews/RV-app-d1.json")

        self._update_source_and_bundle(2)
        draft_d2 = self._record_dispatch("D-app-02")
        d2_path, d2_doc = self._publish_code_report("D-app-02", 1, "reviews/RV-app-d2.json")
        draft_d2 = self._begin_review(draft_d2)
        approved_d2 = self._independent(d2_doc)

        wake_d2 = self._supervisor_wake_submission(draft_d2, approved_d2)
        adj_d2 = self._supervisor_adjudicate_submission(draft_d2, approved_d2)
        self.assertEqual(submit.accept_code(self.root, wake_d2, actor=self.supervisor)["status"], "accepted")
        self.assertEqual(submit.accept_code(self.root, adj_d2, actor=self.supervisor)["status"], "accepted")

        # ② 同一任务图纸声明 REQ-202 后，缺少派发准备期持久化绑定的 D2 在两种真实督导提交形状下均被拒绝
        self._write_task_drawing(req_refs=["REQ-202"])
        for label, sub in (("supervisor_wake", wake_d2), ("supervisor", adj_d2)):
            with self.subTest(missing_binding=label):
                with self.assertRaises(submit.SubmitError) as caught:
                    submit.accept_code(self.root, sub, actor=self.supervisor)
                self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")
                self.assertIn(d1_path, caught.exception.detail)

        # ③ 持久化绑定与工具重算不一致（中间插入 D-app-03b 或篡改绑定摘要）被拒
        self._update_source_and_bundle(3)
        dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-app-04", persist=True)
        self._record_dispatch("D-app-03b")
        d3b_path, d3b_doc = self._publish_code_report("D-app-03b", 1, "reviews/RV-app-d3b.json")

        self._update_source_and_bundle(4)
        draft_d4 = self._record_dispatch("D-app-04")
        _, d4_doc = self._publish_code_report("D-app-04", 1, "reviews/RV-app-d4.json")
        draft_d4 = self._begin_review(draft_d4)
        approved_d4 = self._independent(d4_doc)
        wake_d4 = self._supervisor_wake_submission(draft_d4, approved_d4)
        with self.assertRaises(submit.SubmitError) as caught_stale_bind:
            submit.accept_code(self.root, wake_d4, actor=self.supervisor)
        self.assertEqual(caught_stale_bind.exception.code, "E_REVIEW_RECORD_STALE")
        self.assertIn(d3b_path, caught_stale_bind.exception.detail)

        # 即使图纸退回非 REQ-202，只要派发运行证据带了失配的持久化绑定仍必须拒绝
        self._write_task_drawing(req_refs=["REQ-195"])
        with self.assertRaises(submit.SubmitError) as caught_legacy_bound_mismatch:
            submit.accept_code(self.root, wake_d4, actor=self.supervisor)
        self.assertEqual(caught_legacy_bound_mismatch.exception.code, "E_REVIEW_RECORD_STALE")

        # ④ REQ-202 任务经真实派发绑定后，两种真实督导提交形状（均不含前报字段）均可正常受理
        self._write_task_drawing(req_refs=["REQ-202"])
        self._update_source_and_bundle(5)
        expected_for_d5 = dispatch.select_cross_dispatch_prior(
            self.root, self.task, dispatch_id="D-app-05", persist=True,
        )
        self.assertIsNotNone(expected_for_d5)
        self.assertEqual(expected_for_d5["dispatch_id"], "D-app-04")
        draft_d5 = self._record_dispatch("D-app-05")
        _, d5_doc = self._publish_code_report("D-app-05", 1, "reviews/RV-app-d5.json")
        draft_d5 = self._begin_review(draft_d5)
        approved_d5 = self._independent(d5_doc)
        for label, sub in (
            ("supervisor_wake", self._supervisor_wake_submission(draft_d5, approved_d5)),
            ("supervisor", self._supervisor_adjudicate_submission(draft_d5, approved_d5)),
        ):
            with self.subTest(bound_req202=label):
                accepted = submit.accept_code(self.root, sub, actor=self.supervisor)
                self.assertEqual(accepted["status"], "accepted")
                self.assertEqual(accepted["prior"], expected_for_d5)
        self.assertEqual(self._expected_summary(d3b_path, d3b_doc)["path"], d3b_path)
        self.assertEqual(d2_path, "reviews/RV-app-d2.json")

    # ------------------------------------------------------------------ P2-1: 按 schema/类型识别 .review.json 正式报告

    def test_formal_report_with_review_json_suffix_selected_by_schema(self) -> None:
        """P2-1: 发布端接受的 reviews/RV-d2.review.json 按 schema/类型/候选收据识别，不被误判损坏。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        # 并存一份旧 review-record@1 与一份 placeholder@1，证明不会被文件名混淆
        (self.root / "reviews").mkdir(exist_ok=True)
        (self.root / "reviews" / "legacy.review.json").write_text(
            json.dumps({"schema": "codist/review-record@1", "conclusion": "pass"}), encoding="utf-8",
        )
        (self.root / "reviews" / "ARCH-9901.placeholder.json").write_text(
            json.dumps({"schema": "codist/placeholder@1", "reason": "placeholder"}), encoding="utf-8",
        )

        self._record_dispatch("D-sfx-01")
        rv_path, rv_doc = self._publish_code_report("D-sfx-01", 1, "reviews/RV-d2.review.json")
        expected = self._expected_summary(rv_path, rv_doc)

        self._update_source_and_bundle(2)
        selected = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-sfx-02", persist=True)
        self.assertEqual(selected, expected)

        draft_d2 = self._record_dispatch("D-sfx-02")
        _, d2_doc = self._publish_code_report("D-sfx-02", 1, "reviews/RV-sfx-d2.json")
        draft_d2 = self._begin_review(draft_d2)
        wake_d2 = self._supervisor_wake_submission(draft_d2, self._independent(d2_doc))
        accepted = submit.accept_code(self.root, wake_d2, actor=self.supervisor)
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(accepted["prior"], expected)

    # ------------------------------------------------------------------ P2-2: 受理提交边界竞态复核

    def test_commit_boundary_recheck_detects_race_replacement_and_new_round(self) -> None:
        """P2-2: 核验后至受理提交边界之间若前报被替换或出现新轮次/新派发，边界复核以 E_REVIEW_RECORD_STALE 拒绝。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        self._record_dispatch("D-race-01")
        d1_path, d1_doc = self._publish_code_report("D-race-01", 1, "reviews/RV-race-d1.json")
        d1_bytes = (self.root / d1_path).read_bytes()
        expected_d1 = self._expected_summary(d1_path, d1_doc)

        self._update_source_and_bundle(2)
        self.assertEqual(
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-race-02", persist=True),
            expected_d1,
        )
        draft_d2 = self._record_dispatch("D-race-02")
        d2_r1_path, d2_r1_doc = self._publish_code_report("D-race-02", 1, "reviews/RV-race-d2-r1.json")
        draft_d2 = self._begin_review(draft_d2)
        approved_d2 = self._independent(d2_r1_doc)
        wake_d2 = self._supervisor_wake_submission(draft_d2, approved_d2)

        real_resolve = closure_policy.resolve_acceptance_basis

        # 竞态 A：核验通过后、受理提交边界复核前，前报字节被替换 -> E_REVIEW_RECORD_STALE
        def tamper_prior_during_accept(*args, **kwargs):
            (self.root / d1_path).write_bytes(d1_bytes + b"\n")
            return real_resolve(*args, **kwargs)

        try:
            with patch.object(closure_policy, "resolve_acceptance_basis", side_effect=tamper_prior_during_accept):
                with self.assertRaises(submit.SubmitError) as caught_replace:
                    submit.accept_code(self.root, wake_d2, actor=self.supervisor)
            self.assertEqual(caught_replace.exception.code, "E_REVIEW_RECORD_STALE")
        finally:
            (self.root / d1_path).write_bytes(d1_bytes)

        # 竞态 B：核验通过后、受理提交边界复核前，本派发又落盘更新轮次 round 2 -> E_REVIEW_RECORD_STALE
        def publish_new_round_during_accept(*args, **kwargs):
            self._publish_code_report("D-race-02", 2, "reviews/RV-race-d2-r2.json", prior_review=d2_r1_path)
            return real_resolve(*args, **kwargs)

        with patch.object(closure_policy, "resolve_acceptance_basis", side_effect=publish_new_round_during_accept):
            with self.assertRaises(submit.SubmitError) as caught_new_round:
                submit.accept_code(self.root, wake_d2, actor=self.supervisor)
        self.assertEqual(caught_new_round.exception.code, "E_REVIEW_RECORD_STALE")

        # 竞态 C：直接调用边界复核入口时出现更新派发 D-race-03 -> E_REVIEW_RECORD_STALE
        self._update_source_and_bundle(3)
        self._record_dispatch("D-race-03")
        self._publish_code_report("D-race-03", 1, "reviews/RV-race-d3-r1.json")
        with self.assertRaises(submit.SubmitError) as caught_new_dispatch:
            submit.recheck_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-race-02", expected_prior=expected_d1, report=approved_d2,
            )
        self.assertEqual(caught_new_dispatch.exception.code, "E_REVIEW_RECORD_STALE")

    # ------------------------------------------------------------------ P2-4: prior.path=null 不得 AssertionError

    def test_null_prior_path_rejected_with_field_out_of_range_not_assertion_error(self) -> None:
        """P2-4: 五键齐全但 prior.path=null 时显式按 E_FIELD_OUT_OF_RANGE 拒绝，覆盖公开受理入口。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        draft = self._record_dispatch("D-null-01")
        _, r1_doc = self._publish_code_report("D-null-01", 1, "reviews/RV-null-r1.json")
        draft = self._begin_review(draft)
        approved = self._independent(r1_doc)
        reviewed = self._supervisor_wake_submission(draft, approved)

        null_path_prior = {
            "path": None,
            "report_sha256": "a" * 64,
            "answer_sha256": "b" * 64,
            "dispatch_id": "D-null-00",
            "round": 1,
        }

        with self.assertRaises(dispatch.DispatchError) as caught_sel:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-null-02", prior=null_path_prior)
        self.assertEqual(caught_sel.exception.code, "E_FIELD_OUT_OF_RANGE")

        with self.assertRaises(submit.SubmitError) as caught_ver:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-null-01", prior=null_path_prior)
        self.assertEqual(caught_ver.exception.code, "E_FIELD_OUT_OF_RANGE")

        with self.assertRaises(submit.SubmitError) as caught_acc:
            submit.accept_code(self.root, reviewed | {"cross_dispatch_prior": null_path_prior}, actor=self.supervisor)
        self.assertEqual(caught_acc.exception.code, "E_FIELD_OUT_OF_RANGE")

        # 持久化绑定文件内含 prior.path=null 同样报 E_FIELD_OUT_OF_RANGE（不得抛 AssertionError）
        head_events = [ev for ev in self.store.verified_events() if (ev.get("payload") or {}).get("dispatch_id") != "D-null-01"]
        anchor = head_events[-1] if head_events else None
        bad_binding_path = self.root / "dispatch-runs" / "D-null-01.json"
        bad_binding_path.parent.mkdir(parents=True, exist_ok=True)
        bad_binding_path.write_text(
            json.dumps({
                "schema": cross_dispatch_prior.BINDING_SCHEMA,
                "task": self.task,
                "artifact": self.bundle,
                "dispatch_id": "D-null-01",
                "ledger_head_seq": anchor["seq"] if anchor else 0,
                "ledger_head_hash": anchor["hash"] if anchor else "",
                "prior": null_path_prior,
            }),
            encoding="utf-8",
        )
        with self.assertRaises(submit.SubmitError) as caught_file:
            submit.accept_code(self.root, reviewed, actor=self.supervisor)
        self.assertEqual(caught_file.exception.code, "E_FIELD_OUT_OF_RANGE")

    # ------------------------------------------------------------------ 边界与回归断言（含 P1-3）

    def test_first_round_without_prior_and_declared_authorities(self) -> None:
        """无前报（首轮）合法；权威符号存在；submit 既有语义不变。"""
        self._write_task_drawing(req_refs=["REQ-202"])
        self.assertTrue(callable(dispatch.select_cross_dispatch_prior))
        self.assertTrue(callable(submit.verify_cross_dispatch_prior))
        self.assertTrue(callable(submit.recheck_cross_dispatch_prior))
        self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-first-01"))
        self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-first-01", round_number=1))

        with self.assertRaises(dispatch.DispatchError) as caught:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-first-01", round_number=2)
        self.assertEqual(caught.exception.code, "E_REVIEW_RECORD_STALE")

        draft = self._record_dispatch("D-first-01")
        r1_path, r1_doc = self._publish_code_report("D-first-01", 1, "reviews/RV-first-r1.json")
        draft = self._begin_review(draft)
        before = self._snapshot_reports(r1_path)
        approved = self._independent(r1_doc)
        reviewed = self._supervisor_wake_submission(draft, approved)
        result = submit.accept_code(self.root, reviewed, actor=self.supervisor)
        self.assertEqual(result, {"status": "accepted", "report_sha256": sha256_hex((self.root / reviewed["report_path"]).read_bytes())})
        self.assertEqual(set(approved["rubric"]["lenses"]["verdict"]), {"biz", "break", "arch"})
        self.assertEqual(approved["exits"], [])
        self._assert_reports_unchanged(before)

    def test_other_task_and_drawing_reports_cannot_be_reused(self) -> None:
        """不同任务与不同图纸的已落盘报告不得串用。"""
        for foreign_task, foreign_did, report_rel in (
            ("DRW-9901/T02", "D-other-task", "reviews/RV-other-task.json"),
            ("DRW-9902/T01", "D-other-drw", "reviews/RV-other-drw.json"),
        ):
            self._update_source_and_bundle(1, task=foreign_task)
            self._submission(stage="build", dispatch_id=foreign_did, code_target=foreign_task)
            with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)), patch.object(
                channel_adapter, "_default", FakeAdapter(baseline_answer()),
            ):
                code, output, error = _call([
                    "run", "--type", "code", "--task", foreign_task, "--root", str(self.root), "--json",
                    "--dispatch-id", foreign_did, "--self-review-round", "1", "--report", report_rel,
                ])
                self.assertEqual(code, 0, (output, error))

        self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-mine-01"))
        with self.assertRaises(dispatch.DispatchError) as caught_prior:
            dispatch.select_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-mine-01", prior_review="reviews/RV-other-task.json",
            )
        self.assertEqual(caught_prior.exception.code, "E_FIELD_OUT_OF_RANGE")
        with self.assertRaises(dispatch.DispatchError) as caught_art:
            dispatch.select_cross_dispatch_prior(
                self.root, self.task, dispatch_id="D-mine-01", artifact="dispatch/DRW-9901/T02/code-bundle.json",
            )
        self.assertEqual(caught_art.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_unverified_or_damaged_dispatch_history_never_used_as_prior(self) -> None:
        """P1-3: 未进账本的派发、半截派发（含作为当前派发传入）与损坏账本不得被当作有效前报。"""
        # 1) 磁盘上有报告，但 D-ghost 从未进过账本
        ghost_path, _ = self._publish_code_report("D-ghost", 1, "reviews/RV-ghost.json")
        # 2) 半截派发（只有 dispatch.requested，无 started/ended）
        self.store.append("dispatch.requested", self.supervisor, {"kind": "dispatch", "id": "D-half"}, {
            "dispatch_id": "D-half", "kind": "worker", "target": self.task,
            "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
            "timeout_s": 30, "prompt": {"path": self.source, "sha256": "a" * 64}, "fingerprint": "b" * 64,
            "worker_type": "code", "artifact_kind": "code", "stage": "build",
        }, at=self.at)
        half_path, _ = self._publish_code_report("D-half", 1, "reviews/RV-half.json")
        # 3) 仅有 requested + started、无 ended 的半截派发
        self.store.append("dispatch.requested", self.supervisor, {"kind": "dispatch", "id": "D-started"}, {
            "dispatch_id": "D-started", "kind": "worker", "target": self.task,
            "runner": {"channel": "local", "vendor": "offline", "model": "fake"},
            "timeout_s": 30, "prompt": {"path": self.source, "sha256": "a" * 64}, "fingerprint": "c" * 64,
            "worker_type": "code", "artifact_kind": "code", "stage": "build",
        }, at=self.at)
        self.store.append("dispatch.started", self.supervisor, {"kind": "dispatch", "id": "D-started"}, {
            "dispatch_id": "D-started", "prompt_sha256": "a" * 64,
        }, at=self.at)
        started_path, _ = self._publish_code_report("D-started", 1, "reviews/RV-started.json")
        before = self._snapshot_reports(ghost_path, half_path, started_path)

        # 外部查询看不到任何半截/幽灵报告
        self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-real-01"))
        # P1-3 核心反例：把半截派发作为当前 dispatch_id 传入，同样不得选中其磁盘报告
        for half_id, bad_path in (("D-half", half_path), ("D-started", started_path)):
            self.assertIsNone(dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id=half_id))
            with self.assertRaises(dispatch.DispatchError) as caught_self:
                dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id=half_id, prior_review=bad_path)
            self.assertEqual(caught_self.exception.code, "E_FIELD_OUT_OF_RANGE")
            with self.assertRaises(submit.SubmitError) as caught_ver_half:
                submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id=half_id)
            self.assertEqual(caught_ver_half.exception.code, "E_FIELD_OUT_OF_RANGE")

        for bad_prior in (ghost_path, half_path, started_path):
            with self.assertRaises(dispatch.DispatchError) as caught:
                dispatch.select_cross_dispatch_prior(
                    self.root, self.task, dispatch_id="D-real-01", prior_review=bad_prior,
                )
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_reports_unchanged(before)

        # 4) 损坏账本（破坏哈希链）→ fail-closed 拒绝
        ledger_file = self.root / "ledger" / "current.jsonl"
        original_ledger = ledger_file.read_bytes()
        ledger_file.write_bytes(original_ledger.replace(b'"D-half"', b'"D-hack"'))
        try:
            with self.assertRaises(dispatch.DispatchError) as caught_tampered:
                dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-real-01")
            self.assertEqual(caught_tampered.exception.code, "E_FIELD_OUT_OF_RANGE")
            with self.assertRaises(submit.SubmitError) as caught_sub_tampered:
                submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-real-01")
            self.assertEqual(caught_sub_tampered.exception.code, "E_FIELD_OUT_OF_RANGE")
        finally:
            ledger_file.write_bytes(original_ledger)

    def test_same_round_duplicate_reports_are_rejected_deterministically(self) -> None:
        """同一派发同一轮次出现两份冲突正式报告时确定性拒绝，不静默取其一。"""
        self._record_dispatch("D-dup-01")
        r1_path, r1_doc = self._publish_code_report("D-dup-01", 1, "reviews/RV-dup-a.json")
        dup_path = "reviews/RV-dup-b.json"
        dup_doc = deepcopy(r1_doc)
        dup_doc["input"]["run_report"] = dup_path
        (self.root / dup_path).write_bytes(review_schema.serialize_report(dup_doc))
        before = self._snapshot_reports(r1_path, dup_path)

        with self.assertRaises(dispatch.DispatchError) as caught_sel:
            dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-dup-02")
        self.assertEqual(caught_sel.exception.code, "E_REVIEW_RECORD_STALE")

        with self.assertRaises(submit.SubmitError) as caught_ver:
            submit.verify_cross_dispatch_prior(self.root, self.task, dispatch_id="D-dup-01")
        self.assertEqual(caught_ver.exception.code, "E_REVIEW_RECORD_STALE")
        self._assert_reports_unchanged(before)

    def test_completed_dispatch_without_persisted_report_does_not_break_chain(self) -> None:
        """中间派发未落盘任何报告（如超时退出）时，新派发仍确定性承接最近已落盘报告。"""
        self._record_dispatch("D-chain-01")
        r1_path, r1_doc = self._publish_code_report("D-chain-01", 1, "reviews/RV-chain-d1-r1.json")
        self._record_dispatch("D-chain-02", outcome="timeout", exit_code=None)

        selected = dispatch.select_cross_dispatch_prior(self.root, self.task, dispatch_id="D-chain-03")
        self.assertEqual(selected, self._expected_summary(r1_path, r1_doc))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
