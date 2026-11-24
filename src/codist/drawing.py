"""图纸校验入口：两阶段校验、PRD 三方核对与通过后落盘。

``check`` 默认 full：先跑全部检查（结构错短路），通过后按“事件 → 产物 →
registry”顺序落盘；``--stage list`` 跳过 confirmation 与所有写盘，供确认前自检。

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
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence, TextIO

from . import clock
from .alignment import _subst
from .arch_impact import clock_arg, now_iso, run_with_reason, verdict_day
from .canonical import sha256_hex
from .code_registry import KNOWN_REJECT_CODES
from .declarations import register_check
from .deferred_resume import DrawingContext
from .drawing_archive import archive_snapshot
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
    REGISTRY_PATH,
    append_registry,
    artifact_bytes,
    byte_drift_finding,
    load_registry,
    merged_registry,
    prior_revision,
    rebuild_entries,
    registry_bytes,
    registry_differences,
    write_artifact,
    write_registry,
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
from .ownership import handover_entries, write_owners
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
) -> list[dict[str, str]]:
    """校验机器块。

    RUN-DEBT 日期由 ``now`` 或 ``today`` 提供。
    - ``registry_entries``：``drawings/REGISTRY.json`` 的条目；``None`` 表示跳过
      版本核对（表驱动测试用），空列表表示“还没有任何图纸”。
    - ``ledger_events`` / ``artifact_dir``：传 ``None`` 跳过对应一侧的核对。
    - ``referenced_drawings``：``@4`` 被引用图内容，传 ``None`` 则引用侧报未知。
    - ``missing_checkers``：传入列表时收集未就位的检查器，供注册门禁判定六项。
    - ``root``：项目根；检查器统一按它定位，不看进程 cwd（F6）。
    - ``strict``：REQ-64 的严格门。默认开，阻断并点名 PRD 里不可达的 AC。
    """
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
        now=now, today=today,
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
    path: str | Path,
    *,
    stage: str = "full",
    root: str | Path = ".",
    require_checks: bool = False,
    strict: bool = True,
    advisories: list[str] | None = None,
    now: str | None = None,
    today: date | None = None,
) -> list[dict[str, str]]:
    """校验图纸，full 通过后持锁落盘。判定日期取 ``now`` 的本地日历日或单独给定的 ``today``。"""
    today = verdict_day(now, today)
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
            now=now, today=today,
        ))

    prd_block, prd_findings = read_prd_block(root, block)
    ledger = Ledger(root)
    with ledger.locked():
        events = ledger.verified_events()
        if _milestone_frozen(block, events):
            return [drawing_finding(
                "E_MILESTONE_NOT_READY", "/milestone",
                f"{block.get('milestone')}：{_FROZEN_MESSAGE}",
            )]
        if drawing_closed(block, events):
            return [drawing_finding("E_SCOPE_FROZEN", "/drawing_id",
                                    "图已收口；要改先 operator 授权重开（drawing.reopened）")]
        entries = load_registry(root)
        missing: list[str] = []
        findings = run_with_reason(None, block, lambda: validate_machine(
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
            advisories=advisories,
            now=now, today=today,
        ))
        findings = prd_findings + findings
        # 差集门只对“新 revision”判：同一 (id, rev, hash) 的重复校验是幂等重放，
        # 没有上一版可比较；先判差集，再让注册门禁报注册态缺口（两者互不掩盖）。
        record: dict[str, Any] | None = None
        if not _registered_here(root, block, events):
            delta, record = revision_delta(root, block, events)
            findings.extend(delta)
        if is_blocking(findings):
            return findings
        register_check(
            block,
            events=events,
            entries=entries,
            missing=missing,
            require_checks=require_checks,
            findings=findings,
        )
        if is_blocking(findings):
            return findings
        if _commit(root, block, ledger=ledger, locked=True, events=events,
                   reason="scope" if record else None, scope_change=record):
            archive_snapshot(root, block["drawing_id"], block["revision"], source)
    # 只有 warning 时仍然注册/落盘，并把 warning 原样交回调用方——不许静默吞掉。
    return findings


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


def _commit(
    root: str | Path,
    block: dict[str, Any],
    *,
    ledger: Ledger | None = None,
    locked: bool = False,
    events: Iterable[dict[str, Any]] | None = None,
    reason: str | None = None,
    scope_change: dict[str, Any] | None = None,
) -> bool:
    """事件 → 产物 → registry；重复校验幂等，不新增事件、不改字节。

    ``milestone`` 随新事件进链（差集门的可信比较面）。**重放不补记**：repeat
    validation 必须逐字幂等，不许因为旧事件缺字段就往真账本追加；旧 revision 的
    补记路径是“用普通 check 升一版”（新事件自带 milestone），见 ``amend_delta`` 的
    fail-closed 提示。
    """
    ledger = ledger or Ledger(root)
    guard = nullcontext() if locked else ledger.locked()
    with guard:
        data = artifact_bytes(block)
        payload = _validated_payload(
            block, sha256_hex(data), reason=reason, scope_change=scope_change
        )
        known = list(events) if events is not None else ledger.verified_events()
        matching = [
            event
            for event in known
            if is_dict(event)
            and event.get("type") == "drawing.validated"
            and is_dict(event.get("payload"))
            and event["payload"].get("drawing_id") == payload["drawing_id"]
            and event["payload"].get("revision") == payload["revision"]
            and event["payload"].get("drawing_hash") == payload["drawing_hash"]
        ]
        if matching:
            event = matching[0]
        else:
            event = ledger.append(
                "drawing.validated",
                {"role": "validator", "id": "codist.drawing"},
                {
                    "kind": "drawing",
                    "id": payload["drawing_id"],
                    "rev": payload["revision"],
                },
                payload,
                locked=True,
            )
        write_artifact(root, block)
        append_registry(root, _registry_entry(block, payload, event["at"]))
        write_owners(block, root=root)
        return not matching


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
    if any(
        is_dict(event)
        and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == digest
        for event in events
    ):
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
    today: date,
    now: str | None,
    strict: bool = True,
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
        now=now, today=today,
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
    today = verdict_day(now, today)
    findings.extend(run_with_reason(reason, block, lambda: _full_findings(block, root, events, strict=strict, now=now, today=today)))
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
) -> list[dict[str, str]]:
    """``codist.drawing amend``：差集门在账本锁内先跑；通过后一次提交新 revision。

    提交顺序是“临时产物 + 临时 registry → 事件 → 两个原子替换”，失败语义分两段：
    **提交前失败**（序列化 / 临时文件 / registry 合并 / 事件 append）时磁盘上三个持久化
    点一个字节都不变；**替换阶段失败**（append 之后）事件已在链里，产物或索引可能落后，
    重跑同一条 amend 会按 ``drawing.validated`` 幂等重建两个派生物，不会重复落事件。
    ``dropped`` 若提供，仅在提交成功后追加失去受理的任务号。
    """
    source = Path(path).read_bytes()
    block, parse_findings = parse_document_bytes(source)
    if block is None or parse_findings:
        return parse_findings
    ledger = Ledger(root)
    with ledger.locked():
        events = ledger.verified_events()
        findings, record, drops = amend_findings(
            block, reason=reason, of=of, root=root, events=events, strict=strict, now=now,
            today=today, ack_drop_accepted=ack_drop_accepted,
        )
        if is_blocking(findings):
            return findings
        if _amend_commit(root, block, ledger=ledger, reason=("scope" if reason == "align" and record else (None if reason == "align" else reason)), scope_change=record):
            archive_snapshot(root, block["drawing_id"], block["revision"], source)
    if dropped is not None:
        dropped.extend(drops)
    return findings


def _amend_commit(
    root: str | Path,
    block: dict[str, Any],
    *,
    ledger: Ledger,
    reason: str,
    scope_change: dict[str, Any] | None,
) -> bool:
    """amend 的原子提交：临时文件先写好，事件最后追加，再原子替换两个派生物。

    失败语义分两段，测试分别锁住（``CommitAtomicityTest``）：

    - **提交前失败**（序列化 / 临时文件写 / registry 合并 / 事件 append）：磁盘上三个
      持久化点一个字节都不变，临时文件被清理；
    - **替换阶段失败**（append 之后的两次 ``os.replace``）：事件已经进链，产物或索引
      可能落后；重跑同一条 amend 会按 ``drawing.validated`` 幂等重建两个派生物
      （不会重复追加事件），这是“事件是唯一真值”的恢复方向。
    """
    data = artifact_bytes(block)
    payload = _validated_payload(
        block, sha256_hex(data), reason=reason, scope_change=scope_change
    )
    artifact = Path(root) / "drawings" / f"{payload['drawing_id']}.rev{payload['revision']}.json"
    registry = Path(root) / REGISTRY_PATH
    artifact_tmp = artifact.with_name(artifact.name + ".tmp")
    registry_tmp = registry.with_name(registry.name + ".tmp")
    try:
        verified = ledger.verified_events()
        matching = [
            item
            for item in verified
            if is_dict(item)
            and item.get("type") == "drawing.validated"
            and is_dict(item.get("payload"))
            and item["payload"].get("drawing_id") == payload["drawing_id"]
            and item["payload"].get("revision") == payload["revision"]
            and item["payload"].get("drawing_hash") == payload["drawing_hash"]
        ]
        at = matching[0]["at"] if matching else utc_now_ms()
        entry = _registry_entry(block, payload, at)
        merged = merged_registry(load_registry(root), entry)
        artifact.parent.mkdir(parents=True, exist_ok=True)
        artifact_tmp.write_bytes(data)
        registry_tmp.write_bytes(registry_bytes(merged))
        if not matching:
            ledger.append(
                "drawing.validated",
                {"role": "validator", "id": "codist.drawing"},
                {
                    "kind": "drawing",
                    "id": payload["drawing_id"],
                    "rev": payload["revision"],
                },
                payload,
                locked=True,
                at=at,
            )
        os.replace(artifact_tmp, artifact)
        os.replace(registry_tmp, registry)
        write_owners(block, root=root)
        return not matching
    finally:
        for temporary in (artifact_tmp, registry_tmp):
            try:
                temporary.unlink()
            except OSError:
                pass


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


def _registered_block(events: Iterable[dict[str, Any]], block: dict[str, Any]) -> bool:
    """``(drawing_id, revision, drawing_hash)`` 已在账本登记，才允许收口。"""
    drawing_id, revision = block.get("drawing_id"), block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        return False
    try:
        digest = drawing_hash(block)
    except (TypeError, ValueError, KeyError):
        return False
    return any(
        is_dict(event)
        and event.get("type") == "drawing.validated"
        and is_dict(event.get("payload"))
        and event["payload"].get("drawing_id") == drawing_id
        and event["payload"].get("revision") == revision
        and event["payload"].get("drawing_hash") == digest
        for event in events
    )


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


def _task_is_accepted(
    events: Iterable[dict[str, Any]], drawing_id: str, task_id: str
) -> bool:
    """账本里是否有该图该任务的 ``task.accepted``（object.id 或 payload.drawing_id 归属）。"""
    for event in events:
        if not is_dict(event) or event.get("type") != "task.accepted":
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("task_id") != task_id:
            continue
        # 与 plan_model.task_state 同一口径：旧格式缺 drawing_id 时按全局受理，
        # 不能同一条合法事件在进度视图算 accepted、在收口门算未受理。
        if payload.get("drawing_id") in (None, drawing_id):
            return True
    return False


def close_drawing(
    block: dict[str, Any],
    root: str | Path = ".",
    *,
    reason: str,
    capability_ref: str,
    scope: Sequence[str] = (),
) -> dict[str, Any]:
    """图级收口：写 ``drawing.closed``（reason / capability_ref / scope / 写权去向）。

    只收口**已注册且内容未被改写**的 ``(drawing_id, revision)``；同一状态重复调用是
    幂等的（返回已有事件，不追加第二条）。收口后冻结由校验器读事件判定。
    """
    if not is_str(reason) or not reason.strip():
        raise ValueError("收口必须写 reason")
    if not is_str(capability_ref) or not capability_ref.strip():
        raise ValueError("收口必须写 capability_ref")
    scope_values = _scope_values(scope)
    drawing_id = block.get("drawing_id")
    revision = block.get("revision")
    if not is_str(drawing_id) or not isinstance(revision, int):
        raise ValueError("收口需要 drawing_id 与 revision")
    ledger = Ledger(root)
    with ledger.locked():
        events = ledger.verified_events()
        if not _registered_block(events, block):
            raise DrawingStateError("只能收口已注册的图与 revision（当前内容未注册或已被改写）")
        latest = _latest_validated_revision(events, drawing_id)
        if latest is not None and revision != latest:
            raise DrawingStateError(f"只能收口最新已注册的 rev{latest}，不是 rev{revision}")
        closing = _closing_task_id(block)
        if closing is not None and not _task_is_accepted(events, drawing_id, closing):
            raise DrawingStateError(
                f"收口任务 {closing} 尚未受理；先完成并落 task.accepted，"
                "再写 drawing.closed 与写权去向"
            )
        state = reopen_state(block, events)
        if state.closed and not state.reopened:
            if state.closed_revision == revision:
                return _drawing_events(events, "drawing.closed", drawing_id)[-1]
            raise DrawingStateError(
                f"图已收口在 rev{state.closed_revision}；要收口 rev{revision} 先重开"
            )
        payload = {
            "drawing_id": drawing_id,
            "revision": revision,
            "drawing_hash": drawing_hash(block),
            "reason": reason.strip(),
            "capability_ref": capability_ref.strip(),
            "scope": scope_values,
            "handover": _handover_snapshot(block),
        }
        return ledger.append(
            "drawing.closed",
            {"role": "validator", "id": "codist.drawing"},
            {"kind": "drawing", "id": drawing_id, "rev": revision},
            payload,
            locked=True,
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
    """已收口的图可授权重开：写 ``drawing.reopened``，重新取得写权并计入预算。

    ``reason`` / ``approved_by`` / ``capability_ref`` / ``scope`` 四项缺一不可；只允许
    重开最近一次收口的 revision；重开次数 ``>= 3`` 拒绝（REQ-39）。同一授权参数的重复
    调用是幂等的（返回已有事件），换授权参数则要求先重新收口。
    """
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
    """``drawing registry rebuild``：真值 = 账本事件 + 产物字节，registry 只是索引。

    ``--check`` 只读：有漂移（孤儿 / 值不同 / 产物坏 / 缺条目）逐条打印并以 3 退出。
    默认写回：只要出现任何 fail-closed finding 就不写盘（不静默删孤儿、不静默覆盖
    已有值）；只有「账本有事件、registry 缺条目」这类可安全补齐的漂移会写。
    """
    root = args.root
    ledger = Ledger(root)
    # 默认写回必须在**同一把写者锁**内完成「读事件 → 核产物 → 比对 → 写回」：
    # 否则检查完到写回之间若有新注册落账，重建会拿旧快照把新条目静默删掉。
    # ``--check`` 只读，不抢锁（不阻塞写者）。
    guard = nullcontext() if args.check else ledger.locked()
    try:
        with guard:
            existing = load_registry(root)
            events = ledger.verified_events()
            entries, findings = rebuild_entries(root, events)
            # ``rebuild_entries`` 的 findings 是 fail-closed 项（孤儿 / 值不同 /
            # 产物坏）：默认模式遇到它们不写盘。缺条目只是「账本有、索引没有」，
            # 可以安全补齐，所以只在 ``--check`` 的差异清单里出现。
            blocking = list(findings)
            if args.check:
                path = Path(root) / REGISTRY_PATH
                same_bytes = path.is_file() and path.read_bytes() == registry_bytes(entries)
                report_findings = blocking + registry_differences(existing, entries)
                if not same_bytes and not any(
                    item.get("code") == "E_REGISTRY_DRIFT" for item in report_findings
                ):
                    # 没有逐条差异能解释（例如只差空白/顺序）：仍要给共同 findings，
                    # 文本与 JSON 两种输出都必须能看到原因。
                    report_findings.append(byte_drift_finding())
                report: dict[str, Any] = {
                    "command": "rebuild",
                    "check": True,
                    "entries": len(entries),
                    "findings": report_findings,
                    "changed": False,
                    "ok": not report_findings and same_bytes,
                }
                if args.as_json:
                    print(json.dumps(report, ensure_ascii=False, indent=2))
                else:
                    for item in report_findings:
                        _print_registry_finding(item)
                    if report["ok"]:
                        print(f"drawings/REGISTRY.json 与账本一致：{len(entries)} 条")
                return 0 if report["ok"] else 3

            report = {
                "command": "rebuild",
                "check": False,
                "entries": len(entries),
                "findings": blocking,
                "changed": False,
                "ok": False,
            }
            if blocking:
                if args.as_json:
                    print(json.dumps(report, ensure_ascii=False, indent=2))
                else:
                    for item in blocking:
                        _print_registry_finding(item)
                return 3
            changed = write_registry(root, entries)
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
    check = subcommands.add_parser("check", help="校验一份图纸")
    check.add_argument("file", help="图纸路径，如 drawings/DRW-0001.md")
    check.add_argument(
        "--stage",
        choices=("list", "full"),
        default="full",
        help="list = 确认前自检（不写盘）；full = 正式校验（要求签名并落产物）",
    )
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
    amend.add_argument("file", help="候选图纸路径，如 drawings/DRW-0001.md")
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

    now = now_iso(args.now or clock.utc_now())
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
        if dropped:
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
            advisories=advisories, now=now,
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
