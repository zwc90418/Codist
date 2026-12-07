"""Run the official worker protection scans in the supervisor host process."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import clock, drawing_rituals, impact_cone, impact_points, supervisor_queue
from codist.ledger_store import Ledger
from drw0065_host_identity import capture_host_identity
from drw0065_protected_snapshot import SCAN_SCHEMA, capture_protection, source_hashes

IMPACT_RELATIVE = "arch/impacts/PRD-0001.rev54__ARCH-0001.rev76.r2.json"
BOOTSTRAP_SCAN = "dispatch/DRW-0065/protected-scan-bootstrap.json"
PAIR = {"prd_id": "PRD-0001", "prd_rev": 54, "arch_id": "ARCH-0001", "arch_rev": 76}


def impact_catalog(path: Path, impact: dict) -> list[dict]:
    """Supply the official gate with a catalog that reuses the exact r2 bytes."""
    records = [impact]
    for other in sorted(path.parent.glob("*.json")):
        if other == path:
            continue
        data = json.loads(other.read_bytes())
        schema = data.get("schema") if isinstance(data, dict) else None
        if schema in (impact_points.SCHEMA_V1, impact_points.SCHEMA_V2):
            records.append(data)
        elif schema != "codist/reverify-debt@1":
            raise ValueError(f"unknown impact schema in {other.name}")
    return records


def verified_impact_r2(root: Path, path: Path, raw: bytes, events: list[dict], repair_hash: str | None) -> dict:
    impact = json.loads(raw)
    if (
        not isinstance(impact, dict) or impact.get("schema") != impact_points.SCHEMA_V2
        or impact.get("pair") != PAIR or impact.get("revision") != 2
    ):
        raise ValueError("expected PRD rev54 / ARCH rev76 impact@2 r2")
    problems = impact_points.validate_v2_record_common(impact)
    if not problems:
        problems = impact_cone.verify_record(root, impact, events=events, records=impact_catalog(path, impact), require_head=True)
    if not problems:
        problems = impact_cone.verify_content(root, impact, events=events)
    if problems:
        raise ValueError(f"impact@2 r2 failed official verification: {problems}")
    pin = {"kind": "drawing", "id": "DRW-0065", "rev": 1, "hash": repair_hash}
    cone = impact.get("cone", {})
    drawings = impact["affected"]["drawings"]
    if not repair_hash or pin not in cone.get("inputs", []) or "DRW-0065" not in drawings:
        raise ValueError("impact@2 r2 must bind the registered DRW-0065 rev1 input and affected drawing")
    return {
        "path": path.relative_to(root).as_posix(), "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes_len": len(raw), "revision": 2, "cone_sha256": cone["sha256"], "drawings": drawings,
    }


def build_scan(root: Path, *, require_impact_r2: bool) -> dict:
    ledger = Ledger(root)
    events = ledger.verified_events()
    facts = supervisor_queue.drawing_facts(events)
    active = facts.active
    repair_pin = facts.registered.get(("DRW-0065", 1))
    impact_path = root / IMPACT_RELATIVE
    impact_raw = impact = None
    if require_impact_r2:
        if repair_pin is None:
            raise ValueError("DRW-0065 rev1 must be registered before the bootstrap scan")
        impact_raw = impact_path.read_bytes()
        impact = verified_impact_r2(root, impact_path, impact_raw, events, repair_pin.drawing_hash)
    sources = source_hashes(root)
    protected, snapshot = capture_protection(root, events)
    if require_impact_r2:
        after = ledger.verified_events()
        if after[-1] != events[-1] or impact_path.read_bytes() != impact_raw or source_hashes(root) != sources:
            raise ValueError("ledger head, impact@2 r2 or scanner sources changed during the scan")
    record = {
        "schema": SCAN_SCHEMA,
        "at": clock.utc_now().astimezone().isoformat(timespec="seconds"),
        "identity": capture_host_identity(),
        "execution_context": {
            "process": "Run this entry point under the managed supervisor host token",
            "note": "The stable token fingerprint is recomputed by the bootstrap wrapper; PID/PPID/launcher fields identify this scan process without storing account names or SIDs.",
        },
        "commands": {
            "protected": "python -X utf8 -c \"... worker._protected(root, events) ...\"",
            "snapshot": "python -X utf8 -c \"... worker._snapshot(root, events) ...\"",
        },
        "protected": protected,
        "snapshot": snapshot,
        "ledger": {"head_seq": events[-1]["seq"], "head_hash": events[-1]["hash"]},
        "active_drawing": (
            {"drawing_id": active.drawing_id, "revision": active.revision, "drawing_hash": active.drawing_hash}
            if active is not None else None
        ),
        "repair_registration": (
            {"drawing_id": repair_pin.drawing_id, "revision": repair_pin.revision, "drawing_hash": repair_pin.drawing_hash}
            if repair_pin is not None else None
        ),
        "sources": sources,
        "ok": protected["errors"] == [] and snapshot["errors"] == [],
    }
    if impact is not None:
        record["impact_r2"] = impact
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--require-impact-r2", action="store_true")
    args = parser.parse_args()
    root = ROOT.resolve()
    out = (root / args.out).resolve()
    if not out.is_relative_to(root):
        parser.error("output must stay inside the repository")
    if out == root / BOOTSTRAP_SCAN and not args.require_impact_r2:
        parser.error("bootstrap scan requires --require-impact-r2")
    try:
        record = build_scan(root, require_impact_r2=args.require_impact_r2)
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "code": "E_BOOTSTRAP_HOST_SCAN", "detail": str(exc)}, ensure_ascii=False))
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")
    drawing_rituals.replace_bytes(out, raw)
    print(json.dumps({"ok": record["ok"], "out": out.relative_to(root).as_posix(), "protected_errors": len(record["protected"]["errors"]), "snapshot_errors": len(record["snapshot"]["errors"])}, ensure_ascii=False, sort_keys=True))
    return 0 if record["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
