"""AC-214 (REQ-188) offline verification suite: same-hash gate adjudication (@2 + 4 real consumers)."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

from codist import (
    clock, closure, closure_debt, drawing, gate_adjudication, ledger as ledger_cli,
    ledger_core, ledger_shapes, review_debt, supervisor_brief,
)
from codist.canonical import prd_digest, prd_hash, sha256_hex
from codist.drawing_registry import write_artifact, write_registry
from codist.drawing_schema import drawing_hash
from codist.grant import GrantCli
from codist.ledger_store import Ledger
from tests import change_support as cs
from tests.support import sample_block, sample_markdown
from tests.registration_support import fixture_append

T0 = datetime.fromisoformat("2026-12-01T10:00:00+08:00")
EXPIRY = (T0 + timedelta(days=7)).isoformat()
SUPERVISOR = {"role": "supervisor", "id": "sup-01"}
REVIEWER = {"role": "reviewer", "id": "rev-01"}
CAP_ADJ = "operator@2026-12-01T10:00:00+08:00:authorize-gate-adjudication"
CAP_CLOSE = "operator@2026-12-01T10:10:00+08:00:close-drawing"


def _row_digest(row: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _sample_simple_drawing(drawing_id: str = "DRW-0095", rev: int = 1) -> dict[str, Any]:
    block: dict[str, Any] = {
        "schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": rev,
        "title": "隔离夹具图纸", "milestone": "M10A", "entry": "T01",
        "prd": {"id": "PRD-0001", "rev": 1, "hash": "1" * 64},
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "tasks": [{
            "task_id": "T01", "title": "任务", "kind": "fix", "depends_on": [],
            "prerequisite": ["prd_registered(PRD-0001,1)"],
            "steps": [{"n": 1, "intent": "green", "do": "跑绿门", "expect": "exit 0",
                       "run": {"id": "C-01", "cmd": "{python} -c pass", "expect_exit": 0}}],
            "deliverables": [], "expected": [{"id": "X-01", "kind": "machine", "run": "C-01", "assert": "exit 0"}],
            "done_when": {"evidence": ["C-01"], "fail": ["exit != 0"]}, "must_not": [],
            "traces": {"prd": {"id": "PRD-0001", "rev": 1, "hash": "1" * 64}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "touches": [], "declarations": {"writes": [], "created": [], "modified": [], "owners": [], "authority_of": []},
        }],
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": "2" * 64},
            "layers": [], "forbidden_edges": [], "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
            "modules": [], "entrypoints": [], "wiring": [],
        },
        "forbidden": [".git/**", "ledger/**", "arch/**", "prd/**", "drawings/**"],
        "confirmation": {"by": "operator", "at": T0.isoformat(), "drawing_hash": ""},
    }
    block["confirmation"]["drawing_hash"] = drawing_hash(block)
    return block


class Adjudication(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.ledger = Ledger(self.root)
        self.moment = T0
        self.enterContext(patch.object(clock, "utc_now", side_effect=lambda: self.moment.astimezone(timezone.utc)))
        self.grants = GrantCli(self.root, now=lambda: self.moment)

    def _tick(self, minutes: int = 1) -> str:
        self.moment = self.moment + timedelta(minutes=minutes)
        return self.moment.isoformat()

    def _write_drawing_md(self, block: dict[str, Any]) -> Path:
        path = self.root / "drawings" / f"{block['drawing_id']}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        md = f"# {block['drawing_id']}\n\n```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
        path.write_text(md, encoding="utf-8")
        return path

    def _write_file(self, rel: str, value: Any) -> dict[str, str]:
        target = self.root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)).encode("utf-8")
        target.write_bytes(raw)
        return {"path": rel, "sha256": sha256_hex(raw)}

    def _record_adj_grant(
        self, art: dict[str, Any], code: str, *, expires_at: str = EXPIRY, cap: str = CAP_ADJ,
    ) -> dict[str, Any]:
        self._tick()
        return self.grants.record(
            actor=SUPERVISOR, capability_ref=cap,
            object_kind=art["kind"], object_id=art["id"], revision=art["rev"],
            reason=f"授权对 {art['id']}@{art['rev']} 裁决 {code}",
            expires_at=expires_at,
            scope={"kind": "gate_adjudication@1", "artifact": gate_adjudication.artifact_ref(art), "code": code},
        )

    def _record_v2_adjudication(
        self, art: dict[str, Any], code: str, *, ruling: str = "gate_wrong",
        reason: str = "确认门禁误报，仅对当前哈希生效", actor: dict[str, str] = REVIEWER,
    ) -> dict[str, Any]:
        return self.ledger.append(
            "finding.adjudicated", actor,
            {"kind": art["kind"], "id": art["id"], "rev": art["rev"]},
            {
                "schema": "finding.adjudicated@2", "source": "gate", "code": code,
                "ruling": ruling, "reason": reason, "artifact": dict(art),
            },
            at=self._tick(),
        )

    def _run_drawing_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = drawing.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def _run_closure_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = closure.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def _run_debt_cli(self, argv: list[str]) -> tuple[int, dict[str, Any]]:
        out = io.StringIO()
        with redirect_stdout(out):
            rc = closure_debt.main(argv)
        return rc, json.loads(out.getvalue())

    def _setup_unified_e2e_root(self, *, drawing_id: str = "DRW-9002") -> tuple[dict[str, Any], Path, dict[str, Any], str, dict[str, Any]]:
        """构造单一隔离根：同时支持 drawing register、drawing close、closure check/confirm 与 closure_debt CLI。"""
        prd_block = cs.seed_project(self.root)
        # 里程碑计划：REQ-01 归 M1（本轮真实注册/关图/收口），REQ-02 归 M9（已关基线，供 closure_debt --milestone M10A 核验）
        self._write_file("docs/plan.milestones.json", {
            "schema": "codist/plan-milestones@2",
            "milestones": [{"id": "M1", "title": "夹具收口里程碑", "after": []}, {"id": "M9", "after": []}],
            "requirement_milestone": {"REQ-01": "M1", "REQ-02": "M9"},
        })
        self.ledger.append("milestone.closed", {"role": "validator", "id": "codist.closure"},
                           {"kind": "milestone", "id": "M9"}, {"milestone_id": "M9", "evidence_digest": "9" * 64}, at=self._tick())
        self._write_file("arch/ratchet.json", {})
        self._write_file("arch/layers-allowlist.json", [])
        self._write_file("arch/clock-allowlist.json", [])

        # 构造真实 @7 图纸（挂到 M1，带 dry-run.md 与真实可执行的离线证据脚本，唯一阻断为过期的 RUN-DEBT E_RUN_DEBT_EXPIRED）
        block = cs.base_block(prd_block, drawing_id=drawing_id, revision=1)
        block["milestone"] = "M1"
        for task in block["tasks"]:
            task["prerequisite"] = [f"prd_registered({cs.PRD_ID},{prd_block['revision']})", "milestone_confirmed(M1)"]
        cs.resign(block)
        md_path = cs.write_candidate(self.root, block)
        self._write_file("tests/__init__.py", "")
        self._write_file("tests/test_demo.py", "import unittest\nclass Demo(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n")
        self._write_file("codist/__init__.py", "")
        self._write_file("codist/demo.py", "if __name__ == '__main__': raise SystemExit(0)\n")
        art = {"kind": "drawing", "id": drawing_id, "rev": 1, "hash": drawing_hash(block)}

        self._write_file("drawings/RUN-DEBT.json", {
            "schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-11-29",
            "items": [{
                "drawing": drawing_id, "rev": 1, "task": "T01", "run": "C-01",
                "expected": "X-01", "cmd": "{python} -m unittest tests.test_demo", "reason": "历史纪律缺失", "target_milestone": "M1",
            }],
        })
        debt_row = {
            "artifact": dict(art), "code": "E_RUN_DEBT_EXPIRED",
            "status": "placeholder", "due": "2026-12-01", "owner": "supervisor",
            "reason": "单笔同哈希门禁裁决待对账", "target_milestone": "M10A",
        }
        review_key = f'reviews/REVIEW-DEBT.json#["drawing","{drawing_id}",1]'
        return block, md_path, art, review_key, debt_row

    def _seed_debt_cli_tables(self, review_key: str, debt_row: dict[str, Any], adj_seq: int, proof_ref: dict[str, str]) -> None:
        """在同一 root 补齐 closure_debt.main 所需的全套冻结原表与单笔处置索引（复用同一账本与裁决事件）。"""
        fixture_append(self.ledger, "arch.registered", {"role": "validator", "id": "codist.arch"},
                           {"kind": "arch", "id": "ARCH-0001", "rev": 12},
                           {"arch_id": "ARCH-0001", "revision": 12, "arch_hash": "1" * 64}, at=self._tick())
        prd0 = sample_block()
        tpl = next(ac for ac in prd0["acceptance"] if ac["ac_id"] == "AC-07")
        tpl["verify"].pop("why", None)
        urgent_acs = ("AC-40", "AC-43", "AC-46", "AC-47")
        prd0["requirements"][0]["acceptance"].extend(urgent_acs)
        prd0["acceptance"].extend(dict(copy.deepcopy(tpl), ac_id=a) for a in urgent_acs)
        prd0["confirmation"]["digest"] = prd_digest(prd0["requirements"], prd0["acceptance"])
        self._write_file("prd/PRD-0001.md", sample_markdown(prd0))
        self._write_file("docs/prd-contract-baseline.json", {
            "schema": "codist/prd-contract-baseline@1", "frozen_at": "2026-11-29",
            "prd": {"id": prd0["prd_id"], "revision": prd0["revision"], "hash": prd_hash(prd0)},
            "items": [{"ac_id": a, "rule": "manual_fields", "due": "2026-12-31", "owner": "supervisor", "reason": "离线夹具"} for a in urgent_acs],
        })
        self._write_file("docs/capability-baseline.json", {"schema": "codist/capability-baseline@1", "items": []})
        self._write_file("dispatch/M1/manual.jsonl", "")
        placeholders = [
            {"artifact": {"kind": "drawing", "id": f"DRW-{i:04}", "rev": 1, "hash": "0" * 64},
             "status": "placeholder", "due": "2025-12-31", "owner": "supervisor", "reason": "历史占位", "target_milestone": "M9"}
            for i in range(1, 47)
        ]
        # 冻结基线只含 46 条历史占位；提交后再追加本笔待核债（与 test_m10_debt 规约一致）
        self._write_file("reviews/REVIEW-DEBT.json", {"schema": "codist/review-debt@1", "items": placeholders})
        git = lambda *a: subprocess.run(["git", *a], cwd=self.root, check=True, capture_output=True, text=True, timeout=10).stdout.strip()
        git("init", "--quiet", "--template=")
        git("-c", "core.autocrlf=false", "add", "--", *closure_debt.PATHS.values())
        tree = git("write-tree")
        frozen_rev = git("-c", "user.name=Fixture", "-c", "user.email=offline@example.invalid", "commit-tree", tree, "-m", "frozen")
        self.enterContext(patch.object(closure_debt, "FROZEN_REV", frozen_rev))
        self._write_file("reviews/REVIEW-DEBT.json", {"schema": "codist/review-debt@1", "items": [*placeholders, debt_row]})
        disp_ref = self._write_file("proof/debt-disposition.json", {
            "schema": "codist/debt-disposition@1", "kind": "adjudicated",
            "debt": review_key, "debt_sha256": _row_digest(debt_row),
            "event_seq": adj_seq, "evidence": proof_ref,
        })
        self._write_file(closure_debt.DISPOSITIONS, {review_key: {"disposition": disp_ref}})

    # ---------------------------------------------------------------- AC-214/c1 (C-26)
    def test_adjudication_unblocks_same_hash(self) -> None:
        # 单一隔离根 self.root + 单一账本 + 单一图纸 DRW-9002 rev1 + 同一 E_RUN_DEBT_EXPIRED 裁决事件链贯穿四条真实入口
        block, md_path, art, review_key, debt_row = self._setup_unified_e2e_root(drawing_id="DRW-9002")

        # === 真实入口 1：图纸注册（codist.drawing register --stage full） ===
        rc, out, _ = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 2)
        raw_findings = json.loads(out)
        self.assertEqual([f["code"] for f in raw_findings if f.get("severity") == "block"], ["E_RUN_DEBT_EXPIRED"])

        # 非 reviewer 落账 → 角色表拒绝（E_CAPABILITY）
        with self.assertRaises(ledger_core.CapabilityError) as cap_err:
            self._record_v2_adjudication(art, "E_RUN_DEBT_EXPIRED", actor=SUPERVISOR)
        self.assertEqual(cap_err.exception.code, "E_CAPABILITY")

        # 仅有 @2 但缺操作员 grant → 仍阻断（退出 2）
        self._record_v2_adjudication(art, "E_RUN_DEBT_EXPIRED")
        rc, _, _ = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 2, "缺操作员授权时不得解除阻断")

        # 补上恰好一条操作员 grant + review_wrong → 仍不得解除机器门禁
        grant_shared = self._record_adj_grant(art, "E_RUN_DEBT_EXPIRED")
        self._record_v2_adjudication(art, "E_RUN_DEBT_EXPIRED", ruling="review_wrong", reason="仅校准")
        rc, _, _ = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 2, "review_wrong 不得解除机器门禁阻断")

        # 落唯一 gate_wrong @2（同制品同哈希同码）→ 注册成功且原 finding 单列保留
        adj_shared = self._record_v2_adjudication(art, "E_RUN_DEBT_EXPIRED", ruling="gate_wrong")
        rc, out, err = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 0, f"同哈希裁决应放行注册，实得 stderr={err} stdout={out}")
        reg_result = json.loads(out)
        adj_entries = [row for row in reg_result if row.get("kind") == "gate_adjudication"]
        self.assertEqual(len(adj_entries), 1)
        self.assertEqual(adj_entries[0]["ruling"], "gate_wrong")
        self.assertEqual(adj_entries[0]["code"], "E_RUN_DEBT_EXPIRED")
        self.assertEqual(adj_entries[0]["artifact"], art)
        self.assertEqual(adj_entries[0]["adjudication_seq"], adj_shared["seq"])
        self.assertEqual(adj_entries[0]["grant_seq"], grant_shared["seq"])
        self.assertEqual(adj_entries[0]["finding"]["code"], "E_RUN_DEBT_EXPIRED")
        self.assertEqual(adj_entries[0]["finding"]["severity"], "block")
        self.assertTrue(any(ev["type"] == "drawing.validated" and ev["payload"]["drawing_id"] == "DRW-9002" for ev in self.ledger.verified_events()))

        # === 真实入口 2：关图（codist.drawing close 锁内重读磁盘并复用同一裁决事件链） ===
        self.ledger.append("task.accepted", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1},
                           {"task_id": "T01", "drawing_id": "DRW-9002"}, at=self._tick())
        rc, out, err = self._run_drawing_cli([
            "close", str(md_path), "--reason", "同哈希裁决关图",
            "--capability-ref", CAP_CLOSE, "--root", str(self.root),
        ])
        self.assertEqual(rc, 0, f"同哈希裁决应放行关图，实得 stderr={err}")
        self.assertIn("drawing.closed DRW-9002 rev1", out)
        self.assertTrue(any(ev["type"] == "drawing.closed" and ev["payload"]["drawing_id"] == "DRW-9002" for ev in self.ledger.verified_events()))

        # === 真实入口 3：里程碑收口（codist.closure check / confirm，复用同一 root/图纸/裁决事件） ===
        with patch.object(closure, "_load_prd", return_value=cs.tiny_prd()):
            rc, out, err = self._run_closure_cli(["check", "--milestone", "M1", "--root", str(self.root), "--now", self._tick(), "--json"])
            self.assertEqual(rc, 0, f"同哈希裁决应放行收口: {out} {err}")
            after_report = json.loads(out)
            self.assertTrue(after_report["ok"])
            self.assertEqual(after_report["gaps"], [])
            self.assertEqual(len(after_report["adjudicated"]), 1)
            self.assertEqual(after_report["adjudicated"][0]["kind"], "gate_adjudication")
            self.assertEqual(after_report["adjudicated"][0]["adjudication_seq"], adj_shared["seq"])
            self.assertEqual(after_report["adjudicated"][0]["grant_seq"], grant_shared["seq"])
            self.assertEqual(after_report["adjudicated"][0]["finding"]["code"], "E_RUN_DEBT_EXPIRED")
            self.assertTrue(after_report["adjudicated"][0]["finding"]["gap"])
            self.assertTrue(any(e.get("kind") == "gate_adjudication" and e.get("finding", {}).get("code") == "E_RUN_DEBT_EXPIRED" for e in after_report["evidence"]))
            self.assertTrue(all(e.get("kind") != "gate_adjudication" for e in after_report["columns"]["verified"]))
            self.assertTrue(any(f.get("code") == "E_RUN_DEBT_EXPIRED" and f.get("adjudicated_by_seq") == adj_shared["seq"] for f in after_report["findings"]))

            rc, out, err = self._run_closure_cli(["confirm", "--milestone", "M1", "--root", str(self.root), "--now", self._tick(), "--json"])
            self.assertEqual(rc, 0, f"closure confirm failed: {out} {err}")
            self.assertTrue(json.loads(out)["appended"])

        # === 真实入口 4：债务对账完整 CLI（codist.closure_debt.main，复用同一 root/账本/图纸/裁决事件） ===
        proof_ref = self._write_file("proof/gate-proof.json", {"note": "independent-proof-bytes"})
        self.assertNotEqual(proof_ref["sha256"], art["hash"])
        self._seed_debt_cli_tables(review_key, debt_row, adj_shared["seq"], proof_ref)
        _, debt_report = self._run_debt_cli(["--root", str(self.root), "--milestone", "M10A", "--now", "2026-12-02"])
        self.assertEqual(debt_report["dispositions"][review_key]["status"], "adjudicated", debt_report["findings"])
        self.assertEqual(debt_report["dispositions"][review_key]["adjudication"]["kind"], "gate_adjudication")
        self.assertEqual(debt_report["dispositions"][review_key]["adjudication"]["adjudication_seq"], adj_shared["seq"])
        self.assertEqual(debt_report["dispositions"][review_key]["adjudication"]["finding"], debt_row)
        self.assertFalse(any(f.get("subject") == review_key for f in debt_report["findings"]))

        # 多条有效授权（2 条）→ 拒绝（只允许恰好一条）
        self._record_adj_grant(art, "E_RUN_DEBT_EXPIRED", cap="operator@2026-12-01T10:20:00+08:00:dup-grant")
        proj_dup, err_dup = gate_adjudication.decide(
            self.ledger.verified_events(), adj_shared,
            expected_artifact=art, expected_code="E_RUN_DEBT_EXPIRED",
            check_at=self._tick(), finding=raw_findings[0], require_registered=True,
        )
        self.assertIsNone(proj_dup)
        self.assertIn("多条有效裁决授权", err_dup[1])

    # ---------------------------------------------------------------- AC-214/c2 (C-27)
    def test_adjudication_bound_to_hash(self) -> None:
        # 单一隔离根 self.root + 单一账本 + 单一图纸 + 同一 E_RUN_DEBT_EXPIRED 裁决链：H1 放行后改盘上 1 字节（proof 不变）
        block, md_path, art_h1, review_key, debt_row = self._setup_unified_e2e_root(drawing_id="DRW-9003")
        self._record_adj_grant(art_h1, "E_RUN_DEBT_EXPIRED")
        adj_h1 = self._record_v2_adjudication(art_h1, "E_RUN_DEBT_EXPIRED", ruling="gate_wrong")
        rc, out, err = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 0, f"H1 注册应成功: {out} {err}")
        self.ledger.append("task.accepted", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1},
                           {"task_id": "T01", "drawing_id": "DRW-9003"}, at=self._tick())

        # 独立 proof 文件保持不变（证明 proof sha256 不能冒充制品哈希）
        proof_ref = self._write_file("proof/unchanged-proof.json", {"proof": "unchanged"})

        # 保存 H1 的旧内存块（用于复现 TOCTOU 竞态：读盘后、关图锁前改盘 1 字节）
        stale_h1_block = copy.deepcopy(block)

        # 改盘上图纸正本 1 个字节（title 末尾追加 '!'），重签得到新哈希 H2 != H1
        tampered = copy.deepcopy(block)
        tampered["title"] = block["title"] + "!"
        cs.resign(tampered)
        self.assertNotEqual(drawing_hash(tampered), art_h1["hash"])
        self._write_drawing_md(tampered)

        # 1) 注册路径：改 1 字节后的候选图纸无法借 H1 裁决注册（真实 E_RUN_DEBT_EXPIRED 阻断）
        rc, out, _ = self._run_drawing_cli(["register", str(md_path), "--stage", "full", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 2, "制品改 1 字节后，注册消费路径必须失效并阻断")
        self.assertIn("E_RUN_DEBT_EXPIRED", {f["code"] for f in json.loads(out) if f.get("severity") == "block"})

        # 2a) 关图 CLI 路径：锁内复核失效，报 E_FIELD_MISSING 且不写 drawing.closed
        rc, _, err = self._run_drawing_cli([
            "close", str(md_path), "--reason", "漂移后尝试关图",
            "--capability-ref", CAP_CLOSE, "--root", str(self.root),
        ])
        self.assertEqual(rc, 2)
        self.assertIn("E_FIELD_MISSING", err)

        # 2b) 关图 TOCTOU 竞态路径：传入旧内存 H1 block，锁内重读磁盘发现已变为 H2 → 必须拒并报 E_FIELD_MISSING
        with self.assertRaises(ledger_core.LedgerError) as toctou_err:
            drawing.close_drawing(stale_h1_block, self.root, reason="TOCTOU 尝试关图", capability_ref=CAP_CLOSE)
        self.assertIn("E_FIELD_MISSING", str(toctou_err.exception))

        # 2c) 关图正本缺失/删除路径：删掉磁盘 drawings/DRW-9003.md 后传入旧内存 H1 block → 不得回退旧哈希，必须报 E_FIELD_MISSING
        md_path.unlink()
        try:
            with self.assertRaises(ledger_core.LedgerError) as missing_err:
                drawing.close_drawing(stale_h1_block, self.root, reason="删正本后尝试关图", capability_ref=CAP_CLOSE)
            self.assertIn("E_FIELD_MISSING", str(missing_err.exception))
        finally:
            self._write_drawing_md(tampered)
        self.assertFalse(any(ev["type"] == "drawing.closed" for ev in self.ledger.verified_events()))

        # 3) 里程碑收口路径：更新产物/registry 为 H2 后，H1 裁决失效，E_RUN_DEBT_EXPIRED 保持 gap=True
        write_artifact(self.root, tampered)
        write_registry(self.root, [{"drawing_id": "DRW-9003", "revision": 1, "drawing_hash": drawing_hash(tampered),
                                    "prd_hash": tampered["prd"]["hash"], "at": self.moment.isoformat()}])
        with patch.object(closure, "_load_prd", return_value=cs.tiny_prd()):
            rc, out, _ = self._run_closure_cli(["check", "--milestone", "M1", "--root", str(self.root), "--now", self._tick(), "--json"])
        self.assertEqual(rc, 2)
        c_report = json.loads(out)
        self.assertFalse(c_report["ok"])
        self.assertEqual(c_report["adjudicated"], [])
        self.assertIn("E_RUN_DEBT_EXPIRED", {g["code"] for g in c_report["gaps"]})

        # 4) 债务对账完整 CLI 路径（proof 未变，但磁盘图纸改了 1 字节）→ E_FIELD_MISSING 阻断且原债保留
        self._seed_debt_cli_tables(review_key, debt_row, adj_h1["seq"], proof_ref)
        _, debt_report = self._run_debt_cli(["--root", str(self.root), "--milestone", "M10A", "--now", "2026-12-02"])
        self.assertEqual(debt_report["dispositions"][review_key]["status"], "blocked")
        key_findings = [f for f in debt_report["findings"] if f.get("subject") == review_key]
        self.assertTrue(key_findings)
        self.assertEqual(key_findings[0]["code"], "E_FIELD_MISSING")

        # 原 @2 事件仍在账本中可审计，纯函数直接核对返回 E_FIELD_MISSING
        proj, err_tuple = gate_adjudication.decide(
            self.ledger.verified_events(), adj_h1,
            expected_artifact={**art_h1, "hash": drawing_hash(tampered)},
            expected_code="E_RUN_DEBT_EXPIRED", check_at=self._tick(), finding=debt_row, require_registered=True,
        )
        self.assertIsNone(proj)
        self.assertEqual(err_tuple[0], "E_FIELD_MISSING")
        self.assertEqual(self.ledger.verify(), len(self.ledger.verified_events()))

    # ---------------------------------------------------------------- AC-214/c3 (C-28)
    def test_unadjudicable_codes_rejected(self) -> None:
        block = _sample_simple_drawing(drawing_id="DRW-0095", rev=1)
        art = {"kind": "drawing", "id": "DRW-0095", "rev": 1, "hash": drawing_hash(block)}

        four_classes = (
            ("ledger_integrity_cas", ("E_LEDGER_MISSING", "E_SEGMENT_TAMPERED", "E_HEAD_MISMATCH", "E_LEDGER_SCHEMA", "E_LEDGER_BUSY", "BLOCK_LEDGER_UNRECOVERABLE")),
            ("artifact_hash_binding", ("E_PRD_HASH_MISMATCH", "E_ARCH_PIN_HASH", "E_CONFIRMATION_STALE", "E_REVISION_REWRITTEN", "E_REGISTRY_DRIFT")),
            ("auth_capability", ("E_CAPABILITY", "E_CONFIRMATION_MISSING", "BLOCK_AUTH_REQUIRED", "BLOCK_CONFIRM_REQUIRED")),
            ("req178_forbidden_zone", ("E_PRD_COSIGN", "E_LAYER_VIOLATION", "E_TECH_SUBSET", "E_SCOPE_FROZEN", "E_AMEND_OUT_OF_SCOPE", "BLOCK_SCOPE_CHANGE", "BLOCK_AMEND_BUDGET", "BLOCK_REVIEW_WAIVER", "BLOCK_VERDICT_CONFLICT")),
        )
        for category, codes_list in four_classes:
            for code in codes_list:
                with self.subTest(category=category, code=code):
                    self.assertEqual(gate_adjudication.unadjudicable_category(code), category)
                    with self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                        self._record_v2_adjudication(art, code)
                    self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                    with self.assertRaises(ledger_core.PayloadSchemaError):
                        self._record_adj_grant(art, code)

        for fake in ("F-001", "fid:review-1", "custom text", "W_ARCH_SCOPE"):
            with self.subTest(fake_code=fake), self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                self._record_v2_adjudication(art, fake)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

        alias_cases = (
            ("E_CUSTOM_CAS_CONFLICT", {"code": "E_CUSTOM_CAS_CONFLICT"}, "ledger_integrity_cas"),
            ("E_WRAPPER_01", {"code": "E_WRAPPER_01", "category": "artifact_hash_binding", "message": "制品哈希不匹配"}, "artifact_hash_binding"),
            ("E_WRAPPER_02", {"code": "E_WRAPPER_02", "rule": "capability_denied", "message": "权限不足"}, "auth_capability"),
            ("E_WRAPPER_03", {"code": "E_WRAPPER_03", "zone": "prd_sign", "message": "PRD 超范围共签"}, "req178_forbidden_zone"),
            ("E_WRAPPER_04", {"code": "E_WRAPPER_04", "rule": "adr_deleted", "message": "删改 ADR 与层边"}, "req178_forbidden_zone"),
            ("E_WRAPPER_05", {"code": "E_WRAPPER_05", "rule": "waive_p2", "message": "豁免 P2 / 改 REQ-39 上限"}, "req178_forbidden_zone"),
            ("E_WRAPPER_06", {"code": "E_WRAPPER_06", "zone": "second_argue", "message": "二次 argue 冲突"}, "req178_forbidden_zone"),
        )
        for alias_code, finding_obj, expected_cat in alias_cases:
            with self.subTest(alias=alias_code, expected_cat=expected_cat):
                self.assertEqual(gate_adjudication.unadjudicable_category(alias_code, finding_obj), expected_cat)
                fake_ev = {
                    "seq": 99, "at": self._tick(), "type": "finding.adjudicated",
                    "actor": REVIEWER, "object": {"kind": "drawing", "id": "DRW-0095", "rev": 1},
                    "payload": {
                        "schema": "finding.adjudicated@2", "source": "gate", "code": alias_code,
                        "ruling": "gate_wrong", "reason": "尝试别名绕过", "artifact": art,
                    },
                }
                proj, err = gate_adjudication.decide(
                    [fake_ev], fake_ev, expected_artifact=art, expected_code=alias_code,
                    check_at=self._tick(), finding=finding_obj, require_registered=False,
                )
                self.assertIsNone(proj)
                self.assertEqual(err[0], "E_LEDGER_SCHEMA")
                updated, adj = gate_adjudication.fold_findings(
                    [fake_ev], [{**finding_obj, "severity": "block"}],
                    artifact_resolver=lambda _: art, check_at=self._tick(), require_registered=False,
                )
                self.assertEqual(adj, [])
                self.assertEqual(updated[0]["severity"], "block")

    # ---------------------------------------------------------------- AC-214/c4 (C-29)
    def test_gate_wrong_creates_todo(self) -> None:
        for rev in (1, 2, 3):
            blk = _sample_simple_drawing(drawing_id=f"DRW-010{rev}", rev=1)
            art = {"kind": "drawing", "id": blk["drawing_id"], "rev": 1, "hash": drawing_hash(blk)}
            self._record_adj_grant(art, "E_ARCH_RATCHET_GROWTH")
            self._record_v2_adjudication(art, "E_ARCH_RATCHET_GROWTH", ruling="gate_wrong", reason=f"第 {rev} 次误报")
            self._record_adj_grant(art, "E_TEACHING_MISSING")
            self._record_v2_adjudication(art, "E_TEACHING_MISSING", ruling="review_wrong", reason=f"评审偏差 {rev}")

            events = self.ledger.verified_events()
            todos = gate_adjudication.gate_wrong_todos(events, at=self.moment)
            escs = gate_adjudication.brief_escalations(events, at=self.moment)
            cals = gate_adjudication.rubric_calibrations(events, at=self.moment)
            self.assertEqual(len(todos), rev)
            self.assertEqual(len(cals), rev)
            for todo in todos:
                self.assertTrue(isinstance(todo["owner"], str) and todo["owner"].strip())
                self.assertRegex(todo["due"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertEqual(todo["code"], "E_ARCH_RATCHET_GROWTH")
            if rev < 3:
                self.assertEqual(escs, [], "不足 3 次不得提前升级")
            else:
                self.assertEqual(len(escs), 1)
                self.assertEqual(escs[0]["code"], "E_ARCH_RATCHET_GROWTH")
                self.assertEqual(escs[0]["count"], 3)

        events = self.ledger.verified_events()
        before_count = len(events)
        ctx = supervisor_brief.extract_context(events, at=self.moment)
        self.assertEqual(len(ctx.gate_todos), 3)
        self.assertEqual(len(ctx.gate_escalations), 1)
        self.assertEqual(ctx.gate_escalations[0]["code"], "E_ARCH_RATCHET_GROWTH")
        self.assertEqual(len(ctx.rubric_calibrations), 3)
        self.assertTrue(all(item["code"] == "E_TEACHING_MISSING" for item in ctx.rubric_calibrations))

        intent = supervisor_brief.BriefIntent(
            trigger="stage_close", status="M10A 巡检", next_step="处理升级的门禁误报", registered_at=self.moment.isoformat(),
        )
        rendered = supervisor_brief.render_brief(intent, ctx, at=self.moment)
        self.assertIn("升级：E_ARCH_RATCHET_GROWTH gate_wrong 累计 3 次", rendered)
        self.assertIn("待办：E_ARCH_RATCHET_GROWTH", rendered)
        self.assertIn("校准：E_TEACHING_MISSING review_wrong", rendered)
        self.assertNotIn("升级：E_TEACHING_MISSING", rendered)
        self.assertNotIn("待办：E_TEACHING_MISSING", rendered)

        replayed = [*events, *events]
        self.assertEqual(gate_adjudication.gate_wrong_todos(replayed, at=self.moment), gate_adjudication.gate_wrong_todos(events, at=self.moment))
        self.assertEqual(gate_adjudication.brief_escalations(replayed, at=self.moment), gate_adjudication.brief_escalations(events, at=self.moment))
        self.assertEqual(gate_adjudication.rubric_calibrations(replayed, at=self.moment), gate_adjudication.rubric_calibrations(events, at=self.moment))
        self.assertEqual(len(self.ledger.verified_events()), before_count)

    # ---------------------------------------------------------------- AC-214/c5 (C-30)
    def test_legacy_events_still_valid(self) -> None:
        block = _sample_simple_drawing(drawing_id="DRW-0096", rev=1)
        art = {"kind": "drawing", "id": "DRW-0096", "rev": 1, "hash": drawing_hash(block)}

        v1_payload = {
            "fid": "F-LEGACY-001", "verdict": "dismissed", "reason": "golden fixture v1 评审裁决",
            "review_id": "RV-GOLDEN-01", "adjudicator": "supervisor", "report_sha256": "a" * 64,
        }
        v1_ev = self.ledger.append("finding.adjudicated", REVIEWER, {"kind": "review", "id": "RV-GOLDEN-01"}, v1_payload, at=self._tick())

        self._record_adj_grant(art, "E_ARCH_RATCHET_GROWTH")
        v2_ev = self._record_v2_adjudication(art, "E_ARCH_RATCHET_GROWTH", ruling="gate_wrong")
        self.assertNotIn("fid", v2_ev["payload"])
        self.assertNotIn("verdict", v2_ev["payload"])

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = ledger_cli.main(["verify", "--full", "--root", str(self.root)])
        self.assertEqual(rc, 0, f"ledger verify --full failed: {out.getvalue()} {err.getvalue()}")
        self.assertEqual(review_debt.adjudicated_ids(self.root), {"f-legacy-001"})

        for bad_payload in (
            {**v2_ev["payload"], "fid": "F-FORBIDDEN"},
            {**v2_ev["payload"], "verdict": "dismissed"},
            {**v1_payload, "source": "gate"},
            {**v1_payload, "ruling": "gate_wrong"},
            {**v2_ev["payload"], "schema": "finding.adjudicated@99"},
        ):
            with self.subTest(bad_payload=bad_payload), self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                ledger_core.validate_payload("finding.adjudicated", bad_payload)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

        proj, err_v1 = gate_adjudication.decide(
            self.ledger.verified_events(), v1_ev,
            expected_artifact=art, expected_code="E_ARCH_RATCHET_GROWTH",
            check_at=self._tick(), finding={"code": "E_ARCH_RATCHET_GROWTH"}, require_registered=False,
        )
        self.assertIsNone(proj)
        self.assertEqual(err_v1[0], "E_LEDGER_SCHEMA")
        self.assertIn("finding.adjudicated", ledger_shapes.SHAPES)
        self.assertEqual(set(ledger_shapes.SHAPES["finding.adjudicated"].required), {"fid", "verdict", "reason"})


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
