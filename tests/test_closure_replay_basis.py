"""A6 退役回归测试：``replay-basis`` 代码过渡实现已移除，历史档案只读留存。

DRW-0058/T02（REQ-195 / AC-221/c5）：
- ``plan_inputs`` 不再提供 ``REPLAY_BASIS_*`` / ``read_replay_basis`` / ``_basis_str`` /
  ``apply_replay_basis``；
- ``docs/closure/replay-basis/M9.json`` 历史记录原样只读留存；
- 收口（``closure._l1_inputs`` / ``closure._collect_fixed``）不再读取 ``replay-basis/``，
  依托 T01 ``task.accepted.basis`` + 两栏判定与 T02 窄断言红绿配对仍给出确定性结论。
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import date
from pathlib import Path

from codist import closure, closure_model, closure_policy, code_bundle, ledger_store, plan_inputs, submit
from codist.canonical import content_hash, sha256_hex
from codist.drawing_schema import drawing_hash

FIXED_AT = "2026-12-02T12:00:00+08:00"
FIXED_DAY = date(2026, 12, 2)
RETIRED_SYMBOLS = (
    "REPLAY_BASIS_SCHEMA",
    "REPLAY_BASIS_DIR",
    "REPLAY_PAIR_SUFFIX",
    "read_replay_basis",
    "_basis_str",
    "apply_replay_basis",
)
REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_fence(path: Path, lang: str, block: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(block, ensure_ascii=False, indent=2)
    path.write_text(f"# 夹具\n\n```{lang}\n{body}\n```\n", encoding="utf-8")


def _seed_red_receipt(root: Path, target: str, gate_id: str, cmd: str, *, dispatch_id: str, expect_exit: int = 1) -> str:
    """写一份满足 ``worker_receipt._verify_red_evidence`` 的修前红收据，返回 ``content_hash(receipt)``。"""
    red_bytes = f"FAIL: {gate_id}\nRan 1 test in 0.001s\nFAILED (failures=1)\n".encode("utf-8")
    red_sha = sha256_hex(red_bytes)
    out_path = root / "dispatch" / target / "run" / f"{gate_id}-red.out"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(red_bytes)
    impl_path = root / "src" / "demo_impl.py"
    impl_path.parent.mkdir(parents=True, exist_ok=True)
    impl_path.write_text("VALUE = 1\n", encoding="utf-8")
    diff_rel = f"dispatch/{target}/task.diff"
    diff_path = root / diff_rel
    diff_path.parent.mkdir(parents=True, exist_ok=True)
    diff_path.write_text("--- a/src/demo_impl.py\n+++ b/src/demo_impl.py\n@@ -1 +1 @@\n-VALUE = 0\n+VALUE = 1\n", encoding="utf-8")
    later = out_path.stat().st_mtime_ns + 10**12
    os.utime(impl_path, ns=(later, later))
    drw, tid = target.split("/", 1)
    built = code_bundle.build_bundle(
        root, drw, tid, ["src/demo_impl.py"], ["src/demo_impl.py"],
        {"compile": True, "lint": True, "diff_path": diff_rel, "arch_check": {"exit": 0}, "tests": {"exit": 0}},
        FIXED_AT,
    )
    bundle_path = root / "dispatch" / target / "code-bundle.json"
    bundle_path.write_bytes(built.to_bytes())
    bundle_sha = sha256_hex(bundle_path.read_bytes())
    (root / "dispatch" / target / "report.md").write_text(
        f"STATUS: done\n\n| {gate_id} | `run/{gate_id}-red.out` | `{expect_exit}` | `{red_sha}` |\n",
        encoding="utf-8",
    )
    receipt = {
        "dispatch_id": dispatch_id,
        "artifact": {"kind": "code", "id": target, "rev": 1, "hash": bundle_sha},
        "gates": [{"cmd": cmd, "exit_code": expect_exit, "output_sha256": red_sha}],
    }
    _write_json(root / "dispatch" / target / "receipt.json", receipt)
    return content_hash(receipt)


class ReplayBasisRetired(unittest.TestCase):
    """A6 退役回归：代码过渡件已删、历史档案未动、收口不消费 replay-basis/。"""

    def test_transition_symbols_removed_from_plan_inputs(self) -> None:
        for name in RETIRED_SYMBOLS:
            with self.subTest(symbol=name):
                self.assertFalse(hasattr(plan_inputs, name), f"过渡符号 {name} 应已从 plan_inputs 删除")

    def test_historical_archive_file_remains_intact(self) -> None:
        archive = REPO_ROOT / "docs" / "closure" / "replay-basis" / "M9.json"
        self.assertTrue(archive.is_file(), "历史文档 docs/closure/replay-basis/M9.json 必须只读保留")
        self.assertEqual(
            sha256_hex(archive.read_bytes()),
            "a343cbf135a2cb828a8a52627c84295ce5e2a8d5656216c15cd42d5eb8298a8c",
            "历史归档 docs/closure/replay-basis/M9.json 字节必须原样不变",
        )
        doc = json.loads(archive.read_text(encoding="utf-8"))
        self.assertEqual(doc.get("schema"), "codist/replay-basis@1")
        self.assertEqual(doc.get("milestone"), "M9")
        self.assertTrue(doc.get("entries"))

    def test_closure_ignores_replay_basis_and_decides_via_two_columns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tests").mkdir()
            (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
            (root / "tests" / "test_demo.py").write_text(
                "import unittest\n\n"
                "class DemoCase(unittest.TestCase):\n"
                "    def test_paired(self):\n"
                "        self.assertTrue(True)\n"
                "    def test_mismatched(self):\n"
                "        self.assertTrue(True)\n"
                "    def test_legacy(self):\n"
                "        self.assertTrue(True)\n",
                encoding="utf-8",
            )
            paired_cmd = "{python} -m unittest tests.test_demo.DemoCase.test_paired"
            mismatch_cmd = "{python} -m unittest tests.test_demo.DemoCase.test_mismatched"
            legacy_cmd = "{python} -m unittest tests.test_demo.DemoCase.test_legacy"
            wide_cmd = "{python} -m unittest tests.test_demo"

            prd = {
                "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "退役回归 PRD",
                "requirements": [{"req_id": "REQ-01", "acceptance": ["AC-01"]}],
                "acceptance": [{"ac_id": "AC-01", "verify": {"kind": "command", "cmd": "{python} -c pass", "expect_exit": 0}}],
            }
            plan = {"schema": "codist/plan-milestones@1", "milestones": [{"id": "M9"}], "requirement_milestone": {"REQ-01": "M9"}}
            block = {
                "schema": "codist/drawing@7", "drawing_id": "DRW-0031", "revision": 1,
                "title": "退役回归图纸", "milestone": "M9",
                "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64},
                "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "entry": "T01",
                "architecture": {
                    "layers": [{"id": "domain", "may_depend_on": [], "must_not_depend_on": []}],
                    "modules": [], "forbidden_edges": [], "entrypoints": [], "wiring": [],
                    "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60},
                },
                "tasks": [
                    {
                        "task_id": "T01", "title": "窄配对 + 修前红收据任务",
                        "steps": [
                            {"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": paired_cmd, "expect_exit": 1}},
                            {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": paired_cmd, "expect_exit": 0}},
                        ],
                        "done_when": {"evidence": ["C-01", "C-02"], "fail": ["配对必须成立"]},
                        "traces": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "declarations": {},
                    },
                    {
                        "task_id": "T02", "title": "失配且企图借 replay-basis 绕过的任务",
                        "steps": [
                            {"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": mismatch_cmd, "expect_exit": 1}},
                            {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": wide_cmd, "expect_exit": 0}},
                        ],
                        "done_when": {"evidence": ["C-01", "C-02"], "fail": ["不得借 replay-basis 绕过"]},
                        "traces": {"req_refs": ["REQ-01"], "ac_refs": []}, "declarations": {},
                    },
                    {
                        "task_id": "T03", "title": "钉 legacy@1 受理依据的历史任务",
                        "steps": [
                            {"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": legacy_cmd, "expect_exit": 1}},
                            {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": wide_cmd, "expect_exit": 0}},
                        ],
                        "done_when": {"evidence": ["C-01", "C-02"], "fail": ["历史按 basis 解释，当前报缺口"]},
                        "traces": {"req_refs": ["REQ-01"], "ac_refs": []}, "declarations": {},
                    },
                ],
                "forbidden": [".git/**"],
            }
            _write_json(root / "docs" / "plan.milestones.json", plan)
            _write_fence(root / "prd" / "PRD-0001.md", "codist-prd", prd)
            _write_fence(root / "drawings" / "DRW-0031.md", "codist-drawing", block)
            dhash = drawing_hash(block)
            _write_json(root / "drawings" / "REGISTRY.json", {
                "schema": "codist/drawing-registry@1",
                "entries": [{"drawing_id": "DRW-0031", "revision": 1, "path": "drawings/DRW-0031.md", "drawing_hash": dhash}],
            })
            _write_json(root / "docs" / "closure" / "M9.json", {
                "schema": "codist/closure@1", "milestone": "M9", "ac_deferred": [], "deferred": [],
            })
            # 故意在隔离根写入旧格式 replay-basis/M9.json（同时含 red_reverified 与 superseded），证明收口完全不读它
            _write_json(root / "docs" / "closure" / "replay-basis" / "M9.json", {
                "schema": "codist/replay-basis@1", "milestone": "M9", "entries": [
                    {"kind": "red_reverified", "drawing": "DRW-0031", "task": "T02", "gate": "C-01",
                     "cmd": mismatch_cmd, "exit_code": 0, "output_sha256": "a" * 64,
                     "verified_at": FIXED_AT, "by": "supervisor", "capability_ref": "operator@test#M9"},
                    {"kind": "superseded", "drawing": "DRW-0031", "task": "T03",
                     "superseded_by": "DRW-0031/T01", "capability_ref": "operator@test#M9"},
                ],
            })
            t1_rsha = _seed_red_receipt(root, "DRW-0031/T01", "C-01", paired_cmd, dispatch_id="D-T01")
            ledger = ledger_store.Ledger(root)
            sup = {"role": "supervisor", "id": "fixture-sup"}
            t1_basis = closure_policy.build_acceptance_basis(
                drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T01", receipt_sha256=t1_rsha,
                red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID,
            )
            t3_basis = closure_policy.build_acceptance_basis(
                drawing_rev=1, drawing_hash=dhash, dispatch_id="D-T03", receipt_sha256="c" * 64,
                red_refs=["C-01"], policy_id=closure_policy.LEGACY_POLICY_ID,
            )
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0031/T01"},
                          submit.accepted_task_payload("T01", drawing_id="DRW-0031", basis=t1_basis), at=FIXED_AT)
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0031/T02"},
                          {"task_id": "T02", "drawing_id": "DRW-0031"}, at=FIXED_AT)
            ledger.append("task.accepted", sup, {"kind": "task", "id": "DRW-0031/T03"},
                          submit.accepted_task_payload("T03", drawing_id="DRW-0031", basis=t3_basis), at=FIXED_AT)

            # 1) _l1_inputs 不注入 .basis、不因 superseded 丢任务，且显式带出 intent
            l1_in = closure._l1_inputs(root, "M9", prd, [block], {}, ["REQ-01"], today=FIXED_DAY)
            self.assertEqual([t["task"] for t in l1_in["tasks"]], ["T01", "T02", "T03"])
            for task in l1_in["tasks"]:
                ids = [ev["id"] for ev in task["evidence"]]
                self.assertEqual(ids, ["C-01", "C-02"])
                self.assertFalse(any(eid.endswith(".basis") for eid in ids))
                self.assertEqual([ev["intent"] for ev in task["evidence"]], ["red", "green"])

            # 2) _collect_fixed：T01 两栏全过；T02 两栏皆缺口（不被 replay-basis 放行）；T03 历史依据解释、当前报缺口
            data = closure._collect_fixed(
                root, root, ledger.verified_events(), "M9",
                today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT,
            )
            hist_by = {row["task"]: row for row in data["policy_columns"]["historical"]["tasks"]}
            curr_by = {row["task"]: row for row in data["policy_columns"]["current"]["tasks"]}
            self.assertTrue(hist_by["DRW-0031/T01"]["ok"])
            self.assertTrue(curr_by["DRW-0031/T01"]["ok"])
            self.assertFalse(hist_by["DRW-0031/T02"]["ok"])
            self.assertFalse(curr_by["DRW-0031/T02"]["ok"])
            self.assertTrue(hist_by["DRW-0031/T03"]["ok"])
            self.assertFalse(curr_by["DRW-0031/T03"]["ok"])
            self.assertEqual(data["policy_columns"]["divergent_tasks"], ["DRW-0031/T03"])
            self.assertTrue(any(
                g.get("code") == closure_model.E_MILESTONE_NOT_READY and g.get("subject") == "DRW-0031/T02/C-01"
                for g in data["gaps"]
            ))


if __name__ == "__main__":
    unittest.main()
