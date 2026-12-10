"""Registration permit and candidate regressions on disposable project roots."""

import tempfile
import unittest
from contextlib import nullcontext, redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from codist import arch, arch_register, clock, drawing, drawing_checks, prd, registration_transaction, review_placeholder, supervisor_queue
from codist.canonical import prd_digest, prd_hash, sha256_hex
from codist.drawing_registry import artifact_bytes
from codist.ledger_core import CapabilityError, LedgerError
from codist.ledger_store import Ledger
from tests import change_support, test_document_registration_cutover as cutover
from tests.registration_support import fixture_append
from tests.support import ROOT, signed_sample


ACTOR = {"role": "validator", "id": "offline-test"}


class RegistrationTransactionTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ledger = Ledger(self.root)

    def prd_candidate(self):
        block = signed_sample()
        path = cutover.ReviewGateRoot(self.root).write_prd(block)
        digest = prd_digest(block["requirements"], block["acceptance"])
        payload = prd._registered_payload(block, prd_hash(block), digest)
        obj = {"kind": "prd", "id": block["prd_id"], "rev": block["revision"]}
        return path, block, obj, payload

    def verify_prd(self, tx, path, obj, payload, /, **overrides):
        inputs = dict(kind="prd", artifact_id=obj["id"], revision=obj["rev"], digest=payload["prd_hash"],
                      path=path, snapshot=path.read_bytes())
        return tx.verify_receipt(**(inputs | overrides))

    def registered(self):
        with self.ledger.locked():
            return [event for event in self.ledger.verified_events() if event["type"] in {
                "arch.registered", "prd.registered", "drawing.validated", "milestones.confirmed",
            }]

    def assert_capability(self, call, *args, **kwargs):
        with self.assertRaises(CapabilityError) as error:
            call(*args, **kwargs)
        self.assertEqual((error.exception.code, error.exception.path), ("E_CAPABILITY", "/registration"))

    def test_e1_naked_ledger_append_is_refused_for_all_registration_types(self):
        _, _, prd_obj, prd_payload = self.prd_candidate()
        hash64 = "a" * 64
        prd_pin = {"id": prd_obj["id"], "rev": prd_obj["rev"], "hash": prd_payload["prd_hash"]}
        cases = (
            ("arch.registered", "arch", "ARCH-0001", {"arch_id": "ARCH-0001", "revision": 1, "arch_hash": hash64}),
            ("prd.registered", "prd", prd_obj["id"], prd_payload),
            ("drawing.validated", "drawing", "DRW-0001", {"drawing_id": "DRW-0001", "revision": 1,
             "drawing_hash": hash64, "json_hash": hash64, "prd": prd_pin, "task_ids": ["T01"], "milestone": "M1"}),
            ("milestones.confirmed", "milestone", "PLAN", {"prd_id": prd_obj["id"], "prd_rev": 1,
             "milestone_count": 1, "requirement_count": 1, "plan_digest": hash64}),
        )
        for event_type, kind, owner, payload in cases:
            for locked in (False, True):
                with self.subTest(event_type=event_type, locked=locked), self.ledger.locked() if locked else nullcontext():
                    self.assert_capability(self.ledger.append, event_type, ACTOR,
                                           {"kind": kind, "id": owner, "rev": 1}, payload, locked=locked)
        self.assertEqual(self.registered(), [])

    def test_e2_arch_has_no_snapshot_or_append_without_path(self):
        with registration_transaction.begin(self.root, self.ledger) as tx:
            with (patch.object(arch_register.arch_snapshot, "write_snapshot") as write,
                  patch.object(self.ledger, "append", wraps=self.ledger.append) as append):
                for require_review in (True, False):
                    result = arch_register._commit_registration(self.root, None, tx, require_review_record=require_review)
                    self.assertEqual([(item["code"], item["path"]) for item in result["findings"]],
                                     [("E_FIELD_MISSING", "/artifact/path")])
                write.assert_not_called()
                append.assert_not_called()

    def test_e3_arch_no_placeholder_respects_cutover_and_warns_before_it(self):
        cutover.enable_receipts(self.root)
        cutover.write_prd_registry(self.root)
        path = cutover.write_arch(self.root, cutover.SAMPLE)
        argv = ["register", str(path), "--root", str(self.root), "--no-placeholder"]
        snapshot = self.root / "arch/ARCH-0001.rev1.md"
        for at in (cutover.CUTOVER, cutover.AFTER):
            with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(at)), redirect_stdout(StringIO()) as out:
                self.assertEqual(arch.main(argv), 2, out.getvalue())
            self.assertIn("E_REVIEW_RECORD_MISSING /review", out.getvalue())
            self.assertFalse(snapshot.exists())
        self.assertEqual(self.registered(), [])
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)), redirect_stdout(StringIO()) as out:
            self.assertEqual(arch.main(argv), 4, out.getvalue())
        with tempfile.TemporaryDirectory() as clean_tmp:
            clean_root = Path(clean_tmp)
            cutover.write_prd_registry(clean_root)
            clean_path = cutover.write_arch(clean_root, cutover.SAMPLE)
            clean_argv = ["register", str(clean_path), "--root", str(clean_root), "--no-placeholder"]
            with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)), redirect_stdout(StringIO()) as out:
                self.assertEqual(arch.main(clean_argv), 0, out.getvalue())
            self.assertIn("W_ARCH_PRE_EFFECTIVE_FIXTURE /review", out.getvalue())
            self.assertTrue((clean_root / "arch/ARCH-0001.rev1.md").is_file())

    def test_e4_prd_cutover_blocks_without_arch_adoption(self):
        cutover.enable_receipts(self.root)
        path, _, _, _ = self.prd_candidate()
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.AFTER)):
            result = prd.register_file(path, root=self.root)
        self.assertIn(("E_REVIEW_RECORD_STALE", "/input/doc_receipt"),
                      [(item["code"], item["path"]) for item in result.get("findings", [])])
        self.assertEqual(self.registered(), [])

    def test_e5_ensure_event_only_reads_committed_facts(self):
        path, block, _, payload = self.prd_candidate()
        with patch.object(self.ledger, "append", wraps=self.ledger.append) as append:
            self.assert_capability(prd._ensure_event, self.ledger, block, payload["prd_hash"])
            append.assert_not_called()
        result = prd.register_file(path, root=self.root)
        self.assertTrue(result["ok"], result)
        first, = self.registered()
        cutover.enable_receipts(self.root)
        with patch.object(self.ledger, "append", wraps=self.ledger.append) as append:
            replay = prd._ensure_event(self.ledger, block, payload["prd_hash"])
            self.assertEqual((replay["seq"], replay["at"]), (first["seq"], first["at"]))
            append.assert_not_called()
        self.assertEqual(self.registered(), [first])

    def test_e6_check_file_uses_locked_and_injected_read_only_dates(self):
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)):
            prd_block = change_support.seed_project(self.root)
        block = change_support.base_block(prd_block)
        path = change_support.write_candidate(self.root, block)
        instant = datetime.fromisoformat(cutover.AFTER)
        historical_day = datetime.fromisoformat(cutover.BEFORE).astimezone().date()
        before = self.registered()
        with patch.object(clock, "utc_now", return_value=instant), patch.object(
            drawing_checks, "check_task_contracts", wraps=drawing_checks.check_task_contracts
        ) as task_checks:
            self.assertEqual(drawing.check_file(path, root=self.root, today=historical_day), [])
        self.assertEqual(task_checks.call_args.kwargs["today"], instant.date())
        after = self.registered()
        event, = after[len(before):]
        self.assertEqual((event["type"], event["at"]), ("drawing.validated", cutover.AFTER))
        with patch.object(drawing_checks, "check_task_contracts", wraps=drawing_checks.check_task_contracts) as task_checks:
            for stage in ("list", "full"):
                with self.subTest(stage=stage):
                    self.assertEqual(drawing.check_file(path, root=self.root, stage=stage, register=False,
                                                       today=historical_day), [])
                    self.assertEqual(task_checks.call_args.kwargs["today"], historical_day)
        self.assertEqual(self.registered(), after)
        for check in (
            lambda: drawing.validate_machine(block, prd_block=prd_block, now=cutover.AFTER, today=historical_day),
            lambda: drawing_checks.run_checks(block, prd_block, [], known_codes=drawing.KNOWN_REJECT_CODES,
                                              now=cutover.AFTER, today=historical_day),
        ):
            with self.assertRaisesRegex(ValueError, "today 与 now"):
                check()
        self.assertEqual(drawing.check_file(path, root=self.root), [])
        path = change_support.write_candidate(self.root, change_support.repair_candidate(block))
        before = self.registered()
        with patch.object(clock, "utc_now", return_value=instant), patch.object(
            drawing_checks, "check_task_contracts", wraps=drawing_checks.check_task_contracts
        ) as task_checks:
            with self.assertRaisesRegex(ValueError, "today 与 now"):
                drawing.amend_file(path, root=self.root, of=1, reason="repair",
                                   now=cutover.AFTER, today=historical_day)
            self.assertEqual(self.registered(), before)
            self.assertEqual(drawing.amend_file(path, root=self.root, of=1, reason="repair",
                                                today=historical_day), [])
        self.assertEqual(task_checks.call_args.kwargs["today"], instant.date())
        amended, = self.registered()[len(before):]
        self.assertEqual((amended["type"], amended["at"]), ("drawing.validated", cutover.AFTER))
        self.assertEqual(amended["payload"]["revision"], 2)

    def test_e7_drawing_signature_preserves_crlf_outside_machine_block(self):
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)):
            block = change_support.base_block(change_support.seed_project(self.root))
        block.pop("confirmation")
        path = change_support.write_candidate(self.root, block)
        prefix, suffix = "中文前言\r\n\r\n".encode(), "\r\n正文末行".encode()
        machine = path.read_bytes().split(b"```codist-drawing\n", 1)[1].rsplit(b"```", 1)[0]
        path.write_bytes(prefix + b"```codist-drawing\r\n" + machine.replace(b"\n", b"\r\n") + b"```\r\n" + suffix)
        identity = {"kind": "drawing", "id": path.stem, "revision": 1}
        review_placeholder.write_placeholder(self.root, review_placeholder.make_placeholder(
            "drawing", path.stem, 1, drawing.drawing_hash(block), reason="offline fixture",
            target_milestone=block["milestone"], created_by="supervisor", at=cutover.BEFORE,
        ))
        grant, _ = self.ledger.record_grant(
            {"object": identity, "authorization": f"operator@{cutover.BEFORE}:design confirmation",
             "reason": "offline confirmation", "expires_at": cutover.AFTER},
            actor={"role": "supervisor", "id": "fixture-supervisor"}, at=cutover.BEFORE,
        )
        at = datetime.fromisoformat(cutover.BEFORE)
        with patch.object(clock, "utc_now", return_value=at):
            findings = supervisor_queue.register_drawing_candidate(self.root, identity, grant, at, drawing.check_file)
        self.assertEqual(findings, [])
        archive = (path.parent / "archive" / f"{path.stem}.rev1.md").read_bytes()
        self.assertFalse(b"\r\r\n" in archive, "archive contains duplicated CR")
        self.assertTrue(archive.startswith(prefix + b"```codist-drawing\r\n"))
        self.assertTrue(archive.endswith(b"```\r\n" + suffix))

    def test_transaction_refuses_append_before_receipt(self):
        _, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload)
        self.assertEqual(self.registered(), [])

    def test_no_module_level_registration_permit_issuer(self):
        self.assertFalse(hasattr(registration_transaction, "_append_with_permit"))

    def test_only_receipt_approved_transaction_can_issue_permit(self):
        issuers = sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "src").rglob("*.py")
                         if "_registration_permit.set(" in path.read_text(encoding="utf-8"))
        self.assertEqual(issuers, ["src/codist/registration_transaction.py"])
        _, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assert_capability(tx._commit, "prd.registered", ACTOR, obj, payload, None)
        self.assertEqual(self.registered(), [])

    def test_drawing_payload_is_bound_to_reviewed_candidate(self):
        block = change_support.base_block(change_support.seed_project(self.root))
        path = change_support.write_candidate(self.root, block)
        obj = {"kind": "drawing", "id": block["drawing_id"], "rev": block["revision"]}
        payload = drawing._validated_payload(block, sha256_hex(artifact_bytes(block)))
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(tx.verify_receipt(kind="drawing", artifact_id=obj["id"], revision=obj["rev"],
                                              digest=payload["drawing_hash"], path=path, snapshot=path.read_bytes(),
                                              legacy_required=False), [])
            for update in ({"drawing_id": "DRW-9999"}, {"revision": 2}, {"drawing_hash": "a" * 64},
                           {"json_hash": "b" * 64}):
                with self.subTest(update=update):
                    self.assert_capability(tx.append, "drawing.validated", ACTOR, obj, payload | update)
            saved = tx.append("drawing.validated", ACTOR, obj, payload)
        self.assertEqual(saved["payload"], payload)
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(tx.verify_receipt(kind="drawing", artifact_id=obj["id"], revision=obj["rev"],
                                              digest=payload["drawing_hash"], path=path, snapshot=path.read_bytes(),
                                              legacy_required=False), [])
            bad_tasks = {"task_ids": payload["task_ids"] + ["T9999"]}
            self.assert_capability(tx.append, "drawing.validated", ACTOR, obj, payload | bad_tasks)

    def test_adopted_drawing_requires_legacy_gate_even_if_caller_opts_out(self):
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)):
            block = change_support.base_block(change_support.seed_project(self.root))
            path = change_support.write_candidate(self.root, block)
            fixture_append(self.ledger, "arch.registered", ACTOR, {"kind": "arch", "id": "ARCH-0001", "rev": 2},
                           {"arch_id": "ARCH-0001", "revision": 2, "arch_hash": "c" * 64, "schema": "codist/arch@3",
                            "snapshot": {"path": "arch/ARCH-0001.rev2.json", "sha256": "d" * 64}}, at=cutover.BEFORE)
            with registration_transaction.begin(self.root, self.ledger) as tx:
                findings = tx.verify_receipt(kind="drawing", artifact_id=block["drawing_id"], revision=1,
                                             digest=drawing.drawing_hash(block), path=path,
                                             snapshot=path.read_bytes(), legacy_required=False)
                self.assertEqual([(item["code"], item["path"]) for item in findings],
                                 [("E_PLACEHOLDER_MISSING", "/")])

    def test_signature_callback_cannot_change_reviewed_prose(self):
        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)):
            block = change_support.base_block(change_support.seed_project(self.root))
        block.pop("confirmation")
        path = change_support.write_candidate(self.root, block)
        identity = {"kind": "drawing", "id": block["drawing_id"], "revision": 1}
        grant, _ = self.ledger.record_grant(
            {"object": identity, "authorization": f"operator@{cutover.BEFORE}:design confirmation",
             "reason": "offline confirmation", "expires_at": cutover.AFTER},
            actor={"role": "supervisor", "id": "fixture-supervisor"}, at=cutover.BEFORE,
        )
        before = self.registered()

        def sign(raw, machine, moment, events):
            return b"Changed prose\n" + supervisor_queue.signed_drawing(raw, machine, grant, moment), grant["seq"]

        with patch.object(clock, "utc_now", return_value=datetime.fromisoformat(cutover.BEFORE)):
            findings = drawing.check_file(path, root=self.root, sign=sign)
        self.assertEqual([(item["code"], item["path"]) for item in findings],
                         [("E_CAPABILITY", "/confirmation/capability_ref")])
        self.assertEqual(self.registered(), before)

    def test_history_fixture_hash_links_to_the_next_real_append(self):
        _, _, obj, payload = self.prd_candidate()
        saved = fixture_append(self.ledger, "prd.registered", ACTOR, obj, payload)
        next_event = self.ledger.append("capability.denied", ACTOR, obj, {
            "attempted_type": "other", "actor_role": "validator", "actor_id": "offline-test", "reason": "test",
        })
        self.assertEqual(saved["actor"], ACTOR | {"registration_fixture": "true"})
        self.assertEqual((next_event["seq"], next_event["prev_hash"]), (saved["seq"] + 1, saved["hash"]))
        self.assertEqual(self.ledger.verify(), 2)

    def test_transaction_requires_candidate_path_and_bytes(self):
        path, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            for missing in ({"path": None}, {"snapshot": None}):
                findings = self.verify_prd(tx, path, obj, payload, **missing)
                self.assertEqual([(item["code"], item["path"]) for item in findings],
                                 [("E_FIELD_MISSING", "/artifact/path")])
                self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload)

    def test_transaction_binds_approval_to_object_and_digest_and_consumes_it(self):
        path, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(self.verify_prd(tx, path, obj, payload), [])
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload | {"prd_hash": "a" * 64})
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj | {"rev": 2}, payload)
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload | {"prd_id": "PRD-9999"})
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload | {"revision": 2})
            saved = tx.append("prd.registered", ACTOR, obj, payload)
            self.assertEqual(saved["at"], tx.moment.isoformat())
            self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload)
        self.assertEqual(self.registered(), [saved])

    def test_transaction_loses_approval_when_lock_exits(self):
        path, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(self.verify_prd(tx, path, obj, payload), [])
        self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload)
        self.assertEqual(self.registered(), [])

    def test_transaction_permit_cannot_cross_ledger_instances(self):
        path, _, obj, payload = self.prd_candidate()
        other = Ledger(self.root)
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(self.verify_prd(tx, path, obj, payload), [])
            with patch.object(tx._session, "_commit_raw", side_effect=other._commit_raw):
                self.assert_capability(tx.append, "prd.registered", ACTOR, obj, payload)
        self.assertEqual(self.registered(), [])

    def test_transaction_detects_head_change_before_append(self):
        path, _, obj, payload = self.prd_candidate()
        with registration_transaction.begin(self.root, self.ledger) as tx:
            self.assertEqual(self.verify_prd(tx, path, obj, payload), [])
            self.ledger.append("capability.denied", ACTOR, obj, {"attempted_type": "other",
                               "actor_role": "validator", "actor_id": "offline-test", "reason": "test"}, locked=True)
            with self.assertRaises(LedgerError) as error:
                tx.append("prd.registered", ACTOR, obj, payload)
            self.assertEqual(error.exception.code, "E_HEAD_MISMATCH")
        self.assertEqual(self.registered(), [])
