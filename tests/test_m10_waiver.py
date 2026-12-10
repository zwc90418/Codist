"""AC-211 (REQ-185) offline verification suite: evidence.waived nature waiver."""

from __future__ import annotations

import copy, io, json, tempfile, unittest
from contextlib import contextmanager, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

from codist import clock, closure, closure_debt, closure_model, drawing, drawing_archive, evidence_waiver, ledger_core, ledger_shapes, ledger_store, ledger_write_tx, run_debt, waiver_receipt_model, waiver_snapshot
from codist.canonical import canonical_bytes, content_hash, prd_digest, prd_hash, sha256_hex
from codist.drawing_registry import artifact_bytes, write_artifact, write_registry
from codist.drawing_schema import drawing_hash
from codist.grant import GrantCli
from codist.ledger_store import Ledger
from tests import change_support as cs
from tests.registration_support import fixture_append

T0 = datetime.fromisoformat("2026-12-01T10:00:00+08:00")
EXPIRY = (T0 + timedelta(days=7)).isoformat()
SUPERVISOR = {"role": "supervisor", "id": "sup-01"}
REVIEWER = {"role": "reviewer", "id": "rev-01"}
VALIDATOR = {"role": "validator", "id": "codist.drawing"}
CAP_REVIEW = "operator@2026-12-01T10:00:00+08:00:authorize-nature-review"
CAP_WAIVE = "operator@2026-12-01T10:05:00+08:00:authorize-waiver"


def _sample_drawing_block(
    drawing_id: str = "DRW-0091", rev: int = 1, milestone: str = "M1",
    cmd: str = "{python} -c pass", expect_exit: int = 0,
    extra_steps: list[dict[str, Any]] | None = None,
    extra_tasks: list[dict[str, Any]] | None = None,
    prd_hash_hex: str = "1" * 64,
) -> dict[str, Any]:
    steps = [{
        "n": 1, "intent": "green", "do": "跑绿门", "expect": "绿门通过",
        "run": {"id": "C-01", "cmd": cmd, "expect_exit": expect_exit},
    }]
    if extra_steps:
        steps.extend(extra_steps)
    tasks = [{
        "task_id": "T01", "title": "隔离夹具任务", "kind": "fix", "depends_on": [],
        "prerequisite": ["prd_registered(PRD-0001,1)"], "steps": steps, "deliverables": [],
        "expected": [{"id": "X-01", "kind": "machine", "run": "C-01", "assert": "exit 0"}],
        "done_when": {"evidence": ["C-01"], "fail": ["exit != 0"]}, "must_not": [],
        "traces": {"prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash_hex}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
        "touches": [], "declarations": {"writes": [], "created": [], "modified": [], "owners": [], "authority_of": []},
    }]
    if extra_tasks: tasks.extend(extra_tasks)
    return {
        "schema": "codist/drawing@7", "drawing_id": drawing_id, "revision": rev, "title": "隔离夹具图纸",
        "milestone": milestone, "entry": "T01", "prd": {"id": "PRD-0001", "rev": 1, "hash": prd_hash_hex},
        "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]}, "tasks": tasks,
        "architecture": {
            "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": "2" * 64},
            "layers": [], "forbidden_edges": [], "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
            "modules": [], "entrypoints": [], "wiring": [],
        },
        "forbidden": [".git/**", "ledger/**", "arch/**", "prd/**", "drawings/**"],
        "confirmation": {"by": "supervisor", "at": T0.isoformat(), "capability_ref": "operator@2026-12-01T10:00:00+08:00:fixture-confirm", "drawing_hash": ""},
    }


def _finalize_block(block: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(block)
    if "confirmation" in out:
        out["confirmation"]["drawing_hash"] = drawing_hash(out)
    return out


def _write_json(path: Path, data: Any, *, root: Path | None = None) -> dict[str, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = canonical_bytes(data)
    path.write_bytes(raw)
    rel = path.relative_to(root).as_posix() if root is not None else path.name
    return {"path": rel, "sha256": sha256_hex(raw)}


class Waiver(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.ledger = Ledger(self.root); self.moment = T0
        self.enterContext(patch.object(clock, "utc_now", side_effect=lambda: self.moment.astimezone(timezone.utc)))
        self.grants = GrantCli(self.root, now=lambda: self.moment)

    def _seed_run_debt(self, block: dict[str, Any], *, due: str = "2026-11-29") -> str:
        path = self.root / "drawings/RUN-DEBT.json"; path.parent.mkdir(parents=True, exist_ok=True)
        existing = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {"items": []}
        step, t0 = block["tasks"][0]["steps"][0], block["tasks"][0]
        item = {"drawing": block["drawing_id"], "rev": block["revision"], "task": t0["task_id"], "run": step["run"]["id"],
                "expected": t0["expected"][0]["id"] if t0.get("expected") else "X-01", "cmd": step["run"]["cmd"], "reason": "历史纪律缺失", "target_milestone": block["milestone"]}
        items = [r for r in existing.get("items", []) if (r.get("drawing"), r.get("rev"), r.get("task"), r.get("run")) != (item["drawing"], item["rev"], item["task"], item["run"])] + [item]
        path.write_text(json.dumps({"schema": "codist/run-debt@1", "owner": "supervisor", "due": due, "items": items}, ensure_ascii=False), encoding="utf-8")
        debt = run_debt.load(self.root)
        m = next(it for it in debt.items if (it.drawing, it.rev, it.task, it.run) == (item["drawing"], item["rev"], item["task"], item["run"]))
        return closure_model.finding_hash({"level": "L0", "code": "E_RUN_DEBT_EXPIRED", "subject": f"{m.drawing}/{m.task}/{m.run}", "detail": run_debt.expired_message(m, debt)})

    def _snapshot_ledger(self) -> tuple[int, bytes | None, bytes | None]:
        seg = self.ledger.path.read_bytes() if self.ledger.path.is_file() else None
        head = self.ledger.head_path.read_bytes() if self.ledger.head_path.is_file() else None
        count = len(self.ledger.events()) if seg is not None else 0
        return count, seg, head

    def _assert_zero_side_effects(self, before: tuple[int, bytes | None, bytes | None]) -> None:
        self.assertEqual(self._snapshot_ledger(), before, "拒绝后不得产生任何账本副作用")

    def _tick(self, minutes: int = 1) -> str:
        self.moment = self.moment + timedelta(minutes=minutes)
        return self.moment.isoformat()

    def _write_drawing_md(self, block: dict[str, Any]) -> Path:
        path = self.root / "drawings" / f"{block['drawing_id']}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        md = f"# {block['drawing_id']}\n\n```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
        path.write_text(md, encoding="utf-8")
        return path

    def _write_prd(self, green_cmd: str = "{python} -c pass", *, verify=None) -> tuple[dict[str, Any], str]:
        prd_block: dict[str, Any] = {
            "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "隔离里程碑夹具",
            "requirements": [{"req_id": "REQ-01", "statement": "绿门通过", "acceptance": ["AC-01"]}],
            "acceptance": [{"ac_id": "AC-01", "req_refs": ["REQ-01"], "criterion": "绿门命令退出 0",
                            "verify": verify or {"kind": "command", "cmd": green_cmd, "expect_exit": 0}}],
            "out_of_scope": [{"item": "none", "reason": "fixture"}], "open_questions": [],
            "confirmation": {"by": "operator", "at": T0.isoformat(), "digest": ""},
        }
        prd_block["confirmation"]["digest"] = prd_digest(prd_block["requirements"], prd_block["acceptance"])
        phash = prd_hash(prd_block)
        (self.root / "prd").mkdir(parents=True, exist_ok=True)
        (self.root / "prd/PRD-0001.md").write_text("# PRD-0001\n\n```codist-prd\n" + json.dumps(prd_block, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
        fixture_append(self.ledger, "prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": 1},
            {"prd_id": "PRD-0001", "revision": 1, "prd_hash": phash, "digest": prd_block["confirmation"]["digest"],
             "title": prd_block["title"], "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": T0.isoformat()}, at=self._tick())
        return prd_block, phash

    def _register_drawing(self, block: dict[str, Any], *, accept_task: bool = True, write_md: bool = True) -> dict[str, Any]:
        block = _finalize_block(block)
        if write_md: self._write_drawing_md(block)
        dhash, art_bytes = drawing_hash(block), canonical_bytes(block)
        fixture_append(self.ledger, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]},
            {"drawing_id": block["drawing_id"], "revision": block["revision"], "drawing_hash": dhash, "json_hash": sha256_hex(art_bytes),
             "prd": block["prd"], "task_ids": [t["task_id"] for t in block["tasks"]], "milestone": block["milestone"]}, at=self._tick())
        if accept_task:
            self.ledger.append("task.accepted", SUPERVISOR, {"kind": "task", "id": "T01", "rev": block["revision"]},
                               {"task_id": "T01", "drawing_id": block["drawing_id"]}, at=self._tick())
        return {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"], "hash": dhash}

    def _record_stage_grant(
        self, artifact: dict[str, Any], fhash: str, *, stage: str | None,
        review_id: str | None = None, review_digest: str | None = None, rerun_digest: str | None = None,
        expires_at: str = EXPIRY, cap: str | None = None,
    ) -> dict[str, Any]:
        scope: dict[str, Any] = {"kind": "evidence_waiver@1", "artifact": evidence_waiver.artifact_ref(artifact), "finding_hash": fhash}
        for k, v in (("stage", stage), ("review_id", review_id), ("review_digest", review_digest), ("rerun_digest", rerun_digest)):
            if v is not None: scope[k] = v
        self._tick()
        return self.grants.record(
            actor=SUPERVISOR, capability_ref=cap or (CAP_REVIEW if stage == "nature_review" else CAP_WAIVE),
            object_kind=artifact["kind"], object_id=artifact["id"], revision=artifact["rev"],
            reason=f"stage={stage}", expires_at=expires_at, scope=scope,
        )

    def _record_nature_review(
        self, artifact: dict[str, Any], fhash: str, *,
        finding_code: str = "E_RUN_DEBT_EXPIRED",
        review_id: str = "RV-NATURE-01", conclusion: str = "discipline_only",
        verdict: str = "pass", counts: dict[str, Any] | None = None,
        reviewer_id: str = "rev-01", write_file: bool = True,
        block: dict[str, Any] | None = None, source: Path | None = None,
        assertions_sha256: str | None = None, include_baseline: bool = True,
    ) -> tuple[dict[str, Any], dict[str, Any], str, Path]:
        review_doc: dict[str, Any] = {
            "review_id": review_id, "artifact": artifact, "finding_hash": fhash,
            "finding_code": finding_code, "conclusion": conclusion,
            "summary": "历史证据缺失仅属工程纪律问题",
        }
        if include_baseline:
            if assertions_sha256 is None:
                rel = source.absolute().relative_to(self.root).as_posix() if source is not None else f"drawings/{artifact['id']}.md"
                blk = block or drawing.parse_document_bytes(closure.read_repo_file(self.root, rel))[0]
                prd_b = drawing.read_prd_block(self.root, blk)[0] if blk else None
                probe = {"finding_code": finding_code, "artifact": artifact, "finding_hash": fhash, "review_id": review_id}
                assertions_sha256 = closure.waiver_assertions_sha256(self.root, blk, prd_b, self.ledger.verified_events(), probe, source=rel)
            review_doc["assertions_sha256"] = assertions_sha256
        raw = canonical_bytes(review_doc)
        rdigest = sha256_hex(raw)
        rel_path = f"reviews/{review_id}/review.json"
        file_path = self.root / rel_path
        if write_file:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_bytes(raw)
        ev = self.ledger.append(
            "review.received", {"role": "reviewer", "id": reviewer_id},
            {"kind": artifact["kind"], "id": artifact["id"], "rev": artifact["rev"]},
            {
                "review_id": review_id, "dispatch_id": "D-NATURE-01",
                "verdict": verdict, "counts": counts if counts is not None else {"p0": 0, "p1": 0},
                "findings": [], "report": {"path": rel_path, "sha256": rdigest},
            },
            at=self._tick(),
        )
        return ev, review_doc, rdigest, file_path

    def _build_waiver_chain(
        self, block: dict[str, Any], artifact: dict[str, Any], fhash: str, *,
        finding_code: str = "E_RUN_DEBT_EXPIRED", review_id: str = "RV-NATURE-01",
        conclusion: str = "discipline_only", counts: dict[str, Any] | None = None,
        cap_waive: str = CAP_WAIVE, waive_expires_at: str = EXPIRY,
        reviewer_id: str = "rev-01", write_review_file: bool = True, source: Path | None = None,
    ) -> dict[str, Any]:
        rgrant = self._record_stage_grant(artifact, fhash, stage="nature_review")
        rev_ev, review_doc, rdigest, rev_path = self._record_nature_review(
            artifact, fhash, finding_code=finding_code, review_id=review_id,
            conclusion=conclusion, counts=counts, reviewer_id=reviewer_id, write_file=write_review_file,
            block=block, source=source,
        )
        probe = {
            "finding_code": finding_code, "artifact": artifact, "finding_hash": fhash,
            "review_id": review_id, "review_digest": rdigest, "review_grant_seq": rgrant["seq"],
        }
        host_rerun = drawing.host_rerun_receipt(self.root, block, self.ledger.verified_events(), probe, source=source)
        rerun_digest = content_hash(host_rerun)
        wgrant = self._record_stage_grant(
            artifact, fhash, stage="waiver", review_id=review_id,
            review_digest=rdigest, rerun_digest=rerun_digest,
            expires_at=waive_expires_at, cap=cap_waive,
        )
        payload = {
            "finding_code": finding_code,
            "artifact": artifact,
            "finding_hash": fhash,
            "conclusion": conclusion,
            "review_id": review_id,
            "decision_by": cap_waive,
            "review_grant_seq": rgrant["seq"],
            "authorization_seq": wgrant["seq"],
            "review_digest": rdigest,
            "rerun_digest": rerun_digest,
            "reason": "历史纪律证据缺失，经独立性质评审与操作员二次授权豁免",
        }
        return {
            "rgrant": rgrant, "review_ev": rev_ev, "review_doc": review_doc,
            "review_path": rev_path, "wgrant": wgrant, "rerun": host_rerun, "payload": payload,
        }

    def _setup_milestone_fixture(
        self, *, green_cmd: str = "{python} -c pass",
        run_debt_due: str = "2026-11-29",
        ratchet_due: str | None = "M2@2027-06-01",
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        _, phash = self._write_prd(green_cmd=green_cmd)
        block = _finalize_block(_sample_drawing_block(cmd=green_cmd, prd_hash_hex=phash))
        art = self._register_drawing(block)
        write_artifact(self.root, block)
        write_registry(self.root, [{"drawing_id": block["drawing_id"], "revision": block["revision"],
                                    "drawing_hash": art["hash"], "prd_hash": phash, "at": self.moment.isoformat()}])
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs/plan.milestones.json").write_text(json.dumps({
            "schema": "codist/plan-milestones@2", "milestones": [{"id": "M1", "title": "夹具里程碑"}],
            "requirement_milestone": {"REQ-01": "M1"},
        }, ensure_ascii=False), encoding="utf-8")
        (self.root / "arch").mkdir(parents=True, exist_ok=True)
        ratchet_data = {"src/codist/legacy_fixture.py": {"lines": 450, "owner": "supervisor", "due": ratchet_due}} if ratchet_due is not None else {}
        (self.root / "arch/ratchet.json").write_text(json.dumps(ratchet_data, ensure_ascii=False), encoding="utf-8")
        (self.root / "arch/layers-allowlist.json").write_text("[]", encoding="utf-8")
        (self.root / "arch/clock-allowlist.json").write_text("[]", encoding="utf-8")
        (self.root / "drawings/RUN-DEBT.json").write_text(json.dumps({
            "schema": "codist/run-debt@1", "owner": "supervisor", "due": run_debt_due,
            "items": [{"drawing": "DRW-0091", "rev": 1, "task": "T01", "run": "C-01",
                       "expected": "X-01", "cmd": green_cmd, "reason": "历史纪律缺失", "target_milestone": "M1"}],
        }, ensure_ascii=False), encoding="utf-8")
        return block, art

    # ---------------------------------------------------------------- AC-211 c1 (C-20)
    def test_waiver_requires_nature_review(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block)
        fhash = self._seed_run_debt(block)
        fake_digest = "a" * 64

        # 1) 只有性质评审授权（拿第一步授权顶替第二步豁免授权）→ 拒且零副作用
        g_review = self._record_stage_grant(art, fhash, stage="nature_review")
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(
                self.root,
                {
                    "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                    "conclusion": "discipline_only", "review_id": "RV-01", "decision_by": CAP_WAIVE,
                    "review_grant_seq": g_review["seq"], "authorization_seq": g_review["seq"],
                    "review_digest": fake_digest, "rerun_digest": fake_digest,
                },
                actor=SUPERVISOR, block=block, at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2) 第二步 grant 未绑定 review_id / review_digest / rerun_digest → 形状层直接拒且零副作用 (P1-2)
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.PayloadSchemaError):
            self._record_stage_grant(art, fhash, stage="waiver")
        self._assert_zero_side_effects(before)

        # 3) 只有第二步豁免授权，未经独立性质评审 → 拒且零副作用
        g_waive_early = self._record_stage_grant(
            art, fhash, stage="waiver", review_id="RV-MISSING",
            review_digest=fake_digest, rerun_digest=fake_digest,
        )
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(
                self.root,
                {
                    "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                    "conclusion": "discipline_only", "review_id": "RV-MISSING", "decision_by": CAP_WAIVE,
                    "review_grant_seq": g_review["seq"], "authorization_seq": g_waive_early["seq"],
                    "review_digest": fake_digest, "rerun_digest": fake_digest,
                },
                actor=SUPERVISOR, block=block, at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 4) 独立性质评审完成，但拿无 stage 的通用 grant / 顺序颠倒 / 绑定错 review_id 或 rerun_digest / 伪造 decision_by → 全部拒且零副作用
        rev_ev, review_doc, real_rdigest, rev_path = self._record_nature_review(art, fhash, review_id="RV-01")
        probe = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                 "review_id": "RV-01", "review_digest": real_rdigest, "review_grant_seq": g_review["seq"]}
        host_rerun = drawing.host_rerun_receipt(self.root, block, self.ledger.verified_events(), probe)
        real_rerun_digest = content_hash(host_rerun)
        g_unscoped = self._record_stage_grant(art, fhash, stage=None)
        g_wrong_rev = self._record_stage_grant(
            art, fhash, stage="waiver", review_id="RV-OTHER",
            review_digest=real_rdigest, rerun_digest=real_rerun_digest,
        )
        g_wrong_rerun = self._record_stage_grant(
            art, fhash, stage="waiver", review_id="RV-01",
            review_digest=real_rdigest, rerun_digest="f" * 64,
        )
        g_waive_after = self._record_stage_grant(
            art, fhash, stage="waiver", review_id="RV-01",
            review_digest=real_rdigest, rerun_digest=real_rerun_digest,
        )
        bad_cases = (
            ("unscoped_grant", g_unscoped["seq"], CAP_WAIVE),
            ("before_review", g_waive_early["seq"], CAP_WAIVE),
            ("wrong_review_binding", g_wrong_rev["seq"], CAP_WAIVE),
            ("wrong_rerun_binding", g_wrong_rerun["seq"], CAP_WAIVE),
            ("spoofed_decision_by_prefix", g_waive_after["seq"], "operator"),
            ("spoofed_decision_by_other", g_waive_after["seq"], "operator@other:forged"),
        )
        for label, auth_seq, decider in bad_cases:
            before = self._snapshot_ledger()
            with self.subTest(case=label), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(
                    self.root,
                    {
                        "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                        "conclusion": "discipline_only", "review_id": "RV-01", "decision_by": decider,
                        "review_grant_seq": g_review["seq"], "authorization_seq": auth_seq,
                        "review_digest": real_rdigest, "rerun_digest": real_rerun_digest,
                    },
                    actor=SUPERVISOR, block=block, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 5) 同主体自审（reviewer id == supervisor id）→ 拒且零副作用
        self_chain = self._build_waiver_chain(block, art, fhash, review_id="RV-SELF", reviewer_id=SUPERVISOR["id"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, self_chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 6) 评审原件消失（P1-2 / P2-3）→ 即使 review.received 为 pass 也拒且零副作用
        raw_backup = rev_path.read_bytes()
        rev_path.unlink()
        try:
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(
                    self.root,
                    {
                        "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                        "conclusion": "discipline_only", "review_id": "RV-01", "decision_by": CAP_WAIVE,
                        "review_grant_seq": g_review["seq"], "authorization_seq": g_waive_after["seq"],
                        "review_digest": real_rdigest, "rerun_digest": real_rerun_digest,
                    },
                    actor=SUPERVISOR, block=block, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)
        finally:
            rev_path.write_bytes(raw_backup)

        # 7) 合法两步授权 + 独立性质评审原件 + 宿主当前树绿门复跑 → 成功落账，且 closure_debt.waive_decision 放行
        waiver_ev = drawing.record_evidence_waiver(
            self.root,
            {
                "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
                "conclusion": "discipline_only", "review_id": "RV-01", "decision_by": CAP_WAIVE,
                "review_grant_seq": g_review["seq"], "authorization_seq": g_waive_after["seq"],
                "review_digest": real_rdigest, "rerun_digest": real_rerun_digest,
            },
            actor=SUPERVISOR, block=block, expected_artifact=art, expected_finding_hash=fhash, at=self._tick(),
        )
        self.assertEqual(waiver_ev["type"], "evidence.waived")
        self.assertGreater(g_waive_after["seq"], rev_ev["seq"])
        proof_ref = _write_json(self.root / "run/proof-waive.json", {"review": review_doc, "rerun": host_rerun}, root=self.root)
        events_by_seq = {ev["seq"]: ev for ev in self.ledger.verified_events()}
        closure_debt.waive_decision(
            self.root, {"debt_sha256": fhash}, {"artifact": art, "code": "E_RUN_DEBT_EXPIRED"},
            events_by_seq, waiver_ev["seq"], proof_ref, check_at=self._tick(),
        )
        # 评审原件消失后，closure_debt 也必须拒绝 (P2-3)
        rev_path.unlink()
        try:
            with self.assertRaisesRegex(ValueError, "E_LEDGER_SCHEMA"):
                closure_debt.waive_decision(
                    self.root, {"debt_sha256": fhash}, {"artifact": art, "code": "E_RUN_DEBT_EXPIRED"},
                    events_by_seq, waiver_ev["seq"], proof_ref, check_at=self._tick(),
                )
        finally:
            rev_path.write_bytes(raw_backup)

    # ---------------------------------------------------------------- AC-211 c2 (C-21)
    def test_affects_project_cannot_be_waived(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block)
        fhash = self._seed_run_debt(block)

        # 1) affects_project 结论（无论在事件 payload 还是评审原件里）均拒且零副作用
        chain_ap = self._build_waiver_chain(block, art, fhash, review_id="RV-AP", conclusion="affects_project")
        for label, pl in (("payload_ap", chain_ap["payload"]),
                          ("forged_discipline_over_ap_doc", chain_ap["payload"] | {"conclusion": "discipline_only"})):
            before = self._snapshot_ledger()
            with self.subTest(case=label), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(self.root, pl, actor=SUPERVISOR, block=block, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 2) 逐一在真实宿主路径上拒绝全部 8 类不可豁免硬清单（校验拒绝码 + 零副作用）
        # 2a) 绿门/AC 红 -> E_FIELD_OUT_OF_RANGE
        red_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-RED1", cmd="{python} -c exit(1)", prd_hash_hex=phash))
        red_art = self._register_drawing(red_block)
        red_chain = self._build_waiver_chain(red_block, red_art, self._seed_run_debt(red_block), review_id="RV-H1")
        self.assertFalse(red_chain["rerun"]["green_gate_ok"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, red_chain["payload"], actor=SUPERVISOR, block=red_block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_zero_side_effects(before)

        # 2b) 永久负例失效或拒绝码错 -> E_LEDGER_SCHEMA
        neg_step = {"n": 2, "intent": "red", "do": "永久负例", "expect": "报 E_LEDGER_SCHEMA",
                    "run": {"id": "C-NEG", "cmd": "{python} -c \"import sys; sys.stderr.write('E_WRONG: x\\n'); sys.exit(2)\"",
                            "expect_exit": 2, "expect_code": "E_LEDGER_SCHEMA"}}
        neg_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-NEG1", extra_steps=[neg_step], prd_hash_hex=phash))
        neg_art = self._register_drawing(neg_block)
        neg_chain = self._build_waiver_chain(neg_block, neg_art, self._seed_run_debt(neg_block), review_id="RV-H2")
        self.assertFalse(neg_chain["rerun"]["negative_controls_ok"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, neg_chain["payload"], actor=SUPERVISOR, block=neg_block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2c) 断言被跳过删改（真实 unittest @skip 产生 skipped=1）-> E_LEDGER_SCHEMA
        skip_test = self.root / "skipped_case.py"
        skip_test.write_text("import unittest\nclass S(unittest.TestCase):\n    @unittest.skip('bypass')\n    def test_x(self): pass\n", encoding="utf-8")
        skip_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-SKIP", cmd="{python} -m unittest skipped_case", prd_hash_hex=phash))
        skip_art = self._register_drawing(skip_block)
        skip_chain = self._build_waiver_chain(skip_block, skip_art, self._seed_run_debt(skip_block), review_id="RV-H3")
        self.assertFalse(skip_chain["rerun"]["assertions_intact"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, skip_chain["payload"], actor=SUPERVISOR, block=skip_block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2d) P0/P1 未解（含 p0=1 与缺失 p0/p1 计数两类，P1-2）-> E_LEDGER_SCHEMA
        for label, bad_counts in (("p0_nonzero", {"p0": 1, "p1": 0}), ("missing_counts", {}), ("missing_p1", {"p0": 0})):
            p0_chain = self._build_waiver_chain(block, art, fhash, review_id=f"RV-H4-{label}", counts=bad_counts)
            before = self._snapshot_ledger()
            with self.subTest(counts=label), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(self.root, p0_chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 2e) 原证不可读或造假（评审原件被篡改字节）-> E_LEDGER_SCHEMA
        tamper_chain = self._build_waiver_chain(block, art, fhash, review_id="RV-H5")
        tamper_chain["review_path"].write_bytes(tamper_chain["review_path"].read_bytes() + b" ")
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, tamper_chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2f) 无有权替代事件（task.skipped(kind=superseded) 缺 operator@ 授权）-> E_LEDGER_SCHEMA
        sup_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-SUP1", prd_hash_hex=phash))
        sup_art = self._register_drawing(sup_block, accept_task=False)
        self.ledger.append(
            "task.skipped", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1},
            {"task_id": "T01", "drawing_id": "DRW-SUP1", "kind": "superseded",
             "superseded_by": "T02", "capability_ref": "self-asserted-not-operator", "reason": "无权替代"},
            at=self._tick(),
        )
        sup_chain = self._build_waiver_chain(sup_block, sup_art, self._seed_run_debt(sup_block), review_id="RV-H6")
        self.assertFalse(sup_chain["rerun"]["supersession_event_ok"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, sup_chain["payload"], actor=SUPERVISOR, block=sup_block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2g) 继任未受理或未承接全部义务 -> E_LEDGER_SCHEMA
        t2_missing_ac = {
            "task_id": "T02", "title": "继任任务", "kind": "fix", "depends_on": [], "prerequisite": [],
            "steps": [], "deliverables": [], "expected": [], "done_when": {"evidence": [], "fail": []}, "must_not": [],
            "traces": {"prd": {"id": "PRD-0001", "rev": 1, "hash": phash}, "req_refs": ["REQ-01"], "ac_refs": []},
            "touches": [], "declarations": {"writes": [], "created": [], "modified": [], "owners": [], "authority_of": []},
        }
        succ_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-SUC1", extra_tasks=[t2_missing_ac], prd_hash_hex=phash))
        succ_art = self._register_drawing(succ_block, accept_task=False)
        self.ledger.append(
            "task.skipped", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1},
            {"task_id": "T01", "drawing_id": "DRW-SUC1", "kind": "superseded",
             "superseded_by": "T02", "capability_ref": "operator@2026-12-01:superseded", "reason": "替代"},
            at=self._tick(),
        )
        self.ledger.append(
            "task.accepted", SUPERVISOR, {"kind": "task", "id": "T02", "rev": 1},
            {"task_id": "T02", "drawing_id": "DRW-SUC1"}, at=self._tick(),
        )
        succ_chain = self._build_waiver_chain(succ_block, succ_art, self._seed_run_debt(succ_block), review_id="RV-H7")
        self.assertFalse(succ_chain["rerun"]["successor_complete"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, succ_chain["payload"], actor=SUPERVISOR, block=succ_block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 2h) 账本/签名/权限完整性故障（integrity_ok=False）-> E_LEDGER_SCHEMA
        noon = T0.replace(hour=12).isoformat()
        chain_ok = self._build_waiver_chain(block, art, fhash, review_id="RV-H8", waive_expires_at=noon)
        bad_rerun = chain_ok["rerun"] | {"integrity_ok": False}
        forged_digest = content_hash(bad_rerun)
        bad_grant = self._record_stage_grant(art, fhash, stage="waiver", review_id="RV-H8",
                                             review_digest=chain_ok["payload"]["review_digest"], rerun_digest=forged_digest)
        issue = evidence_waiver.decide(
            self.ledger.verified_events(), chain_ok["payload"] | {"rerun_digest": forged_digest, "authorization_seq": bad_grant["seq"]},
            at=self._tick(), check_at=self._tick(), actor_id=SUPERVISOR["id"],
            review_raw=chain_ok["review_path"].read_bytes(), rerun=bad_rerun, require_rerun=True,
        )
        self.assertEqual(issue, ("E_LEDGER_SCHEMA", "不可豁免硬清单命中：账本/签名/权限完整性故障"))

        # 3) 底层完整性/权限/签名/R1 限期债码直接拒，不得用 discipline_only 绕过 (P1-4)
        for bad_code in ("E_SEGMENT_TAMPERED", "E_CAPABILITY", "E_PRD_HASH_MISMATCH", "E_CONFIRMATION_STALE",
                         "E_TEST_ISOLATION", "E_SCOPE_FROZEN", "E_ARCH_RATCHET", "E_ARCH_RATCHET_GROWTH",
                         "E_ARCH_LAYER_IMPORT_OVERDUE", "E_ARCH_CLOCK_READ"):
            before = self._snapshot_ledger()
            with self.subTest(finding_code=bad_code), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(
                    self.root, chain_ok["payload"] | {"finding_code": bad_code},
                    actor=SUPERVISOR, block=block, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 4) P1-6 债务消费者从原债 row 强制派生硬码与完整制品绑定：原债属于禁区或信息不全即拒
        waiver_ok = drawing.record_evidence_waiver(self.root, chain_ok["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        proof_ref = _write_json(self.root / "run/proof-p16.json", {"review": chain_ok["review_doc"], "rerun": chain_ok["rerun"]}, root=self.root)
        ev_map = {ev["seq"]: ev for ev in self.ledger.verified_events()}
        for label, bad_row, tbl in (
            ("forbidden_row_code_ratchet", {"artifact": art, "code": "E_ARCH_RATCHET"}, None),
            ("forbidden_row_code_tampered", {"artifact": art, "code": "E_SEGMENT_TAMPERED"}, None),
            ("forbidden_table_ratchet", {"artifact": art}, "ratchet"),
            ("missing_row_code", {"artifact": art}, None),
            ("partial_artifact_no_hash", {"artifact": {"kind": "drawing", "id": "DRW-0091", "rev": 1}, "code": "E_RUN_DEBT_EXPIRED"}, None),
            ("missing_artifact", {"code": "E_RUN_DEBT_EXPIRED"}, None),
        ):
            with self.subTest(debt_case=label), self.assertRaisesRegex(ValueError, "E_LEDGER_SCHEMA"):
                closure_debt.waive_decision(
                    self.root, {"debt_sha256": fhash}, bad_row, ev_map, waiver_ok["seq"], proof_ref,
                    table=tbl, check_at=self._tick(),
                )
        original_debt = {"artifact": art, "code": "E_RUN_DEBT_EXPIRED"}
        morning = T0.replace(hour=11, minute=59).isoformat()
        GrantCli(self.root, now=lambda: T0.replace(hour=13)).revoke(
            actor=SUPERVISOR, capability_ref=CAP_WAIVE, grant_id=str(chain_ok["wgrant"]["seq"]), reason="下午撤销")
        ev_map = {ev["seq"]: ev for ev in self.ledger.verified_events()}
        def debt(at):
            return closure_debt.waive_decision(self.root, {"debt_sha256": fhash}, original_debt, ev_map,
                                               waiver_ok["seq"], proof_ref, table=None, check_at=at)
        before = self._snapshot_ledger()
        debt(morning)
        with self.assertRaisesRegex(ValueError, "已过期"): debt(noon)
        (self.root / "drawings" / f"{art['id']}.md").unlink()
        with self.assertRaisesRegex(ValueError, "正本"): debt(morning)
        self._assert_zero_side_effects(before)

    def test_cross_drawing_successor_inherits_obligations(self) -> None:
        _, phash = self._write_prd()
        old = _sample_drawing_block(drawing_id="DRW-0094", prd_hash_hex=phash)
        old["tasks"][0]["depends_on"] = ["T00"]
        successor = copy.deepcopy(old["tasks"][0]) | {"task_id": "T02", "depends_on": ["DRW-0094/T00"]}
        first = _finalize_block(copy.deepcopy(old) | {"tasks": old["tasks"] + [successor]})
        second = _finalize_block(copy.deepcopy(old) | {"drawing_id": "DRW-0095", "entry": "T02", "tasks": [successor]})
        art = self._register_drawing(first, accept_task=False)
        self._register_drawing(second, accept_task=False)
        def accept(did, rev):
            self.ledger.append("task.accepted", SUPERVISOR, {"kind": "task", "id": "T02", "rev": rev},
                               {"task_id": "T02", "drawing_id": did}, at=self._tick())
        accept(first["drawing_id"], 1)
        self.ledger.append("task.skipped", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1},
                           {"task_id": "T01", "drawing_id": first["drawing_id"], "kind": "superseded", "reason": "替代",
                            "superseded_by": "DRW-0095/T02", "capability_ref": CAP_WAIVE}, at=self._tick())
        fhash = self._seed_run_debt(first)
        for label, eligible in (("wrong-drawing", False), ("missing-obligation", False), ("missing-prereq", False), ("missing-depends-on", False), ("wrong-drawing-depends-on", False), ("wrong-prd", False), ("complete", True)):
            if label == "missing-obligation":
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 2, "tasks": [successor | {"expected": []}]}), accept_task=False); accept(second["drawing_id"], 2)
            elif label == "missing-prereq":
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 3, "tasks": [successor | {"prerequisite": []}]}), accept_task=False); accept(second["drawing_id"], 3)
            elif label == "missing-depends-on":
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 4, "tasks": [successor | {"depends_on": []}]}), accept_task=False); accept(second["drawing_id"], 4)
            elif label == "wrong-drawing-depends-on":
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 5, "tasks": [successor | {"depends_on": ["T00"]}]}), accept_task=False); accept(second["drawing_id"], 5)
            elif label == "wrong-prd":
                bad_trace = copy.deepcopy(successor["traces"]); bad_trace["prd"]["hash"] = "9" * 64
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 6, "tasks": [successor | {"traces": bad_trace}]}), accept_task=False); accept(second["drawing_id"], 6)
            elif eligible:
                self._register_drawing(_finalize_block(copy.deepcopy(second) | {"revision": 7}), accept_task=False); accept(second["drawing_id"], 7)
            chain = self._build_waiver_chain(first, art, fhash, review_id=f"RV-{label}")
            self.assertIs(chain["rerun"]["successor_complete"], eligible)
            before = self._snapshot_ledger()
            if eligible:
                drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=first, at=self._tick())
                self.assertEqual(self.ledger.verify(), before[0] + 1)
            else:
                with self.assertRaisesRegex(ledger_core.LedgerError, "继任未受理"):
                    drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=first, at=self._tick())
                self._assert_zero_side_effects(before)

    def test_scoped_cases_setup_order_and_failure(self) -> None:
        (self.root / "case_gate.py").write_text(
            "import json, pathlib, sys\nlog = pathlib.Path('order')\nstep = sys.argv[1]\n"
            "old = log.read_text() if log.exists() else ''\n"
            "assert old == {'z': '', 'a': 'z', 'case': 'za'}[step]\nlog.write_text(old+step)\n"
            "assert json.loads(pathlib.Path('case_data.json').read_text()) != step\n", encoding="utf-8")
        path = self.root / "case_data.json"
        path.write_text('"ok"', encoding="utf-8")
        _, phash = self._write_prd(verify={"kind": "cases", "workspace": ["order"], "setup": ["{python} case_gate.py z", "{python} case_gate.py a"],
                                          "cases": [{"id": "c1", "cmd": "{python} case_gate.py case", "expect_exit": 0}]})
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block)
        # Item 5 反例：无真实 RUN-DEBT 债行时，调用方自填 "c"*64 必须被宿主重算拒绝
        fake_chain = self._build_waiver_chain(block, art, "c" * 64, review_id="RV-NO-DEBT")
        self.assertFalse(fake_chain["rerun"]["finding_verified"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, fake_chain["payload"], actor=SUPERVISOR, block=block, expected_finding_hash="c" * 64, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)
        fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash)
        self.assertEqual([row["id"] for row in chain["rerun"]["commands"]][1:], ["AC-01/setup#1", "AC-01/setup#2", "AC-01/c1"])
        self.assertTrue(chain["rerun"]["green_gate_ok"])
        for failed_step, executed in (("case", [True, True, True, True]), ("z", [True, True, False, False])):
            path.write_text(json.dumps(failed_step), encoding="utf-8")
            receipt = drawing.host_rerun_receipt(self.root, block, self.ledger.verified_events(), chain["payload"])
            self.assertEqual([row["executed"] for row in receipt["commands"]], executed)
            before = self._snapshot_ledger()
            with self.assertRaisesRegex(ledger_core.LedgerError, "绿门或 PRD AC"):
                drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
            self._assert_zero_side_effects(before)
        path.write_text('"ok"', encoding="utf-8")
        waiver = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        before = self._snapshot_ledger()
        path.write_text('"case"', encoding="utf-8")
        with self.assertRaisesRegex(ledger_core.LedgerError, "绿门或 PRD AC"):
            drawing.close_drawing(block, self.root, reason="case failed", capability_ref=CAP_WAIVE,
                                  waiver_seq=waiver["seq"], expected_finding_hash=fhash, at=self._tick())
        path.write_text('"ok"', encoding="utf-8")
        outside = Path(self.enterContext(tempfile.TemporaryDirectory())) / "undeclared.json"
        outside.write_text("{}", encoding="utf-8")
        with (self.root / "case_gate.py").open("a", encoding="utf-8") as gate:
            gate.write(f"pathlib.Path({str(outside)!r}).read_bytes()\n")
        refused = drawing.host_rerun_receipt(self.root, block, self.ledger.verified_events(), chain["payload"])
        self.assertTrue(refused["commands"][1]["isolation_violation"])
        (self.root / "prd/PRD-0001.md").unlink()
        with self.assertRaisesRegex(ledger_core.LedgerError, "PRD 正本"):
            drawing.close_drawing(block, self.root, reason="PRD missing", capability_ref=CAP_WAIVE,
                                  waiver_seq=waiver["seq"], expected_finding_hash=fhash, at=self._tick())
        self._assert_zero_side_effects(before)

    # ---------------------------------------------------------------- AC-211 c3 (C-22)
    def test_green_gate_still_required(self) -> None:
        # A) 真实绿门文件控制：起初为 ok，记录合法豁免；随后真实文件变坏，旧绿收据失效，关图被拒 (P1-3 / P2-3)
        marker = self.root / "marker.txt"
        marker.write_text("ok", encoding="utf-8")
        (self.root / "check_marker.py").write_text(
            "import pathlib, sys\nsys.exit(0 if pathlib.Path('marker.txt').read_text(encoding='utf-8').strip() == 'ok' else 1)\n",
            encoding="utf-8",
        )
        gate_cmd = "{python} check_marker.py"
        _, phash = self._write_prd(green_cmd=gate_cmd)
        block = _finalize_block(_sample_drawing_block(cmd=gate_cmd, prd_hash_hex=phash))
        art = self._register_drawing(block)
        fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-C3")
        waiver_ev = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())

        # 真实文件变红 → 用同一个旧 waiver_seq 尝试关图 → 锁内宿主实跑绿门退出 1 → E_FIELD_OUT_OF_RANGE 且零写
        marker.write_text("broken", encoding="utf-8")
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.close_drawing(
                block, self.root, reason="尝试带红绿门关图", capability_ref=CAP_WAIVE,
                waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
        self._assert_zero_side_effects(before)

        # 恢复绿门后允许关图
        marker.write_text("ok", encoding="utf-8")
        closed = drawing.close_drawing(
            block, self.root, reason="绿门通过后关图", capability_ref=CAP_WAIVE,
            waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=self._tick(),
        )
        self.assertEqual(closed["type"], "drawing.closed")

        # B) 里程碑收口：绿门为红时连 record_evidence_waiver 都必须拒绝（杀死 r1 首行反证）；
        # 且即使绿门先绿后红（旧绿收据），closure.confirm 仍拒且零写
        m_root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        orig_root, orig_ledger, orig_grants = self.root, self.ledger, self.grants
        try:
            self.root = m_root
            self.ledger = Ledger(m_root)
            self.grants = GrantCli(m_root, now=lambda: self.moment)
            m_marker = m_root / "m_marker.txt"
            m_marker.write_text("fail", encoding="utf-8")
            (m_root / "check_m_marker.py").write_text(
                "import pathlib, sys\nsys.exit(0 if pathlib.Path('m_marker.txt').read_text(encoding='utf-8').strip() == 'ok' else 1)\n",
                encoding="utf-8",
            )
            m_cmd = "{python} check_m_marker.py"
            m_block, m_art = self._setup_milestone_fixture(green_cmd=m_cmd)
            first_data = closure._collect(m_root, "M1", today=T0.date(), check_at=T0.isoformat())
            debt_gap = next(item for item in first_data["gaps"] if item.get("code") == "E_RUN_DEBT_EXPIRED")
            debt_fhash = closure_model.finding_hash(debt_gap)

            # 树红时尝试写豁免 → 宿主实跑失败，直接 E_FIELD_OUT_OF_RANGE 拒绝且零副作用
            red_m_chain = self._build_waiver_chain(m_block, m_art, debt_fhash, review_id="RV-M1-RED")
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(m_root, red_m_chain["payload"], actor=SUPERVISOR, block=m_block, at=self._tick())
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE")
            self._assert_zero_side_effects(before)

            # 树绿时成功登记豁免，随后树变红（旧绿收据）→ closure.confirm 必须拒绝且零写
            m_marker.write_text("ok", encoding="utf-8")
            green_m_chain = self._build_waiver_chain(m_block, m_art, debt_fhash, review_id="RV-M1-GREEN")
            drawing.record_evidence_waiver(m_root, green_m_chain["payload"], actor=SUPERVISOR, block=m_block, at=self._tick())
            m_marker.write_text("fail", encoding="utf-8")
            before = self._snapshot_ledger()
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = closure.confirm("M1", m_root, as_json=True, now=self._tick())
            self.assertEqual(rc, 2)
            payload_out = json.loads(buf.getvalue())
            self.assertFalse(payload_out["ok"])
            self.assertEqual(payload_out["columns"]["counts"]["waived"], 0)
            self.assertIn("E_RUN_DEBT_EXPIRED", {g["code"] for g in payload_out["gaps"]})
            self._assert_zero_side_effects(before)
        finally:
            self.root, self.ledger, self.grants = orig_root, orig_ledger, orig_grants

    # ---------------------------------------------------------------- AC-211 c4 (C-23)
    def test_waiver_bound_to_finding_hash(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block)
        fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-BIND")
        waiver_ev = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())

        # 1) finding_hash 漂移 1 字节 / 省略 expected_finding_hash → 锁内复核拒关图，零副作用
        drifted_fhash = content_hash({"level": "L0", "code": "E_RUN_DEBT_EXPIRED", "subject": "DRW-0091/T01/C-01", "detail": "v2"})
        for label, efh in (("drifted_fhash", drifted_fhash), ("omitted_fhash", None)):
            before = self._snapshot_ledger()
            with self.subTest(case=label), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.close_drawing(
                    block, self.root, reason=label, capability_ref=CAP_WAIVE,
                    waiver_seq=waiver_ev["seq"], expected_finding_hash=efh, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 2) 真实文件变化后重用旧参数（P2-3）：改写磁盘上 prd/PRD-0001.md 或评审原件，再以完全相同参数调 close_drawing → 拒且零写
        prd_path = self.root / "prd" / "PRD-0001.md"
        prd_orig = prd_path.read_bytes()
        prd_path.write_bytes(prd_orig + b"\n<!-- real-file-drift -->\n")
        try:
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.close_drawing(
                    block, self.root, reason="真实文件变化后重用旧参数", capability_ref=CAP_WAIVE,
                    waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)
        finally:
            prd_path.write_bytes(prd_orig)

        # 评审原件消失后，以完全相同参数调 close_drawing → 拒且零写 (P2-3)
        rev_backup = chain["review_path"].read_bytes()
        chain["review_path"].unlink()
        try:
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.close_drawing(
                    block, self.root, reason="评审原件消失", capability_ref=CAP_WAIVE,
                    waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=self._tick(),
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)
        finally:
            chain["review_path"].write_bytes(rev_backup)

        # 3) 债务消费者拒绝 finding_hash 漂移 + 拒绝过期提交时刻 (P1-5)
        proof_ref = _write_json(self.root / "run/proof-drift.json", {"review": chain["review_doc"], "rerun": chain["rerun"]}, root=self.root)
        events_by_seq = {ev["seq"]: ev for ev in self.ledger.verified_events()}
        with self.assertRaisesRegex(ValueError, "E_LEDGER_SCHEMA"):
            closure_debt.waive_decision(
                self.root, {"debt_sha256": drifted_fhash}, {"artifact": art, "code": "E_RUN_DEBT_EXPIRED"},
                events_by_seq, waiver_ev["seq"], proof_ref, check_at=self._tick(),
            )
        after_expiry = (T0 + timedelta(days=8)).isoformat()
        with self.assertRaisesRegex(ValueError, "E_LEDGER_SCHEMA"):
            closure_debt.waive_decision(
                self.root, {"debt_sha256": fhash}, {"artifact": art, "code": "E_RUN_DEBT_EXPIRED"},
                events_by_seq, waiver_ev["seq"], proof_ref, check_at=after_expiry,
            )
        # 关图在授权到期后也必须按提交时刻拒绝（不能用旧 ev["at"] 冒充提交时有效，P1-5）
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.close_drawing(
                block, self.root, reason="提交时刻授权已过期", capability_ref=CAP_WAIVE,
                waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=after_expiry,
            )
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 4) 制品改 1 字节（新哈希注册为 rev2）→ 旧 rev1 豁免无法用于新制品，且未注册制品 fail-closed (P1-4)
        drifted_block = _finalize_block(copy.deepcopy(block) | {"revision": 2, "title": block["title"] + "!"})
        drifted_art = self._register_drawing(drifted_block)
        self.assertNotEqual(drifted_art["hash"], art["hash"])
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.close_drawing(
                drifted_block, self.root, reason="制品漂移", capability_ref=CAP_WAIVE,
                waiver_seq=waiver_ev["seq"], expected_finding_hash=fhash, at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        unreg_block = _finalize_block(_sample_drawing_block(drawing_id="DRW-UNREG", prd_hash_hex=phash))
        self._write_drawing_md(unreg_block)
        unreg_art = {"kind": "drawing", "id": "DRW-UNREG", "rev": 1, "hash": drawing_hash(unreg_block)}
        unreg_chain = self._build_waiver_chain(unreg_block, unreg_art, fhash, review_id="RV-UNREG")
        unreg_issue = evidence_waiver.decide(
            self.ledger.verified_events(), unreg_chain["payload"], at=self._tick(), check_at=self._tick(),
            actor_id=SUPERVISOR["id"], review_raw=unreg_chain["review_path"].read_bytes(),
            rerun=unreg_chain["rerun"], require_rerun=True, require_registered=True,
        )
        self.assertIsNotNone(unreg_issue)
        self.assertEqual(unreg_issue[0], "E_LEDGER_SCHEMA")

        # 5) 注册入口反例（drawing.check_file(..., register=True, waiver_seq=...)，P2-3）
        reg_root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        orig_root, orig_ledger, orig_grants = self.root, self.ledger, self.grants
        try:
            self.root = reg_root
            self.ledger = Ledger(reg_root)
            self.grants = GrantCli(reg_root, now=lambda: self.moment)
            reg_prd = cs.seed_project(reg_root)
            reg_block = cs.base_block(reg_prd, drawing_id="DRW-0093", revision=1)
            (reg_root / "tests").mkdir(parents=True, exist_ok=True)
            (reg_root / "tests" / "test_demo.py").write_text(
                "import unittest\nclass Demo(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n",
                encoding="utf-8",
            )
            for t in reg_block["tasks"]:
                for st in t.get("steps") or ():
                    if isinstance(st.get("run"), dict):
                        st["run"]["cmd"] = "{python} -m unittest tests.test_demo"
            for ep in reg_block["architecture"].get("entrypoints") or ():
                ep["invoke"] = "{python} -m unittest tests.test_demo"
                ep["e2e"]["cmd"] = "{python} -m unittest tests.test_demo"
            for w in reg_block["architecture"].get("wiring") or ():
                w["e2e"]["cmd"] = "{python} -m unittest tests.test_demo"
                if "negative" in w:
                    w["negative"]["cmd"] = "{python} -c \"import sys; sys.stderr.write('E_CMD_NOT_PORTABLE: x\\n'); sys.exit(2)\""
            reg_block = cs.resign(reg_block)
            official = cs.write_candidate(reg_root, reg_block)
            reg_path = official.rename(reg_root / "candidate.md")
            reg_art = {"kind": "drawing", "id": "DRW-0093", "rev": 1, "hash": drawing_hash(reg_block)}
            reg_fhash = self._seed_run_debt(reg_block)
            reg_chain = self._build_waiver_chain(reg_block, reg_art, reg_fhash, review_id="RV-REG", source=reg_path)
            self.assertEqual(reg_chain["rerun"]["source_map"], {"drawings/DRW-0093.md": "candidate.md"})
            reg_waiver = drawing.record_evidence_waiver(reg_root, reg_chain["payload"], actor=SUPERVISOR, block=reg_block, at=self._tick(), source=reg_path)
            # 5a) 真实修改图纸文件后重用旧参数调用 check_file(register=True) → 拒且零注册
            reg_orig, dry_p = reg_path.read_bytes(), reg_root / "dispatch/DRW-0093/dry-run.md"
            dry_orig = dry_p.read_bytes()
            reg_mod = cs.resign(copy.deepcopy(reg_block) | {"title": "改写一字节"})
            reg_path.write_bytes(cs.write_candidate(reg_root, reg_mod).read_bytes())
            official.unlink()
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.check_file(
                    reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                    waiver_seq=reg_waiver["seq"], expected_finding_hash=reg_fhash,
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)
            reg_path.write_bytes(reg_orig); dry_p.write_bytes(dry_orig)
            # 5a2) 评审后、首张收据前改断言为 pass → 基线不符拒签；已有收据后改断言/变红亦拒
            demo_path = reg_root / "tests" / "test_demo.py"
            demo_orig = demo_path.read_bytes()
            rg_pre = self._record_stage_grant(reg_art, reg_fhash, stage="nature_review")
            _, _, rd_pre, _ = self._record_nature_review(reg_art, reg_fhash, review_id="RV-PRE-MUT", block=reg_block, source=reg_path)
            demo_path.write_bytes(demo_orig.replace(b"self.assertTrue(True)", b"pass"))
            probe_pre = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": reg_art, "finding_hash": reg_fhash, "review_id": "RV-PRE-MUT", "review_digest": rd_pre, "review_grant_seq": rg_pre["seq"]}
            mut_rec = drawing.host_rerun_receipt(reg_root, reg_block, self.ledger.verified_events(), probe_pre, source=reg_path)
            self.assertFalse(mut_rec["assertions_intact"])
            wg_pre = self._record_stage_grant(reg_art, reg_fhash, stage="waiver", review_id="RV-PRE-MUT", review_digest=rd_pre, rerun_digest=content_hash(mut_rec))
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(reg_root, probe_pre | {"conclusion": "discipline_only", "decision_by": CAP_WAIVE, "authorization_seq": wg_pre["seq"], "rerun_digest": content_hash(mut_rec)}, actor=SUPERVISOR, block=reg_block, at=self._tick(), source=reg_path)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            with self.assertRaisesRegex(ledger_core.LedgerError, "断言被跳过或删改"):
                drawing.record_evidence_waiver(reg_root, reg_chain["payload"], actor=SUPERVISOR, block=reg_block, at=self._tick(), source=reg_path)
            with self.assertRaisesRegex(ledger_core.LedgerError, "断言被跳过或删改"):
                drawing.check_file(reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                                   waiver_seq=reg_waiver["seq"], expected_finding_hash=reg_fhash)
            self._assert_zero_side_effects(before)
            demo_path.write_text("import unittest\nclass Demo(unittest.TestCase):\n    def test_ok(self): self.assertTrue(False)\n", encoding="utf-8")
            try:
                before = self._snapshot_ledger()
                with self.assertRaises(ledger_core.LedgerError) as caught:
                    drawing.check_file(
                        reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                        waiver_seq=reg_waiver["seq"], expected_finding_hash=reg_fhash,
                    )
                self.assertIn(caught.exception.code, {"E_FIELD_OUT_OF_RANGE", "E_LEDGER_SCHEMA"})
                self._assert_zero_side_effects(before)
            finally:
                demo_path.write_bytes(demo_orig)
            # 5b) 省略 expected_finding_hash 调用 check_file(register=True) → 拒且零注册
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.check_file(
                    reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                    waiver_seq=reg_waiver["seq"], expected_finding_hash=None,
                )
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)
            # 5c) 评审原件消失后调用 check_file(register=True) → 拒且零注册
            reg_rev_backup = reg_chain["review_path"].read_bytes()
            reg_chain["review_path"].unlink()
            try:
                before = self._snapshot_ledger()
                with self.assertRaises(ledger_core.LedgerError) as caught:
                    drawing.check_file(
                        reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                        waiver_seq=reg_waiver["seq"], expected_finding_hash=reg_fhash,
                    )
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self._assert_zero_side_effects(before)
            finally:
                reg_chain["review_path"].write_bytes(reg_rev_backup)
            # 5d) 恢复原状后 check_file(register=True) 合法注册成功并落 drawing.validated
            reg_findings = drawing.check_file(
                reg_path, root=reg_root, register=True, strict=False, now=self._tick(),
                waiver_seq=reg_waiver["seq"], expected_finding_hash=reg_fhash,
            )
            self.assertEqual([f for f in reg_findings if f.get("severity") == "block"], [])
            self.assertTrue(any(e["type"] == "drawing.validated" and e["payload"]["drawing_id"] == "DRW-0093"
                                for e in self.ledger.verified_events()))
        finally:
            self.root, self.ledger, self.grants = orig_root, orig_ledger, orig_grants

        # 6) 撤销豁免授权后锁内复核失效 + 授权已过期拒绝
        block2 = _finalize_block(_sample_drawing_block(drawing_id="DRW-0092", prd_hash_hex=phash))
        art2 = self._register_drawing(block2)
        fhash2 = self._seed_run_debt(block2)
        chain2 = self._build_waiver_chain(block2, art2, fhash2, review_id="RV-REVOKE")
        waiver_ev2 = drawing.record_evidence_waiver(self.root, chain2["payload"], actor=SUPERVISOR, block=block2, at=self._tick())
        self._tick()
        self.grants.revoke(
            actor=SUPERVISOR, capability_ref="operator@2026-12-01:revoke-waiver",
            grant_id=str(chain2["wgrant"]["seq"]), reason="撤销豁免授权",
        )
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.close_drawing(
                block2, self.root, reason="授权已撤销", capability_ref=CAP_WAIVE,
                waiver_seq=waiver_ev2["seq"], expected_finding_hash=fhash2, at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        past_expiry = (self.moment - timedelta(seconds=1)).isoformat()
        exp_chain = self._build_waiver_chain(block2, art2, fhash2, review_id="RV-EXPIRED", waive_expires_at=past_expiry)
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, exp_chain["payload"], actor=SUPERVISOR, block=block2, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 7) P1-5 / P2-3 提交竞态反例：closure.confirm 收集后、追加前撤销授权 → 锁内复核头变化重判并拒写 milestone.closed
        race_root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        orig_root, orig_ledger, orig_grants = self.root, self.ledger, self.grants
        try:
            self.root = race_root
            self.ledger = Ledger(race_root)
            self.grants = GrantCli(race_root, now=lambda: self.moment)
            r_block, r_art = self._setup_milestone_fixture()
            r_data = closure._collect(race_root, "M1", today=T0.date(), check_at=self._tick())
            r_gap = next(item for item in r_data["gaps"] if item.get("code") == "E_RUN_DEBT_EXPIRED")
            r_fhash = closure_model.finding_hash(r_gap)
            r_chain = self._build_waiver_chain(r_block, r_art, r_fhash, review_id="RV-RACE")
            drawing.record_evidence_waiver(race_root, r_chain["payload"], actor=SUPERVISOR, block=r_block, at=self._tick())

            injected = {"done": False}
            real_locked = Ledger.locked

            @contextmanager
            def _race_locked(inst: Ledger):
                if not injected["done"] and inst.dir.parent.resolve() == race_root:
                    injected["done"] = True
                    self.grants.revoke(
                        actor=SUPERVISOR, capability_ref="operator@2026-12-01:race-revoke",
                        grant_id=str(r_chain["wgrant"]["seq"]), reason="收集后追加前撤销授权",
                    )
                with real_locked(inst):
                    yield

            buf = io.StringIO()
            with patch.object(Ledger, "locked", _race_locked), redirect_stdout(buf):
                rc = closure.confirm("M1", race_root, as_json=True, now=self._tick())
            self.assertTrue(injected["done"])
            self.assertEqual(rc, 2)
            out = json.loads(buf.getvalue())
            self.assertFalse(out["ok"])
            self.assertEqual(out["columns"]["counts"]["waived"], 0)
            self.assertIn("E_RUN_DEBT_EXPIRED", {g["code"] for g in out["gaps"]})
            self.assertEqual([e for e in self.ledger.verified_events() if e["type"] == "milestone.closed"], [])
        finally:
            self.root, self.ledger, self.grants = orig_root, orig_ledger, orig_grants

    # ---------------------------------------------------------------- AC-211 c5 (C-24)
    def test_report_has_three_columns(self) -> None:
        fixture = self.root / "gate_state.json"
        fixture.write_text("true", encoding="utf-8")
        (self.root / "gate_state.py").write_text("import json\nassert json.load(open('gate_state.json'))\n", encoding="utf-8")
        cmd = "{python} gate_state.py"
        block, art = self._setup_milestone_fixture(green_cmd=cmd)
        before_data = closure._collect(self.root, "M1", today=T0.date(), check_at=T0.isoformat())
        self.assertTrue(before_data["gaps"])
        debt_gap = next(item for item in before_data["gaps"] if item.get("code") == "E_RUN_DEBT_EXPIRED")
        fhash = closure_model.finding_hash(debt_gap)
        chain = self._build_waiver_chain(block, art, fhash, finding_code="E_RUN_DEBT_EXPIRED", review_id="RV-COL-01")
        waiver_ev = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())

        def _run_check(as_json: bool = True, now_str: str | None = None) -> tuple[int, str]:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = closure.check("M1", self.root, as_json=as_json, now=now_str or self._tick())
            return rc, buf.getvalue()

        rc1, raw1 = _run_check(True, (T0 + timedelta(hours=1)).isoformat())
        rc2, raw2 = _run_check(True, (T0 + timedelta(hours=1)).isoformat())
        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        report1, report2 = json.loads(raw1), json.loads(raw2)
        self.assertEqual(report1["digest"], report2["digest"], "同树同输入 digest 必须稳定")
        self.assertTrue(report1["ok"])
        self.assertEqual(report1["gaps"], [])

        cols = report1["columns"]
        self.assertEqual(set(cols.keys()), {"verified", "waived", "ratchet_exceptions", "counts"})
        # 栏 1：verified 不包含任何 evidence_waiver 或 ratchet_exception
        self.assertEqual(cols["counts"]["verified"], 2)
        self.assertTrue(all(entry.get("kind") != "evidence_waiver" for entry in cols["verified"]))
        # 栏 2：性质豁免保留原 finding、review_id、decision_by、authorization_seq、无 expires_at
        self.assertEqual(cols["counts"]["waived"], 1)
        waived_row = cols["waived"][0]
        self.assertEqual(waived_row["waiver_seq"], waiver_ev["seq"])
        self.assertEqual(waived_row["review_id"], "RV-COL-01")
        self.assertEqual(waived_row["decision_by"], CAP_WAIVE)
        self.assertEqual(waived_row["authorization_seq"], chain["wgrant"]["seq"])
        self.assertEqual(waived_row["finding_hash"], fhash)
        self.assertEqual(waived_row["finding"]["code"], "E_RUN_DEBT_EXPIRED")
        self.assertNotIn("expires_at", waived_row)
        # 原 finding 不被吞掉，仍保留在 findings 里
        preserved = [f for f in report1["findings"] if f.get("code") == "E_RUN_DEBT_EXPIRED"]
        self.assertEqual(len(preserved), 1)
        self.assertEqual(preserved[0]["waived_by_seq"], waiver_ev["seq"])
        # 栏 3：R1 限期棘轮例外（带 owner + due）与永久豁免分列
        self.assertEqual(cols["counts"]["ratchet_exceptions"], 1)
        r1_row = cols["ratchet_exceptions"][0]
        self.assertEqual(r1_row["subject"], "src/codist/legacy_fixture.py")
        self.assertEqual(r1_row["owner"], "supervisor")
        self.assertEqual(r1_row["due"], "M2@2027-06-01")
        instant = (T0 + timedelta(hours=1)).isoformat()
        gathered = closure._collect(self.root, "M1", today=T0.date(), check_at=instant)
        golden_digest = "a2b0b931706538e84834044fcef6b452780701bf7bb4703f7e55cfbca1aea7b7"
        self.assertEqual(gathered["legacy_digest"], golden_digest)
        old_event = self.ledger.append("milestone.closed", closure.ACTOR, {"kind": "milestone", "id": "M1"},
                                       {"milestone_id": "M1", "evidence_digest": golden_digest}, at=self._tick())
        golden = self.ledger.path.read_bytes()
        self.assertTrue(json.loads(_run_check(True, instant)[1])["event_digest_matches"])
        self.assertEqual(json.loads(_run_check(True, instant)[1])["event_digest_basis"], "legacy")
        def confirm():
            buf = io.StringIO()
            with redirect_stdout(buf): result = closure.confirm("M1", self.root, as_json=True, now=instant)
            return result, json.loads(buf.getvalue())
        self.assertTrue(confirm()[1]["appended"], "旧摘要只供解释，不得误报本次幂等")
        self.assertEqual(self.ledger.verify(), old_event["seq"] + 1)
        self.assertTrue(self.ledger.path.read_bytes().startswith(golden))

        # P2-1：文本报告与 JSON / digest 同源，必须展示原 finding、review_id、decision_by、auth_seq 及 R1 例外明细
        rc_txt, text_out = _run_check(False, (T0 + timedelta(hours=1)).isoformat())
        self.assertEqual(rc_txt, 0)
        for token in ("E_RUN_DEBT_EXPIRED", "DRW-0091/T01/C-01", "RV-COL-01", CAP_WAIVE,
                      f"auth_seq={chain['wgrant']['seq']}", "src/codist/legacy_fixture.py", "M2@2027-06-01"):
            self.assertIn(token, text_out)

        # P2-1：更改 arch/ratchet.json 令旧树快照豁免失效；在同树仅变更有效 R1 例外 owner/due 时报告与 digest 必变
        (self.root / "arch" / "ratchet.json").write_text(json.dumps({
            "src/codist/legacy_fixture.py": {"lines": 450, "owner": "architect", "due": "M2@2027-07-01"},
        }, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(_run_check(True, (T0 + timedelta(hours=1)).isoformat())[0], 2, "全树快照下修改 arch/ratchet.json 须令旧豁免失效")
        self.moment = datetime.fromisoformat(instant)
        chain_r1 = self._build_waiver_chain(block, art, fhash, finding_code="E_RUN_DEBT_EXPIRED", review_id="RV-COL-R1")
        drawing.record_evidence_waiver(self.root, chain_r1["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        instant = (self.moment + timedelta(minutes=10)).isoformat()
        rc_r1, raw_r1 = _run_check(True, instant)
        self.assertEqual(rc_r1, 0)
        report_r1 = json.loads(raw_r1)
        self.assertNotEqual(report1["digest"], report_r1["digest"], "R1 例外 owner/due 变化必须改变当前 digest")
        self.assertEqual(report_r1["columns"]["ratchet_exceptions"][0]["owner"], "architect")
        self.assertEqual(report_r1["columns"]["ratchet_exceptions"][0]["due"], "M2@2027-07-01")
        # 纯 R1 变更对照（无豁免变化，固定 verified + waived=[]，仅改 owner/due → digest 必变）
        r1_only_a = closure_model.three_column_report(report_r1["evidence"][:2], [], [{"subject": "src/codist/legacy_fixture.py", "owner": "supervisor", "due": "M2@2027-06-01"}])
        r1_only_b = closure_model.three_column_report(report_r1["evidence"][:2], [], [{"subject": "src/codist/legacy_fixture.py", "owner": "architect", "due": "M2@2027-07-01"}])
        self.assertNotEqual(closure_model.evidence_digest(closure_model.decision_summary(report_r1["evidence"][:2], r1_only_a), []),
                            closure_model.evidence_digest(closure_model.decision_summary(report_r1["evidence"][:2], r1_only_b), []))
        self.assertTrue(confirm()[1]["appended"])
        self.assertEqual(self.ledger.verify(), old_event["seq"] + 6)
        before = self._snapshot_ledger()
        self.assertTrue(confirm()[1]["idempotent"])
        self._assert_zero_side_effects(before)
        real_locked = Ledger.locked
        @contextmanager
        def drift(inst):
            fixture.write_text("false", encoding="utf-8")
            with real_locked(inst): yield
        with patch.object(Ledger, "locked", drift):
            status, raced = confirm()
        self.assertEqual(status, 2)
        self.assertFalse(raced["idempotent"])
        self._assert_zero_side_effects(before)
        self.assertTrue(self.ledger.path.read_bytes().startswith(golden))
        fixture.write_text("true", encoding="utf-8")

        # 豁免决定变化（新的 review_id / authorization_seq）必须改变 digest
        self.moment = datetime.fromisoformat(instant)
        chain2 = self._build_waiver_chain(block, art, fhash, finding_code="E_RUN_DEBT_EXPIRED", review_id="RV-COL-02")
        drawing.record_evidence_waiver(self.root, chain2["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        instant = (self.moment + timedelta(minutes=10)).isoformat()
        rc3, raw3 = _run_check(True, instant)
        self.assertEqual(rc3, 0)
        report3 = json.loads(raw3)
        self.assertNotEqual(report_r1["digest"], report3["digest"], "豁免决定变化必须改变当前 digest")

        # P1-4：跨版本复用拒绝 —— DRW-0091 升版为 rev2 注册后，旧 rev1 豁免不得解除 M1 缺口
        v2_block = _finalize_block(copy.deepcopy(block) | {"revision": 2, "title": "rev2 升版"})
        self._register_drawing(v2_block)
        write_artifact(self.root, v2_block)
        rc_v2, raw_v2 = _run_check(True, instant)
        self.assertEqual(rc_v2, 2)
        v2_report = json.loads(raw_v2)
        self.assertFalse(v2_report["ok"])
        self.assertEqual(v2_report["columns"]["counts"]["waived"], 0)

        # P2-2：隔离违规命令即使退出码巧合等于预期，也不得同时入 gap 与 verified
        iso_inputs = {"tasks": [], "acs": [{"ac_id": "AC-ISO", "kind": "command", "cmd": "fake", "expect_exit": 2, "deferred": False}]}
        iso_results = {"tasks": {}, "acs": {"AC-ISO": {"actual_exit": 2, "actual_code": "E_TEST_ISOLATION", "isolation_violation": True}}}
        iso_findings = closure_model.l1_closure(iso_inputs, iso_results)
        self.assertTrue(any(f.get("gap") and f.get("subject") == "AC-ISO" for f in iso_findings))
        iso_entries = closure_model.evidence_entries(iso_inputs, iso_results, {}, iso_findings)
        iso_cols = closure_model.three_column_report(closure_model.summary_entries(iso_entries), [], [])
        self.assertEqual(iso_cols["counts"]["verified"], 0, "隔离违规命令绝不可计入 verified")

    # ---------------------------------------------------------------- AC-211 c6 (C-25)
    def test_waiver_has_no_expiry(self) -> None:
        self.assertIn("evidence.waived", ledger_core.EVENT_TYPES)
        self.assertIn("evidence.waived", ledger_shapes.SHAPES)
        self.assertEqual(ledger_core.allowed_roles("evidence.waived"), frozenset({"supervisor"}))

        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block)
        obj = {"kind": "drawing", "id": "DRW-0091", "rev": 1}
        fhash = self._seed_run_debt(block)
        bare_payload = {
            "finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash,
            "conclusion": "discipline_only", "review_id": "RV-C6-BARE", "decision_by": CAP_WAIVE,
            "review_grant_seq": 1, "authorization_seq": 3, "review_digest": "c" * 64, "rerun_digest": "d" * 64,
        }

        # 1) 带 expires_at 或多余键 → 真实账本入口以 E_LEDGER_SCHEMA 拒绝且零追加
        for label, bad in (
            ("expires_at", bare_payload | {"expires_at": "2027-01-01T00:00:00+08:00"}),
            ("extra_key", bare_payload | {"extra": "forbidden"}),
        ):
            before = self._snapshot_ledger()
            with self.subTest(case=label), self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                self.ledger.append("evidence.waived", SUPERVISOR, obj, bad, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            self._assert_zero_side_effects(before)

        # 2) P1-1：写边界拒绝“无真实授权/评审前件”的直接 Ledger.append → E_LEDGER_SCHEMA 且零字节变化
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.PayloadSchemaError) as caught:
            self.ledger.append("evidence.waived", SUPERVISOR, obj, bare_payload, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self._assert_zero_side_effects(before)

        # 3) 建立真实两步授权 + 独立评审原件，验证封套 object 不匹配被拒 (P1-1)
        (self.root / "tests").mkdir()
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-C6")
        before = self._snapshot_ledger()
        with self.assertRaisesRegex(ledger_core.LedgerError, "缺本轮宿主收据"):
            self.ledger.append("evidence.waived", SUPERVISOR, obj, chain["payload"], at=self._tick())
        with self.assertRaisesRegex(ledger_core.LedgerError, "落账主体缺失"):
            drawing.record_evidence_waiver(self.root, chain["payload"], actor={"role": "supervisor"}, block=block, at=self._tick())
        self._assert_zero_side_effects(before)
        real_commit = Ledger._commit_raw
        late_input = self.root / "tests/late.json"
        def drifting_commit(inst, *args, **kwargs):
            late_input.write_text("{}", encoding="utf-8")
            return real_commit(inst, *args, **kwargs)
        with patch.object(Ledger, "_commit_raw", drifting_commit), self.assertRaisesRegex(ledger_core.LedgerError, "提交输入已漂移"):
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self._assert_zero_side_effects(before)
        late_input.unlink()
        (self.root / "run").mkdir(exist_ok=True); (self.root / "run/unrelated.json").write_text("{}", encoding="utf-8")
        def wrong_object(inst, kind, actor, obj, payload, **kwargs):
            return real_commit(inst, kind, actor, obj | {"id": "DRW-OTHER"}, payload, **kwargs)
        with patch.object(Ledger, "_commit_raw", wrong_object), self.assertRaisesRegex(ledger_core.PayloadSchemaError, "封套 object"):
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self._assert_zero_side_effects(before)

        # 4) P2-3：非 supervisor 角色越权写入 → CapabilityError(E_CAPABILITY)，零业务写入 + 保留 capability.denied 审计留痕
        denied_before = len([e for e in self.ledger.verified_events() if e["type"] == "capability.denied"])
        for bad_role in ("worker", "reviewer", "operator", "validator"):
            with self.subTest(role=bad_role), self.assertRaises(ledger_core.CapabilityError) as caught:
                self.ledger.append("evidence.waived", {"role": bad_role, "id": f"bad-{bad_role}"}, obj, chain["payload"], at=self._tick())
            self.assertEqual(caught.exception.code, "E_CAPABILITY")
        all_after_denied = self.ledger.verified_events()
        self.assertEqual([ev for ev in all_after_denied if ev["type"] == "evidence.waived"], [], "越权尝试不得产生任何业务写入")
        denied_events = [e for e in all_after_denied if e["type"] == "capability.denied"]
        self.assertEqual(len(denied_events) - denied_before, 4, "越权尝试必须保留 capability.denied 审计留痕")
        self.assertTrue(all(e["payload"]["attempted_type"] == "evidence.waived" for e in denied_events[denied_before:]))

        # 5) supervisor 凭真实前件在写边界写入合法无到期 evidence.waived → 通过账本链校验与 payload_report
        ev = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(ev["type"], "evidence.waived")
        self.assertEqual(ev["seq"], len(all_after_denied) + 1)
        self.assertNotIn("expires_at", ev["payload"])
        self.assertGreaterEqual(self.ledger.verify(), 1)
        self.assertGreaterEqual(ledger_core.payload_report(self.ledger.verified_events()), 1)

        # 6) review.waived 的 expires_at 必填语义完全不变（经 P-08 中央 record_waiver 写门禁）
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.PayloadSchemaError) as caught:
            self.ledger.record_waiver(
                {"object": {"kind": "drawing", "id": "DRW-0091", "revision": 1},
                 "reason": "缺到期", "authorization": "operator@2026-12-01:placeholder"},
                actor=SUPERVISOR,
                at=self._tick(),
            )
        self.assertEqual(caught.exception.code, "E_SEGMENT_TAMPERED")
        self._assert_zero_side_effects(before)
        rw, rw_created = self.ledger.record_waiver(
            {"object": {"kind": "drawing", "id": "DRW-0091", "revision": 1},
             "reason": "占位放行仍须到期", "expires_at": EXPIRY,
             "authorization": "operator@2026-12-01:placeholder"},
            actor=SUPERVISOR,
            at=self._tick(),
        )
        self.assertTrue(rw_created)
        self.assertEqual(rw["type"], "review.waived")
        self.assertEqual(rw["payload"]["expires_at"], EXPIRY)

    def test_central_write_tx_replay_rechecks_and_visible_prefix_cas(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block); fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-CENTRAL")
        real_write_tx, real_commit, calls, permits = Ledger.write_tx, Ledger._commit_raw, [], []
        def spy_write_tx(inst, entrypoint_id=None, *args, **kwargs):
            calls.append(entrypoint_id)
            return real_write_tx(inst, entrypoint_id, *args, **kwargs)
        def spy_commit(inst, *args, **kwargs):
            permit = ledger_write_tx._active_tx_permit.get()
            if permit is not None: permits.append(permit.entrypoint_id)
            return real_commit(inst, *args, **kwargs)
        with patch.object(Ledger, "write_tx", spy_write_tx), patch.object(Ledger, "_commit_raw", spy_commit):
            first = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(calls, ["drawing.record_evidence_waiver"]); self.assertIn("drawing.record_evidence_waiver", permits)
        before = self._snapshot_ledger()
        with patch.object(drawing, "_waiver_run", wraps=drawing._waiver_run) as rerun:
            again = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(again["seq"], first["seq"]); self.assertEqual(rerun.call_count, 1); self._assert_zero_side_effects(before)
        future = self.moment + timedelta(hours=1)
        self.ledger.append("note.recorded", {"role": "worker", "id": "fixture"}, {"kind": "note", "id": "waiver-barrier"},
                           {"note_id": "waiver-barrier", "kind": "risk", "affects_current": False, "text": "visible prefix drift"}, at=future.isoformat())
        before, original_run = self._snapshot_ledger(), drawing._waiver_run
        def advance_after_prepare(*args, **kwargs):
            result = original_run(*args, **kwargs); self.moment = future; return result
        with patch.object(drawing, "_waiver_run", side_effect=advance_after_prepare), self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block)
        self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH"); self._assert_zero_side_effects(before)

    def test_closed_drawing_precedes_waiver_host_run(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block); fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-CLOSED-FIRST")
        waived = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        drawing.close_drawing(block, self.root, reason="closed before waiver replay", capability_ref=CAP_WAIVE, at=self._tick())
        self._write_drawing_md(_finalize_block(copy.deepcopy(block) | {"title": block["title"] + "!"}))
        with patch.object(drawing, "_waiver_run", side_effect=AssertionError("closed drawing must not run waiver host")):
            findings = drawing.check_file(self.root / "drawings/DRW-0091.md", root=self.root, register=True, strict=False,
                                          now=self._tick(), waiver_seq=waived["seq"], expected_finding_hash=fhash)
        self.assertIn("E_SCOPE_FROZEN", [row.get("code") for row in findings])

    def test_registration_phase_b_rechecks_waiver_tree(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        orig = self.root, self.ledger, self.grants
        try:
            self.root, self.ledger, self.grants = root, Ledger(root), GrantCli(root, now=lambda: self.moment)
            prd = cs.seed_project(root); block = cs.resign(cs.base_block(prd, drawing_id="DRW-0096", revision=1))
            (root / "tests").mkdir(); (root / "tests/test_demo.py").write_text("import unittest\nclass Demo(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n", encoding="utf-8")
            for task in block["tasks"]:
                for step in task.get("steps") or ():
                    if isinstance(step.get("run"), dict): step["run"]["cmd"] = "{python} -m unittest tests.test_demo"
            for ep in block["architecture"].get("entrypoints") or ():
                ep["invoke"] = "{python} -m unittest tests.test_demo"; ep["e2e"]["cmd"] = ep["invoke"]
            for wiring in block["architecture"].get("wiring") or ():
                wiring["e2e"]["cmd"] = "{python} -m unittest tests.test_demo"
                if "negative" in wiring: wiring["negative"]["cmd"] = "{python} -c \"import sys; sys.stderr.write('E_CMD_NOT_PORTABLE: x\\n'); sys.exit(2)\""
            block = cs.resign(block); path = cs.write_candidate(root, block)
            art = self._register_drawing(block); finding = self._seed_run_debt(block)
            chain = self._build_waiver_chain(block, art, finding, review_id="RV-PHASE-B", source=path)
            waived = drawing.record_evidence_waiver(root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick(), source=path)
            real_verify, calls = drawing._verify_drawing_waiver, [0]
            def tamper_after_phase_a(*args, **kwargs):
                result = real_verify(*args, **kwargs); calls[0] += 1
                if calls[0] == 2: (root / "tests/late.json").write_text("{}", encoding="utf-8")
                return result
            before = self._snapshot_ledger()
            with patch.object(drawing, "_verify_drawing_waiver", tamper_after_phase_a), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.check_file(path, root=root, register=True, strict=False, now=self._tick(), waiver_seq=waived["seq"], expected_finding_hash=finding)
            self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH"); self._assert_zero_side_effects(before)
        finally:
            self.root, self.ledger, self.grants = orig

    def test_waiver_registration_reuses_preexisting_orphan_snapshots(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        orig = self.root, self.ledger, self.grants
        try:
            self.root, self.ledger, self.grants = root, Ledger(root), GrantCli(root, now=lambda: self.moment)
            prd = cs.seed_project(root); block = cs.resign(cs.base_block(prd, drawing_id="DRW-0097", revision=1))
            (root / "tests").mkdir(); (root / "tests/test_demo.py").write_text("import unittest\nclass Demo(unittest.TestCase):\n    def test_ok(self): self.assertTrue(True)\n", encoding="utf-8")
            for task in block["tasks"]:
                for step in task.get("steps") or ():
                    if isinstance(step.get("run"), dict): step["run"]["cmd"] = "{python} -m unittest tests.test_demo"
            for ep in block["architecture"].get("entrypoints") or ():
                ep["invoke"] = "{python} -m unittest tests.test_demo"; ep["e2e"]["cmd"] = ep["invoke"]
            for wiring in block["architecture"].get("wiring") or ():
                wiring["e2e"]["cmd"] = "{python} -m unittest tests.test_demo"
                if "negative" in wiring: wiring["negative"]["cmd"] = "{python} -c \"import sys; sys.stderr.write('E_CMD_NOT_PORTABLE: x\\n'); sys.exit(2)\""
            block = cs.resign(block); path = cs.write_candidate(root, block)
            art = {"kind": "drawing", "id": block["drawing_id"], "rev": 1, "hash": drawing_hash(block)}
            finding = self._seed_run_debt(block)
            drawing_archive.write_immutable_drawing_json(root, block["drawing_id"], 1, artifact_bytes(block))
            drawing_archive.write_immutable_archive(root, block["drawing_id"], 1, path.read_bytes())
            chain = self._build_waiver_chain(block, art, finding, review_id="RV-ORPHAN", source=path)
            waived = drawing.record_evidence_waiver(root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick(), source=path)
            findings = drawing.check_file(path, root=root, register=True, strict=False, now=self._tick(), waiver_seq=waived["seq"], expected_finding_hash=finding)
            self.assertEqual([f for f in findings if f.get("severity") == "block"], [])
            self.assertTrue(any(ev["type"] == "drawing.validated" and ev["payload"]["drawing_id"] == block["drawing_id"] for ev in self.ledger.verified_events()))
        finally:
            self.root, self.ledger, self.grants = orig

    def test_hidden_grant_revocation_blocks_waiver_commit(self) -> None:
        _, phash = self._write_prd()
        block = _finalize_block(_sample_drawing_block(prd_hash_hex=phash))
        art = self._register_drawing(block); fhash = self._seed_run_debt(block)
        chain = self._build_waiver_chain(block, art, fhash, review_id="RV-HIDDEN-REVOKE")
        future = self.moment + timedelta(hours=1)
        self.grants.revoke(actor=SUPERVISOR, capability_ref=CAP_WAIVE, grant_id=str(chain["wgrant"]["seq"]), reason="hidden revoke", at=future.isoformat())
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH"); self._assert_zero_side_effects(before)

    def test_t12_input_identity_and_counterexamples(self) -> None:
        # 1) 缺失输入 hold.json 收集后出现 → 签发/收口均拒且零写；反向 assets/proof.txt 在收口副本不消失
        (self.root / "hold_gate.py").write_text("import pathlib, sys\nsys.exit(1 if pathlib.Path('hold.json').exists() else 0)\n", encoding="utf-8")
        (self.root / "assets").mkdir(); (self.root / "assets/proof.txt").write_text("ok", encoding="utf-8")
        _, phash = self._write_prd(verify={"kind": "file", "path": "assets/proof.txt", "contains": "ok"})
        block = _finalize_block(_sample_drawing_block(cmd="{python} hold_gate.py", prd_hash_hex=phash))
        art = self._register_drawing(block); fhash = self._seed_run_debt(block); write_artifact(self.root, block)
        write_registry(self.root, [{"drawing_id": block["drawing_id"], "revision": 1, "drawing_hash": art["hash"], "prd_hash": phash, "at": self.moment.isoformat()}])
        (self.root / "docs").mkdir(); (self.root / "docs/plan.milestones.json").write_text(json.dumps({"schema": "codist/plan-milestones@2", "milestones": [{"id": "M1", "title": "M1"}], "requirement_milestone": {"REQ-01": "M1"}}), encoding="utf-8")
        (self.root / "arch").mkdir()
        for name, txt in (("ratchet.json", "{}"), ("layers-allowlist.json", "[]"), ("clock-allowlist.json", "[]")): (self.root / "arch" / name).write_text(txt, encoding="utf-8")
        chain, real_commit, hold = self._build_waiver_chain(block, art, fhash, review_id="RV-HOLD"), Ledger._commit_raw, self.root / "hold.json"
        def spawn_hold(inst, *args, **kwargs): hold.write_text("{}", encoding="utf-8"); return real_commit(inst, *args, **kwargs)
        before = self._snapshot_ledger()
        with patch.object(Ledger, "_commit_raw", spawn_hold), self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before); hold.unlink()
        # 4) 同进程伪造 HostRun（空快照摘要 & 无产地见证）→ 写边界拒且零写
        obj, head_h = {"kind": "drawing", "id": "DRW-0091", "rev": 1}, self.ledger.verified_events()[-1]["hash"]
        for forged in (waiver_receipt_model.HostRun("", (), canonical_bytes(chain["rerun"])),
                       waiver_receipt_model.HostRun(chain["rerun"]["snapshot_digest"], (), canonical_bytes(chain["rerun"]))):
            before, tok = self._snapshot_ledger(), ledger_store._host_waiver.set((self.root, head_h, forged))
            try:
                with self.assertRaises(ledger_core.PayloadSchemaError) as caught: self.ledger.append("evidence.waived", SUPERVISOR, obj, chain["payload"], at=self._tick())
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
            finally: ledger_store._host_waiver.reset(tok)
            self._assert_zero_side_effects(before)
        # 3b) 缺断言基线拒；8) 拿锁后到最终检查间授权到期拒
        rg_nb = self._record_stage_grant(art, fhash, stage="nature_review"); _, _, rd_nb, _ = self._record_nature_review(art, fhash, review_id="RV-NOBASE", include_baseline=False)
        probe_nb = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash, "review_id": "RV-NOBASE", "review_digest": rd_nb, "review_grant_seq": rg_nb["seq"]}
        nb_rec = drawing.host_rerun_receipt(self.root, block, self.ledger.verified_events(), probe_nb)
        wg_nb = self._record_stage_grant(art, fhash, stage="waiver", review_id="RV-NOBASE", review_digest=rd_nb, rerun_digest=content_hash(nb_rec))
        before = self._snapshot_ledger()
        with self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(self.root, probe_nb | {"conclusion": "discipline_only", "decision_by": CAP_WAIVE, "authorization_seq": wg_nb["seq"], "rerun_digest": content_hash(nb_rec)}, actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
        self.moment = T0.replace(hour=11, minute=59, second=50); mid_chain = self._build_waiver_chain(block, art, fhash, review_id="RV-MIDEXP", waive_expires_at=T0.replace(hour=12).isoformat())
        self.moment = T0.replace(hour=11, minute=59, second=59); real_approve = ledger_store._approve_waiver
        def slow_approve(root, ev, evs): self.moment = T0.replace(hour=12, minute=0, second=1); return real_approve(root, ev, evs)
        before = self._snapshot_ledger()
        with patch.object(ledger_store, "_approve_waiver", slow_approve), self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(self.root, mid_chain["payload"], actor=SUPERVISOR, block=block, at=None)
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
        # assets/proof.txt 收口通过；锁前创建 hold.json 收口拒；2) setup 暂改身份文件作废；6) 候选映射文件断言；9) P2 限期人工 AC
        (self.root / "reviews/RV-MIDEXP/review.json").unlink(missing_ok=True)
        self.moment = T0.replace(hour=12, minute=3); drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        buf = io.StringIO()
        with redirect_stdout(buf): rc = closure.check("M1", self.root, as_json=True, now=self._tick())
        self.assertEqual(rc, 0); self.assertTrue(json.loads(buf.getvalue())["ok"])
        real_locked = Ledger.locked
        @contextmanager
        def hold_race(inst):
            hold.write_text("{}", encoding="utf-8")
            with real_locked(inst): yield
        before, buf = self._snapshot_ledger(), io.StringIO()
        with patch.object(Ledger, "locked", hold_race), redirect_stdout(buf): rc = closure.confirm("M1", self.root, as_json=True, now=self._tick())
        self.assertEqual(rc, 2); self._assert_zero_side_effects(before); hold.unlink()
        t_root, orig = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve(), (self.root, self.ledger, self.grants)
        try:
            self.root, self.ledger, self.grants = t_root, Ledger(t_root), GrantCli(t_root, now=lambda: self.moment)
            (t_root / "cfg.json").write_text('"bad"', encoding="utf-8")
            _, tp = self._write_prd(verify={"kind": "cases", "setup": ["{python} -c \"import pathlib; pathlib.Path('cfg.json').write_text('ok')\""],
                                            "cases": [{"id": "c1", "cmd": "{python} -c \"import pathlib; assert pathlib.Path('cfg.json').read_text()=='ok'\"", "expect_exit": 0},
                                                      {"id": "c2", "cmd": "{python} -c \"import pathlib; pathlib.Path('cfg.json').write_text('bad')\"", "expect_exit": 0}]})
            tb = _finalize_block(_sample_drawing_block(drawing_id="DRW-TMP1", prd_hash_hex=tp)); ta = self._register_drawing(tb); tf = self._seed_run_debt(tb)
            tc = self._build_waiver_chain(tb, ta, tf, review_id="RV-SETUP-MUT"); self.assertFalse(tc["rerun"]["green_gate_ok"])
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(t_root, tc["payload"], actor=SUPERVISOR, block=tb, at=self._tick())
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE"); self._assert_zero_side_effects(before)
            # 6) 候选在 candidate.md、文件断言读 drawings/DRW-CAND.md → staging 到门读路径并显式声明 source_map
            _, cp = self._write_prd(verify={"kind": "file", "path": "drawings/DRW-CAND.md", "contains": "DRW-CAND"})
            cb = _finalize_block(_sample_drawing_block(drawing_id="DRW-CAND", prd_hash_hex=cp)); cand = self._write_drawing_md(cb).rename(t_root / "candidate.md")
            ca, cf = {"kind": "drawing", "id": "DRW-CAND", "rev": 1, "hash": drawing_hash(cb)}, self._seed_run_debt(cb)
            cc = self._build_waiver_chain(cb, ca, cf, review_id="RV-CAND", source=cand)
            self.assertEqual(cc["rerun"]["source_map"], {"drawings/DRW-CAND.md": "candidate.md"}); self.assertTrue(cc["rerun"]["files"][0]["ok"]); self.assertTrue(cc["rerun"]["green_gate_ok"])
            # 9) P2：限期人工 AC 次日重放昨日 check_at 按核验瞬间复现，不按次日墙钟
            (t_root / "dispatch/M1").mkdir(parents=True, exist_ok=True)
            (t_root / "dispatch/M1/manual.jsonl").write_text(json.dumps({"ac_id": "AC-01", "owner": "supervisor", "due": "2026-12-01", "status": "verified", "by": "op", "at": "2026-12-01T10:00:00+08:00", "evidence": "docs/ok"}) + "\n", encoding="utf-8")
            _, mp = self._write_prd(verify={"kind": "manual", "who": "op", "what": "ok", "why": "fixture"})
            mb = _finalize_block(_sample_drawing_block(drawing_id="DRW-MAN1", prd_hash_hex=mp)); ma = self._register_drawing(mb); mf = self._seed_run_debt(mb)
            mc = self._build_waiver_chain(mb, ma, mf, review_id="RV-MAN"); mw = drawing.record_evidence_waiver(t_root, mc["payload"], actor=SUPERVISOR, block=mb, at=self._tick())
            mproof = _write_json(t_root / "run/proof-man.json", {"review": mc["review_doc"], "rerun": mc["rerun"]}, root=t_root)
            ev_map = {e["seq"]: e for e in self.ledger.verified_events()}; self.moment = T0 + timedelta(days=1)
            closure_debt.waive_decision(t_root, {"debt_sha256": mf}, {"artifact": ma, "code": "E_RUN_DEBT_EXPIRED"}, ev_map, mw["seq"], mproof, check_at="2026-12-01T23:59:00+08:00")
            with self.assertRaisesRegex(ValueError, "绿门或 PRD AC"):
                closure_debt.waive_decision(t_root, {"debt_sha256": mf}, {"artifact": ma, "code": "E_RUN_DEBT_EXPIRED"}, ev_map, mw["seq"], mproof, check_at="2026-12-02T09:00:00+08:00")
        finally: self.root, self.ledger, self.grants = orig

    def test_t13_snapshot_and_seven_counterexamples(self) -> None:
        # #1 joinpath 路径、~ 前缀普通文件、文件/目录同名排除区分、walk 权限失败拒证
        self.assertFalse(waiver_snapshot.is_excluded("assets/__pycache__", is_dir=False) or waiver_snapshot.is_excluded("assets/.lock", is_dir=True) or waiver_snapshot.is_excluded("assets/.lock/examples.txt", is_dir=False) or waiver_snapshot.is_excluded("tmpfile", is_dir=False, temp_prefixes=("tmpfile/",)))
        self.assertTrue(waiver_snapshot.is_excluded("assets/__pycache__", is_dir=True) and waiver_snapshot.is_excluded("assets/.lock", is_dir=False) and waiver_snapshot.is_excluded("tmpfile/x", is_dir=False, temp_prefixes=("tmpfile/",)))
        self.assertEqual(waiver_snapshot.normalize_rel("order/./cfg.json"), "order/cfg.json")
        (self.root / "join_gate.py").write_text("import pathlib, sys\nsys.exit(1 if any(p.exists() for p in (pathlib.Path('assets').joinpath('hold.json'), pathlib.Path('~hold.json'), pathlib.Path('assets/__pycache__'))) else 0)\n", encoding="utf-8")
        (self.root / "assets").mkdir(); (self.root / "assets/proof.txt").write_text("ok", encoding="utf-8")
        block, art = self._setup_milestone_fixture(green_cmd="{python} join_gate.py")
        fhash = self._seed_run_debt(block); chain = self._build_waiver_chain(block, art, fhash, review_id="RV-T13-JOIN")
        jhold, thold, pfile, real_commit = self.root / "assets/hold.json", self.root / "~hold.json", self.root / "assets/__pycache__", Ledger._commit_raw
        for target in (jhold, thold, pfile):
            def spawn_target(inst, *a, _t=target, **kw): _t.write_text("{}", encoding="utf-8"); return real_commit(inst, *a, **kw)
            before = self._snapshot_ledger()
            with patch.object(Ledger, "_commit_raw", spawn_target), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before); target.unlink()
        def err_walk(self_p, *, on_error=None, follow_symlinks=False):
            if on_error is not None: on_error(PermissionError("unreadable"))
            return iter(())
        before = self._snapshot_ledger()
        with patch.object(Path, "walk", err_walk), self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE"); self._assert_zero_side_effects(before)
        def err_lock_commit(inst, *a, **kw):
            with patch.object(Path, "walk", err_walk): return real_commit(inst, *a, **kw)
        before = self._snapshot_ledger()
        with patch.object(Ledger, "_commit_raw", err_lock_commit), self.assertRaises(ledger_core.LedgerError) as caught:
            drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
        orig_walk, wcalls = Path.walk, [0]
        def fail_rescan(self_p, *, on_error=None, follow_symlinks=False):
            wcalls[0] += 1
            if wcalls[0] > 1 and on_error is not None: on_error(PermissionError("rescan denied"))
            return orig_walk(self_p, on_error=on_error, follow_symlinks=follow_symlinks)
        with patch.object(Path, "walk", fail_rescan), self.assertRaises(closure.InputError) as caught:
            closure._collect(self.root, "M1", today=T0.date(), check_at=self._tick())
        self.assertEqual(caught.exception.code, "E_HEAD_MISMATCH")
        waiver_ev = drawing.record_evidence_waiver(self.root, chain["payload"], actor=SUPERVISOR, block=block, at=self._tick())
        real_locked = Ledger.locked
        @contextmanager
        def jhold_race(inst):
            jhold.write_text("{}", encoding="utf-8")
            with real_locked(inst): yield
        before, buf = self._snapshot_ledger(), io.StringIO()
        with patch.object(Ledger, "locked", jhold_race), redirect_stdout(buf): rc = closure.confirm("M1", self.root, as_json=True, now=self._tick())
        self.assertEqual(rc, 2); self._assert_zero_side_effects(before); jhold.unlink()
        # #2 workspace 子目录里的身份文件（同拼写跨平台 + 无尾斜杠 order/cfg.json + 大小写不敏感卷异形目录）
        self.assertEqual(waiver_snapshot.locked_in_writable({".WAIVER-TMP/cfg.json": "a" * 64}, (".waiver-tmp/",)), (".WAIVER-TMP/cfg.json",))
        self.assertEqual(waiver_snapshot.locked_in_writable({"order/cfg.json": "a" * 64}, ("order",)), ("order/cfg.json",))
        self.assertEqual(waiver_snapshot.locked_in_writable({"order/cfg.json": "a" * 64}, ("order/./cfg.json",)), ("order/cfg.json",))
        self.assertEqual(waiver_snapshot.locked_in_writable({"order/cfg.json": "a" * 64}, ("order/cfg.json/",)), ("order/cfg.json",))
        self.assertEqual(waiver_snapshot.diff({".waiver-tmp/cfg.json": "a" * 64}, {".waiver-tmp/cfg.json": "b" * 64}, (".waiver-tmp/",)), [".waiver-tmp/cfg.json"])
        self.assertEqual(waiver_snapshot.diff({".waiver-tmp/cfg.json": "a" * 64}, {".waiver-tmp/cfg.json": "a" * 64, ".waiver-tmp/new.txt": "c" * 64}, (".waiver-tmp/",)), [])
        ws_root, orig = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve(), (self.root, self.ledger, self.grants)
        try:
            self.root, self.ledger, self.grants = ws_root, Ledger(ws_root), GrantCli(ws_root, now=lambda: self.moment)
            (ws_root / ".waiver-tmp").mkdir(); (ws_root / ".waiver-tmp/cfg.json").write_text("bad", encoding="utf-8")
            (ws_root / "ws_mut.py").write_text("import pathlib\np=pathlib.Path('.waiver-tmp/cfg.json'); old=p.read_text(); p.write_text('ok'); assert p.read_text()=='ok'; p.write_text(old)\n", encoding="utf-8")
            _, wp = self._write_prd(green_cmd="{python} ws_mut.py"); wb = _finalize_block(_sample_drawing_block(drawing_id="DRW-WS1", cmd="{python} ws_mut.py", prd_hash_hex=wp))
            wa = self._register_drawing(wb); wf = self._seed_run_debt(wb); wc = self._build_waiver_chain(wb, wa, wf, review_id="RV-T13-WS")
            self.assertTrue(wc["rerun"]["commands"][0]["isolation_violation"]); self.assertFalse(wc["rerun"]["green_gate_ok"])
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(ws_root, wc["payload"], actor=SUPERVISOR, block=wb, at=self._tick())
            self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE"); self._assert_zero_side_effects(before)
            (ws_root / ".waiver-tmp/cfg.json").unlink(); (ws_root / ".waiver-tmp").rmdir()
            (ws_root / ".WAIVER-TMP").mkdir(); (ws_root / ".WAIVER-TMP/cfg.json").write_text("bad", encoding="utf-8")
            if (ws_root / ".waiver-tmp/cfg.json").exists():
                wc_ci = self._build_waiver_chain(wb, wa, wf, review_id="RV-T13-WS-CI")
                self.assertTrue(wc_ci["rerun"]["commands"][0]["isolation_violation"]); self.assertFalse(wc_ci["rerun"]["green_gate_ok"])
            # 无尾斜杠 order、中间点 order/./cfg.json、带尾斜杠指向普通文件 order/cfg.json/ 与 8.3 短名别名均不可单命令暂改恢复
            (ws_root / "order").mkdir(); (ws_root / "order/cfg.json").write_text("bad", encoding="utf-8")
            (ws_root / "ord_mut.py").write_text("import pathlib\np=pathlib.Path('order/cfg.json'); old=p.read_text(); p.write_text('ok'); assert p.read_text()=='ok'; p.write_text(old)\n", encoding="utf-8")
            orig_res = Path.resolve
            with patch.object(Path, "resolve", lambda self_p, strict=False: (ws_root / "order/cfg.json") if self_p.name == "CFG~1.JSO" else orig_res(self_p, strict=strict)):
                rw, rl = closure._resolve_workspace(ws_root, ("order/CFG~1.JSO/",), {"order/cfg.json": "a" * 64})
            self.assertEqual(rw, ()); self.assertEqual(rl, ("order/cfg.json",))
            for idx_w, ws_decl in enumerate((["order"], ["order/cfg.json/"]), 1):
                _, op = self._write_prd(verify={"kind": "cases", "workspace": ws_decl, "cases": [{"id": "c1", "cmd": "{python} ord_mut.py", "expect_exit": 0}]})
                ob = _finalize_block(_sample_drawing_block(drawing_id=f"DRW-ORD{idx_w}", prd_hash_hex=op)); oa = self._register_drawing(ob); of = self._seed_run_debt(ob)
                oc = self._build_waiver_chain(ob, oa, of, review_id=f"RV-T13-ORD{idx_w}")
                self.assertTrue(oc["rerun"]["commands"][1]["isolation_violation"]); self.assertFalse(oc["rerun"]["green_gate_ok"])
                before = self._snapshot_ledger()
                with self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(ws_root, oc["payload"], actor=SUPERVISOR, block=ob, at=self._tick())
                self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE"); self._assert_zero_side_effects(before)
            # #3 非 .py 可执行断言源（~examples.txt 与目录 assets/.lock/examples.txt）：评审后删空示例仍令基线失配
            ex, ldir = ws_root / "~examples.txt", ws_root / "assets/.lock"
            ex.write_text(">>> 1 + 1\n2\n", encoding="utf-8"); ldir.mkdir(parents=True, exist_ok=True); (ldir / "examples.txt").write_text(">>> 2 + 2\n4\n", encoding="utf-8")
            (ws_root / "run_dt.py").write_text("import doctest, pathlib, sys\nres=[doctest.testfile(str(p), module_relative=False).failed for p in sorted(pathlib.Path('.').rglob('*.txt'))]\nsys.exit(1 if any(res) else 0)\n", encoding="utf-8")
            _, dp = self._write_prd(green_cmd="{python} run_dt.py"); db = _finalize_block(_sample_drawing_block(drawing_id="DRW-DT1", cmd="{python} run_dt.py", prd_hash_hex=dp))
            da = self._register_drawing(db); df = self._seed_run_debt(db)
            for idx, target in enumerate((ex, ldir / "examples.txt"), 1):
                orig_txt = target.read_text(encoding="utf-8")
                rg_dt = self._record_stage_grant(da, df, stage="nature_review")
                _, _, rd_dt, _ = self._record_nature_review(da, df, review_id=f"RV-T13-DT{idx}", block=db)
                target.write_text("", encoding="utf-8")
                probe_dt = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": da, "finding_hash": df, "review_id": f"RV-T13-DT{idx}", "review_digest": rd_dt, "review_grant_seq": rg_dt["seq"]}
                dt_rec = drawing.host_rerun_receipt(ws_root, db, self.ledger.verified_events(), probe_dt)
                self.assertTrue(dt_rec["green_gate_ok"]); self.assertFalse(dt_rec["assertions_intact"])
                wg_dt = self._record_stage_grant(da, df, stage="waiver", review_id=f"RV-T13-DT{idx}", review_digest=rd_dt, rerun_digest=content_hash(dt_rec))
                before = self._snapshot_ledger()
                with self.assertRaisesRegex(ledger_core.LedgerError, "断言被跳过或删改"):
                    drawing.record_evidence_waiver(ws_root, probe_dt | {"conclusion": "discipline_only", "decision_by": CAP_WAIVE, "authorization_seq": wg_dt["seq"], "rerun_digest": content_hash(dt_rec)}, actor=SUPERVISOR, block=db, at=self._tick())
                self._assert_zero_side_effects(before); target.write_text(orig_txt, encoding="utf-8")
            # #5 评审债行哈希错绑（同 id/rev 但 hash H1 != H2）→ finding_verified=False 且拒签；同哈希正控通过
            _, rp = self._write_prd(); rb = _finalize_block(_sample_drawing_block(drawing_id="DRW-RDB1", prd_hash_hex=rp)); ra = self._register_drawing(rb)
            wrong_row = {"artifact": ra | {"hash": "1" * 64}, "status": "unreviewed", "owner": "supervisor", "due": "2026-11-29", "target_milestone": "M1", "reason": "错哈希"}
            (ws_root / "reviews").mkdir(exist_ok=True)
            (ws_root / "reviews/REVIEW-DEBT.json").write_text(json.dumps({"schema": "codist/review-debt@1", "items": [wrong_row]}), encoding="utf-8")
            rc_bad = self._build_waiver_chain(rb, ra, sha256_hex(canonical_bytes(wrong_row)), finding_code="E_REVIEW_DEBT_UNCONSUMED", review_id="RV-T13-RDB-BAD")
            self.assertFalse(rc_bad["rerun"]["finding_verified"])
            before = self._snapshot_ledger()
            with self.assertRaises(ledger_core.LedgerError) as caught: drawing.record_evidence_waiver(ws_root, rc_bad["payload"], actor=SUPERVISOR, block=rb, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
            good_row = wrong_row | {"artifact": ra}
            (ws_root / "reviews/REVIEW-DEBT.json").write_text(json.dumps({"schema": "codist/review-debt@1", "items": [good_row]}), encoding="utf-8")
            rc_good = self._build_waiver_chain(rb, ra, sha256_hex(canonical_bytes(good_row)), finding_code="E_REVIEW_DEBT_UNCONSUMED", review_id="RV-T13-RDB-OK")
            self.assertTrue(rc_good["rerun"]["finding_verified"])
            self.assertEqual(drawing.record_evidence_waiver(ws_root, rc_good["payload"], actor=SUPERVISOR, block=rb, at=self._tick())["type"], "evidence.waived")
            # #8 close_drawing 传 11:59:59，授权 12:00:00 到期，锁内核验时钟已过 12:00:01 → 拒且零写；未到期正控通过
            noon = T0.replace(hour=12, minute=0, second=0)
            self.moment = T0.replace(hour=11, minute=50, second=0)
            c8_chain = self._build_waiver_chain(rb, ra, sha256_hex(canonical_bytes(good_row)), finding_code="E_REVIEW_DEBT_UNCONSUMED", review_id="RV-T13-CLOSE", waive_expires_at=noon.isoformat())
            c8_ev = drawing.record_evidence_waiver(ws_root, c8_chain["payload"], actor=SUPERVISOR, block=rb, at=self._tick())
            self.moment = T0.replace(hour=11, minute=59, second=59); real_verify = drawing._verify_drawing_waiver
            def late_verify(*a, **kw): self.moment = T0.replace(hour=12, minute=0, second=1); return real_verify(*a, **kw)
            before = self._snapshot_ledger()
            with patch.object(drawing, "_verify_drawing_waiver", late_verify), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.close_drawing(rb, ws_root, reason="晚于到期", capability_ref=CAP_WAIVE, waiver_seq=c8_ev["seq"], expected_finding_hash=sha256_hex(canonical_bytes(good_row)), at="2026-12-01T11:59:59+08:00")
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
            self.moment = T0.replace(hour=11, minute=59, second=59)
            self.assertEqual(drawing.close_drawing(rb, ws_root, reason="未到期关图", capability_ref=CAP_WAIVE, waiver_seq=c8_ev["seq"], expected_finding_hash=sha256_hex(canonical_bytes(good_row)), at="2026-12-01T11:59:59+08:00")["type"], "drawing.closed")
            # #9 P2 同一瞬间两个时区必须归一为同一结果 + #8 跨 UTC 午夜人工 AC 过期重取证零写拒绝
            (ws_root / "dispatch/M1").mkdir(parents=True, exist_ok=True)
            (ws_root / "dispatch/M1/manual.jsonl").write_text(json.dumps({"ac_id": "AC-01", "owner": "supervisor", "due": "2026-12-01", "status": "verified", "by": "op", "at": "2026-12-01T10:00:00+08:00", "evidence": "docs/ok"}) + "\n", encoding="utf-8")
            self.moment = T0.replace(hour=12, minute=0, second=30)
            _, tzp = self._write_prd(verify={"kind": "manual", "who": "op", "what": "ok", "why": "tz"})
            tzb = _finalize_block(_sample_drawing_block(drawing_id="DRW-TZ1", prd_hash_hex=tzp)); tza = self._register_drawing(tzb); tzf = self._seed_run_debt(tzb)
            tzc = self._build_waiver_chain(tzb, tza, tzf, review_id="RV-T13-TZ"); tzw = drawing.record_evidence_waiver(ws_root, tzc["payload"], actor=SUPERVISOR, block=tzb, at=self._tick())
            tzproof = _write_json(ws_root / "run/proof-tz.json", {"review": tzc["review_doc"], "rerun": tzc["rerun"]}, root=ws_root)
            ev_map = {e["seq"]: e for e in self.ledger.verified_events()}
            for ts in ("2026-12-01T16:01:00Z", "2026-12-02T00:01:00+08:00"):
                closure_debt.waive_decision(ws_root, {"debt_sha256": tzf}, {"artifact": tza, "code": "E_RUN_DEBT_EXPIRED"}, ev_map, tzw["seq"], tzproof, check_at=ts)
            for ts in ("2026-12-02T00:01:00Z", "2026-12-02T08:01:00+08:00"):
                with self.assertRaisesRegex(ValueError, "绿门或 PRD AC"):
                    closure_debt.waive_decision(ws_root, {"debt_sha256": tzf}, {"artifact": tza, "code": "E_RUN_DEBT_EXPIRED"}, ev_map, tzw["seq"], tzproof, check_at=ts)
            # #8b 人工 AC 跨 UTC 午夜（2026-12-01T23:59:59Z 准备 → 2026-12-02T00:00:01Z 锁内核验）：授权仍有效，但人工 AC 已过期须重取证拒关图且零写
            self.moment = datetime.fromisoformat("2026-12-01T23:59:59+00:00"); crossed = {"done": False}
            @contextmanager
            def midnight_lock(inst):
                if not crossed["done"] and inst.dir.parent.resolve() == ws_root:
                    crossed["done"] = True; self.moment = datetime.fromisoformat("2026-12-02T00:00:01+00:00")
                with real_locked(inst): yield
            before = self._snapshot_ledger()
            with patch.object(Ledger, "locked", midnight_lock), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.close_drawing(tzb, ws_root, reason="跨午夜人工AC过期", capability_ref=CAP_WAIVE, waiver_seq=tzw["seq"], expected_finding_hash=tzf, at="2026-12-01T23:59:59+00:00")
            self.assertTrue(crossed["done"]); self.assertEqual(caught.exception.code, "E_FIELD_OUT_OF_RANGE"); self._assert_zero_side_effects(before)
            self.moment = datetime.fromisoformat("2026-12-01T23:59:59+00:00"); original_run = drawing._waiver_run
            def late_day_run(*args, **kwargs):
                result = original_run(*args, **kwargs); self.moment = datetime.fromisoformat("2026-12-02T00:00:01+00:00"); return result
            before = self._snapshot_ledger()
            with patch.object(drawing, "_waiver_run", late_day_run), self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(ws_root, tzc["payload"], actor=SUPERVISOR, block=tzb, at=None)
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA"); self._assert_zero_side_effects(before)
        finally: self.root, self.ledger, self.grants = orig


if __name__ == "__main__":
    unittest.main()
