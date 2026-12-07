"""账本领域合同：封套、权限与纯函数链校验。

除封套/权限/链校验外，本模块还拥有两类**可核事实**的判定（REQ-110）：豁免
（``review.waived``，占位放行）与授权（``grant.recorded``）各写一条事件，payload
五事实（对象含版本 / 理由 / 到期 / 授权来源）缺一即拒；:func:`fold_review_states`
把事件流水折成「评审过 / 豁免放行 / 没有记录」三态，豁免放行不得被读成评审过。
升版重签的旧签名历史由 ``prd.resigned`` 承载（REQ-111），同样在这里登记形状。
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Mapping
from contextvars import ContextVar
from datetime import datetime
from enum import StrEnum
from typing import Any, Iterable

from . import closure_policy, deferred_resume, flow_model, ledger_shapes, plan_model, ledger_time_view
from .canonical import canonical_bytes, sha256_hex
from .ledger_codes import CapabilityError as CapabilityError, LedgerError as LedgerError, validate_append_at as validate_append_at

ZERO_HASH = "0" * 64
DRAWING_ACTIVATED = "drawing.activated"
RATCHET_ALLOCATED = ledger_shapes.RATCHET_ALLOCATED
ARCH_MODULE_PROVISIONAL = ledger_shapes.ARCH_MODULE_PROVISIONAL
EVIDENCE_WAIVED = ledger_shapes.EVIDENCE_WAIVED
DRAWING_ACTIVATION_ID = re.compile(r"DRW-[0-9]+")
DISPATCH_REQUESTED, DISPATCH_STARTED = "dispatch.requested", "dispatch.started"
DISPATCH_ENDED, DISPATCH_DEFERRED, DISPATCH_RECONCILED = "dispatch.ended", "dispatch.deferred", "dispatch.reconciled"
DISPATCH_EVENT_TYPES = frozenset({DISPATCH_REQUESTED, DISPATCH_STARTED, DISPATCH_ENDED, DISPATCH_DEFERRED, DISPATCH_RECONCILED})
REGISTRATION_EVENTS = frozenset({"arch.registered", "prd.registered", "drawing.validated", "milestones.confirmed"})
ARCH_ID, ARCH_REVISION, ARCH_HASH = "arch_id", "revision", "arch_hash"
PRD_ID, PRD_REVISION, PRD_HASH = "prd_id", "revision", "prd_hash"
DRAWING_ID, DRAWING_REVISION, DRAWING_HASH = "drawing_id", "revision", "drawing_hash"
DRAWING_JSON_HASH, DRAWING_TASK_IDS = "json_hash", "task_ids"
PLAN_PRD_ID, PLAN_PRD_REVISION, PLAN_DIGEST = PRD_ID, "prd_rev", "plan_digest"
_OLD_SEQ = re.compile(r"grant\.recorded#([1-9][0-9]*)")
_registration_permit: ContextVar[Callable[..., bool] | None] = ContextVar("registration_permit", default=None)
MAX_SEGMENT_BYTES, MAX_SEGMENT_EVENTS, HIGH_WATER_PERCENT, MAX_PAYLOAD_BYTES = 8 * 1024 * 1024, 20000, 90, 4 * 1024


def revocation_refs(event: dict) -> tuple[set[str], set[str]]:
    """Resolve exact grant sequence references before legacy authorization references."""
    payload = event["payload"]
    target = payload["grant_id"]
    if target.isascii() and target.isdecimal():
        return {target}, set()
    refs = (target, payload["capability_ref"])
    if legacy := next((match[1] for ref in refs if (match := _OLD_SEQ.fullmatch(ref))), None):
        return {legacy}, set()
    cause = event.get("cause_seq")
    return ({str(cause)}, set()) if cause is not None else (set(), set(refs))


def resolve_revocation(event: Mapping[str, Any], records: Iterable[Mapping[str, Any]]) -> tuple[str | None, list[str]]:
    """Resolve one grant in the visible prefix, where prior seq implies prior or equal effective time."""
    candidates = sorted(record["seq"] for record in records if record["seq"] < event["seq"])
    return (str(candidates[0]) if len(candidates) == 1 else None), list(map(str, candidates))

def should_rotate(byte_count: int, event_count: int) -> bool:
    """追加前用整数比较水线，不以写后大小拒绝或回滚事件。"""
    if type(byte_count) is not int or type(event_count) is not int or min(byte_count, event_count) < 0:
        raise ValueError("段用量必须是非负整数")
    return byte_count * 100 >= MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT or event_count * 100 >= MAX_SEGMENT_EVENTS * HIGH_WATER_PERCENT


ENVELOPE_KEYS = frozenset(
    {
        "v",
        "seq",
        "event_id",
        "type",
        "at",
        "actor",
        "object",
        "cause_seq",
        "payload",
        "prev_hash",
        "hash",
    }
)

ROLES = frozenset(
    {"operator", "supervisor", "worker", "reviewer", "dispatch", "validator", "system"}
)
OBJECT_KINDS = frozenset(
    {"task", "prd", "drawing", "review", "dispatch", "proposal", "grant", "note", "milestone", "system", "arch", "ac"}
)

EVENT_TYPES = frozenset(
    {
        "prd.registered",
        "prd.resigned",
        "drawing.validated",
        DRAWING_ACTIVATED,
        "drawing.rejected",
        "drawing.closed",
        "drawing.reopened",
        "task.activated",
        "task.completed",
        "task.accepted",
        "task.repairing",
        "task.blocked",
        "task.unblocked",
        "task.skipped",
        "task.resumed",
        "review.requested",
        "review.received",
        "review.waived",
        EVIDENCE_WAIVED,
        "finding.resolved",
        "finding.disputed",
        "finding.adjudicated",
        *DISPATCH_EVENT_TYPES,
        "proposal.raised",
        "proposal.decided",
        "note.recorded",
        "note.closed",
        "grant.issued",
        "grant.recorded",
        RATCHET_ALLOCATED,
        "grant.revoked",
        "operator.override",
        "system.recovered",
        "loop.started",
        "loop.stopped",
        "escalation.raised",
        "polish.requested",
        "milestones.confirmed",
        "milestone.closed",
        "arch.registered",
        ARCH_MODULE_PROVISIONAL,
        "capability.denied",
        "supervisor.handover",
    }
)

_SUPERVISOR_ONLY = frozenset({"supervisor"})
_NOBODY = frozenset()
# REQ-03：能力表对 EVENT_TYPES 全覆盖，不留默认值。
# 前七条是 validator 的写路径（校验器写状态），后五条是 domain 角色写自己的产物，
# 其余 supervisor 写流程状态；未登记的类型一律空集，不许默认放给任何人。
_CAPABILITIES: dict[str, frozenset[str]] = {
    "prd.registered": frozenset({"validator"}),
    "prd.resigned": frozenset({"validator"}),
    "drawing.validated": frozenset({"validator"}),
    DRAWING_ACTIVATED: _SUPERVISOR_ONLY,
    "drawing.rejected": frozenset({"validator"}),
    "drawing.closed": frozenset({"validator"}),
    "drawing.reopened": frozenset({"supervisor"}),
    "milestones.confirmed": frozenset({"validator"}),
    "milestone.closed": frozenset({"validator"}),
    "arch.registered": frozenset({"validator"}),
    ARCH_MODULE_PROVISIONAL: _SUPERVISOR_ONLY,
    "capability.denied": frozenset({"validator"}),
    "supervisor.handover": frozenset({"validator"}),  # 交接由督导校验 CLI 核验租约后落账
    "system.recovered": frozenset({"validator"}),
    "proposal.raised": frozenset({"worker"}),
    "note.recorded": frozenset({"worker"}),
    "finding.disputed": frozenset({"worker"}),
    "review.received": frozenset({"reviewer"}),
    "review.waived": frozenset({"supervisor"}),
    EVIDENCE_WAIVED: _SUPERVISOR_ONLY,
    "finding.resolved": frozenset({"reviewer"}),
    "finding.adjudicated": frozenset({"reviewer"}),
    "note.closed": frozenset({"supervisor"}),
    "loop.started": frozenset({"supervisor"}),
    "loop.stopped": frozenset({"supervisor"}),
    "task.activated": frozenset({"supervisor"}),
    "task.completed": frozenset({"supervisor"}),
    "task.accepted": frozenset({"supervisor"}),
    "task.repairing": frozenset({"supervisor"}),
    "task.blocked": frozenset({"supervisor"}),
    "task.unblocked": frozenset({"supervisor"}),
    "task.skipped": frozenset({"supervisor"}),
    "task.resumed": frozenset({"supervisor"}),
    "review.requested": frozenset({"supervisor"}),
    DISPATCH_REQUESTED: frozenset({"supervisor"}),
    DISPATCH_STARTED: frozenset({"supervisor"}),
    DISPATCH_ENDED: frozenset({"supervisor"}),
    DISPATCH_DEFERRED: frozenset({"supervisor"}),
    DISPATCH_RECONCILED: frozenset({"supervisor"}),
    "proposal.decided": frozenset({"supervisor"}),
    "grant.issued": frozenset({"supervisor"}),
    "grant.recorded": frozenset({"supervisor"}),
    RATCHET_ALLOCATED: _SUPERVISOR_ONLY,
    "grant.revoked": frozenset({"supervisor"}),
    "operator.override": frozenset({"supervisor"}),
    "escalation.raised": frozenset({"supervisor"}),
    "polish.requested": frozenset({"supervisor"}),
}
# 能力表必须恰好覆盖事件闭集：少一条或多一条都在导入时就失败，不留到运行期。
if set(_CAPABILITIES) != EVENT_TYPES:
    raise RuntimeError(
        "能力表与事件闭集不一致："
        f"缺 {sorted(EVENT_TYPES - set(_CAPABILITIES))}，多 {sorted(set(_CAPABILITIES) - EVENT_TYPES)}"
    )


class DispatchLifecycleError(LedgerError):
    """A dispatch write conflicts with previously recorded lifecycle events."""

    error_class = "dispatch_lifecycle"


def require_dispatch_started(
    dispatch_id: str, started: dict[str, Any] | None, *, event_type: str = DISPATCH_ENDED,
) -> None:
    """Require a verified predecessor when writing ended/reconciled. Historical reads skip this gate."""
    if (started is None or started["type"] != DISPATCH_STARTED
            or started["payload"]["dispatch_id"] != dispatch_id
            or started["object"] != {"kind": "dispatch", "id": dispatch_id}):
        raise DispatchLifecycleError(f"{event_type} 缺同 id 的 dispatch.started：{dispatch_id}")


def validate_dispatch_predecessors(
    event_type: str, obj: dict[str, Any], dispatch_id: str, events: Iterable[dict[str, Any]],
) -> None:
    """Check lifecycle writes against verified events without changing historical replay."""
    if (obj["kind"] == "dispatch" and obj.get("id") != dispatch_id) or (
        event_type == DISPATCH_RECONCILED and obj != {"kind": "dispatch", "id": dispatch_id}
    ):
        raise DispatchLifecycleError(f"{event_type} 的 object.id 与 dispatch_id 不一致：{dispatch_id}")
    if event_type == DISPATCH_REQUESTED:
        return
    predecessors = {
        event["type"]: event for event in events
        if event["type"] in (DISPATCH_REQUESTED, DISPATCH_STARTED, DISPATCH_ENDED, DISPATCH_RECONCILED)
        and event["payload"]["dispatch_id"] == dispatch_id
    }
    if DISPATCH_ENDED in predecessors:
        raise DispatchLifecycleError(f"{event_type} 不能在 dispatch.ended 后写入：{dispatch_id}")
    if DISPATCH_RECONCILED in predecessors:
        raise DispatchLifecycleError(f"{event_type} 不能在 dispatch.reconciled 后写入：{dispatch_id}")
    started = predecessors.get(DISPATCH_STARTED)
    if event_type in (DISPATCH_STARTED, DISPATCH_DEFERRED) and started is not None:
        raise DispatchLifecycleError(f"{event_type} 不能在 dispatch.started 后写入：{dispatch_id}")
    if event_type == DISPATCH_STARTED:
        requested = predecessors.get(DISPATCH_REQUESTED)
        if requested is None or requested["object"] != {"kind": "dispatch", "id": dispatch_id}:
            raise DispatchLifecycleError(f"dispatch.started 缺同 id 的 dispatch.requested：{dispatch_id}")
    elif event_type in (DISPATCH_ENDED, DISPATCH_RECONCILED):
        require_dispatch_started(dispatch_id, started, event_type=event_type)


class ProvisionalLayerViolation(StrEnum):
    UNKNOWN_LAYER = "unknown layer"
    REGISTERED_MODULE = "module already has a registered layer"


def provisional_layer_violations(module: str, layer: str, *, layers: Collection[str],
                                 module_layers: Mapping[str, str]) -> list[str]:
    issues: list[str] = []
    if layer not in layers:
        issues.append(ProvisionalLayerViolation.UNKNOWN_LAYER)
    if module in module_layers:
        issues.append(ProvisionalLayerViolation.REGISTERED_MODULE)
    return issues


def effective_arch_registration(events: Iterable[dict], arch_id: str) -> dict | None:
    """Project the highest registered revision; an identical replay never moves its origin."""
    by_revision: dict[int, dict] = {}
    for event in events:
        payload = event["payload"]
        if event["type"] != "arch.registered" or payload["arch_id"] != arch_id:
            continue
        revision = payload["revision"]
        first = by_revision.setdefault(revision, event)
        if first["payload"] != payload:
            raise PayloadSchemaError(f"conflicting {arch_id} rev{revision} registrations", code="E_LEDGER_SCHEMA")
        if event["seq"] < first["seq"]:
            by_revision[revision] = event
    return by_revision[max(by_revision)] if by_revision else None


def provisional_module_layers(events: Iterable[dict], registration: dict) -> dict[str, str]:
    """Project accepted temporary mappings since the effective revision's first registration."""
    arch_id, revision = registration["payload"]["arch_id"], registration["payload"]["revision"]
    layers: dict[str, str] = {}
    for event in events:
        if event["type"] != ARCH_MODULE_PROVISIONAL or event["seq"] <= registration["seq"]:
            continue
        obj, payload = event["object"], event["payload"]
        if obj["id"] != arch_id or obj["rev"] != revision:
            continue
        module = payload["module"]
        if module in layers:
            raise PayloadSchemaError(f"{ARCH_MODULE_PROVISIONAL}: {ProvisionalLayerViolation.REGISTERED_MODULE}",
                                     code="E_LEDGER_SCHEMA")
        layers[module] = payload["layer"]
    return layers


def ratchet_grant_scope(grant: dict | None, allocation: dict) -> dict | None:
    """Match a verified grant's milestone and, for new single grants, its intent."""
    if grant is None or grant["type"] != GRANT_RECORDED or not ledger_shapes.ratchet_arch_object(grant["object"]):
        return None
    identity, obj = grant["payload"]["object"], grant["object"]
    if (identity.get("kind") != obj["kind"] or identity.get("id") != obj["id"]
            or type(identity.get("revision")) is not int or identity["revision"] != obj["rev"]):
        return None
    scope = grant["payload"].get("scope")
    if (isinstance(scope, dict) and scope.get("kind") == ledger_shapes.RATCHET_HEADROOM
            and ("milestone" not in allocation
                 or ("milestone" in scope and allocation["milestone"] == scope["milestone"]))):
        intent = scope.get("single_grant")
        if "single_grant" not in scope or type(intent) is bool:
            return scope
        if ledger_shapes.valid_single_grant(intent) and all(allocation.get(key) == value for key, value in intent.items()):
            return scope
    return None


def event_role_allowed(event: Mapping[str, Any]) -> bool:
    kind, actor = event.get("type"), event.get("actor")
    return (not isinstance(kind, str) or kind not in EVENT_TYPES
            or (isinstance(actor, Mapping) and actor.get("role") in allowed_roles(kind)))


def ratchet_approval_error(event: dict, grant: dict | None) -> str | None:
    """Judge approval from recorded facts only, with no dependence on the current source size."""
    payload = event["payload"]
    if not ledger_shapes.ratchet_arch_object(event["object"]):
        return f"object must identify arch/{ledger_shapes.RATCHET_ARCH} with a positive rev"
    if event["actor"]["role"] not in allowed_roles(RATCHET_ALLOCATED):
        return "actor cannot approve a ratchet allocation"
    if (grant is None or not grant["seq"] == payload["grant_seq"] < event["seq"]
            or (scope := ratchet_grant_scope(grant, payload)) is None):
        return "grant_seq must reference a prior headroom grant matching the milestone and any single-grant intent"
    if not ledger_time_view.is_at_or_before(grant["at"], event["at"]):
        return "grant.at must be at or before allocation.at (with offsets)"
    if "limit" not in payload:
        return "limit is required at approval"
    start, measured = payload["from"], payload.get(ledger_shapes.RATCHET_MEASURED_FROM)
    if type(measured) is not int or start != measured:
        return f"from={start} does not match measured_from={measured} at approval"
    cap = ledger_shapes.ratchet_allowed_to(start, payload["limit"], single_grant=isinstance(scope.get("single_grant"), dict))
    return f"from={start}, to={payload['to']}, allowed_to={cap}" if payload["to"] > cap else None


def first_ratchet_allocation(events: Iterable[dict], grant: dict) -> dict | None:
    """Find the first valid approval; invalid records cannot spend a single grant."""
    return min((event for event in events if event["type"] == RATCHET_ALLOCATED
                and event["payload"]["grant_seq"] == grant["seq"]
                and ratchet_approval_error(event, grant) is None
                and ledger_time_view.is_unexpired(grant["payload"].get("expires_at"), at=event["at"])),
               key=lambda event: event["seq"], default=None)


def prepare_append_payload(event_type: str, obj: dict, payload: dict, events: list[dict]) -> dict:
    """Check verified predecessors and pin the drawing owner of new skip/resume facts."""
    if event_type in DISPATCH_EVENT_TYPES:
        validate_dispatch_predecessors(event_type, obj, payload["dispatch_id"], events)
    elif deferred_resume.is_lifecycle(event_type, payload):
        payload, issue = deferred_resume.prepare_lifecycle_payload(event_type, obj, payload, events, allowed_roles)
        if issue:
            raise PayloadSchemaError(issue.detail, code=issue.code)
        validate_payload(event_type, payload)
    return payload


class LedgerBusy(LedgerError):
    """另一个写者持有锁；并发冲突有自己的码，不冒充篡改。"""

    def __init__(self, detail: str) -> None:
        super().__init__(detail, code="E_LEDGER_BUSY")


class PayloadSchemaError(LedgerError):
    """payload 形状/深校验拒绝：是**输入错误**，不是链被改。

    消费者可以用类型或 ``error_class`` 结构化区分「事件 payload 不合法」与
    「段字节被改」，不需要从文案猜（R6）。``validate_payload`` 只抛这个子类型。
    """

    error_class = "payload_schema"

    def __init__(self, detail: str, *, code: str = "E_SEGMENT_TAMPERED") -> None:
        super().__init__(detail, code=code)


ENVELOPE_CODES = frozenset({"E_LEDGER_SCHEMA", "E_PAYLOAD_TOO_LARGE"})


class EnvelopeError(Exception):
    """封套子模式的拒绝：``E_LEDGER_SCHEMA`` 或 ``E_PAYLOAD_TOO_LARGE``。

    这两个码登记在图纸码表（``drawing_codes.OTHER_CODES``，owner T09），**不属于**
    ``ledger_codes`` 的段/链拒绝码闭集（那份码表归 T01，且被既有测试锁死）。所以封套
    拒绝单独携带码，不冒充 ``LedgerError``；CLI 用同一个 ``{code}: {detail}`` 形状输出。
    """

    def __init__(self, detail: str, *, code: str) -> None:
        if code not in ENVELOPE_CODES:
            raise ValueError(f"未登记的封套拒绝码：{code}")
        self.code = code
        self.detail = detail
        super().__init__(detail)


def envelope_hash(event: dict[str, Any]) -> str:
    """封套哈希：除 ``hash`` 外的全部字段。"""
    body = {key: value for key, value in event.items() if key != "hash"}
    return sha256_hex(canonical_bytes(body))


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex64(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(char in "0123456789abcdef" for char in value)
    )


def validate_payload(event_type: str, payload: Any, *, for_write: bool = True, object_kind: str = "task") -> None:
    """按事件类型校验 payload 形状；所有拒绝都抛 :class:`PayloadSchemaError`。

    入口先过 :mod:`codist.ledger_shapes` 的顶层表（闭集全覆盖、未知键一律拒、
    精确类型），再跑**深校验**（``drawing.validated`` / ``task.skipped``+``task.resumed`` /
    ``milestone.closed`` / ``arch.registered`` / ``milestones.confirmed`` /
    ``prd.registered`` / ``prd.resigned`` / ``review.waived``+``grant.recorded``）。
    表里没有的类型不是「放行」，而是拒绝——新增事件类型必须同时登记形状。
    仅写入且只有任务码契约违规时，透出字段越界码；读链校验 payload 仍按账本损坏处理。
    """
    code = "E_LEDGER_SCHEMA" if event_type in (DRAWING_ACTIVATED, EVIDENCE_WAIVED, "finding.adjudicated") else "E_SEGMENT_TAMPERED"
    shape_problems, table_problems = ledger_shapes.partition_violations(
        event_type, payload, object_kind=object_kind, for_write=for_write)
    if shape_problems or table_problems:
        if for_write and not shape_problems:
            code = flow_model.FIELD_OUT_OF_RANGE
        elif event_type == "task.accepted" and isinstance(payload, dict) and "basis" in payload and type(payload["basis"]) is not dict and not ledger_shapes.partition_violations(event_type, {k: v for k, v in payload.items() if k != "basis"}, object_kind=object_kind, for_write=for_write)[0]: code = "E_LEDGER_SCHEMA"
        raise PayloadSchemaError(ledger_shapes.shape_message(event_type, shape_problems + table_problems), code=code)
    try:
        _validate_payload_deep(event_type, payload)
    except LedgerError as exc:
        if isinstance(exc, PayloadSchemaError):
            raise
        # 深校验的拒绝同样是「payload 不合法」（输入错误），不是链损坏；
        # 统一成 PayloadSchemaError，消费者可用类型/error_class 区分。
        raise PayloadSchemaError(exc.detail, code=code) from exc


def _validate_payload_deep(event_type: str, payload: dict[str, Any]) -> None:
    """原有深校验 + REQ-110/REQ-111 的三类新事实（只由 :func:`validate_payload` 调用）。"""
    if event_type == "drawing.validated":
        _validate_drawing_payload(payload)
        return
    if event_type == DRAWING_ACTIVATED:
        drawing = payload["drawing"]
        if set(drawing) != {"id", "rev"}:
            raise LedgerError("drawing.activated.drawing 必须包含且仅包含 id 和 rev")
        if not isinstance(drawing["id"], str) or DRAWING_ACTIVATION_ID.fullmatch(drawing["id"]) is None:
            raise LedgerError("drawing.activated.drawing.id 必须是 DRW-<数字>")
        if not _is_int(drawing["rev"]) or drawing["rev"] < 1:
            raise LedgerError("drawing.activated.drawing.rev 必须是正整数")
        return
    if event_type in ("task.skipped", "task.resumed"):
        _validate_skip_payload(event_type, payload)
        return
    if event_type == "task.accepted" and "basis" in payload:
        try: closure_policy.validate_acceptance_basis(payload["basis"])
        except closure_policy.PolicyError as exc: raise PayloadSchemaError(exc.detail, code=exc.code) from exc
    if event_type == "milestone.closed":
        _validate_milestone_payload(payload)
        return
    if event_type == "arch.registered":
        _validate_arch_payload(payload)
        return
    if event_type == ARCH_MODULE_PROVISIONAL and any(not text.strip() for text in payload.values()):
        raise LedgerError("module、layer、reason 必须是非空字符串")
    if event_type == "milestones.confirmed":
        _validate_plan_payload(payload)
        return
    if event_type in (REVIEW_WAIVED, GRANT_RECORDED):
        _validate_review_fact_payload(event_type, payload)
        return
    if event_type == PRD_RESIGNED:
        _validate_prd_resigned_payload(payload)
        return
    if event_type != "prd.registered":
        return
    _validate_prd_registered_payload(payload)


#: ``prd.registered`` 的必填面（历史事件）与新格式可选键（REQ-109 / ``@2``）。
PRD_PAYLOAD_REQUIRED = frozenset(ledger_shapes.SHAPES["prd.registered"].required)
PRD_PAYLOAD_OPTIONAL = frozenset({"schema", "validator", "authorization"})
PRD_SCHEMA_V2 = "codist/prd@2"


def _validate_prd_registered_payload(payload: dict[str, Any]) -> None:
    """``prd.registered`` 深校验：历史必填面不动，新格式事件必须带完整身份（REQ-109）。

    ``@2`` 事件（payload 带 ``schema`` 标记）多两条判据：

    - ``confirmed_by``（实际签署者）与 ``validator``（执行写入的工具）**都必须在**，
      且是两个不同字段：缺一即拒、互相顶替即拒；
    - ``confirmed_by == "operator"`` 必须带 ``authorization``，且形如
      ``operator@<时点或决定号>:<理由>``：没有显式授权时任何路径都不得写出 operator。

    历史事件没有 ``schema`` 标记，只按原必填面校验（存量按 ratchet，不追溯判红）。
    """
    required = PRD_PAYLOAD_REQUIRED
    if not required <= set(payload) or set(payload) - required - PRD_PAYLOAD_OPTIONAL:
        raise LedgerError("prd.registered payload 字段不匹配")
    if not isinstance(payload[PRD_ID], str) or not payload[PRD_ID]:
        raise LedgerError("prd.registered.prd_id 必须是非空字符串")
    if not _is_int(payload[PRD_REVISION]) or payload[PRD_REVISION] < 1:
        raise LedgerError("prd.registered.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload[PRD_HASH]) or not _is_hex64(payload["digest"]):
        raise LedgerError("prd.registered 的哈希必须是 64 位十六进制")
    if not isinstance(payload["title"], str):
        raise LedgerError("prd.registered.title 必须是字符串")
    if not _is_int(payload["req_count"]) or not _is_int(payload["ac_count"]):
        raise LedgerError("prd.registered 的计数必须是整数")
    if not isinstance(payload["confirmed_by"], str) or not isinstance(
        payload["confirmed_at"], str
    ):
        raise LedgerError("prd.registered 的确认人与确认时间必须是字符串")
    if "schema" in payload and payload["schema"] != PRD_SCHEMA_V2:
        raise LedgerError(f"prd.registered.schema 只能是 {PRD_SCHEMA_V2}")
    if "authorization" in payload and not isinstance(payload["authorization"], str):
        raise LedgerError("prd.registered.authorization 必须是字符串")
    validator = payload.get("validator")
    if validator is not None:
        if not isinstance(validator, str) or not PRD_VALIDATOR.fullmatch(validator):
            raise LedgerError(
                f"prd.registered.validator 必须是 codist.<module>，实际 {validator!r}"
            )
        if validator == payload["confirmed_by"]:
            raise LedgerError(
                "prd.registered 的 confirmed_by 与 validator 不得是同一个值："
                "签署者与执行工具是两个字段"
            )
    if payload.get("schema") == PRD_SCHEMA_V2:
        if validator is None:
            raise LedgerError(
                "codist/prd@2 事件缺 validator：读不出哪个工具执行的写入"
            )
        authorization = payload.get("authorization")
        confirmed_by = payload["confirmed_by"]
        if confirmed_by not in ("agent", "operator"):
            raise LedgerError(
                f"prd.registered.confirmed_by 只能是 agent 或 operator，实际 {confirmed_by!r}"
            )
        if authorization is not None and not PRD_AUTHORIZATION.fullmatch(authorization):
            raise LedgerError(
                "prd.registered.authorization 必须是 operator@<时点或决定号>:<理由>"
            )
        if confirmed_by == "operator" and authorization is None:
            raise LedgerError(
                "prd.registered 的 operator 签名没有授权来源："
                "没有显式授权时不得写 confirmed_by=operator"
            )


#: 执行写入的工具模块（REQ-109）：仍是 ``codist.<module>``。
PRD_VALIDATOR = re.compile(r"codist\.[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*\Z")
#: 操作员授权来源沿用仓库既有形式 ``operator@<时点或决定号>:<理由>``。
PRD_AUTHORIZATION = re.compile(r"operator@[^:\s]+:\S.*\Z")


# ---------------------------------------------------------------- 豁免与授权（REQ-110）
#: 占位放行（waiver）：A4 的「占位文件零事件」补在这里。
REVIEW_WAIVED = "review.waived"
#: 授权（grant）：operator 授权的入账形态（与 ``grant.issued`` 的能力签发是两件事）。
GRANT_RECORDED = "grant.recorded"
#: 升版重签（REQ-111）：新签名 + 被取代的旧签名（旧签名只进历史，不覆盖）。
PRD_RESIGNED = "prd.resigned"

#: 两条豁免/授权事件共用的**五事实**：对象（含版本）、理由、到期、授权来源。
#: ``object`` 里同时承载「对象」与「版本」，缺 ``revision`` 即缺版本。
REVIEW_FACT_KEYS = frozenset({"object", "reason", "expires_at", "authorization"})
#: 可被豁免/授权的对象种类：需求验收项、图纸、任务、PRD、架构、里程碑。
REVIEW_FACT_OBJECT_KINDS = frozenset({"ac", "drawing", "task", "prd", "arch", "milestone"})

#: fold 的三种状态（REQ-110）：评审过 / 豁免放行 / 没有记录。
REVIEWED = "reviewed"
WAIVED = "waived"
UNRECORDED = "unrecorded"
REVIEW_STATES = (REVIEWED, WAIVED, UNRECORDED)
#: 只有 ``pass`` 的评审事件才算「评审过」（与 REQ-108 的放行口径同一份判据）。
PASSING_VERDICTS = frozenset({"pass"})


def _iso_moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip(): return None
    try: parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError: return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None
def _is_offset_time(value: Any) -> bool: return _iso_moment(value) is not None


def review_fact_payload(
    *,
    object_kind: str,
    object_id: str,
    revision: int,
    reason: str,
    expires_at: str,
    authorization: str,
) -> dict[str, Any]:
    """构造一条豁免/授权 payload（五事实）；形状与必填面由 :func:`validate_payload` 判。

    构造与判定放在同一处（R3/R4）：调用方拿不到「少写一个字段」的构造入口，
    但手写的 payload 仍会被账本入口逐字段拒绝。
    """
    return {
        "object": {"kind": object_kind, "id": object_id, "revision": revision},
        "reason": reason,
        "expires_at": expires_at,
        "authorization": authorization,
    }


def _validate_review_fact_payload(event_type: str, payload: dict[str, Any]) -> None:
    """``review.waived`` / ``grant.recorded`` 深校验：五事实逐项可核（缺一即拒）。"""
    identity = payload["object"]
    if not isinstance(identity, dict) or set(identity) != {"kind", "id", "revision"}:
        raise LedgerError(
            f"{event_type}.object 必须是 {{kind,id,revision}}（对象与版本在同一处）"
        )
    kind, object_id, revision = identity["kind"], identity["id"], identity["revision"]
    if not isinstance(kind, str) or kind not in REVIEW_FACT_OBJECT_KINDS:
        raise LedgerError(
            f"{event_type}.object.kind 必须是 {sorted(REVIEW_FACT_OBJECT_KINDS)} 之一，"
            f"实际 {kind!r}"
        )
    if not isinstance(object_id, str) or not object_id.strip():
        raise LedgerError(f"{event_type}.object.id 必须是非空字符串（AC / 图纸 / 任务 id）")
    if not _is_int(revision) or revision < 1:
        raise LedgerError(f"{event_type}.object.revision 必须是 ≥1 的整数")
    if not isinstance(payload["reason"], str) or not payload["reason"].strip():
        raise LedgerError(f"{event_type}.reason 必须是非空字符串（为什么放行/授权）")
    if not _is_offset_time(payload["expires_at"]):
        raise LedgerError(
            f"{event_type}.expires_at 必须是带时区的 ISO-8601（到期判不了就不许入账）"
        )
    if not isinstance(payload["authorization"], str) or PRD_AUTHORIZATION.fullmatch(
        payload["authorization"]
    ) is None:
        raise LedgerError(
            f"{event_type}.authorization 必须是 operator@<时点或决定号>:<理由>（授权来源）"
        )


def _validate_prd_resigned_payload(payload: dict[str, Any]) -> None:
    """``prd.resigned``：新签名可核，且旧签名历史（``superseded``）逐字段可读。

    ``superseded`` 必须与 ``digest`` 不同：重签的定义就是「摘要被重算过」，
    摘要没变的重放走幂等分支，不该产生一条重签事件。
    """
    if not isinstance(payload["prd_id"], str) or not payload["prd_id"]:
        raise LedgerError("prd.resigned.prd_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("prd.resigned.revision 必须是 ≥1 的整数")
    for key in ("prd_hash", "digest"):
        if not _is_hex64(payload[key]):
            raise LedgerError(f"prd.resigned.{key} 必须是 64 位十六进制")
    if not isinstance(payload["confirmed_by"], str) or not payload["confirmed_by"]:
        raise LedgerError("prd.resigned.confirmed_by 必须是非空字符串")
    if not isinstance(payload["confirmed_at"], str) or not payload["confirmed_at"].strip():
        raise LedgerError("prd.resigned.confirmed_at 必须是非空字符串")
    superseded = payload["superseded"]
    if not isinstance(superseded, dict) or set(superseded) != {"digest", "at"}:
        raise LedgerError("prd.resigned.superseded 必须是 {digest,at}（旧签名前后两条）")
    if not _is_hex64(superseded["digest"]):
        raise LedgerError("prd.resigned.superseded.digest 必须是 64 位十六进制")
    if not isinstance(superseded["at"], str) or not superseded["at"].strip():
        raise LedgerError("prd.resigned.superseded.at 必须是非空字符串")
    if superseded["digest"] == payload["digest"]:
        raise LedgerError(
            "prd.resigned.superseded.digest 与 digest 相同：摘要没被重算，不算重签"
        )
    validator = payload["validator"]
    if not isinstance(validator, str) or PRD_VALIDATOR.fullmatch(validator) is None:
        raise LedgerError(f"prd.resigned.validator 必须是 codist.<module>，实际 {validator!r}")
    if validator == payload["confirmed_by"]:
        raise LedgerError(
            "prd.resigned 的 confirmed_by 与 validator 不得是同一个值：签署者与执行工具是两个字段"
        )
    if payload["confirmed_by"] not in ("agent", "operator"):
        raise LedgerError("prd.resigned.confirmed_by 只能是 agent 或 operator")
    authorization = payload.get("authorization")
    if payload["confirmed_by"] == "operator" and authorization is None:
        raise LedgerError(
            "prd.resigned 的 operator 签名没有授权来源：没有显式授权时不得写 confirmed_by=operator"
        )
    if authorization is not None and (
        not isinstance(authorization, str) or PRD_AUTHORIZATION.fullmatch(authorization) is None
    ):
        raise LedgerError("prd.resigned.authorization 必须是 operator@<时点或决定号>:<理由>")


def _object_key(identity: Any) -> str | None:
    """对象身份 → fold 的键 ``"<kind>/<id>@<revision>"``；认不出就返回 ``None``。"""
    if not isinstance(identity, dict):
        return None
    kind, object_id = identity.get("kind"), identity.get("id")
    if not isinstance(kind, str) or not isinstance(object_id, str):
        return None
    revision = identity.get("rev", identity.get("revision"))
    return f"{kind}/{object_id}@{revision}"


def fold_review_states(events: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """把事件流水折成「每个对象版本的评审状态」（REQ-110 / AC-134 c3）。

    三种状态互斥且可区分：

    - ``reviewed``：该对象版本有 ``review.received`` 且 ``verdict`` 属于
      :data:`PASSING_VERDICTS`（**评审过**）；
    - ``waived``：该对象版本有 ``review.waived``（**豁免放行**）；
    - 其它（包括压根没有事件的对象）：:data:`UNRECORDED`（**没有记录**）。

    豁免放行**优先且不得被读成评审过**：同一对象既有评审事件又有豁免事件时按
    ``waived`` 读（保守读法——豁免的存在说明放行不是评审给的）。对象身份对
    ``review.waived`` 取 payload 里已校验过的 ``object``（含版本），对
    ``review.received`` 取封套 ``object``（该事件“关于哪个对象”）。纯函数：只读传入
    的事件，不读盘、不取墙钟。
    """
    folded: dict[str, dict[str, Any]] = {}
    for event in events:
        if not isinstance(event, dict):
            continue
        event_type = event.get("type")
        if event_type not in (REVIEW_WAIVED, "review.received"):
            continue
        payload = event.get("payload")
        payload = payload if isinstance(payload, dict) else {}
        identity = payload.get("object") if event_type == REVIEW_WAIVED else event.get("object")
        key = _object_key(identity)
        if key is None:
            continue
        entry = folded.setdefault(
            key, {"state": UNRECORDED, "object": dict(identity), "reviews": [], "waivers": []}
        )
        if event_type == REVIEW_WAIVED:
            entry["state"] = WAIVED
            entry["waivers"].append({
                "seq": event.get("seq"),
                "at": event.get("at"),
                "reason": payload.get("reason"),
                "expires_at": payload.get("expires_at"),
                "authorization": payload.get("authorization"),
            })
            continue
        if payload.get("verdict") not in PASSING_VERDICTS:
            continue
        entry["reviews"].append({
            "seq": event.get("seq"),
            "at": event.get("at"),
            "verdict": payload.get("verdict"),
        })
        if entry["state"] != WAIVED:
            entry["state"] = REVIEWED
    return folded


def review_state(
    events: Iterable[dict[str, Any]], *, object_kind: str, object_id: str, revision: int
) -> str:
    """单个对象版本的评审状态；没有记录时返回 :data:`UNRECORDED`（不返回 ``None``）。"""
    key = _object_key({"kind": object_kind, "id": object_id, "rev": revision})
    entry = fold_review_states(events).get(key or "")
    return entry["state"] if entry else UNRECORDED


def _validate_milestone_payload(payload: dict[str, Any]) -> None:
    """``milestone.closed``：恰好两键，里程碑 id 形如 ``M<数字>``，摘要 64 位十六进制。"""
    required = {"milestone_id", "evidence_digest"}
    if set(payload) != required:
        raise LedgerError("milestone.closed payload 字段不匹配")
    milestone_id = payload["milestone_id"]
    if not isinstance(milestone_id, str) or re.fullmatch(r"M[0-9]{1,2}[A-Z]?", milestone_id) is None:
        raise LedgerError("milestone.closed.milestone_id 必须是 M<数字>[字母] 形式的非空字符串")
    if not _is_hex64(payload["evidence_digest"]):
        raise LedgerError("milestone.closed.evidence_digest 必须是 64 位十六进制")


def _validate_drawing_payload(payload: dict[str, Any]) -> None:
    """``drawing.validated``：图纸 id、版本、两个哈希、PRD 引用与任务清单。

    ``@6`` 起多三个**可选**键（REQ-35/38，字段闭集不变）：``reason``（``repair`` /
    ``scope``）、``scope_change{added_refs[],removed_refs[]}`` 与 ``milestone``。
    前两个是 amend 的范围记录；``milestone`` 是下一版做差集的**可信比较面**
    （账本封装 hash 覆盖它，旧事件没有就 fail-closed，不拿未核验的 registry 猜）。
    旧事件没有它们，字节与幂等键都不变；未知键仍然拒绝。
    """
    required = {DRAWING_ID, DRAWING_REVISION, DRAWING_HASH, DRAWING_JSON_HASH, "prd", DRAWING_TASK_IDS}
    optional = {"reason", "scope_change", "milestone"}
    if not required <= set(payload) or set(payload) - required - optional:
        raise LedgerError("drawing.validated payload 字段不匹配")
    if not isinstance(payload[DRAWING_ID], str) or not payload[DRAWING_ID]:
        raise LedgerError("drawing.validated.drawing_id 必须是非空字符串")
    if not _is_int(payload[DRAWING_REVISION]) or payload[DRAWING_REVISION] < 1:
        raise LedgerError("drawing.validated.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload[DRAWING_HASH]) or not _is_hex64(payload[DRAWING_JSON_HASH]):
        raise LedgerError("drawing.validated 的哈希必须是 64 位十六进制")
    prd = payload["prd"]
    if not isinstance(prd, dict) or set(prd) != {"id", "rev", "hash"}:
        raise LedgerError("drawing.validated.prd 必须是 {id,rev,hash}")
    if not isinstance(prd["id"], str) or not prd["id"]:
        raise LedgerError("drawing.validated.prd.id 必须是非空字符串")
    if not _is_int(prd["rev"]) or prd["rev"] < 1:
        raise LedgerError("drawing.validated.prd.rev 必须是 ≥1 的整数")
    if not _is_hex64(prd["hash"]):
        raise LedgerError("drawing.validated.prd.hash 必须是 64 位十六进制")
    task_ids = payload[DRAWING_TASK_IDS]
    if not isinstance(task_ids, list) or any(not isinstance(item, str) for item in task_ids):
        raise LedgerError("drawing.validated.task_ids 必须是字符串数组")
    if "reason" in payload:
        if payload["reason"] not in ("repair", "scope"):
            raise LedgerError("drawing.validated.reason 只能是 repair / scope")
    if "milestone" in payload:
        milestone = payload["milestone"]
        if not isinstance(milestone, str) or re.fullmatch(r"M[0-9]{1,2}[A-Z]?", milestone) is None:
            raise LedgerError("drawing.validated.milestone 必须是 M1 / M12 / M5B 形式")
    if "scope_change" in payload:
        _validate_scope_change(payload["scope_change"])


#: ``drawing.validated.scope_change.removed_refs[]`` 的四段去向（REQ-35）。
REMOVED_REF_KEYS = frozenset({"ref", "to", "approved_by", "at"})


def _validate_scope_change(value: Any) -> None:
    """范围记录：``added_refs[]`` 与带四段去向的 ``removed_refs[]``，缺一段即拒。"""
    if not isinstance(value, dict) or set(value) != {"added_refs", "removed_refs"}:
        raise LedgerError("drawing.validated.scope_change 必须是 {added_refs,removed_refs}")
    added = value["added_refs"]
    if not isinstance(added, list) or any(not isinstance(item, str) or not item for item in added):
        raise LedgerError("scope_change.added_refs 必须是非空字符串数组")
    removed = value["removed_refs"]
    if not isinstance(removed, list):
        raise LedgerError("scope_change.removed_refs 必须是数组")
    for entry in removed:
        if not isinstance(entry, dict) or set(entry) != REMOVED_REF_KEYS:
            raise LedgerError("scope_change.removed_refs 每条必须是 {ref,to,approved_by,at}")
        for key in sorted(REMOVED_REF_KEYS):
            if not isinstance(entry[key], str) or not entry[key].strip():
                raise LedgerError(f"scope_change.removed_refs.{key} 必须是非空字符串")


#: ``arch.registered`` 的必填子集（旧事件只有这些）。
ARCH_PAYLOAD_REQUIRED = frozenset({ARCH_ID, ARCH_REVISION, ARCH_HASH})
#: ``@3`` 起新增的可选键：``schema`` / ``snapshot{path,sha256}`` / ``confirmation`` / ``rollback_of``。
ARCH_PAYLOAD_OPTIONAL = frozenset(
    {"schema", "prd", "component_count", "module_count", "snapshot", "confirmation",
     "rollback_of"}
)
ARCH_CONFIRMATION_KEYS = frozenset({"by", "at", "capability_ref", "reason"})


def _validate_arch_payload(payload: dict[str, Any]) -> None:
    """``arch.registered``：必填子集 + 可选快照/签字/回滚；旧事件原样可读（REQ-96）。"""
    if not ARCH_PAYLOAD_REQUIRED <= set(payload) or set(payload) - (
        ARCH_PAYLOAD_REQUIRED | ARCH_PAYLOAD_OPTIONAL
    ):
        raise LedgerError("arch.registered payload 字段不匹配")
    if not isinstance(payload[ARCH_ID], str) or not payload[ARCH_ID]:
        raise LedgerError("arch.registered.arch_id 必须是非空字符串")
    if not _is_int(payload[ARCH_REVISION]) or payload[ARCH_REVISION] < 1:
        raise LedgerError("arch.registered.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload[ARCH_HASH]):
        raise LedgerError("arch.registered.arch_hash 必须是 64 位十六进制")
    if "schema" in payload and payload["schema"] != "codist/arch@3":
        raise LedgerError("arch.registered.schema 只能是 codist/arch@3")
    if payload.get("schema") == "codist/arch@3" and "snapshot" not in payload:
        raise LedgerError("arch.registered 的 @3 事件必须带 snapshot{path,sha256}")
    if "snapshot" in payload:
        snapshot = payload["snapshot"]
        if not isinstance(snapshot, dict) or set(snapshot) != {"path", "sha256"}:
            raise LedgerError("arch.registered.snapshot 必须是 {path,sha256}")
        path = snapshot["path"]
        if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
            raise LedgerError("arch.registered.snapshot.path 必须是仓库相对 POSIX 路径")
        if not _is_hex64(snapshot["sha256"]):
            raise LedgerError("arch.registered.snapshot.sha256 必须是 64 位十六进制")
    if "confirmation" in payload:
        confirmation = payload["confirmation"]
        if not isinstance(confirmation, dict) or not set(confirmation) <= ARCH_CONFIRMATION_KEYS:
            raise LedgerError("arch.registered.confirmation 字段不匹配")
        if confirmation.get("by") not in ("operator", "supervisor"):
            raise LedgerError("arch.registered.confirmation.by 只能是 operator / supervisor")
        if not isinstance(confirmation.get("at"), str) or not confirmation["at"].strip():
            raise LedgerError("arch.registered.confirmation.at 必须是非空字符串")
        for key in ("capability_ref", "reason"):
            if key in confirmation and (
                not isinstance(confirmation[key], str) or not confirmation[key].strip()
            ):
                raise LedgerError(f"arch.registered.confirmation.{key} 必须是非空字符串")
    if "rollback_of" in payload:
        value = payload["rollback_of"]
        if not _is_int(value) or value < 1 or value >= payload["revision"]:
            raise LedgerError("arch.registered.rollback_of 必须是小于 revision 的正整数")


#: ``milestones.confirmed`` 的必填子集（旧事件只有这些）。
PLAN_PAYLOAD_REQUIRED = frozenset({PLAN_PRD_ID, PLAN_PRD_REVISION, "milestone_count", "requirement_count"})
#: ``plan-milestones@2`` 起新增的可选键：ARCH 引用块与规模提示摘要。
#: 可选键的**唯一来源**是 :mod:`codist.ledger_shapes` 的同一行；这里只把深校验
#: 额外需要的两个键名并进来，避免第二张表与顶层表漂移（T12 的 ``plan_digest``
#: 就是加在这里的可选键）。
PLAN_PAYLOAD_OPTIONAL = frozenset({"arch", "scale_hint"}) | frozenset(
    ledger_shapes.SHAPES["milestones.confirmed"].optional
)


def _validate_plan_payload(payload: dict[str, Any]) -> None:
    """``milestones.confirmed``：必填子集 + 可选 ``arch{id,rev,hash}`` / ``scale_hint``。"""
    if not PLAN_PAYLOAD_REQUIRED <= set(payload) or set(payload) - (
        PLAN_PAYLOAD_REQUIRED | PLAN_PAYLOAD_OPTIONAL
    ):
        raise LedgerError("milestones.confirmed payload 字段不匹配")
    if not isinstance(payload[PLAN_PRD_ID], str) or not payload[PLAN_PRD_ID]:
        raise LedgerError("milestones.confirmed.prd_id 必须是非空字符串")
    if not _is_int(payload[PLAN_PRD_REVISION]) or payload[PLAN_PRD_REVISION] < 1:
        raise LedgerError("milestones.confirmed.prd_rev 必须是 ≥1 的整数")
    for key in ("milestone_count", "requirement_count"):
        if not _is_int(payload[key]) or payload[key] < 0:
            raise LedgerError(f"milestones.confirmed.{key} 必须是非负整数")
    if "arch" in payload:
        arch = payload["arch"]
        if not isinstance(arch, dict) or set(arch) != {"id", "rev", "hash"}:
            raise LedgerError("milestones.confirmed.arch 必须是 {id,rev,hash}")
        if not isinstance(arch["id"], str) or not arch["id"]:
            raise LedgerError("milestones.confirmed.arch.id 必须是非空字符串")
        if not _is_int(arch["rev"]) or arch["rev"] < 1:
            raise LedgerError("milestones.confirmed.arch.rev 必须是 ≥1 的整数")
        if not _is_hex64(arch["hash"]):
            raise LedgerError("milestones.confirmed.arch.hash 必须是 64 位十六进制")
    if "scale_hint" in payload:
        hint = payload["scale_hint"]
        if not isinstance(hint, dict) or not {"mode", "derived_count"} <= set(hint):
            raise LedgerError("milestones.confirmed.scale_hint 必须带 mode 与 derived_count")
        if hint["mode"] not in ("percent", "target_count", "na"):
            raise LedgerError("milestones.confirmed.scale_hint.mode 只能是 percent / target_count / na")
        if not _is_int(hint["derived_count"]) or hint["derived_count"] < 1:
            raise LedgerError("milestones.confirmed.scale_hint.derived_count 必须是正整数")
    if PLAN_DIGEST in payload and not _is_hex64(payload[PLAN_DIGEST]):
        raise LedgerError("milestones.confirmed.plan_digest 必须是 64 位十六进制")


def _validate_skip_payload(event_type: str, payload: dict[str, Any]) -> None:
    """Check authorization and payload shape without consulting current registrations."""
    if not payload["task_id"]:
        raise LedgerError(f"{event_type}.task_id 必须是非空字符串")
    for key in ("capability_ref", "reason"):
        if not payload[key].strip():
            raise LedgerError(f"{event_type}.{key} 必须是非空字符串（谁授权、为什么）")
    if "drawing_id" in payload and not payload["drawing_id"]:
        raise LedgerError(f"{event_type}.drawing_id 必须是非空字符串")
    if event_type == "task.resumed":
        return
    kind = payload.get("kind")
    if kind not in plan_model.SKIP_KINDS:
        raise LedgerError("task.skipped.kind 只能是 superseded / deferred")
    if kind == "superseded":
        if not payload.get("superseded_by", "").strip():
            raise LedgerError("task.skipped 是 superseded，必须带 superseded_by 指向接手任务")
    elif "superseded_by" in payload:
        raise LedgerError("task.skipped 是 deferred，不该带 superseded_by")
    if issue := flow_model.validate_skip_payload(payload):
        raise LedgerError(issue.detail)


def envelope_report(events: Iterable[dict[str, Any]]) -> dict[str, int]:
    """封套报告（纯函数）：逐条核对 11 字段、type 闭集、hash 复算与 payload 上限。

    只读传入的事件迭代，不打开文件、不读 HEAD 缓存、不依赖 cwd；返回
    ``{field_count, type_count, event_count}``，两个规模直接取自闭集常量而不是字面量。
    """
    count = 0
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict):
            raise EnvelopeError(f"第 {index} 条事件不是 JSON 对象", code="E_LEDGER_SCHEMA")
        actual = set(event)
        if actual != ENVELOPE_KEYS:
            parts = []
            missing = sorted(ENVELOPE_KEYS - actual)
            extra = sorted(actual - ENVELOPE_KEYS)
            if missing:
                parts.append(f"缺 {missing}")
            if extra:
                parts.append(f"多 {extra}")
            raise EnvelopeError(
                f"第 {index} 条事件的封套字段不完整：{'，'.join(parts)}",
                code="E_LEDGER_SCHEMA",
            )
        event_type = event["type"]
        if not isinstance(event_type, str) or event_type not in EVENT_TYPES:
            raise EnvelopeError(
                f"第 {index} 条事件类型未登记：{event_type!r}", code="E_LEDGER_SCHEMA"
            )
        # 与 verify_chain 同源：同一个 envelope_hash，避免两套哈希口径。
        # 规范化/UTF-8 编码失败（inf/nan、孤立代理字符）是输入错误，必须退 2 而不是崩。
        try:
            expected_hash = envelope_hash(event)
        except (TypeError, ValueError):
            raise EnvelopeError(
                f"第 {index} 条事件含非 JSON 安全值，封套 hash 无法复算",
                code="E_LEDGER_SCHEMA",
            ) from None
        if event["hash"] != expected_hash:
            raise EnvelopeError(
                f"第 {index} 条事件的 hash 无法从 prev_hash 复算", code="E_LEDGER_SCHEMA"
            )
        try:
            size = len(canonical_bytes(event["payload"]))
        except (TypeError, ValueError):
            raise EnvelopeError(
                f"第 {index} 条事件的 payload 含非 JSON 安全值，无法度量字节数",
                code="E_LEDGER_SCHEMA",
            ) from None
        if size > MAX_PAYLOAD_BYTES:
            raise EnvelopeError(
                f"第 {index} 条事件 payload {size} 字节超过上限 {MAX_PAYLOAD_BYTES}",
                code="E_PAYLOAD_TOO_LARGE",
            )
        count += 1
    return {
        "field_count": len(ENVELOPE_KEYS),
        "type_count": len(EVENT_TYPES),
        "event_count": count,
    }


def payload_report(events: Iterable[dict[str, Any]]) -> int:
    """逐条按形状表校验 payload，返回条数；拒绝一律是 ``E_LEDGER_SCHEMA``。

    ``--schema`` 只查封套时，一条“类型在闭集里、payload 缺 expires_at”的事件仍能过门
    （REQ-110 的反面）。这个入口把 ``validate_payload`` 接到只读模式上：判据仍只有
    一份（形状表 + 深校验），拒绝码沿用封套子模式的 ``E_LEDGER_SCHEMA``，文案点名
    事件类型与缺/坏的字段。纯函数：不读盘、不依赖 cwd。
    """
    count = 0
    for index, event in enumerate(events, start=1):
        if not isinstance(event, dict):
            raise EnvelopeError(f"第 {index} 条事件不是 JSON 对象", code="E_LEDGER_SCHEMA")
        try:
            validate_payload(event.get("type"), event.get("payload"), for_write=False)
        except LedgerError as exc:
            raise EnvelopeError(
                f"第 {index} 条事件（{event.get('type')}）的 payload 不合形状：{exc.detail}",
                code="E_LEDGER_SCHEMA",
            ) from exc
        count += 1
    return count


def verify_chain(
    events: list[dict[str, Any]], *, first_seq: int = 1, prev_hash: str = ZERO_HASH
) -> int:
    """校验 seq、prev_hash、hash 与封套形状；返回事件条数。"""
    prev = prev_hash
    for index, event in enumerate(events, start=first_seq):
        if not isinstance(event, dict) or set(event) != ENVELOPE_KEYS:
            raise LedgerError(f"第 {index} 条事件的封套字段不完整")
        if not _is_int(event["v"]) or event["v"] != 1:
            raise LedgerError(f"第 {index} 条事件的 v 必须是 1")
        if not _is_int(event["seq"]) or event["seq"] != index:
            raise LedgerError(f"第 {index} 条事件的 seq 应为 {index}，实际 {event['seq']}")
        if event["prev_hash"] != prev:
            raise LedgerError(f"第 {index} 条事件的 prev_hash 不连续")
        if event["hash"] != envelope_hash(event):
            raise LedgerError(f"第 {index} 条事件的 hash 不匹配")
        if not isinstance(event["type"], str) or event["type"] not in EVENT_TYPES:
            raise LedgerError(f"第 {index} 条事件类型未登记：{event['type']}")
        if not isinstance(event["event_id"], str) or not isinstance(event["at"], str):
            raise LedgerError(f"第 {index} 条事件的 event_id / at 不合法")
        if event["cause_seq"] is not None and not _is_int(event["cause_seq"]):
            raise LedgerError(f"第 {index} 条事件的 cause_seq 不合法")
        actor = event["actor"]
        if not isinstance(actor, dict) or not isinstance(actor.get("role"), str) or actor.get("role") not in ROLES:
            raise LedgerError(f"第 {index} 条事件的 actor.role 不合法")
        if event["type"] in (RATCHET_ALLOCATED, ARCH_MODULE_PROVISIONAL, EVIDENCE_WAIVED) and actor["role"] not in allowed_roles(event["type"]):
            raise LedgerError(f"第 {index} 条事件的 actor.role 无权产生 {event['type']}")
        obj = event["object"]
        if not isinstance(obj, dict) or not isinstance(obj.get("kind"), str) or obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"第 {index} 条事件的 object.kind 不合法")
        validate_payload(event["type"], event["payload"], for_write=False, object_kind=obj["kind"])
        prev = event["hash"]
    return len(events)


def allowed_roles(event_type: str) -> frozenset[str]:
    """该类事件的发起者闭集；未登记的类型返回空集，不默认放行给任何人。"""
    return _CAPABILITIES.get(event_type, _NOBODY)


def verify_events(events: list[dict[str, Any]]) -> int:
    """兼容旧消费者：从创世事件校验整条链。"""
    return verify_chain(events)
