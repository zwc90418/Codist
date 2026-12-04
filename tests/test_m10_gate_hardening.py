"""DRW-0058/T04 C-10/C-11 与 R2/F02/F03/F04/F10 硬化回归。"""

from __future__ import annotations

import io, json, os, shutil, subprocess, sys, tempfile, unittest
from contextlib import contextmanager, redirect_stdout
from datetime import date
from pathlib import Path
from unittest.mock import patch

from codist import closure, closure_model, closure_policy, closure_red_receipt, code_bundle, gate_pairing, ledger_store, review_schema, submit, waiver_receipt_model, worker_receipt
from codist.canonical import canonical_bytes, content_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from tests.registration_support import fixture_append

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXED_AT = "2026-12-02T12:00:00+08:00"
FIXED_DAY = date(2026, 12, 2)


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
def _write_fence(path: Path, lang: str, block: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(f"# 夹具\n\n```{lang}\n{json.dumps(block, ensure_ascii=False, indent=2)}\n```\n", encoding="utf-8")
def _copy_c05_runtime(dst: Path) -> None:
    shutil.copytree(REPO_ROOT / "src" / "codist", dst / "src" / "codist", ignore=shutil.ignore_patterns("__pycache__"))
    (dst / "tests").mkdir(parents=True, exist_ok=True)
    for src_p in sorted((REPO_ROOT / "tests").glob("*.py")):
        if src_p.name in ("__init__.py", "review_fakes.py", "test_worker_contract.py", "test_m10_gate_consistency.py") or "support" in src_p.name:
            shutil.copy2(src_p, dst / "tests" / src_p.name)
    if (reuse_src := REPO_ROOT / "tests" / "fixtures" / "review-channel" / "reuse-config").is_dir():
        shutil.copytree(reuse_src, dst / "tests" / "fixtures" / "review-channel" / "reuse-config")
def _mini_repo(root: Path, *, cmd: str, task_id: str = "T02", drawing_id: str = "DRW-0058", rev: int = 2, step_id: str = "C-05", steps: list[dict] | None = None, ev_ids: list[str] | None = None, ac_verify: dict | None = None, extra_tasks: list[dict] | None = None) -> tuple[dict, str]:
    prd = {"schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "硬化夹具 PRD", "requirements": [{"req_id": "REQ-195", "acceptance": ["AC-221"]}], "acceptance": [{"ac_id": "AC-221", "verify": ac_verify or {"kind": "command", "cmd": "{python} -c pass", "expect_exit": 0}}]}
    plan = {"schema": "codist/plan-milestones@1", "milestones": [{"id": "M1"}], "requirement_milestone": {"REQ-195": "M1"}}
    tasks = [{"task_id": task_id, "title": "硬化测试任务", "steps": steps or [{"n": 1, "intent": "green", "run": {"id": step_id, "cmd": cmd, "expect_exit": 0}}], "done_when": {"evidence": ev_ids or [step_id], "fail": ["不得假绿"]}, "traces": {"req_refs": ["REQ-195"], "ac_refs": ["AC-221"]}, "declarations": {}}, *(extra_tasks or ())]
    block = {"schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": rev, "title": "硬化夹具图", "milestone": "M1", "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64}, "scope": {"req_refs": ["REQ-195"], "ac_refs": ["AC-221"]}, "entry": task_id, "architecture": {"layers": [{"id": "domain", "may_depend_on": [], "must_not_depend_on": []}], "modules": [], "forbidden_edges": [], "entrypoints": [], "wiring": [], "ceilings": {"file_lines": 400, "type_members": 15, "method_lines": 60}}, "tasks": tasks, "forbidden": [".git/**"]}
    _write_json(root / "docs/plan.milestones.json", plan); _write_fence(root / "prd/PRD-0001.md", "codist-prd", prd); _write_fence(root / f"drawings/{drawing_id}.md", "codist-drawing", block)
    dhash = drawing_hash(block)
    _write_json(root / "drawings/REGISTRY.json", {"schema": "codist/drawing-registry@1", "entries": [{"drawing_id": drawing_id, "revision": rev, "path": f"drawings/{drawing_id}.md", "drawing_hash": dhash}]})
    _write_json(root / "docs/closure/M1.json", {"schema": "codist/closure@1", "milestone": "M1", "ac_deferred": [], "deferred": []})
    return block, dhash


class Hardening(unittest.TestCase):
    """C-10 正式暂存执行 C-05；C-11 公开策略同判；F02/F03/F04/F10/R2-11/R2-16 硬化。"""

    def test_formal_staging_runs_c05(self) -> None:
        """C-10（R2-09/F03）：正式 _collect 暂存树执行注册 C-05 并验 runner_passed=True；另验 skip/空输出假绿拒。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            _copy_c05_runtime(root)
            c05_cmd = "{python} -m unittest tests.test_m10_gate_consistency.GateConsistency.test_replay_basis_retired"
            _mini_repo(root, cmd=c05_cmd)
            archive = root / "docs" / "closure" / "replay-basis" / "M9.json"
            _write_json(archive, {"schema": "codist/replay-basis@1", "milestone": "M9", "entries": [{"kind": "red_reverified"}]})
            ledger = ledger_store.Ledger(root)
            ledger.append("task.accepted", {"role": "supervisor", "id": "fixture-sup"}, {"kind": "task", "id": "DRW-0058/T02", "rev": 2}, {"task_id": "T02", "drawing_id": "DRW-0058"}, at=FIXED_AT)

            orig_open = Path.open
            def _guard_open(p: Path, *args, **kwargs):
                if "replay-basis" in p.as_posix(): raise AssertionError(f"forbidden archive open: {p}")
                return orig_open(p, *args, **kwargs)
            with patch.object(Path, "open", autospec=True, side_effect=_guard_open):
                data_present = closure._collect(root, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT)
            self.assertEqual([g for g in data_present["gaps"] if g.get("level") == "L1"], [], data_present["gaps"])
            self.assertTrue(data_present["policy_columns"]["current"]["ok"])
            c05_entry = next(e for e in data_present["entries"] if e.get("scope") == "task" and e.get("id") == "C-05")
            self.assertEqual((c05_entry["actual_exit"], c05_entry.get("runner_passed")), (0, True), c05_entry)
            self.assertFalse(c05_entry.get("self_skipped"))

            archive.write_bytes(b"\x00corrupt-replay-basis")
            data_corrupt = closure._collect(root, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT)
            self.assertEqual(data_corrupt["input_snapshot"], data_present["input_snapshot"])
            self.assertEqual([g for g in data_corrupt["gaps"] if g.get("level") == "L1"], [])

            shutil.rmtree(root / "docs" / "closure" / "replay-basis")
            data_missing = closure._collect(root, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT)
            self.assertEqual(data_missing["input_snapshot"], data_present["input_snapshot"])
            self.assertEqual([g for g in data_missing["gaps"] if g.get("level") == "L1"], [])

        # F03：正式 _collect 对精确窄绿门分别验真通过、unittest skip、空输出，并验豁免复跑同样拒绝空输出窄绿
        with tempfile.TemporaryDirectory() as tmp:
            groot = Path(tmp).resolve()
            (groot / "tests").mkdir()
            (groot / "tests" / "__init__.py").write_text("", encoding="utf-8")
            (groot / "tests" / "test_f03_green.py").write_text(
                "import os, unittest\nclass GreenProbe(unittest.TestCase):\n"
                "    def test_real_pass(self): self.assertEqual(2, 2)\n"
                "    @unittest.skip('fake green')\n    def test_skipped(self): self.assertTrue(True)\n"
                "    def test_silent_exit(self): os._exit(0)\n", encoding="utf-8",
            )
            for label, method, expect_ok in (
                ("real_pass", "test_real_pass", True),
                ("skip_rejected", "test_skipped", False),
                ("empty_output_rejected", "test_silent_exit", False),
            ):
                with self.subTest(f03_green=label):
                    cmd = f"{{python}} -m unittest tests.test_f03_green.GreenProbe.{method}"
                    _mini_repo(groot, cmd=cmd, task_id="T01", drawing_id="DRW-0001", rev=1, step_id="C-01")
                    if (groot / "ledger").exists(): shutil.rmtree(groot / "ledger")
                    ledger_store.Ledger(groot).append("task.accepted", {"role": "supervisor", "id": "sup"}, {"kind": "task", "id": "DRW-0001/T01", "rev": 1}, {"task_id": "T01", "drawing_id": "DRW-0001"}, at=FIXED_AT)
                    col = closure._collect(groot, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT)
                    entry = next(e for e in col["entries"] if e.get("scope") == "task" and e.get("id") == "C-01")
                    self.assertEqual((entry["actual_exit"], entry.get("runner_passed")), (0, expect_ok))
                    self.assertEqual(not any(g.get("level") == "L1" for g in col["gaps"]), expect_ok, col["gaps"])
                    # F03b：check --json 公开 columns.verified 与 L1 同判（不把 skip/空输出放进 verified，不泄 runner_passed）
                    jbuf = io.StringIO()
                    with redirect_stdout(jbuf): rc_chk = closure.check("M1", groot, as_json=True, now=FIXED_AT)
                    jdoc = json.loads(jbuf.getvalue())
                    self.assertEqual(rc_chk, 0 if expect_ok else 2)
                    self.assertEqual(any(v.get("id") == "C-01" for v in jdoc["columns"]["verified"]), expect_ok, jdoc["columns"]["verified"])
                    self.assertFalse(any("runner_passed" in v for v in jdoc["columns"]["verified"]))
            # F03a：正式 verify.kind=cases（含 setup）对真通过/skip/空输出与 L1/confirm 一致，前两者 confirm 零追加
            for label, method, is_setup, expect_ok in (
                ("case_real_pass", "test_real_pass", False, True), ("case_skip", "test_skipped", False, False),
                ("case_empty", "test_silent_exit", False, False), ("setup_skip_stops_cases", "test_skipped", True, False),
            ):
                with self.subTest(f03a_cases=label):
                    ccmd = f"{{python}} -m unittest tests.test_f03_green.GreenProbe.{method}"
                    ac_v = ({"kind": "cases", "setup": [ccmd], "cases": [{"id": "c1", "cmd": "{python} -m unittest tests.test_f03_green.GreenProbe.test_real_pass", "expect_exit": 0}]}
                            if is_setup else {"kind": "cases", "setup": [], "cases": [{"id": "c1", "cmd": ccmd, "expect_exit": 0}]})
                    _mini_repo(groot, cmd="{python} -c pass", task_id="T01", drawing_id="DRW-0001", rev=1, step_id="C-01", ac_verify=ac_v)
                    if (groot / "ledger").exists(): shutil.rmtree(groot / "ledger")
                    gl = ledger_store.Ledger(groot)
                    gl.append("task.accepted", {"role": "supervisor", "id": "sup"}, {"kind": "task", "id": "DRW-0001/T01", "rev": 1}, {"task_id": "T01", "drawing_id": "DRW-0001"}, at=FIXED_AT)
                    before_n, cbuf = len(gl.events()), io.StringIO()
                    with redirect_stdout(cbuf): rc_cf = closure.confirm("M1", groot, as_json=True, now=FIXED_AT)
                    self.assertEqual(rc_cf, 0 if expect_ok else 2, cbuf.getvalue())
                    self.assertEqual(len(gl.events()), before_n + (1 if expect_ok else 0))
                    if is_setup:
                        cdoc = json.loads(cbuf.getvalue())
                        c1_e = next(e for e in cdoc["evidence"] if e.get("id") == "AC-221/c1")
                        self.assertFalse(c1_e["executed"])
            # F03c：豁免复跑按声明选判据——窄绿缺字段/False 拒；合法非零负控制 runner_passed=False 放行；普通命令放行
            wp = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": {"kind": "drawing", "id": "DRW-0001", "rev": 1, "hash": "1" * 64}, "finding_hash": "2" * 64, "review_id": "RV-1", "review_digest": "3" * 64}
            bm = {"snapshot_digest": "4" * 64, "source_map": {}, "workspace": [".waiver-tmp/"]}
            narrow_u = "{python} -m unittest tests.test_f03_green.GreenProbe.test_silent_exit"
            for r_res, expect_g in (({"actual_exit": 0, "actual_code": None, "runner_passed": False}, False), ({"actual_exit": 0, "actual_code": None}, False)):
                wr = waiver_receipt_model.build_rerun_receipt(wp, block=None, events=(), commands=[{"id": "C-01", "cmd": narrow_u, "expect_exit": 0, "expect_code": None, "intent": "green"}],
                    cmd_results={"C-01": r_res}, before_manifest=bm, after_snapshot_digest="4" * 64, assertions_sha256="5" * 64, finding_verified=True, review_raw=None, successors={}, inputs_complete=True)
                self.assertEqual(wr["green_gate_ok"], expect_g)
            wr_mix = waiver_receipt_model.build_rerun_receipt(wp, block=None, events=(), commands=[
                {"id": "G-PLAIN", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None, "intent": "green"},
                {"id": "N-RED", "cmd": narrow_u, "expect_exit": 1, "expect_code": None, "intent": "red"},
            ], cmd_results={"G-PLAIN": {"actual_exit": 0, "actual_code": None}, "N-RED": {"actual_exit": 1, "actual_code": None, "runner_passed": False}},
                before_manifest=bm, after_snapshot_digest="4" * 64, assertions_sha256="5" * 64, finding_verified=True, review_raw=None, successors={}, inputs_complete=True)
            self.assertTrue(wr_mix["green_gate_ok"] and wr_mix["negative_controls_ok"])

    def test_public_policy_same_judgement(self) -> None:
        """C-11（R2-12/F02）：公开策略入口与正式 L1 同输入同判，且新解释器冷导入无循环依赖。"""
        # F02：分别以新解释器先导入 gate_pairing_core 与 closure_policy，均零循环报错
        env = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
        for mod in ("codist.gate_pairing_core", "codist.closure_policy"):
            p = subprocess.run([sys.executable, "-X", "utf8", "-c", f"import {mod}; print({mod}.CURRENT_POLICY_ID)"], env=env, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(closure_policy.CURRENT_POLICY_ID, p.stdout)

        cmd, dhash, rsha, osha = "{python} -m unittest tests.test_demo.Case.test_bug", "1" * 64, "2" * 64, "3" * 64
        basis = closure_policy.build_acceptance_basis(drawing_rev=1, drawing_hash=dhash, dispatch_id="D-C11", receipt_sha256=rsha, red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID)
        evidence = [{"id": "C-01", "cmd": cmd, "expect_exit": 1, "expect_code": None, "intent": "red", "gate_index": 0}, {"id": "C-02", "cmd": cmd, "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 1}]
        task = {"drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash, "schema": "codist/drawing@7", "task": "T01", "duplicate_step_ids": [], "evidence": evidence}
        red_rec = gate_pairing.red_evidence_record(binding={"drawing_id": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash, "dispatch_id": "D-C11"}, task_label="DRW-0001/T01", item=evidence[0], receipt_sha256=rsha, actual_exit=1, output_sha256=osha, evidence_path="dispatch/DRW-0001/T01/run/C-01-red.out")
        ok_task_res = {"DRW-0001/T01/C-01": {"actual_exit": 0, "output_sha256": osha, "runner_passed": True, "exec_id": "exec:1"}, "DRW-0001/T01/C-02": {"actual_exit": 0, "output_sha256": osha, "runner_passed": True, "exec_id": "exec:2"}}
        red_map = {"DRW-0001/T01/C-01": red_rec}
        judge = closure_policy.resolve_policy(closure_policy.CURRENT_POLICY_ID)
        pub_eval = closure_policy.evaluate_red_flip(closure_policy.CURRENT_POLICY_ID, evidence[0], evidence, subject="DRW-0001/T01/C-01", actual=0, basis=basis, task_results=ok_task_res, drawing_rev=1, drawing_hash=dhash, task=task, red_evidence=red_map)
        pub_judge = judge(evidence[0], evidence, subject="DRW-0001/T01/C-01", actual=0, basis=basis, task_results=ok_task_res, drawing_rev=1, drawing_hash=dhash, task=task, red_evidence=red_map)
        l1_rows = closure_model.l1_closure({"milestone": "M1", "tasks": [task], "acs": []}, {"tasks": ok_task_res, "red_evidence": red_map, "acs": {}}, policy_id=closure_policy.CURRENT_POLICY_ID, task_bases={"DRW-0001/T01": basis})
        self.assertEqual(len(l1_rows), 1)
        for key in ("gap", "red_control_flipped", "pair_id", "policy_id", "pairing_key", "red_evidence_sha256"):
            self.assertEqual((pub_eval.get(key), pub_judge.get(key)), (l1_rows[0].get(key), l1_rows[0].get(key)), key)
        self.assertFalse(pub_eval["gap"])

        two_zeros = {"DRW-0001/T01/C-01": {"actual_exit": 0}, "DRW-0001/T01/C-02": {"actual_exit": 0}}
        no_red_eval = closure_policy.evaluate_red_flip(closure_policy.CURRENT_POLICY_ID, evidence[0], evidence, subject="DRW-0001/T01/C-01", actual=0, basis=None, task_results=two_zeros, drawing_rev=1, drawing_hash=dhash)
        no_red_judge = judge(evidence[0], evidence, subject="DRW-0001/T01/C-01", actual=0, basis=None, task_results=two_zeros, drawing_rev=1, drawing_hash=dhash)
        no_red_l1 = closure_model.l1_closure({"milestone": "M1", "tasks": [task], "acs": []}, {"tasks": two_zeros, "acs": {}}, policy_id=closure_policy.CURRENT_POLICY_ID, task_bases={})
        self.assertTrue(no_red_eval["gap"] and no_red_judge["gap"] and no_red_l1[0]["gap"])
        self.assertEqual({no_red_eval["code"], no_red_judge["code"], no_red_l1[0]["code"]}, {"E_MILESTONE_NOT_READY"})

        leg = closure_policy.evaluate_red_flip(closure_policy.LEGACY_POLICY_ID, evidence[0], evidence, subject="DRW-0001/T01/C-01", actual=0, basis=None, task_results=two_zeros, drawing_rev=1, drawing_hash=dhash)
        self.assertFalse(leg["gap"])
        self.assertTrue(leg["red_control_flipped"])
        with self.assertRaises(closure_policy.PolicyError) as err:
            closure_policy.resolve_policy("unknown@99")
        self.assertEqual(err.exception.code, "E_FIELD_OUT_OF_RANGE")

    def test_confirm_rejects_mtime_race_and_bounded_read(self) -> None:
        """R2-11/F07/F10：仅改红输出或实现文件 mtime（字节不变）均拒落账；单柄读取超限拒绝。"""
        for target_kind in ("flip_red_mtime", "flip_impl_mtime"):
            with self.subTest(race=target_kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve(); (root / "tests").mkdir(parents=True); (root / "tests/__init__.py").write_text("", encoding="utf-8")
                (root / "tests/test_race.py").write_text("import unittest\nclass RaceCase(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1, 1)\n", encoding="utf-8")
                cmd = "{python} -m unittest tests.test_race.RaceCase.test_ok"
                _, dhash = _mini_repo(root, cmd=cmd, task_id="T01", drawing_id="DRW-0001", rev=1, steps=[{"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": cmd, "expect_exit": 1}}, {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": cmd, "expect_exit": 0}}], ev_ids=["C-01", "C-02"])
                red_bytes = b"FAIL: DRW-0001/T01/C-01\nRan 1 test in 0.001s\nFAILED (failures=1)\n"; red_sha = sha256_hex(red_bytes)
                out_path = root / "dispatch/DRW-0001/T01/run/C-01-red.out"; out_path.parent.mkdir(parents=True, exist_ok=True); out_path.write_bytes(red_bytes)
                impl_path = root / "impl/race_mod.py"; impl_path.parent.mkdir(parents=True, exist_ok=True); impl_path.write_text("X = 1\n", encoding="utf-8")
                diff_rel = "dispatch/DRW-0001/T01/task.diff"; (root / diff_rel).write_text("--- a/impl/race_mod.py\n+++ b/impl/race_mod.py\n@@ -1 +1 @@\n-X = 0\n+X = 1\n", encoding="utf-8")
                base_ns = out_path.stat().st_mtime_ns; os.utime(impl_path, ns=(base_ns + 10**12, base_ns + 10**12))
                built = code_bundle.build_bundle(root, "DRW-0001", "T01", ["impl/race_mod.py"], ["impl/race_mod.py"], {"compile": True, "lint": True, "diff_path": diff_rel, "arch_check": {"exit": 0}, "tests": {"exit": 0}}, FIXED_AT)
                bundle_path = root / "dispatch/DRW-0001/T01/code-bundle.json"; bundle_path.write_bytes(built.to_bytes())
                (root / "dispatch/DRW-0001/T01/report.md").write_text(f"STATUS: done\n\n| C-01 | `run/C-01-red.out` | `1` | `{red_sha}` |\n", encoding="utf-8")
                receipt = {"dispatch_id": "D-RACE", "artifact": {"kind": "code", "id": "DRW-0001/T01", "rev": 1, "hash": sha256_hex(bundle_path.read_bytes())}, "gates": [{"cmd": cmd, "exit_code": 1, "output_sha256": red_sha}]}
                _write_json(root / "dispatch/DRW-0001/T01/receipt.json", receipt); ledger = ledger_store.Ledger(root)
                basis = closure_policy.build_acceptance_basis(drawing_rev=1, drawing_hash=dhash, dispatch_id="D-RACE", receipt_sha256=content_hash(receipt), red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID)
                ledger.append("task.accepted", {"role": "supervisor", "id": "sup"}, {"kind": "task", "id": "DRW-0001/T01", "rev": 1}, submit.accepted_task_payload("T01", drawing_id="DRW-0001", basis=basis), at=FIXED_AT)
                before_count, real_locked, flipped = len(ledger.events()), ledger_store.Ledger.locked, [False]
                @contextmanager
                def _race_locked(inst):
                    if not flipped[0] and inst.dir.parent.resolve() == root:
                        flipped[0] = True
                        if target_kind == "flip_red_mtime": later = impl_path.stat().st_mtime_ns + 10**12; os.utime(out_path, ns=(later, later))
                        else: earlier = out_path.stat().st_mtime_ns - 10**12; os.utime(impl_path, ns=(earlier, earlier))
                    with real_locked(inst): yield
                buf = io.StringIO()
                with patch.object(ledger_store.Ledger, "locked", _race_locked), redirect_stdout(buf): rc = closure.confirm("M1", root, as_json=True, now=FIXED_AT)
                self.assertTrue(flipped[0]); self.assertEqual((rc, len(ledger.events())), (2, before_count), buf.getvalue())
                big = root / "dispatch/DRW-0001/T01/run/oversize.out"; big.write_bytes(b"x" * 64)
                with self.assertRaises(ValueError): closure_red_receipt.read_bounded(root, "dispatch/DRW-0001/T01/run/oversize.out", limit=32)
        def _seed_formal_red(root: Path, tid: str, cmd: str, red_bytes: bytes, *, did: str, rid: str, mtime_ns: int | None = None) -> tuple[Path, str, str]:
            tgt = f"DRW-0001/{tid}"
            out_p = root / f"dispatch/{tgt}/run/C-01-red.out"; out_p.parent.mkdir(parents=True, exist_ok=True); out_p.write_bytes(red_bytes)
            if mtime_ns is not None: os.utime(out_p, ns=(mtime_ns, mtime_ns))
            imp_rel, diff_rel = f"impl/m_{tid}.py", f"dispatch/{tgt}/task.diff"
            (root / imp_rel).parent.mkdir(parents=True, exist_ok=True); (root / imp_rel).write_text("X = 1\n", encoding="utf-8")
            (root / diff_rel).write_text(f"--- a/{imp_rel}\n+++ b/{imp_rel}\n@@ -1 +1 @@\n-X=0\n+X=1\n", encoding="utf-8")
            imp_ns = out_p.stat().st_mtime_ns + 10**12
            os.utime(root / imp_rel, ns=(imp_ns, imp_ns)); os.utime(root / diff_rel, ns=(imp_ns, imp_ns))
            built = code_bundle.build_bundle(root, "DRW-0001", tid, [imp_rel], [imp_rel], {"compile": True, "lint": True, "diff_path": diff_rel, "arch_check": {"exit": 0}, "tests": {"exit": 0}}, FIXED_AT)
            bp = root / f"dispatch/{tgt}/code-bundle.json"; bbytes = built.to_bytes(); bp.write_bytes(bbytes); os.utime(bp, ns=(imp_ns, imp_ns))
            rsha = sha256_hex(red_bytes)
            (root / f"dispatch/{tgt}/report.md").write_text(f"STATUS: done\n\n| C-01 | `run/C-01-red.out` | `1` | `{rsha}` |\n", encoding="utf-8")
            rep_rel, rep_p = f"reviews/{did}.json", root / f"reviews/{did}.json"
            rep_doc = {"schema": "codist/review@2", "type": "code", "mode": "baseline", "stage": "已开工", "at": FIXED_AT, "input": {"artifact": {"kind": "code", "id": tgt, "rev": 1, "label": f"{tgt}@1", "sha256": sha256_hex(bbytes), "bytes_len": len(bbytes), "path": f"dispatch/{tgt}/code-bundle.json"}, "pins": [], "rubric": "code-rubric@1", "materials": built.materials()}, "rubric": {"version": "code-rubric@1", "lenses": {"dispatch_id": did, "round": 1}}, "coverage": {"anchors": [], "req_refs": [], "ac_refs": [], "tasks": [tgt]}, "exits": [], "reviewer": {"by": "fixture-reviewer", "role": "reviewer", "independence_declared": True}, "brief": "ok", "conclusion": "pass", "findings": []}
            assert review_schema.validate_report(rep_doc)[0] == []
            _write_json(rep_p, rep_doc); rep_sha = sha256_hex(rep_p.read_bytes())
            cd = content_hash({"group_id": "g1", "prompt_sha256": "a" * 64, "worker_md_sha256": None})
            req_e = {"type": "dispatch.requested", "at": FIXED_AT, "payload": {"dispatch_id": did, "stage": "code", "worker_type": "code", "artifact_kind": "code", "config_digest": cd, "target": tgt}}
            st_e = {"type": "dispatch.started", "at": FIXED_AT, "payload": {"dispatch_id": did, "group_id": "g1", "prompt_sha256": "a" * 64, "config_digest": cd}}
            raw_rec = worker_receipt.code_receipt(rep_doc, rep_sha, [{"cmd": cmd, "exit_code": 1, "output_sha256": rsha}], [], requested=req_e, started=st_e, ended_at=FIXED_AT)
            wr_p = root / f"run/workers/{rid}/receipt.json"; wr_p.parent.mkdir(parents=True, exist_ok=True); wr_p.write_bytes(raw_rec)
            env_rel, env_p = f"run/inbox/{rid}.done.json", root / f"run/inbox/{rid}.done.json"
            _write_json(env_p, {"run_id": rid, "dispatch_id": did, "terminal_state": "ready_to_accept", "duration_s": 1.0, "receipt_path": f"run/workers/{rid}/receipt.json", "report_path": rep_rel, "suggested_action": "supervisor_verify_result", "evidence": {"receipt": sha256_hex(raw_rec), "report": rep_sha}})
            return out_p, env_rel, sha256_hex(env_p.read_bytes())
        def _bind_ledger(ld: ledger_store.Ledger, tid: str, did: str, rid: str, env_rel: str, env_sha: str) -> None:
            sup, tgt = {"role": "supervisor", "id": "sup"}, f"DRW-0001/{tid}"
            ld.append("dispatch.requested", sup, {"kind": "dispatch", "id": did}, {"dispatch_id": did, "kind": "worker", "target": tgt, "runner": {"channel": "fake", "run_id": rid}, "timeout_s": 60, "prompt": {"path": f"dispatch/{tgt}/prompt.md", "sha256": "a" * 64}, "fingerprint": "b" * 64}, at=FIXED_AT)
            ld.append("dispatch.started", sup, {"kind": "dispatch", "id": did}, {"dispatch_id": did, "prompt_sha256": "a" * 64, "runner": {"channel": "fake", "run_id": rid}}, at=FIXED_AT)
            ld.append("dispatch.ended", sup, {"kind": "dispatch", "id": did}, {"dispatch_id": did, "outcome": "returned", "exit_code": 0, "error_class": None, "excerpt": {"envelope_path": env_rel, "envelope_sha256": env_sha}, "tier": 1, "blocked_code": None}, at=FIXED_AT)
            ld.append("task.accepted", sup, {"kind": "task", "id": tgt, "rev": 1}, {"task_id": tid, "drawing_id": "DRW-0001"}, at=FIXED_AT)
        # F05 锁内竞争：两份同字节、同 mtime 的独立红输出在进锁前被替换成硬链接 → confirm 退 2 且零追加
        with tempfile.TemporaryDirectory() as hl_tmp:
            hroot = Path(hl_tmp).resolve(); (hroot / "tests").mkdir(); (hroot / "tests/__init__.py").write_text("", encoding="utf-8")
            (hroot / "tests/test_hl.py").write_text("import unittest\nclass HLCase(unittest.TestCase):\n    def test_a(self): self.assertEqual(1, 1)\n    def test_b(self): self.assertEqual(2, 2)\n", encoding="utf-8")
            c_a, c_b = "{python} -m unittest tests.test_hl.HLCase.test_a", "{python} -m unittest tests.test_hl.HLCase.test_b"
            t2_spec = [{"task_id": "T02", "title": "任务2", "steps": [{"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": c_b, "expect_exit": 1}}, {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": c_b, "expect_exit": 0}}], "done_when": {"evidence": ["C-01", "C-02"], "fail": ["不得假绿"]}, "traces": {"req_refs": ["REQ-195"], "ac_refs": ["AC-221"]}, "declarations": {}}]
            _, hdhash = _mini_repo(hroot, cmd=c_a, task_id="T01", drawing_id="DRW-0001", rev=1, steps=[{"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": c_a, "expect_exit": 1}}, {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": c_a, "expect_exit": 0}}], ev_ids=["C-01", "C-02"], extra_tasks=t2_spec)
            same_b = b"FAIL: same\nRan 1 test in 0.001s\nFAILED (failures=1)\n"
            o1, e1, s1 = _seed_formal_red(hroot, "T01", c_a, same_b, did="D-H1", rid="RUN-H1")
            o2, e2, s2 = _seed_formal_red(hroot, "T02", c_b, same_b, did="D-H2", rid="RUN-H2", mtime_ns=o1.stat().st_mtime_ns)
            hl_l = ledger_store.Ledger(hroot)
            fixture_append(hl_l, "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": "DRW-0001", "rev": 1}, {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": hdhash, "json_hash": hdhash, "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64}, "task_ids": ["T01", "T02"], "milestone": "M1"}, at=FIXED_AT)
            _bind_ledger(hl_l, "T01", "D-H1", "RUN-H1", e1, s1); _bind_ledger(hl_l, "T02", "D-H2", "RUN-H2", e2, s2)
            before_n, real_locked, swapped = len(hl_l.events()), ledger_store.Ledger.locked, [False]
            @contextmanager
            def _hl_locked(inst):
                if not swapped[0] and inst.dir.parent.resolve() == hroot:
                    swapped[0] = True; o2.unlink(); os.link(o1, o2)
                with real_locked(inst): yield
            hbuf = io.StringIO()
            with patch.object(ledger_store.Ledger, "locked", _hl_locked), redirect_stdout(hbuf):
                rc_hl = closure.confirm("M1", hroot, as_json=True, now=FIXED_AT)
            self.assertTrue(swapped[0]); self.assertEqual((rc_hl, len(hl_l.events())), (2, before_n), hbuf.getvalue())
        # N01：完整红证链走正式 _collect——限内红输出两任务全过，换超 16 MiB 并同步绑定后仅 T01 在读 .out 处被拒
        with tempfile.TemporaryDirectory() as n1_tmp:
            nroot = Path(n1_tmp).resolve(); (nroot / "tests").mkdir(); (nroot / "tests/__init__.py").write_text("", encoding="utf-8")
            (nroot / "tests/test_n01.py").write_text("import unittest\nclass N01Case(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1, 1)\n", encoding="utf-8")
            ncmd = "{python} -m unittest tests.test_n01.N01Case.test_ok"
            t2_extra = [{"task_id": "T02", "title": "相邻正常任务", "steps": [{"n": 1, "intent": "green", "run": {"id": "C-01", "cmd": ncmd, "expect_exit": 0}}], "done_when": {"evidence": ["C-01"], "fail": ["不得假绿"]}, "traces": {"req_refs": ["REQ-195"], "ac_refs": ["AC-221"]}, "declarations": {}}]
            _, ndhash = _mini_repo(nroot, cmd=ncmd, task_id="T01", drawing_id="DRW-0001", rev=1, steps=[{"n": 1, "intent": "red", "run": {"id": "C-01", "cmd": ncmd, "expect_exit": 1}}, {"n": 2, "intent": "green", "run": {"id": "C-02", "cmd": ncmd, "expect_exit": 0}}], ev_ids=["C-01", "C-02"], extra_tasks=t2_extra)
            tail_ok = b"\nFAIL: DRW-0001/T01/C-01\nRan 1 test in 0.001s\nFAILED (failures=1)\n"
            for extra_byte, expect_t1 in ((0, True), (1, False)):
                with self.subTest(n01_extra_byte=extra_byte):
                    if (nroot / "ledger").exists(): shutil.rmtree(nroot / "ledger")
                    rbytes = b"#" * (16 * 1024 * 1024 - len(tail_ok) + extra_byte) + tail_ok
                    self.assertEqual(len(rbytes), 16 * 1024 * 1024 + extra_byte)
                    _, nenv, nsha = _seed_formal_red(nroot, "T01", ncmd, rbytes, did=f"D-N1-{extra_byte}", rid=f"RUN-N1-{extra_byte}")
                    nl = ledger_store.Ledger(nroot)
                    fixture_append(nl, "drawing.validated", {"role": "validator", "id": "codist.drawing"}, {"kind": "drawing", "id": "DRW-0001", "rev": 1}, {"drawing_id": "DRW-0001", "revision": 1, "drawing_hash": ndhash, "json_hash": ndhash, "prd": {"id": "PRD-0001", "rev": 1, "hash": "0" * 64}, "task_ids": ["T01", "T02"], "milestone": "M1"}, at=FIXED_AT)
                    _bind_ledger(nl, "T01", f"D-N1-{extra_byte}", f"RUN-N1-{extra_byte}", nenv, nsha)
                    nl.append("task.accepted", {"role": "supervisor", "id": "sup"}, {"kind": "task", "id": "DRW-0001/T02", "rev": 1}, {"task_id": "T02", "drawing_id": "DRW-0001"}, at=FIXED_AT)
                    orig_rbs, hit_out = closure_red_receipt._read_bounded_with_stat, []
                    def _spy_rbs(r, rel, limit=closure_red_receipt._ENVELOPE_LIMIT):
                        if str(rel).endswith("C-01-red.out"): hit_out.append(str(rel))
                        return orig_rbs(r, rel, limit)
                    with patch.object(closure_red_receipt, "_read_bounded_with_stat", side_effect=_spy_rbs):
                        ncol = closure._collect(nroot, "M1", today=FIXED_DAY, strict=False, now=None, check_at=FIXED_AT)
                    self.assertTrue(hit_out)
                    ncurr = {r["task"]: r["ok"] for r in ncol["policy_columns"]["current"]["tasks"]}
                    self.assertEqual((ncurr["DRW-0001/T01"], ncurr["DRW-0001/T02"]), (expect_t1, True), ncol["gaps"])

    def test_native_pytest_integration(self) -> None:
        """R2-05/R2-06/R2-16/F04：实跑原生 pytest（通过、跳过、多例拒、单参数过、assert 失败 vs 方法内延迟导入错/收集错）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); (root / "tests").mkdir(); (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
            (root / "tests" / "test_native_pt.py").write_text(
                "import pytest\n"
                "def test_pt_ok(): assert 1 + 1 == 2\n"
                "@pytest.mark.skip(reason='skip')\ndef test_pt_skip(): assert True\n"
                "@pytest.mark.parametrize('val', ['a', 'b'])\ndef test_pt_param(val): assert val in ('a', 'b')\n"
                "def test_pt_fail(): assert 1 == 2\n"
                "def test_pt_assert_mentions_import(): assert 'ImportError' == 'ValueError'\n"
                "def test_pt_fail_prints_passed():\n    print('1 passed in 0.01s')\n    assert 1 == 2\n"
                "def test_pt_fail_nested_short():\n    print('=== short test summary info ===\\nFAILED nested::t - RuntimeError: inner')\n    assert 1 == 2\n"
                "def test_pt_lazy_import():\n    import nonexistent_mod_for_f04\n    assert True\n"
                "def test_pt_runtime_err(): return 1 / 0\n"
                "def test_pt_runtime_prints():\n    print('AssertionError: fake\\n=== short test summary info ===\\nFAILED nested::t - AssertionError: inner')\n    raise RuntimeError('boom')\n"
                "def test_pt_runtime_note():\n    e = RuntimeError('boom\\nprobe.py:7: AssertionError')\n    e.add_note('probe.py:7: AssertionError')\n    e.add_note('E   AssertionError: fake')\n    raise e\n"
                "def test_pt_runtime_chain_note():\n    e = RuntimeError('boom')\n    e.add_note('During handling of the above exception, another exception occurred:\\n\\nTraceback (most recent call last):\\n  File \"x.py\", line 1\\nAssertionError: fake')\n    raise e\n"
                "def test_pt_assert_interrupted():\n    print('Interrupted')\n    assert False, 'Interrupted'\n"
                "def test_pt_chain_runtime():\n    try:\n        assert 1 == 2\n    except AssertionError:\n        raise RuntimeError('masked')\n", encoding="utf-8")
            (root / "tests" / "test_collect_err.py").write_text("import nonexistent_mod_for_r205\ndef test_never(): assert True\n", encoding="utf-8")
            dhash, rsha, osha = "1" * 64, "2" * 64, "3" * 64
            basis = closure_policy.build_acceptance_basis(drawing_rev=1, drawing_hash=dhash, dispatch_id="D-PT", receipt_sha256=rsha, red_refs=["C-01"], policy_id=closure_policy.CURRENT_POLICY_ID)
            ev_in = {"milestone": "M1", "tasks": [{
                "drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash, "schema": "codist/drawing@7", "task": "T01", "duplicate_step_ids": [],
                "evidence": [
                    {"id": "G-OK", "cmd": "{python} -m pytest -q tests/test_native_pt.py::test_pt_ok", "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 0},
                    {"id": "G-SKIP", "cmd": "{python} -m pytest -q tests/test_native_pt.py::test_pt_skip", "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 1},
                    {"id": "G-MULTI", "cmd": "{python} -m pytest -q tests/test_native_pt.py::test_pt_param", "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 2},
                    {"id": "G-PIN", "cmd": "{python} -m pytest -q tests/test_native_pt.py::test_pt_param[a]", "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 3},
                ],
            }], "acs": []}
            res = closure._run_evidence(ev_in, root)["tasks"]
            self.assertEqual((res["DRW-0001/T01/G-OK"]["runner_passed"], res["DRW-0001/T01/G-SKIP"]["runner_passed"],
                              res["DRW-0001/T01/G-MULTI"]["runner_passed"], res["DRW-0001/T01/G-PIN"]["runner_passed"]), (True, False, False, True))
            for label, cmd, gkey, expect_ok in (
                ("single_ok", "{python} -m pytest -q tests/test_native_pt.py::test_pt_ok", "DRW-0001/T01/G-OK", True),
                ("skip_rejected", "{python} -m pytest -q tests/test_native_pt.py::test_pt_skip", "DRW-0001/T01/G-SKIP", False),
                ("multi_param_rejected", "{python} -m pytest -q tests/test_native_pt.py::test_pt_param", "DRW-0001/T01/G-MULTI", False),
                ("pinned_param_ok", "{python} -m pytest -q tests/test_native_pt.py::test_pt_param[a]", "DRW-0001/T01/G-PIN", True),
            ):
                with self.subTest(pytest_case=label):
                    task = {"drawing": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash, "schema": "codist/drawing@7", "task": "T01", "duplicate_step_ids": [],
                            "evidence": [{"id": "C-01", "cmd": cmd, "expect_exit": 1, "expect_code": None, "intent": "red", "gate_index": 0},
                                         {"id": "C-02", "cmd": cmd, "expect_exit": 0, "expect_code": None, "intent": "green", "gate_index": 1}]}
                    rec = gate_pairing.red_evidence_record(binding={"drawing_id": "DRW-0001", "drawing_rev": 1, "drawing_hash": dhash, "dispatch_id": "D-PT"},
                        task_label="DRW-0001/T01", item=task["evidence"][0], receipt_sha256=rsha, actual_exit=1, output_sha256=osha, evidence_path="dispatch/DRW-0001/T01/run/C-01-red.out")
                    g = res[gkey]
                    f = closure_model.l1_closure({"milestone": "M1", "tasks": [task], "acs": []},
                        {"tasks": {"DRW-0001/T01/C-01": {**g, "exec_id": "exec:1"}, "DRW-0001/T01/C-02": {**g, "exec_id": "exec:2"}}, "red_evidence": {"DRW-0001/T01/C-01": rec}, "acs": {}},
                        task_bases={"DRW-0001/T01": basis})
                    self.assertEqual(not any(item.get("gap") for item in f), expect_ok, f)
            # R3-01/F04/R4-01：同 argv 覆含 -rN/--tb=short/--color=yes、消息提 ImportError、捕获含完整 '1 passed in 0.01s'；混合结果/异常链等拒
            for argv, expect_rc, expect_ok in (
                (["-q", "tests/test_native_pt.py::test_pt_fail"], 1, True), (["-q", "tests/test_native_pt.py::test_pt_assert_mentions_import"], 1, True),
                (["-q", "--tb=short", "-rN", "tests/test_native_pt.py::test_pt_assert_mentions_import"], 1, True), (["-q", "-rN", "tests/test_native_pt.py::test_pt_fail_nested_short"], 1, True),
                (["-q", "tests/test_native_pt.py::test_pt_fail_prints_passed"], 1, True), (["-q", "-s", "tests/test_native_pt.py::test_pt_fail_prints_passed"], 1, True),
                (["-q", "--tb=native", "tests/test_native_pt.py::test_pt_fail_prints_passed"], 1, True), (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_fail_prints_passed"], 1, True), (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_fail"], 1, True),
                (["-q", "--tb=native", "tests/test_native_pt.py::test_pt_fail_nested_short"], 1, True), (["-q", "--tb=native", "tests/test_native_pt.py::test_pt_runtime_prints"], 1, False), (["-q", "tests/test_native_pt.py::test_pt_assert_interrupted"], 1, True),
                (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_runtime_prints"], 1, False), (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_runtime_note"], 1, False), (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_assert_interrupted"], 1, True),
                (["-q", "--tb", "native", "-rN", "tests/test_native_pt.py::test_pt_runtime_note"], 1, False), (["-q", "--tb=native", "tests/test_native_pt.py::test_pt_runtime_note"], 1, False), (["-q", "--tb=native", "-rN", "tests/test_native_pt.py::test_pt_runtime_chain_note"], 1, False),
                (["-q", "--tb=short", "-rN", "tests/test_native_pt.py::test_pt_runtime_note"], 1, False), (["-q", "--color=yes", "tests/test_native_pt.py::test_pt_fail"], 1, True), (["-q", "--tb=native", "tests/test_native_pt.py::test_pt_runtime_chain_note"], 1, False),
                (["-q", "tests/test_native_pt.py::test_pt_lazy_import"], 1, False), (["-q", "tests/test_native_pt.py::test_pt_runtime_err"], 1, False), (["-q", "--tb=no", "-rN", "tests/test_native_pt.py::test_pt_fail"], 1, False),
                (["-q", "tests/test_native_pt.py::test_pt_chain_runtime"], 1, False), (["-q", "-rN", "tests/test_native_pt.py::test_pt_chain_runtime"], 1, False), (["-q", "--tb=short", "-rN", "tests/test_native_pt.py::test_pt_chain_runtime"], 1, False), (["-q", "tests/test_collect_err.py::test_never"], None, False),
            ):
                cmd_s = "{python} -m pytest " + " ".join(argv)
                proc = subprocess.run([sys.executable, "-m", "pytest", *argv], cwd=str(root), capture_output=True)
                if expect_rc is not None: self.assertEqual(proc.returncode, expect_rc, argv)
                else: self.assertNotEqual(proc.returncode, 0, argv)
                self.assertEqual(gate_pairing.runner_output_failed(cmd_s, proc.stdout + b"\n" + proc.stderr), expect_ok, (argv, proc.stdout))
            self.assertFalse(gate_pairing.runner_output_failed("{python} -m pytest -q tests/test_native_pt.py::test_pt_fail", b"F.\nE   assert 1 == 2\nFAILED tests/test_native_pt.py::test_pt_fail - assert 1 == 2\n1 failed, 1 passed in 0.02s\n"))
            # R4-01：--color=yes 同 argv 覆盖真绿与 skip
            for c_node, c_expect in (("test_pt_ok", True), ("test_pt_skip", False)):
                c_argv = ["-q", "--color=yes", f"tests/test_native_pt.py::{c_node}"]
                cp = subprocess.run([sys.executable, "-m", "pytest", *c_argv], cwd=str(root), capture_output=True)
                self.assertEqual(cp.returncode, 0)
                self.assertEqual(gate_pairing.runner_output_passed("{python} -m pytest " + " ".join(c_argv), cp.stdout, cp.stderr), c_expect, cp.stdout)
            # R3-01：展示选项不退化精确节点键（--fulltrace 与 --full-trace 同键）；正式 confirm 覆含 --fulltrace/--disable-warnings/--verbosity=0 等真通过与 skip
            pt_key = gate_pairing.narrow_assertion_key("{python} -m pytest tests/test_native_pt.py::test_pt_ok"); self.assertEqual(pt_key, "pytest:tests/test_native_pt.py::test_pt_ok")
            for disp in ("--fulltrace", "--full-trace", "--verbosity=0", "--no-fold-skipped", "--no-showlocals"):
                self.assertEqual(gate_pairing.narrow_assertion_key(f"{{python}} -m pytest {disp} tests/test_native_pt.py::test_pt_ok"), pt_key, disp)
            for p_cmd, p_ok in (
                ("{python} -m pytest -q --disable-warnings tests/test_native_pt.py::test_pt_ok", True), ("{python} -m pytest --verbosity=0 tests/test_native_pt.py::test_pt_ok", True),
                ("{python} -m pytest -q --fulltrace tests/test_native_pt.py::test_pt_ok", True), ("{python} -m pytest -q --disable-warnings tests/test_native_pt.py::test_pt_skip", False),
                ("{python} -m pytest --verbosity=0 tests/test_native_pt.py::test_pt_skip", False), ("{python} -m pytest -q --fulltrace tests/test_native_pt.py::test_pt_skip", False),
                ("{python} -m pytest -q --no-fold-skipped --no-showlocals tests/test_native_pt.py::test_pt_skip", False), ("{python} -m pytest -q -rN tests/test_native_pt.py::test_pt_skip", False),
            ):
                if (root / "ledger").exists(): shutil.rmtree(root / "ledger")
                _mini_repo(root, cmd=p_cmd, task_id="T01", drawing_id="DRW-0001", rev=1, step_id="C-01")
                pt_l = ledger_store.Ledger(root); pt_l.append("task.accepted", {"role": "supervisor", "id": "sup"}, {"kind": "task", "id": "DRW-0001/T01", "rev": 1}, {"task_id": "T01", "drawing_id": "DRW-0001"}, at=FIXED_AT)
                pt_before, pt_buf = len(pt_l.events()), io.StringIO()
                with redirect_stdout(pt_buf): rc_pt = closure.confirm("M1", root, as_json=True, now=FIXED_AT)
                self.assertEqual((rc_pt, len(pt_l.events())), (0 if p_ok else 2, pt_before + (1 if p_ok else 0)), pt_buf.getvalue())


if __name__ == "__main__":
    unittest.main()
