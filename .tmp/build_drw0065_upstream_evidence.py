"""Build read-only upstream evidence for the DRW-0065 pre-registration review."""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_impact, clock, drawing, dry_run, impact_cone, ownership, supervisor_queue
from codist.ledger_store import Ledger

import register_drw0065 as reg
import run_agy_review_evidence as carbon
import run_drw0065_bootstrap_with_snapshot as bootstrap

OUT = ROOT / "dispatch/DRW-0065/upstream-evidence.json"
WRAPPER_PATH = ".tmp/run_drw0065_bootstrap_with_snapshot.py"
EXTRA_FACTS = (
    "prd/PRD-0001.rev54.json",
    "arch/ARCH-0001.rev76.md",
    "arch/impacts/PRD-0001.rev54__ARCH-0001.rev76.json",
)
# The prompt binds this evidence's bytes; this evidence covers the other inputs.
FILES = tuple(path for path in (*reg.MATERIAL_PATHS, *EXTRA_FACTS) if ROOT / path != OUT)


def file_fact(path: str) -> dict[str, object]:
    raw = (ROOT / path).read_bytes()
    return {"path": path, "bytes_len": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def excerpt(path: str, first: int, last: int) -> dict[str, object]:
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return {
        "path": path,
        "first_line": first,
        "last_line": last,
        "text": "\n".join(lines[first - 1:last]),
    }


def review_source_contracts() -> list[dict[str, object]]:
    contracts = {
        reg.CARBON_HOST: ("definition_lines", "line_views", "part_keys", "_request", "_review_messages", "build_input",
                          "check_input", "command", "run_process", "run_model", "capture", "checked_stream", "merge_parts", "replay"),
        reg.REVIEW_HOST: ("review_supplements", "replay_attempt", "check_official_report"),
    }
    rows = []
    for path, names in contracts.items():
        source = (ROOT / path).read_bytes()
        functions = {node.name: node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}
        lines = source.splitlines()
        for name in names:
            node = functions[name]
            rows.append({
                "path": path,
                "first_line": node.lineno,
                "last_line": node.end_lineno,
                "text": b"\n".join(lines[node.lineno - 1:node.end_lineno]).decode("utf-8"),
            })
    return rows


def first_pin_review_facts(files: dict[str, dict]) -> dict[str, object]:
    return {
        **files[reg.REVIEW_HOST],
        "approved_material_count": len(reg.MATERIAL_PATHS),
        "prd_legalization_binding": files[reg.LEGALIZATION_BINDING_PATH],
        "prompt": (
            f"stream-json stdin sends approved original bytes and supplements in messages of up to "
            f"{carbon.MAX_MESSAGE_BYTES:,} UTF-8 content bytes, followed by {carbon.PART_COUNT} review parts in the same conversation. "
            "Each part has its exact registered PRD keys and part_index; only the last part includes final metadata. "
            "registration replays the sealed originals, rebuilds the instructions and generated line views, "
            "and verifies the original stdin byte for byte"
        ),
        "budget_seconds": reg.REVIEW_BUDGET_S,
        "prd_baseline_budget_seconds": reg.PRD_BASELINE_BUDGET_S,
        "model": reg.CARBON_MODEL,
        "sandbox": reg.CARBON_SANDBOX,
        "evidence_host": files[reg.CARBON_HOST],
        "executor_attempts": 1,
        "process_tree": "suspended executor joins a Windows Job before resuming; a single deadline covers the material turns, review parts and host replay; timeout terminates the job with a bounded cleanup wait",
        "raw_evidence": (
            f"{', '.join(carbon.ATTEMPT_FILES)} are retained and replayed. Replay verifies full argv, promptLength=0, "
            "one init, one CLI send and one SUCCESS result per stdin message, one conversation and zero tool calls. Per-message and "
            "per-part request_hash values bind each part instruction and every prior message digest. terminal.jsonl preserves all "
            "result envelopes and review-parts.jsonl preserves the five part envelopes. The host merges the checked parts "
            "in order and compares answer.json. Binding records each part's message and structured_output digests and the "
            "merged answer digest. supplemental_coverage binds "
            f"{carbon.LINE_COUNTS_PATH}, {carbon.DEFINITION_LINES_PATH}, and the three original dry-run supplements."
        ),
        "author_logs": list(reg.AUTHOR_LOGS),
        "author_independence": f"registration seals all {len(reg.AUTHOR_LOGS)} ordered logs, ending with {reg.AUTHOR_LOGS[-1]}, and rechecks their nonempty, mutually distinct workspace-write sessions and the distinct read-only reviewer against the binding",
        "official_report_check": "seal the published report and its reviews parent before running the CLI outside the ledger lock; keep the seal through locked input verification and binding publication; release the seal and recheck output identity and bytes before unlocking; clean up failed output after releasing the seal",
    }


def owner_fact(path: str) -> dict[str, object]:
    try:
        owner = ownership.owner_of("DRW-0065", path, root=ROOT)
    except ownership.OwnershipError as exc:
        return {"path": path, "error": exc.code, "detail": str(exc)}
    return {
        "path": path,
        "rule": owner.rule,
        "kind": owner.kind,
        "name": owner.name,
        "module": owner.module,
        "drawing": owner.drawing,
    }


def main() -> int:
    now = clock.utc_now().astimezone().isoformat(timespec="seconds")
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    if ledger.verify() != len(events):
        raise ValueError("ledger changed while building upstream evidence")
    upstream = [event for event in events if event["seq"] in (2021, 2022, 2023)]
    if [(row["seq"], row["type"]) for row in upstream] != [
        (2021, "prd.registered"), (2022, "arch.registered"), (2023, "milestones.confirmed"),
    ]:
        raise ValueError("required upstream registration events are missing")
    candidate_raw = (ROOT / reg.CANDIDATE_PATH).read_bytes()
    block, findings = drawing.parse_document_bytes(candidate_raw)
    if findings or block is None:
        raise ValueError("DRW-0065 candidate does not parse")
    candidate_hash = drawing.drawing_hash(block)
    list_findings = drawing.check_file(
        ROOT / reg.CANDIDATE_PATH, stage="list", root=ROOT, strict=True, now=now,
    )
    for finding in list_findings:
        value = finding.get("path")
        if isinstance(value, str):
            try:
                finding["path"] = Path(value).relative_to(ROOT).as_posix()
            except ValueError:
                pass
    impact_findings = arch_impact.check_hold(
        ROOT,
        "dispatch_request",
        events=events,
        prd_id="PRD-0001",
        prd_rev=54,
        arch_id="ARCH-0001",
        arch_rev=76,
        drawing_id="DRW-0064",
        milestone="M10C",
        task="DRW-0064/T01",
        task_kind="build",
    )
    facts = supervisor_queue.drawing_facts(events)
    files = {path: file_fact(path) for path in FILES}
    candidate = {"path": reg.CANDIDATE_PATH, "bytes_len": len(candidate_raw), "sha256": reg.sha(candidate_raw)}
    if files[reg.CANDIDATE_PATH] != candidate or Ledger(ROOT).verified_events()[-1] != events[-1]:
        raise ValueError("candidate or ledger changed while building upstream evidence")
    record_path = dry_run.record_path(ROOT, reg.DRAWING_ID)
    record_text = record_path.read_text(encoding="utf-8") if record_path.is_file() else None
    impact_check = impact_cone.check_repo(ROOT, pair_spec="PRD-0001.rev54__ARCH-0001.rev76", events=events)
    record = {
        "schema": "codist/drw0065-upstream-evidence@1",
        "at": now,
        "ledger": {
            "head_seq": events[-1]["seq"],
            "head_hash": events[-1]["hash"],
            "verify_full_exit": 0,
            "upstream_events": upstream,
        },
        "files": list(files.values()),
        "candidate": {
            **candidate,
            "drawing_id": block["drawing_id"],
            "revision": block["revision"],
            "drawing_hash": candidate_hash,
            "list_findings": list_findings,
            "list_blocked": drawing.is_blocking(list_findings),
            "recorded_dry_run_gap_count": len(dry_run._gaps(record_text)) if record_text is not None else None,
            "recorded_dry_run_machine_hash_matches": record_text is not None and f"drawing_hash: {candidate_hash}" in record_text.splitlines(),
            "candidate_binding_present": (ROOT / reg.DRY_RUN_BINDING).is_file(),
            "first_pin_report_present": reg.REVIEW.is_file(),
        },
        "impact": {
            "check_exit": 2 if impact_check else 0,
            "check_findings": impact_check,
            "global_status_hold": arch_impact.status(ROOT, now=now)["hold"],
            "note": "r1 is valid and explicitly widens affected for pure additions; global hold remains. DRW-0065 registration must be followed by impact@2 r2, then --require-impact-r2 host scan. Bootstrap rechecks the pinned scan/r2 binding and production dispatch_request under the ledger lock.",
        },
        "current_active": (
            {"drawing_id": facts.active.drawing_id, "revision": facts.active.revision, "drawing_hash": facts.active.drawing_hash}
            if facts.active is not None
            else None
        ),
        "current_dispatch_point_hold_for_frozen_t01": impact_findings,
        "owners_before_candidate_registration": [
            owner_fact(path)
            for path in (
                "src/codist/claims_check.py",
                "src/codist/claims.py",
                "tests/test_remediation_claims.py",
                "tests/test_claims_check.py",
                "tests/test_claims_strict.py",
                "tests/test_claims_gate.py",
                "tests/test_claims_e2e.py",
                "tests/test_claims_backfill.py",
                "tests/test_anchor_claims.py",
            )
        ],
        "source_contracts": [
            excerpt("src/codist/claims_check.py", 105, 123),
            excerpt("src/codist/claims_check.py", 173, 192),
            excerpt("src/codist/claims.py", 157, 191),
            excerpt("src/codist/ownership.py", 149, 173),
            excerpt("src/codist/ownership.py", 609, 667),
            excerpt("src/codist/deferred_resume.py", 74, 112),
            excerpt("src/codist/drawing_rituals.py", 99, 120),
            excerpt("src/codist/drawing_schema.py", 731, 751),
            excerpt("src/codist/supervisor_adhoc.py", 340, 351),
            *review_source_contracts(),
            excerpt("src/codist/_ledger_recover.py", 21, 33),
            excerpt("src/codist/ledger_store.py", 278, 295),
        ],
        "first_pin_review": first_pin_review_facts(files),
        "bootstrap": {
            "path": ".tmp/remediation_v3_bootstrap.py",
            "sha256": files[".tmp/remediation_v3_bootstrap.py"]["sha256"],
            "fixed_scope": {
                "drawing_id": "DRW-0065",
                "revision": 1,
                "task_id": "T01",
                "repair_round": 1,
                "purpose": "one-time-repair-bootstrap",
            },
            "capability_ref": "operator@2026-12-06T06:30-05:00:m10-remediation-v3-f02-f04#DRW-0065-bootstrap",
            "lock_order": "adhoc state lock -> Ledger.locked()",
            "activation": "supervisor actor append drawing.activated; cause_seq=override seq; expected_head=physical head; no external at",
            "snapshot_wrapper": {
                **files[WRAPPER_PATH],
                "snapshot_schema": "codist/drw0065-bootstrap-before@3",
                "receipt_schema": "codist/drw0065-bootstrap-receipt@3",
                "expected_active": bootstrap.EXPECTED_ACTIVE,
                "resume": "official verified event replay plus matches_append_bytes over the first scan's raw current fingerprint and one canonical exact override line; for rotation, select the new archive by intersecting added protected paths with the official _segments() inventory and use its physical order for the append proof; official HEAD segment/last_seq/last_hash is verified separately against the physical tail",
                "lock_checks": "verify history and collect process identity before locking; match HEAD, tail and segment metadata under the lock and consume the official gate view",
                "protection": "current @3 host scan bound to verified impact@2 r2 bytes and cone digest; retry requires protection fingerprints for all physical segments, allows current and HEAD to change and permits at most one new archive with its necessary directory, with every other existing protected path and fingerprint unchanged",
            },
        },
    }
    OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "path": OUT.relative_to(ROOT).as_posix(), "bytes_len": OUT.stat().st_size, "sha256": hashlib.sha256(OUT.read_bytes()).hexdigest()}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
