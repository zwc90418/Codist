"""图纸校验入口：两阶段校验、PRD 三方核对与通过后落盘。

``check`` 只读；``register`` 通过后按“事件 → 产物 → registry”落盘。
``--stage list`` 跳过 confirmation，供确认前自检。

仅 ``severity == "block"`` 会拒绝注册；只有 warning 时仍落盘、打印 warning 并退出 0。
退出码：0 pass / 2 reject / 3 内部或调用错误 / 4 账本被占用（可重试）。
契约见 ``reqdiscuss/codist/DRAWING.draft.md``。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from contextlib import nullcontext
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence, TextIO

from . import clock, closure, drawing_arch_pin, drawing_archive, drawing_rituals, evidence_waiver, gate_adjudication, grant, ledger_core, ledger_shapes, ledger_store, ledger_time_view, plan_model, registration_transaction, review_record_gate, run_debt, waiver_receipt_model
from .alignment import _subst
from .arch_impact import clock_arg, now_iso, run_with_reason, verdict_day
from .canonical import sha256_hex
from .code_registry import KNOWN_REJECT_CODES
from .declarations import register_check
from .deferred_resume import DrawingContext, lifecycle_owner
from .drawing_archive import archive_snapshot
from .drawing_arch_pin import matching_registration
from .drawing_audit import (
    CheckModule as CheckModule,
    audit_drawing,
    audit_exit_code,
    load_checker as load_checker,
    print_report,
)
from .drawing_checks import reopen_state, run_checks
from .drawing_codes import drawing_finding, is_blocking, terminal_rows
from .drawing_inputs import (
    HISTORICAL_DRAWINGS as HISTORICAL_DRAWINGS,
    MAX_REFERENCED_VIEWS as MAX_REFERENCED_VIEWS,
    _read_referenced_drawing,
    _validated_index,
    load_milestone_after as load_milestone_after,
    load_referenced_drawings as load_referenced_drawings,
    load_registered_entrypoints as load_registered_entrypoints,
)
from .drawing_parse import parse_document as parse_document, parse_document_bytes
from .drawing_prd import (
    _unreachable_ac_findings as _unreachable_ac_findings,
    check_prd_consistency,
    read_prd_block,
)
from .drawing_readers import (
    TargetFile as TargetFile, TargetResolver as TargetResolver,
    read_document as read_document, test_target_resolver as test_target_resolver,
)
from .drawing_registry import (
    REGISTRY_PATH, append_registry, artifact_bytes, byte_drift_finding, load_registry, merged_registry,
    prior_revision, rebuild_entries, registry_bytes, registry_differences, write_artifact, write_registry,
)
from .drawing_schema import (
    _task_map,
    accepted_freeze,
    add,
    amend_delta,
    check_confirmation,
    check_ids,
    check_revision,
    check_structure,
    drawing_hash,
    is_dict,
    is_str,
    items,
    scope_delta,
    strings as strings,
)
from .ledger_store import Ledger, LedgerBusy, LedgerError, utc_now_ms
from .ownership import handover_entries, rebuild_owners, write_owners
from .prd_consistency import unreachable_acs as unreachable_acs
from .prd_registry import load_registry as load_prd_registry


# 六项：声明闭集、八问、裁决记录、关系层、里程碑门、属主派生。
CHECK_MODULES: tuple[CheckModule, ...] = (
    CheckModule("declarations", "check"),
    CheckModule("checklist", "check"),
    CheckModule("decision", "check"),
    CheckModule("drawing_relations", "check_relations"),
    CheckModule("prd_revision", "check_milestone"),
    CheckModule("ownership", "check_registration"),
)


def run_attached_checks(
    block: dict[str, Any], findings: list[dict[str, str]], root: str | Path = "."
) -> list[str]:
    """按 ``CHECK_MODULES`` 调用已就位的检查器，返回缺失的模块名列表。

    检查器统一签名 ``(block, findings, root)``：``root`` 是 ``--root`` 指定的项目根，
    检查器不得依赖进程 cwd（F6）。
    """
    missing: list[str] = []
    for spec in CHECK_MODULES:
        function = load_checker(spec)
        if function is None:
            missing.append(spec.module)
            continue
        function(block, findings, root)
    return missing


def load_cross_drawings(
    root: str | Path = ".",
    events: Iterable[dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """每张已注册图**最新 revision** 的可信任务表（跨图依赖 ``DRW-xxxx/Txx`` 的对照）。

    只收 ``_read_referenced_drawing`` 核得过账本事件的内容（产物字节对 ``json_hash``、
    ``drawing_hash`` 对同一事件）；读不到/核不过的图不进表，由
    ``E_DEPEND_UNKNOWN_DRAWING`` 按“目标不存在”拒绝——不拿未注册内容当依赖证据。
    """
    latest: dict[str, int] = {}
    for entry in load_registry(root):
        if not is_dict(entry):
            continue
        drawing_id, revision = entry.get("drawing_id"), entry.get("revision")
        if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
            continue
        if revision > latest.get(drawing_id, -1):
            latest[drawing_id] = revision
    index = _validated_index(events)
    result: dict[str, dict[str, Any]] = {}
    for drawing_id in sorted(latest):
        data = _read_referenced_drawing(Path(root), drawing_id, latest[drawing_id], index)
        if data is None:
            continue
        result[drawing_id] = {
            "revision": data.get("revision"),
            "drawing_hash": data.get("drawing_hash"),
            "tasks": items(data.get("tasks")),
        }
    return result


def validate_machine(
    block: dict[str, Any],
    *,
    stage: str = "full",
    prd_block: Any = None,
    registry_entries: Iterable[dict[str, Any]] | None = None,
    ledger_events: Iterable[dict[str, Any]] | None = None,
    artifact_dir: str | Path | None = None,
    prd_registry_entries: Iterable[dict[str, Any]] | None = None,
    referenced_drawings: Mapping[str, dict[str, Any]] | None = None,
    registered_entrypoints: Iterable[Mapping[str, Any]] | None = None,
    milestone_after: Mapping[str, Sequence[str]] | None = None,
    cross_drawings: Mapping[str, dict[str, Any]] | None = None,
    missing_checkers: list[str] | None = None,
    root: str | Path = ".",
    strict: bool = True,
    advisories: list[str] | None = None,
    now: str | None = None,
    today: date | None = None,
    require_review_record: bool = False,
    receipt=None,
    run_debt_day: date | None = None, run_debt_data: run_debt.RunDebt | None = None,
) -> list[dict[str, str]]:
    """校验机器块。

    ``run_debt_day`` 可独立指定 RUN-DEBT 日期；注册门传入锁内时点的日期。
    - ``registry_entries``：``drawings/REGISTRY.json`` 的条目；``None`` 表示跳过
      版本核对（表驱动测试用），空列表表示“还没有任何图纸”。
    - ``ledger_events`` / ``artifact_dir``：传 ``None`` 跳过对应一侧的核对。
    - ``referenced_drawings``：``@4`` 被引用图内容，传 ``None`` 则引用侧报未知。
    - ``missing_checkers``：传入列表时收集未就位的检查器，供注册门禁判定六项。
    - ``root``：项目根；检查器统一按它定位，不看进程 cwd（F6）。
    - ``strict``：REQ-64 的严格门。默认开，阻断并点名 PRD 里不可达的 AC。
    """
    if run_debt_day is None:
        today = verdict_day(now, today)
    if stage not in {"list", "full"}:
        raise ValueError(f"未知阶段：{stage}")

    findings: list[dict[str, str]] = []
    check_structure(block, stage, findings)
    if findings:  # 结构错短路，避免后续检查产生噪音
        return findings

    check_ids(block, findings)
    confirmed = _check_ledger_revision(block, ledger_events, findings)
    check_revision(block, registry_entries, findings, ledger_confirms=confirmed)
    absent = run_attached_checks(block, findings, root)
    if missing_checkers is not None:
        missing_checkers.extend(absent)
    prd_versions = {
        entry.get("revision")
        for entry in (prd_registry_entries or ())
        if is_dict(entry) and isinstance(entry.get("revision"), int)
    }
    run_checks(
        block,
        prd_block,
        findings,
        known_codes=KNOWN_REJECT_CODES, prd_versions=prd_versions,
        referenced_drawings=referenced_drawings,
        registry_entries=registry_entries,
        registered_entrypoints=registered_entrypoints,
        milestone_after=milestone_after,
        ledger_events=ledger_events,
        cross_drawings=cross_drawings,
        resolve_target=test_target_resolver(root),
        root=root,
        advisories=advisories,
        now=now, today=today, require_review_record=require_review_record, receipt=receipt, run_debt_day=run_debt_day, run_debt_data=run_debt_data,
    )
    if strict:
        findings.extend(_unreachable_ac_findings(block, prd_block, root))
    check_prd_consistency(
        block,
        prd_block,
        ledger_events,
        artifact_dir,
        prd_registry_entries,
        findings,
    )
    if stage == "full":
        check_confirmation(block, findings)
    return findings


def _check_ledger_revision(
    block: dict[str, Any],
    events: Iterable[dict[str, Any]] | None,
    findings: list[dict[str, str]],
) -> bool:
    """账本也是图纸版本的判据：同版本不同哈希必须拒绝，不能靠 registry 缺失绕过。

    返回账本是否已确认当前块（同 id / rev / hash）；registry 冲突由注册门禁判定。
    """
    if events is None:
        return False
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    current = drawing_hash(block) if is_dict(block) else ""
    for event in events:
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        if payload.get("drawing_id") != drawing_id or payload.get("revision") != revision:
            continue
        if payload.get("drawing_hash") != current:
            add(
                findings,
                "E_REVISION_REWRITTEN",
                "/revision",
                f"账本已有 {drawing_id} rev{revision} 且 drawing_hash 不同；同版本不许改写",
            )
            return False
        return True
    return False


_FROZEN_MESSAGE = "该里程碑已收口（冻结），要改先 operator.override 并重新收口"

def _milestone_frozen(block: dict[str, Any], events: Sequence[dict[str, Any]]) -> bool:
    """已收口里程碑冻结本块：仅精确重放或合规 override 放行。"""
    pairs = [(e.get("type"), e.get("payload")) for e in events if is_dict(e.get("payload"))]
    if not is_str(m := block.get("milestone")) or m not in {
            p.get("milestone_id") for t, p in pairs if t == "milestone.closed"}:
        return False
    exact = any(t == "drawing.validated" and (p.get("drawing_id"), p.get("revision"), p.get("drawing_hash"))
                == (block.get("drawing_id"), block.get("revision"), drawing_hash(block)) for t, p in pairs)

    def override_ok(p: dict[str, Any]) -> bool:
        return (is_dict(p.get("scope")) and p["scope"].get("drawing_id") == block.get("drawing_id")
                and ("revision" not in p["scope"] or (type(p["scope"]["revision"]) is int and p["scope"]["revision"] == block.get("revision")))
                and all(is_str(p.get(k)) and p[k].strip() for k in ("reason", "capability_ref")))
    return not exact and not any(t == "operator.override" and override_ok(p) for t, p in pairs)


def drawing_closed(block: dict[str, Any], events: Sequence[dict[str, Any]]) -> bool:
    """图是否已收口且本块不是那次已注册的精确重放。

    ``drawing.reopened`` 出现在最近一次 ``drawing.closed`` 之后时，本图重新取得写权，
    不再判冻结（REQ-74）；之后若又收口，则以新的 ``drawing.closed`` 为准。
    精确重放仍不算“再改”，但重开优先：重开后同一份块也不再被冻结。
    """
    state = reopen_state(block, events)
    if not state.closed or state.reopened:
        return False
    drawing_id = block.get("drawing_id")
    replay = any(
        e.get("type") == "drawing.validated"
        and isinstance(e.get("payload"), dict)
        and e["payload"].get("drawing_id") == drawing_id
        and e["payload"].get("revision") == block.get("revision")
        and e["payload"].get("drawing_hash") == drawing_hash(block)
        for e in events
    )
    return not replay


def check_file(
    path: str | Path, *, stage: str = "full", root: str | Path = ".",
    require_checks: bool = False, strict: bool = True, advisories: list[str] | None = None,
    now: str | None = None, today: date | None = None, register: bool = True,
    waiver_seq: int | None = None, expected_finding_hash: str | None = None,
    require_review_record: bool = False, sign=None,
) -> list[dict[str, str]]:
    """校验图纸；CLI check 不取写锁，也不提交注册。"""
    if now is not None and today is not None:
        verdict_day(now, today)
    source = Path(path).read_bytes()
    block, parse_findings = parse_document_bytes(source)
    if block is None or parse_findings:
        return parse_findings
    if stage == "list":
        prd_block, prd_findings = read_prd_block(root, block)
        if prd_findings:
            return prd_findings
        ledger = Ledger(root)
        events = ledger.verified_events()
        return prd_findings + run_with_reason(None, block, lambda: validate_machine(
            block,
            stage="list",
            prd_block=prd_block,
            registry_entries=load_registry(root),
            ledger_events=events,
            artifact_dir=Path(root) / "prd",
            prd_registry_entries=load_prd_registry(root),
            referenced_drawings=load_referenced_drawings(block, root, events),
            registered_entrypoints=load_registered_entrypoints(
                root, events, exclude_drawing_id=block.get("drawing_id")
            ),
            milestone_after=load_milestone_after(root),
            cross_drawings=load_cross_drawings(root, events),
            root=root,
            strict=strict,
            advisories=advisories,
            now=now, run_debt_day=today,
        ))

    base = Path(root).resolve()
    prd_block, prd_findings = read_prd_block(base, block)
    ledger = Ledger(base)
    if not register:
        events = ledger.verified_events()
        if _milestone_frozen(block, events):
            return [drawing_finding("E_MILESTONE_NOT_READY", "/milestone", f"{block.get('milestone')}：{_FROZEN_MESSAGE}")]
        if drawing_closed(block, events):
            return [drawing_finding("E_SCOPE_FROZEN", "/drawing_id", "图已收口；要改先 operator 授权重开（drawing.reopened）")]
        entries = load_registry(base)
        missing: list[str] = []
        findings = prd_findings + run_with_reason(None, block, lambda: validate_machine(
            block, stage="full", prd_block=prd_block, registry_entries=entries, ledger_events=events,
            artifact_dir=base / "prd", prd_registry_entries=load_prd_registry(base),
            referenced_drawings=load_referenced_drawings(block, base, events),
            registered_entrypoints=load_registered_entrypoints(base, events, exclude_drawing_id=block.get("drawing_id")),
            milestone_after=load_milestone_after(base), cross_drawings=load_cross_drawings(base, events),
            missing_checkers=missing, root=base, strict=strict, advisories=advisories,
            now=now, run_debt_day=today, require_review_record=require_review_record,
        ))
        if not _registered_here(base, block, events):
            delta, _ = revision_delta(base, block, events)
            findings.extend(delta)
        return findings

    pref_vis, expected_head, pref_now = registration_transaction.preflight_visible(ledger)
    waiver = _prepare_waiver(base, ledger, block, waiver_seq, source=Path(path)) if waiver_seq is not None else None
    moment_iso = pref_now.isoformat()
    archive_source, signed_from, receipt_findings, prep_box = source, None, [], []
    if sign is not None:
        block, signed_from = drawing_rituals.verify_signed_source(source, block, pref_now, pref_vis, sign)
        if signed_from is None:
            return drawing_rituals.confirmation_refusal()
        archive_source = signed_from.archived
    if _milestone_frozen(block, pref_vis):
        return [drawing_finding("E_MILESTONE_NOT_READY", "/milestone", f"{block.get('milestone')}：{_FROZEN_MESSAGE}")]
    if drawing_closed(block, pref_vis):
        return [drawing_finding("E_SCOPE_FROZEN", "/drawing_id", "图已收口；要改先 operator 授权重开（drawing.reopened）")]
    verify = drawing_rituals.candidate_receipt(base, path, source, pref_vis, moment_iso, prepared_out=prep_box)
    def receipt(candidate, legacy_required):
        receipt_findings.extend(verify(candidate, legacy_required))
        return [dict(row) for row in receipt_findings]
    debt_data = run_debt.load(base)
    with ledger_store.visible_read_scope(base, pref_vis):
        entries = load_registry(base)
        missing = []
        findings = prd_findings + run_with_reason(None, block, lambda: validate_machine(
            block, stage="full", prd_block=prd_block, registry_entries=entries, ledger_events=pref_vis,
            artifact_dir=base / "prd", prd_registry_entries=load_prd_registry(base),
            referenced_drawings=load_referenced_drawings(block, base, pref_vis),
            registered_entrypoints=load_registered_entrypoints(base, pref_vis, exclude_drawing_id=block.get("drawing_id")),
            milestone_after=load_milestone_after(base), cross_drawings=load_cross_drawings(base, pref_vis),
            missing_checkers=missing, root=base, strict=strict, advisories=advisories,
            now=moment_iso, run_debt_day=pref_now.date(), run_debt_data=debt_data, require_review_record=require_review_record, receipt=receipt,
        ))
        record: dict[str, Any] | None = None
        if not _registered_here(base, block, pref_vis):
            delta, record = revision_delta(base, block, pref_vis)
            findings.extend(delta)
        elif isinstance(block.get("revision"), int) and block["revision"] >= 2:
            _, record = revision_delta(base, block, pref_vis)
        findings, adj = gate_adjudication.fold_drawing_findings(pref_vis, findings, block=block, current_hash=drawing_hash(block), check_at=moment_iso)
        if is_blocking(receipt_findings):
            return findings + adj + [row for row in receipt_findings if row not in findings]
        w_pay = waiver[1]["payload"] if waiver is not None else None
        hmap = drawing_rituals.waivable_finding_hashes(base, block, day=pref_now.date(), debt=debt_data) if waiver is not None else {}
        if waiver is None and is_blocking(findings):
            return findings
        if waiver is not None and (not expected_finding_hash or not str(expected_finding_hash).strip()):
            _verify_drawing_waiver(base, pref_vis, waiver, expected_finding_hash=expected_finding_hash, check_at=moment_iso, require_registered=False)
        if is_blocking(findings) and any(f.get("severity") == "block" and f.get("code") != (w_pay or {}).get("finding_code") for f in findings):
            return findings
        register_check(block, events=pref_vis, entries=entries, missing=missing, require_checks=require_checks, findings=findings)
        findings, adj2 = gate_adjudication.fold_drawing_findings(pref_vis, findings, block=block, current_hash=drawing_hash(block), check_at=moment_iso)
        if (waiver is not None or adj or adj2) and Path(path).read_bytes() != source:
            raise LedgerError("注册候选正本已漂移", code="E_HEAD_MISMATCH")
        if waiver is not None:
            _verify_drawing_waiver(base, pref_vis, waiver, expected_finding_hash=expected_finding_hash, check_at=moment_iso, require_registered=False)
            for f in findings:
                if drawing_rituals.finding_matches_waiver(f, w_pay, expected_finding_hash, hmap):
                    f["severity"], f["waived_by_seq"] = "waived", waiver[1]["seq"]
        if is_blocking(findings):
            return findings
        findings.extend([*adj, *adj2])
    payload = _validated_payload(block, sha256_hex(artifact_bytes(block)), reason="scope" if record else None, scope_change=record)
    already_vis = matching_registration(pref_vis, payload["drawing_id"], payload["revision"], payload["drawing_hash"])
    prep_rc = None if already_vis is not None else (prep_box[-1] if prep_box else registration_transaction.prepare_receipt(
        base, kind="drawing", artifact_id=payload["drawing_id"], revision=payload["revision"], digest=payload["drawing_hash"], path=path, snapshot=source,
        pins=review_record_gate.drawing_review_pins(block), scope=drawing_arch_pin._review_scope(block), legacy_required=False, events=pref_vis, at=moment_iso,
    ))
    commit_err = drawing_rituals.commit_drawing_tx(
        base, ledger, block, payload, archive_source, expected_head=expected_head, prep_receipt=prep_rc, signed_from=signed_from, frozen_fn=_milestone_frozen,
        closed_fn=drawing_closed, waiver=waiver, expected_finding_hash=expected_finding_hash, run_debt_data=debt_data, rebuild_owners_fn=lambda blocks, r: rebuild_owners(blocks, root=r),
    )
    return findings + commit_err


def _validated_payload(
    block: dict[str, Any],
    json_hash: str,
    *,
    reason: str | None = None,
    scope_change: dict[str, Any] | None = None,
    milestone: bool = True,
) -> dict[str, Any]:
    prd = block["prd"]
    payload: dict[str, Any] = {
        "drawing_id": block["drawing_id"],
        "revision": block["revision"],
        "drawing_hash": drawing_hash(block),
        "json_hash": json_hash,
        "prd": {"id": prd["id"], "rev": prd["rev"], "hash": prd["hash"]},
        "task_ids": sorted(
            task["task_id"] for task in block["tasks"] if is_str(task.get("task_id"))
        ),
    }
    # REQ-34/35：milestone 是下一版差集门的可信比较面（账本封装 hash 覆盖），
    # 只有 amend 才带 reason / scope_change；普通 check 的幂等键不变。
    if milestone and is_str(block.get("milestone")):
        payload["milestone"] = block["milestone"]
    if reason is not None:
        payload["reason"] = reason
    if scope_change is not None:
        payload["scope_change"] = scope_change
    return payload


def _registry_entry(block: dict[str, Any], payload: dict[str, Any], at: str) -> dict[str, Any]:
    """registry 条目：只是索引（真值是账本事件），按 (id, rev) 追加。"""
    return {
        "drawing_id": payload["drawing_id"],
        "revision": payload["revision"],
        "drawing_hash": payload["drawing_hash"],
        "prd_hash": payload["prd"]["hash"],
        "at": at,
    }


# ---------------------------------------------------------------- 差集门与 amend（REQ-34/35/38）

#: 真实派工事件（B3 ``codist.dispatch`` 的 producer）：任务号在 ``payload.target``。
DISPATCH_EVENTS = ("dispatch.requested", "dispatch.ended")

#: 台账里算“已派发/已受理”的事件类型（REQ-34 的冻结集合）。
#: 派工的两半都在集合里：requested 直接带 target；ended 的 target 靠配对表回查。
FROZEN_EVENTS = ("task.activated", "task.completed", "task.accepted", *DISPATCH_EVENTS)


def _dispatch_targets(events: Iterable[dict[str, Any]]) -> dict[str, str]:
    """``dispatch_id → 任务号``：只从真实 ``dispatch.requested`` 的 ``payload.target`` 建表。

    ``dispatch.ended`` 的 payload 按 B3 契约没有 target（只有 outcome / exit_code /
    error_class / excerpt / tier / blocked_code），要靠 ``dispatch_id`` 配对回查；
    ``object.id`` 是 dispatch_id，永远不能拿它当任务号。
    """
    targets: dict[str, str] = {}
    for event in events:
        if not is_dict(event) or event.get("type") != "dispatch.requested":
            continue
        payload = event.get("payload") if is_dict(event.get("payload")) else {}
        obj = event.get("object") if is_dict(event.get("object")) else {}
        if obj.get("kind") != "dispatch":
            continue
        dispatch_id, target = payload.get("dispatch_id"), payload.get("target")
        if is_str(dispatch_id) and is_str(target) and target:
            targets.setdefault(dispatch_id, target)
    return targets


def _frozen_task_id(
    event: dict[str, Any], dispatch_targets: Mapping[str, str]
) -> str | None:
    """一条冻结相关事件指向的任务号——**任务号字段只在这里解析**。

    两种 producer 口径并存，按以下顺序解析（都只认非空字符串）：

    1. **真实派工事件**（``codist.dispatch`` 的 B3 producer）：``type`` 是
       ``dispatch.requested`` / ``dispatch.ended`` 且 ``object.kind == "dispatch"``；
       任务号是 ``payload.target``。``dispatch.ended`` 的 payload 没有 target，
       按 payload（或 object）里的 ``dispatch_id`` 从 :func:`_dispatch_targets`
       的配对表回查 requested 半对。
    2. **旧口径 / 任务事件**：``payload.task_id``（``task.activated`` /
       ``task.completed`` / ``task.accepted``，以及历史上把任务号写进 dispatch
       payload 的夹具）；payload 缺字段时退回 ``object.kind == "task"`` 的 ``object.id``。

    两条都不命中返回 ``None``（该事件不冻结任何任务）。dispatch 事件的
    ``object.id`` 是 dispatch_id，不是任务号，不能当任务号用。
    """
    payload = event.get("payload") if is_dict(event.get("payload")) else {}
    obj = event.get("object") if is_dict(event.get("object")) else {}
    if event.get("type") in DISPATCH_EVENTS and obj.get("kind") == "dispatch":
        target = payload.get("target")
        if is_str(target) and target:
            return target
        dispatch_id = payload.get("dispatch_id")
        if not is_str(dispatch_id):
            dispatch_id = obj.get("id")
        paired = dispatch_targets.get(dispatch_id) if is_str(dispatch_id) else None
        if is_str(paired) and paired:
            return paired
    task_id = payload.get("task_id")
    if is_str(task_id) and task_id:
        return task_id
    if obj.get("kind") == "task":
        fallback = obj.get("id")
        if is_str(fallback) and fallback:
            return fallback
    return None


def _frozen_tasks(events: Iterable[dict[str, Any]], drawing_id: str) -> set[str]:
    """上一版被冻结任务号：已被派发/激活/受理/派工请求触达过的 task_id。

    任务号字段的两种口径在 :func:`_frozen_task_id` 一处解析；这里只做 drawing
    归属过滤。派工事件不带 ``drawing_id``，其 target 按任务号**全局冻结**：
    宁可多冻一个同名任务，也不能让真实派工漏出冻结集。
    """
    events = list(events)
    dispatch_targets = _dispatch_targets(events)
    frozen: set[str] = set()
    for event in events:
        if not is_dict(event) or event.get("type") not in FROZEN_EVENTS:
            continue
        payload = event.get("payload") if is_dict(event.get("payload")) else {}
        task_id = _frozen_task_id(event, dispatch_targets)
        owner = payload.get("drawing_id")
        if is_str(task_id) and owner in (None, drawing_id):
            frozen.add(task_id)
    return frozen


def _registered_here(
    root: str | Path, block: dict[str, Any], events: Iterable[dict[str, Any]]
) -> bool:
    """当前 ``(drawing_id, revision, drawing_hash)`` 是否已登记：是就跳过差集门。"""
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        return False
    try:
        digest = drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        return False
    if matching_registration(events, drawing_id, revision, digest) is not None:
        return True
    for entry in load_registry(root):
        if (
            is_dict(entry)
            and entry.get("drawing_id") == drawing_id
            and entry.get("revision") == revision
        ):
            return entry.get("drawing_hash") == digest
    return False


def revision_delta(
    root: str | Path, block: dict[str, Any], events: Iterable[dict[str, Any]]
) -> tuple[list[dict[str, str]], dict[str, Any] | None]:
    """普通升 revision 的差集门（REQ-34/35）：冻结任务不许丢，scope 缩减要留去向。

    读不到上一版的已注册产物就 fail-closed：``E_REVISION_DROPS_ACCEPTED`` 并拒绝提交，
    不拿当前工作树的同名块冒充上一版（D-02）。返回值第二项是这一版的范围记录：
    scope 真有增删时，普通升版的 ``drawing.validated`` 也必须带它（REQ-35
    “每次变更留一条范围记录”），没有增删就是 ``None``。
    """
    findings: list[dict[str, str]] = []
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or revision < 2:
        return findings, None
    prior = prior_revision(root, drawing_id, revision - 1, events=events)
    frozen = _frozen_tasks(events, drawing_id)
    if prior is None:
        add(
            findings,
            "E_REVISION_DROPS_ACCEPTED",
            "/revision",
            f"读不到 {drawing_id} rev{revision - 1} 的已注册产物；差集门没有比较对象，"
            "不能证明已派发/已受理任务没被删。先补齐上一版产物或重跑那次 check",
        )
        return findings, None
    accepted_freeze(prior, block, frozen, findings)
    record = scope_delta(prior, block, frozen, findings)
    if not record["added_refs"] and not record["removed_refs"]:
        record = None
    return findings, record


def _full_findings(
    block: dict[str, Any],
    root: str | Path,
    events: Iterable[dict[str, Any]],
    *,
    today: date | None,
    now: str | None,
    strict: bool = True,
    receipt=None,
    run_debt_day: date | None = None, run_debt_data: run_debt.RunDebt | None = None,
) -> list[dict[str, str]]:
    """与 ``check_file`` 的 full 分支同一套校验（不含收口/冻结与提交）。"""
    prd_block, prd_findings = read_prd_block(root, block)
    entries = load_registry(root)
    missing: list[str] = []
    findings = validate_machine(
        block,
        stage="full",
        prd_block=prd_block,
        registry_entries=entries,
        ledger_events=events,
        artifact_dir=Path(root) / "prd",
        prd_registry_entries=load_prd_registry(root),
        referenced_drawings=load_referenced_drawings(block, root, events),
        registered_entrypoints=load_registered_entrypoints(
            root, events, exclude_drawing_id=block.get("drawing_id")
        ),
        milestone_after=load_milestone_after(root),
        cross_drawings=load_cross_drawings(root, events),
        missing_checkers=missing,
        root=root,
        strict=strict,
        now=now, today=today, receipt=receipt, run_debt_day=run_debt_day, run_debt_data=run_debt_data,
    )
    findings = prd_findings + findings
    register_check(
        block,
        events=events,
        entries=entries,
        missing=missing,
        require_checks=False,
        findings=findings,
    )
    return findings


#: ``drawing amend`` 的三种理由（REQ-38 / REQ-155）。
AMEND_REASONS = ("repair", "scope", "align")


def _amend_drops(prior: dict[str, Any], block: dict[str, Any], events: list[dict[str, Any]]) -> dict[str, str]:
    drawing_id, revision = prior["drawing_id"], prior["revision"]
    context = DrawingContext()
    accepted_events = []
    for event in events:
        context.record(event)
        if event["type"] != "task.accepted":
            continue
        scope = context.task_registration(event["object"], event["payload"])
        if scope and (scope.registration["drawing_id"], scope.registration["revision"]) == (drawing_id, revision):
            accepted_events.append(event)
    before, after = _task_map(prior), _task_map(block)
    return {
        task_id: "被删" if task_id not in after else "块变了"
        for task_id in sorted(_frozen_tasks(accepted_events, drawing_id) & before.keys())
        if task_id not in after or _subst(before[task_id]) != _subst(after[task_id])
    }


def amend_findings(
    block: dict[str, Any],
    *,
    reason: str,
    of: Any,
    root: str | Path,
    events: Iterable[dict[str, Any]],
    today: date | None = None,
    now: str | None = None,
    ack_drop_accepted: bool = False,
    strict: bool = True,
    receipt=None,
    run_debt_day: date | None = None, run_debt_data: run_debt.RunDebt | None = None,
) -> tuple[list[dict[str, str]], dict[str, Any] | None, list[str]]:
    """``amend`` 的差集门 + 完整 full 校验；返回 findings、范围记录与丢受理任务号。

    差集门先判：``--of`` 必须正好是候选块的上一版，且上一版必须是**已注册**产物。
    ``repair`` 走 ``amend_delta``（只许新增 repair/fix-only、traces 不许越界）；
    ``scope`` 走 ``scope_delta``（缩减免不了 removed_refs 四段去向）。
    """
    findings: list[dict[str, str]] = []
    if reason not in AMEND_REASONS:
        raise ValueError(f"--reason 只能是 {' / '.join(AMEND_REASONS)}")
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int) or isinstance(revision, bool):
        add(findings, "E_REVISION_NOT_MONOTONIC", "/revision", "amend 需要 drawing_id 与整数 revision")
        return findings, None, []
    expected = revision - 1
    if not isinstance(of, int) or isinstance(of, bool) or of != expected:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            f"--of 必须是上一版 rev{expected}（候选块声明 rev{revision}，实际 --of {of!r}）",
        )
        return findings, None, []
    events = list(events)
    prior = prior_revision(root, drawing_id, expected, events=events)
    if prior is None:
        add(
            findings,
            "E_REVISION_NOT_MONOTONIC",
            "/revision",
            f"找不到 {drawing_id} rev{expected} 的已注册产物；amend 不能凭空比对新旧版本",
        )
        return findings, None, []
    if drawing_closed(block, events):
        add(findings, "E_SCOPE_FROZEN", "/drawing_id",
            "图已收口；要 amend 先由 operator 授权重开（drawing.reopened）")
        return findings, None, []
    if _milestone_frozen(block, events):
        add(findings, "E_MILESTONE_NOT_READY", "/milestone",
            f"{block.get('milestone')}：{_FROZEN_MESSAGE}")
        return findings, None, []
    frozen = _frozen_tasks(events, drawing_id)
    if reason == "repair":
        record = amend_delta(prior, block, frozen, findings)
    else:
        if prior.get("milestone") != block.get("milestone"):
            add(findings, "E_SCOPE_FROZEN", "/milestone",
                "scope amend 不能顺手改 milestone；这已经超出变更范围，转 operator")
        # 两种理由共用冻结门：scope amend 同样不许删/改已派发、已受理任务（AC-44）。
        accepted_freeze(prior, block, frozen, findings)
        record = scope_delta(prior, block, frozen, findings)
        if reason == "scope" and not record["added_refs"] and not record["removed_refs"]:
            add(findings, "E_SCOPE_FROZEN", "/scope",
                "--reason scope 必须真的增删 scope；只是修描述请用 --reason repair")
    drops = _amend_drops(prior, block, events)
    if drops and not ack_drop_accepted:
        add(findings, "E_AMEND_DROPS_ACCEPTED", "/tasks",
            "升版会丢失已受理任务：" + "、".join(f"{task_id}（{why}）" for task_id, why in drops.items()))
    if run_debt_day is None:
        today = verdict_day(now, today)
    findings.extend(run_with_reason(reason, block, lambda: _full_findings(
        block, root, events, strict=strict, now=now, today=today, receipt=receipt, run_debt_day=run_debt_day, run_debt_data=run_debt_data,
    )))
    # repair 只写 reason；范围记录是 scope 变更的审计载体（REQ-35/38）。
    return findings, (record if reason == "scope" or (reason == "align" and (record["added_refs"] or record["removed_refs"])) else None), list(drops)


def amend_file(
    path: str | Path,
    *,
    reason: str,
    of: Any,
    today: date | None = None,
    now: str | None = None,
    ack_drop_accepted: bool = False,
    dropped: list[str] | None = None,
    root: str | Path = ".",
    strict: bool = True,
    apply: drawing_rituals.ApplyRequest | None = None,
) -> list[dict[str, str]]:
    """按差集门校验并幂等提交新版本。"""
    if now is not None and today is not None:
        verdict_day(now, today)
    if apply is not None:
        def validate(block, events, at, receipt, run_debt_day):
            return amend_findings(block, reason=reason, of=of, root=root, events=events, strict=True,
                                  now=at, run_debt_day=run_debt_day if run_debt_day is not None else today,
                                  ack_drop_accepted=ack_drop_accepted, receipt=receipt)
        def commit(block, record, tx, source, *, snap_prewritten=True, snap_verified=False):
            return _amend_commit(root, block, tx=tx, reason=reason, scope_change=record, apply_source=source, snap_prewritten=snap_prewritten, snap_verified=snap_verified)
        return drawing_rituals.amend_apply(path, root=root, request=apply, reason=reason, of=of,
                                          validate=validate, commit=commit, archive=archive_snapshot, dropped=dropped)
    base = Path(root).resolve()
    source = Path(path).read_bytes()
    block, parse_findings = parse_document_bytes(source)
    if block is None or parse_findings:
        return parse_findings
    ledger = Ledger(base)
    pref_vis, expected_head, pref_now = registration_transaction.preflight_visible(ledger)
    debt_data = run_debt.load(base)
    moment_iso, prep_box = pref_now.isoformat(), []
    receipt = drawing_rituals.candidate_receipt(base, path, source, pref_vis, moment_iso, prepared_out=prep_box)
    with ledger_store.visible_read_scope(base, pref_vis):
        findings, record, drops = amend_findings(
            block, reason=reason, of=of, root=base, events=pref_vis, strict=strict, now=moment_iso,
            run_debt_day=pref_now.date(), run_debt_data=debt_data, ack_drop_accepted=ack_drop_accepted, receipt=receipt,
        )
    if is_blocking(findings):
        return findings
    append_reason = ("scope" if record else None) if reason == "align" else reason
    payload = _validated_payload(block, sha256_hex(artifact_bytes(block)), reason=append_reason, scope_change=record)
    already_vis = matching_registration(pref_vis, payload["drawing_id"], payload["revision"], payload["drawing_hash"])
    prep_rc = None if already_vis is not None else (prep_box[-1] if prep_box else registration_transaction.prepare_receipt(
        base, kind="drawing", artifact_id=payload["drawing_id"], revision=payload["revision"], digest=payload["drawing_hash"], path=path, snapshot=source,
        pins=review_record_gate.drawing_review_pins(block), scope=drawing_arch_pin._review_scope(block), legacy_required=False, events=pref_vis, at=moment_iso,
    ))
    commit_err = drawing_rituals.commit_drawing_tx(
        base, ledger, block, payload, source, expected_head=expected_head, prep_receipt=prep_rc, frozen_fn=_milestone_frozen,
        closed_fn=drawing_closed, run_debt_data=debt_data, rebuild_owners_fn=lambda blocks, r: rebuild_owners(blocks, root=r),
    )
    if commit_err:
        return findings + commit_err
    if dropped is not None:
        dropped.extend(drops)
    return findings


def _amend_commit(
    root: str | Path, block: dict[str, Any], *, tx: registration_transaction._Transaction,
    reason: str | None, scope_change: dict[str, Any] | None, apply_source: bytes | None = None,
    snap_prewritten: bool = True, snap_verified: bool = False,
) -> bool:
    """供 amend_apply 复用：锁外已写快照 → 锁内有界核验与中央 write_tx → 锁外 Phase C 投影。"""
    base = Path(root).resolve()
    data = artifact_bytes(block)
    payload = _validated_payload(block, sha256_hex(data), reason=reason, scope_change=scope_change)
    did, rev = payload["drawing_id"], payload["revision"]
    actor = drawing_rituals.registration_actor(apply_source=apply_source)
    obj = {"kind": "drawing", "id": did, "rev": rev}
    snap_json = base / "drawings" / f"{did}.rev{rev}.json"
    matching = matching_registration(tx.events, did, rev, payload["drawing_hash"])
    if matching is None:
        if not snap_prewritten:
            raise LedgerBusy("待生效文档评审切换点先于当前时钟，拒绝锁内写快照")
        if not snap_verified:
            ok_j, msg_j = drawing_archive.verify_bounded_sha256(snap_json, payload["json_hash"])
            ok_a, msg_a = (drawing_archive.verify_bounded_sha256(base / drawing_archive.ARCHIVE_DIR / f"{did}.rev{rev}.md", sha256_hex(apply_source)) if apply_source is not None else (True, ""))
            if not ok_j or not ok_a:
                raise LedgerError(f"E_REGISTRY_MISMATCH: {msg_j or msg_a}", code="E_HEAD_MISMATCH")
        outcome = tx.commit("drawing.validated", actor, obj, payload)
    else:
        if not snap_verified or matching["payload"]["json_hash"] != payload["json_hash"]:
            ok_j, msg_j = drawing_archive.verify_bounded_sha256(snap_json, matching["payload"]["json_hash"])
            if not ok_j:
                raise LedgerError(f"E_REGISTRY_MISMATCH: {msg_j}", code="E_HEAD_MISMATCH")
        outcome = tx.replay_visible("drawing.validated", actor, obj, payload)
    _event, already = registration_transaction.unwrap_registration_outcome(outcome)
    assert tx.view is not None
    visible_after, tx_moment = [ledger_time_view.thaw_value(e) for e in tx.view.visible], tx.moment
    tx.add_post_commit(lambda: drawing_archive.publish_drawing_projections(
        base, visible_after, target_id=did, target_rev=rev, archive_source=apply_source, replayed=already,
        rebuild_owners_fn=lambda blocks, r: rebuild_owners(blocks, root=r), min_cutoff=tx_moment, read_clock=tx._ledger._read_clock,
        read_verified_ledger=lambda b: ledger_store._LedgerHead.verified_events(Ledger(b))))
    return not already


class _ArgumentParser(argparse.ArgumentParser):
    """用法错误返回 3，不占用 2（2 表示校验拒绝）。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 调用
        raise ValueError(message)


def _print_findings(findings: list[dict[str, str]], as_json: bool, *, stream: TextIO | None = None) -> None:
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2), file=stream)
        return
    if not findings:
        print("pass", file=stream)
        return
    rows = terminal_rows()
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}", file=stream)
        row = rows.get(item["code"])
        if row is not None:
            print(f"  fix: {row['fix']}", file=stream)


class DrawingStateError(ValueError):
    """图的收口/重开状态不允许这次写入（与参数错误区分，CLI 退 2）。"""

def _drawing_events(
    events: Iterable[dict[str, Any]], event_type: str, drawing_id: str
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for event in events:
        payload = event.get("payload") if is_dict(event) else None
        if (
            is_dict(event)
            and event.get("type") == event_type
            and is_dict(payload)
            and payload.get("drawing_id") == drawing_id
        ):
            result.append(event)
    return result

def _scope_values(scope: Sequence[str] | None) -> list[str]:
    if scope is None:
        return []
    if isinstance(scope, str):
        raise ValueError("scope 必须是字符串数组，不能是单个字符串")
    values = list(scope)
    if any(not is_str(item) or not item.strip() for item in values):
        raise ValueError("scope 的每一项都必须是非空字符串（任务号或路径）")
    return [item.strip() for item in values]

def _handover_snapshot(block: dict[str, Any]) -> list[dict[str, str]]:
    """收口时记下写权去向：重开后判定“抢回已交模块”要靠当时的快照。"""
    return [
        {
            "module": entry.module,
            "to_drawing": entry.to_drawing,
            "to_task": entry.to_task,
            "capability_ref": entry.capability_ref,
        }
        for entry in handover_entries(block)
    ]

def _registered_block(events: Sequence[dict[str, Any]], block: dict[str, Any]) -> dict[str, Any] | None:
    """``(drawing_id, revision, drawing_hash)`` 已在账本登记，才允许收口。"""
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        return None
    try:
        digest = drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        return None
    return next((
        event for event in reversed(events) if is_dict(event)
        and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == digest
    ), None)


def _latest_validated_revision(
    events: Iterable[dict[str, Any]], drawing_id: str
) -> int | None:
    revisions = [
        event["payload"].get("revision")
        for event in events
        if is_dict(event)
        and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and isinstance(event["payload"].get("revision"), int)
    ]
    return max(revisions) if revisions else None

def _closing_task_id(block: dict[str, Any]) -> str | None:
    """本图的收口任务：最后一个 integration，否则最后一个任务。"""
    tasks = [
        task for task in (block.get("tasks") if isinstance(block.get("tasks"), list) else [])
        if is_dict(task) and is_str(task.get("task_id"))
    ]
    if not tasks:
        return None
    integrations = [task for task in tasks if task.get("kind") == "integration"]
    return (integrations[-1] if integrations else tasks[-1]).get("task_id")

def _accepted_task(
    events: Sequence[dict[str, Any]], drawing_id: str, task_id: str
) -> dict[str, Any] | None:
    """账本里是否有该图该任务的 ``task.accepted``（object.id 或 payload.drawing_id 归属）。"""
    for event in reversed(events):
        if not is_dict(event) or event.get("type") != "task.accepted":
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("task_id") != task_id:
            continue
        # 与 plan_model.task_state 同一口径：旧格式缺 drawing_id 时按全局受理，
        # 不能同一条合法事件在进度视图算 accepted、在收口门算未受理。
        if payload.get("drawing_id") in (None, drawing_id):
            return event
    return None


HISTORICAL_CLOSE_MANIFEST = Path("dispatch/M9/historical-close/manifest.json")
HISTORICAL_CLOSE_IDS = frozenset(f"DRW-{number:04d}" for number in range(1, 23) if number != 6)
HISTORICAL_CLOSE_SCOPE = "historical_close@1"
DEFAULT_CLOSE_BASIS = "accepted_task"

def _superseded_close_basis(events: Sequence[dict[str, Any]], drawing_id: str,
                            closing: str | None) -> dict[str, Any]:
    registered: dict[str, dict[str, Any]] = {}
    task_events: dict[tuple[str, str], dict[str, Any]] = {}
    for event in events:
        payload = event["payload"]
        if event["type"] == "drawing.validated":
            owner = payload["drawing_id"]
            if owner not in registered or payload["revision"] >= registered[owner]["revision"]:
                registered[owner] = payload
        elif event["type"] in plan_model.TASK_STATES and (owner := lifecycle_owner(event)):
            task_events[owner, payload["task_id"]] = event
    current = (drawing_id, closing) if closing is not None else None
    seen: set[tuple[str, str]] = set()
    skipped: list[int] = []
    while current is not None:
        if current in seen:
            raise DrawingStateError("收口任务的替代链成环")
        seen.add(current)
        owner, task_id = current
        if task_id not in registered.get(owner, {}).get("task_ids", ()):
            break
        event = task_events.get(current)
        if event is None:
            break
        if skipped and event["type"] == "task.accepted":
            return {"kind": "superseded_chain", "skipped_seqs": skipped, "accepted_seq": event["seq"]}
        if event["type"] != "task.skipped" or event["payload"].get("kind") != "superseded":
            break
        skipped.append(event["seq"])
        current = plan_model.split_ref(event["payload"]["superseded_by"], owner)
    raise DrawingStateError("收口任务必须 skipped(superseded)，替代链须完整并以已受理任务收口")

def _historical_close_basis(root: Path, events: Sequence[dict[str, Any]],
                            block: dict[str, Any], registered: dict[str, Any],
                            capability_ref: str, at: str) -> dict[str, Any]:
    drawing_id, milestone = block["drawing_id"], block.get("milestone")
    if drawing_id not in HISTORICAL_CLOSE_IDS:
        raise DrawingStateError("前账本关图只适用于已确认的 21 张历史图")
    used_grants = set()
    for event in events:
        payload = event["payload"]
        prior_basis = payload.get("basis", {}) if event["type"] == "drawing.closed" else {}
        if prior_basis.get("kind") == "historical_pre_ledger":
            used_grants.add(prior_basis["grant_seq"])
        if not event["type"].startswith(("task.", "dispatch.")):
            continue
        refs = (event["object"]["id"], payload.get("drawing_id"), payload.get("target"))
        if any(isinstance(ref, str) and ref.split("/", 1)[0] == drawing_id for ref in refs):
            raise DrawingStateError("前账本关图不允许已有 task.* 或 dispatch.* 事件")
    closed = next((event for event in reversed(events) if event["type"] == "milestone.closed"
                   and event["payload"]["milestone_id"] == milestone), None)
    if closed is None or registered["payload"].get("milestone") not in (None, milestone):
        raise DrawingStateError("前账本关图要求所属里程碑已收口")
    row = {"drawing_id": drawing_id, "revision": block["revision"], "milestone": milestone,
           "drawing_validated_seq": registered["seq"], "milestone_closed_seq": closed["seq"]}
    try:
        raw = (root / HISTORICAL_CLOSE_MANIFEST).read_bytes()
        manifest = json.loads(raw)
        rows = manifest["drawings"]
        ids = [entry["drawing_id"] for entry in rows]
        if (manifest["format"] != 1 or manifest["kind"] != HISTORICAL_CLOSE_SCOPE
                or len(ids) != len(HISTORICAL_CLOSE_IDS) or set(ids) != HISTORICAL_CLOSE_IDS
                or next(entry for entry in rows if entry["drawing_id"] == drawing_id) != row):
            raise ValueError("清单与账本证据不一致")
    except (KeyError, OSError, StopIteration, TypeError, ValueError) as exc:
        raise DrawingStateError(f"前账本关图清单无效：{exc}") from exc
    binding = {"manifest_path": HISTORICAL_CLOSE_MANIFEST.as_posix(), "manifest_sha256": sha256_hex(raw)}
    now = datetime.fromisoformat(at)
    recorded, revoked, ambiguous = grant.project_grants(events, now)
    matches = []
    for grant_id, event in recorded.items():
        payload = event["payload"]
        scope = payload.get("scope", {})
        if scope.get("kind") != HISTORICAL_CLOSE_SCOPE:
            continue
        try:
            reason = json.loads(payload["reason"])
        except ValueError:
            continue
        if (isinstance(reason, dict) and all(reason.get(key) == value for key, value in binding.items())
                and set(scope["drawing_ids"]) == HISTORICAL_CLOSE_IDS):
            matches.append((grant_id, event))
    if len(matches) == 1:
        grant_id, event = matches[0]
        payload = event["payload"]
        if (used_grants <= {event["seq"]} and payload["authorization"] == capability_ref and grant_id not in revoked
                and not any(grant_id in row["grant_ids"] for row in ambiguous)
                and ledger_time_view.is_unexpired(payload["expires_at"], at=now)):
            return {"kind": "historical_pre_ledger", "drawing_validated_seq": registered["seq"],
                    "milestone_closed_seq": closed["seq"], "grant_seq": event["seq"]}
    raise DrawingStateError("前账本关图要求一次有效的操作员授权，绑定同一份 21 图清单")

def _waiver_run(root: Path, art: Mapping[str, Any], block: dict[str, Any] | None, events: Sequence[dict[str, Any]],
                payload: Mapping[str, Any], source: Path | None = None, *, check_at: str | None = None,
                ) -> tuple[dict[str, Any], bytes | None, waiver_receipt_model.HostRun, tuple[str, list[str]]]:
    if art.get("kind") != "drawing" or not isinstance(art.get("id"), str): raise LedgerError("图纸宿主复跑要求 drawing 制品", code="E_LEDGER_SCHEMA")
    relative = source.absolute().relative_to(root).as_posix() if source is not None else f"drawings/{art['id']}.md"
    raw = closure.read_repo_file(root, relative)
    cur, errs = parse_document_bytes(raw) if raw is not None else (None, [])
    if cur is None or errs or (block is not None and drawing_hash(cur) != drawing_hash(block)): raise LedgerError("图纸正本缺失、不可解析或与传入块哈希不符", code="E_LEDGER_SCHEMA")
    prd, problems = read_prd_block(root, cur)
    if prd is None or problems: raise LedgerError("图纸引用的 PRD 正本或版本缺失", code="E_LEDGER_SCHEMA")
    cur_art = {"kind": "drawing", "id": cur["drawing_id"], "rev": cur["revision"], "hash": drawing_hash(cur)}
    manual = cur["milestone"], waiver_receipt_model.rerun_spec(cur, prd, payload)["manual_acs"]
    return cur_art, *closure.run_waiver_rerun(root, cur, prd, events, payload, source=relative, check_at=check_at), manual
def _verify_waiver_manual(root: Path, manual: tuple[str, list[str]], at: str) -> None:
    milestone, ac_ids = manual
    if ac_ids and not closure._manual_acs_verified(root, ac_ids, milestone, evidence_waiver._iso_moment(at)):
        raise LedgerError("图纸豁免的人工验收在提交时刻未核验通过", code="E_FIELD_OUT_OF_RANGE")
def host_rerun_receipt(root: str | Path, block: dict[str, Any] | None, events: Sequence[dict[str, Any]], payload: Mapping[str, Any], *, source: Path | None = None, check_at: str | None = None) -> dict[str, Any]:
    return json.loads(_waiver_run(Path(root).resolve(), payload.get("artifact") or {}, block, events, payload, source, check_at=check_at)[2].receipt)
def _waiver_head(events):
    return events[-1]["hash"] if events else ledger_core.ZERO_HASH
def _waiver_check_at(events):
    moment = clock.utc_now()
    return ledger_time_view.compute_write_effective_at(moment, events)[1] if ledger_time_view.foundation_activated_seq(events) is not None else ledger_time_view.format_utc_ms(moment)
def record_evidence_waiver(root: str | Path, payload: dict[str, Any], *, actor: dict[str, str], block: dict[str, Any] | None = None,
                           expected_artifact: Mapping[str, Any] | None = None, expected_finding_hash: str | None = None,
                           at: str | None = None, source: Path | None = None) -> dict[str, Any]:
    root_p, ledger = Path(root).resolve(), Ledger(root)
    if not isinstance(actor, Mapping) or actor.get("role") not in ledger_core.allowed_roles(ledger_core.EVIDENCE_WAIVED):
        return ledger.append(ledger_core.EVIDENCE_WAIVED, dict(actor or {}), {"kind": "drawing"}, payload, at=at)
    if problems := evidence_waiver.payload_violations(payload): raise LedgerError("；".join(problems), code="E_LEDGER_SCHEMA")
    events = ledger.verified_events()
    if at is None and ledger_time_view.foundation_activated_seq(events) is None and (prev := ledger_time_view.classify_suffix(events, ledger_time_view.visible_prefix(events, clock.utc_now()), relevant=lambda _: False, same_write=lambda e: e.get("type") == ledger_core.EVIDENCE_WAIVED and e.get("actor") == dict(actor) and e.get("payload") == payload)[1]) is not None and (expected_artifact is None or dict(expected_artifact) == payload["artifact"]) and (expected_finding_hash is None or expected_finding_hash == payload.get("finding_hash")): return prev
    cur_art, rev_raw, host, manual = _waiver_run(root_p, payload["artifact"], block, events, payload, source, check_at=_waiver_check_at(events))
    if expected_artifact is not None and dict(expected_artifact) != cur_art: raise LedgerError("豁免绑定的制品哈希或版本已漂移", code="E_LEDGER_SCHEMA")
    obj = evidence_waiver.envelope_for_artifact(cur_art)
    with ledger.locked():
        ledger.check_explicit_at(at)
        gate_dt = ledger.gate_time(clock.utc_now)
        gate_at = ledger_time_view.format_effective_at(gate_dt)
        at_val = at or gate_at
        if at is None and not ledger.monotonic_writes() and (prev := ledger_time_view.classify_suffix(locked := ledger._write_history(), ledger_time_view.visible_prefix(locked, gate_dt), relevant=lambda _: False, same_write=lambda e: e.get("type") == ledger_core.EVIDENCE_WAIVED and e.get("actor") == dict(actor) and e.get("object") == obj and e.get("payload") == payload)[1]) is not None: return prev
        if ledger.monotonic_writes():
            _verify_waiver_manual(root_p, manual, gate_at)
        if issue := evidence_waiver.decide(events, payload, at=at_val, check_at=gate_at, actor_id=actor.get("id"), envelope_object=obj, expected_artifact=cur_art, expected_finding_hash=expected_finding_hash, review_raw=rev_raw, rerun=json.loads(host.receipt), require_rerun=True, require_registered=False): raise LedgerError(issue[1], code=issue[0])
        token = ledger_store._host_waiver.set((root_p, _waiver_head(events), host))
        try: return ledger.append(ledger_core.EVIDENCE_WAIVED, dict(actor), obj, payload, locked=True, at=ledger.legacy_stamp(at_val))
        finally: ledger_store._host_waiver.reset(token)
def _prepare_waiver(root, ledger, block, waiver_seq, *, source=None, check_at=None):
    events = ledger.verified_events()
    cutoff = check_at if check_at is not None else _waiver_check_at(events)
    visible = ledger_time_view.visible_prefix(events, evidence_waiver._iso_moment(cutoff))
    ev = next((item for item in visible if item.get("seq") == waiver_seq and item.get("type") == ledger_core.EVIDENCE_WAIVED and item.get("actor", {}).get("role") in ledger_core.allowed_roles(ledger_core.EVIDENCE_WAIVED)), None)
    if ev is None: raise LedgerError("找不到已核验的 evidence.waived 豁免事件", code="E_LEDGER_SCHEMA")
    art, raw, host, manual = _waiver_run(Path(root).resolve(), ev["payload"]["artifact"], block, events, ev["payload"], source, check_at=cutoff)
    return _waiver_head(events), ev, art, raw, host, manual
def _verify_drawing_waiver(root, events, prepared, *, expected_finding_hash, check_at, require_registered=True, legacy_clock=False):
    head, ev, art, rev_raw, host, manual = prepared
    if not isinstance(expected_finding_hash, str) or not expected_finding_hash.strip(): raise LedgerError("图纸门禁复核豁免必须绑定原 finding", code="E_LEDGER_SCHEMA")
    receipt = json.loads(host.receipt)
    try: live_files = ledger_store._waiver_tree(root, events, waiver=True)
    except OSError as exc: raise LedgerError(f"无法完整遍历工作树：{exc}", code="E_HEAD_MISMATCH") from exc
    smap = receipt.get("source_map") if isinstance(receipt, dict) and isinstance(receipt.get("source_map"), dict) else {}
    final_at = utc_now_ms() if legacy_clock else check_at
    final_day = fm.date().isoformat() if (fm := evidence_waiver._iso_moment(final_at)) else ""
    if head != _waiver_head(events) or not host.verified_origin() or not host.matches(live_files, smap) or any(src not in live_files for src in smap.values()) or (host.eval_day and host.eval_day != final_day):
        raise LedgerError("图纸豁免核验后账本头、核验日或输入已漂移", code="E_HEAD_MISMATCH")
    rev_path = evidence_waiver.review_report_path(events, ev["payload"])
    live_rev = ledger_store._waiver_input_bytes(root, rev_path) if rev_path else rev_raw
    for moment in (final_at, *((check_at,) if check_at and check_at != final_at else ())):
        _verify_waiver_manual(root, manual, moment)
        if issue := evidence_waiver.decide(events, ev["payload"], check_at=moment, actor_id=ev["actor"]["id"], envelope_object=ev["object"], expected_artifact=art, expected_finding_hash=expected_finding_hash, review_raw=live_rev, rerun=receipt, waiver_seq=ev["seq"], require_rerun=True, require_registered=require_registered): raise LedgerError(issue[1], code=issue[0])
def close_drawing(
    block: dict[str, Any], root: str | Path = ".", *, reason: str, capability_ref: str, scope: Sequence[str] = (),
    basis: str = DEFAULT_CLOSE_BASIS, waiver_seq: int | None = None, expected_finding_hash: str | None = None, at: str | None = None,
    adjudication_seq: int | None = None,
) -> dict[str, Any]:
    """Close only the latest registered and unchanged drawing; return the matching stored close on replay."""
    if not is_str(reason) or not reason.strip():
        raise ValueError("收口必须写 reason")
    if not is_str(capability_ref) or not capability_ref.strip():
        raise ValueError("收口必须写 capability_ref")
    if not is_str(basis) or basis not in ledger_shapes.DRAWING_CLOSE_BASIS_FIELDS:
        raise ValueError("未知收口 basis")
    scope_values = _scope_values(scope)
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        raise ValueError("收口需要 drawing_id 与 revision")
    ledger, root_p = Ledger(root), Path(root).resolve()
    prepare_at = None
    for _attempt in range(2 if waiver_seq is not None else 1):
        waiver = _prepare_waiver(root, ledger, block, waiver_seq, check_at=prepare_at) if waiver_seq is not None else None
        with ledger.locked():
            ledger.check_explicit_at(at)
            gate_dt, visible, events = ledger.gate_view((lambda: evidence_waiver._iso_moment(at)) if at is not None else clock.utc_now)
            gate_at = at or ledger_time_view.format_effective_at(gate_dt)
            if waiver is not None and waiver[4].eval_day and (fm := evidence_waiver._iso_moment(gate_at)) and waiver[4].eval_day != fm.date().isoformat():
                if _attempt == 0:
                    prepare_at = gate_at
                    continue
                raise LedgerError("图纸豁免核验跨日漂移", code="E_HEAD_MISMATCH")
            disk_raw = closure.read_repo_file(root_p, f"drawings/{drawing_id}.md")
            disk_block, disk_errs = parse_document_bytes(disk_raw) if disk_raw is not None else (None, [])
            live_hash = "" if (disk_raw is None or disk_block is None or disk_errs or disk_block.get("drawing_id") != drawing_id or disk_block.get("revision") != revision) else drawing_hash(disk_block)
            if err := gate_adjudication.verify_drawing_close(visible, block, current_hash=live_hash, check_at=gate_at, adjudication_seq=adjudication_seq):
                raise LedgerError(f"{err[0]}: {err[1]}", code="E_LEDGER_SCHEMA" if err[0] == "E_LEDGER_SCHEMA" else "E_HEAD_MISMATCH")
            if (disk_raw is not None or (root_p / "drawings").is_dir()) and live_hash != drawing_hash(block):
                raise LedgerError("E_FIELD_MISSING: 锁内重读磁盘图纸正本缺失、不可读或与待关图块哈希不一致", code="E_HEAD_MISMATCH")
            registered = _registered_block(visible, block)
            if registered is None:
                raise DrawingStateError("只能收口已注册的图与 revision（当前内容未注册或已被改写）")
            latest = _latest_validated_revision(visible, drawing_id)
            if latest is not None and revision != latest:
                raise DrawingStateError(f"只能收口最新已注册的 rev{latest}，不是 rev{revision}")
            if waiver is not None:
                _verify_drawing_waiver(root_p, events, waiver, expected_finding_hash=expected_finding_hash, check_at=gate_at,
                                       legacy_clock=not ledger.monotonic_writes())
            closing = _closing_task_id(block)
            accepted = _accepted_task(visible, drawing_id, closing) if closing is not None else None
            if basis == DEFAULT_CLOSE_BASIS and closing is not None and accepted is None:
                raise DrawingStateError(f"收口任务 {closing} 尚未受理；先完成并落 task.accepted，再写 drawing.closed 与写权去向")
            state = reopen_state(block, visible)
            if state.closed and not state.reopened:
                if state.closed_revision == revision:
                    existing = _drawing_events(visible, "drawing.closed", drawing_id)[-1]
                    recorded_basis = existing["payload"].get("basis", {}).get("kind", DEFAULT_CLOSE_BASIS)
                    if basis == recorded_basis and (basis == DEFAULT_CLOSE_BASIS or existing["payload"]["capability_ref"] == capability_ref.strip()):
                        return existing
                    raise DrawingStateError("图已用不同的依据或授权收口")
                raise DrawingStateError(f"图已收口在 rev{state.closed_revision}；要收口 rev{revision} 先重开")
            sfx, hidden = ledger_time_view.classify_suffix(
                events, visible,
                relevant=lambda r: r.get("type") in ("drawing.closed", "drawing.reopened") and (r.get("payload") or {}).get("drawing_id") == drawing_id,
                same_write=lambda r: (
                    r.get("type") == "drawing.closed" and (r.get("payload") or {}).get("drawing_id") == drawing_id
                    and r["payload"].get("revision") == revision
                    and basis == r["payload"].get("basis", {}).get("kind", DEFAULT_CLOSE_BASIS)
                    and (basis == DEFAULT_CLOSE_BASIS or r["payload"].get("capability_ref") == capability_ref.strip())
                ),
            )
            if sfx == "defer" and hidden is not None:
                return hidden
            if sfx == "conflict":
                raise DrawingStateError("图在不可见后缀中已有冲突的收口或重开事件")
            close_at = gate_at
            evidence = None
            handover = _handover_snapshot(block)
            if basis == "historical_pre_ledger":
                if state.reopened:
                    raise DrawingStateError("重开的图不能按前账本依据关图")
                evidence = _historical_close_basis(Path(root), visible, block, registered, capability_ref.strip(), close_at)
            elif basis == "superseded_chain":
                if handover:
                    raise DrawingStateError("替代链只销账，不允许绕过收口任务移交写权")
                evidence = _superseded_close_basis(visible, drawing_id, closing)
            elif accepted is not None:
                evidence = {"kind": DEFAULT_CLOSE_BASIS, "task_id": closing, "accepted_seq": accepted["seq"]}
            payload = {
                "drawing_id": drawing_id, "revision": revision, "drawing_hash": drawing_hash(block),
                "reason": reason.strip(), "capability_ref": capability_ref.strip(),
                "scope": scope_values, "handover": handover,
            }
            if evidence is not None:
                payload["basis"] = evidence
            return ledger.append(
                "drawing.closed", {"role": "validator", "id": "codist.drawing"},
                {"kind": "drawing", "id": drawing_id, "rev": revision}, payload, locked=True, at=ledger.legacy_stamp(close_at) if close_at is not None else None,
            )


def reopen_drawing(
    block: dict[str, Any],
    root: str | Path = ".",
    *,
    reason: str,
    capability_ref: str,
    approved_by: str,
    scope: Sequence[str],
) -> dict[str, Any]:
    """Explicitly reopen a closed drawing and restore its write scope."""
    if not is_str(reason) or not reason.strip():
        raise ValueError("重开必须写 reason")
    if not is_str(capability_ref) or not capability_ref.strip():
        raise ValueError("重开必须写 capability_ref")
    if not is_str(approved_by) or not approved_by.strip():
        raise ValueError("重开必须写批准人 approved_by")
    scope_values = _scope_values(scope)
    if not scope_values:
        raise ValueError("重开必须声明范围 scope")
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        raise ValueError("重开需要 drawing_id 与 revision")
    ledger = Ledger(root)
    with ledger.locked():
        events = ledger.verified_events()
        state = reopen_state(block, events)
        if state.reopened:
            existing = _drawing_events(events, "drawing.reopened", drawing_id)[-1]
            payload = existing["payload"]
            if (
                payload.get("revision") == revision
                and payload.get("capability_ref") == capability_ref.strip()
                and payload.get("approved_by") == approved_by.strip()
                and payload.get("scope") == scope_values
            ):
                return existing
            raise DrawingStateError("图已重开；要换授权参数或再次重开，先重新收口")
        if not state.closed:
            raise DrawingStateError("只能重开已收口的图")
        if state.closed_revision != revision:
            raise DrawingStateError(
                f"只能重开最近一次收口的 rev{state.closed_revision}，不是 rev{revision}"
            )
        if not _registered_block(events, block):
            raise DrawingStateError("只能重开已注册且内容未被改写的收口 revision")
        recorded = state.closed_event.get("drawing_hash") if state.closed_event else None
        if recorded is not None and recorded != drawing_hash(block):
            raise DrawingStateError("收口事件记录的 drawing_hash 与当前块不同，不能重开")
        if state.reopen_count >= 3:
            raise DrawingStateError("重开次数超过预算（REQ-39 默认 3）")
        return ledger.append(
            "drawing.reopened",
            {"role": "supervisor", "id": "codist.drawing"},
            {"kind": "drawing", "id": drawing_id, "rev": revision},
            {
                "drawing_id": drawing_id,
                "revision": revision,
                "reason": reason.strip(),
                "approved_by": approved_by.strip(),
                "capability_ref": capability_ref.strip(),
                "scope": scope_values,
            },
            locked=True,
        )


def _print_registry_finding(item: dict[str, str]) -> None:
    print(f"{item['code']} {item['path']}: {item['message']}")


def _registry_rebuild(args: argparse.Namespace) -> int:
    """Rebuild the registry only from ledger events and verified artifact bytes."""
    root = args.root
    ledger = Ledger(root)
    try:
        if args.check:
            existing = load_registry(root)
            events = ledger_time_view.visible_prefix(ledger.verified_events(), (ledger._read_clock or clock.utc_now)())
            entries, findings = rebuild_entries(root, events)
            blocking = list(findings) + drawing_archive.archive_binding_findings(events)
            path = Path(root) / REGISTRY_PATH
            same_bytes = path.is_file() and path.read_bytes() == registry_bytes(entries)
            report_findings = blocking + registry_differences(existing, entries)
            if not same_bytes and not any(item.get("code") == "E_REGISTRY_DRIFT" for item in report_findings):
                report_findings.append(byte_drift_finding())
            report: dict[str, Any] = {
                "command": "rebuild", "check": True, "entries": len(entries),
                "findings": report_findings, "changed": False, "ok": not report_findings and same_bytes,
            }
            if args.as_json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                for item in report_findings:
                    _print_registry_finding(item)
                if report["ok"]:
                    print(f"drawings/REGISTRY.json 与账本一致：{len(entries)} 条")
            return 0 if report["ok"] else 3

        with ledger.locked():
            moment = (ledger._read_clock or clock.utc_now)()
            events = ledger_time_view.visible_prefix(ledger.verified_events(), moment)
        entries, blocking, changed = drawing_archive.rebuild_drawing_registry(
            root, events, min_cutoff=moment, read_clock=ledger._read_clock,
            recover_owners_fn=lambda blocks, r: rebuild_owners(blocks, root=r),
            read_verified_ledger=lambda b: ledger_store._LedgerHead.verified_events(Ledger(b)),
        )
        report = {
            "command": "rebuild", "check": False, "entries": len(entries),
            "findings": blocking, "changed": False, "ok": False,
        }
        if blocking:
            if args.as_json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                for item in blocking:
                    _print_registry_finding(item)
            return 3
        report.update(ok=True, changed=changed)
        if args.as_json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            state = "已重建" if changed else "已一致"
            print(f"drawings/REGISTRY.json {state}：{len(entries)} 条")
        return 0
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 3
    except RuntimeError as exc:
        print(f"E_REGISTRY_ARTIFACT: {exc}", file=sys.stderr)
        return 3


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="{python} -m codist.drawing")
    subcommands = parser.add_subparsers(dest="command", required=True)
    check = argparse.ArgumentParser(add_help=False)
    check.add_argument("file", help="图纸路径，如 drawings/DRW-0001.md")
    check.add_argument("--stage", choices=("list", "full"), default="full",
                       help="list = 确认前自检；full = 正式校验（要求签名）")
    check.add_argument("--json", action="store_true", dest="as_json", help="输出 findings JSON")
    check.add_argument(
        "--require-checks",
        action="store_true",
        dest="require_checks",
        help="不看注册表：任何 full 都要求六项检查器齐全",
    )
    check.add_argument("--root", default=".", help="项目根目录（registry / 产物相对它定位）")
    check.add_argument(
        "--now", default=None, type=clock_arg,
        help="判定时钟（带时区 ISO-8601），缺省取系统时钟，日期口径为本地日历日",
    )
    check.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="REQ-64 严格门：PRD 里不可达的 AC 默认 block；--no-strict 只用于证明该开关有消费者",
    )
    subcommands.add_parser("check", parents=[check], help="只读校验图纸")
    subcommands.add_parser("register", parents=[check], help="正式校验并注册图纸")
    audit = subcommands.add_parser(
        "audit", help="按 codist/drawing@5 规则给已注册图出体检单（只读，不注册）"
    )
    audit.add_argument("target", help="图纸 id（DRW-0001）或路径（drawings/DRW-0001.md）")
    audit.add_argument("--json", action="store_true", dest="as_json", help="输出报告 JSON")
    audit.add_argument("--root", default=".", help="项目根目录（PRD / registry / 账本相对它定位）")
    audit.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="REQ-64 严格门：PRD 里不可达的 AC 默认算 finding；--no-strict 关掉",
    )
    close = subcommands.add_parser(
        "close", help="收口一张已注册的图（写 drawing.closed，含写权去向）"
    )
    close.add_argument("file", help="图纸路径，如 drawings/DRW-0001.md")
    close.add_argument("--reason", required=True, help="收口理由（必填）")
    close.add_argument("--capability-ref", required=True, dest="capability_ref",
                       help="授权出处（必填，如 operator@2026-11-05:close#A3）")
    close.add_argument("--basis", choices=sorted(ledger_shapes.DRAWING_CLOSE_BASIS_FIELDS),
                       default=DEFAULT_CLOSE_BASIS)
    close.add_argument("--scope", action="append", default=[], dest="scope",
                       help="收口范围（任务号或路径，可重复）")
    close.add_argument("--root", default=".", help="项目根目录（账本相对它定位）")
    reopen = subcommands.add_parser(
        "reopen", help="重开已收口的图（写 drawing.reopened，计入 REQ-39 预算）"
    )
    reopen.add_argument("file", help="图纸路径，如 drawings/DRW-0001.md")
    reopen.add_argument("--reason", required=True, help="重开理由（必填）")
    reopen.add_argument("--approved-by", required=True, dest="approved_by",
                        help="批准人（必填，如 operator）")
    reopen.add_argument("--capability-ref", required=True, dest="capability_ref",
                        help="授权出处（必填）")
    reopen.add_argument("--scope", action="append", required=True, dest="scope",
                        help="本次重开范围（任务号或路径，至少 1 条，可重复）")
    reopen.add_argument("--root", default=".", help="项目根目录（账本相对它定位）")
    amend = subcommands.add_parser(
        "amend",
        help="按差集门升一张已注册图的 revision（--reason repair / scope / align）",
    )
    amend.add_argument("file", help="候选图纸路径")
    amend.add_argument("--apply", action="store_true")
    amend.add_argument("--task-id")
    amend.add_argument("--capability-ref")
    amend.add_argument(
        "--reason",
        required=True,
        choices=AMEND_REASONS,
        help="repair = 只加 repair/fix-only；scope = scope 增删留痕；align = 冲击锥对齐修订",
    )
    amend.add_argument(
        "--of",
        required=True,
        type=int,
        help="上一版 revision；必须正好是候选块的 revision - 1",
    )
    amend.add_argument("--json", action="store_true", dest="as_json", help="输出 findings JSON")
    amend.add_argument("--ack-drop-accepted", action="store_true", help="确认任务块变更造成的受理丢失")
    amend.add_argument("--now", default=None, type=clock_arg, help="判定时钟（带时区 ISO-8601）")
    amend.add_argument("--root", default=".", help="项目根目录（registry / 账本相对它定位）")
    amend.add_argument(
        "--strict",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="REQ-64 严格门：PRD 里不可达的 AC 默认 block；--no-strict 关掉",
    )

    registry = subcommands.add_parser(
        "registry", help="图纸索引：从账本事件重建 drawings/REGISTRY.json"
    )
    registry_commands = registry.add_subparsers(dest="registry_command", required=True)
    rebuild = registry_commands.add_parser(
        "rebuild", help="按 drawing.validated 事件 + 产物字节重建索引（可 --check 只读）"
    )
    rebuild.add_argument(
        "--check",
        action="store_true",
        help="只对比不写：有漂移逐条打印并以 3 退出",
    )
    rebuild.add_argument("--json", action="store_true", dest="as_json")
    rebuild.add_argument("--root", default=".", help="项目根目录（drawings / 账本相对它定位）")

    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        parser.print_usage(sys.stderr)
        print(f"codist.drawing: {exc}", file=sys.stderr)
        return 3

    if args.command == "register" and args.stage != "full":
        print("E_USAGE: register requires --stage full", file=sys.stderr); return 3
    if args.command == "registry":
        return _registry_rebuild(args)

    if args.command == "audit":
        try:
            report = audit_drawing(
                args.root, args.target, known_codes=KNOWN_REJECT_CODES,
                strict=args.strict, today=clock.utc_now().astimezone().date(),
            )
        except OSError as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 3
        except LedgerError as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr)
            return 2
        except RuntimeError as exc:
            print(f"E_INTERNAL: {exc}", file=sys.stderr)
            return 3
        print_report(report, args.as_json)
        return audit_exit_code(report["findings"])

    if args.command in {"close", "reopen"}:
        try:
            block, parse_findings = read_document(args.file)
        except OSError as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 3
        if block is None or parse_findings:
            _print_findings(parse_findings, False)
            return 2 if is_blocking(parse_findings) else 3
        try:
            if args.command == "close":
                event = close_drawing(
                    block,
                    args.root,
                    reason=args.reason,
                    capability_ref=args.capability_ref,
                    scope=args.scope,
                    basis=args.basis,
                )
            else:
                event = reopen_drawing(
                    block,
                    args.root,
                    reason=args.reason,
                    capability_ref=args.capability_ref,
                    approved_by=args.approved_by,
                    scope=args.scope,
                )
        except DrawingStateError as exc:
            print(f"E_SCOPE_FROZEN: {exc}", file=sys.stderr)
            return 2
        except ValueError as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 3
        except LedgerBusy as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr)
            return 4
        except LedgerError as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr)
            return 2
        except OSError as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 3
        except RuntimeError as exc:
            print(f"E_INTERNAL: {exc}", file=sys.stderr)
            return 3
        payload = event.get("payload") if is_dict(event.get("payload")) else {}
        print(
            f"{event.get('type')} {payload.get('drawing_id')} "
            f"rev{payload.get('revision')} seq={event.get('seq')}"
        )
        return 0

    now = now_iso(args.now) if args.now is not None else None
    if now is None and args.command != "amend" and (args.command == "check" or args.stage == "list"):
        now = now_iso(clock.utc_now())
    if args.command == "amend":
        try:
            dropped: list[str] = []
            findings = amend_file(
                args.file,
                reason=args.reason,
                of=args.of,
                root=args.root,
                strict=args.strict,
                now=now, ack_drop_accepted=args.ack_drop_accepted, dropped=dropped,
                apply=drawing_rituals.ApplyRequest(args.capability_ref, args.task_id) if args.apply else None,
            )
        except LedgerBusy as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr)
            return 4
        except LedgerError as exc:
            print(f"{exc.code}: {exc.detail}", file=sys.stderr)
            return 2
        except OSError as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 3
        except (ValueError, RuntimeError) as exc:
            print(f"E_INTERNAL: {exc}", file=sys.stderr)
            return 3
        if dropped and not is_blocking(findings):
            print(f"dropped={','.join(dropped)}")
            if findings:
                _print_findings(findings, args.as_json, stream=sys.stderr)
            return 0
        _print_findings(findings, args.as_json)
        return 2 if is_blocking(findings) else 0

    try:
        advisories: list[str] = []
        findings = check_file(
            args.file, stage=args.stage, root=args.root,
            require_checks=args.require_checks, strict=args.strict,
            advisories=advisories, now=now, register=args.command == "register",
        )
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"E_INPUT: {exc}", file=sys.stderr)
        return 3
    except RuntimeError as exc:
        print(f"E_INTERNAL: {exc}", file=sys.stderr)
        return 3

    _print_findings(findings, args.as_json)
    # 豁免提示不进 findings，--json 时走 stderr，保持 stdout 为 JSON 数组。
    for line in advisories:
        print(line, file=sys.stderr if args.as_json else sys.stdout)
    return 2 if is_blocking(findings) else 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
