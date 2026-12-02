"""施工流程的领域模型：六态状态机、依赖门与失败四档（REQ-06 / REQ-07）。

纯判定层：不读文件、不碰账本、不取墙钟，所有表都可以由调用方注入。六个非终态
各至少一条通往**另一个**状态的出口；依赖门是 ``accepted``，未清账只等、不 block；
四档中只有档 4 停。8 个 blocked 码来自 ``FLOW.draft.md`` §3.3 的 7 个码加 REQ-39
的 ``BLOCK_AMEND_BUDGET``（``docs/TODO.md`` 的“7 → 8”）；REQ-190 的第九码只在 @2。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Collection, Iterable, Mapping, Sequence

#: 状态机表自身的契约版本；改表必须同时改测试。
SCHEMA = "codist/flow-model@1"

PENDING = "pending"
CURRENT = "current"
COMPLETED = "completed"
REVIEWING = "reviewing"
REPAIRING = "repairing"
BLOCKED = "blocked"
ACCEPTED = "accepted"
SKIPPED = "skipped"

#: 状态闭集：六个非终态 + 两个终态。顺序是稳定输出顺序。
STATES = (PENDING, CURRENT, COMPLETED, REVIEWING, REPAIRING, BLOCKED, ACCEPTED, SKIPPED)
NON_TERMINAL_STATES = (PENDING, CURRENT, COMPLETED, REVIEWING, REPAIRING, BLOCKED)
TERMINAL_STATES = frozenset({ACCEPTED, SKIPPED})

#: blocked 码闭集（8 个）。见模块 docstring 的来源说明。
BLOCKED_CODES = frozenset({
    "BLOCK_CONFIRM_REQUIRED", "BLOCK_AMEND_BUDGET",
    "BLOCK_SCOPE_CHANGE", "BLOCK_AUTH_REQUIRED",
    "BLOCK_REVIEW_WAIVER", "BLOCK_REQUIREMENT_CONFLICT",
    "BLOCK_VERDICT_CONFLICT", "BLOCK_LEDGER_UNRECOVERABLE",
})
BLOCK_CODE_TABLE_V1 = "BLOCK_CODE_TABLE@1"
BLOCK_CODE_TABLE_V2 = "BLOCK_CODE_TABLE@2"
BLOCK_NO_ROUTE = "BLOCK_NO_ROUTE"
_BLOCK_CODE_TABLES = {BLOCK_CODE_TABLE_V1: BLOCKED_CODES,
                      BLOCK_CODE_TABLE_V2: BLOCKED_CODES | {BLOCK_NO_ROUTE}}

#: 每个码允许挂在哪些对象上（FLOW §3.3：task / loop）。task.blocked 不接受
#: ``BLOCK_LEDGER_UNRECOVERABLE``，后者只属于 loop。
_TASK = frozenset({"task"})
BLOCK_CODE_SCOPE: dict[str, frozenset[str]] = {
    "BLOCK_CONFIRM_REQUIRED": frozenset({"task", "loop"}),
    "BLOCK_AMEND_BUDGET": _TASK, "BLOCK_SCOPE_CHANGE": _TASK,
    "BLOCK_AUTH_REQUIRED": _TASK, "BLOCK_REVIEW_WAIVER": _TASK,
    "BLOCK_REQUIREMENT_CONFLICT": frozenset({"task", "loop"}),
    "BLOCK_VERDICT_CONFLICT": _TASK,
    "BLOCK_LEDGER_UNRECOVERABLE": frozenset({"loop"}),
}
TASK_BLOCKED_CODES = frozenset(
    code for code, scopes in BLOCK_CODE_SCOPE.items() if "task" in scopes
)
LOOP_BLOCKED_CODES = frozenset(
    code for code, scopes in BLOCK_CODE_SCOPE.items() if "loop" in scopes
)


def _block_scope(code: str | None, version: str) -> frozenset[str]:
    if code == BLOCK_NO_ROUTE and version == BLOCK_CODE_TABLE_V2:
        return _TASK
    return BLOCK_CODE_SCOPE.get(code, frozenset())

#: 检查器的错误码。两者都来自 FLOW.draft：死路是流程设计缺陷；码外/档位错配是
#: ``E_BLOCK_CODE_INVALID``（该文件 §3.3 已点名）。
DEAD_END = "E_FLOW_DEAD_END"
BLOCK_CODE_INVALID = "E_BLOCK_CODE_INVALID"
FLOW_CODES = frozenset({DEAD_END, BLOCK_CODE_INVALID})
RESUME_AFTER = "resume_after"
FIELD_OUT_OF_RANGE = "E_FIELD_OUT_OF_RANGE"


@dataclass(frozen=True, slots=True)
class Issue:
    """一条检查问题；CLI 原样输出 code + detail。"""

    code: str
    detail: str


def validate_skip_payload(
    payload: Mapping[str, Any], task_ids: Collection[str] | None = None,
) -> Issue | None:
    """Check the optional deferred dependency; None means shape-only historical read."""
    if RESUME_AFTER not in payload:
        return None
    dependency, original = payload[RESUME_AFTER], payload.get("task_id")
    if (payload.get("kind") != "deferred" or not isinstance(dependency, str)
            or not dependency.strip()
            or (task_ids is not None and (not isinstance(original, str)
                                          or original not in task_ids or dependency not in task_ids))):
        return Issue(FIELD_OUT_OF_RANGE, "task.skipped.resume_after 仅用于 deferred，task_id 和依赖都必须是本图已存在的任务 id")
    return None


@dataclass(frozen=True, slots=True)
class Transition:
    """状态转移：``authority`` 是事件名/权限名，不是一条可写字段。"""

    source: str
    target: str
    authority: str


#: 完整转移表；``blocked`` 的解除由 ``task.unblocked`` 回到原状态，因此同一
#: authority 对应多个 target。``next_states`` 如实返回全部候选，不猜“原状态”。
TRANSITIONS: tuple[Transition, ...] = (
    Transition(PENDING, CURRENT, "task.activated"),
    Transition(PENDING, BLOCKED, "task.blocked"),
    Transition(PENDING, SKIPPED, "task.skipped"),
    Transition(CURRENT, COMPLETED, "task.completed"),
    Transition(CURRENT, BLOCKED, "task.blocked"),
    Transition(CURRENT, SKIPPED, "task.skipped"),
    Transition(COMPLETED, REVIEWING, "review.requested"),
    Transition(REVIEWING, REVIEWING, "review.received"),
    Transition(REVIEWING, ACCEPTED, "task.accepted"),
    Transition(REVIEWING, REPAIRING, "task.repairing"),
    Transition(REVIEWING, BLOCKED, "task.blocked"),
    Transition(REPAIRING, COMPLETED, "task.completed"),
    Transition(REPAIRING, BLOCKED, "task.blocked"),
    Transition(BLOCKED, PENDING, "task.unblocked"),
    Transition(BLOCKED, CURRENT, "task.unblocked"),
    Transition(BLOCKED, COMPLETED, "task.unblocked"),
    Transition(BLOCKED, REVIEWING, "task.unblocked"),
    Transition(BLOCKED, REPAIRING, "task.unblocked"),
)


@dataclass(frozen=True, slots=True)
class Tier:
    """失败四档中的一档。"""

    level: int
    name: str
    action: str
    changes_state: bool
    waits_for_human: bool
    produces_blocked: bool


#: 四档闭集；档 1–3 不产生 blocked，只有档 4 停。
TIERS: tuple[Tier, ...] = (
    Tier(1, "retry", "换组合、续跑、退避", False, False, False),
    Tier(2, "default", "用声明的默认值继续", True, False, False),
    Tier(3, "degrade", "escalation.raised 后按退避重试", False, False, False),
    Tier(4, "block", "task.blocked，提一个必须人答的问题", True, True, True),
)


@dataclass(frozen=True, slots=True)
class LadderCase:
    """一个“环节 × 失败 → 档位”的样本；档 4 必须给出闭集内的码。"""

    stage: str
    problem: str
    tier: int
    code: str | None = None
    object_kind: str = "task"


#: 四档判定表的可执行样本。覆盖 8 个 blocked 码，并保留档 1–3 的典型路径。
LADDER: tuple[LadderCase, ...] = (
    LadderCase("循环启动", "通道全挂", 1), LadderCase("循环启动", "通道全挂", 3),
    LadderCase("派工", "超时 / 崩溃 / 过载", 1), LadderCase("派工", "超时 / 崩溃 / 过载", 2),
    LadderCase("派工", "超时 / 崩溃 / 过载", 3), LadderCase("施工", "越界 / 缺能力", 1),
    LadderCase("施工", "越界 / 缺能力", 4, "BLOCK_AUTH_REQUIRED"),
    LadderCase("收口", "证据不足", 1), LadderCase("收口", "证据不足", 2),
    LadderCase("收口", "证据不足", 3), LadderCase("评审", "通道全挂", 1),
    LadderCase("评审", "通道全挂", 2), LadderCase("评审", "通道全挂", 3),
    LadderCase("评审", "预算耗尽", 4, "BLOCK_REVIEW_WAIVER"),
    LadderCase("裁决", "裁判不可用", 1), LadderCase("裁决", "裁判不可用", 2),
    LadderCase("裁决", "裁判不可用", 3), LadderCase("裁决", "证据对等", 4, "BLOCK_VERDICT_CONFLICT"),
    LadderCase("修复", "图纸校验失败", 1), LadderCase("修复", "图纸校验失败", 3),
    LadderCase("修复", "变更预算到顶", 4, "BLOCK_AMEND_BUDGET"),
    LadderCase("修复", "扩大范围 / 改需求", 4, "BLOCK_SCOPE_CHANGE"),
    LadderCase("集成", "e2e 失败", 1), LadderCase("集成", "e2e 失败", 3),
    LadderCase("崩溃", "账本 / 快照不一致", 1), LadderCase("崩溃", "账本 / 快照不一致", 2),
    LadderCase("崩溃", "重建失败", 4, "BLOCK_LEDGER_UNRECOVERABLE", "loop"),
    LadderCase("冷启动", "HEAD / snapshot 缺失", 1),
    LadderCase("需求", "未确认", 4, "BLOCK_CONFIRM_REQUIRED"),
    LadderCase("需求", "两条需求互斥", 4, "BLOCK_REQUIREMENT_CONFLICT"),
)


#: loop 的档 4 不写 ``task.blocked``：它停在 loop 层，码记在 ``loop.stopped.reason``。
LOOP_STOPPED = "stopped"


@dataclass(frozen=True, slots=True)
class Outcome:
    """一次失败处置的结果；只有 ``blocked`` 为真时才写 ``task.blocked``。"""

    tier: int
    blocked: bool
    code: str | None
    next_state: str | None
    human_required: bool


def states() -> tuple[str, ...]:
    """状态闭集（稳定顺序）。"""
    return STATES


def transitions() -> tuple[Transition, ...]:
    """完整转移表。"""
    return TRANSITIONS


def exits(state: str, transitions_table: Sequence[Transition] = TRANSITIONS) -> tuple[Transition, ...]:
    """某状态的全部转移（含自环）；未知状态返回空元组。"""
    return tuple(item for item in transitions_table if item.source == state)


def next_states(
    state: str,
    authority: str,
    transitions_table: Sequence[Transition] = TRANSITIONS,
) -> tuple[str, ...]:
    """给定状态与事件名，返回全部候选目标（去重保序）；``blocked`` 的解除不猜原状态。"""
    seen: set[str] = set()
    result: list[str] = []
    for item in transitions_table:
        if item.source == state and item.authority == authority and item.target not in seen:
            seen.add(item.target)
            result.append(item.target)
    return tuple(result)


def dead_ends(
    transitions_table: Sequence[Transition] = TRANSITIONS,
    state_table: Sequence[str] = STATES,
    terminal: Iterable[str] = TERMINAL_STATES,
) -> tuple[Issue, ...]:
    """非终态必须有通往**另一个**已知状态的出口；自环、终态出边、未知端点都报错。"""
    known = set(state_table)
    terminal_set = set(terminal)
    issues: list[Issue] = []
    seen: set[str] = set()
    for state in state_table:
        if state in seen:
            issues.append(Issue(DEAD_END, f"状态 {state!r} 在闭集里重复出现"))
        seen.add(state)
    for item in transitions_table:
        if item.source in terminal_set:
            issues.append(Issue(DEAD_END, f"终态 {item.source!r} 不允许有出口"))
        if item.source not in known:
            issues.append(Issue(DEAD_END, f"转移 {item.source}->{item.target} 的起点不在状态闭集里"))
        if item.target not in known:
            issues.append(Issue(DEAD_END, f"转移 {item.source}->{item.target} 的终点不在状态闭集里"))
    for state in state_table:
        if state in terminal_set:
            continue
        if not any(
            item.source == state and item.target != state and item.target in known
            for item in transitions_table
        ):
            issues.append(Issue(DEAD_END, f"非终态 {state!r} 没有通往另一个状态的合法出口"))
    return tuple(issues)


GATE_READY = "ready"
GATE_PENDING = "pending"


def dependency_gate(upstream: Iterable[str]) -> str:
    """上游**全部** ``accepted`` 才 ``ready``；``skipped`` 不算清账，依赖等待永不 blocked。"""
    statuses = tuple(upstream)
    known = set(STATES)
    for status in statuses:
        if status not in known:
            raise ValueError(f"依赖门收到闭集外的状态：{status!r}")
    if all(status == ACCEPTED for status in statuses):
        return GATE_READY
    return GATE_PENDING


def tiers() -> tuple[Tier, ...]:
    """失败四档闭集。"""
    return TIERS


def blocked_codes(version: str = BLOCK_CODE_TABLE_V1) -> frozenset[str]:
    """保留 @1 默认口径；@2 必须显式选择。"""
    if type(version) is not str or version not in _BLOCK_CODE_TABLES:
        raise ValueError(f"unknown block_code_table {version!r}")
    return _BLOCK_CODE_TABLES[version]


def task_blocked_codes(version: str = BLOCK_CODE_TABLE_V1) -> frozenset[str]:
    return frozenset(code for code in blocked_codes(version) if "task" in _block_scope(code, version))


def ladder(version: str = BLOCK_CODE_TABLE_V1) -> tuple[LadderCase, ...]:
    """四档判定表的样本集。"""
    if BLOCK_NO_ROUTE in blocked_codes(version):
        return LADDER + (LadderCase("重派", "无可派路线", 4, BLOCK_NO_ROUTE),)
    return LADDER


def handle_failure(
    case: LadderCase,
    *,
    state: str = CURRENT,
    tier_table: Sequence[Tier] = TIERS,
    version: str = BLOCK_CODE_TABLE_V1,
) -> Outcome:
    """按档位处置一次失败：档 1–3 保持原状态，档 4 进入 ``blocked``。"""
    tier = next((item for item in tier_table if item.level == case.tier), None)
    if tier is None:
        raise ValueError(f"失败档位不在闭集里：{case.tier!r}")
    if tier.produces_blocked:
        code = case.code
        if code not in blocked_codes(version):
            raise ValueError(f"blocked 码不在闭集里：{code!r}")
        allowed = _block_scope(code, version)
        if case.object_kind not in allowed:
            raise ValueError(f"{code} 不能挂在 {case.object_kind!r} 上")
        target = BLOCKED if case.object_kind == "task" else LOOP_STOPPED
        return Outcome(case.tier, True, code, target, True)
    return Outcome(case.tier, False, None, state, tier.waits_for_human)


def ladder_issues(
    cases: Sequence[LadderCase] | None = None,
    tier_table: Sequence[Tier] = TIERS,
    codes: Iterable[str] | None = None,
    gate: Callable[[Iterable[str]], str] = dependency_gate,
    *, version: str = BLOCK_CODE_TABLE_V1,
) -> tuple[Issue, ...]:
    """四档自检：档位闭集、8 码闭集、码/档位一致、依赖门不产生 blocked。

    参数可注入，测试用坏表证明检查器真的在看表，而不是只在看常量。
    """
    expected_codes = blocked_codes(version)
    code_set = expected_codes if codes is None else frozenset(codes)
    cases = ladder(version) if cases is None else cases
    issues: list[Issue] = []
    levels = [tier.level for tier in tier_table]
    if len(levels) != 4 or sorted(levels) != [1, 2, 3, 4]:
        issues.append(Issue(DEAD_END, f"失败档位必须唯一且恰为 1..4，实际为 {levels}"))
    by_level = {tier.level: tier for tier in tier_table}
    for tier in tier_table:
        if tier.level in (1, 2, 3) and (tier.produces_blocked or tier.waits_for_human):
            issues.append(Issue(BLOCK_CODE_INVALID, f"档 {tier.level} 不得阻塞或等人（档 1–3 永不停）"))
        if tier.level == 4 and not (
            tier.produces_blocked and tier.waits_for_human and tier.changes_state
        ):
            issues.append(Issue(DEAD_END, "档 4 必须改状态、产生 blocked 并等人"))
    if len(code_set) != len(expected_codes):
        issues.append(Issue(BLOCK_CODE_INVALID, f"blocked 码必须恰好 {len(expected_codes)} 个，实际为 {len(code_set)}"))
    for code in sorted(code_set):
        if not code.startswith("BLOCK_") or not code.replace("_", "").isalnum():
            issues.append(Issue(BLOCK_CODE_INVALID, f"{code!r} 不是 BLOCK_ 形式的闭集码"))
        if not _block_scope(code, version):
            issues.append(Issue(BLOCK_CODE_INVALID, f"{code!r} 没有登记适用的对象（task/loop）"))

    covered: set[str] = set()
    for position, case in enumerate(cases):
        tier = by_level.get(case.tier)
        if tier is None:
            issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 的档位 {case.tier!r} 不在 1..4"))
            continue
        if case.object_kind not in {"task", "loop"}:
            issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 的对象必须是 task/loop"))
        if case.tier != 4:
            if case.code is not None:
                issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 在档 {case.tier} 写了 blocked 码 {case.code!r}（档 1–3 不得阻塞）"))
        else:
            code = case.code
            if code not in code_set:
                issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 的码 {code!r} 不在 {version} 闭集里"))
            else:
                covered.add(code)
                allowed = _block_scope(code, version)
                if case.object_kind not in allowed:
                    issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 把 {code} 挂在 {case.object_kind} 上，但该码只适用于 {'/'.join(sorted(allowed)) or '未登记对象'}"))
        try:
            outcome = handle_failure(case, tier_table=tier_table, version=version)
        except ValueError as exc:
            issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 无法处置：{exc}"))
            continue
        if case.tier in (1, 2, 3) and outcome.blocked:
            issues.append(Issue(BLOCK_CODE_INVALID, f"案例 #{position} 在档 {case.tier} 产生了 blocked"))
        if case.tier == 4 and not outcome.blocked:
            issues.append(Issue(DEAD_END, f"案例 #{position} 在档 4 没有产生 blocked"))
        if outcome.blocked:
            expected = BLOCKED if case.object_kind == "task" else LOOP_STOPPED
            if outcome.next_state != expected:
                issues.append(Issue(DEAD_END, f"案例 #{position} 阻塞后应进入 {expected}，实际为 {outcome.next_state!r}"))
        if outcome.blocked != outcome.human_required:
            issues.append(Issue(DEAD_END, f"案例 #{position} 的 blocked 与 human_required 不一致"))

    for code in sorted(code_set - covered):
        issues.append(Issue(BLOCK_CODE_INVALID, f"blocked 码 {code} 没有任何档 4 案例覆盖"))

    probes = ((), (ACCEPTED,), (ACCEPTED, ACCEPTED), (COMPLETED,), (SKIPPED,), (BLOCKED,), (ACCEPTED, COMPLETED))
    for upstream in probes:
        expected = GATE_READY if all(status == ACCEPTED for status in upstream) else GATE_PENDING
        try:
            actual = gate(upstream)
        except Exception as exc:  # 注入的坏门也要变成问题，而不是让检查崩掉
            issues.append(Issue(DEAD_END, f"依赖门在 {upstream!r} 上抛错：{exc}"))
            continue
        if actual != expected:
            issues.append(Issue(DEAD_END, f"依赖门 {upstream!r} 应为 {expected!r}，实际为 {actual!r}"))
        if actual == BLOCKED:
            issues.append(Issue(DEAD_END, f"依赖门 {upstream!r} 不得产生 blocked"))
    return tuple(issues)
