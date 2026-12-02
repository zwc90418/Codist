"""ARCH ratchet receipts with verified events in isolated repositories."""

from __future__ import annotations

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from threading import Barrier, Event
from unittest.mock import patch

from codist import arch_impact, arch_ratchet, arch_register, arch_schema, arch_snapshot, ratchet_inputs
from codist.canonical import canonical_bytes, sha256_hex
from codist.ledger_store import Ledger
from tests.design_chain_support import write_impact
from tests.test_arch_register import SAMPLE, write_arch, write_prd_registry

NOW = datetime.fromisoformat("2026-11-20T12:00:00+08:00")
EXPIRY = "2026-11-21T00:00:00+08:00"
SOURCE = "src/codist/sibling.py"
WORKING = "arch/ratchet.json"
WARNING_ROWS = (
    ("arch_register", 470, 477, 493), ("arch_schema", 482, 489, 489),
    ("drawing_arch_pin", 723, 723, 727), ("drawing_codes", 768, 808, 808),
    ("milestones", 947, 948, 948),
)


def allowance(lines: int, cap: int | None = None, reference: str = "operator@fixture:legacy") -> dict:
    row = {"owner": "supervisor", "lines": lines}
    if cap is not None:
        row["approval"] = {"by": "operator", "at": NOW.isoformat(), "capability_ref": reference, "lines": cap}
    return row


def marker(pin: dict) -> str:
    return f"<!-- codist-ratchet-baseline@1 path={pin['path']} sha256={pin['sha256']} -->"


def put(root: Path, relative: str, raw: bytes) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def candidate(root: Path, revision: int, prose: str = "", *, name: str = "candidate.md",
              modules: tuple[str, ...] = ("sibling",), rollback_of: int | None = None) -> Path:
    block = dict(SAMPLE, revision=revision, modules=[*SAMPLE["modules"], *(
        dict(id=module, component="core", layer="domain", status="existing")
        for module in modules if module != "arch_schema"
    )])
    if rollback_of is not None:
        block["rollback_of"] = rollback_of
    path = write_arch(root, block)
    return put(root, name, prose.encode() + b"\n" + path.read_bytes())


def pin_baseline(root: Path, revision: int, baseline: dict) -> dict:
    raw = canonical_bytes(baseline)
    path = f"arch/ratchet-baselines/ARCH-0001.rev{revision}.json"
    put(root, path, raw)
    put(root, WORKING, raw)
    return {"path": path, "sha256": sha256_hex(raw)}


def grant(root: Path, revision: int, pin: dict, parent: dict | None, changes: list, *,
          expires: str = EXPIRY, canonical: bool = True, **overrides) -> dict:
    document = {"kind": "ratchet_baseline", "format": 1, **pin,
                "parent_sha256": parent["sha256"] if parent else None, "changes": changes, **overrides}
    payload = {
        "object": {"kind": "arch", "id": "ARCH-0001", "revision": revision},
        "reason": canonical_bytes(document).decode() if canonical else json.dumps(document),
        "expires_at": expires,
        "authorization": "operator@fixture:ratchet",
    }
    event, created = Ledger(root).record_grant(payload, actor={"role": "supervisor", "id": "fixture"})
    assert created
    return event


def register(root: Path, path: Path) -> dict:
    return arch_register.register_file(path, root, require_review_record=False)


class ArchRatchetAnchorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(patch.object(arch_ratchet.clock, "utc_now", return_value=NOW))

    def prepare(self, root: Path) -> None:
        write_prd_registry(root)
        put(root, SOURCE, b"pass\n" * 400)
        result = register(root, candidate(root, 22))
        self.assertTrue(result["ok"], result)

    def bootstrap(self, root: Path, baseline: dict | None = None) -> tuple[dict, Path, dict]:
        pin = pin_baseline(root, 23, baseline or {})
        path = candidate(root, 23, marker(pin))
        grant(root, 23, pin, None, [])
        result = register(root, path)
        self.assertTrue(result["ok"], result)
        return pin, path, result

    def assert_refused(self, root: Path, path: Path, code: str, *, revision: int = 24,
                       finding_path: str | None = None) -> None:
        before = Ledger(root).verified_events()
        snapshot = root / f"arch/ARCH-0001.rev{revision}.md"
        prior_snapshot = snapshot.read_bytes() if snapshot.exists() else None
        check = arch_register.check_report(path, root)
        result = register(root, path)
        self.assertFalse(result["ok"], result)
        for report in (check, result):
            self.assertTrue(any(item["code"] == code and (finding_path is None or item["path"] == finding_path)
                                for item in report["findings"]), report)
        self.assertEqual(Ledger(root).verified_events(), before)
        self.assertEqual(snapshot.read_bytes() if snapshot.exists() else None, prior_snapshot)

    def test_bootstrap_preserves_the_four_legacy_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            modules = tuple(name for name, *_ in WARNING_ROWS)
            baseline = {f"src/codist/{name}.py": allowance(base, cap) for name, base, _, cap in WARNING_ROWS}
            baseline.update({f"src/codist/frozen_{index}.py": allowance(401) for index in range(41)})
            self.assertEqual(len(baseline), 46)
            self.assertEqual(sum("approval" in row for row in baseline.values()), 5)
            pin = pin_baseline(root, 23, baseline)
            legacy = candidate(root, 22, name="legacy.md", modules=modules)
            draft = candidate(root, 23, marker(pin), modules=modules)
            for name in modules:
                put(root, f"src/codist/{name}.py", b"pass\n" * 400)
            legacy_result = register(root, legacy)
            self.assertTrue(legacy_result["ok"], legacy_result)
            self.assertEqual(legacy_result["warnings"], [])
            for name, _, actual, _ in WARNING_ROWS:
                put(root, f"src/codist/{name}.py", b"pass\n" * actual)
            unanchored = arch_register.check_report(legacy, root)
            self.assertEqual([(row["code"], row["path"]) for row in unanchored["findings"]], [
                ("E_ARCH_RATCHET_NEW", f"/ratchet/src/codist/{name}.py") for name in sorted(modules)
            ])
            self.assertEqual(unanchored["warnings"], [])
            self.assert_refused(root, draft, "E_ARCH_RATCHET_GROWTH", revision=23, finding_path="/ratchet/grant")
            grant(root, 23, pin, None, [])
            result = register(root, draft)
            self.assertTrue(result["ok"], result)
            expected = [{"code": "W_ARCH_RATCHET_APPROVED", "severity": "warn",
                         "path": f"/ratchet/src/codist/{name}.py",
                         "message": f"src/codist/{name}.py 从 {base} 增到 {actual}，审批上限 {cap}。复核审批依据与行数上限"}
                        for name, base, actual, cap in WARNING_ROWS if actual > base]
            self.assertEqual(len(expected), 4)
            for report in (result, arch_register.check_report(draft, root)):
                self.assertEqual(report["findings"], [])
                self.assertEqual([row for row in report["warnings"] if row["code"] == "W_ARCH_RATCHET_APPROVED"], expected)
            self.assertEqual(arch_ratchet.load_registered_anchor(root, Ledger(root).verified_events()),
                             (23, pin["path"], pin["sha256"]))
            self.assertTrue(arch_register.rebuild_file(root, dry_run=True)["ok"])
            self.assertEqual(arch_schema.SCHEMA, "codist/arch@4")

    def test_capability_ref_is_not_an_authorization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            put(root, SOURCE, b"pass\n" * 401)
            child = pin_baseline(root, 24, {SOURCE: allowance(401, 401, "grant.recorded#999")})
            path = candidate(root, 24, marker(child))
            self.assert_refused(root, path, "E_ARCH_RATCHET_GROWTH", finding_path="/ratchet/grant")
            grant(root, 24, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            result = register(root, path)
            self.assertTrue(result["ok"], result)

    def test_workspace_edits_cannot_raise_the_400_line_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            put(root, SOURCE, b"pass\n" * 401)
            unregistered = pin_baseline(root, 24, {SOURCE: allowance(401)})
            self.assert_refused(root, candidate(root, 24, marker(parent)), "E_ARCH_RATCHET")
            self.assert_refused(root, candidate(root, 24, marker(unregistered)), "E_ARCH_RATCHET_GROWTH")
            (root / parent["path"]).unlink()
            self.assert_refused(root, candidate(root, 24, marker(unregistered)), "E_ARCH_RATCHET")
            put(root, parent["path"], (root / unregistered["path"]).read_bytes())
            self.assert_refused(root, candidate(root, 24, marker(unregistered)), "E_ARCH_RATCHET")
            self.assertFalse(arch_register.rebuild_file(root, dry_run=True)["ok"])

    def test_rebuild_reports_orphan_baseline_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            self.bootstrap(root)
            orphan = root / "arch/ratchet-baselines/ARCH-0001.rev24.json"
            orphan.write_bytes(b"{}")
            report = arch_register.rebuild_file(root, dry_run=True)
            self.assertTrue(report["ok"], report)
            self.assertEqual(report["registry"]["orphans"], ["ratchet-baselines/ARCH-0001.rev24.json"])
            self.assertEqual(orphan.read_bytes(), b"{}")
            self.assertFalse((root / "arch/REGISTRY.json").exists())

    def test_growth_grant_rejects_wrong_identity_hash_expiry_and_changes(self) -> None:
        cases = ("revision", "path", "hash", "parent", "expired", "wrong-changes", "duplicate-changes",
                 "noncanonical", "revoked")
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.prepare(root)
                parent, _, _ = self.bootstrap(root, {SOURCE: allowance(401)})
                put(root, SOURCE, b"pass\n" * 402)
                child = pin_baseline(root, 24, {SOURCE: allowance(402)})
                changes = [{"path": SOURCE, "from": 401, "to": 402}]
                overrides = {"path": {"path": parent["path"]}, "hash": {"sha256": "a" * 64},
                             "parent": {"parent_sha256": "b" * 64}}
                grant_event = grant(root, 26 if case == "revision" else 24, child, parent,
                                    [] if case == "wrong-changes" else changes * (1 + (case == "duplicate-changes")),
                                    expires=NOW.isoformat() if case == "expired" else EXPIRY,
                                    canonical=case != "noncanonical", **overrides.get(case, {}))
                if case == "revoked":
                    Ledger(root).append("grant.revoked", {"role": "supervisor", "id": "fixture"},
                                        {"kind": "arch", "id": "ARCH-0001", "rev": 24},
                                        {"grant_id": f"grant.recorded#{grant_event['seq']}",
                                         "reason": "test revocation", "capability_ref": "operator@fixture:revoke"})
                self.assert_refused(root, candidate(root, 24, marker(child)), "E_ARCH_RATCHET_GROWTH")

    def test_authorized_growth_stops_at_its_new_ceiling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            put(root, SOURCE, b"pass\n" * 401)
            child = pin_baseline(root, 24, {SOURCE: allowance(401)})
            grant(root, 24, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            path = candidate(root, 24, marker(child))
            self.assertEqual(arch_register.check_report(path, root)["findings"], [])
            self.assertTrue(register(root, path)["ok"])
            seq = len(Ledger(root).verified_events()) + 1
            grown = pin_baseline(root, 25, {SOURCE: allowance(401, 402, f"grant.recorded#{seq}")})
            grant(root, 25, grown, child, [{"path": SOURCE, "from": 401, "to": 402}])
            path = candidate(root, 25, marker(grown))
            put(root, SOURCE, b"pass\n" * 403)
            self.assert_refused(root, path, "E_ARCH_RATCHET_GROWTH", revision=25)
            put(root, SOURCE, b"pass\n" * 402)
            result = register(root, path)
            self.assertTrue(result["ok"], result)
            self.assertIn("W_ARCH_RATCHET_APPROVED", {item["code"] for item in result["warnings"]})

    def test_changed_bytes_with_same_ceiling_require_a_grant_to_repin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root, {SOURCE: allowance(401)})
            put(root, SOURCE, b"pass\n" * 401)
            child = pin_baseline(root, 24, {SOURCE: dict(allowance(401), owner="operator")})
            self.assertNotEqual(parent["sha256"], child["sha256"])
            path = candidate(root, 24, marker(child))
            self.assert_refused(root, path, "E_ARCH_RATCHET_GROWTH", finding_path="/ratchet/grant")
            grant(root, 24, child, parent, [])
            result = register(root, path)
            self.assertTrue(result["ok"], result)

    def test_marker_must_be_unique_in_prose_and_use_a_fixed_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            legacy_marker = candidate(root, 23)
            self.assert_refused(root, legacy_marker, "E_ARCH_RATCHET", revision=23)
            parent, _, _ = self.bootstrap(root)
            good = marker(parent)
            bad_prose = ("", good + "\n" + good, f"~~~text\n{good}\n~~~",
                         marker(dict(parent, path="../ARCH-0001.rev24.json")),
                         marker(dict(parent, path="outside/ARCH-0001.rev24.json")),
                         marker(dict(parent, sha256="A" * 64)),
                         marker(dict(parent, path="arch/ratchet-baselines/ARCH-0001.rev24.json")))
            for prose in bad_prose:
                with self.subTest(prose=prose):
                    self.assert_refused(root, candidate(root, 24, prose), "E_ARCH_RATCHET")
            with self.assertRaises(ValueError):
                ratchet_inputs.checked_path(root, "../outside.txt")

    def test_replay_is_byte_exact_and_does_not_reauthorize(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            _, path, first = self.bootstrap(root)
            snapshot = root / first["snapshot"]["path"]
            before = snapshot.read_bytes()
            with patch.object(arch_ratchet.clock, "utc_now", return_value=datetime.fromisoformat(EXPIRY)):
                replay = register(root, path)
            self.assertTrue(replay["ok"] and replay["already"], replay)
            self.assertEqual(replay["event_seq"], first["event_seq"])
            self.assertEqual(snapshot.read_bytes(), before)
            path.write_bytes(path.read_bytes() + b"\nChanged prose.\n")
            self.assert_refused(root, path, "E_ARCH_REVISION_REWRITTEN", revision=23)
            snapshot.write_bytes(before.replace(b"codist-ratchet-baseline", b"removed-ratchet-baseline"))
            path.write_bytes(before)
            self.assert_refused(root, path, "E_ARCH_SNAPSHOT_HASH", revision=23)

    def test_snapshot_with_verified_hash_cannot_omit_the_marker_after_bootstrap_revision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            path = candidate(root, 23)
            text = path.read_bytes().decode()
            block, _ = arch_schema.parse(text)
            ledger = Ledger(root)
            legacy = ledger.verified_events()[-1]["payload"]
            snapshot = arch_snapshot.write_snapshot(root, "ARCH-0001", 23, text)
            ledger.append("arch.registered", {"role": "validator", "id": "fixture"},
                          {"kind": "arch", "id": "ARCH-0001", "rev": 23},
                          dict(legacy, revision=23, snapshot=snapshot, arch_hash=arch_schema.content_digest(block)))
            self.assert_refused(root, path, "E_ARCH_RATCHET", revision=23)
            rebuilt = arch_register.rebuild_file(root, dry_run=True)
            self.assertFalse(rebuilt["ok"], rebuilt)
            self.assertEqual(rebuilt["findings"][0]["path"], "/ratchet/marker")

    def test_grant_for_previous_parent_is_stale_even_if_ceiling_is_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            child = pin_baseline(root, 25, {SOURCE: allowance(401)})
            grant(root, 25, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            repin = pin_baseline(root, 24, {})
            grant(root, 24, repin, parent, [])
            self.assertTrue(register(root, candidate(root, 24, marker(repin)))["ok"])
            put(root, WORKING, (root / child["path"]).read_bytes())
            self.assert_refused(root, candidate(root, 25, marker(child)), "E_ARCH_RATCHET_GROWTH", revision=25)

    def test_registered_baseline_survives_grant_expiry_and_revocation(self) -> None:
        for ended_by in ("expiry", "grant_id", "capability_ref", "cause_seq"):
            with self.subTest(ended_by=ended_by), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.prepare(root)
                ledger = Ledger(root)
                sequence = ledger.verified_events()[-1]["seq"] + 1
                reference = f"grant.recorded#{sequence}"
                put(root, SOURCE, b"pass\n" * 402)
                pin, bootstrap_path, _ = self.bootstrap(root, {SOURCE: allowance(401, 402, reference)})
                reuse_path = candidate(root, 24, marker(pin), name="reuse.md")
                active = arch_register.check_report(reuse_path, root)
                self.assertEqual(active["findings"], [])
                self.assertEqual([item["code"] for item in active["warnings"]], ["W_ARCH_RATCHET_APPROVED"])
                registered = register(root, reuse_path)
                self.assertTrue(registered["ok"], registered)
                self.assertEqual(registered["warnings"], active["warnings"])
                followup = candidate(root, 25, marker(pin), name="followup.md")
                if ended_by != "expiry":
                    payload = {"grant_id": "other", "reason": "test revocation",
                               "capability_ref": "operator@fixture:revoke"}
                    if ended_by != "cause_seq":
                        payload[ended_by] = reference
                    ledger.append("grant.revoked", {"role": "supervisor", "id": "fixture"},
                                  {"kind": "arch", "id": "ARCH-0001", "rev": 23}, payload,
                                  cause_seq=sequence if ended_by == "cause_seq" else None)
                instant = datetime.fromisoformat(EXPIRY) if ended_by == "expiry" else NOW
                with patch.object(arch_ratchet.clock, "utc_now", return_value=instant):
                    for revision, path in ((23, bootstrap_path), (24, reuse_path), (25, followup)):
                        with self.subTest(revision=revision):
                            report = arch_register.check_report(path, root)
                            self.assertEqual(report["findings"], [])
                            self.assertEqual(report["warnings"], active["warnings"])
                            result = register(root, path)
                            self.assertTrue(result["ok"], result)
                            self.assertEqual(result["already"], revision < 25)
                            self.assertEqual(result["warnings"], active["warnings"])

    def test_registration_discards_warning_after_grant_revoked_between_checks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            ledger = Ledger(root)
            parent, _, _ = self.bootstrap(root)
            put(root, SOURCE, b"pass\n" * 401)
            child = pin_baseline(root, 24, {SOURCE: allowance(401)})
            recorded = grant(root, 24, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            path = candidate(root, 24, marker(child))
            load_text = arch_register.load_text

            def revoke_after_preflight(*args, **kwargs):
                block, findings = load_text(*args, **kwargs)
                self.assertIsNotNone(block)
                self.assertEqual(findings, [])
                ledger.append("grant.revoked", {"role": "supervisor", "id": "fixture"},
                              {"kind": "arch", "id": "ARCH-0001", "rev": 24},
                              {"grant_id": f"grant.recorded#{recorded['seq']}", "reason": "fixture",
                               "capability_ref": "operator@fixture:revoke"})
                return block, findings

            before = ledger.verified_events()
            with patch.object(arch_register, "load_text", side_effect=revoke_after_preflight):
                result = register(root, path)
            self.assertFalse(result["ok"], result)
            self.assertEqual([item["code"] for item in result["findings"]], ["E_ARCH_RATCHET_GROWTH"])
            self.assertEqual(result["warnings"], [])
            after = ledger.verified_events()
            self.assertEqual(after[:-1], before)
            self.assertEqual(after[-1]["type"], "grant.revoked")
            self.assertFalse((root / arch_snapshot.snapshot_rel("ARCH-0001", 24)).exists())

    def test_registration_discards_preflight_warning_when_new_grant_expires(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            put(root, SOURCE, b"pass\n" * 402)
            child = pin_baseline(root, 24, {SOURCE: allowance(401, 402)})
            grant(root, 24, child, parent, [{"path": SOURCE, "from": None, "to": 402}])
            path = candidate(root, 24, marker(child))
            before = Ledger(root).verified_events()
            load_text = arch_register.load_text

            def expire_after_preflight(*args, **kwargs):
                block, findings = load_text(*args, **kwargs)
                self.assertIsNotNone(block)
                self.assertEqual([item["code"] for item in findings], ["W_ARCH_RATCHET_APPROVED"])
                clock.return_value = datetime.fromisoformat(EXPIRY)
                return block, findings

            with (patch.object(arch_ratchet.clock, "utc_now", return_value=NOW) as clock,
                  patch.object(arch_register, "load_text", side_effect=expire_after_preflight)):
                result = register(root, path)
            self.assertFalse(result["ok"], result)
            self.assertEqual([item["code"] for item in result["findings"]], ["E_ARCH_RATCHET_GROWTH"])
            self.assertEqual(result["warnings"], [])
            self.assertEqual(Ledger(root).verified_events(), before)
            self.assertFalse((root / arch_snapshot.snapshot_rel("ARCH-0001", 24)).exists())

    def test_rollback_requires_current_grant_and_preserves_historical_approval(self) -> None:
        for ref_kind, invalid in (("operator", None), ("grant", None), ("grant", "parent"), ("grant", "target"),
                                  ("grant", "changes")):
            with self.subTest(ref_kind=ref_kind, invalid=invalid), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.prepare(root)
                sequence = Ledger(root).verified_events()[-1]["seq"] + 1
                reference = f"grant.recorded#{sequence}" if ref_kind == "grant" else "operator@fixture:legacy"
                historical = {SOURCE: allowance(401, 402, reference)}
                target, _, _ = self.bootstrap(root, historical)
                parent = pin_baseline(root, 24, {SOURCE: allowance(403)})
                grant(root, 24, parent, target, [{"path": SOURCE, "from": 402, "to": 403}])
                parent_path = candidate(root, 24, marker(parent), name="parent.md")
                advanced = register(root, parent_path)
                self.assertTrue(advanced["ok"], advanced)
                put(root, WORKING, (root / target["path"]).read_bytes())
                put(root, SOURCE, b"pass\n" * 402)
                path = candidate(root, 25, marker(target), rollback_of=23)
                previous, _ = arch_schema.parse(parent_path.read_text(encoding="utf-8"))
                restored, _ = arch_schema.parse(path.read_text(encoding="utf-8"))
                write_impact(root, prd_rev=SAMPLE["prd"]["rev"], arch_rev=25,
                             diff=arch_impact.diff_blocks(previous, restored))
                grant(root, 25, dict(target, sha256="a" * 64) if invalid == "target" else target,
                      dict(parent, sha256="a" * 64) if invalid == "parent" else parent,
                      [{"path": SOURCE, "from": 403, "to": 401 if invalid == "changes" else 402}])
                if invalid:
                    self.assert_refused(root, path, "E_ARCH_RATCHET_GROWTH", revision=25, finding_path="/ratchet/grant")
                    continue
                result = register(root, path)
                self.assertTrue(result["ok"], result)
                self.assertEqual([item["code"] for item in result["warnings"]], ["W_ARCH_RATCHET_APPROVED"])
                followup = arch_register.check_report(candidate(root, 26, marker(target)), root)
                self.assertEqual(followup["findings"], [])
                self.assertEqual(followup["warnings"], result["warnings"])

    def test_workspace_approval_reference_edit_rejects_unchanged_ceiling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            baseline = {SOURCE: allowance(401, 402)}
            pin, _, _ = self.bootstrap(root, baseline)
            baseline[SOURCE]["approval"]["capability_ref"] = "operator@fixture:changed"
            put(root, WORKING, canonical_bytes(baseline))
            self.assert_refused(root, candidate(root, 24, marker(pin)), "E_ARCH_RATCHET",
                                finding_path="/ratchet/baseline")

    def test_registration_rereads_parent_after_successful_preflight(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            advance = candidate(root, 24, marker(parent), name="advance.md")
            child = pin_baseline(root, 25, {SOURCE: allowance(401)})
            grant_event = grant(root, 25, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            stale = candidate(root, 25, marker(child))
            stale_text = stale.read_bytes().decode()
            preflight_passed = Event()
            resume = Event()
            load_text = arch_register.load_text

            def pause_after_preflight(text, *args, **kwargs):
                block, findings = load_text(text, *args, **kwargs)
                if text == stale_text:
                    self.assertIsNotNone(block)
                    self.assertEqual(findings, [])
                    preflight_passed.set()
                    self.assertTrue(resume.wait(timeout=10))
                return block, findings

            with patch.object(arch_register, "load_text", side_effect=pause_after_preflight), ThreadPoolExecutor(1) as pool:
                pending = pool.submit(register, root, stale)
                try:
                    self.assertTrue(preflight_passed.wait(timeout=10))
                    put(root, WORKING, (root / parent["path"]).read_bytes())
                    advanced = register(root, advance)
                    self.assertTrue(advanced["ok"], advanced)
                    self.assertGreater(advanced["event_seq"], grant_event["seq"])
                    put(root, WORKING, (root / child["path"]).read_bytes())
                    events = Ledger(root).verified_events()
                finally:
                    resume.set()
                result = pending.result(timeout=10)
            self.assertFalse(result["ok"], result)
            self.assertEqual([item["code"] for item in result["findings"]], ["E_ARCH_RATCHET_GROWTH"])
            self.assertEqual(Ledger(root).verified_events(), events)
            self.assertFalse((root / arch_snapshot.snapshot_rel("ARCH-0001", 25)).exists())

    def test_registered_rev22_reports_unmapped_module_and_import(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_prd_registry(root)
            block = dict(SAMPLE, revision=22, modules=[*SAMPLE["modules"],
                         dict(id="arch_ratchet", component="core", layer="domain", status="existing")])
            path = write_arch(root, block)
            put(root, "src/codist/arch_ratchet.py", b"pass\n")
            result = register(root, path)
            self.assertTrue(result["ok"], result)
            put(root, "src/codist/ratchet_inputs.py", b"pass\n")
            put(root, "src/codist/arch_ratchet.py", b"from . import ratchet_inputs\n")
            report = arch_register.check_report(path, root)
            self.assertEqual({item["code"] for item in report["findings"]},
                             {"E_ARCH_MODULE_UNMAPPED", "E_ARCH_LAYER_IMPORT_INPUT"}, report)
            self.assertTrue(all("ratchet_inputs" in item["message"] for item in report["findings"]), report)

    def test_concurrent_candidates_cannot_publish_different_snapshots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.prepare(root)
            parent, _, _ = self.bootstrap(root)
            child = pin_baseline(root, 24, {SOURCE: allowance(401)})
            grant(root, 24, child, parent, [{"path": SOURCE, "from": None, "to": 401}])
            paths = [candidate(root, 24, marker(child) + f"\nDraft {index}", name=f"draft-{index}.md")
                     for index in range(2)]
            barrier = Barrier(2)
            load_text = arch_register.load_text

            def preflight(*args, **kwargs):
                result = load_text(*args, **kwargs)
                barrier.wait(timeout=10)
                return result

            with patch.object(arch_register, "load_text", side_effect=preflight), ThreadPoolExecutor(2) as pool:
                results = list(pool.map(lambda path: register(root, path), paths))
            self.assertEqual(sum(result["ok"] for result in results), 1, results)
            events = [event for event in Ledger(root).verified_events()
                      if event["type"] == "arch.registered" and event["payload"]["revision"] == 24]
            self.assertEqual(len(events), 1)
            snapshot = events[0]["payload"]["snapshot"]
            self.assertEqual(sha256_hex((root / snapshot["path"]).read_bytes()), snapshot["sha256"])


if __name__ == "__main__":
    unittest.main()
