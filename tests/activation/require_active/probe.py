import tempfile
import unittest
from pathlib import Path

from codist import activation, ledger_core
from codist.canonical import canonical_bytes
from codist.ledger_store import Ledger
from tests.registration_support import fixture_append


class MalformedActivation(unittest.TestCase):
    def test_bad_revision_is_rejected_on_append_and_activation_read(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        store = Ledger(root)
        actor = {"role": "supervisor", "id": "fixture"}
        drawing_id = "DRW-0021"
        at = "2026-11-20T00:00:00+08:00"
        obj = {"kind": "drawing", "id": drawing_id}
        event_type = ledger_core.DRAWING_ACTIVATED
        for payload in ({}, {"drawing": []}, {"drawing": {"id": drawing_id}},
                        {"drawing": {"id": drawing_id, "rev": True}},
                        {"drawing": {"id": drawing_id, "rev": 0}},
                        {"drawing": {"id": "invalid", "rev": 1}}):
            with self.subTest(payload=payload):
                with self.assertRaises(ledger_core.PayloadSchemaError) as caught:
                    store.append(event_type, actor, obj, payload, at=at)
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self.assertFalse(store.dir.exists())

        registered = fixture_append(
            store,
            "drawing.validated", {"role": "validator", "id": "fixture"}, obj,
            {"drawing_id": drawing_id, "revision": 1, "drawing_hash": "a" * 64, "json_hash": "b" * 64,
             "prd": {"id": "PRD-fixture", "rev": 1, "hash": "c" * 64}, "task_ids": ["T03"]},
            at=at,
        )
        event = activation.activate(root, drawing_id, 1, actor=actor, at=at)
        self.assertEqual(activation.require_active(root, drawing_id, 1), event)
        del event["payload"]["drawing"]["rev"]
        event["hash"] = ledger_core.envelope_hash(event)
        damaged = canonical_bytes(registered) + b"\n" + canonical_bytes(event) + b"\n"
        store.path.write_bytes(damaged)
        with self.assertRaises(ledger_core.LedgerError) as caught:
            activation.require_active(root, drawing_id, 1)
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual(store.path.read_bytes(), damaged)
