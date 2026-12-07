"""Bind the approved one-time bootstrap to an in-lock pre-activation snapshot.

The approved bootstrap bytes remain immutable.  This wrapper only adds a
pre-activation snapshot guard and a verified resume path for the narrow crash
window after operator.override but before drawing.activated.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import _ledger_recover, clock, drawing_rituals, ledger_time_view, supervisor_queue
from codist.canonical import canonical_bytes
from codist.ledger_store import Ledger
from codist.supervisor_lease import LeaseStore, caller_from_env

import drw0065_host_identity as HOST_IDENTITY
from check_drw0065_host_scan import BOOTSTRAP_SCAN, IMPACT_RELATIVE, verified_impact_r2
from drw0065_protected_snapshot import SCAN_SCHEMA, capture_protection, source_hashes

APPROVED = ROOT / ".tmp/remediation_v3_bootstrap.py"
APPROVED_SHA256 = "e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c"
EXPECTED_ACTIVE = {
    "drawing_id": "DRW-0064",
    "revision": 3,
    "drawing_hash": "0cdecadad4c0db5e3f587c64d4984e543b37451701d8f82b738fcc4f18a50cf2",
}
SNAPSHOT = ROOT / "dispatch/M10/REMEDIATION-V3/bootstrap-before.json"
RECEIPT = ROOT / "dispatch/M10/REMEDIATION-V3/bootstrap-receipt.json"
HOST_SCAN = ROOT / BOOTSTRAP_SCAN
IMPACT_R2 = ROOT / IMPACT_RELATIVE
CHECKED_INSIDE = "adhoc state lock -> Ledger.locked()"
CURRENT_PATH = "ledger/current.jsonl"
HEAD_PATH = "ledger/HEAD.json"
ARCHIVE_PATH = "ledger/archive"


class WrapperError(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def head_hash(events: list[dict[str, Any]]) -> str:
    return events[-1]["hash"] if events else ""


def history_sha(events: list[dict[str, Any]]) -> str:
    return sha(json.dumps([event["hash"] for event in events], separators=(",", ":")).encode("utf-8"))


def load_json(path: Path, code: str) -> tuple[dict[str, Any], str]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        raise WrapperError(code, f"cannot read {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise WrapperError(code, f"{path.name} must be an object")
    return value, sha(raw)


def valid_process(process: Any) -> bool:
    return (
        isinstance(process, dict)
        and all(type(process.get(key)) is int and process[key] > 0 for key in ("pid", "ppid"))
        and all(isinstance(process.get(key), str) and process[key] for key in ("launcher", "entrypoint"))
    )


class PreparedLedger(Ledger):
    """Supply official gate_view with history verified before the write lock."""

    def _physical_basis(self) -> tuple[dict, list, dict | None]:
        # Ledger owns the segment inventory, HEAD parser and tail reader.
        segments = []
        for name in self._segments():
            info = (self.dir / name).stat()
            segments.append((name, info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns))
        tail_segment = next((row[0] for row in reversed(segments) if row[3]), None)
        tail = self._read_tail(tail_segment) if tail_segment else None
        head = self._read_head()
        if not tail or (head.get("segment"), head.get("last_seq"), head.get("last_hash")) != (
            tail_segment, tail.get("seq"), tail.get("hash"),
        ):
            raise WrapperError("E_BOOTSTRAP_SNAPSHOT_DRIFT", "official HEAD does not match the physical tail")
        return head, segments, tail

    def prepare(self) -> list[dict]:
        before = self._physical_basis()
        events = self.verified_events()
        if not events or before[2] != events[-1] or self._physical_basis() != before:
            raise WrapperError("E_BOOTSTRAP_SNAPSHOT_DRIFT", "ledger changed during the verified history read")
        self.basis = before
        self.prepared_events = events
        return events

    @contextmanager
    def locked(self):
        with super().locked():
            if self._physical_basis() != self.basis:
                raise WrapperError("E_BOOTSTRAP_SNAPSHOT_DRIFT", "physical ledger changed before the write lock")
            self._write.events = list(self.prepared_events)
            self.captured_gate = None
            yield

    def gate_view(self, fallback=None):
        self.captured_gate = super().gate_view(fallback)
        return self.captured_gate


def check_protection(
    ledger: Ledger, protected: dict, snapshot: dict, current_protected: dict, current_snapshot: dict,
    *, override: dict[str, Any] | None,
) -> str:
    code = "E_BOOTSTRAP_HOST_SCAN_DRIFT"
    before = snapshot.get("fingerprints")
    after = current_snapshot["fingerprints"]
    if not isinstance(before, dict) or snapshot.keys() != current_snapshot.keys():
        raise WrapperError(code, "missing original protection fingerprints")
    prior = before.get(CURRENT_PATH)
    if not isinstance(prior, str) or re.fullmatch(r"file:[0-9a-f]{64}", prior) is None:
        raise WrapperError(code, "original current segment lacks a raw file SHA-256 fingerprint")
    before_paths = set(protected["paths"])
    after_paths = set(current_protected["paths"])
    required = {CURRENT_PATH, HEAD_PATH}
    if not required <= (before_paths & after_paths & before.keys() & after.keys()):
        raise WrapperError(code, "protection does not cover both the current segment and HEAD")
    if override is None:
        if protected != current_protected or before != after:
            raise WrapperError(code, "protected paths or fingerprints changed")
        return prior

    additions = after_paths - before_paths
    segments = {
        segment.relative_to(ledger.dir.parent).as_posix(): segment
        for segment in (ledger.dir / name for name in ledger._segments())
    }
    if not segments.keys() <= (after_paths & after.keys()):
        raise WrapperError(code, "protection lacks physical segment fingerprints")

    appended_paths = [ledger.path]
    permitted_additions = set()
    new_archives = additions & segments.keys()
    if len(new_archives) == 1:
        new_archive, = new_archives
        if after[new_archive] == prior:
            appended_paths = [path for relative, path in segments.items() if relative in {new_archive, CURRENT_PATH}]
            permitted_additions.add(new_archive)
            if ARCHIVE_PATH not in before_paths and after.get(ARCHIVE_PATH) == "directory":
                permitted_additions.add(ARCHIVE_PATH)

    if before_paths - after_paths or additions != permitted_additions:
        raise WrapperError(code, "protected path set changed outside a single ledger rotation")
    excluded = {CURRENT_PATH, HEAD_PATH}
    if after.keys() != before.keys() | permitted_additions or any(
        after[path] != value for path, value in before.items() if path not in excluded
    ):
        raise WrapperError(code, "protected fingerprints changed")
    try:
        matched = _ledger_recover.matches_append_bytes(appended_paths, canonical_bytes(override) + b"\n", prior)
    except OSError as exc:
        raise WrapperError(code, f"cannot prove physical append: {exc}") from exc
    if not matched:
        raise WrapperError(code, "physical append differs from the original current bytes plus the exact override")
    return prior


def load_preconditions(
    events: list[dict[str, Any]], *, ledger: Ledger, repair_hash: str | None, identity: dict[str, Any],
    override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Check bound source bytes and rescan under the activation lock."""
    scan, scan_sha = load_json(HOST_SCAN, "E_BOOTSTRAP_HOST_SCAN")
    scan_identity = scan.get("identity")
    protected = scan.get("protected")
    snapshot = scan.get("snapshot")
    token = identity.get("token_fingerprint")
    if not isinstance(scan_identity, dict):
        raise WrapperError("E_BOOTSTRAP_HOST_SCAN", "missing host scan identity")
    process = scan_identity.get("process")
    checks = {
        "scan_schema": scan.get("schema") == SCAN_SCHEMA,
        "scan_ok": scan.get("ok") is True,
        "scan_no_errors": isinstance(protected, dict) and protected.get("errors") == []
        and isinstance(snapshot, dict) and snapshot.get("errors") == [],
        "same_token": isinstance(token, str) and re.fullmatch(r"[a-f0-9]{64}", token) is not None
        and scan_identity.get("schema") == identity.get("schema") == "codist/drw0065-host-token@1"
        and scan_identity.get("token_fingerprint") == token,
        "scan_process": valid_process(process),
        "scan_head": scan.get("ledger") == {
            "head_seq": events[-1]["seq"] if events else 0,
            "head_hash": head_hash(events),
        },
        "scan_active": scan.get("active_drawing") == EXPECTED_ACTIVE,
        "scan_sources": scan.get("sources") == source_hashes(ROOT),
        "scan_impact_r2": isinstance(scan.get("impact_r2"), dict),
        "scan_repair_registered": isinstance(repair_hash, str) and scan.get("repair_registration") == {
            "drawing_id": "DRW-0065", "revision": 1, "drawing_hash": repair_hash,
        },
    }
    if not all(checks.values()):
        failed = sorted(name for name, ok in checks.items() if not ok)
        raise WrapperError("E_BOOTSTRAP_HOST_SCAN", "host scan preconditions failed: " + ", ".join(failed))

    try:
        impact = verified_impact_r2(ROOT, IMPACT_R2, IMPACT_R2.read_bytes(), events, repair_hash)
    except (OSError, ValueError) as exc:
        raise WrapperError("E_BOOTSTRAP_IMPACT_R2", str(exc)) from exc
    if canonical_bytes(scan["impact_r2"]) != canonical_bytes(impact):
        raise WrapperError("E_BOOTSTRAP_HOST_SCAN", "host scan impact_r2 differs from the current verified r2 bytes")

    current_protected, current_snapshot = capture_protection(ROOT, events, lock_path=ledger.lock_path)
    if current_protected["errors"] != [] or current_snapshot["errors"] != []:
        raise WrapperError("E_BOOTSTRAP_HOST_SCAN_DRIFT", "in-lock protection scan has errors")
    prior = check_protection(ledger, protected, snapshot, current_protected, current_snapshot, override=override)
    return {
        "host_scan": {
            "path": HOST_SCAN.relative_to(ROOT).as_posix(),
            "sha256": scan_sha,
            "token_fingerprint": token,
            "process": process,
            "ledger": scan["ledger"],
            "active_drawing": scan["active_drawing"],
            "repair_registration": scan["repair_registration"],
            "sources": scan["sources"],
            "current_fingerprint": prior,
        },
        "impact_r2": impact,
    }


def visible_gate_at(events: list[dict[str, Any]]) -> Any:
    """Record an auditable cutoff; authoritative replay uses saved sequence heads."""
    timed = list(ledger_time_view.prefix_effective_times(events))
    return timed[-1][1] if timed else clock.utc_now()


def active_dict(facts: Any) -> dict[str, Any] | None:
    active = facts.active
    if active is None:
        return None
    return {
        "drawing_id": active.drawing_id,
        "revision": active.revision,
        "drawing_hash": active.drawing_hash,
    }


def make_snapshot(
    *,
    gate_at: Any,
    visible: list[dict[str, Any]],
    physical: list[dict[str, Any]],
    active: dict[str, Any],
    preconditions: dict[str, Any],
    bootstrap_process: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": "codist/drw0065-bootstrap-before@3",
        "at": clock.utc_now().astimezone().isoformat(timespec="seconds"),
        "gate_at": gate_at.isoformat(),
        "head_seq": visible[-1]["seq"] if visible else 0,
        "head_hash": head_hash(visible),
        "visible_events_sha256": history_sha(visible),
        "physical_head_seq": physical[-1]["seq"] if physical else 0,
        "physical_head_hash": head_hash(physical),
        "physical_events_sha256": history_sha(physical),
        "active_drawing": active,
        "approved_bootstrap_sha256": APPROVED_SHA256,
        "checked_inside": CHECKED_INSIDE,
        "preconditions": preconditions,
        "bootstrap_process": bootstrap_process,
    }


def verify_snapshot(
    snapshot: dict[str, Any],
    events: list[dict[str, Any]],
    override: dict[str, Any],
    drawing_facts: Any,
    preconditions: dict[str, Any],
) -> None:
    """Replay the saved time view and bind it to the immediate override write."""
    if snapshot.get("schema") != "codist/drw0065-bootstrap-before@3":
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_SCHEMA", "saved snapshot schema is not @3")
    if snapshot.get("approved_bootstrap_sha256") != APPROVED_SHA256 or snapshot.get("checked_inside") != CHECKED_INSIDE:
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_BINDING", "saved snapshot is not bound to the approved in-lock guard")
    gate_at = ledger_time_view.parse_at(snapshot.get("gate_at"))
    if gate_at is None:
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_TIME", "saved gate_at is invalid")
    visible_seq = snapshot.get("head_seq")
    if type(visible_seq) is not int or visible_seq < 0:
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_HEAD", "saved visible head sequence is invalid")
    # Replay by sequence, not by the current wall clock: override and
    # activation may share an effective timestamp inside one ledger lock.
    visible = [event for event in events if event["seq"] <= visible_seq]
    physical_seq = snapshot.get("physical_head_seq")
    if type(physical_seq) is not int or physical_seq < 0:
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_HEAD", "saved physical head sequence is invalid")
    override_index = next((index for index, event in enumerate(events) if event == override), len(events))
    physical = events[:override_index]
    if visible_seq > physical_seq:
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_HEAD", "saved visible head exceeds physical head")
    checks = {
        "bootstrap_process": valid_process(snapshot.get("bootstrap_process")),
        "visible_seq": bool(visible) and visible[-1]["seq"] == visible_seq,
        "physical_seq": bool(physical) and physical[-1]["seq"] == physical_seq,
        "visible_time_view": visible == ledger_time_view.visible_prefix(physical, gate_at),
        "visible_head": snapshot.get("head_hash") == head_hash(visible),
        "visible_events": snapshot.get("visible_events_sha256") == history_sha(visible),
        "physical_head": snapshot.get("physical_head_hash") == head_hash(physical),
        "physical_events": snapshot.get("physical_events_sha256") == history_sha(physical),
        "active": snapshot.get("active_drawing") == EXPECTED_ACTIVE and active_dict(drawing_facts(visible)) == EXPECTED_ACTIVE,
        "preconditions": snapshot.get("preconditions") == preconditions,
        "override_prev": override.get("prev_hash") == snapshot.get("physical_head_hash"),
        "override_immediate": override.get("seq") == physical_seq + 1,
        "override_in_history": override.get("type") == "operator.override" and override_index < len(events),
    }
    if not all(checks.values()):
        failed = sorted(name for name, ok in checks.items() if not ok)
        raise WrapperError("E_BOOTSTRAP_SNAPSHOT_REUSE", "saved snapshot failed replay checks: " + ", ".join(failed))


def load_snapshot() -> tuple[dict[str, Any], str]:
    return load_json(SNAPSHOT, "E_BOOTSTRAP_SNAPSHOT_MISSING")


def save_snapshot(snapshot: dict[str, Any]) -> None:
    raw = (json.dumps(snapshot, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    drawing_rituals.replace_bytes(SNAPSHOT, raw)


def verify_resume_window(module: ModuleType, physical: list[dict[str, Any]], override: dict[str, Any]) -> None:
    module._assert_not_consumed(physical, override["seq"])
    if not physical or physical[-1] != override:
        raise WrapperError("E_BOOTSTRAP_RESUME_WINDOW", "existing override is not the physical head; supervisor adjudication is required")
    if (
        module._select_override(physical) != override
        or override.get("object") != {"kind": "drawing", "id": module.DRAWING_ID}
        or override.get("cause_seq") is not None
        or override.get("payload") != {
            "capability_ref": module.CAPABILITY_REF, "reason": module.OVERRIDE_REASON, "scope": module.SCOPE,
        }
    ):
        raise WrapperError("E_BOOTSTRAP_RESUME_WINDOW", "physical head is not the exact authorized override")


def load_approved_bootstrap(approved_raw: bytes) -> ModuleType:
    """Execute exactly the hash-verified bytes; never consult a .pyc cache."""
    module = ModuleType("approved_drw0065_bootstrap")
    module.__file__ = str(APPROVED)
    module.__package__ = ""
    sys.modules[module.__name__] = module
    try:
        exec(compile(approved_raw, module.__file__, "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(module.__name__, None)
        raise
    return module


def main() -> int:
    approved_raw = APPROVED.read_bytes()
    if sha(approved_raw) != APPROVED_SHA256:
        print(json.dumps({"ok": False, "code": "E_BOOTSTRAP_SCRIPT_HASH"}, sort_keys=True))
        return 2
    lease_store = LeaseStore(ROOT)
    lease_store.verify(caller_from_env(), command="queue.add")
    ledger = PreparedLedger(ROOT)
    try:
        physical = ledger.prepare()
        identity = HOST_IDENTITY.capture_host_identity()
        if not valid_process(identity.get("process")):
            raise WrapperError("E_BOOTSTRAP_HOST_SCAN", "invalid bootstrap process evidence")
        visible = ledger_time_view.visible_prefix(
            physical, ledger_time_view.compute_write_effective_at(clock.utc_now(), physical)[0]
        )
        expected_facts = supervisor_queue.drawing_facts(visible)
        if active_dict(expected_facts) != EXPECTED_ACTIVE:
            raise WrapperError("E_BOOTSTRAP_ACTIVE_UNEXPECTED", f"expected {EXPECTED_ACTIVE}, got {active_dict(expected_facts)}")
        expected_visible_head = head_hash(visible)

        module = load_approved_bootstrap(approved_raw)
        # Inject only into the verified module's own namespace.
        module.ledger_store = SimpleNamespace(Ledger=lambda root: ledger)
        existing_override = module._select_override(physical)
        if existing_override is not None:
            verify_resume_window(module, physical, existing_override)
            if existing_override not in visible:
                raise WrapperError("E_BOOTSTRAP_RESUME_WINDOW", "physical override is outside the official visible prefix")

        original_drawing_facts = module.supervisor_queue.drawing_facts
        locked_snapshot = None
        locked_preconditions = None
        retry_process = None
        snapshot_mode = ""

        def checked_drawing_facts(events):
            nonlocal locked_snapshot, locked_preconditions, retry_process, snapshot_mode
            facts = original_drawing_facts(events)
            gate_at, current_visible, current_physical = ledger.captured_gate
            active = active_dict(facts)
            if (
                events is not current_visible
                or head_hash(events) != expected_visible_head
                or head_hash(current_physical) != head_hash(physical)
                or active != EXPECTED_ACTIVE
            ):
                raise module.BootstrapError(
                    "E_BOOTSTRAP_SNAPSHOT_DRIFT",
                    "/bootstrap-before",
                    "active pin or ledger head drifted before the activation lock",
                )
            repair_pin = facts.registered.get(("DRW-0065", 1))
            original_physical = current_physical
            if existing_override is not None:
                verify_resume_window(module, current_physical, existing_override)
                original_physical = current_physical[:-1]
            locked_preconditions = load_preconditions(
                original_physical,
                ledger=ledger,
                repair_hash=repair_pin.drawing_hash if repair_pin is not None else None,
                identity=identity,
                override=existing_override,
            )
            if existing_override is None:
                locked_snapshot = make_snapshot(
                    gate_at=gate_at,
                    visible=events,
                    physical=current_physical,
                    active=active,
                    preconditions=locked_preconditions,
                    bootstrap_process=identity["process"],
                )
                save_snapshot(locked_snapshot)
                snapshot_mode = "created"
            else:
                locked_snapshot, _ = load_snapshot()
                verify_snapshot(locked_snapshot, current_physical, existing_override, original_drawing_facts, locked_preconditions)
                retry_process = identity["process"]
                snapshot_mode = "resumed"
            return facts

        module.supervisor_queue = SimpleNamespace(**{
            **vars(module.supervisor_queue), "drawing_facts": checked_drawing_facts,
        })
        result = module._bootstrap(ROOT)
    except WrapperError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "path": "/bootstrap-before", "detail": exc.detail}, sort_keys=True))
        return 2
    except Exception as exc:
        code = getattr(exc, "code", "E_INTERNAL")
        print(json.dumps({"ok": False, "code": code if isinstance(code, str) else "E_INTERNAL", "path": getattr(exc, "path", "/bootstrap-before")}, sort_keys=True))
        return 3 if code == "E_INTERNAL" else 2

    if locked_snapshot is None or locked_preconditions is None:
        print(json.dumps({"ok": False, "code": "E_BOOTSTRAP_SNAPSHOT_MISSING"}, sort_keys=True))
        return 2
    try:
        snapshot, snapshot_sha = load_snapshot()
    except WrapperError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "detail": exc.detail}, sort_keys=True))
        return 2
    events = ledger.verified_events()
    override = next(event for event in events if event["seq"] == result["override_seq"])
    activation = next(event for event in events if event["seq"] == result["activation_seq"])
    try:
        verify_snapshot(snapshot, events, override, supervisor_queue.drawing_facts, locked_preconditions)
        replay_ok = snapshot == locked_snapshot
    except WrapperError:
        replay_ok = False
    checks = {
        "approved_script_hash": sha(approved_raw) == APPROVED_SHA256,
        "snapshot_bound_inside_lock": snapshot.get("checked_inside") == CHECKED_INSIDE,
        "snapshot_replay": replay_ok,
        "snapshot_mode": snapshot_mode in ("created", "resumed"),
        "override_prev_hash_matches_snapshot": override.get("prev_hash") == snapshot.get("physical_head_hash"),
        "activation_cause_matches_override": activation.get("cause_seq") == override["seq"],
        "activation_prev_hash_matches_override": activation.get("prev_hash") == override["hash"],
        "activation_is_drw0065_rev1": activation.get("payload", {}).get("drawing") == {"id": "DRW-0065", "rev": 1},
        "snapshot_active_is_drw0064_rev3": snapshot.get("active_drawing") == EXPECTED_ACTIVE,
        "same_token_zero_error_scan": isinstance(snapshot.get("preconditions", {}).get("host_scan"), dict),
        "impact_r2_contains_drw0065": "DRW-0065" in (snapshot.get("preconditions", {}).get("impact_r2", {}).get("drawings") or []),
    }
    receipt = {
        "schema": "codist/drw0065-bootstrap-receipt@3",
        "at": clock.utc_now().astimezone().isoformat(timespec="seconds"),
        "ok": all(checks.values()),
        "checks": checks,
        "snapshot": SNAPSHOT.relative_to(ROOT).as_posix(),
        "snapshot_sha256": snapshot_sha,
        "snapshot_mode": snapshot_mode,
        "bootstrap_process": snapshot.get("bootstrap_process"),
        "retry_process": retry_process,
        "preconditions": snapshot.get("preconditions", {}),
        "override_seq": override["seq"],
        "override_prev_hash": override.get("prev_hash"),
        "activation_seq": activation["seq"],
        "activation_hash": activation["hash"],
        "dispatch_started": False,
    }
    raw = (json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    drawing_rituals.replace_bytes(RECEIPT, raw)
    print(json.dumps({"ok": receipt["ok"], **result, "checks": checks, "snapshot_mode": snapshot_mode, "dispatch_started": False}, ensure_ascii=False, sort_keys=True))
    return 0 if receipt["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
