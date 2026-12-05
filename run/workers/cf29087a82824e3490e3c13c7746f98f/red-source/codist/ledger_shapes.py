"""账本事件 payload 形状表：``EVENT_TYPES`` 里的每一类都必须在这里登记。

为什么要有这张表
----------------
``ledger_core.validate_payload`` 过去只深校验六类事件，其余类型只要求「是 JSON
对象」。于是任何拼错的键、漏掉的字段、把字符串写成整数的事件都能进链，直到某个
消费者读不到字段才暴露。这里把事件闭集里**每一类**的 **必填 / 可选键与每键类型**
一次写死：

- **未知键一律拒**：不猜默认值、不忽略拼写错误；
- 类型是**精确类型**（``bool`` 不冒充 ``int``），``None`` 只出现在生产者明确允许
  空值的键上（``dispatch.ended`` 的 ``exit_code`` / ``error_class`` / ``tier`` /
  ``blocked_code``：超时或崩溃时它们确实没有值）；
- 该表与 ``ledger_core.EVENT_TYPES`` 的全集一致，由
  ``tests/test_event_payload_shapes.py`` 锁住（新增/删除事件类型必须同步改这里）。

历史 175 条真实事件的键就是契约的一部分：表里的 required / optional 是照真实
事件与**生产者代码**（``prd.py`` / ``drawing.py`` / ``dispatch.py`` / ``closure.py`` /
``milestones.py`` / ``arch_register.py`` / ``_ledger_recover.py`` / ``ledger_store.py``）
定的，不是「先放行再收紧」。类型只声明到顶层：深一层（例如 ``drawing.validated.prd``
的 ``{id,rev,hash}``）仍由 ``ledger_core`` 里原有的六类深校验负责。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Mapping

#: 一个键允许的类型。``tuple`` 表示「任一」（只对生产者确实写 ``None`` 的键使用）。
FieldType = type | tuple[type, ...]

_NONE = type(None)


@dataclass(frozen=True, slots=True)
class Shape:
    """一类事件的 payload 形状：必填键、可选键，各自的目标类型。"""

    required: Mapping[str, FieldType]
    optional: Mapping[str, FieldType] = field(default_factory=dict)


def _requires(**fields: FieldType) -> dict[str, FieldType]:
    return dict(fields)


def _optional(**fields: FieldType) -> dict[str, FieldType]:
    return dict(fields)


#: 事件闭集（``ledger_core.EVENT_TYPES``）的 payload 形状表。键序即文档顺序，便于人读。
SHAPES: dict[str, Shape] = {
    # ---------------------------------------------------------------- 交付
    "prd.registered": Shape(
        # ``prd._registered_payload``；``docs/PRD.draft.md`` §6.1。
        # @2（REQ-109）起多三个**可选**键：``schema`` 是新格式标记，``validator`` 记执行
        # 写入的工具模块，``authorization`` 记代签的授权来源。历史事件没有它们，
        # 必填面不动（ratchet）；新格式事件的完整性由 ``ledger_core`` 的深校验锁住。
        required=_requires(
            prd_id=str, revision=int, prd_hash=str, digest=str, title=str,
            req_count=int, ac_count=int, confirmed_by=str, confirmed_at=str,
        ),
        optional=_optional(schema=str, validator=str, authorization=str),
    ),
    "prd.resigned": Shape(
        # 升版重签（REQ-111）：新签名 + 被取代的旧签名 ``{digest,at,by}``。
        # 旧签名只进历史、不覆盖；历史从账本按 (prd_id, revision) 读前后两条。
        required=_requires(
            prd_id=str,
            revision=int,
            prd_hash=str,
            digest=str,
            confirmed_by=str,
            confirmed_at=str,
            superseded=dict,
            validator=str,
        ),
        optional=_optional(schema=str, authorization=str),
    ),
    "drawing.validated": Shape(
        # ``drawing._validated_payload``；@6 起多三个可选键（REQ-35/38）。
        required=_requires(
            drawing_id=str,
            revision=int,
            drawing_hash=str,
            json_hash=str,
            prd=dict,
            task_ids=list,
        ),
        optional=_optional(reason=str, scope_change=dict, milestone=str),
    ),
    "drawing.activated": Shape(required=_requires(drawing=dict)),
    "drawing.rejected": Shape(
        # 校验器拒绝一份图纸时写：身份 + 理由 + 命中项；drawing_hash 可能还没算出来。
        required=_requires(drawing_id=str, revision=int, reason=str),
        optional=_optional(drawing_hash=str, findings=list),
    ),
    "drawing.closed": Shape(
        # ``drawing.close_drawing``：写权去向 ``handover`` 是收口快照（REQ-74）。
        required=_requires(
            drawing_id=str,
            revision=int,
            drawing_hash=str,
            reason=str,
            capability_ref=str,
            scope=list,
            handover=list,
        ),
    ),
    "drawing.reopened": Shape(
        # ``drawing.reopen_drawing``：四段授权缺一不可（REQ-39）。
        required=_requires(
            drawing_id=str,
            revision=int,
            reason=str,
            approved_by=str,
            capability_ref=str,
            scope=list,
        ),
    ),
    # ---------------------------------------------------------------- 任务
    "task.activated": Shape(
        # 消费者只要求 task_id / drawing_id（``plan_model`` / ``drawing_checks``）。
        required=_requires(task_id=str),
        optional=_optional(drawing_id=str, capability_ref=str, reason=str),
    ),
    "task.completed": Shape(
        required=_requires(task_id=str),
        optional=_optional(drawing_id=str, commit=str, capability_ref=str, reason=str),
    ),
    "task.accepted": Shape(
        required=_requires(task_id=str),
        optional=_optional(drawing_id=str, review_id=str, capability_ref=str, reason=str),
    ),
    "task.repairing": Shape(
        required=_requires(task_id=str),
        optional=_optional(drawing_id=str, findings=list, capability_ref=str, reason=str),
    ),
    "task.blocked": Shape(
        # FLOW §3.3：阻塞码 + 可执行建议 + 无人理会时的默认动作，三者必填。
        required=_requires(
            task_id=str,
            code=str,
            suggested_action=str,
            default_if_ignored=str,
        ),
        optional=_optional(drawing_id=str, reason=str),
    ),
    "task.unblocked": Shape(
        # FLOW §8：``task.unblocked{to:"pending"|"current"|...}``。
        required=_requires(task_id=str, to=str),
        optional=_optional(drawing_id=str, reason=str, capability_ref=str),
    ),
    "task.skipped": Shape(
        # 深校验在 ``ledger_core._validate_skip_payload``；这里只锁顶层形状。
        required=_requires(task_id=str, capability_ref=str, reason=str),
        optional=_optional(drawing_id=str, kind=str, superseded_by=str, resume_after=str),
    ),
    "task.resumed": Shape(
        required=_requires(task_id=str, capability_ref=str, reason=str),
        optional=_optional(drawing_id=str),
    ),
    # ---------------------------------------------------------------- 评审
    "review.requested": Shape(
        # ``reqdiscuss/codist/REVIEW.draft.md`` §7 的逐键契约。
        required=_requires(
            review_id=str, dispatch_id=str,
            package=dict, channels=list,
            rubric=str,
            checklist=dict,
        ),
        optional=_optional(task_id=str),
    ),
    "review.received": Shape(
        required=_requires(
            review_id=str,
            dispatch_id=str,
            verdict=str,
            counts=dict,
            findings=list,
            report=dict,
        ),
    ),
    "review.waived": Shape(
        # 占位放行（REQ-110 / A4）：五事实 = 对象（含版本）/ 理由 / 到期 / 授权来源。
        # 深校验在 ``ledger_core._validate_review_fact_payload``。
        required=_requires(object=dict, reason=str, expires_at=str, authorization=str),
    ),
    "finding.resolved": Shape(
        # 评审 finding 的稳定 id 是 ``fid``（REVIEW.draft.md §3）。
        required=_requires(fid=str, reason=str),
        optional=_optional(review_id=str, capability_ref=str),
    ),
    "finding.disputed": Shape(
        required=_requires(fid=str, reason=str),
        # ``evidence`` 是 T12 的 argue 合同：可核证据引用（可空，历史事件没有）。
        optional=_optional(review_id=str, capability_ref=str, evidence=list),
    ),
    "finding.adjudicated": Shape(
        required=_requires(fid=str, verdict=str, reason=str),
        optional=_optional(review_id=str, adjudicator=str, report_sha256=str),
    ),
    # ---------------------------------------------------------------- 派工
    "dispatch.requested": Shape(
        # ``dispatch.requested_payload``：runner / prompt / fingerprint 都是对象或串。
        required=_requires(
            dispatch_id=str, kind=str, target=str, runner=dict,
            timeout_s=int, prompt=dict, fingerprint=str,
        ),
        optional=_optional(
            worker_type=str, artifact_kind=str, stage=str, task_id=str,
            worker_md=(dict, _NONE), config_digest=str,
        ),
    ),
    "dispatch.started": Shape(
        required=_requires(dispatch_id=str, prompt_sha256=str),
        optional=_optional(group_id=str, config_digest=str, runner=dict),
    ),
    "dispatch.deferred": Shape(
        required=_requires(dispatch_id=str, worker_type=str, artifact_kind=str, stage=str,
                           tried_groups=list, reason=str),
    ),
    "dispatch.ended": Shape(
        # 超时/崩溃时这些键确实为 null（``dispatch.ended_payload``）。
        required=_requires(
            dispatch_id=str, outcome=str, exit_code=(int, _NONE), error_class=(str, _NONE),
            excerpt=dict, tier=(int, _NONE), blocked_code=(str, _NONE),
        ),
        optional=_optional(review=str, receipt=str, task_id=str),
    ),
    "dispatch.reconciled": Shape(
        # M9a（REQ-172）：无信封死进程冷启动对账结清在途，不写 dispatch.ended、不改 DISPATCH_OUTCOMES。
        required=_requires(dispatch_id=str, reason=str),
    ),
    # ---------------------------------------------------------------- 申请与报告
    "proposal.raised": Shape(
        # worker 的申请（repair / fix-only / continue）：编号 + 类型 + 理由。
        required=_requires(proposal_id=str, kind=str, reason=str),
        optional=_optional(
            drawing_id=str, task_id=str, findings=list, capability_ref=str
        ),
    ),
    "proposal.decided": Shape(
        required=_requires(proposal_id=str, decision=str, reason=str),
        optional=_optional(capability_ref=str),
    ),
    "note.recorded": Shape(
        # ``note@1`` 文件字段（``note_id`` / ``kind`` / ``affects_current`` / ``text``）；
        # 事件封套的 ``at`` 已在顶层，payload 不再带时间戳。
        required=_requires(note_id=str, kind=str, affects_current=bool, text=str),
    ),
    "note.closed": Shape(
        # REQUIREMENTS §4：``note.closed{note_seq, disposition, reason}``。
        required=_requires(note_seq=int, disposition=str, reason=str),
    ),
    # ---------------------------------------------------------------- 治理
    "grant.issued": Shape(
        # 授权记录（``arch_impact.GRANT_KEYS``）：有效期在这里，签发时刻在封套 ``at``。
        required=_requires(
            grant_id=str,
            task=str,
            scope=dict,
            owner=str,
            capability_ref=str,
            expires_at=str,
            reason=str,
        ),
        optional=_optional(schema=str),
    ),
    "grant.revoked": Shape(
        required=_requires(grant_id=str, reason=str, capability_ref=str),
    ),
    "grant.recorded": Shape(
        # operator 授权的入账形态（REQ-110）：与 ``grant.issued``（能力签发）是两件事。
        # 五事实与 ``review.waived`` 同形，深校验同一份。
        required=_requires(object=dict, reason=str, expires_at=str, authorization=str),
    ),
    "operator.override": Shape(
        # 真实 26 条：``scope{drawing_id, revision}``；重开回收模块时写 ``scope.module``。
        required=_requires(capability_ref=str, reason=str, scope=dict),
    ),
    "system.recovered": Shape(
        # ``_ledger_recover._append_recovered``：修复前的 HEAD 证据 + 链长。
        required=_requires(head_seq=int, head_last_hash=str, chain_len=int),
    ),
    "loop.started": Shape(
        # REQUIREMENTS R1：``loop.started`` 带 ``degraded`` 标记（正常启动写 false）。
        required=_requires(degraded=bool),
    ),
    "loop.stopped": Shape(
        # FLOW §3.3：``LEDGER_UNRECOVERABLE`` 只属于 loop，记在 ``loop.stopped.reason``。
        required=_requires(reason=str),
    ),
    "escalation.raised": Shape(
        # FLOW §7 的形状；``due_by`` 是给人看的截止时间，不是事件时间。
        required=_requires(reason=str, object=dict, detail=str, suggested_action=str),
        optional=_optional(due_by=str),
    ),
    "polish.requested": Shape(
        # REVIEW.draft.md §7：``polish.requested{scope, findings[], by, capability_ref?}``。
        required=_requires(scope=str, findings=list, by=str),
        optional=_optional(capability_ref=str),
    ),
    # ---------------------------------------------------------------- 里程碑与架构
    "milestones.confirmed": Shape(
        # ``milestones`` 的确认事件；@2 起多两个可选键（ARCH 引用与规模提示）。
        # T12 追加可选 ``plan_digest``：计划正文摘要（加性、向后兼容；历史事件没有）。
        required=_requires(
            prd_id=str,
            prd_rev=int,
            milestone_count=int,
            requirement_count=int,
        ),
        optional=_optional(arch=dict, scale_hint=dict, plan_digest=str),
    ),
    "milestone.closed": Shape(
        required=_requires(milestone_id=str, evidence_digest=str),
    ),
    "arch.registered": Shape(
        # 必填子集 + @3 起的可选快照/签字/回滚（``ledger_core.ARCH_PAYLOAD_*``）。
        required=_requires(arch_id=str, revision=int, arch_hash=str),
        optional=_optional(
            schema=str,
            prd=dict,
            component_count=int,
            module_count=int,
            snapshot=dict,
            confirmation=dict,
            rollback_of=int,
        ),
    ),
    # ---------------------------------------------------------------- 能力拒绝
    "capability.denied": Shape(
        # ``ledger_store._record_denial``：被拒的尝试本身要留痕（AC-05）。
        required=_requires(attempted_type=str, actor_role=str, actor_id=str, reason=str),
    ),
    "supervisor.handover": Shape(
        # M9 督导会话交接（REQ-11 / REQ-180）：mode ∈ {"warm", "takeover"}。
        required=_requires(
            from_session=str, to_session=str, epoch=int, mode=str, reason=str,
        ),
        optional=_optional(snapshot=(dict, str), capability_ref=str),
    ),
}


def type_name(expected: FieldType) -> str:
    """把类型声明写成稳定的短名，供拒绝文案使用。"""
    if isinstance(expected, tuple):
        return "/".join(type_name(item) for item in expected)
    return "null" if expected is _NONE else expected.__name__


def _matches(value: Any, expected: FieldType) -> bool:
    """精确类型匹配：``True`` 不是 ``int``，``None`` 只匹配显式的 ``NoneType``。"""
    choices = expected if isinstance(expected, tuple) else (expected,)
    return any(type(value) is choice for choice in choices)


DISPATCH_OUTCOMES = frozenset({"returned", "timeout", "error"})
DISPATCH_RECONCILE_REASONS = frozenset({"supervisor_interrupted"})
HANDOVER_MODES = frozenset({"warm", "takeover"})


def violations(event_type: str, payload: Any) -> list[str]:
    """返回 payload 违反形状表的所有原因；空列表表示形状通过。

    纯函数：不读盘、不依赖 cwd、不改传入对象。未登记的事件类型一律报错——
    调用方（``ledger_core.validate_payload``）负责把原因转成带码的 ``LedgerError``。
    """
    shape = SHAPES.get(event_type)
    if shape is None:
        return [f"{event_type} 没有登记 payload 形状（E_PAYLOAD_SCHEMA）"]
    if not isinstance(payload, dict):
        return ["payload 必须是 JSON 对象"]
    problems: list[str] = []
    required, optional = shape.required, shape.optional
    missing = sorted(set(required) - set(payload))
    if missing:
        diagnostic = "E_FIELD_MISSING: " if event_type == "dispatch.ended" and "outcome" in missing else ""
        problems.append(f"{diagnostic}缺必填键 {missing}")
    unknown = sorted(set(payload) - set(required) - set(optional))
    if unknown:
        problems.append(f"出现未登记键 {unknown}")
    for key in sorted(set(payload) & (set(required) | set(optional))):
        expected = required.get(key, optional.get(key))
        if expected is not None and not _matches(payload[key], expected):
            problems.append(
                f"{key} 必须是 {type_name(expected)}，实际是 {type(payload[key]).__name__}"
            )
        elif (key == "task_id" and event_type in {"dispatch.requested", "dispatch.ended", "review.requested"}
              and not payload[key].strip()):
            problems.append("task_id 必须是非空字符串")
        elif event_type == "dispatch.requested" and key == "worker_md" and payload[key] is not None:
            worker_md = payload[key]
            if (set(worker_md) != {"sha256"} or type(worker_md["sha256"]) is not str
                    or re.fullmatch(r"[0-9a-fA-F]{64}", worker_md["sha256"]) is None):
                problems.append("worker_md 必须是 {sha256: 64 位十六进制字符串} 或 null")
        elif event_type == "dispatch.started" and key == "prompt_sha256":
            if re.fullmatch(r"[0-9a-f]{64}", payload[key]) is None:
                problems.append("prompt_sha256 必须是 64 位小写十六进制字符串")
        elif event_type == "dispatch.deferred" and key == "tried_groups":
            if any(type(group) is not str or not group.strip() for group in payload[key]):
                problems.append("tried_groups 必须是非空字符串组成的列表")
        elif event_type == "dispatch.ended" and key == "outcome" and payload[key] not in DISPATCH_OUTCOMES:
            problems.append("E_FIELD_OUT_OF_RANGE: outcome 必须是 returned、timeout 或 error")
        elif event_type == "dispatch.reconciled" and key == "dispatch_id" and not payload[key].strip():
            problems.append("dispatch_id 必须是非空字符串")
        elif event_type == "dispatch.reconciled" and key == "reason" and payload[key] not in DISPATCH_RECONCILE_REASONS:
            problems.append("E_FIELD_OUT_OF_RANGE: reason 必须是 supervisor_interrupted")
        elif event_type == "supervisor.handover" and key == "mode" and payload[key] not in HANDOVER_MODES:
            problems.append("E_FIELD_OUT_OF_RANGE: mode 必须是 warm 或 takeover")
    return problems


#: payload 形状拒绝的 CLI 文案前缀。账本码闭集（``ledger_codes``）里没有
#: ``E_PAYLOAD_SCHEMA``，新增未登记码会破坏闭集；所以拒绝继续用既有的链拒绝码
#: ``E_SEGMENT_TAMPERED``（``validate_payload`` 一路以来的口径），文案里点明
#: ``E_PAYLOAD_SCHEMA`` 便于定位，不静默放过。
SHAPE_ERROR_CODE = "E_SEGMENT_TAMPERED"


def shape_message(event_type: str, problems: list[str]) -> str:
    return f"{event_type} payload 形状不合（E_PAYLOAD_SCHEMA）：{'；'.join(problems)}"


#: 供测试/文档引用的规模断言：数量只从 ``SHAPES`` 取，不写字面量。
def shape_count() -> int:
    return len(SHAPES)


#: 事件类型形如 ``<域>.<动作>``；表里每一类都必须符合这个形状（防拼写漂移）。
_EVENT_TYPE = re.compile(r"[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\Z")


def invalid_names() -> list[str]:
    """返回不符合命名约定的类型名；空列表表示全部合法。"""
    return sorted(name for name in SHAPES if _EVENT_TYPE.fullmatch(name) is None)
