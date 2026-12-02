"""DRW-0058 / T01+T02 离线自证：门禁一致性 A1/A2/A3/A4/A6（REQ-195 / AC-221 c1..c5）。

覆盖：
- AC-221/c1（``test_acceptance_pins_basis``）：受理钉 ``task.accepted.basis``；
- AC-221/c2（``test_closure_two_columns``）：收口按 ``policy_id`` 历史/当前两栏判定；
- AC-221/c3（``test_pairing_unit``）：同任务同窄断言红绿配对 + 修前红收据 + 单次消费；
- AC-221/c4（``test_negative_blocks_at_authoring``）：``@7+`` 新候选编写期负例阻断，不追罚已注册图；
- AC-221/c5（``test_replay_basis_retired``）：退役 ``replay-basis`` 代码过渡件、保留历史文件。
全部使用隔离临时根与注入时钟，不读取仓库真实 ``ledger/`` 或 ``drawings/``，不 mock 判定函数本身。
"""

from __future__ import annotations

import copy
import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

from codist import (
    channel_adapter,
    closure,
    closure_model,
    closure_policy,
    code_bundle,
    drawing,
    drawing_checks,
    gate_pairing,
    ledger_core,
    ledger_store,
    plan_inputs,
    review,
    submit,
)
from codist.canonical import content_hash, sha256_hex
from codist.code_registry import KNOWN_REJECT_CODES
from codist.drawing_schema import drawing_hash
from tests.review_fakes import FakeAdapter, baseline_answer, configure_readonly, confirm_discipline
from tests.test_worker_contract import CODE_TASK, REUSE_CONFIG, _SubmissionFixture, _call

FIXED_AT = "2026-12-01T12:00:00+08:00"
FIXED_DAY = date(2026, 12, 1)
REPO_ROOT = Path(__file__).resolve().parents[1]


def _seed_red_receipt(
    root: Path, target: str, gate_id: str, cmd: str, *,
    dispatch_id: str, expect_exit: int = 1, before_impl: bool = True,
) -> tuple[str, str]:
    """写入满足 ``worker_receipt._verify_red_evidence`` 的修前红收据，返回 ``(receipt_sha256, red_out_sha256)``。"""
    red_bytes = f"FAIL: {target}/{gate_id}\nRan 1 test in 0.001s\nFAILED (failures=1)\n".encode("utf-8")
    red_sha = sha256_hex(red_bytes)
    out_path = root / "dispatch" / target / "run" / f"{gate_id}-red.out"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(red_bytes)
    impl_rel = f"impl/mod_{target.replace('/', '_')}.py"
    impl_path = root / impl_rel
    impl_path.parent.mkdir(parents=True, exist_ok=True)
    impl_path.write_text("VALUE = 1\n", encoding="utf-8")
    out_ns = out_path.stat().st_mtime_ns
    impl_ns = out_ns + 10**12 if before_impl else out_ns - 10**12
    os.utime(impl_path, ns=(impl_ns, impl_ns))
    _write_json(root / "dispatch" / target / "code-bundle.json", {"changed": [impl_rel]})
    (root / "dispatch" / target / "report.md").write_text(
        f"STATUS: done\n\n| {gate_id} | `run/{gate_id}-red.out` | `{expect_exit}` | `{red_sha}` |\n",
        encoding="utf-8",
    )
    receipt = {
        "dispatch_id": dispatch_id,
        "gates": [{"cmd": cmd, "exit_code": expect_exit, "output_sha256": red_sha}],
    }
    _write_json(root / "dispatch" / target / "receipt.json", receipt)
    return content_hash(receipt), red_sha


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_fence(path: Path, lang: str, block: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# 夹具\n\n```{lang}\n{body}\n```\n", encoding="utf-8")


def _step(n: int, step_id: str, cmd: str, expect: int, *, intent: str | None = None,
          expect_code: str | None = None) -> dict:
    run: dict[str, object] = {"id": step_id, "cmd": cmd, "expect_exit": expect}
    if expect_code is not None:
        run["expect_code"] = expect_code
    step: dict[str, object] = {"n": n, "action": "离线证据", "run": run}
    if intent is not None:
        step["intent"] = intent
    return step


def _build_two_column_root(base: Path) -> tuple[Path, dict]:
    root = base / "repo"
    root.mkdir()
    (root / "tests").mkdir()
    (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
    (root / "tests" / "test_demo_mod.py").write_text(
        "import unittest\n\n"
        "class DemoCase(unittest.TestCase):\n"
        "    def test_bug(self):\n"
        "        self.assertEqual(1 + 1, 2)\n"
        "    def test_exact(self):\n"
        "        self.assertTrue(True)\n"
        "    def test_basis_ref(self):\n"
        "        self.assertEqual('ok', 'ok')\n",
        encoding="utf-8",
    )
    prd = {
        "schema": "codist/prd@2",
        "prd_id": "PRD-0001",
        "revision": 1,
        "title": "两栏判定夹具 PRD",
        "requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
        "acceptance": [{"ac_id": "AC-01", "verify": {"kind": "command", "cmd": "{python} -c pass", "expect_exit": 0}}],
    }
    plan = {
        "schema": "codist/plan-milestones@1",
        "milestones": [{"id": "M1"}],
        "requirement_milestone": {"REQ-01": "M1"},
    }
    block = {
        "schema": "codist/drawing@2",
        "drawing_id": "DRW-0001",
        "revision": 1,
        "title": "两栏判定夹具图纸",
        "milestone": "M1",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "entry": "T01",
        "architecture": {
            "layers": [{"id": "domain", "may_depend_on": [], "must_not_depend_on": []}],
            "modules": [], "forbidden_edges": [], "entrypoints": [], "wiring": [],
            "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
        },
        "tasks": [
            {
                "task_id": "T01", "title": "历史无 basis 同命令配对任务",
                "steps": [
                    _step(1, "C-01", "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug", 1, intent="red"),
                    _step(2, "C-02", "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug", 0, intent="green"),
                ],
                "done_when": {"evidence": ["C-01", "C-02"], "fail": ["历史无 basis 同命令配对两栏均通过"]},
                "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                "declarations": {},
            },
            {
                "task_id": "T02", "title": "当前策略同断言精确配对任务",
                "steps": [
                    _step(1, "C-01", "{python} -m unittest tests.test_demo_mod.DemoCase.test_exact", 1, intent="red"),
                    _step(2, "C-02", "{python} -m unittest tests.test_demo_mod.DemoCase.test_exact", 0, intent="green"),
                ],
                "done_when": {"evidence": ["C-01", "C-02"], "fail": ["精确配对在两栏均应通过"]},
                "traces": {"req_refs": ["REQ-01"], "ac_refs": []},
                "declarations": {},
            },
            {
                "task_id": "T03", "title": "钉 legacy@1 受理依据的历史任务",
                "steps": [
                    _step(1, "C-01", "{python} -m unittest tests.test_demo_mod.DemoCase.test_basis_ref", 1, intent="red"),
                    _step(2, "C-02", "{python} -m unittest tests.test_demo_mod", 0, intent="green"),
                ],
                "done_when": {"evidence": ["C-01", "C-02"], "fail": ["历史依据解释但不授予红绿配对，当前策略报缺口"]},
                "traces": {"req_refs": ["REQ-01"], "ac_refs": []},
                "declarations": {},
            },
        ],
        "forbidden": [".git/**"],
    }
    _write_json(root / "docs" / "plan.milestones.json", plan)
    _write_fence(root / "prd" / "PRD-0001.md", "codist-prd", prd)
    _write_fence(root / "drawings" / "DRW-0001.md", "codist-drawing", block)
    _write_json(root / "drawings" / "REGISTRY.json", {
        "schema": "codist/drawing-registry@1",
        "entries": [{"drawing_id": "DRW-0001", "revision": 1, "path": "drawings/DRW-0001.md",
                     "drawing_hash": drawing_hash(block)}],
    })
    _write_json(root / "docs" / "closure" / "M1.json", {
        "schema": "codist/closure@1", "milestone": "M1", "ac_deferred": [], "deferred": [],
    })
    ledger = ledger_store.Ledger(root)
    sup = {"role": "supervisor", "id": "fixture-sup"}
    dhash = drawing_hash(block)
    _seed_red_receipt(
        root, "DRW-0001/T01", "C-01",
        "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug", dispatch_id="D-T01",
    )
    t2_rsha, _ = _seed_red_receipt(
        root, "DRW-0001/T02", "C-01",
        "{python} -m unittest tests.test_demo_mod.DemoCase.test_exact", dispatch_id="D-T02",
    )
    ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T01"},
                  {"task_id": "T01", "drawing_id": "DRW-0001"}, at=FIXED_AT)
    t2_basis = closure_policy.build_acceptance_basis(
        drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T02",
        receipt_sha256=t2_rsha,
        red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID,
    )
    ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T02"},
                  submit.accepted_task_payload("T02", drawing_id="DRW-0001", basis=t2_basis), at=FIXED_AT)
    t3_basis = closure_policy.build_acceptance_basis(
        drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T03",
        receipt_sha256=content_hash({"dispatch_id": "D-T03", "task": "DRW-0001/T03", "policy": "legacy@1"}),
        red_refs=["C-01"], policy_id=closure_policy.LEGACY_POLICY_ID,
    )
    ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T03"},
                  submit.accepted_task_payload("T03", drawing_id="DRW-0001", basis=t3_basis), at=FIXED_AT)
    return root, block


class _CodeAcceptFixture(_SubmissionFixture):
    """隔离的代码受理夹具：走真实 submit.accept_code、图纸正文哈希与账本验证，不触碰真仓。"""

    task = CODE_TASK
    bundle = f"dispatch/{task}/code-bundle.json"
    evidence = f"dispatch/{task}/task.diff"
    source = "example.py"
    fake = {"ok": True, "payload": {
        "config_sha256": "a" * 64, "probe_sha256": "b" * 64, "actual_group_index": 0,
        "actual_group": dict(kind="fixture", provider="offline", model="fake-1", effort="high", priority=1, timeout_s=10),
    }}

    def __init__(self, case: unittest.TestCase, *, register_drawing: bool = True) -> None:
        self.addCleanup = case.addCleanup
        self.assertEqual = case.assertEqual
        self.assertTrue = case.assertTrue
        self._register_drawing = register_drawing

    def setUp(self) -> None:
        super().setUp()
        confirm_discipline(self.root)
        for name in ("reviewers.json", "review-reuse.json"):
            shutil.copy2(REUSE_CONFIG / name, self.root / name)
        configure_readonly(self.root)
        bundle_path = self.root / self.bundle
        bundle_path.parent.mkdir(parents=True)
        (self.root / self.evidence).write_bytes(
            b"--- a/example.py\n+++ b/example.py\n@@ -1 +1 @@\n-value = 0\n+value = 1\n"
        )
        (self.root / self.source).write_bytes(b"value = 1\n")
        drawing_id, task_id = self.task.split("/")
        built = code_bundle.build_bundle(
            self.root, drawing_id, task_id, [self.source], [self.source],
            {"compile": True, "lint": True, "diff_path": self.evidence,
             "arch_check": {"exit": 0}, "tests": {"exit": 0}},
            self.at,
        )
        bundle_path.write_bytes(built.to_bytes())
        self.drawing_id, self.task_id = drawing_id, task_id
        self.drawing_block = {
            "schema": "codist/drawing@7",
            "drawing_id": self.drawing_id,
            "revision": 1,
            "title": "受理钉基夹具图纸",
            "milestone": "M10B",
            "prd": {"id": "PRD-0001", "rev": 52, "hash": "f" * 64},
            "scope": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]},
            "entry": self.task_id,
            "tasks": [
                {
                    "task_id": self.task_id, "title": "含真实红步的当前任务",
                    "steps": [
                        _step(1, "C-02", "{python} -m unittest tests.x.Case.test_b", 1, intent="red"),
                        _step(2, "C-01", "{python} -m unittest tests.x.Case.test_a", 1, intent="red"),
                        _step(3, "C-03", "{python} -m unittest tests.x.Case.test_neg", 2, expect_code="E_FIELD_OUT_OF_RANGE"),
                        _step(4, "C-04", "{python} -m unittest tests.x.Case.test_a", 0, intent="green"),
                    ],
                    "done_when": {"evidence": ["C-01", "C-02", "C-03", "C-04"], "fail": ["红步必须配对"]},
                    "traces": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]},
                },
                {
                    "task_id": "T02", "title": "其他任务（含独立红步 C-99）",
                    "steps": [
                        _step(1, "C-99", "{python} -m unittest tests.other.Case.test_z", 1, intent="red"),
                        _step(2, "C-100", "{python} -m unittest tests.other.Case.test_z", 0, intent="green"),
                    ],
                    "done_when": {"evidence": ["C-99", "C-100"], "fail": ["不属 T01"]},
                    "traces": {"req_refs": ["REQ-12"], "ac_refs": ["AC-18"]},
                },
            ],
        }
        self.drawing_hash = drawing_hash(self.drawing_block)
        if self._register_drawing:
            _write_fence(self.root / "drawings" / f"{self.drawing_id}.md", "codist-drawing", self.drawing_block)
            self.store.append(
                "drawing.validated", {"role": "validator", "id": "codist.drawing"},
                {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                {"drawing_id": self.drawing_id, "revision": 1, "drawing_hash": self.drawing_hash,
                 "json_hash": "e" * 64, "prd": {"id": "PRD-0001", "rev": 52, "hash": "f" * 64},
                 "task_ids": [self.task_id, "T02"], "milestone": "M10B"},
                at=self.at,
            )
            self.store.append(
                "drawing.activated", self.supervisor,
                {"kind": "drawing", "id": self.drawing_id, "rev": 1},
                {"drawing": {"id": self.drawing_id, "rev": 1}},
                at=self.at,
            )

    def _reviewed_submission(self, dispatch_id: str = "D-gate-a1") -> tuple[dict, dict]:
        draft = self._submission(stage="build", dispatch_id=dispatch_id)
        with patch.object(review, "_invoke_channel", return_value=(self.fake, [], 0)), patch.object(
            channel_adapter, "_default", FakeAdapter(baseline_answer()),
        ):
            code, output, err = _call([
                "run", "--type", "code", "--task", self.task, "--root", str(self.root),
                "--dispatch-id", draft["dispatch_id"], "--self-review-round", "1", "--json",
            ])
        assert code == 0, (output, err)
        report_rel = f"reviews/{json.loads(output)['report']}"
        document = json.loads((self.root / report_rel).read_bytes())
        approved = copy.deepcopy(document)
        approved.update(at=self.at, conclusion="pass")
        approved["reviewer"].update(by="independent-fixture", independence_declared=True)
        approved["coverage"]["tasks"] = [self.task]
        completed = submit.accept_code(self.root, draft, actor=self.worker)
        reviewing = submit.begin_code_review(self.root, {**draft, **completed}, actor=self.supervisor)
        reviewed = self._with_report({**draft, **reviewing}, approved)
        return reviewed, approved


class GateConsistency(unittest.TestCase):
    """AC-221 门禁一致性（T01：c1 受理钉 basis + c2 收口历史/当前两栏）。"""

    def test_acceptance_pins_basis(self) -> None:
        """AC-221/c1：受理自动钉入已验证图纸红探针与当前策略，历史无 basis 可读，畸形/越权/降级策略报 E_LEDGER_SCHEMA。"""
        fixture = _CodeAcceptFixture(self, register_drawing=True)
        fixture.setUp()
        reviewed, approved = fixture._reviewed_submission()
        exits_before = copy.deepcopy(approved["exits"])

        # 接缝 1：图纸任务有红步（C-01/C-02，排除永久负例 C-03 与他任务 C-99）但不传 red_refs，受理自动从匹配哈希的图纸任务提取并钉入
        accepted = submit.accept_code(fixture.root, reviewed, actor=fixture.supervisor)
        self.assertEqual(accepted["status"], "accepted")
        self.assertEqual(accepted["report_sha256"], reviewed["receipt"]["review"]["report_sha256"])
        self.assertEqual(approved["exits"], exits_before)

        basis = accepted["basis"]
        self.assertEqual(set(basis), closure_policy.BASIS_KEYS)
        self.assertEqual(basis["policy_id"], closure_policy.CURRENT_POLICY_ID)
        self.assertEqual(basis["drawing_rev"], 1)
        self.assertEqual(basis["drawing_hash"], fixture.drawing_hash)
        self.assertEqual(basis["dispatch_id"], reviewed["dispatch_id"])
        self.assertEqual(basis["receipt_sha256"], content_hash(reviewed["receipt"]))
        self.assertEqual(len(basis["drawing_hash"]), 64)
        self.assertEqual(len(basis["receipt_sha256"]), 64)
        self.assertEqual(basis["red_refs"], ["C-01", "C-02"])

        # 显式传入一致 red_refs（逆序）与显式一致 basis 均通过
        self.assertEqual(
            submit.accept_code(fixture.root, {**reviewed, "red_refs": ["C-02", "C-01"]}, actor=fixture.supervisor)["basis"],
            basis,
        )
        self.assertEqual(
            submit.accept_code(fixture.root, {**reviewed, "basis": basis}, actor=fixture.supervisor)["basis"],
            basis,
        )

        # 接缝 2：传入其他任务的红步 C-99 或遗漏真实红步均被拒绝
        for bad_refs in (["C-99"], ["C-01", "C-99"], ["C-01"], []):
            with self.subTest(bad_refs=bad_refs):
                with self.assertRaises(submit.SubmitError) as r_err:
                    submit.accept_code(fixture.root, {**reviewed, "red_refs": bad_refs}, actor=fixture.supervisor)
                self.assertEqual(r_err.exception.code, "E_LEDGER_SCHEMA")
                with self.assertRaises(submit.SubmitError) as rb_err:
                    submit.accept_code(fixture.root, {**reviewed, "basis": {**basis, "red_refs": bad_refs}}, actor=fixture.supervisor)
                self.assertEqual(rb_err.exception.code, "E_LEDGER_SCHEMA")

        # 新受理禁止选择旧策略 legacy@1（顶层、显式 basis、以及与合法 basis 同传的矛盾输入均拒）；历史回放仍允许 legacy@1
        legacy_basis = {**basis, "policy_id": closure_policy.LEGACY_POLICY_ID}
        for contradictory in (
            {**reviewed, "policy_id": closure_policy.LEGACY_POLICY_ID},
            {**reviewed, "basis": legacy_basis},
            {**reviewed, "basis": basis, "policy_id": closure_policy.LEGACY_POLICY_ID},
            {**reviewed, "basis": basis, "red_refs": ["C-99"]},
        ):
            with self.assertRaises(submit.SubmitError) as d_err:
                submit.accept_code(fixture.root, contradictory, actor=fixture.supervisor)
            self.assertEqual(d_err.exception.code, "E_LEDGER_SCHEMA")
        ledger_core.validate_payload("task.accepted", {"task_id": "T01", "basis": legacy_basis}, for_write=False)
        ledger_core.validate_payload("task.accepted", {"task_id": "T01", "basis": legacy_basis}, for_write=True)

        # 图纸正文哈希漂移时新受理拒收
        drawing_path = fixture.root / "drawings" / f"{fixture.drawing_id}.md"
        original_drawing = drawing_path.read_bytes()
        try:
            tampered_block = copy.deepcopy(fixture.drawing_block)
            tampered_block["title"] = "被篡改的图纸正文"
            _write_fence(drawing_path, "codist-drawing", tampered_block)
            with self.assertRaises(submit.SubmitError) as drift_err:
                submit.accept_code(fixture.root, reviewed, actor=fixture.supervisor)
            self.assertEqual(drift_err.exception.code, "E_LEDGER_SCHEMA")
        finally:
            drawing_path.write_bytes(original_drawing)

        # 未注册图纸但显式要求钉基 → 拒绝；未注册图纸且未显式要求 → 保持旧返回形状
        unreg = _CodeAcceptFixture(self, register_drawing=False)
        unreg.setUp()
        unreg_reviewed, _ = unreg._reviewed_submission(dispatch_id="D-gate-unreg")
        self.assertEqual(
            submit.accept_code(unreg.root, unreg_reviewed, actor=unreg.supervisor),
            {"status": "accepted", "report_sha256": unreg_reviewed["receipt"]["review"]["report_sha256"]},
        )
        unreg_basis = {**basis, "dispatch_id": unreg_reviewed["dispatch_id"],
                       "receipt_sha256": content_hash(unreg_reviewed["receipt"])}
        with self.assertRaises(submit.SubmitError) as unreg_err:
            submit.accept_code(unreg.root, {**unreg_reviewed, "basis": unreg_basis}, actor=unreg.supervisor)
        self.assertEqual(unreg_err.exception.code, "E_LEDGER_SCHEMA")

        # 已激活版本缺对应 drawing.validated 时 fail-closed（默认调用与显式钉基均拒，不回退到旧版 rev1）
        fixture.store.append(
            "drawing.activated", fixture.supervisor,
            {"kind": "drawing", "id": fixture.drawing_id, "rev": 2},
            {"drawing": {"id": fixture.drawing_id, "rev": 2}},
            at=fixture.at,
        )
        self.assertIsNone(closure_policy.latest_validated_drawing(fixture.store.verified_events(), fixture.drawing_id))
        for call_sub in (reviewed, {**reviewed, "basis": basis}):
            with self.assertRaises(submit.SubmitError) as rev_err:
                submit.accept_code(fixture.root, call_sub, actor=fixture.supervisor)
            self.assertEqual(rev_err.exception.code, "E_LEDGER_SCHEMA")

        # 构造 task.accepted payload，经真实 ledger_core.validate_payload 与真账本回放通过
        payload = submit.accepted_task_payload(
            fixture.task_id, drawing_id=fixture.drawing_id,
            review_id=f"code:{reviewed['dispatch_id']}", basis=basis,
        )
        ledger_core.validate_payload("task.accepted", payload, for_write=True)
        ledger_core.validate_payload("task.accepted", payload, for_write=False)
        fixture.store.append(
            "task.accepted", fixture.supervisor,
            {"kind": "task", "id": fixture.task}, payload, at=fixture.at,
        )

        # 未传 basis 保留历史无 basis 形状；显式传 basis=None 统一报 E_LEDGER_SCHEMA
        self.assertEqual(submit.accepted_task_payload("T99", drawing_id=fixture.drawing_id),
                         {"task_id": "T99", "drawing_id": fixture.drawing_id})
        with self.assertRaises(submit.SubmitError) as null_err:
            submit.accepted_task_payload("T99", basis=None)
        self.assertEqual(null_err.exception.code, "E_LEDGER_SCHEMA")

        legacy_payload = {"task_id": "T99", "drawing_id": fixture.drawing_id}
        ledger_core.validate_payload("task.accepted", legacy_payload, for_write=True)
        ledger_core.validate_payload("task.accepted", legacy_payload, for_write=False)
        fixture.store.append(
            "task.accepted", fixture.supervisor,
            {"kind": "task", "id": f"{fixture.drawing_id}/T99"}, legacy_payload, at=fixture.at,
        )
        extracted = closure_policy.extract_task_bases(fixture.store.verified_events())
        self.assertEqual(extracted[fixture.task], basis)
        self.assertIsNone(extracted[f"{fixture.drawing_id}/T99"])

        # 顶层缺 task_id（含同时带非法 basis）在写入与回放都保持 E_SEGMENT_TAMPERED
        for for_write in (True, False):
            for bad_top in ({}, {"basis": None}, {"basis": "not-a-dict"}):
                with self.subTest(for_write=for_write, bad_top=bad_top):
                    with self.assertRaises(ledger_core.PayloadSchemaError) as top_err:
                        ledger_core.validate_payload("task.accepted", bad_top, for_write=for_write)
                    self.assertEqual(top_err.exception.code, "E_SEGMENT_TAMPERED")

        # 畸形 / 未知策略 basis：validate_payload（写/回放）与 submit 入口一律报 E_LEDGER_SCHEMA
        bad_bases: list[tuple[str, object]] = [
            ("none_basis", None),
            ("non_dict", "not-a-dict"),
            ("missing_policy_id", {k: v for k, v in basis.items() if k != "policy_id"}),
            ("missing_receipt_sha256", {k: v for k, v in basis.items() if k != "receipt_sha256"}),
            ("extra_key", {**basis, "extra": 1}),
            ("unknown_policy", {**basis, "policy_id": "future@99"}),
            ("bool_drawing_rev", {**basis, "drawing_rev": True}),
            ("zero_drawing_rev", {**basis, "drawing_rev": 0}),
            ("short_drawing_hash", {**basis, "drawing_hash": "abcd"}),
            ("upper_receipt_sha256", {**basis, "receipt_sha256": "A" * 64}),
            ("blank_dispatch_id", {**basis, "dispatch_id": "   "}),
            ("non_list_red_refs", {**basis, "red_refs": "C-01"}),
            ("duplicate_red_refs", {**basis, "red_refs": ["C-01", "C-01"]}),
            ("blank_red_ref", {**basis, "red_refs": [""]}),
        ]
        for label, bad in bad_bases:
            with self.subTest(case=label):
                for for_write in (True, False):
                    with self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                        ledger_core.validate_payload("task.accepted", {"task_id": "T01", "basis": bad}, for_write=for_write)
                    self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                with self.assertRaises(submit.SubmitError) as s_caught:
                    submit.accepted_task_payload("T01", basis=bad)
                self.assertEqual(s_caught.exception.code, "E_LEDGER_SCHEMA")

    def test_closure_two_columns(self) -> None:
        """AC-221/c2：同树按 policy_id 输出历史与当前两栏，坐标规范化无双图号，不相干绿与零用例不假绿，未知策略 fail-closed。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _build_two_column_root(Path(tmp))
            events = ledger_store.Ledger(root).verified_events()
            data = closure._collect_fixed(
                root, root, events, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT,
            )

            pcols = data["policy_columns"]
            self.assertEqual(pcols["schema"], closure_policy.TWO_COLUMNS_SCHEMA)
            self.assertEqual(pcols["legacy_policy_id"], closure_policy.LEGACY_POLICY_ID)
            self.assertEqual(pcols["current_policy_id"], closure_policy.CURRENT_POLICY_ID)

            hist = pcols["historical"]
            self.assertEqual(hist["label"], "历史")
            self.assertTrue(hist["ok"], hist)
            self.assertEqual(hist["gap_count"], 0)
            self.assertEqual(hist["unaccepted_tasks"], [])
            hist_by_task = {row["task"]: row for row in hist["tasks"]}
            self.assertEqual((hist_by_task["DRW-0001/T01"]["accepted"], hist_by_task["DRW-0001/T01"]["policy_id"],
                              hist_by_task["DRW-0001/T01"]["basis_pinned"], hist_by_task["DRW-0001/T01"]["ok"]),
                             (True, closure_policy.LEGACY_POLICY_ID, False, True))
            self.assertEqual((hist_by_task["DRW-0001/T02"]["accepted"], hist_by_task["DRW-0001/T02"]["policy_id"],
                              hist_by_task["DRW-0001/T02"]["basis_pinned"], hist_by_task["DRW-0001/T02"]["ok"]),
                             (True, closure_policy.CURRENT_POLICY_ID, True, True))
            self.assertEqual((hist_by_task["DRW-0001/T03"]["accepted"], hist_by_task["DRW-0001/T03"]["policy_id"],
                              hist_by_task["DRW-0001/T03"]["basis_pinned"], hist_by_task["DRW-0001/T03"]["ok"]),
                             (True, closure_policy.LEGACY_POLICY_ID, True, True))
            # T03 走可定位的 legacy@1 受理依据，不授予红绿配对（red_control_flipped=False、pair_id=None）
            self.assertEqual(sorted(f["subject"] for f in hist["red_control_flipped"]),
                             ["DRW-0001/T01/C-01", "DRW-0001/T02/C-01"])
            self.assertEqual(len(hist["historical_basis_matches"]), 1)
            hb_item = hist["historical_basis_matches"][0]
            self.assertEqual(hb_item["subject"], "DRW-0001/T03/C-01")
            self.assertFalse(hb_item["red_control_flipped"])
            self.assertIsNone(hb_item["pair_id"])
            self.assertEqual(hb_item["historical_basis"], {
                "policy_id": closure_policy.LEGACY_POLICY_ID,
                "drawing_rev": 1,
                "drawing_hash": drawing_hash(block),
                "dispatch_id": "D-T03",
                "receipt_sha256": content_hash({"dispatch_id": "D-T03", "task": "DRW-0001/T03", "policy": "legacy@1"}),
                "red_ref": "C-01",
            })

            curr = pcols["current"]
            self.assertEqual(curr["label"], "当前")
            self.assertEqual(curr["policy_id"], closure_policy.CURRENT_POLICY_ID)
            self.assertFalse(curr["ok"])
            self.assertEqual(curr["gap_count"], 1)
            curr_by_task = {row["task"]: row for row in curr["tasks"]}
            self.assertTrue(curr_by_task["DRW-0001/T01"]["ok"])
            self.assertTrue(curr_by_task["DRW-0001/T02"]["ok"])
            self.assertFalse(curr_by_task["DRW-0001/T03"]["ok"])
            self.assertEqual(pcols["divergent_tasks"], ["DRW-0001/T03"])

            public = closure._public(data, "check")
            self.assertEqual(public["policy_columns"], pcols)
            self.assertEqual(set(public["columns"]["counts"]), {"verified", "waived", "ratchet_exceptions"})
            self.assertEqual(data["legacy_digest"], closure_model.legacy_evidence_digest(data["entries"]))
            self.assertEqual(len(data["legacy_digest"]), 64)
            self.assertEqual(len(public["digest"]), 64)
            self.assertEqual(public["digest_basis"], closure_model.DIGEST_BASIS)
            self.assertEqual(
                closure_model.historical_digest_basis(data["legacy_digest"], public["digest"], data["legacy_digest"]),
                "legacy",
            )
            legacy_pub = closure._public(
                {**data, "event": {"seq": 1, "at": FIXED_AT, "payload": {"evidence_digest": data["legacy_digest"]}}},
                "check",
            )
            self.assertTrue(legacy_pub["event_digest_matches"])
            self.assertEqual(legacy_pub["event_digest_basis"], "legacy")

            buf = io.StringIO()
            with redirect_stdout(buf):
                closure._print_text(data, "check")
            rendered = buf.getvalue()
            self.assertIn("三栏统计：", rendered)
            self.assertIn("策略两栏：历史（按受理策略）通过（缺口 0） | 当前（gate-consistency@2）缺口（缺口 1）", rendered)
            self.assertIn("DRW-0001/T01: 历史(legacy@1)=通过 / 当前(gate-consistency@2)=通过", rendered)
            self.assertIn("DRW-0001/T02: 历史(gate-consistency@2)=通过 / 当前(gate-consistency@2)=通过", rendered)
            self.assertIn("DRW-0001/T03: 历史(legacy@1)=通过 / 当前(gate-consistency@2)=缺口(1) [差异]", rendered)

            # extract_task_bases 回归：复现 ledger/current.jsonl seq 338 真实形状（全号 task_id + drawing_id）及裸号/全号/归属冲突/未受理
            seq338_event = {
                "seq": 338, "type": "task.accepted", "v": 1,
                "actor": {"id": "codist.supervisor", "role": "supervisor"},
                "at": "2026-11-23T19:30:17+08:00",
                "object": {"id": "DRW-0023/T01", "kind": "task"},
                "payload": {"drawing_id": "DRW-0023", "task_id": "DRW-0023/T01", "reason": "seq 338 历史全号回归"},
            }
            coord_events = [
                seq338_event,
                # seq 344 形状：裸 object.id + 裸 payload.task_id + payload.drawing_id
                {"type": "task.accepted", "object": {"id": "T02", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T02"}},
                # seq 351 形状：全号 object.id（带 rev）+ 裸 payload.task_id + payload.drawing_id
                {"type": "task.accepted", "object": {"id": "DRW-0023/T03", "kind": "task", "rev": 9},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T03"}},
                # 全号 payload.task_id 无 payload.drawing_id
                {"type": "task.accepted", "object": {"id": "DRW-0023/T04", "kind": "task"},
                 "payload": {"task_id": "DRW-0023/T04"}},
                # 归属冲突与畸形坐标：全部不得作为受理通过证据
                {"type": "task.accepted", "object": {"id": "DRW-0023/T05", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "DRW-0099/T05"}},
                {"type": "task.accepted", "object": {"id": "DRW-0099/T06", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T06"}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/T99", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T07"}},
                {"type": "task.accepted", "object": {"id": "T99", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "DRW-0023/T08"}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/T09", "kind": "milestone"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T09"}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/T10", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "DRW-0023/DRW-0023/T10"}},
                {"type": "task.accepted", "object": {"id": "T11", "kind": "task"},
                 "payload": {"task_id": "T11"}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/T12", "kind": "task", "rev": 2},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T12", "basis": {
                     "policy_id": closure_policy.LEGACY_POLICY_ID, "drawing_rev": 1,
                     "drawing_hash": "a" * 64, "dispatch_id": "D-12", "receipt_sha256": "b" * 64, "red_refs": [],
                 }}},
                # 畸形 basis（缺键）、带尾空白的畸形 task_id、非法路径片段 ".." 均不得入表
                {"type": "task.accepted", "object": {"id": "DRW-0023/T13", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T13", "basis": {"policy_id": closure_policy.LEGACY_POLICY_ID}}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/T14", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": "T14 "}},
                {"type": "task.accepted", "object": {"id": "DRW-0023/..", "kind": "task"},
                 "payload": {"drawing_id": "DRW-0023", "task_id": ".."}},
            ]
            coord_bases = closure_policy.extract_task_bases(coord_events)
            self.assertEqual(coord_bases, {
                "DRW-0023/T01": None, "DRW-0023/T02": None, "DRW-0023/T03": None, "DRW-0023/T04": None,
            })
            self.assertNotIn("DRW-0023/DRW-0023/T01", coord_bases)
            # 在仅截断到 seq 338 的视图下，DRW-0023/T01 必须被识别为已受理，而归属冲突、畸形 basis、尾空白任务与真正未受理任务均记 unaccepted（即使全绿步）
            seq338_inputs = {
                "milestone": "M8",
                "tasks": [
                    {"drawing": "DRW-0023", "task": "T01", "duplicate_step_ids": [],
                     "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]},
                    {"drawing": "DRW-0023", "task": "T05", "duplicate_step_ids": [],
                     "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]},
                    {"drawing": "DRW-0023", "task": "T13", "duplicate_step_ids": [],
                     "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]},
                    {"drawing": "DRW-0023", "task": "T14", "duplicate_step_ids": [],
                     "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]},
                    {"drawing": "DRW-0023", "task": "T98", "duplicate_step_ids": [],
                     "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]},
                ],
                "acs": [],
            }
            seq338_results = {
                "tasks": {
                    "DRW-0023/T01/C-01": {"actual_exit": 0, "output_sha256": "a" * 64, "actual_code": None},
                    "DRW-0023/T05/C-01": {"actual_exit": 0, "output_sha256": "b" * 64, "actual_code": None},
                    "DRW-0023/T13/C-01": {"actual_exit": 0, "output_sha256": "d" * 64, "actual_code": None},
                    "DRW-0023/T14/C-01": {"actual_exit": 0, "output_sha256": "e" * 64, "actual_code": None},
                    "DRW-0023/T98/C-01": {"actual_exit": 0, "output_sha256": "c" * 64, "actual_code": None},
                },
                "acs": {},
            }
            seq338_cols = closure_policy.evaluate_two_columns(
                seq338_inputs, seq338_results, task_bases=coord_bases, evaluate_l1=closure_model.l1_closure,
            )
            seq338_by_task = {row["task"]: row for row in seq338_cols["historical"]["tasks"]}
            self.assertTrue(seq338_by_task["DRW-0023/T01"]["accepted"])
            self.assertTrue(seq338_by_task["DRW-0023/T01"]["ok"])
            self.assertEqual(seq338_cols["historical"]["unaccepted_tasks"],
                             ["DRW-0023/T05", "DRW-0023/T13", "DRW-0023/T14", "DRW-0023/T98"])

            # 区分「从未受理」与「已受理但无 basis」：前者标为 unaccepted、不计历史通过
            unacc_inputs = {
                "milestone": "M1",
                "tasks": [{
                    "drawing": "DRW-0001", "task": "T04", "duplicate_step_ids": [],
                    "evidence": [
                        {"id": "C-01", "cmd": "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug", "expect_exit": 1, "expect_code": None},
                        {"id": "C-02", "cmd": "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug", "expect_exit": 0, "expect_code": None},
                    ],
                }],
                "acs": [],
            }
            unacc_results = {
                "tasks": {
                    "DRW-0001/T04/C-01": {"actual_exit": 0, "output_sha256": "a" * 64, "actual_code": None},
                    "DRW-0001/T04/C-02": {"actual_exit": 0, "output_sha256": "b" * 64, "actual_code": None},
                },
                "acs": {},
            }
            unacc_cols = closure_policy.evaluate_two_columns(
                unacc_inputs, unacc_results, task_bases={}, evaluate_l1=closure_model.l1_closure,
            )
            self.assertFalse(unacc_cols["historical"]["ok"])
            self.assertEqual(unacc_cols["historical"]["unaccepted_tasks"], ["DRW-0001/T04"])
            self.assertEqual(unacc_cols["historical"]["tasks"][0]["status"], "unaccepted")
            self.assertFalse(unacc_cols["historical"]["tasks"][0]["accepted"])
            self.assertIsNone(unacc_cols["historical"]["tasks"][0]["policy_id"])
            self.assertIsNone(unacc_cols["historical"]["tasks"][0]["ok"])
            self.assertIn("历史(未受理)=不适用", "\n".join(closure_policy.format_two_columns(unacc_cols)))

            # 黑盒收口证据回归（无执行器替换）：不相干绿步与今天的宽套件包含关系均不得让无依据任务历史通过；零用例保持原生退出码 5
            with tempfile.TemporaryDirectory() as e2e_tmp:
                eroot = Path(e2e_tmp)
                (eroot / "tests").mkdir()
                (eroot / "tests" / "__init__.py").write_text("", encoding="utf-8")
                (eroot / "tests" / "test_alpha.py").write_text(
                    "import unittest\nclass Case(unittest.TestCase):\n"
                    "    def test_bug(self): self.assertTrue(True)\n"
                    "    def test_smoke(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                (eroot / "tests" / "test_load_tests_mod.py").write_text(
                    "import unittest\nclass Case(unittest.TestCase):\n"
                    "    def test_bug(self): self.assertTrue(True)\n"
                    "    def test_smoke(self): self.assertTrue(True)\n"
                    "def load_tests(loader, tests, pattern):\n"
                    "    return unittest.TestSuite([Case('test_smoke')])\n",
                    encoding="utf-8",
                )
                (eroot / "tests" / "test_bad_bytes.py").write_text(
                    "import sys, unittest\nsys.stderr.buffer.write(b'\\xff\\xfe\\n'); sys.stderr.buffer.flush()\n"
                    "class Case(unittest.TestCase):\n"
                    "    def test_bug(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                (eroot / "tests" / "beta").mkdir()
                (eroot / "tests" / "beta" / "__init__.py").write_text("", encoding="utf-8")
                (eroot / "tests" / "beta" / "test_other.py").write_text(
                    "import unittest\nclass Other(unittest.TestCase):\n"
                    "    def test_ok(self): self.assertTrue(True)\n",
                    encoding="utf-8",
                )
                for label, r_cmd, green_cmd in (
                    ("unrelated_python_c_pass", "{python} -m unittest tests.test_alpha.Case.test_bug", "{python} -c pass"),
                    ("unrelated_beta_suite", "{python} -m unittest tests.test_alpha.Case.test_bug", "{python} -m unittest discover -s tests/beta -t ."),
                    ("filtered_out_target", "{python} -m unittest tests.test_alpha.Case.test_bug", "{python} -m unittest tests.test_alpha -k test_smoke"),
                    ("load_tests_excludes_target", "{python} -m unittest tests.test_load_tests_mod.Case.test_bug", "{python} -m unittest tests.test_load_tests_mod"),
                    ("today_wide_suite_without_basis", "{python} -m unittest tests.test_alpha.Case.test_bug", "{python} -m unittest tests.test_alpha"),
                    ("today_discover_without_basis", "{python} -m unittest tests.test_alpha.Case.test_bug", "{python} -m unittest discover -s tests -t ."),
                ):
                    with self.subTest(blackbox_no_pass=label):
                        case_inputs = {
                            "milestone": "M1",
                            "tasks": [{
                                "drawing": "DRW-0001", "task": "T05", "duplicate_step_ids": [],
                                "evidence": [
                                    {"id": "C-01", "cmd": r_cmd, "expect_exit": 1, "expect_code": None},
                                    {"id": "C-02", "cmd": green_cmd, "expect_exit": 0, "expect_code": None},
                                ],
                            }],
                            "acs": [],
                        }
                        case_results = closure._run_evidence(case_inputs, eroot)
                        self.assertEqual(case_results["tasks"]["DRW-0001/T05/C-01"]["actual_exit"], 0)
                        self.assertEqual(case_results["tasks"]["DRW-0001/T05/C-02"]["actual_exit"], 0)
                        case_cols = closure_policy.evaluate_two_columns(
                            case_inputs, case_results, task_bases={"DRW-0001/T05": None}, evaluate_l1=closure_model.l1_closure,
                        )
                        self.assertFalse(case_cols["historical"]["ok"])
                        self.assertFalse(case_cols["current"]["ok"])
                        self.assertEqual(case_cols["historical"]["red_control_flipped"], [])

                # 非 UTF-8 stderr 字节走原生 -m unittest 不中断收口
                bad_bytes_res = closure._run_evidence({
                    "milestone": "M1",
                    "tasks": [{"drawing": "DRW-0001", "task": "T07", "duplicate_step_ids": [], "evidence": [
                        {"id": "C-01", "cmd": "{python} -m unittest tests.test_bad_bytes.Case.test_bug", "expect_exit": 0, "expect_code": None},
                    ]}],
                    "acs": [],
                }, eroot)
                self.assertEqual(bad_bytes_res["tasks"]["DRW-0001/T07/C-01"]["actual_exit"], 0)

                # 黑盒零用例回归：零用例发现保持 CPython 3.12 原生退出码 5，不得被包装成绿，两栏均报缺口
                zero_inputs = {
                    "milestone": "M1",
                    "tasks": [{
                        "drawing": "DRW-0001", "task": "T06", "duplicate_step_ids": [],
                        "evidence": [{"id": "C-01", "cmd": "{python} -m unittest discover -s tests/beta -p never_matches_*.py -t .", "expect_exit": 0, "expect_code": None}],
                    }],
                    "acs": [],
                }
                zero_results = closure._run_evidence(zero_inputs, eroot)
                self.assertEqual(zero_results["tasks"]["DRW-0001/T06/C-01"]["actual_exit"], 5)
                zero_cols = closure_policy.evaluate_two_columns(
                    zero_inputs, zero_results, task_bases={"DRW-0001/T06": None}, evaluate_l1=closure_model.l1_closure,
                )
                self.assertFalse(zero_cols["historical"]["ok"])
                self.assertFalse(zero_cols["current"]["ok"])

                # 跨版升版回归：旧 rev1 的 legacy@1 受理依据不得为新 rev2（同 ID C-01 改命令/哈希变化）背书
                with tempfile.TemporaryDirectory() as rev2_tmp:
                    r2root, rev1_block = _build_two_column_root(Path(rev2_tmp))
                    rev2_block = copy.deepcopy(rev1_block)
                    rev2_block["revision"] = 2
                    for tnode in rev2_block["tasks"]:
                        if tnode["task_id"] == "T03":
                            tnode["steps"][0]["run"]["cmd"] = "{python} -c print(1)"
                    _write_fence(r2root / "drawings" / "DRW-0001.md", "codist-drawing", rev2_block)
                    _write_json(r2root / "drawings" / "REGISTRY.json", {
                        "schema": "codist/drawing-registry@1",
                        "entries": [{"drawing_id": "DRW-0001", "revision": 2, "path": "drawings/DRW-0001.md",
                                     "drawing_hash": drawing_hash(rev2_block)}],
                    })
                    r2data = closure._collect_fixed(
                        r2root, r2root, ledger_store.Ledger(r2root).verified_events(), "M1",
                        today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT,
                    )
                    r2_hist = {row["task"]: row for row in r2data["policy_columns"]["historical"]["tasks"]}
                    r2_curr = {row["task"]: row for row in r2data["policy_columns"]["current"]["tasks"]}
                    self.assertFalse(r2_hist["DRW-0001/T03"]["ok"])
                    self.assertFalse(r2_curr["DRW-0001/T03"]["ok"])
                    self.assertFalse(r2data["policy_columns"]["historical"]["ok"])

            # 单有 red_refs / 缺受理依据字段 / 策略非 legacy@1 / 未命中 red_refs / 红步受损均按 fail-closed 拒放行，不授予已配对
            dhash_fc = drawing_hash(block)
            valid_legacy_basis = closure_policy.build_acceptance_basis(
                drawing_rev=1, drawing_hash=dhash_fc, dispatch_id="D-FC", receipt_sha256="d" * 64,
                red_refs=["C-01"], policy_id=closure_policy.LEGACY_POLICY_ID,
            )
            # 不经提取器直调 evaluate_two_columns：缺键依据（含缺 policy_id 与非 dict，即使任务纯绿）报 E_LEDGER_SCHEMA；直调 evaluate_red_flip 同样报缺口
            for bad_direct_basis in (
                {"policy_id": closure_policy.LEGACY_POLICY_ID},
                {"policy_id": closure_policy.LEGACY_POLICY_ID, "red_refs": ["C-01"]},
                {"red_refs": ["C-01"]},
                "not-a-dict",
            ):
                with self.subTest(direct_malformed_basis=bad_direct_basis):
                    with self.assertRaises(closure_policy.PolicyError) as bad_b_err:
                        closure_policy.evaluate_two_columns(
                            {"milestone": "M8", "tasks": [{"drawing": "DRW-0023", "task": "T13", "duplicate_step_ids": [],
                                                           "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}]}], "acs": []},
                            {"tasks": {"DRW-0023/T13/C-01": {"actual_exit": 0}}, "acs": {}},
                            task_bases={"DRW-0023/T13": bad_direct_basis}, evaluate_l1=closure_model.l1_closure,
                        )
                    self.assertEqual(bad_b_err.exception.code, "E_LEDGER_SCHEMA")
                    direct_bad_flip = closure_policy.evaluate_red_flip(
                        closure_policy.LEGACY_POLICY_ID,
                        {"id": "C-01", "cmd": "{python} -m unittest tests.test_alpha.Case.test_bug", "expect_exit": 1, "expect_code": None},
                        [{"id": "C-01", "cmd": "{python} -m unittest tests.test_alpha.Case.test_bug", "expect_exit": 1, "expect_code": None}],
                        subject="DRW-0001/T05/C-01", actual=0, basis=bad_direct_basis,
                        task_results={"DRW-0001/T05/C-01": {"actual_exit": 0}}, drawing_rev=1, drawing_hash=dhash_fc,
                    )
                    self.assertTrue(direct_bad_flip["gap"])
            for label, fc_basis, c1_extra in (
                ("current_policy_basis_cannot_use_legacy", {**valid_legacy_basis, "policy_id": closure_policy.CURRENT_POLICY_ID}, {}),
                ("red_ref_not_listed", {**valid_legacy_basis, "red_refs": ["C-99"]}, {}),
                ("wrong_drawing_hash", {**valid_legacy_basis, "drawing_hash": "e" * 64}, {}),
                ("compromised_red_probe", valid_legacy_basis, {"assertions_compromised": True}),
            ):
                with self.subTest(fail_closed=label):
                    fc_cols = closure_policy.evaluate_two_columns(
                        {"milestone": "M1", "tasks": [{"drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash_fc,
                                                       "task": "T05", "duplicate_step_ids": [], "evidence": [
                            {"id": "C-01", "cmd": "{python} -m unittest tests.test_alpha.Case.test_bug", "expect_exit": 1, "expect_code": None},
                            {"id": "C-02", "cmd": "{python} -m unittest tests.test_alpha", "expect_exit": 0, "expect_code": None},
                        ]}], "acs": []},
                        {"tasks": {"DRW-0001/T05/C-01": {"actual_exit": 0, **c1_extra}, "DRW-0001/T05/C-02": {"actual_exit": 0}}, "acs": {}},
                        task_bases={"DRW-0001/T05": fc_basis}, evaluate_l1=closure_model.l1_closure,
                    )
                    self.assertFalse(fc_cols["historical"]["ok"])
                    self.assertFalse(fc_cols["current"]["ok"])
                    self.assertEqual(fc_cols["historical"]["red_control_flipped"], [])

            # 同命令红绿对中红步受损或绿步受损时，两栏均不得授予 red_control_flipped；直接调用 evaluate_red_flip 缺执行记录一律报缺口
            same_cmd_ev = [
                {"id": "C-01", "cmd": "{python} -m unittest tests.test_alpha.Case.test_bug", "expect_exit": 1, "expect_code": None},
                {"id": "C-02", "cmd": "{python} -m unittest tests.test_alpha.Case.test_bug", "expect_exit": 0, "expect_code": None},
            ]
            for label, t_res in (
                ("compromised_red_same_cmd", {"DRW-0001/T05/C-01": {"actual_exit": 0, "assertions_compromised": True},
                                              "DRW-0001/T05/C-02": {"actual_exit": 0}}),
                ("compromised_green_same_cmd", {"DRW-0001/T05/C-01": {"actual_exit": 0},
                                                "DRW-0001/T05/C-02": {"actual_exit": 0, "assertions_compromised": True}}),
            ):
                with self.subTest(same_cmd_compromised=label):
                    sc_cols = closure_policy.evaluate_two_columns(
                        {"milestone": "M1", "tasks": [{"drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash_fc,
                                                       "task": "T05", "duplicate_step_ids": [], "evidence": same_cmd_ev}], "acs": []},
                        {"tasks": t_res, "acs": {}},
                        task_bases={"DRW-0001/T05": valid_legacy_basis}, evaluate_l1=closure_model.l1_closure,
                    )
                    self.assertFalse(sc_cols["historical"]["ok"])
                    self.assertFalse(sc_cols["current"]["ok"])
                    self.assertEqual(sc_cols["historical"]["red_control_flipped"], [])
                    self.assertEqual(sc_cols["current"]["red_control_flipped"], [])
            for missing_res in (None, {}):
                direct_hist = closure_policy.evaluate_red_flip(
                    closure_policy.LEGACY_POLICY_ID, same_cmd_ev[0], [same_cmd_ev[0]],
                    subject="DRW-0001/T05/C-01", actual=0, basis=valid_legacy_basis,
                    task_results=missing_res, drawing_rev=1, drawing_hash=dhash_fc,
                )
                self.assertTrue(direct_hist["gap"])
                self.assertNotIn("historical_basis", direct_hist)
                direct_pair = closure_policy.evaluate_red_flip(
                    closure_policy.CURRENT_POLICY_ID, same_cmd_ev[0], same_cmd_ev,
                    subject="DRW-0001/T05/C-01", actual=0, basis=valid_legacy_basis,
                    task_results=missing_res, drawing_rev=1, drawing_hash=dhash_fc,
                )
                self.assertTrue(direct_pair["gap"])

            # 严格模式下 E_AC_UNREACHABLE 同步纳入主结果与策略两栏，不出现主报告阻断而当前栏通过的矛盾
            with tempfile.TemporaryDirectory() as strict_tmp:
                sroot, _ = _build_two_column_root(Path(strict_tmp))
                (sroot / "src").mkdir()
                _write_fence(sroot / "prd" / "PRD-0001.md", "codist-prd", {
                    "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "严格模式夹具",
                    "requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
                    "acceptance": [{"ac_id": "AC-01", "verify": {
                        "kind": "command", "cmd": "{python} -m unittest tests.missing_mod", "expect_exit": 1,
                    }}],
                })
                sdata = closure._collect_fixed(
                    sroot, sroot, ledger_store.Ledger(sroot).verified_events(), "M1",
                    today=FIXED_DAY, strict=True, now=None, check_at=FIXED_AT,
                )
                self.assertTrue(any(g.get("code") == "E_AC_UNREACHABLE" for g in sdata["gaps"]))
                self.assertFalse(sdata["policy_columns"]["historical"]["ok"])
                self.assertFalse(sdata["policy_columns"]["current"]["ok"])
                self.assertTrue(any(g.get("code") == "E_AC_UNREACHABLE" for g in sdata["policy_columns"]["historical"]["gaps"]))
                self.assertTrue(any(g.get("code") == "E_AC_UNREACHABLE" for g in sdata["policy_columns"]["current"]["gaps"]))

            # 唯一 L1 权威（无第二份回退实现）：AC 失败时两栏均暴露缺口，缺 evaluate_l1 拒绝
            ac_fail_inputs = {
                "milestone": "M1",
                "tasks": [{
                    "drawing": "DRW-0001", "task": "T06", "duplicate_step_ids": [],
                    "evidence": [{"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None}],
                }],
                "acs": [{"ac_id": "AC-99", "kind": "command", "cmd": "{python} -c pass", "expect_exit": 0, "deferred": False}],
            }
            ac_fail_results = {
                "tasks": {"DRW-0001/T06/C-01": {"actual_exit": 0, "output_sha256": "a" * 64, "actual_code": None}},
                "acs": {"AC-99": {"actual_exit": 1, "output_sha256": "b" * 64, "actual_code": None}},
            }
            ac_cols = closure_policy.evaluate_two_columns(
                ac_fail_inputs, ac_fail_results, task_bases={"DRW-0001/T06": None}, evaluate_l1=closure_model.l1_closure,
            )
            self.assertFalse(ac_cols["historical"]["ok"])
            self.assertFalse(ac_cols["current"]["ok"])
            with self.assertRaises(TypeError):
                closure_policy.evaluate_two_columns(ac_fail_inputs, ac_fail_results)  # type: ignore[call-arg]

            # 声明 expect_code 的永久负例翻绿在两栏均被拒（即使同时存在同命令绿步或匹配的 legacy@1 受理依据）
            neg_inputs = {
                "milestone": "M1",
                "tasks": [{
                    "drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash_fc,
                    "task": "T99", "duplicate_step_ids": [],
                    "evidence": [
                        {"id": "C-01", "cmd": "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug",
                         "expect_exit": 2, "expect_code": "E_FIELD_OUT_OF_RANGE"},
                        {"id": "C-02", "cmd": "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug",
                         "expect_exit": 0, "expect_code": None},
                    ],
                }],
                "acs": [],
            }
            neg_results = {
                "tasks": {
                    "DRW-0001/T99/C-01": {"actual_exit": 0, "output_sha256": "a" * 64, "actual_code": None},
                    "DRW-0001/T99/C-02": {"actual_exit": 0, "output_sha256": "b" * 64, "actual_code": None},
                },
                "acs": {},
            }
            for neg_basis in (None, valid_legacy_basis):
                neg_cols = closure_policy.evaluate_two_columns(
                    neg_inputs, neg_results, task_bases={"DRW-0001/T99": neg_basis}, evaluate_l1=closure_model.l1_closure,
                )
                self.assertFalse(neg_cols["historical"]["ok"])
                self.assertFalse(neg_cols["current"]["ok"])

            # 未知 policy_id 按 fail-closed 报 E_FIELD_OUT_OF_RANGE，不得静默降级
            for bad_policy in ("unknown@99", "", 123, None):
                with self.subTest(bad_policy=bad_policy):
                    with self.assertRaises(closure_policy.PolicyError) as p_err:
                        closure_policy.resolve_policy(bad_policy)
                    self.assertEqual(p_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                    with self.assertRaises(closure_policy.PolicyError) as t_err:
                        closure_policy.evaluate_two_columns(
                            neg_inputs, neg_results,
                            task_bases={"DRW-0001/T99": {"policy_id": bad_policy}},
                            evaluate_l1=closure_model.l1_closure,
                        )
                    self.assertEqual(t_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                    with self.assertRaises(closure_policy.PolicyError) as l_err:
                        closure_model.l1_closure(neg_inputs, neg_results, policy_id=bad_policy)  # type: ignore[arg-type]
                    self.assertEqual(l_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                    with self.assertRaises(closure_policy.PolicyError) as empty_err:
                        closure_model.l1_closure({"milestone": "M1", "tasks": [], "acs": []}, {}, policy_id=bad_policy)  # type: ignore[arg-type]
                    self.assertEqual(empty_err.exception.code, "E_FIELD_OUT_OF_RANGE")
                    with self.assertRaises(closure_policy.PolicyError) as tp_err:
                        closure_model.l1_closure({"milestone": "M1", "tasks": [], "acs": []}, {}, task_policies={"DRW-0001/T01": bad_policy})  # type: ignore[dict-item]
                    self.assertEqual(tp_err.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_pairing_unit(self) -> None:
        """AC-221/c3：红绿配对键 = 已钉版本/哈希 + 完整任务坐标 + 同窄断言 + 已核验修前红收据 + 干净修后绿，单次消费。"""
        narrow_cmd = "{python} -m unittest tests.test_pair_mod.PairCase.test_target"
        other_narrow = "{python} -m unittest tests.test_pair_mod.PairCase.test_second"
        dhash = "1" * 64
        rsha = "2" * 64
        osha = "3" * 64
        basis = closure_policy.build_acceptance_basis(
            drawing_rev=1, drawing_hash=dhash, dispatch_id="D-P1", receipt_sha256=rsha,
            red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID,
        )
        task_base = {
            "drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash,
            "schema": "codist/drawing@7", "task": "T01", "duplicate_step_ids": [],
            "evidence": [
                {"id": "C-01", "cmd": narrow_cmd, "expect_exit": 1, "expect_code": None, "intent": "red"},
                {"id": "C-02", "cmd": narrow_cmd, "expect_exit": 0, "expect_code": None, "intent": "green"},
            ],
        }
        red_rec = gate_pairing.red_evidence_record(
            task=task_base, item=task_base["evidence"][0], dispatch_id="D-P1",
            receipt_sha256=rsha, actual_exit=1, output_sha256=osha,
            evidence_path="dispatch/DRW-0001/T01/run/C-01-red.out", before_impl=True, verified=True,
        )
        ok_results = {
            "tasks": {
                "DRW-0001/T01/C-01": {"actual_exit": 0, "output_sha256": "4" * 64, "actual_code": None},
                "DRW-0001/T01/C-02": {"actual_exit": 0, "output_sha256": "5" * 64, "actual_code": None},
            },
            "red_evidence": {"DRW-0001/T01/C-01": red_rec},
            "acs": {},
        }

        # 1) 正例：同任务同窄断言 + 修前红收据 + 互补 intent=red/green → 配对通过
        direct = gate_pairing.pair_red_green(
            task_base["evidence"][0], task_base["evidence"], task=task_base,
            subject="DRW-0001/T01/C-01", actual=0, basis=basis,
            task_results=ok_results["tasks"], red_evidence=ok_results["red_evidence"],
        )
        self.assertFalse(direct["gap"], direct)
        self.assertTrue(direct["red_control_flipped"])
        self.assertEqual(direct["pair_id"], "C-02")
        self.assertEqual(direct["pairing_key"], ["DRW-0001", 1, dhash, "DRW-0001/T01", "unittest:tests.test_pair_mod.PairCase.test_target"])
        self.assertEqual(direct["red_evidence_sha256"], osha)

        l1_ok = closure_model.l1_closure(
            {"milestone": "M1", "tasks": [task_base], "acs": []}, ok_results, task_bases={"DRW-0001/T01": basis},
        )
        self.assertFalse(any(f.get("gap") for f in l1_ok), l1_ok)
        self.assertEqual([f["pair_id"] for f in l1_ok if f.get("red_control_flipped")], ["C-02"])

        # 2) 反例：宽套件/模块/类/discover/多目标/过滤器/整测试文件/-c 包装 suite（即使红绿命令逐字相同）全部拒绝
        wide_cmds = (
            ("module_only", "{python} -m unittest tests.test_pair_mod"),
            ("nested_module", "{python} -m unittest tests.pkg.test_pair_mod"),
            ("class_only", "{python} -m unittest tests.test_pair_mod.PairCase"),
            ("discover", "{python} -m unittest discover -s tests -t ."),
            ("bare_unittest", "{python} -m unittest"),
            ("multi_target", f"{narrow_cmd} tests.test_pair_mod.PairCase.test_second"),
            ("k_filter", f"{narrow_cmd} -k test_target"),
            ("p_filter", f"{narrow_cmd} -p test_*.py"),
            ("test_file", "{python} -m unittest tests/test_pair_mod.py"),
            ("direct_test_script", "{python} tests/test_pair_mod.py"),
            ("attached_m_unittest", "{python} -munittest tests.test_pair_mod"),
            ("c_suite_wrapper", "{python} -c 'import unittest; unittest.main()'"),
            ("attached_c_suite_wrapper", "{python} -c'import unittest; unittest.main()'"),
            ("shell_chain", f"{narrow_cmd} && true"),
        )
        for label, wide in wide_cmds:
            with self.subTest(wide_rejected=label):
                self.assertIsNone(gate_pairing.narrow_assertion_key(wide))
                wt = copy.deepcopy(task_base)
                wt["evidence"][0]["cmd"] = wide
                wt["evidence"][1]["cmd"] = wide
                wrec = {**red_rec, "cmd": wide}
                wf = closure_model.l1_closure(
                    {"milestone": "M1", "tasks": [wt], "acs": []},
                    {**ok_results, "red_evidence": {"DRW-0001/T01/C-01": wrec}},
                    task_bases={"DRW-0001/T01": basis},
                )
                self.assertTrue(any(f.get("gap") and f.get("code") == "E_MILESTONE_NOT_READY" for f in wf), wf)

        # 3) 反例：模块包含冒充配对（红=精确方法，绿=同模块/同类）→ 报 E_MILESTONE_NOT_READY
        for g_label, g_cmd in (
            ("module_green", "{python} -m unittest tests.test_pair_mod"),
            ("class_green", "{python} -m unittest tests.test_pair_mod.PairCase"),
            ("other_method_green", other_narrow),
        ):
            with self.subTest(inclusion_rejected=g_label):
                mt = copy.deepcopy(task_base)
                mt["evidence"][1]["cmd"] = g_cmd
                mf = closure_model.l1_closure(
                    {"milestone": "M1", "tasks": [mt], "acs": []}, ok_results, task_bases={"DRW-0001/T01": basis},
                )
                self.assertTrue(any(f.get("gap") and f.get("code") == "E_MILESTONE_NOT_READY" for f in mf), mf)

        # 4) 反例：修前红收据缺失/伪造/时间倒挂/仅靠 red_refs 均被拒（不能拿修后复跑倒推修前失败）
        for label, bad_red in (
            ("missing_receipt_only_red_refs", {}),
            ("unverified_receipt", {"DRW-0001/T01/C-01": {**red_rec, "verified": False}}),
            ("after_impl_not_before", {"DRW-0001/T01/C-01": {**red_rec, "before_impl": False}}),
            ("zero_actual_exit_in_receipt", {"DRW-0001/T01/C-01": {**red_rec, "actual_exit": 0}}),
            ("wrong_rev_in_receipt", {"DRW-0001/T01/C-01": {**red_rec, "drawing_rev": 2}}),
            ("wrong_hash_in_receipt", {"DRW-0001/T01/C-01": {**red_rec, "drawing_hash": "9" * 64}}),
            ("wrong_task_in_receipt", {"DRW-0001/T01/C-01": {**red_rec, "task": "DRW-0001/T02"}}),
            ("wrong_dispatch_vs_basis", {"DRW-0001/T01/C-01": {**red_rec, "dispatch_id": "D-OLD"}}),
            ("wrong_receipt_sha_vs_basis", {"DRW-0001/T01/C-01": {**red_rec, "receipt_sha256": "8" * 64}}),
        ):
            with self.subTest(bad_red_evidence=label):
                rf = closure_model.l1_closure(
                    {"milestone": "M1", "tasks": [task_base], "acs": []},
                    {**ok_results, "red_evidence": bad_red},
                    task_bases={"DRW-0001/T01": basis},
                )
                self.assertTrue(any(f.get("gap") and f.get("code") == "E_MILESTONE_NOT_READY" for f in rf), rf)

        # 5) 反例：跨任务配对（红在 T01、同断言绿在 T02）→ 拒
        t1_only_red = copy.deepcopy(task_base)
        t1_only_red["evidence"] = [t1_only_red["evidence"][0]]
        t2_only_green = {
            "drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash,
            "schema": "codist/drawing@7", "task": "T02", "duplicate_step_ids": [],
            "evidence": [{"id": "C-02", "cmd": narrow_cmd, "expect_exit": 0, "expect_code": None, "intent": "green"}],
        }
        cross_f = closure_model.l1_closure(
            {"milestone": "M1", "tasks": [t1_only_red, t2_only_green], "acs": []},
            {"tasks": {
                "DRW-0001/T01/C-01": {"actual_exit": 0, "output_sha256": "4" * 64},
                "DRW-0001/T02/C-02": {"actual_exit": 0, "output_sha256": "5" * 64},
            }, "red_evidence": {"DRW-0001/T01/C-01": red_rec}, "acs": {}},
            task_bases={"DRW-0001/T01": basis},
        )
        self.assertTrue(any(f.get("gap") and f.get("subject") == "DRW-0001/T01/C-01" for f in cross_f), cross_f)

        # 6) 反例：intent 互补角色缺失或错位；带 expect_code 永久负例不得翻绿；受损/跳过/隔离失败绿步拒
        for label, mutate_task, mutate_res in (
            ("missing_red_intent", lambda t: t["evidence"][0].__setitem__("intent", None), lambda r: None),
            ("missing_green_intent", lambda t: t["evidence"][1].__setitem__("intent", None), lambda r: None),
            ("green_marked_red", lambda t: t["evidence"][1].__setitem__("intent", "red"), lambda r: None),
            ("expect_code_permanent_neg", lambda t: t["evidence"][0].__setitem__("expect_code", "E_FIELD_OUT_OF_RANGE"), lambda r: None),
            ("green_self_skipped", lambda t: None, lambda r: r["tasks"]["DRW-0001/T01/C-02"].__setitem__("self_skipped", True)),
            ("green_isolation_violation", lambda t: None, lambda r: r["tasks"]["DRW-0001/T01/C-02"].__setitem__("isolation_violation", True)),
            ("green_compromised", lambda t: None, lambda r: r["tasks"]["DRW-0001/T01/C-02"].__setitem__("assertions_compromised", True)),
            ("green_missing_digest", lambda t: None, lambda r: r["tasks"]["DRW-0001/T01/C-02"].__setitem__("output_sha256", None)),
        ):
            with self.subTest(role_or_green=label):
                t_copy, r_copy = copy.deepcopy(task_base), copy.deepcopy(ok_results)
                mutate_task(t_copy)
                mutate_res(r_copy)
                bf = closure_model.l1_closure(
                    {"milestone": "M1", "tasks": [t_copy], "acs": []}, r_copy, task_bases={"DRW-0001/T01": basis},
                )
                self.assertTrue(any(f.get("gap") and f.get("code") == "E_MILESTONE_NOT_READY" for f in bf), bf)
                self.assertFalse(any(f.get("red_control_flipped") for f in bf), bf)

        # 7) 反例：同一修前红证据不得被多次消费；同一绿步骤不得被多次消费
        dup_red_task = copy.deepcopy(task_base)
        dup_red_task["evidence"].extend([
            {"id": "C-03", "cmd": narrow_cmd, "expect_exit": 1, "expect_code": None, "intent": "red"},
            {"id": "C-04", "cmd": narrow_cmd, "expect_exit": 0, "expect_code": None, "intent": "green"},
        ])
        dup_basis = closure_policy.build_acceptance_basis(
            drawing_rev=1, drawing_hash=dhash, dispatch_id="D-P1", receipt_sha256=rsha,
            red_refs=["C-01", "C-03"], policy_id=closure_policy.CURRENT_POLICY_ID,
        )
        dup_res = {
            "tasks": {
                "DRW-0001/T01/C-01": {"actual_exit": 0, "output_sha256": "4" * 64},
                "DRW-0001/T01/C-02": {"actual_exit": 0, "output_sha256": "5" * 64},
                "DRW-0001/T01/C-03": {"actual_exit": 0, "output_sha256": "4" * 64},
                "DRW-0001/T01/C-04": {"actual_exit": 0, "output_sha256": "5" * 64},
            },
            "red_evidence": {
                "DRW-0001/T01/C-01": red_rec,
                # 指向同一份 evidence_path + output_sha256 + dispatch_id 的重复消费
                "DRW-0001/T01/C-03": {**red_rec, "gate_id": "C-03"},
            },
            "acs": {},
        }
        dup_f = closure_model.l1_closure(
            {"milestone": "M1", "tasks": [dup_red_task], "acs": []}, dup_res, task_bases={"DRW-0001/T01": dup_basis},
        )
        self.assertEqual([f["subject"] for f in dup_f if f.get("red_control_flipped")], ["DRW-0001/T01/C-01"])
        self.assertEqual([f["subject"] for f in dup_f if f.get("gap")], ["DRW-0001/T01/C-03"])

        # 两份独立红证据试图共用唯一绿步骤 C-02 → 第二步必须报缺口
        one_green_task = copy.deepcopy(task_base)
        one_green_task["evidence"].append({"id": "C-03", "cmd": narrow_cmd, "expect_exit": 1, "expect_code": None, "intent": "red"})
        one_green_res = {
            **dup_res,
            "red_evidence": {
                "DRW-0001/T01/C-01": red_rec,
                "DRW-0001/T01/C-03": {**red_rec, "gate_id": "C-03", "evidence_path": "dispatch/DRW-0001/T01/run/C-03-red.out", "output_sha256": "7" * 64},
            },
        }
        og_f = closure_model.l1_closure(
            {"milestone": "M1", "tasks": [one_green_task], "acs": []}, one_green_res, task_bases={"DRW-0001/T01": dup_basis},
        )
        self.assertEqual([f["subject"] for f in og_f if f.get("red_control_flipped")], ["DRW-0001/T01/C-01"])
        self.assertEqual([f["subject"] for f in og_f if f.get("gap")], ["DRW-0001/T01/C-03"])

        # 8) 端到端接线：closure._l1_inputs 显式带上 intent，且 closure._collect_fixed 走真实 worker_receipt._verify_red_evidence
        with tempfile.TemporaryDirectory() as tmp:
            e2e_root, e2e_block = _build_two_column_root(Path(tmp))
            e2e_prd = json.loads((e2e_root / "prd" / "PRD-0001.md").read_text(encoding="utf-8").split("```codist-prd\n", 1)[1].split("\n```", 1)[0])
            l1_in = closure._l1_inputs(e2e_root, "M1", e2e_prd, [e2e_block], {}, ["REQ-01"], today=FIXED_DAY)
            t1_in = next(t for t in l1_in["tasks"] if t["task"] == "T01")
            self.assertEqual([ev["intent"] for ev in t1_in["evidence"]], ["red", "green"])
            # 破坏 T02 红证据时间先后（晚于实现）→ 当前栏 T02 立刻报缺口
            _seed_red_receipt(
                e2e_root, "DRW-0001/T02", "C-01",
                "{python} -m unittest tests.test_demo_mod.DemoCase.test_exact",
                dispatch_id="D-T02", before_impl=False,
            )
            bad_time_data = closure._collect_fixed(
                e2e_root, e2e_root, ledger_store.Ledger(e2e_root).verified_events(), "M1",
                today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT,
            )
            curr_by = {row["task"]: row for row in bad_time_data["policy_columns"]["current"]["tasks"]}
            self.assertFalse(curr_by["DRW-0001/T02"]["ok"])

    def test_negative_blocks_at_authoring(self) -> None:
        """AC-221/c4：@7 新候选在 drawing check --stage list/full 阻断两类坏负例（E_STEP_INTENT），不追溯打红已注册图与 @6 老图。"""
        narrow_probe = "{python} -m unittest tests.test_demo.DemoCase.test_bug"
        narrow_neg = "{python} -m unittest tests.test_demo.DemoCase.test_rejects_bad"
        prd = {
            "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "A4 夹具 PRD",
            "requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
            "acceptance": [{"ac_id": "AC-01", "verify": {"kind": "manual", "steps": ["人工核对"]}}],
        }
        prd_ref = {"id": "PRD-0001", "rev": 1, "hash": "0" * 64}

        def make_v7_block() -> dict:
            return {
                "schema": "codist/drawing@7", "drawing_id": "DRW-9100", "revision": 1,
                "title": "A4 编写期负例阻断夹具", "milestone": "M10B", "prd": copy.deepcopy(prd_ref),
                "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "entry": "T01",
                "architecture": {
                    "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": "0" * 64},
                    "layers": [{"id": "domain", "may_depend_on": [], "must_not_depend_on": []}],
                    "modules": [{"id": "demo", "layer": "domain", "path_prefix": "src/codist/demo.py",
                                 "responsibility": "run", "change_reason": "fixture"}],
                    "forbidden_edges": [], "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
                    "entrypoints": [
                        {
                            "id": "EP-01", "kind": "test", "created_by": "T01",
                            "invoke": narrow_probe, "auth": "none", "limits": {"timeout_s": 30},
                            "resolution_by": [], "e2e": {"cmd": narrow_probe, "expect_exit": 0},
                        },
                        {
                            "id": "EP-02", "kind": "test", "created_by": "T01",
                            "invoke": narrow_neg, "auth": "none", "limits": {"timeout_s": 30},
                            "resolution_by": [], "e2e": {"cmd": narrow_neg, "expect_exit": 0},
                        },
                    ],
                    "wiring": [{
                        "id": "W-01", "from": "entrypoint:EP-01", "to": "demo#run",
                        "e2e": {"cmd": narrow_probe, "expect_exit": 0},
                        "negative": {"cmd": narrow_neg, "expect_exit": 0, "error_code": "E_STEP_INTENT"},
                        "negative_case": "单测断言坏负例在编写期报 E_STEP_INTENT。",
                    }],
                },
                "tasks": [{
                    "task_id": "T01", "title": "合法红绿配对 + 永久负例", "kind": "build",
                    "depends_on": [], "prerequisite": ["prd_registered(PRD-0001,1)"],
                    "steps": [
                        {"n": 1, "intent": "red", "do": "先运行红探针复现缺陷",
                         "expect": "EP-01 demo#run test_bug 修前失败报 AssertionError",
                         "run": {"id": "C-01", "cmd": narrow_probe, "expect_exit": 1}},
                        {"n": 2, "intent": "green", "do": "修完复跑同窄断言",
                         "expect": "EP-01 demo#run test_bug 修后退出 0",
                         "run": {"id": "C-02", "cmd": narrow_probe, "expect_exit": 0}},
                        {"n": 3, "intent": "red", "do": "验证带 expect_code 的永久负例",
                         "expect": "EP-02 test_rejects_bad 永久返回 E_FIELD_OUT_OF_RANGE assert",
                         "run": {"id": "C-03", "cmd": narrow_neg, "expect_exit": 2, "expect_code": "E_FIELD_OUT_OF_RANGE"}},
                    ],
                    "done_when": {"evidence": ["C-01", "C-02", "C-03"], "fail": ["红步必须配对"]},
                    "deliverables": [{"id": "D-01", "kind": "api", "name": "demo.run", "shape": "run() -> int",
                                      "req_refs": ["REQ-01"], "infrastructure": {"owner": "T01", "reason": "fixture"}}],
                    "expected": [{"id": "X-01", "kind": "machine", "run": "C-02", "assert": "通过"}],
                    "must_not": ["不写外部状态"],
                    "traces": {"prd": copy.deepcopy(prd_ref), "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                    "touches": [], "declarations": {"authority_of": ["demo#run"]},
                }],
                "forbidden": [".git/**"],
            }

        def intent_findings(block: dict, *, stage: str = "list", events=None, entries=None) -> list[dict[str, str]]:
            with tempfile.TemporaryDirectory() as tmp:
                findings = drawing.validate_machine(
                    block, stage=stage, prd_block=prd, ledger_events=events,
                    registry_entries=entries, root=tmp, strict=False, today=FIXED_DAY,
                )
            return [f for f in findings if f.get("code") == "E_STEP_INTENT"]

        # 1) 合法同断言红绿配对 + 永久负例（expect_code）+ 窄 unittest/CLI wiring 负例 → 放行（零 E_STEP_INTENT）
        good = make_v7_block()
        for stage in ("list", "full"):
            self.assertEqual(intent_findings(good, stage=stage), [], stage)
        good_cli_neg = make_v7_block()
        good_cli_neg["architecture"]["wiring"][0]["negative"] = {
            "cmd": "{python} -m codist.drawing check bad.md", "expect_exit": 2, "error_code": "E_STEP_INTENT",
        }
        self.assertEqual(intent_findings(good_cli_neg, stage="list"), [])

        # 2) 类①：孤立 intent=red、宽套件红探针、仅靠宽套件冒充绿步、绿步未入 done_when.evidence、两红共用一绿、跨任务配对 → 全部 E_STEP_INTENT
        orphan = make_v7_block()
        orphan["tasks"][0]["steps"] = [orphan["tasks"][0]["steps"][0]]
        orphan["tasks"][0]["done_when"]["evidence"] = ["C-01"]

        wide_red = make_v7_block()
        wide_red["tasks"][0]["steps"][0]["run"]["cmd"] = "{python} -m unittest tests.test_demo"
        wide_red["tasks"][0]["steps"][1]["run"]["cmd"] = "{python} -m unittest tests.test_demo"

        wide_green_only = make_v7_block()
        wide_green_only["tasks"][0]["steps"][1]["run"]["cmd"] = "{python} -m unittest tests.test_demo"

        green_not_in_done = make_v7_block()
        green_not_in_done["tasks"][0]["done_when"]["evidence"] = ["C-01"]

        two_reds_one_green = make_v7_block()
        two_reds_one_green["tasks"][0]["steps"].append({
            "n": 4, "intent": "red", "do": "第二条红步试图复用同一绿步",
            "expect": "EP-01 demo#run test_bug 修前失败 AssertionError",
            "run": {"id": "C-04", "cmd": narrow_probe, "expect_exit": 1},
        })
        two_reds_one_green["tasks"][0]["done_when"]["evidence"].append("C-04")

        cross_task = make_v7_block()
        cross_task["tasks"][0]["steps"] = [cross_task["tasks"][0]["steps"][0]]
        cross_task["tasks"][0]["done_when"]["evidence"] = ["C-01"]
        t2 = copy.deepcopy(make_v7_block()["tasks"][0])
        t2.update(task_id="T02", depends_on=["T01"], steps=[make_v7_block()["tasks"][0]["steps"][1]],
                  done_when={"evidence": ["C-02"], "fail": ["跨任务不算"]}, declarations={})
        t2["steps"][0]["n"] = 1
        cross_task["tasks"].append(t2)

        for label, bad_block in (
            ("orphan_red", orphan),
            ("wide_red_cmd", wide_red),
            ("wide_green_only", wide_green_only),
            ("green_not_in_done_when", green_not_in_done),
            ("two_reds_share_one_green", two_reds_one_green),
            ("cross_task_green", cross_task),
        ):
            for stage in ("list", "full"):
                with self.subTest(bad_step_negative=label, stage=stage):
                    hits = intent_findings(bad_block, stage=stage)
                    self.assertTrue(hits, f"{label} ({stage}) 必须被 E_STEP_INTENT 阻断")
                    self.assertTrue(any("/tasks/" in h["path"] for h in hits), hits)

        # 3) 类②（W-08 型号）：wiring[].negative 指向修前红探针（unittest expect_exit!=0）或宽套件/模块/类/discover/过滤器 → 全部 E_STEP_INTENT
        w08_cases = (
            ("unittest_nonzero_red_probe", {"cmd": narrow_neg, "expect_exit": 1, "error_code": "E_STEP_INTENT"}),
            ("wide_module_exit0", {"cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("wide_class_exit0", {"cmd": "{python} -m unittest tests.test_demo.DemoCase", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("discover_suite", {"cmd": "{python} -m unittest discover -s tests -t .", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("k_filter_suite", {"cmd": f"{narrow_neg} -k test_rejects_bad", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("multi_target_suite", {"cmd": f"{narrow_neg} {narrow_probe}", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("attached_m_wide", {"cmd": "{python} -munittest tests.test_demo", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
            ("attached_c_suite", {"cmd": "{python} -c'import unittest; unittest.main()'", "expect_exit": 0, "error_code": "E_STEP_INTENT"}),
        )
        for label, bad_neg in w08_cases:
            for stage in ("list", "full"):
                with self.subTest(w08_negative=label, stage=stage):
                    wb = make_v7_block()
                    wb["architecture"]["wiring"][0]["negative"] = bad_neg
                    hits = intent_findings(wb, stage=stage)
                    self.assertTrue(any("/architecture/wiring/0/negative" in h["path"] for h in hits), hits)

        # 4) 经真实 drawing_checks.run_checks 验证：历史 @6 老图只读兼容；已注册 @7 revision 不追溯打红；同图改内容或升版新候选立刻阻断
        v6_block = copy.deepcopy(orphan)
        v6_block["schema"] = "codist/drawing@6"
        v6_block["architecture"]["wiring"][0]["negative"] = {"cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0}
        v6_findings: list[dict[str, str]] = []
        drawing_checks.run_checks(v6_block, prd, v6_findings, known_codes=KNOWN_REJECT_CODES, today=FIXED_DAY)
        self.assertFalse(any(f.get("code") == "E_STEP_INTENT" for f in v6_findings), v6_findings)

        registered_bad = copy.deepcopy(orphan)
        registered_bad["architecture"]["wiring"][0]["negative"] = {
            "cmd": "{python} -m unittest tests.test_demo", "expect_exit": 0, "error_code": "E_STEP_INTENT",
        }
        reg_hash = drawing_hash(registered_bad)
        reg_events = [{
            "type": "drawing.validated",
            "payload": {"drawing_id": "DRW-9100", "revision": 1, "drawing_hash": reg_hash},
        }]
        reg_entries = [{"drawing_id": "DRW-9100", "revision": 1, "drawing_hash": reg_hash}]
        # 已注册 rev1：经已验证 ledger_events（或无 ledger 时的 registry_entries）不追溯打红；
        # 若已提供 ledger_events=[]（账本未登记）而仅伪造 registry_entries，仍必须阻断（防绕过）
        self.assertEqual(intent_findings(registered_bad, stage="full", events=reg_events), [])
        self.assertEqual(intent_findings(registered_bad, stage="full", entries=reg_entries), [])
        self.assertTrue(intent_findings(registered_bad, stage="full", events=[], entries=reg_entries))
        # 升版到 rev2（未注册新候选）→ 立刻阻断
        rev2_cand = copy.deepcopy(registered_bad)
        rev2_cand["revision"] = 2
        self.assertTrue(intent_findings(rev2_cand, stage="list", events=reg_events, entries=reg_entries))
        # 同 rev1 篡改内容（哈希变化）→ 立刻阻断
        tampered = copy.deepcopy(registered_bad)
        tampered["title"] = "改写已注册 rev1"
        self.assertTrue(intent_findings(tampered, stage="full", events=reg_events, entries=reg_entries))

    def test_replay_basis_retired(self) -> None:
        """AC-221/c5：删除 replay-basis 代码过渡件、保留历史文件，收口依托受理 basis 与两栏判定仍判得出且不被过渡文件绕过。"""
        # 1) 过渡符号已从 plan_inputs 移除
        for symbol in ("REPLAY_BASIS_SCHEMA", "REPLAY_BASIS_DIR", "REPLAY_PAIR_SUFFIX",
                       "read_replay_basis", "_basis_str", "apply_replay_basis"):
            self.assertFalse(hasattr(plan_inputs, symbol), symbol)

        # 2) 历史归档文件 docs/closure/replay-basis/M9.json 原样保留且字节可读
        archive = REPO_ROOT / "docs" / "closure" / "replay-basis" / "M9.json"
        self.assertTrue(archive.is_file())
        before_sha = sha256_hex(archive.read_bytes())
        archive_doc = json.loads(archive.read_text(encoding="utf-8"))
        self.assertEqual(archive_doc.get("schema"), "codist/replay-basis@1")
        self.assertEqual(archive_doc.get("milestone"), "M9")

        # 3) 隔离根中写入伪造 replay-basis/M1.json，验证收口不读它、不注入 .basis、不放行无依据失配任务，
        #    同时依托 T01 受理 basis 与两栏判定仍确定性判出 T01/T02 通过与 T03 两栏差异
        with tempfile.TemporaryDirectory() as tmp:
            root, block = _build_two_column_root(Path(tmp))
            # 追加无 basis 失配任务 T04，并在隔离根写入试图替 T04 兜底、替 T03 伪造 superseded 的 replay-basis/M1.json
            t4_cmd = "{python} -m unittest tests.test_demo_mod.DemoCase.test_bug"
            block["tasks"].append({
                "task_id": "T04", "title": "无合法 basis 的失配任务",
                "steps": [
                    _step(1, "C-01", t4_cmd, 1, intent="red"),
                    _step(2, "C-02", "{python} -m unittest tests.test_demo_mod", 0, intent="green"),
                ],
                "done_when": {"evidence": ["C-01", "C-02"], "fail": ["不得再借 replay-basis 放行"]},
                "traces": {"req_refs": ["REQ-01"], "ac_refs": []}, "declarations": {},
            })
            _write_fence(root / "drawings" / "DRW-0001.md", "codist-drawing", block)
            dhash = drawing_hash(block)
            _write_json(root / "drawings" / "REGISTRY.json", {
                "schema": "codist/drawing-registry@1",
                "entries": [{"drawing_id": "DRW-0001", "revision": 1, "path": "drawings/DRW-0001.md", "drawing_hash": dhash}],
            })
            _write_json(root / "docs" / "closure" / "replay-basis" / "M1.json", {
                "schema": "codist/replay-basis@1", "milestone": "M1", "entries": [
                    {"kind": "red_reverified", "drawing": "DRW-0001", "task": "T04", "gate": "C-01",
                     "cmd": t4_cmd, "exit_code": 0, "output_sha256": "a" * 64,
                     "verified_at": FIXED_AT, "by": "supervisor", "capability_ref": "operator@test#M1"},
                    {"kind": "superseded", "drawing": "DRW-0001", "task": "T03",
                     "superseded_by": "DRW-0001/T02", "capability_ref": "operator@test#M1"},
                ],
            })
            # 重签 T02/T03 basis 到新 drawing_hash，并受理 T04（无 basis）
            ledger_dir = root / "ledger"
            shutil.rmtree(ledger_dir)
            ledger = ledger_store.Ledger(root)
            sup = {"role": "supervisor", "id": "fixture-sup"}
            t2_rsha, _ = _seed_red_receipt(
                root, "DRW-0001/T02", "C-01",
                "{python} -m unittest tests.test_demo_mod.DemoCase.test_exact", dispatch_id="D-T02",
            )
            t2_basis = closure_policy.build_acceptance_basis(
                drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T02", receipt_sha256=t2_rsha,
                red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID,
            )
            t3_basis = closure_policy.build_acceptance_basis(
                drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T03", receipt_sha256="c" * 64,
                red_refs=["C-01"], policy_id=closure_policy.LEGACY_POLICY_ID,
            )
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T01"},
                          {"task_id": "T01", "drawing_id": "DRW-0001"}, at=FIXED_AT)
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T02"},
                          submit.accepted_task_payload("T02", drawing_id="DRW-0001", basis=t2_basis), at=FIXED_AT)
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T03"},
                          submit.accepted_task_payload("T03", drawing_id="DRW-0001", basis=t3_basis), at=FIXED_AT)
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0001/T04"},
                          {"task_id": "T04", "drawing_id": "DRW-0001"}, at=FIXED_AT)

            data = closure._collect_fixed(
                root, root, ledger.verified_events(), "M1",
                today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT,
            )
            self.assertFalse(any(str(e.get("id", "")).endswith(".basis") for e in data["entries"]))
            hist_by = {row["task"]: row for row in data["policy_columns"]["historical"]["tasks"]}
            curr_by = {row["task"]: row for row in data["policy_columns"]["current"]["tasks"]}
            self.assertEqual(set(hist_by), {"DRW-0001/T01", "DRW-0001/T02", "DRW-0001/T03", "DRW-0001/T04"})
            self.assertTrue(hist_by["DRW-0001/T01"]["ok"] and curr_by["DRW-0001/T01"]["ok"])
            self.assertTrue(hist_by["DRW-0001/T02"]["ok"] and curr_by["DRW-0001/T02"]["ok"])
            self.assertTrue(hist_by["DRW-0001/T03"]["ok"] and not curr_by["DRW-0001/T03"]["ok"])
            self.assertFalse(hist_by["DRW-0001/T04"]["ok"])
            self.assertFalse(curr_by["DRW-0001/T04"]["ok"])
            self.assertTrue(any(
                g.get("code") == "E_MILESTONE_NOT_READY" and g.get("subject") == "DRW-0001/T04/C-01"
                for g in data["gaps"]
            ))
        # 真实仓库历史归档文件字节不变
        self.assertEqual(sha256_hex(archive.read_bytes()), before_sha)


if __name__ == "__main__":
    unittest.main()
