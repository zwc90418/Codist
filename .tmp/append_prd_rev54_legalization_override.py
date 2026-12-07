"""Append the one-time PRD rev54 review legalization through the ledger API."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist import prd_parse, review_store
from codist.ledger_store import Ledger, LedgerError

AUTHORIZATION_PATH = "dispatch/M10/operator-authorizations.md"
QUOTE = "流程合规上面的事情都豁免，但影响修复方案的事情不能退让"
CAPABILITY_REF = "operator@2026-12-06T19:36-05:00:v3-process-compliance-legalization#PRD-0001.rev54"
PRD_PATH = "prd/PRD-0001.md"
SNAPSHOT_PATH = "prd/PRD-0001.rev54.json"
PRD_ID = "PRD-0001"
PRD_REV = 54
# The registered JSON binds the machine. The historical formal review binds the
# signed Markdown bytes that went through registration, including its prose.
PRD_SHA256 = "530342945d95181c0f62c05664893225aa820e86fdd3c0f6e86841b99c5c4519"
PRD_BYTES_LEN = 388955
FORMAL_DELTA_PATH = "reviews/PRD-0001.rev54.review.json"
OBJECT = {"kind": "prd", "id": PRD_ID, "rev": PRD_REV}
SCOPE = {
    "kind": "prd_review_legalization@1",
    "prd_id": PRD_ID,
    "revision": PRD_REV,
    "drawing_id": "DRW-0065",
    "drawing_revision": 1,
    "purpose": "one-time-post-registration-baseline-review",
}
PAYLOAD = {
    "capability_ref": CAPABILITY_REF,
    "scope": SCOPE,
    "reason": (
        "PRD rev54 历史 r4/r5 与正式报告采用 delta，注册先于同字节全量 baseline，"
        "承认评审模式与顺序偏差。本次不修改 PRD 内容，不豁免任何 P0/P1/P2 或其他发现，"
        "不降低证据强度。须补做已注册 rev54 原字节的全量 baseline 并通过零发现门，"
        "才可继续 DRW-0065 rev1 注册。"
    ),
}


def check_authorization(raw: bytes) -> None:
    sections = raw.decode("utf-8").split("\n## ")
    if sum(CAPABILITY_REF in section and QUOTE in section for section in sections) != 1:
        raise ValueError("the exact authorization reference and operator quote must occur in one authorization section")


def check_registered_prd(root: Path, events: list[dict], *, materials: dict[str, bytes] | None = None) -> dict:
    matches = [event for event in events if event["type"] == "prd.registered" and event["object"] == OBJECT]
    if len(matches) != 1:
        raise ValueError("expected exactly one PRD rev54 registration in the verified ledger")
    payload = matches[0]["payload"]
    saved = review_store.read_registered_bytes(root, "prd", PRD_ID, PRD_REV, verify_content=True)
    snapshot = json.loads(saved["raw"])
    if (
        saved["path"] != SNAPSHOT_PATH
        or snapshot["prd_hash"] != payload["prd_hash"]
        or snapshot["digest"] != payload["digest"]
        or (payload["req_count"], payload["ac_count"]) != (214, 240)
        or (materials is not None and saved["raw"] != materials[SNAPSHOT_PATH])
    ):
        raise ValueError("registered PRD rev54 JSON does not match the ledger or approved bytes")
    inputs = materials if materials is not None else {
        path: (root / path).read_bytes() for path in (PRD_PATH, FORMAL_DELTA_PATH)
    }
    raw = inputs[PRD_PATH]
    historical = json.loads(inputs[FORMAL_DELTA_PATH])
    artifact = historical["input"]["artifact"]
    machine, problems = prd_parse.parse_document(raw.decode("utf-8"))
    if (
        len(raw) != PRD_BYTES_LEN or hashlib.sha256(raw).hexdigest() != PRD_SHA256
        or historical["mode"] != "delta"
        or any(artifact.get(key) != value for key, value in {
            **OBJECT, "path": PRD_PATH, "sha256": PRD_SHA256, "bytes_len": PRD_BYTES_LEN,
        }.items())
        or problems or machine != snapshot["machine"]
    ):
        raise ValueError("PRD rev54 Markdown differs from the original registered and historically reviewed bytes")
    return snapshot


def find_override(events: list[dict]) -> dict | None:
    matches = []
    for event in events:
        if event["type"] != "operator.override":
            continue
        payload = event["payload"]
        if payload.get("capability_ref") != CAPABILITY_REF and payload.get("scope") != SCOPE:
            continue
        if event["object"] != OBJECT or payload != PAYLOAD or event["actor"].get("role") != "supervisor":
            raise ValueError("conflicting operator.override uses the PRD rev54 legalization reference or scope")
        matches.append(event)
    if len(matches) > 1:
        raise ValueError("duplicate PRD rev54 legalization overrides")
    return matches[0] if matches else None


def require_unused_override(events: list[dict]) -> dict:
    event = find_override(events)
    if event is None or not any(
        row["type"] == "prd.registered" and row["object"] == OBJECT and row["seq"] < event["seq"]
        for row in events
    ):
        raise ValueError("missing PRD rev54 legalization override after registration")
    if any(
        row.get("cause_seq") == event["seq"] or is_target_registration(row) for row in events
    ):
        raise ValueError("PRD rev54 legalization override is already consumed")
    return event


def is_target_registration(event: dict) -> bool:
    return (
        event["type"] == "drawing.validated" and event["payload"].get("drawing_id") == SCOPE["drawing_id"]
        and event["payload"].get("revision") == SCOPE["drawing_revision"]
    )


def append_override(root: Path) -> dict:
    ledger = Ledger(root)
    with ledger.locked():
        check_authorization((root / AUTHORIZATION_PATH).read_bytes())
        events = ledger.verified_events()
        check_registered_prd(root, events)
        existing = find_override(events)
        if existing is not None:
            return existing
        if any(is_target_registration(event) for event in events):
            raise ValueError("DRW-0065 rev1 is already registered")
        return ledger.append(
            "operator.override", {"role": "supervisor", "id": "codist.supervisor"},
            OBJECT, PAYLOAD, locked=True, expected_head=events[-1]["hash"],
        )


def main() -> int:
    try:
        event = append_override(ROOT)
    except (OSError, ValueError, KeyError, LedgerError, review_store.StoreError) as exc:
        print(f"E_PRD54_LEGALIZATION: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"seq": event["seq"], "hash": event["hash"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
