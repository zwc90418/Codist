"""账本领域合同：封套、权限与纯函数链校验。"""

from __future__ import annotations

import re
from typing import Any, Iterable

from . import ledger_shapes
from .canonical import canonical_bytes, sha256_hex
from .ledger_codes import spec

ZERO_HASH = "0" * 64
MAX_SEGMENT_BYTES = 8 * 1024 * 1024
MAX_SEGMENT_EVENTS = 20000
HIGH_WATER_PERCENT = 90
# 单条事件的 payload 上限：按规范化 JSON 的 UTF-8 字节数算（与哈希同口径）。
MAX_PAYLOAD_BYTES = 4 * 1024


def should_rotate(byte_count: int, event_count: int) -> bool:
    """追加前用整数比较水线，不以写后大小拒绝或回滚事件。"""
    if type(byte_count) is not int or type(event_count) is not int or min(byte_count, event_count) < 0:
        raise ValueError("段用量必须是非负整数")
    return (
        byte_count * 100 >= MAX_SEGMENT_BYTES * HIGH_WATER_PERCENT
        or event_count * 100 >= MAX_SEGMENT_EVENTS * HIGH_WATER_PERCENT
    )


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
    {"task", "prd", "drawing", "review", "dispatch", "proposal", "grant", "note", "milestone", "system", "arch"}
)

EVENT_TYPES = frozenset(
    {
        "prd.registered",
        "drawing.validated",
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
        "finding.resolved",
        "finding.disputed",
        "finding.adjudicated",
        "dispatch.requested",
        "dispatch.ended",
        "proposal.raised",
        "proposal.decided",
        "note.recorded",
        "note.closed",
        "grant.issued",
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
        "capability.denied",
    }
)

_SUPERVISOR_ONLY = frozenset({"supervisor"})
_NOBODY = frozenset()
# REQ-03：能力表对 EVENT_TYPES 全覆盖，不留默认值。
# 前七条是 validator 的写路径（校验器写状态），后五条是 domain 角色写自己的产物，
# 其余 supervisor 写流程状态；未登记的类型一律空集，不许默认放给任何人。
_CAPABILITIES: dict[str, frozenset[str]] = {
    "prd.registered": frozenset({"validator"}),
    "drawing.validated": frozenset({"validator"}),
    "drawing.rejected": frozenset({"validator"}),
    "drawing.closed": frozenset({"validator"}),
    "drawing.reopened": frozenset({"supervisor"}),
    "milestones.confirmed": frozenset({"validator"}),
    "milestone.closed": frozenset({"validator"}),
    "arch.registered": frozenset({"validator"}),
    "capability.denied": frozenset({"validator"}),
    "system.recovered": frozenset({"validator"}),
    "proposal.raised": frozenset({"worker"}),
    "note.recorded": frozenset({"worker"}),
    "finding.disputed": frozenset({"worker"}),
    "review.received": frozenset({"reviewer"}),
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
    "dispatch.requested": frozenset({"supervisor"}),
    "dispatch.ended": frozenset({"supervisor"}),
    "proposal.decided": frozenset({"supervisor"}),
    "grant.issued": frozenset({"supervisor"}),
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


class LedgerError(RuntimeError):
    """带闭集拒绝码的账本错误；保留旧异常类型与单参数调用。"""

    def __init__(self, detail: str, *, code: str = "E_SEGMENT_TAMPERED") -> None:
        spec(code)
        self.code = code
        self.detail = detail
        super().__init__(detail)


class CapabilityError(LedgerError):
    """发起者无权产生该类事件。"""

    def __init__(self, detail: str) -> None:
        super().__init__(detail, code="E_CAPABILITY")


class LedgerBusy(LedgerError):
    """另一个写者持有锁；并发冲突有自己的码，不冒充篡改。"""

    def __init__(self, detail: str) -> None:
        super().__init__(detail, code="E_LEDGER_BUSY")


class PayloadSchemaError(LedgerError):
    """payload 形状/深校验拒绝：是**输入错误**，不是链被改。

    码仍沿用既有链拒绝码 ``E_SEGMENT_TAMPERED``（``ledger_codes`` 闭集本轮不改），
    但消费者可以用类型或 ``error_class`` 结构化区分「事件 payload 不合法」与
    「段字节被改」，不需要从文案猜（R6）。``validate_payload`` 只抛这个子类型。
    """

    error_class = "payload_schema"

    def __init__(self, detail: str) -> None:
        super().__init__(detail, code="E_SEGMENT_TAMPERED")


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


def validate_payload(event_type: str, payload: Any) -> None:
    """按事件类型校验 payload 形状；所有拒绝都抛 :class:`PayloadSchemaError`。

    入口先过 :mod:`codist.ledger_shapes` 的顶层表（36 类全覆盖、未知键一律拒、
    精确类型），再跑六组历史的**深校验**（``drawing.validated`` /
    ``task.skipped``+``task.resumed`` / ``milestone.closed`` / ``arch.registered`` /
    ``milestones.confirmed`` / ``prd.registered``）。表里没有的类型不是「放行」，
    而是拒绝——新增事件类型必须同时登记形状。
    """
    problems = ledger_shapes.violations(event_type, payload)
    if problems:
        raise PayloadSchemaError(ledger_shapes.shape_message(event_type, problems))
    try:
        _validate_payload_deep(event_type, payload)
    except LedgerError as exc:
        if isinstance(exc, PayloadSchemaError):
            raise
        # 深校验的拒绝同样是「payload 不合法」（输入错误），不是链损坏；
        # 统一成 PayloadSchemaError，消费者可用类型/error_class 区分。
        raise PayloadSchemaError(exc.detail) from exc


def _validate_payload_deep(event_type: str, payload: dict[str, Any]) -> None:
    """原有六组深校验（只由 :func:`validate_payload` 调用）。"""
    if event_type == "drawing.validated":
        _validate_drawing_payload(payload)
        return
    if event_type in ("task.skipped", "task.resumed"):
        _validate_skip_payload(event_type, payload)
        return
    if event_type == "milestone.closed":
        _validate_milestone_payload(payload)
        return
    if event_type == "arch.registered":
        _validate_arch_payload(payload)
        return
    if event_type == "milestones.confirmed":
        _validate_plan_payload(payload)
        return
    if event_type != "prd.registered":
        return
    _validate_prd_registered_payload(payload)


#: ``prd.registered`` 的必填面（历史事件）与新格式可选键（REQ-109 / ``@2``）。
PRD_PAYLOAD_REQUIRED = frozenset({
    "prd_id",
    "revision",
    "prd_hash",
    "digest",
    "title",
    "req_count",
    "ac_count",
    "confirmed_by",
    "confirmed_at",
})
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
    if not isinstance(payload["prd_id"], str) or not payload["prd_id"]:
        raise LedgerError("prd.registered.prd_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("prd.registered.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload["prd_hash"]) or not _is_hex64(payload["digest"]):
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


def _validate_milestone_payload(payload: dict[str, Any]) -> None:
    """``milestone.closed``：恰好两键，里程碑 id 形如 ``M<数字>``，摘要 64 位十六进制。"""
    required = {"milestone_id", "evidence_digest"}
    if set(payload) != required:
        raise LedgerError("milestone.closed payload 字段不匹配")
    milestone_id = payload["milestone_id"]
    if not isinstance(milestone_id, str) or re.fullmatch(r"M[0-9]+", milestone_id) is None:
        raise LedgerError("milestone.closed.milestone_id 必须是 M<数字> 形式的非空字符串")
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
    required = {"drawing_id", "revision", "drawing_hash", "json_hash", "prd", "task_ids"}
    optional = {"reason", "scope_change", "milestone"}
    if not required <= set(payload) or set(payload) - required - optional:
        raise LedgerError("drawing.validated payload 字段不匹配")
    if not isinstance(payload["drawing_id"], str) or not payload["drawing_id"]:
        raise LedgerError("drawing.validated.drawing_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("drawing.validated.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload["drawing_hash"]) or not _is_hex64(payload["json_hash"]):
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
    task_ids = payload["task_ids"]
    if not isinstance(task_ids, list) or any(not isinstance(item, str) for item in task_ids):
        raise LedgerError("drawing.validated.task_ids 必须是字符串数组")
    if "reason" in payload:
        if payload["reason"] not in ("repair", "scope"):
            raise LedgerError("drawing.validated.reason 只能是 repair / scope")
    if "milestone" in payload:
        milestone = payload["milestone"]
        if not isinstance(milestone, str) or re.fullmatch(r"M[0-9]{1,2}", milestone) is None:
            raise LedgerError("drawing.validated.milestone 必须是 M1 / M12 形式")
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
ARCH_PAYLOAD_REQUIRED = frozenset({"arch_id", "revision", "arch_hash"})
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
    if not isinstance(payload["arch_id"], str) or not payload["arch_id"]:
        raise LedgerError("arch.registered.arch_id 必须是非空字符串")
    if not _is_int(payload["revision"]) or payload["revision"] < 1:
        raise LedgerError("arch.registered.revision 必须是 ≥1 的整数")
    if not _is_hex64(payload["arch_hash"]):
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
PLAN_PAYLOAD_REQUIRED = frozenset(
    {"prd_id", "prd_rev", "milestone_count", "requirement_count"}
)
#: ``plan-milestones@2`` 起新增的可选键：ARCH 引用块与规模提示摘要。
PLAN_PAYLOAD_OPTIONAL = frozenset({"arch", "scale_hint"})


def _validate_plan_payload(payload: dict[str, Any]) -> None:
    """``milestones.confirmed``：必填子集 + 可选 ``arch{id,rev,hash}`` / ``scale_hint``。"""
    if not PLAN_PAYLOAD_REQUIRED <= set(payload) or set(payload) - (
        PLAN_PAYLOAD_REQUIRED | PLAN_PAYLOAD_OPTIONAL
    ):
        raise LedgerError("milestones.confirmed payload 字段不匹配")
    if not isinstance(payload["prd_id"], str) or not payload["prd_id"]:
        raise LedgerError("milestones.confirmed.prd_id 必须是非空字符串")
    if not _is_int(payload["prd_rev"]) or payload["prd_rev"] < 1:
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


#: ``task.skipped`` / ``task.resumed`` 的 payload 形状（REQ-40）。
SKIP_PAYLOAD_REQUIRED = frozenset({"task_id", "capability_ref", "reason"})
SKIP_PAYLOAD_KEYS = SKIP_PAYLOAD_REQUIRED | {"drawing_id", "kind", "superseded_by"}
SKIP_KINDS = frozenset({"superseded", "deferred"})


def _validate_skip_payload(event_type: str, payload: dict[str, Any]) -> None:
    """skip/resume 的授权字段与 superseded_by 形状；状态语义（只许复活 deferred）在 fold 层。

    ``task.skipped`` 必带 ``kind``；``superseded`` 必带 ``superseded_by``。
    ``task.resumed`` 不带 ``kind``（复活的是哪一类由 fold 按账本里的 skip 记录判）。
    """
    if not SKIP_PAYLOAD_REQUIRED <= set(payload) or set(payload) - SKIP_PAYLOAD_KEYS:
        raise LedgerError(f"{event_type} payload 字段不匹配")
    if not isinstance(payload["task_id"], str) or not payload["task_id"]:
        raise LedgerError(f"{event_type}.task_id 必须是非空字符串")
    for key in ("capability_ref", "reason"):
        if not isinstance(payload[key], str) or not payload[key].strip():
            raise LedgerError(f"{event_type}.{key} 必须是非空字符串（谁授权、为什么）")
    if "drawing_id" in payload and (
        not isinstance(payload["drawing_id"], str) or not payload["drawing_id"]
    ):
        raise LedgerError(f"{event_type}.drawing_id 必须是非空字符串")
    if event_type == "task.resumed":
        if "kind" in payload or "superseded_by" in payload:
            raise LedgerError("task.resumed 不带 kind / superseded_by；复活对象由账本里的 skip 记录判")
        return
    kind = payload.get("kind")
    if kind not in SKIP_KINDS:
        raise LedgerError("task.skipped.kind 只能是 superseded / deferred")
    if kind == "superseded":
        replacement = payload.get("superseded_by")
        if not isinstance(replacement, str) or not replacement.strip():
            raise LedgerError("task.skipped 是 superseded，必须带 superseded_by 指向接手任务")
    elif "superseded_by" in payload:
        raise LedgerError("task.skipped 是 deferred，不该带 superseded_by")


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
        obj = event["object"]
        if not isinstance(obj, dict) or not isinstance(obj.get("kind"), str) or obj.get("kind") not in OBJECT_KINDS:
            raise LedgerError(f"第 {index} 条事件的 object.kind 不合法")
        validate_payload(event["type"], event["payload"])
        prev = event["hash"]
    return len(events)


def allowed_roles(event_type: str) -> frozenset[str]:
    """该类事件的发起者闭集；未登记的类型返回空集，不默认放行给任何人。"""
    return _CAPABILITIES.get(event_type, _NOBODY)


def verify_events(events: list[dict[str, Any]]) -> int:
    """兼容旧消费者：从创世事件校验整条链。"""
    return verify_chain(events)
