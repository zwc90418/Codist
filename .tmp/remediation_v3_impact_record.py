"""One-time official impact@2 record wrapper for PRD rev54 x ARCH rev76.

Pure additions leave mod_refs/first_order empty. This wrapper preserves that
fact and explicitly widens only affected[], then delegates validation and the
write to codist.impact_cone.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from codist import clock, impact_cone, impact_cone_inputs, impact_points
from codist.canonical import content_hash

PAIR = {"prd_id": "PRD-0001", "prd_rev": 54, "arch_id": "ARCH-0001", "arch_rev": 76}
BASE_PAIR = {"prd_id": "PRD-0001", "prd_rev": 53, "arch_id": "ARCH-0001", "arch_rev": 75}
CAPABILITY_REF = "operator@2026-12-06T05:05-05:00:m10-remediation-v3#impact-54-76"
COMPONENTS = ["review", "spec-drawing", "spec-sources", "supervisor", "worker-runtime"]
MODULES = ["arch_compass", "claims", "claims_check", "repair_admission"]
MILESTONES = ["M10B", "M10C"]


def build_record(revision: int) -> dict[str, Any]:
    if revision not in (1, 2):
        raise ValueError("revision must be 1 or 2")
    events, ledger_errors = impact_cone_inputs.read_events(PROJECT_ROOT)
    if ledger_errors:
        raise ValueError(f"ledger unreadable: {ledger_errors}")
    bundle = impact_cone_inputs.load_cone_inputs(
        PROJECT_ROOT, base_pair=BASE_PAIR, head_pair=PAIR, events=events
    )
    cone = impact_cone.compute(bundle)
    drawings_index = impact_cone.drawings_modules_index(bundle["drawings"])
    previous_arch = impact_cone_inputs.previous_arch_rev(PROJECT_ROOT, events, PAIR["arch_id"], PAIR["arch_rev"])
    if previous_arch is None:
        raise ValueError("previous ARCH revision is unavailable")
    diff, verified = impact_cone.compute_diff(
        PROJECT_ROOT,
        arch_id=PAIR["arch_id"],
        from_rev=previous_arch,
        to_rev=PAIR["arch_rev"],
        events=events,
        drawings=drawings_index,
    )
    if diff is None or not verified:
        raise ValueError("ARCH diff is unavailable or unverified")
    drawings = ["DRW-0065"] if revision == 2 else []
    summary = (
        "纳入注册后的 DRW-0065，显式加宽纯新增需求的 affected"
        if revision == 2
        else "REQ-212..214 归 M10C；补 REQ-203..209 存量组件归属；显式加宽纯新增需求的 affected"
    )
    rationale = (
        "保持 r1 的 level 与全部 affected，仅新增 DRW-0065；不使用 impact@1，不伪造 mod_refs"
        if revision == 2
        else "纯新增需求显式加宽 affected；REQ-203..209 仅补组件归属；无层/边/ADR/技术变化，按 minor 登记；ledger_time_view 仅按文件存在性转 existing，不代表 T01 验收"
    )
    record: dict[str, Any] = {
        "schema": impact_points.SCHEMA_V2,
        "pair": dict(PAIR),
        "level": "minor",
        "affected": {
            "components": COMPONENTS,
            "modules": MODULES,
            "milestones": MILESTONES,
            "drawings": drawings,
        },
        "evidence": {
            "diff_sha256": content_hash(diff),
            "summary": summary,
            "diff": diff,
            "verified_content": verified,
        },
        "rationale": rationale,
        "decided_by": "supervisor",
        "at": clock.utc_now().astimezone().isoformat(timespec="seconds"),
        "revision": revision,
        "cone": cone,
        "three_defenses": {
            "contract_break": [],
            "scope_drift": "pure additions only; no existing requirement or acceptance scope removed",
            "silent_degrade": "affected explicitly widened while the empty pure-addition first_order is preserved",
        },
        "source_callers_hint": impact_cone_inputs.source_callers_hint(PROJECT_ROOT, cone["first_order"]["modules"]),
        "capability_ref": CAPABILITY_REF,
    }
    findings = (
        impact_points.validate_v2_record_common(record)
        + impact_cone.verify_record(PROJECT_ROOT, record, events=events, require_head=True)
        + impact_cone.verify_content(PROJECT_ROOT, record, events=events)
    )
    if findings:
        raise ValueError(json.dumps(findings, ensure_ascii=False, sort_keys=True))
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", type=int, choices=(1, 2), required=True)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        record = build_record(args.revision)
        if args.write:
            impact_cone.write_record(PROJECT_ROOT, record)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, sort_keys=True), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"ok": True, "written": args.write, "record": record}, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(json.dumps({"ok": True, "written": args.write, "revision": args.revision}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
