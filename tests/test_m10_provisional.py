"""DRW-0049/T04: ARCH headroom and provisional mapping acceptance."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from codist import arch, arch_headroom, arch_schema, arch_snapshot, clock, ledger_core
from codist.canonical import canonical_bytes
from codist.code_registry import is_known_reject_code
from codist.grant import GrantCli
from codist.ledger_core import CapabilityError, LedgerError, PayloadSchemaError, envelope_hash, verify_chain
from codist.ledger_store import Ledger, uuid7
from codist.ratchet_inputs import VerifiedLedgerReader
from tests.test_arch_register import SAMPLE
from tests.registration_support import fixture_append


AT = datetime.fromisoformat("2026-11-30T00:00:00+00:00")
OBJECT = {"kind": "arch", "id": "ARCH-0001", "rev": 1}
EVENT = "arch.module.provisional"
PAYLOAD = {"module": "provisional_example", "layer": "domain", "reason": "fixture"}
ACTOR = {"role": "supervisor", "id": "fixture"}


class Provisional(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.ledger = Ledger(self.root)
        self.enterContext(patch.object(clock, "utc_now", return_value=AT))
        self.enterContext(patch.object(clock, "now_ms", return_value=int(AT.timestamp() * 1000)))

    def _register_arch(self, block: dict = SAMPLE, *, text: str | None = None) -> dict:
        obj = OBJECT | {"rev": block["revision"]}
        if text is None:
            text = "# ARCH\n\n```codist-arch\n" + json.dumps(block) + "\n```\n"
        snapshot = arch_snapshot.write_snapshot(self.root, obj["id"], obj["rev"], text)
        registered = fixture_append(self.ledger, "arch.registered", {"role": "validator", "id": "fixture"}, obj, {
            "arch_id": obj["id"], "revision": obj["rev"],
            "arch_hash": arch_schema.content_digest(block), "schema": arch_schema.SNAPSHOT_EVENT_SCHEMA,
            "snapshot": snapshot,
        })
        self.assertEqual(arch_snapshot.verify_payload(self.root, registered["payload"]), [])
        return registered

    def _register_repository_revision(self, revision: int) -> dict:
        root = Path(__file__).resolve().parents[1]
        text = arch_snapshot.snapshot_path(root, OBJECT["id"], revision).read_bytes().decode("utf-8")
        block, findings = arch_schema.parse(text)
        self.assertEqual(findings, [])
        return self._register_arch(block, text=text)

    def _append(self, payload: dict, role: str = "supervisor", obj: dict = OBJECT) -> dict:
        return self.ledger.append(EVENT, ACTOR | {"role": role}, obj, payload)

    def _inject_after(self, previous: dict, **changes) -> dict:
        event = previous | {"seq": previous["seq"] + 1, "event_id": uuid7(),
                            "prev_hash": previous["hash"]} | changes
        event["hash"] = envelope_hash(event)
        with self.ledger.path.open("ab") as handle:
            handle.write(canonical_bytes(event) + b"\n")
        self.assertEqual(verify_chain(self.ledger.events()), event["seq"])
        return event

    def _headroom(self, expected_exit: int = 0) -> dict:
        output = io.StringIO()
        with redirect_stdout(output):
            result = arch.main(["headroom", "--root", str(self.root), "--json"])
        self.assertEqual(result, expected_exit, output.getvalue())
        return json.loads(output.getvalue())

    def test_headroom_matches_splitlines(self) -> None:
        documents = {"src/codist/a.py": "pass\r\n" * 399 + "pass\u2028pass\rpass\r\n\n",
                     "src/codist/z.py": "value = 1"}
        for name, text in documents.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
        before = set(self.root.rglob("*"))
        report = self._headroom()
        self.assertEqual(report["arch.line_limit"], 400)
        self.assertEqual(report["files"], [
            {"file": "src/codist/a.py", "lines": len(documents["src/codist/a.py"].splitlines()),
             "remaining": 0, "default_remaining": 200},
            {"file": "src/codist/z.py", "lines": len(documents["src/codist/z.py"].splitlines())},
        ])
        self.assertEqual(set(self.root.rglob("*")), before)
        config = self.root / ".codist/agents.json"
        config.parent.mkdir()
        config.write_text('{"arch":{"line_limit":500}}', encoding="utf-8")
        configured = self._headroom()
        self.assertEqual(configured["arch.line_limit"], 500)
        self.assertNotIn("remaining", configured["files"][0])
        self.assertNotIn("default_remaining", configured["files"][0])
        self.assertFalse((self.root / "ledger").exists())
        for name, text in documents.items():
            self.assertEqual((self.root / name).read_bytes(), text.encode("utf-8"))

    def test_headroom_rejects_malformed_arch_section(self) -> None:
        config = self.root / ".codist/agents.json"
        config.parent.mkdir()
        config.write_text('{"arch":[]}', encoding="utf-8")
        report = self._headroom(expected_exit=2)
        self.assertNotIn("files", report)
        self.assertNotIn("arch.line_limit", report)
        finding = report["findings"][0]
        self.assertEqual(finding["code"], "E_CONFIG")
        self.assertTrue(is_known_reject_code(finding["code"]))
        self.assertIn("E_TYPE_MISMATCH", finding["message"])

    def test_headroom_reports_only_unspent_effective_allocation(self) -> None:
        file = "src/codist/a.py"
        source = self.root / file
        source.parent.mkdir(parents=True)
        source.write_bytes(b"pass\n" * 400)
        expires = AT + timedelta(hours=1)
        grant = GrantCli(self.root, now=lambda: AT).record(
            actor=ACTOR, capability_ref="operator@fixture:grant", object_kind="arch", object_id=OBJECT["id"],
            revision=1, reason="fixture grant", expires_at=expires.isoformat(),
            scope={"kind": "ratchet_headroom@1", "milestone": "M10A"},
        )
        self.ledger.append(ledger_core.RATCHET_ALLOCATED, ACTOR, OBJECT, {
            "file": file, "from": 400, "to": 405, "limit": 400, "grant_seq": grant["seq"], "milestone": "M10A",
        })
        unallocated = source.with_name("z.py")
        unallocated.write_bytes(b"pass\n" * 400)
        for lines, now, remaining in ((400, AT, 5), (401, AT, 4), (402, AT, 3), (405, AT, 0), (402, expires, 0)):
            with self.subTest(lines=lines, now=now), patch.object(clock, "utc_now", return_value=now):
                source.write_bytes(b"pass\n" * lines)
                with patch.object(VerifiedLedgerReader, "verified_events", autospec=True,
                                  side_effect=VerifiedLedgerReader.verified_events) as read:
                    self.assertEqual(self._headroom()["files"], [
                        {"file": file, "lines": lines, "remaining": remaining, "default_remaining": 200},
                        {"file": unallocated.relative_to(self.root).as_posix(), "lines": 400},
                    ])
                    read.assert_called_once()

    def test_headroom_validator_delegates_to_domain(self) -> None:
        inputs = {"layers": {"domain", "cli"}, "module_layers": {"arch_schema": "domain"}}
        cases = (
            ("new", "cli", None, None),
            ("new", "absent", "unknown layer 'absent'", "select a layer in the registered ARCH"),
            ("arch_schema", "cli", "module 'arch_schema' already has a registered layer",
             "keep the registered mapping or change it through ARCH registration"),
            ("arch_schema", "absent", "unknown layer 'absent'", "select a layer in the registered ARCH"),
        )
        for module, layer, detail, fix in cases:
            with self.subTest(module=module, layer=layer):
                rule = ledger_core.provisional_layer_violations
                self.assertEqual(bool(rule(module, layer, **inputs)), detail is not None)
                with patch.object(ledger_core, "provisional_layer_violations", wraps=rule) as delegate:
                    if detail is None:
                        self.assertIsNone(arch_headroom.validate_provisional_layer(module, layer, **inputs))
                    else:
                        with self.assertRaises(arch_headroom.HeadroomError) as caught:
                            arch_headroom.validate_provisional_layer(module, layer, **inputs)
                        self.assertEqual(str(caught.exception), f"{detail}; fix: {fix}")
                        self.assertEqual(caught.exception.fix, fix)
                    delegate.assert_called_once_with(module, layer, **inputs)

    def test_new_layer_is_rejected(self) -> None:
        self._register_arch()
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        for changes, detail in (({"layer": "not_registered"}, "unknown layer"),
                                ({"module": "arch_schema", "layer": "cli"}, "already has a registered layer")):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(PayloadSchemaError, detail) as caught:
                    self._append(PAYLOAD | changes)
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        self.assertFalse(any(event["type"] == EVENT for event in self.ledger.verified_events()))
        self._append(PAYLOAD)
        with self.assertRaisesRegex(PayloadSchemaError, "already has a registered layer") as caught:
            self._append(PAYLOAD | {"layer": "cli"})
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

    def test_direct_file_write_of_bad_mapping_is_rejected_on_verified_read(self) -> None:
        registered = self._register_arch()
        injected = registered | {
            "seq": registered["seq"] + 1, "event_id": "00000000-0000-7000-8000-000000000001",
            "type": EVENT, "actor": {"role": "supervisor", "id": "fixture"},
            "payload": PAYLOAD | {"layer": "not_registered"}, "prev_hash": registered["hash"],
        }
        injected["hash"] = envelope_hash(injected)
        with self.ledger.path.open("ab") as handle:
            handle.write(canonical_bytes(injected) + b"\n")
        reader = VerifiedLedgerReader(self.root)
        raw = reader.events()
        self.assertEqual(raw[-1], injected)
        self.assertEqual(verify_chain(raw), 2)
        with self.assertRaisesRegex(LedgerError, "current.jsonl seq=2: .*unknown layer"):
            reader.verified_events()

    def test_provisional_records_and_reads_back(self) -> None:
        self._register_arch()
        written = self._append(PAYLOAD)
        replayed = Ledger(self.root).verified_events()
        self.assertEqual(written, replayed[-1])
        self.assertEqual((written["type"], written["payload"]), (EVENT, PAYLOAD))

    def test_replay_uses_the_preceding_registration_across_segments(self) -> None:
        first = self._register_arch()
        historical = self._append(PAYLOAD)
        self.assertTrue(self.ledger.rotate())
        modules = SAMPLE["modules"] + [{"id": PAYLOAD["module"], "component": "core", "layer": "domain",
                                       "status": "existing"}]
        later = self._register_arch(SAMPLE | {"revision": 2, "modules": modules})
        self.assertEqual(VerifiedLedgerReader(self.root).verified_events(), [first, historical, later])
        with self.assertRaisesRegex(PayloadSchemaError, "already has a registered layer"):
            self.ledger.append(EVENT, {"role": "supervisor", "id": "fixture"}, later["object"], PAYLOAD)

    def test_same_module_cannot_be_mapped_twice_across_segments(self) -> None:
        registered = self._register_repository_revision(56)
        obj = registered["object"]
        first = self._append(PAYLOAD, obj=obj)
        self.assertTrue(self.ledger.rotate())
        repeat = fixture_append(self.ledger, "arch.registered", registered["actor"], obj, registered["payload"])
        self.assertEqual(self.ledger.verified_events(), [registered, first, repeat])
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        for layer in ("domain", "io"):
            with self.subTest(layer=layer):
                with self.assertRaisesRegex(PayloadSchemaError, "already has a registered layer") as caught:
                    self._append(PAYLOAD | {"layer": layer}, obj=obj)
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        injected = self._inject_after(repeat, type=EVENT, actor=ACTOR, payload=PAYLOAD | {"layer": "io"})
        with self.assertRaisesRegex(LedgerError, f"current.jsonl seq={injected['seq']}: .*already has") as caught:
            self.ledger.verified_events()
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

    def test_replayed_old_registration_cannot_downgrade_effective_revision(self) -> None:
        old = self._register_repository_revision(53)
        current = self._register_repository_revision(56)
        repeat = fixture_append(self.ledger, "arch.registered", old["actor"], old["object"], old["payload"])
        self.assertEqual(self.ledger.verified_events(), [old, current, repeat])
        changed = PAYLOAD | {"module": "arch_headroom", "layer": "io"}
        for registration, detail in ((old, "current registered ARCH revision 56"),
                                     (current, "already has a registered layer")):
            with self.subTest(revision=registration["object"]["rev"]):
                with self.assertRaisesRegex(PayloadSchemaError, detail) as caught:
                    self._append(changed, obj=registration["object"])
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        injected = self._inject_after(repeat, type=EVENT, actor=ACTOR, payload=changed)
        with self.assertRaisesRegex(LedgerError, f"current.jsonl seq={injected['seq']}: .*revision 56") as caught:
            self.ledger.verified_events()
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

    def test_conflicting_payload_for_old_revision_is_rejected(self) -> None:
        old = self._register_arch()
        current = self._register_arch(SAMPLE | {"revision": 2})
        changed = old["payload"] | {"arch_hash": "0" * 64}
        with self.assertRaisesRegex(PayloadSchemaError, "conflicting ARCH-0001 rev1 registrations") as caught:
            fixture_append(self.ledger, "arch.registered", old["actor"], old["object"], changed)
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual(self.ledger.verified_events(), [old, current])
        self._inject_after(current, object=old["object"], payload=changed)
        with self.assertRaisesRegex(LedgerError, "current.jsonl seq=3: conflicting ARCH-0001 rev1") as caught:
            self.ledger.verified_events()
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")

    def test_append_checks_the_snapshot_hash_before_writing(self) -> None:
        registered = self._register_arch()
        snapshot = self.root / registered["payload"]["snapshot"]["path"]
        snapshot.write_bytes(snapshot.read_bytes() + b"\n")
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with self.assertRaisesRegex(PayloadSchemaError, "sha256 mismatch"):
            self._append(PAYLOAD)
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

    def test_existing_layer_module_allowed(self) -> None:
        self._register_arch()
        with self.assertRaises(CapabilityError):
            self._append(PAYLOAD, role="worker")
        for changes in ({"module": ""}, {"layer": None}, {"reason": " "}, {"extra": True}):
            with self.subTest(changes=changes), self.assertRaises(PayloadSchemaError):
                self._append(PAYLOAD | changes)
        allowed = self._append(PAYLOAD | {"layer": "cli"})
        self.assertEqual(allowed["payload"]["layer"], "cli")
        self.assertEqual([event for event in self.ledger.verified_events() if event["type"] == EVENT], [allowed])
