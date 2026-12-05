"""DRW-0049/T03: the seven AC-210 cases against isolated project inputs."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from codist import arch, arch_ratchet, clock
from codist.grant import GrantCli
from codist.ledger_core import ARCH_MODULE_PROVISIONAL, RATCHET_ALLOCATED, PayloadSchemaError
from codist.ledger_store import Ledger
from tests.test_arch_ratchet_anchor import candidate, grant as grant_baseline, marker, pin_baseline
from tests.test_arch_register import write_prd_registry

NOW = datetime(2026, 11, 30, 9, tzinfo=UTC)
EXPIRES = NOW + timedelta(hours=1)
REVISION = arch_ratchet.BOOTSTRAP_REV
ACTOR = {"role": "supervisor", "id": "fixture"}
OBJECT = {"kind": "arch", "id": "ARCH-0001", "rev": REVISION}
SOURCE = "src/codist/example.py"
PEER = "src/codist/peer.py"
NEW_MODULE = "src/codist/new_module.py"
BASELINE_LINES = 450
PEER_LINES = 390
GROWTH = [("E_ARCH_RATCHET_GROWTH", f"/ratchet/{SOURCE}")]


class Ratchet(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.now = NOW
        self.enterContext(patch.object(clock, "utc_now", side_effect=lambda: self.now))
        self.enterContext(patch.object(clock, "now_ms", side_effect=lambda: int(self.now.timestamp() * 1000)))
        self.ledger = Ledger(self.root)
        self.config = self.root / ".codist/agents.json"
        self.config.parent.mkdir()
        self.config.write_text("{}", encoding="utf-8")

        self._write_source(BASELINE_LINES)
        self._write_source(PEER_LINES, PEER)
        write_prd_registry(self.root)
        baseline = {SOURCE: {"owner": "fixture", "lines": BASELINE_LINES}}
        self.pin = pin_baseline(self.root, REVISION, baseline)
        self.document = candidate(self.root, REVISION, marker(self.pin), modules=("example", "peer"))
        grant_baseline(self.root, REVISION, self.pin, None, [], expires=EXPIRES.isoformat())
        result = json.loads(self._cli("register", str(self.document), "--no-placeholder", "--json"))
        self.assertTrue(result["ok"], result)
        self.assertEqual(arch_ratchet.load_registered_anchor(self.root, self.ledger.verified_events()),
                         (REVISION, self.pin["path"], self.pin["sha256"]))
        self.now += timedelta(minutes=1)

    def _write_source(self, lines: int, file: str = SOURCE) -> None:
        path = self.root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("pass\n" * lines, encoding="utf-8", newline="\n")

    def _line_limit(self, value: object) -> None:
        self.config.write_text(json.dumps({"arch": {"line_limit": value}}), encoding="utf-8")

    def _cli(self, *args: str, exit_code: int = 0) -> str:
        output = io.StringIO()
        with redirect_stdout(output):
            actual = arch.main([*args, "--root", str(self.root)])
        text = output.getvalue()
        self.assertEqual(actual, exit_code, text)
        return text

    def _check(self, *args: str, exit_code: int = 0) -> str:
        return self._cli("check", str(self.document), *args, exit_code=exit_code)

    def _grant(self, *, single_to: int | None = None) -> dict:
        scope = {"kind": "ratchet_headroom@1", "milestone": "M10A"}
        if single_to is not None:
            scope["single_grant"] = {"file": SOURCE, "to": single_to}
        return self.ledger.append("grant.recorded", ACTOR, OBJECT, {
            "object": {"kind": "arch", "id": OBJECT["id"], "revision": REVISION},
            "authorization": "operator@fixture:headroom", "reason": "fixture allocation",
            "expires_at": EXPIRES.isoformat(), "scope": scope,
        }, at=self.now.isoformat())

    def _allocate(self, grant: dict, *, to: int, limit: int = 400) -> dict:
        return self.ledger.append(RATCHET_ALLOCATED, ACTOR, OBJECT, {
            "file": SOURCE, "from": BASELINE_LINES, "to": to, "limit": limit,
            "grant_seq": grant["seq"], "milestone": "M10A",
        }, at=self.now.isoformat())

    def _reject_allocation(self, grant: dict, *, to: int, limit: int, cap: int) -> None:
        before = self.ledger.verified_events()
        with self.assertRaisesRegex(PayloadSchemaError, rf"allowed_to={cap}\b") as caught:
            self._allocate(grant, to=to, limit=limit)
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual(self.ledger.verified_events(), before)

    def _ratchet(self, *, limit: int = 400, now: datetime | None = None) -> list[tuple[str, str]]:
        findings = arch_ratchet.check_repository(self.root, REVISION, limit=limit, now=now or self.now)
        return [(finding["code"], finding["path"]) for finding in findings]

    def test_allocated_inside_headroom(self) -> None:
        self._write_source(455)
        self.assertEqual(self._ratchet(), GROWTH)

        self._write_source(BASELINE_LINES)
        grant = self._grant()
        allocation = self._allocate(grant, to=456)
        events = Ledger(self.root).verified_events()
        [replayed] = [event for event in events if event["type"] == RATCHET_ALLOCATED]
        self.assertEqual(replayed, allocation)
        payload = replayed["payload"]
        self.assertEqual((payload["file"], payload["from"], payload["to"], payload["grant_seq"]),
                         (SOURCE, BASELINE_LINES, 456, grant["seq"]))
        self.assertTrue(arch_ratchet.allocation_valid(events, payload, self.now))

        self._write_source(455)
        self.assertEqual(self._ratchet(), [])
        self._write_source(457)
        self.assertEqual(self._ratchet(), GROWTH)

    def test_over_half_requires_single_grant(self) -> None:
        default_grant = self._grant()
        self._reject_allocation(default_grant, to=651, limit=400, cap=650)
        self._allocate(default_grant, to=650)
        self._write_source(650)
        self.assertEqual(self._ratchet(), [])
        self._write_source(BASELINE_LINES)

        self._line_limit(421)
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        with self.assertRaises(PayloadSchemaError) as caught:
            self._allocate(default_grant, to=661, limit=422)
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

        self._reject_allocation(default_grant, to=661, limit=421, cap=660)
        self._allocate(default_grant, to=660, limit=421)
        self._write_source(660)
        self.assertEqual(self._ratchet(limit=421), [])
        self._write_source(661)
        self.assertEqual(self._ratchet(limit=421), GROWTH)

        self._write_source(BASELINE_LINES)
        self._allocate(self._grant(single_to=661), to=661, limit=421)
        self._write_source(661)
        self.assertEqual(self._ratchet(limit=421), [])

    def test_hundred_percent_is_hard_cap(self) -> None:
        self._reject_allocation(self._grant(single_to=851), to=851, limit=400, cap=850)
        self._allocate(self._grant(single_to=850), to=850)
        self._write_source(850)
        self.assertEqual(self._ratchet(), [])
        self._write_source(851)
        self.assertEqual(self._ratchet(), GROWTH)

    def test_expired_allocation_turns_red(self) -> None:
        grant = self._grant()
        allocation = self._allocate(grant, to=455)["payload"]
        self._write_source(455)
        self.assertEqual(self._ratchet(now=EXPIRES - timedelta(seconds=1)), [])
        self.assertEqual(self._ratchet(now=EXPIRES), GROWTH)
        after_expiry = EXPIRES + timedelta(seconds=1)
        self.assertEqual(self._ratchet(now=after_expiry), GROWTH)
        self.assertFalse(arch_ratchet.allocation_valid(self.ledger.verified_events(), allocation, after_expiry))

        self.now += timedelta(minutes=1)
        self.assertLess(self.now, EXPIRES)
        self.assertEqual(self._ratchet(), [])
        revoked = GrantCli(self.root, now=lambda: self.now).revoke(
            actor=ACTOR, capability_ref="operator@fixture:revoke", grant_id=str(grant["seq"]),
            reason="fixture revoke",
        )
        events = self.ledger.verified_events()
        self.assertEqual(events[-1], revoked)
        self.assertFalse(arch_ratchet.allocation_valid(events, allocation, self.now))
        self.assertEqual(self._ratchet(), GROWTH)

    def test_headroom_is_authoritative(self) -> None:
        self._line_limit(421)
        self._allocate(self._grant(), to=470, limit=421)
        (self.root / SOURCE).write_bytes(("pass\r\n" * 449 + "pass\u2028pass\rpass\r\n\n").encode("utf-8"))
        self._write_source(1, NEW_MODULE)
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        report = json.loads(self._cli("headroom", "--json"))
        self.assertEqual(report["arch.line_limit"], 421)
        measured = sorted(path.relative_to(self.root).as_posix() for path in (self.root / "src/codist").glob("*.py"))
        self.assertEqual([row["file"] for row in report["files"]], measured)
        for row in report["files"]:
            with self.subTest(file=row["file"]):
                text = (self.root / row["file"]).read_bytes().decode("utf-8")
                self.assertEqual(row["lines"], len(text.splitlines()))
        grown = next(row for row in report["files"] if row["file"] == SOURCE)
        self.assertEqual((grown["remaining"], grown["default_remaining"]), (17, 210))
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)

        payload = {"module": "new_module", "layer": "domain", "reason": "fixture provisional mapping"}
        verified_before = self.ledger.verified_events()
        with self.assertRaisesRegex(PayloadSchemaError, "unknown layer") as caught:
            self.ledger.append(ARCH_MODULE_PROVISIONAL, ACTOR, OBJECT, payload | {"layer": "invented"})
        self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
        self.assertEqual(self.ledger.verified_events(), verified_before)

        allowed = self.ledger.append(ARCH_MODULE_PROVISIONAL, ACTOR, OBJECT, payload)
        verified = self.ledger.verified_events()
        self.assertEqual([event for event in verified if event["type"] == ARCH_MODULE_PROVISIONAL], [allowed])
        self.assertEqual(allowed["payload"], payload)
        for module in ("example", "new_module"):
            with self.subTest(module=module):
                with self.assertRaisesRegex(PayloadSchemaError, "already has a registered layer") as caught:
                    changes = {"module": module, "layer": "cli"}
                    self.ledger.append(ARCH_MODULE_PROVISIONAL, ACTOR, OBJECT, payload | changes)
                self.assertEqual(caught.exception.code, "E_LEDGER_SCHEMA")
                self.assertEqual(self.ledger.verified_events(), verified)

    def test_line_limit_config_takes_effect(self) -> None:
        baseline_files = [self.root / arch_ratchet.WORKING_BASELINE, self.root / self.pin["path"]]
        before = [path.read_bytes() for path in baseline_files]
        default = json.loads(self._check("--json"))
        self.assertEqual((default["arch.line_limit"], default["findings"]), (400, []))
        self._write_source(451)
        previous = json.loads(self._check("--json", exit_code=2))
        self.assertEqual([(row["code"], row["path"]) for row in previous["findings"]], GROWTH)

        self._line_limit(600)
        self.assertIn("arch.line_limit: 600", self._check(exit_code=2).splitlines())
        configured = json.loads(self._check("--json", exit_code=2))
        self.assertEqual(configured["arch.line_limit"], 600)
        self.assertEqual(configured["findings"], previous["findings"])
        self.assertEqual(self._ratchet(limit=600), GROWTH)
        self._write_source(BASELINE_LINES)
        self.assertEqual(json.loads(self._check("--json"))["findings"], [])
        self.assertEqual([path.read_bytes() for path in baseline_files], before)

    def test_invalid_line_limit_rejected(self) -> None:
        for value in (-1, "400", 400.0, True, 389):
            with self.subTest(value=value):
                self._line_limit(value)
                refused = json.loads(self._check("--json", exit_code=2))
                self.assertNotIn("arch.line_limit", refused)
                [finding] = refused["findings"]
                self.assertEqual((finding["code"], finding["severity"], finding["path"]),
                                 ("E_CONFIG", "block", ".codist/agents.json"))
                self.assertIn("390 or more", finding["fix"])
        self.assertIn("fix:", self._check(exit_code=2))

        self._line_limit(390)
        allowed = json.loads(self._check("--json"))
        self.assertEqual((allowed["arch.line_limit"], allowed["findings"]), (390, []))
        self.config.write_text("{}", encoding="utf-8")
        default = json.loads(self._check("--json"))
        self.assertEqual((default["arch.line_limit"], default["findings"]), (400, []))
