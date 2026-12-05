"""B9 drawing and plan registration at the real CLI, receipt and ledger seams."""

import json
import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codist import arch_snapshot, clock, drawing, gate_adjudication, milestones, review_checks, review_record_gate, supervisor_queue
from codist.grant import GrantCli
from codist.ledger_core import CapabilityError
from codist.ledger_store import Ledger
from tests import change_support as cs, design_chain_support as ds, test_doc_review_run
from tests.test_document_registration_cutover import AFTER, BEFORE, CUTOVER, enable_receipts


STALE = ("E_REVIEW_RECORD_STALE", "/input/doc_receipt")
ACTOR = {"role": "supervisor", "id": "fixture-supervisor"}
EXPIRES = "2026-12-03T00:00:00+00:00"
REVIEWED_BASE_AT = "2026-12-01T14:00:00+00:00"
AUTH = f"operator@{BEFORE}:design confirmation"
REPAIR_AUTH = f"operator@{BEFORE}:repair-fixture"


class RegistrationR4(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.store = Ledger(self.root)

    def at(self, at):
        return patch.object(clock, "utc_now", return_value=datetime.fromisoformat(at))

    def invoke(self, module, command, *args, at=AFTER, **kwargs):
        with self.at(at), redirect_stdout(StringIO()) as out:
            code = module.main([command, *args, "--root", str(self.root), "--now", BEFORE, "--json"], **kwargs)
        return code, json.loads(out.getvalue())

    def assert_block(self, findings, expected=STALE):
        self.assertIn(expected, [(f["code"], f["path"]) for f in findings if f["severity"] == "block"], findings)

    def drawing_draft(self):
        block = cs.base_block(cs.seed_project(self.root))
        arch_block = {**cs.arch_support.TEST_ARCH_BLOCK, "arch_id": "ARCH-9010",
                      "modules": [{**row, "layer": "cli"} if row["id"] == "demo.cli" else row
                                  for row in cs.arch_support.TEST_ARCH_BLOCK["modules"]]}
        digest = cs.arch_support.install(self.root, arch_block)
        cs.arch_support.pin(block, arch_id="ARCH-9010", digest=digest)
        block = cs.resign(block)
        arch = self.root / "arch/ARCH-9010.md"
        arch.with_suffix(".rev1.md").write_bytes(arch.read_bytes())
        result = arch_snapshot.rebuild(self.root, self.store.verified_events())
        self.assertTrue(result["ok"], result)
        return block, cs.write_candidate(self.root, block)

    def registration_state(self):
        return {
            p.relative_to(self.root): p.read_bytes()
            for pattern in ("drawings/*.json", "drawings/archive/*.md", "docs/plan.milestones.json",
                            "ledger/HEAD.json", "OWNERS.json")
            for p in self.root.glob(pattern)
        }, self.store.verified_events()

    def test_g1_default_full_and_register_reject_missing_receipt(self):
        _, path = self.drawing_draft()
        enable_receipts(self.root)
        original = self.registration_state()
        with self.at(AFTER):
            self.assert_block(drawing.check_file(path, root=self.root))
        status, findings = self.invoke(drawing, "register", str(path))
        self.assertEqual(status, 2, findings)
        self.assert_block(findings)
        self.assertEqual(self.registration_state(), original)

    def test_g2_legacy_registration_and_replay_keep_original_time(self):
        block, path = self.drawing_draft()
        enable_receipts(self.root)
        self.assertEqual(self.invoke(drawing, "register", str(path), at=BEFORE), (0, []))
        event = self.store.find_event("drawing.validated", drawing_id=block["drawing_id"], revision=1)
        self.assertEqual(event["at"], BEFORE)
        self.assertEqual(event["actor"]["document_review_policy"], "pre-effective")
        original = self.registration_state()
        self.assertEqual(self.invoke(drawing, "register", str(path)), (0, []))
        self.assertEqual(self.registration_state(), original)

    def amendment(self, reason, *, review_base=False, delegated=False):
        base, path = self.drawing_draft()
        enable_receipts(self.root)
        if delegated:
            draft = {key: value for key, value in base.items() if key != "confirmation"}
            cs.write_block(self.root, draft)
        if review_base:
            self.receipt(path, "drawing", at="2026-12-01T13:00:00+00:00")
        with self.at(REVIEWED_BASE_AT if review_base else BEFORE):
            if delegated:
                grant = self.grant("drawing", path.stem, 1)
                self.assertEqual(supervisor_queue.register_drawing_candidate(
                    self.root, grant["payload"]["object"], grant, datetime.fromisoformat(BEFORE), drawing.check_file,
                ), [])
                event = self.store.find_event("drawing.validated", drawing_id=path.stem, revision=1)
                self.assertEqual(event["cause_seq"], grant["seq"])
                archive = path.parent / "archive" / f"{path.stem}.rev1.md"
                signed, findings = drawing.parse_document_bytes(archive.read_bytes())
                self.assertEqual(findings, [])
                self.assertEqual(signed["confirmation"]["at"], event["at"])
                self.assertEqual(signed["confirmation"]["capability_ref"], AUTH)
            else:
                self.assertEqual(drawing.check_file(path, root=self.root), [])
        block = cs.scope_candidate(base) if reason == "scope" else cs.repair_candidate(base)
        cs.write_dry_run(self.root, block)
        candidate = cs.write_block(self.root, block, f"{path.stem}.rev2.md")
        return path, candidate, block

    def assert_amend_cutover(self, reason):
        _, path, _ = self.amendment(reason)
        original = self.registration_state()
        args = (str(path), "--of", "1", "--reason", reason)
        status, findings = self.invoke(drawing, "amend", *args)
        self.assertEqual(status, 2, findings)
        self.assert_block(findings)
        self.assertEqual(self.registration_state(), original)
        self.assertEqual(self.invoke(drawing, "amend", *args, at=BEFORE), (0, []))

    def test_g3_repair_crosses_cutover(self):
        self.assert_amend_cutover("repair")

    def test_g4_scope_crosses_cutover(self):
        self.assert_amend_cutover("scope")

    def test_g4_align_crosses_cutover(self):
        self.assert_amend_cutover("align")

    def grant(self, kind, identifier, revision, *, authorization=AUTH, reason="offline confirmation",
              expires=EXPIRES):
        target = {"kind": kind, "id": identifier, "revision": revision}
        event, _ = self.store.record_grant(
            {"object": target, "reason": reason, "authorization": authorization, "expires_at": expires},
            actor=ACTOR, at=BEFORE,
        )
        return event

    def prepare_apply(self, *, review_base=False, delegated=False):
        canonical, candidate, block = self.amendment("repair", review_base=review_base, delegated=delegated)
        owner = canonical.stem
        activated_at = REVIEWED_BASE_AT if review_base else BEFORE
        self.store.append("drawing.activated", ACTOR, {"kind": "drawing", "id": owner},
                          {"drawing": {"id": owner, "rev": 1}}, at=activated_at)
        self.store.append("task.activated", ACTOR, {"kind": "task", "id": f"{owner}/T01", "rev": 1},
                          {"drawing_id": owner, "task_id": "T01"}, at=activated_at)
        self.grant("drawing", owner, 2, authorization=REPAIR_AUTH, reason="repair_amend: fixture")
        candidate.write_bytes(candidate.read_bytes().replace(b"\n", b"\r\n") + "正文末行".encode())
        return canonical, candidate, block

    def apply(self, path, *, at=AFTER):
        return self.invoke(drawing, "amend", str(path), "--of", "1", "--reason", "repair",
                           "--apply", "--task-id", "T01", "--capability-ref", REPAIR_AUTH, at=at)

    def receipt(self, path, kind, *, at="2026-12-01T15:00:00+00:00"):
        fixture = test_doc_review_run.DocReviewRun()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        fixture._REVIEW_AT = at
        name = path.relative_to(self.root).as_posix()
        raw = path.read_bytes()
        inputs = review_checks.document_receipt_inputs(self.root, kind, name, raw)
        self.assertTrue(inputs["ok"], inputs["findings"])
        artifact = inputs["artifact"]
        fixture._bind_doc(self.root, artifact)
        if kind == "drawing":
            scope = inputs["scope"]
            rubric = fixture._drawing_rubric_payload(scope["ac_refs"], scope["tasks"], f"{artifact['id']}/T01")
        else:
            rubric = fixture._milestones_baseline_rubric()
        code, out, err, formal, _, _ = fixture._cli_candidate(
            self.root, name, inputs, fixture._clear_items_ans(rubric),
        )
        self.assertEqual(code, 0, (out, err))
        _, ref, _ = fixture._cli_receipts(self.root, formal)
        fixture._bind_doc(self.root, artifact, digest=ref["exec_sha256"])

    def test_g5_apply_with_real_bound_receipt_and_exact_replay(self):
        canonical, candidate, block = self.prepare_apply(review_base=True)
        self.receipt(candidate, "drawing")
        candidate_bytes = candidate.read_bytes()
        self.assertEqual(self.apply(candidate), (0, []))
        event = self.store.find_event("drawing.validated", drawing_id=canonical.stem, revision=2)
        self.assertEqual((event["at"], event["payload"]["reason"]), (AFTER, "repair"))
        self.assertEqual(canonical.read_bytes(), candidate_bytes)
        archive = canonical.parent / "archive" / f"{canonical.stem}.rev2.md"
        self.assertEqual(archive.read_bytes(), candidate_bytes)
        self.assertNotIn(b"\r\r\n", archive.read_bytes())
        self.assertEqual(self.store.verified_events()[-1]["payload"]["drawing"], {"id": block["drawing_id"], "rev": 2})
        original = self.registration_state()
        self.assertEqual(self.apply(candidate), (0, []))
        self.assertEqual(self.registration_state(), original)

    def test_g5_complete_apply_replays_after_grant_expiry(self):
        _, candidate, _ = self.prepare_apply(review_base=True)
        self.receipt(candidate, "drawing")
        self.assertEqual(self.apply(candidate), (0, []))
        original = self.registration_state()
        seq = self.store.last()["seq"]
        self.assertEqual(self.apply(candidate, at=EXPIRES), (0, []))
        self.assertEqual(self.store.last()["seq"], seq)
        self.assertEqual(self.registration_state(), original)

    def test_g5_apply_without_receipt_stays_on_base(self):
        canonical, candidate, _ = self.prepare_apply()
        original, raw = self.registration_state(), canonical.read_bytes()
        status, findings = self.apply(candidate)
        self.assertEqual(status, 2, findings)
        self.assert_block(findings)
        self.assertEqual(self.registration_state(), original)
        self.assertEqual(canonical.read_bytes(), raw)

    def test_apply_replays_formal_receipt_of_supervisor_signed_base(self):
        canonical, candidate, _ = self.prepare_apply(review_base=True, delegated=True)
        self.receipt(candidate, "drawing")
        self.assertEqual(self.apply(candidate), (0, []))
        self.assertEqual(canonical.read_bytes(), candidate.read_bytes())

    def test_g6_apply_rejects_unreviewed_path_and_prose(self):
        canonical, reviewed, block = self.prepare_apply(review_base=True)
        self.receipt(reviewed, "drawing")
        other = self.root / "docs" / reviewed.name
        other.write_bytes(reviewed.read_bytes() + b"\r\nDifferent prose")
        self.assertEqual(drawing.parse_document_bytes(other.read_bytes()), (block, []))
        original, raw = self.registration_state(), canonical.read_bytes()
        status, findings = self.apply(other)
        self.assertEqual(status, 2, findings)
        self.assert_block(findings, ("E_REVIEW_RECORD_STALE", "/input/artifact/path"))
        self.assert_block(findings, ("E_REVIEW_RECORD_STALE", "/input/artifact/sha256"))
        self.assertEqual(self.registration_state(), original)
        self.assertEqual(canonical.read_bytes(), raw)

    def plan_fixture(self):
        fixture = ds.milestones_confirm_root(self.root)
        ds.write_plan_placeholder(self.root, fixture["plan"])
        enable_receipts(self.root)
        return self.root / "docs/MILESTONES.draft.md"

    def test_g7_plan_uses_locked_clock_for_gate_and_append(self):
        self.plan_fixture()
        target = self.root / milestones.PLAN_PATH
        target.write_bytes(b"existing plan")
        original = self.registration_state()
        status, findings = self.invoke(milestones, "confirm")
        self.assertEqual(status, 2, findings)
        self.assert_block(findings)
        self.assertEqual(self.registration_state(), original)
        with (
            patch.object(clock, "utc_now", side_effect=[datetime.fromisoformat(BEFORE), datetime.fromisoformat(CUTOVER)]) as ticking,
            patch.object(review_record_gate, "gate", wraps=review_record_gate.gate) as gate,
            redirect_stdout(StringIO()) as out,
        ):
            status = milestones.main(["confirm", "--root", str(self.root), "--json"])
        report = json.loads(out.getvalue())
        self.assertEqual(status, 0, report)
        self.assertEqual(ticking.call_count, 1)
        self.assertEqual(report["event"]["at"], BEFORE)
        self.assertEqual(gate.call_args.kwargs["now"], report["event"]["at"])

    def test_g8_plan_delegation_needs_expected_revision_and_original_grant(self):
        self.plan_fixture()
        grant = self.grant("milestone", "PLAN", 1)
        original = self.registration_state()
        for delegation in ((None, None), (1, None), (None, grant)):
            with self.subTest(delegation=delegation):
                status, findings = self.invoke(milestones, "confirm", at=BEFORE, delegation=delegation)
                self.assertEqual(status, 2, findings)
                self.assert_block(findings, ("E_CAPABILITY", "/confirmation/capability_ref"))
                self.assertEqual(self.registration_state(), original)
        status, result = self.invoke(milestones, "confirm", at=BEFORE, delegation=(1, grant))
        self.assertEqual(status, 0, result)
        original = self.registration_state()
        status, findings = self.invoke(milestones, "confirm", at=BEFORE, delegation=(1, grant))
        self.assertEqual(status, 2, findings)
        self.assert_block(findings, ("E_HEAD_MISMATCH", "/revision"))
        self.assertEqual(self.registration_state(), original)

    def test_plan_grant_expires_under_lock(self):
        self.plan_fixture()
        grant = self.grant("milestone", "PLAN", 1, expires=AFTER)
        original = self.registration_state()
        status, findings = self.invoke(milestones, "confirm", delegation=(1, grant))
        self.assertEqual(status, 2, findings)
        self.assert_block(findings, ("E_CAPABILITY", "/confirmation/capability_ref"))
        self.assertEqual(self.registration_state(), original)

    def test_plan_grant_revoked_after_tick_is_rejected(self):
        self.plan_fixture()
        grant = self.grant("milestone", "PLAN", 1)
        GrantCli(self.root, now=lambda: datetime.fromisoformat(CUTOVER)).revoke(
            actor=ACTOR, capability_ref=f"operator@{CUTOVER}:cancel",
            grant_id=str(grant["seq"]), reason="offline revocation",
        )
        self.assertEqual(supervisor_queue.stage_grant(
            "milestones", grant["payload"]["object"], self.store.verified_events(), datetime.fromisoformat(BEFORE),
        ), grant)
        original = self.registration_state()
        status, findings = self.invoke(milestones, "confirm", delegation=(1, grant))
        self.assertEqual(status, 2, findings)
        self.assert_block(findings, ("E_CAPABILITY", "/confirmation/capability_ref"))
        self.assertEqual(self.registration_state(), original)

    def test_plan_delegation_accepts_bound_receipt(self):
        path = self.plan_fixture()
        prd, _ = milestones.parse_prd((self.root / "prd/PRD-0001.md").read_text(encoding="utf-8"))
        pin = milestones.parse_document(path.read_bytes().decode())[0]["prd"]
        cs.write_json(self.root / "prd/REGISTRY.json", {
            "schema": "codist/prd-registry@1",
            "entries": [{"prd_id": pin["id"], "revision": pin["rev"], "prd_hash": pin["hash"]}],
        })
        cs.write_json(self.root / f"prd/{pin['id']}.rev{pin['rev']}.json", {
            "schema": "codist/prd-snapshot@1", "prd_id": pin["id"], "revision": pin["rev"],
            "prd_hash": pin["hash"], "machine": prd,
        })
        result = arch_snapshot.rebuild(self.root, self.store.verified_events())
        self.assertTrue(result["ok"], result)
        self.receipt(path, "milestones")
        grant = self.grant("milestone", "PLAN", 1)
        status, result = self.invoke(milestones, "confirm", delegation=(1, grant))
        self.assertEqual(status, 0, result)
        self.assertEqual(result["event"]["cause_seq"], grant["seq"])
        self.assertEqual(result["event"]["at"], AFTER)

    def test_g9_valid_gate_wrong_cannot_substitute_for_receipt(self):
        block, path = self.drawing_draft()
        enable_receipts(self.root)
        art = {"kind": "drawing", "id": block["drawing_id"], "rev": 1, "hash": drawing.drawing_hash(block)}
        code = STALE[0]
        GrantCli(self.root, now=lambda: datetime.fromisoformat(CUTOVER)).record(
            actor=ACTOR, capability_ref=AUTH, object_kind="drawing", object_id=art["id"], revision=1,
            reason="offline adjudication", expires_at=EXPIRES,
            scope={"kind": "gate_adjudication@1", "artifact": gate_adjudication.artifact_ref(art), "code": code},
        )
        adjudication = self.store.append(
            "finding.adjudicated", {"role": "reviewer", "id": "fixture-reviewer"},
            {"kind": "drawing", "id": art["id"], "rev": 1},
            {"schema": "finding.adjudicated@2", "source": "gate", "code": code,
             "ruling": "gate_wrong", "reason": "offline adjudication", "artifact": art}, at=CUTOVER,
        )
        original = self.registration_state()
        status, findings = self.invoke(drawing, "register", str(path))
        self.assertEqual(status, 2, findings)
        self.assert_block(findings)
        self.assertTrue(any(f.get("adjudication_seq") == adjudication["seq"] for f in findings), findings)
        self.assertEqual(self.registration_state(), original)

    def test_g10_ledger_refuses_bare_production_appends(self):
        block, _ = self.drawing_draft()
        digest = drawing.drawing_hash(block)
        cases = (
            ("drawing.validated", {"kind": "drawing", "id": block["drawing_id"], "rev": 1},
             drawing._validated_payload(block, digest)),
            ("milestones.confirmed", {"kind": "milestone", "id": "PLAN", "rev": 1},
             {"prd_id": block["prd"]["id"], "prd_rev": 1, "milestone_count": 1,
              "requirement_count": 1, "plan_digest": digest}),
        )
        original, events = self.registration_state()
        for event, obj, payload in cases:
            for locked in (False, True):
                with self.subTest(event=event, locked=locked), self.store.locked() if locked else nullcontext():
                    with self.assertRaises(CapabilityError) as error:
                        self.store.append(event, {"role": "validator", "id": "fixture"}, obj, payload, locked=locked)
                    self.assertEqual((error.exception.code, error.exception.path), ("E_CAPABILITY", "/registration"))
        after, saved = self.registration_state()
        self.assertEqual(saved[:len(events)], events)
        denials = saved[len(events):]
        self.assertTrue(all(row["type"] == "capability.denied" for row in denials))
        self.assertEqual({row["payload"]["attempted_type"] for row in denials}, {event for event, _, _ in cases})
        self.assertEqual({p: v for p, v in after.items() if p.parent != Path("ledger")},
                         {p: v for p, v in original.items() if p.parent != Path("ledger")})

    def test_g11_registration_preserves_crlf_and_final_line_without_newline(self):
        block, path = self.drawing_draft()
        raw = path.read_bytes().replace(b"\n", b"\r\n") + "正文末行".encode()
        path.write_bytes(raw)
        self.assertEqual(self.invoke(drawing, "register", str(path), at=BEFORE), (0, []))
        archive = path.parent / "archive" / f"{block['drawing_id']}.rev1.md"
        self.assertEqual(archive.read_bytes(), raw)
        self.assertEqual(path.read_bytes(), raw)
        self.assertNotIn(b"\r\r\n", archive.read_bytes())
