"""Exercise the registration cutover on disposable roots and verified ledgers."""

import json
import shutil
import subprocess
import tempfile
import unittest
from contextlib import contextmanager, redirect_stdout
from datetime import date, datetime
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codist import arch_register, arch_schema, review_checks, review_placeholder, supervisor, supervisor_queue
from codist import arch, clock, doctor, drawing, prd, review_inputs, review_record_gate
from codist.ledger_store import Ledger
from tests import change_support, test_doc_review_run
from tests.test_arch_register import PRD_BLOCK, SAMPLE, arch_events, write_arch, write_prd_registry
from tests.test_drawing_arch_pin import drawing_markdown, pin_block
from tests.test_prd_register_review_gate import ReviewGateRoot
from tests.support import signed_sample
from tests.registration_support import fixture_append

BEFORE = "2026-11-30T12:00:00+00:00"
CUTOVER = "2026-12-01T12:00:00+00:00"
AFTER = "2026-12-02T12:00:00+00:00"


def enable_receipts(root, *, scope=None):
    Ledger(root).append(
        "operator.override", {"role": "supervisor", "id": "fixture-supervisor"},
        {"kind": "review", "id": "document-review"},
        {"scope": {"kind": review_inputs.DOC_POLICY_SCOPE} if scope is None else scope,
         "reason": "offline registration fixture", "capability_ref": "PRD-0001#REQ-187"},
        at=CUTOVER,
    )


class RegistrationCutoverTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        enable_receipts(self.root)

    def register_arch(self, at, *, bypass):
        write_prd_registry(self.root)
        path = write_arch(self.root, SAMPLE)
        argv = ["register", str(path), "--root", str(self.root), "--json"]
        if bypass:
            argv.append("--no-placeholder")
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(at)), redirect_stdout(StringIO()) as out:
            status = arch.main(argv)
        return status, json.loads(out.getvalue())

    def test_arch_rejects_bypass_at_cutover(self):
        status, result = self.register_arch(CUTOVER, bypass=True)
        self.assertEqual(status, 2, result)
        self.assertIn("E_REVIEW_RECORD_MISSING", [item["code"] for item in result["findings"]])
        self.assertEqual(arch_events(self.root), [])

    def test_arch_audits_fixture_bypass_before_cutover(self):
        with tempfile.TemporaryDirectory() as clean_tmp:
            clean_root = Path(clean_tmp)
            write_prd_registry(clean_root)
            path = write_arch(clean_root, SAMPLE)
            argv = ["register", str(path), "--root", str(clean_root), "--json", "--no-placeholder"]
            with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)), redirect_stdout(StringIO()) as out:
                status = arch.main(argv)
            result = json.loads(out.getvalue())
            self.assertEqual(status, 0, result)
            self.assertIn("生效前夹具通道", str(result["warnings"]))
            self.assertEqual(datetime.fromisoformat(arch_events(clean_root)[0]["at"]), datetime.fromisoformat(BEFORE))
        # Behind an already-committed future CUTOVER override, registering at BEFORE fails closed with exit 4.
        write_prd_registry(self.root)
        path = write_arch(self.root, SAMPLE)
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)), redirect_stdout(StringIO()):
            self.assertEqual(arch.main(["register", str(path), "--root", str(self.root), "--json", "--no-placeholder"]), 4)

    def test_arch_default_still_requires_receipt_after_cutover(self):
        status, result = self.register_arch(AFTER, bypass=False)
        self.assertEqual(status, 2, result)
        self.assertIn("E_REVIEW_RECORD_STALE", [item["code"] for item in result["findings"]])
        self.assertEqual(arch_events(self.root), [])

    def test_prd_requires_receipt_without_arch3(self):
        repo = ReviewGateRoot(self.root)
        path = repo.write_prd(signed_sample())
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)):
            result = prd.register_file(path, root=self.root, today=date(2026, 12, 2))
        self.assertFalse(result["ok"], result)
        self.assertIn("E_REVIEW_RECORD_STALE", [item["code"] for item in result["findings"]])
        self.assertEqual(repo.registered_events(), [])

    def test_drawing_requires_receipt_without_arch3(self):
        block = pin_block()
        path = self.root / "drawings" / f"{block['drawing_id']}.md"
        path.parent.mkdir()
        path.write_text(drawing_markdown(block), encoding="utf-8")
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)):
            findings = drawing.check_file(path, root=self.root, now=AFTER, register=True)
        self.assertIn("E_REVIEW_RECORD_STALE", [item["code"] for item in findings], findings)
        self.assertFalse(any(event["type"] == "drawing.validated" for event in Ledger(self.root).verified_events()))

    def test_prd_cli_ignores_historical_now_after_cutover(self):
        repo = ReviewGateRoot(self.root)
        repo.adopt()
        block = signed_sample()
        path = repo.write_prd(block)
        repo.write_placeholder(block)
        argv = ["register", str(path), "--root", str(self.root), "--now", BEFORE]
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)), redirect_stdout(StringIO()) as out:
            status = prd.main(argv)
        self.assertEqual(status, 2, out.getvalue())
        self.assertIn("E_REVIEW_RECORD_STALE", out.getvalue())
        self.assertEqual(repo.registered_events(), [])

    def test_prd_checks_and_commits_at_one_instant_before_cutover(self):
        with tempfile.TemporaryDirectory() as clean_tmp:
            clean_root = Path(clean_tmp)
            repo = ReviewGateRoot(clean_root)
            with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)):
                repo.adopt()
            block = signed_sample()
            path = repo.write_prd(block)
            repo.write_placeholder(block)
            with (
                patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)),
                patch.object(review_record_gate, "gate", wraps=review_record_gate.gate) as gate,
            ):
                result = prd.register_file(path, root=clean_root)
            self.assertTrue(result["ok"], result)
            self.assertEqual(gate.call_args.kwargs["now"], repo.registered_events()[0]["at"])

    def test_doctor_warns_for_commands_only_when_policy_is_effective(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True, capture_output=True)
        script = self.root / "register.ps1"
        script.write_text("py -m codist.arch register arch/ARCH-0001.md --no-placeholder\n", encoding="utf-8")
        docs = self.root / "reference.md"
        docs.write_text("py -m codist.arch register ARCH.md [--no-placeholder]\n", encoding="utf-8")
        example = self.root / "commands.md"
        example.write_text("\narch register ARCH.md --no-placeholder\n", encoding="utf-8")
        runner = self.root / "register.py"
        runner.write_text('argv = ["-m", "codist.arch", "register",\n        "ARCH.md", "--no-placeholder"]\n', encoding="utf-8")
        for instant in (BEFORE, CUTOVER):
            with self.subTest(instant=instant):
                result = doctor.preflight(self.root, "supervisor", now=datetime.fromisoformat(instant))
                row = next(check for check in result["checks"] if check["id"] == "arch-fixture-option")
                self.assertTrue(row["ok"], row)
                self.assertEqual("register.ps1:1" in row["detail"], instant == CUTOVER, row)
                self.assertEqual("register.py:1" in row["detail"], instant == CUTOVER, row)
                self.assertEqual("commands.md:2" in row["detail"], instant == CUTOVER, row)
                self.assertEqual("生效后不支持关闭收据门" in row["detail"], instant == CUTOVER, row)
                self.assertNotIn("reference.md", row["detail"])

    def drawing_cutover_candidate(self, reason, *, target_root=None):
        root = self.root if target_root is None else target_root
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)):
            if reason is None:
                return change_support.write_candidate(
                    root, change_support.base_block(change_support.seed_project(root)))
            base = change_support.base_block(change_support.seed_project(root))
            path = change_support.write_candidate(root, base)
            self.assertEqual(drawing.check_file(path, root=root, now=BEFORE), [])
        candidate = (change_support.repair_candidate(base) if reason == "repair"
                     else change_support.scope_candidate(base))
        return change_support.write_candidate(root, candidate)

    def assert_drawing_cutover_rejects(self, reason):
        with tempfile.TemporaryDirectory() as base_tmp:
            base_root = Path(base_tmp)
            path = self.drawing_cutover_candidate(reason, target_root=base_root)
            argv = ["register", str(path)] if reason is None else [
                "amend", str(path), "--of", "1", "--reason", reason,
            ]
            argv += ["--now", BEFORE, "--root", str(base_root), "--json"]
            revision = 1 if reason is None else 2
            # A pre-cutover run on an independent root accepts the same candidate.
            with tempfile.TemporaryDirectory() as control:
                shutil.copytree(base_root, control, dirs_exist_ok=True)
                control_argv = [*argv]
                control_argv[1] = str(Path(control) / path.relative_to(base_root))
                control_argv[-2] = control
                with (patch.object(clock, "utc_now", return_value=datetime.fromisoformat(BEFORE)),
                      redirect_stdout(StringIO()) as out):
                    self.assertEqual(drawing.main(control_argv), 0, out.getvalue())
                event = Ledger(control).find_event("drawing.validated", drawing_id=path.stem, revision=revision)
                self.assertEqual(datetime.fromisoformat(event["at"]), datetime.fromisoformat(BEFORE))
                projected = drawing.load_registry(control)
                with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)), redirect_stdout(StringIO()) as out:
                    self.assertEqual(drawing.main(control_argv), 0, out.getvalue())
                self.assertEqual(Ledger(control).verified_events()[-1], event)
                self.assertEqual(drawing.load_registry(control), projected)

            enable_receipts(base_root)
            ledger = Ledger(base_root)
            original = ledger.verified_events()
            with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)), redirect_stdout(StringIO()) as out:
                status = drawing.main(argv)
            self.assertEqual(status, 2, out.getvalue())
            self.assertIn("E_REVIEW_RECORD_STALE", out.getvalue())
            self.assertEqual(ledger.verified_events(), original)
            self.assertFalse((path.parent / f"{path.stem}.rev{revision}.json").exists())

    def test_drawing_register_cannot_backdate_gate(self):
        self.assert_drawing_cutover_rejects(None)

    def test_drawing_repair_cannot_backdate_gate(self):
        self.assert_drawing_cutover_rejects("repair")

    def test_drawing_scope_cannot_backdate_gate(self):
        self.assert_drawing_cutover_rejects("scope")

    def test_locked_arch_cannot_bypass_receipt(self):
        write_prd_registry(self.root)
        path = write_arch(self.root, SAMPLE)
        ledger = Ledger(self.root)
        with (patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)),
              arch_register.registration_transaction.begin(self.root, ledger) as tx):
            with self.assertRaisesRegex(TypeError, "unexpected keyword argument 'at'"):
                arch_register._commit_registration(self.root, path, tx, at=AFTER)
            result = arch_register._commit_registration(self.root, path, tx, require_review_record=False)
        self.assertFalse(result["ok"], result)
        self.assertIn("E_REVIEW_RECORD_MISSING", [row["code"] for row in result["findings"]])
        self.assertEqual(arch_events(self.root), [])
        self.assertFalse((self.root / "arch/ARCH-0001.rev1.md").exists())

    def test_drawing_apply_rechecks_cutover_after_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.drawing_cutover_candidate("repair", target_root=root)
            owner = path.stem
            candidate = path.rename(path.parent / "candidate.md")
            path.write_bytes((path.parent / "archive" / f"{owner}.rev1.md").read_bytes())
            ledger = Ledger(root)
            actor = {"role": "supervisor", "id": "fixture-supervisor"}
            ledger.append("drawing.activated", actor, {"kind": "drawing", "id": owner},
                          {"drawing": {"id": owner, "rev": 1}}, at=BEFORE)
            ledger.append("task.activated", actor, {"kind": "task", "id": f"{owner}/T01", "rev": 1},
                          {"task_id": "T01", "drawing_id": owner}, at=BEFORE)
            auth = f"operator@{BEFORE}:repair-fixture"
            ledger.record_grant({"object": {"kind": "drawing", "id": owner, "revision": 1},
                                 "reason": "repair_amend: fixture", "authorization": auth,
                                 "expires_at": "2026-12-03T00:00:00+00:00"}, actor=actor, at=BEFORE)
            enable_receipts(root)
            original = ledger.verified_events()
            argv = ["amend", str(candidate), "--root", str(root), "--reason", "repair", "--of", "1",
                    "--now", BEFORE, "--apply", "--task-id", "T01", "--capability-ref", auth, "--json"]
            real_lock = Ledger.locked
            locked = False

            @contextmanager
            def track_lock(store):
                nonlocal locked
                with real_lock(store):
                    locked = True
                    try:
                        yield
                    finally:
                        locked = False

            with (
                patch.object(Ledger, "locked", track_lock),
                patch.object(clock, "utc_now", side_effect=lambda: datetime.fromisoformat(AFTER if locked else BEFORE)),
                redirect_stdout(StringIO()) as out,
            ):
                status = drawing.main(argv)
            self.assertEqual(status, 2, out.getvalue())
            self.assertIn("E_REVIEW_RECORD_STALE", out.getvalue())
            self.assertEqual(ledger.verified_events(), original)
            self.assertFalse((path.parent / f"{owner}.rev2.json").exists())

    def test_drawing_delegation_checks_receipts_once_at_registration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = self.drawing_cutover_candidate(None, target_root=root)
            block, findings = drawing.parse_document(path.read_text(encoding="utf-8"))
            self.assertFalse(findings)
            block.pop("confirmation")
            change_support.write_candidate(root, block)
            identity = {"kind": "drawing", "id": path.stem, "revision": 1}
            review_placeholder.write_placeholder(root, review_placeholder.make_placeholder(
                "drawing", path.stem, 1, drawing.drawing_hash(block),
                reason="offline fixture", target_milestone=block["milestone"], created_by="supervisor", at=BEFORE,
            ))
            runtime = supervisor._QueueRuntime(root)
            runtime.queue.path.parent.mkdir(parents=True)
            grant, _ = runtime.store.record_grant(
                {"object": identity, "authorization": f"operator@{BEFORE}:design confirmation",
                 "reason": "offline confirmation", "expires_at": "2026-12-03T00:00:00+00:00"},
                actor={"role": "supervisor", "id": "fixture-supervisor"}, at=BEFORE,
            )
            enable_receipts(root)
            with (
                patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)),
                patch.object(review_record_gate, "gate", wraps=review_record_gate.gate) as gate,
            ):
                findings = supervisor_queue.register_drawing_candidate(
                    root, identity, grant, datetime.fromisoformat(BEFORE), drawing.check_file)
            self.assertEqual(gate.call_count, 1, findings)
            self.assertEqual(datetime.fromisoformat(gate.call_args.kwargs["now"]), datetime.fromisoformat(AFTER))
            self.assertIn("E_REVIEW_RECORD_STALE", [row["code"] for row in findings])
            self.assertIsNone(runtime.store.find_event("drawing.validated", drawing_id=path.stem))

    def supervisor_arch(self, *, with_receipt):
        fixture = test_doc_review_run.DocReviewRun()
        self.addCleanup(fixture.doCleanups)
        fixture.setUp()
        write_prd_registry(self.root)
        store = Ledger(self.root)
        pin = SAMPLE["prd"]
        change_support.write_json(self.root / f"prd/{pin['id']}.rev{pin['rev']}.json", {
            "schema": "codist/prd-snapshot@1", "prd_id": pin["id"], "revision": pin["rev"],
            "prd_hash": pin["hash"], "machine": PRD_BLOCK,
        })
        fixture_append(store, "prd.registered", {"role": "validator", "id": "codist.prd"},
                     {"kind": "prd", "id": pin["id"], "rev": pin["rev"]},
                     {"prd_id": pin["id"], "revision": pin["rev"], "prd_hash": pin["hash"],
                      "digest": pin["hash"], "title": "fixture", "req_count": 1, "ac_count": 1,
                      "confirmed_by": "operator", "confirmed_at": BEFORE}, at=BEFORE)
        draft = {key: value for key, value in SAMPLE.items() if key != "confirmation"}
        path = "arch/ARCH-0001.md"
        (self.root / "arch").mkdir()
        raw = write_arch(self.root, draft).replace(self.root / path).read_bytes()
        grant, _ = store.record_grant(
            {"object": {"kind": "arch", "id": "ARCH-0001", "revision": 1},
             "reason": "offline confirmation", "authorization": f"operator@{CUTOVER}:design confirmation",
             "expires_at": "2026-12-03T00:00:00+00:00"},
            actor={"role": "supervisor", "id": "fixture-supervisor"}, at=CUTOVER,
        )
        if with_receipt:
            fixture._REVIEW_AT = "2026-12-01T13:00:00+00:00"
            inputs = review_checks.document_receipt_inputs(self.root, "arch", path, raw)
            self.assertTrue(inputs["ok"], inputs["findings"])
            artifact = inputs["artifact"]
            fixture._bind_doc(self.root, artifact)
            rubric, lines = fixture._arch_rubric_payload()
            for guard in rubric["lenses"]["arch"]["guards"].values():
                guard["evidence"][0]["module"] = "arch_schema"
            for row in lines.values():
                row["focus"].sort()
            answer = fixture._clear_items_ans(rubric, extra_cov={"lines": lines})
            status, stdout, stderr, formal, _, _ = fixture._cli_candidate(self.root, path, inputs, answer)
            self.assertEqual(status, 0, (stdout, stderr))
            _, ref, _ = fixture._cli_receipts(self.root, formal)
            fixture._bind_doc(self.root, artifact, digest=ref["exec_sha256"])

        # The tick's visibility cutoff precedes the time of the locked registration.
        tick = datetime.fromisoformat("2026-12-02T11:59:59+00:00")
        runtime = supervisor._QueueRuntime(self.root)
        with (
            patch.object(clock, "utc_now", return_value=datetime.fromisoformat(AFTER)),
            patch.object(review_record_gate, "gate", wraps=review_record_gate.gate) as gate,
        ):
            result = runtime.design_confirmation(tick)
        events = arch_events(self.root)
        self.assertEqual(gate.call_count, 1, result)
        if with_receipt:
            self.assertEqual(result, {"stage": "milestones", "from_stage": "arch", "grant_seq": grant["seq"]})
            self.assertEqual(len(events), 1)
            event, = events
            self.assertEqual(gate.call_args.kwargs["now"], event["at"])
            self.assertEqual(datetime.fromisoformat(event["at"]), datetime.fromisoformat(AFTER))
            snapshot = (self.root / event["payload"]["snapshot"]["path"]).read_text(encoding="utf-8")
            signed, findings = arch_schema.parse(snapshot)
            self.assertFalse(findings)
            self.assertEqual(arch_schema.content_digest(signed), arch_schema.content_digest(draft))
            self.assertEqual(signed["confirmation"]["capability_ref"], grant["payload"]["authorization"])
        else:
            self.assertEqual(result["blocker"], "BLOCK_CONFIRM_REQUIRED")
            self.assertIn("E_REVIEW_RECORD_STALE", [row["code"] for row in result["findings"]])
            self.assertEqual(events, [])
            self.assertFalse((self.root / "arch/ARCH-0001.rev1.md").exists())

    def test_supervisor_arch_accepts_bound_receipt(self):
        self.supervisor_arch(with_receipt=True)

    def test_supervisor_arch_rejects_missing_receipt(self):
        self.supervisor_arch(with_receipt=False)
