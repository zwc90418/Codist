"""条款覆盖门：逐条判定、prd→唯一 REQ、REQ 有条款或原子节来源（REQ-76）。"""

from __future__ import annotations

from typing import Any, Iterable

from . import claims_store


def check(claims: dict[str, Any], requirement_ids: Iterable[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    reqs = set(requirement_ids)
    claimed: set[str] = set()
    for claim_id, entry in sorted(claims.items()):
        if not isinstance(entry, dict):
            findings.append(_f("E_CLAIM_SHAPE", claim_id, "条款判定必须是对象"))
            continue
        verdict = claims_store.verdict_of(entry)
        if verdict == "undecided":
            findings.append(_f("E_CLAIM_UNDECIDED", claim_id, "条款没有判定"))
        elif verdict == "prd":
            target = entry.get("target")
            if target not in reqs:
                findings.append(_f("E_CLAIM_TARGET_UNKNOWN", claim_id, f"target {target!r} 不在 PRD 里"))
            else:
                claimed.add(target)
        elif verdict == "waived" and not claims_store.atomic_valid(entry):
            findings.append(_f("E_CLAIM_ATOMIC", claim_id, "原子节豁免缺 owner/due_milestone"))
    for req in sorted(reqs - claimed):
        findings.append(_f("E_REQ_NO_CLAIM", req, "REQ 没有条款认领，也没有原子节豁免"))
    return findings


def _f(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}
