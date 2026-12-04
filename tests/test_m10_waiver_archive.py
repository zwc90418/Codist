"""DRW-0058/T04 C-09（R2-10/F09）：统一豁免输入清单、归档零读取与 @3/@4 兼容固定样本回归。"""

from __future__ import annotations

import io, json, shutil, tempfile, unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from codist import clock, closure, closure_model, drawing, evidence_waiver, ledger_core, ledger_store, run_debt, waiver_manifest, waiver_receipt_model, waiver_snapshot
from codist.canonical import canonical_bytes, content_hash, prd_digest, prd_hash, sha256_hex
from codist.drawing_schema import drawing_hash
from codist.grant import GrantCli
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append

T0 = datetime.fromisoformat("2026-12-01T10:00:00+08:00")
EXPIRY = (T0 + timedelta(days=7)).isoformat()
SUPERVISOR = {"role": "supervisor", "id": "sup-01"}
VALIDATOR = {"role": "validator", "id": "codist.drawing"}
CAP_REVIEW = "operator@2026-12-01T10:00:00+08:00:authorize-nature-review"
CAP_WAIVE = "operator@2026-12-01T10:05:00+08:00:authorize-waiver"
GOLDEN_V3_DIGEST = "ff0f0615b87c28a0d783f9c6ee40c53dcb4410ab493fba63a3353bdc0d969690"
GOLDEN_V4_DIGEST = "0705ea0466a89ebfa6c185bfe910f137b2140dac59b584d42737a3e68bd4f249"


def _write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _append_raw_waiver(ledger: Ledger, payload: dict, at: str) -> dict:
    prev_ev = ledger.last()
    assert prev_ev is not None
    ev = {
        "v": 1, "seq": prev_ev["seq"] + 1, "event_id": ledger_store.uuid7(), "type": "evidence.waived",
        "at": at, "actor": SUPERVISOR, "object": {"kind": "drawing", "id": "DRW-0091", "rev": 1},
        "cause_seq": None, "payload": payload, "prev_hash": prev_ev["hash"],
    }
    ev["hash"] = ledger_core.envelope_hash(ev)
    with ledger.path.open("ab") as fh:
        fh.write(canonical_bytes(ev) + b"\n")
    ledger._write_head({"schema": ledger_store.HEAD_SCHEMA, "segment": ledger_store.CURRENT_SEGMENT,
                        "first_seq": 1, "last_seq": ev["seq"], "last_hash": ev["hash"]})
    return ev


class WaiverArchive(unittest.TestCase):
    """C-09：含 docs/closure/replay-basis/ 归档的合法豁免走通签发→落账→正式消费→确认。"""

    def _setup_repo(self, *, with_archive: bool = True) -> tuple[Path, Ledger, GrantCli, dict, dict, dict, str]:
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        ledger, moment = Ledger(root), [T0]
        self.enterContext(patch.object(clock, "utc_now", side_effect=lambda: moment[0].astimezone(timezone.utc)))
        grants = GrantCli(root, now=lambda: moment[0])

        def tick(minutes: int = 1) -> str:
            moment[0] = moment[0] + timedelta(minutes=minutes)
            return moment[0].isoformat()

        self._tick = tick
        (root / "tests").mkdir(parents=True)
        (root / "tests" / "__init__.py").write_text("", encoding="utf-8")
        (root / "tests" / "test_gate.py").write_text(
            "import unittest\nclass GateCase(unittest.TestCase):\n    def test_ok(self): self.assertEqual(1 + 1, 2)\n", encoding="utf-8",
        )
        cmd = "{python} -m unittest tests.test_gate.GateCase.test_ok"
        prd_block = {
            "schema": "codist/prd@2", "prd_id": "PRD-0001", "revision": 1, "title": "豁免归档夹具 PRD",
            "requirements": [{"req_id": "REQ-01", "statement": "绿门通过", "acceptance": ["AC-01"]}],
            "acceptance": [{"ac_id": "AC-01", "req_refs": ["REQ-01"], "criterion": "绿门退出 0",
                            "verify": {"kind": "command", "cmd": cmd, "expect_exit": 0}}],
            "out_of_scope": [{"item": "none", "reason": "fixture"}], "open_questions": [],
            "confirmation": {"by": "operator", "at": T0.isoformat(), "digest": ""},
        }
        prd_block["confirmation"]["digest"] = prd_digest(prd_block["requirements"], prd_block["acceptance"])
        phash = prd_hash(prd_block)
        (root / "prd").mkdir(parents=True)
        (root / "prd" / "PRD-0001.md").write_text("# PRD-0001\n\n```codist-prd\n" + json.dumps(prd_block, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
        fixture_append(ledger, "prd.registered", {"role": "validator", "id": "codist.prd"}, {"kind": "prd", "id": "PRD-0001", "rev": 1},
            {"prd_id": "PRD-0001", "revision": 1, "prd_hash": phash, "digest": prd_block["confirmation"]["digest"],
             "title": prd_block["title"], "req_count": 1, "ac_count": 1, "confirmed_by": "operator", "confirmed_at": T0.isoformat()}, at=tick())
        block = {
            "schema": "codist/drawing@7", "drawing_id": "DRW-0091", "revision": 1, "title": "归档豁免夹具图",
            "milestone": "M1", "entry": "T01", "prd": {"id": "PRD-0001", "rev": 1, "hash": phash},
            "scope": {"req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
            "tasks": [{
                "task_id": "T01", "title": "绿门任务", "kind": "fix", "depends_on": [],
                "prerequisite": ["prd_registered(PRD-0001,1)"],
                "steps": [{"n": 1, "intent": "green", "do": "跑绿门", "expect": "绿门退出 0",
                           "run": {"id": "C-01", "cmd": cmd, "expect_exit": 0}}],
                "deliverables": [], "expected": [{"id": "X-01", "kind": "machine", "run": "C-01", "assert": "exit 0"}],
                "done_when": {"evidence": ["C-01"], "fail": ["exit != 0"]}, "must_not": [],
                "traces": {"prd": {"id": "PRD-0001", "rev": 1, "hash": phash}, "req_refs": ["REQ-01"], "ac_refs": ["AC-01"]},
                "touches": [], "declarations": {"writes": [], "created": [], "modified": [], "owners": [], "authority_of": []},
            }],
            "architecture": {
                "arch": {"arch_id": "ARCH-0001", "revision": 1, "hash": "2" * 64},
                "layers": [], "forbidden_edges": [], "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
                "modules": [], "entrypoints": [], "wiring": [],
            },
            "forbidden": [".git/**", "ledger/**", "arch/**", "prd/**", "drawings/**"],
            "confirmation": {"by": "supervisor", "at": T0.isoformat(), "capability_ref": CAP_REVIEW, "drawing_hash": ""},
        }
        block["confirmation"]["drawing_hash"] = drawing_hash(block)
        dhash = drawing_hash(block)
        (root / "drawings").mkdir(parents=True)
        (root / "drawings" / "DRW-0091.md").write_text("# DRW-0091\n\n```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n", encoding="utf-8")
        _write_json(root / "drawings" / "REGISTRY.json", {
            "schema": "codist/drawing-registry@1",
            "entries": [{"drawing_id": "DRW-0091", "revision": 1, "path": "drawings/DRW-0091.md", "drawing_hash": dhash, "prd_hash": phash}],
        })
        _write_json(root / "docs" / "plan.milestones.json", {"schema": "codist/plan-milestones@1", "milestones": [{"id": "M1"}], "requirement_milestone": {"REQ-01": "M1"}})
        _write_json(root / "docs" / "closure" / "M1.json", {"schema": "codist/closure@1", "milestone": "M1", "ac_deferred": [], "deferred": []})
        if with_archive:
            _write_json(root / "docs" / "closure" / "replay-basis" / "M9.json", {"schema": "codist/replay-basis@1", "milestone": "M9", "entries": [{"kind": "red_reverified", "drawing": "DRW-0001"}]})
        fixture_append(ledger, "drawing.validated", VALIDATOR, {"kind": "drawing", "id": "DRW-0091", "rev": 1},
            {"drawing_id": "DRW-0091", "revision": 1, "drawing_hash": dhash, "json_hash": sha256_hex(canonical_bytes(block)),
             "prd": block["prd"], "task_ids": ["T01"], "milestone": "M1"}, at=tick())
        ledger.append("task.accepted", SUPERVISOR, {"kind": "task", "id": "T01", "rev": 1}, {"task_id": "T01", "drawing_id": "DRW-0091"}, at=tick())
        art = {"kind": "drawing", "id": "DRW-0091", "rev": 1, "hash": dhash}
        _write_json(root / "drawings" / "RUN-DEBT.json", {
            "schema": "codist/run-debt@1", "owner": "supervisor", "due": "2026-11-29",
            "items": [{"drawing": "DRW-0091", "rev": 1, "task": "T01", "run": "C-01", "expected": "X-01", "cmd": cmd, "reason": "历史纪律债", "target_milestone": "M1"}],
        })
        debt = run_debt.load(root)
        m = debt.items[0]
        fhash = closure_model.finding_hash({"level": "L0", "code": "E_RUN_DEBT_EXPIRED", "subject": f"{m.drawing}/{m.task}/{m.run}", "detail": run_debt.expired_message(m, debt)})
        return root, ledger, grants, block, prd_block, art, fhash

    def _issue_waiver(
        self, root: Path, ledger: Ledger, grants: GrantCli, block: dict, prd_block: dict, art: dict, fhash: str, *,
        review_id: str = "RV-ARCH-01", assertions_override: str | None = None,
    ) -> tuple[dict, dict, bytes]:
        rg = grants.record(
            actor=SUPERVISOR, capability_ref=CAP_REVIEW, object_kind="drawing", object_id="DRW-0091", revision=1,
            reason="nature_review", expires_at=EXPIRY,
            scope={"kind": "evidence_waiver@1", "stage": "nature_review", "artifact": evidence_waiver.artifact_ref(art), "finding_hash": fhash},
        )
        probe = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash, "review_id": review_id}
        assertions_sha = assertions_override or closure.waiver_assertions_sha256(root, block, prd_block, ledger.verified_events(), probe)
        review_doc = {"review_id": review_id, "artifact": art, "finding_hash": fhash, "finding_code": "E_RUN_DEBT_EXPIRED",
                      "conclusion": "discipline_only", "summary": "归档存在时仅属纪律债", "assertions_sha256": assertions_sha}
        rraw = canonical_bytes(review_doc)
        rdigest = sha256_hex(rraw)
        rel_path = f"reviews/{review_id}/review.json"
        (root / rel_path).parent.mkdir(parents=True, exist_ok=True)
        (root / rel_path).write_bytes(rraw)
        ledger.append("review.received", {"role": "reviewer", "id": "rev-01"}, {"kind": "drawing", "id": "DRW-0091", "rev": 1},
            {"review_id": review_id, "dispatch_id": "D-RV-01", "verdict": "pass", "counts": {"p0": 0, "p1": 0},
             "findings": [], "report": {"path": rel_path, "sha256": rdigest}}, at=self._tick())
        rerun = drawing.host_rerun_receipt(root, block, ledger.verified_events(), probe | {"review_digest": rdigest, "review_grant_seq": rg["seq"]})
        rerun_digest = content_hash(rerun)
        wg = grants.record(
            actor=SUPERVISOR, capability_ref=CAP_WAIVE, object_kind="drawing", object_id="DRW-0091", revision=1,
            reason="waiver", expires_at=EXPIRY,
            scope={"kind": "evidence_waiver@1", "stage": "waiver", "artifact": evidence_waiver.artifact_ref(art),
                   "finding_hash": fhash, "review_id": review_id, "review_digest": rdigest, "rerun_digest": rerun_digest},
        )
        payload = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": art, "finding_hash": fhash, "conclusion": "discipline_only",
                   "review_id": review_id, "decision_by": CAP_WAIVE, "review_grant_seq": rg["seq"], "authorization_seq": wg["seq"],
                   "review_digest": rdigest, "rerun_digest": rerun_digest}
        return payload, rerun, rraw

    def test_archive_manifest_through_closure(self) -> None:
        """C-09：含归档仓走通性质评审→@4签发→真实落账→正式_collect零读归档消费→confirm，锁@3/@4固定样本与篡改拒绝。"""
        # 0) F09 独立固定 @3 / @4 黄金样本摘要（不靠当次替换现算）
        gart = {"kind": "drawing", "id": "DRW-0091", "rev": 1, "hash": "1" * 64}
        gfhash, gsnap, gasha = "2" * 64, "3" * 64, "4" * 64
        grraw = canonical_bytes({"review_id": "RV-GOLDEN", "artifact": gart, "finding_hash": gfhash, "finding_code": "E_RUN_DEBT_EXPIRED", "conclusion": "discipline_only", "assertions_sha256": gasha})
        grdig = sha256_hex(grraw)
        gpay = {"finding_code": "E_RUN_DEBT_EXPIRED", "artifact": gart, "finding_hash": gfhash, "review_id": "RV-GOLDEN", "review_digest": grdig, "review_grant_seq": 1, "authorization_seq": 3}
        gevs = [{"seq": 2, "type": "review.received", "actor": {"role": "reviewer", "id": "rev-01"}, "object": {"kind": "drawing", "id": "DRW-0091", "rev": 1},
                 "payload": {"review_id": "RV-GOLDEN", "verdict": "pass", "counts": {"p0": 0, "p1": 0}, "report": {"path": "reviews/RV-GOLDEN/review.json", "sha256": grdig}}}]
        for sc, exp_dig in ((evidence_waiver.RERUN_SCHEMA_LEGACY, GOLDEN_V3_DIGEST), (evidence_waiver.RERUN_SCHEMA, GOLDEN_V4_DIGEST)):
            grec = waiver_receipt_model.build_rerun_receipt(
                gpay, block=None, events=gevs, commands=[{"id": "AC-01", "cmd": "{python} -c pass", "expect_exit": 0, "expect_code": None, "intent": "green"}],
                cmd_results={"AC-01": {"actual_exit": 0, "actual_code": None}}, before_manifest={"snapshot_digest": gsnap, "source_map": {}, "workspace": [".waiver-tmp/"]},
                after_snapshot_digest=gsnap, assertions_sha256=gasha, finding_verified=True, review_raw=grraw, successors={}, inputs_complete=True, schema=sc,
            )
            self.assertEqual(content_hash(grec), exp_dig, sc)

        root, ledger, grants, block, prd_block, art, fhash = self._setup_repo(with_archive=True)
        archive_file = root / "docs" / "closure" / "replay-basis" / "M9.json"
        archive_sha_before = sha256_hex(archive_file.read_bytes())

        # 1) 签发 → 落账 → 正式 _collect 零读归档消费 → confirm 落 milestone.closed
        payload, rerun, _ = self._issue_waiver(root, ledger, grants, block, prd_block, art, fhash)
        self.assertEqual(rerun["schema"], "codist/waiver-rerun@4")
        self.assertTrue(rerun["green_gate_ok"] and rerun["assertions_intact"] and rerun["finding_verified"])
        waiver_ev = drawing.record_evidence_waiver(root, payload, actor=SUPERVISOR, block=block, at=self._tick())
        orig_open = Path.open
        def _guard_open(p: Path, *args, **kwargs):
            if "replay-basis" in p.as_posix(): raise AssertionError(f"forbidden archive open: {p}")
            return orig_open(p, *args, **kwargs)
        with patch.object(Path, "open", autospec=True, side_effect=_guard_open):
            collected = closure._collect(root, "M1", today=T0.date(), strict=False, check_at=self._tick())
        self.assertEqual(collected["gaps"], [], collected["gaps"])
        self.assertEqual([w["waiver_seq"] for w in collected["columns"]["waived"]], [waiver_ev["seq"]])
        buf = io.StringIO()
        with redirect_stdout(buf): rc = closure.confirm("M1", root, as_json=True, now=self._tick())
        self.assertEqual(rc, 0, buf.getvalue())
        self.assertTrue(json.loads(buf.getvalue())["appended"])
        self.assertEqual(sha256_hex(archive_file.read_bytes()), archive_sha_before)

        # 2) 归档损坏/缺失：快照、assertions_sha256 与正式消费一致；改真实断言仍拒
        snap_post = closure._collect(root, "M1", today=T0.date(), strict=False, check_at=self._tick())["input_snapshot"]
        base_assertions = closure.waiver_assertions_sha256(root, block, prd_block, ledger.verified_events(), payload)
        archive_file.write_bytes(b"\x00corrupt-archive-bytes")
        c_corrupt = closure._collect(root, "M1", today=T0.date(), strict=False, check_at=self._tick())
        self.assertEqual((c_corrupt["input_snapshot"], c_corrupt["gaps"]), (snap_post, []))
        shutil.rmtree(root / "docs" / "closure" / "replay-basis")
        c_missing = closure._collect(root, "M1", today=T0.date(), strict=False, check_at=self._tick())
        self.assertEqual((c_missing["input_snapshot"], c_missing["gaps"]), (snap_post, []))
        self.assertEqual(closure.waiver_assertions_sha256(root, block, prd_block, ledger.verified_events(), payload), base_assertions)

        gate_file = root / "tests" / "test_gate.py"
        orig_gate = gate_file.read_bytes()
        gate_file.write_text("import unittest\nclass GateCase(unittest.TestCase):\n    def test_ok(self): pass\n", encoding="utf-8")
        try:
            self.assertTrue(any(g.get("code") == "E_RUN_DEBT_EXPIRED" for g in closure._collect(root, "M1", today=T0.date(), strict=False, check_at=self._tick())["gaps"]))
            with self.assertRaises(ledger_core.LedgerError) as caught:
                drawing.record_evidence_waiver(root, payload, actor=SUPERVISOR, block=block, at=self._tick())
            self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        finally:
            gate_file.write_bytes(orig_gate)

        # 3) F09 合法历史 @3（无归档仓）：新签发拒 @3；历史 @3 经 decide + 正式 _collect + confirm 全走通
        lroot, lledger, lgrants, lblock, lprd, lart, lfhash = self._setup_repo(with_archive=False)
        p4, r4, lrraw = self._issue_waiver(lroot, lledger, lgrants, lblock, lprd, lart, lfhash, review_id="RV-LEG-V3")
        r3 = {**r4, "schema": evidence_waiver.RERUN_SCHEMA_LEGACY}
        d3 = content_hash(r3)
        wg3 = lgrants.record(actor=SUPERVISOR, capability_ref=CAP_WAIVE, object_kind="drawing", object_id="DRW-0091", revision=1, reason="legacy_v3", expires_at=EXPIRY,
                             scope={"kind": "evidence_waiver@1", "stage": "waiver", "artifact": evidence_waiver.artifact_ref(lart), "finding_hash": lfhash, "review_id": "RV-LEG-V3", "review_digest": p4["review_digest"], "rerun_digest": d3})
        p3 = {**p4, "authorization_seq": wg3["seq"], "rerun_digest": d3}
        with self.assertRaises(ledger_core.LedgerError) as v3_err:
            drawing.record_evidence_waiver(lroot, p3, actor=SUPERVISOR, block=lblock, at=self._tick())
        self.assertEqual(v3_err.exception.code, "E_LEDGER_SCHEMA")
        self.assertIsNone(evidence_waiver.decide(lledger.verified_events(), p3, at=self._tick(), check_at=self._tick(), actor_id="sup-01",
            envelope_object={"kind": "drawing", "id": "DRW-0091", "rev": 1}, review_raw=lrraw, rerun=r3, require_rerun=True, require_registered=True))
        # R4-03：非字符串/不可哈希 schema（如 []）必须返回结构化 E_LEDGER_SCHEMA，不抛 TypeError
        bad_schema = evidence_waiver.decide(lledger.verified_events(), p3, at=self._tick(), check_at=self._tick(), actor_id="sup-01",
            envelope_object={"kind": "drawing", "id": "DRW-0091", "rev": 1}, review_raw=lrraw, rerun={**r3, "schema": []}, require_rerun=True, require_registered=True)
        self.assertIsNotNone(bad_schema)
        self.assertEqual(bad_schema[0], "E_LEDGER_SCHEMA")
        hist_ev = _append_raw_waiver(lledger, p3, self._tick())
        v3_col = closure._collect(lroot, "M1", today=T0.date(), strict=False, check_at=self._tick())
        self.assertEqual((v3_col["gaps"], [w["waiver_seq"] for w in v3_col["columns"]["waived"]]), ([], [hist_ev["seq"]]))
        v3_buf = io.StringIO()
        with redirect_stdout(v3_buf): v3_rc = closure.confirm("M1", lroot, as_json=True, now=self._tick())
        self.assertEqual(v3_rc, 0, v3_buf.getvalue())
        self.assertTrue(json.loads(v3_buf.getvalue())["appended"])

        # 4) F09 含归档旧 @3：配置完全一致的历史评审、授权与事件，经 decide 与正式 _collect 命中目标断言/摘要分支拒绝
        aroot, aledger, agrants, ablock, aprd, aart, afhash = self._setup_repo(with_archive=True)
        arch_tree = {**ledger_store._waiver_tree(aroot, aledger.verified_events(), waiver=True),
                     "docs/closure/replay-basis/M9.json": sha256_hex((aroot / "docs/closure/replay-basis/M9.json").read_bytes())}
        arch_snap = waiver_snapshot.identity_digest(arch_tree)
        aspec = waiver_receipt_model.rerun_spec(ablock, aprd, {})
        arch_asha = waiver_manifest.assertions_digest(arch_snap, aspec["commands"], aspec["file_checks"])
        ap4, ar4, arraw = self._issue_waiver(aroot, aledger, agrants, ablock, aprd, aart, afhash, review_id="RV-OLD-ARCH", assertions_override=arch_asha)
        arch_r3 = {**ar4, "schema": evidence_waiver.RERUN_SCHEMA_LEGACY, "snapshot_digest": arch_snap, "after_snapshot_digest": arch_snap, "assertions_sha256": arch_asha, "assertions_intact": True}
        arch_d3 = content_hash(arch_r3)
        awg3 = agrants.record(actor=SUPERVISOR, capability_ref=CAP_WAIVE, object_kind="drawing", object_id="DRW-0091", revision=1, reason="old_arch_v3", expires_at=EXPIRY,
                              scope={"kind": "evidence_waiver@1", "stage": "waiver", "artifact": evidence_waiver.artifact_ref(aart), "finding_hash": afhash, "review_id": "RV-OLD-ARCH", "review_digest": ap4["review_digest"], "rerun_digest": arch_d3})
        ap3 = {**ap4, "authorization_seq": awg3["seq"], "rerun_digest": arch_d3}
        arch_ev = _append_raw_waiver(aledger, ap3, self._tick())
        issue = evidence_waiver.decide(aledger.verified_events(), ap3, at=arch_ev["at"], check_at=self._tick(), actor_id="sup-01",
            envelope_object=arch_ev["object"], review_raw=arraw, rerun={**ar4, "assertions_intact": True}, waiver_seq=arch_ev["seq"], require_rerun=True, require_registered=True)
        self.assertIsNotNone(issue)
        self.assertIn("断言被跳过或删改", issue[1])
        arch_col = closure._collect(aroot, "M1", today=T0.date(), strict=False, check_at=self._tick())
        self.assertTrue(any(g.get("code") == "E_RUN_DEBT_EXPIRED" for g in arch_col["gaps"]), arch_col["gaps"])


if __name__ == "__main__":
    unittest.main()
