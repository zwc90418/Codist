"""DRW-0049/T02: exercise the CLI and ledger against real project inputs."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from codist import agents_config, arch_headroom, arch_review, ledger_core, ratchet_inputs
from codist.canonical import canonical_bytes
from codist.ledger_shapes import RATCHET_MEASURED_FROM
from codist.ledger_store import Ledger, uuid7
from tests.support import ROOT
from tests.test_arch_ratchet_anchor import candidate, grant as grant_baseline, marker, pin_baseline
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry
from tests.test_m10_ratchet_engine import ACTOR, EVENT, GROWTH, SOURCE

AT = datetime.fromisoformat("2026-11-30T09:00:00+08:00")
OBJECT = {"kind": "arch", "id": "ARCH-0001", "rev": 1}


class Config(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        write_prd_registry(self.root)
        block = deepcopy(SAMPLE)
        block["modules"].append(dict(block["modules"][0], id="example"))
        self.document = write_arch(self.root, block)
        self.ledger = Ledger(self.root)
        self.source(400)

    def source(self, lines: int) -> None:
        (self.root / SOURCE).write_text("pass\n" * lines, encoding="utf-8")

    def config(self, section: object) -> None:
        path = agents_config.project_path(self.root)
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"arch": section}), encoding="utf-8")

    def baseline(self, lines: int) -> dict:
        return pin_baseline(self.root, 23, {SOURCE: {"owner": "fixture", "lines": lines}})

    def register_baseline(self, pin: dict) -> None:
        self.document = candidate(self.root, 23, marker(pin), modules=("example",))
        grant_baseline(self.root, 23, pin, None, [], expires=(AT + timedelta(days=36_500)).isoformat())
        result = self.run_arch("register", "--no-placeholder", "--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])

    def check(self, *flags: str) -> subprocess.CompletedProcess[str]:
        return self.run_arch("check", *flags)

    def run_arch(self, command: str, *flags: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "codist.arch", command, str(self.document),
             "--root", str(self.root), *flags], encoding="utf-8", capture_output=True, timeout=20,
            env=dict(os.environ, PYTHONPATH=str(ROOT / "src")),
        )

    def grant(self, *, single: bool = False) -> dict:
        scope = {"kind": "ratchet_headroom@1", "milestone": "M10A"}
        expires = AT + timedelta(days=36_500)
        if single:
            scope["single_grant"] = {"file": SOURCE, "to": 601}
            expires = AT + timedelta(hours=1)
        return self.ledger.append("grant.recorded", ACTOR, OBJECT, {
            "object": {"kind": "arch", "id": "ARCH-0001", "revision": 1},
            "authorization": "operator@fixture:grant", "reason": "fixture",
            "expires_at": expires.isoformat(), "scope": scope,
        }, at=AT.isoformat())

    def payload(self, grant: dict, *, start: int = 400, to: int, limit: int) -> dict:
        return {"file": SOURCE, "from": start, "to": to, "limit": limit, "grant_seq": grant["seq"],
                "milestone": "M10A"}

    def allocation(self, grant: dict, *, start: int = 400, to: int, limit: int, at: datetime = AT) -> dict:
        return self.ledger.append(EVENT, ACTOR, OBJECT, self.payload(grant, start=start, to=to, limit=limit),
                                  at=at.isoformat())

    def test_parser_checks_shape_and_preserves_deep_validator_error(self) -> None:
        self.assertEqual(agents_config.parse('{"arch":{"line_limit":"400"}}')["arch"], {"line_limit": "400"})
        for raw, expected_code in (
            ('{"arch":null}', "E_TYPE_MISMATCH"),
            ('{"arch":[]}', "E_TYPE_MISMATCH"),
            ('{"other":{}}', "E_FIELD_OUT_OF_RANGE"),
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(agents_config.ConfigError) as raised:
                    agents_config.parse(raw)
                self.assertEqual(raised.exception.code, expected_code)
        error = ValueError("sentinel")

        def reject(section: dict) -> None:
            self.assertEqual(section, {"line_limit": 400})
            raise error

        with self.assertRaises(ValueError) as raised:
            agents_config.parse('{"arch":{"line_limit":400}}', validate_arch=reject)
        self.assertIs(raised.exception, error)

    def test_domain_resolver_enforces_explicit_floor_and_provides_fix(self) -> None:
        self.assertEqual(arch_review.resolve_line_limit({}, non_exempt_max=450), 400)
        self.assertEqual(arch_review.resolve_line_limit({"line_limit": 450}, non_exempt_max=450), 450)
        for value in (True, -1, "450", 450.0, 449):
            with self.subTest(value=value), self.assertRaises(arch_review.LineLimitError) as raised:
                arch_review.resolve_line_limit({"line_limit": value}, non_exempt_max=450)
            self.assertIn("450 or more", raised.exception.fix)
        for section in (None, [], {"extra": 1}):
            with self.subTest(section=section), self.assertRaises(arch_review.LineLimitError) as raised:
                arch_review.resolve_line_limit(section)
            self.assertIn("omit arch", raised.exception.fix)

    def test_configured_limit_applies_to_growth_without_recalculating_the_baseline(self) -> None:
        self.source(450)
        self.register_baseline(self.baseline(450))
        baseline = self.root / "arch/ratchet.json"
        original = baseline.read_bytes()
        self.config({"line_limit": 600})
        self.allocation(self.grant(), start=450, to=651, limit=600)
        self.source(651)
        text_result = self.check()
        self.assertEqual(text_result.returncode, 0, text_result.stdout + text_result.stderr)
        self.assertIn("arch.line_limit: 600", text_result.stdout)
        result = self.check("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report["arch.line_limit"], report["findings"]), (600, []))
        agents_config.project_path(self.root).unlink()
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["arch.line_limit"], 400)
        self.assertEqual([item["code"] for item in report["findings"]], [GROWTH])
        self.assertEqual(baseline.read_bytes(), original)

    def test_unregistered_working_baseline_cannot_exempt_growth_at_default_limit(self) -> None:
        self.assertFalse(agents_config.project_path(self.root).exists())
        self.assertEqual(self.ledger.verified_events(), [])
        result = self.check("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

        self.source(450)
        working = self.root / "arch/ratchet.json"
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["arch.line_limit"], 400)
        self.assertEqual([(item["code"], item["path"]) for item in report["findings"]],
                         [("E_ARCH_RATCHET_NEW", f"/ratchet/{SOURCE}")])

        working.parent.mkdir()
        working.write_text(json.dumps({SOURCE: {"owner": "x", "lines": 450}}), encoding="utf-8")
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["findings"], report["findings"])

    def test_only_a_registered_baseline_exempts_historical_lines(self) -> None:
        self.source(450)
        working = self.root / "arch/ratchet.json"
        working.parent.mkdir()
        working.write_text(json.dumps({SOURCE: {"owner": "x", "lines": 450}}), encoding="utf-8")
        self.config({"line_limit": 400})
        self.assertEqual(self.ledger.verified_events(), [])
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        [finding] = json.loads(result.stdout)["findings"]
        self.assertEqual(finding["code"], "E_CONFIG")
        self.assertIn("450 or more", finding["fix"])

        self.register_baseline(pin_baseline(self.root, 23, json.loads(working.read_bytes())))
        self.assertTrue(self.ledger.rotate())
        self.assertFalse(any(event["type"] == EVENT for event in self.ledger.verified_events()))
        for configured in (True, False):
            with self.subTest(configured=configured):
                if not configured:
                    agents_config.project_path(self.root).unlink()
                result = self.check("--json")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual((report["arch.line_limit"], report["findings"]), (400, []))

    def test_limit_refuses_drift_in_working_baseline_or_snapshots(self) -> None:
        self.source(450)
        pin = self.baseline(450)
        self.register_baseline(pin)
        self.config({"line_limit": 400})
        for relative in ("arch/ratchet.json", pin["path"], "arch/ARCH-0001.rev23.md"):
            with self.subTest(path=relative):
                path = self.root / relative
                original = path.read_bytes()
                path.write_bytes(original + b"\n")
                try:
                    with self.assertRaisesRegex(ValueError, "sha256"):
                        ratchet_inputs.effective_line_limit(self.root)
                finally:
                    path.write_bytes(original)

    def test_placeholder_only_appends_a_block_to_runtime_growth_check(self) -> None:
        self.source(450)
        self.register_baseline(self.baseline(450))
        self.config({"line_limit": 600})
        self.allocation(self.grant(), start=450, to=651, limit=600)
        for measured in (451, 651):
            with self.subTest(measured=measured):
                self.source(measured)
                normal = self.check("--json")
                gated = self.check("--json", "--placeholder")
                self.assertEqual(normal.returncode, 0, normal.stdout + normal.stderr)
                self.assertEqual(gated.returncode, 2, gated.stdout + gated.stderr)
                normal_report, gated_report = json.loads(normal.stdout), json.loads(gated.stdout)
                self.assertEqual(normal_report["findings"], [])
                [finding] = gated_report.pop("findings")
                self.assertEqual((finding["code"], finding["severity"]), ("E_PLACEHOLDER_MISSING", "block"))
                normal_report.pop("findings")
                self.assertEqual(gated_report, normal_report)
                self.assertEqual(gated_report["arch.line_limit"], 600)
        self.source(652)
        normal = self.check("--json")
        gated = self.check("--json", "--placeholder")
        self.assertEqual((normal.returncode, gated.returncode), (2, 2))
        [growth] = json.loads(normal.stdout)["findings"]
        self.assertEqual(growth["code"], GROWTH)
        growth_with_gate, placeholder = json.loads(gated.stdout)["findings"]
        self.assertEqual(growth_with_gate, growth)
        self.assertEqual(placeholder["code"], "E_PLACEHOLDER_MISSING")

    def test_invalid_limits_refuse_startup_with_fix(self) -> None:
        for value in (-1, "400", 400.0, True, 399):
            with self.subTest(value=value):
                self.config({"line_limit": value})
                result = self.check("--json")
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                report = json.loads(result.stdout)
                self.assertNotIn("arch.line_limit", report)
                [finding] = report["findings"]
                self.assertEqual(finding["code"], "E_CONFIG")
                self.assertIn("400 or more", finding["fix"])
        text_result = self.check()
        self.assertEqual(text_result.returncode, 2)
        self.assertIn("E_CONFIG", text_result.stdout)
        self.assertIn("fix:", text_result.stdout)

    def test_default_and_configured_limit_keep_fixed_threshold_and_require_allocation(self) -> None:
        result = self.check("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["arch.line_limit"], 400)
        self.config({"line_limit": 600})
        self.source(550)
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual([finding["code"] for finding in json.loads(result.stdout)["findings"]],
                         ["E_ARCH_RATCHET_NEW"])
        self.source(400)
        self.allocation(self.grant(), to=550, limit=600)
        self.source(550)
        result = self.check("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_appending_with_limit_different_from_configuration_is_rejected(self) -> None:
        self.config({"line_limit": 400})
        grant = self.grant()
        before = self.ledger.path.read_bytes()
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, r"(?=.*401)(?=.*400)"):
            self.allocation(grant, to=405, limit=401)
        self.assertEqual(self.ledger.path.read_bytes(), before)

    def test_startup_rejected_399_cannot_approve_headroom(self) -> None:
        self.config({"line_limit": 399})
        grant = self.grant()
        before = self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        [finding] = json.loads(result.stdout)["findings"]
        self.assertEqual(finding["code"], "E_CONFIG")
        self.assertIn(">= 400", finding["message"])
        with self.assertRaisesRegex(ledger_core.PayloadSchemaError, ">= 400"):
            self.allocation(grant, to=405, limit=399)
        self.assertEqual((self.ledger.path.read_bytes(), self.ledger.head_path.read_bytes()), before)
        self.assertEqual(self.ledger.verified_events(), [grant])
        self.config({"line_limit": 500})
        self.source(405)
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual([item["code"] for item in json.loads(result.stdout)["findings"]], ["E_ARCH_RATCHET_NEW"])

    def test_over_cap_old_allocation_stays_red_after_config_raise(self) -> None:
        grant = self.grant()
        old = grant | {"seq": 2, "event_id": uuid7(), "type": EVENT, "prev_hash": grant["hash"],
                       "payload": self.payload(grant, to=601, limit=400) | {RATCHET_MEASURED_FROM: 400}}
        old["hash"] = ledger_core.envelope_hash(old)
        with self.ledger.path.open("ab") as handle:
            handle.write(canonical_bytes(old) + b"\n")
        self.assertEqual(self.ledger.verified_events()[-1], old)
        self.source(401)
        self.register_baseline(self.baseline(401))
        self.source(601)
        self.config({"line_limit": 401})
        result = self.check("--json")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["arch.line_limit"], 401)
        [finding] = report["findings"]
        self.assertEqual(finding["code"], GROWTH)
        self.assertIn("allowed_to=600", finding["message"])

    def test_expired_predecessor_does_not_spend_single_grant(self) -> None:
        grant = self.grant(single=True)
        expires = datetime.fromisoformat(grant["payload"]["expires_at"])
        expired = self.allocation(grant, to=601, limit=400, at=expires + timedelta(minutes=1))
        self.assertIsNone(ledger_core.first_ratchet_allocation(self.ledger.verified_events(), grant))
        self.assertIsNone(ledger_core.first_ratchet_allocation([expired | {"at": expires.isoformat()}], grant))
        valid = self.allocation(grant, to=601, limit=400, at=expires - timedelta(minutes=1))
        events = self.ledger.verified_events()
        self.assertEqual([event["seq"] for event in (grant, expired, valid)], [1, 2, 3])
        self.assertEqual(ledger_core.first_ratchet_allocation(events, grant), valid)
        self.assertEqual(arch_headroom.pick_allocation(events, SOURCE, expires - timedelta(seconds=1))["to"], 601)
        self.assertIsNone(arch_headroom.pick_allocation(events, SOURCE, expires + timedelta(minutes=1)))

    def test_real_pre_switch_approvals_keep_their_effective_limit(self) -> None:
        limit = ratchet_inputs.effective_line_limit(ROOT)
        explicit_limit = max(limit + 1, *(len(path.read_text(encoding="utf-8").splitlines())
                                          for path in ratchet_inputs.source_paths(ROOT)))
        self.config({"line_limit": explicit_limit})
        with patch.object(ratchet_inputs, "project_path", return_value=agents_config.project_path(self.root)):
            self.assertEqual(ratchet_inputs.effective_line_limit(ROOT), explicit_limit)
        events = Ledger(ROOT).verified_events()
        indexed = {event["seq"]: event for event in events}
        approvals = [event for event in events if event["type"] == EVENT and 1418 <= event["seq"] <= 1427]
        self.assertEqual((len(approvals), limit), (8, 400))
        for event in approvals:
            payload = event["payload"]
            grant = indexed[payload["grant_seq"]]
            with self.subTest(seq=event["seq"]):
                self.assertEqual(payload["limit"], limit)
                self.assertIsNone(ledger_core.ratchet_approval_error(event, grant))
                replay_at = datetime.fromisoformat(event["at"])
                expected = {key: value for key, value in payload.items() if key != RATCHET_MEASURED_FROM}
                for effective in sorted({limit, explicit_limit}):
                    self.assertEqual(arch_headroom.pick_allocation(events[:event["seq"]], payload["file"], replay_at,
                                                                  limit=effective, measured=payload["from"]), expected)
