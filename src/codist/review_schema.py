"""``codist.review`` 的 type 闭集与子命令能力表（REQ-127 / AC-152，DRW-0016/T07）。

**唯一权威**（``review_schema#check_type`` / ``review_schema#check_capability``）：

- type 闭集是 :data:`TYPES`；``custom`` 只留字段位（``--type custom`` 能解析），
  运行时由 :func:`check_type` **明确拒绝**，不落到默认 type。
- 七个子命令 :data:`SUBCOMMANDS` 的允许角色、可写目标、落账事件只在
  :data:`CAPABILITIES` 判定一次。落账类子命令的角色**不在这里另写一份**：它们
  直接取 REQ-03 的账本能力表（``ledger_core.allowed_roles``），导入时校验非空。
- 评审者只读：任何能力都不许写制品（:func:`check_write_target` 对 ``artifact``
  一律拒）；``ledger`` / ``argue`` / ``waiver`` 也按能力表逐项判定。

本模块是纯判定：不读盘、不写盘、不看墙钟；拒绝码只用已登记的
``E_FIELD_OUT_OF_RANGE`` / ``E_FIELD_MISSING`` / ``E_CAPABILITY``。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .drawing_codes import DRAWING_CODES
from .ledger_codes import LEDGER_CODES
from .ledger_core import allowed_roles

#: REQ-127 的 type 闭集（顺序即帮助文本顺序）。
TYPES = ("prd", "arch", "milestones", "drawing")
#: 只留字段位、运行时明确不支持的 type（REQ-127 / M6-REVIEW §13.3 R3）。
UNSUPPORTED_TYPE = "custom"
#: argparse 的 ``choices``：包含 ``custom``，让“不支持”由 :func:`check_type` 给出明确文案，
#: 而不是退化成 argparse 的 ``invalid choice``（那样看不出“字段位还在”）。
TYPE_CHOICES = TYPES + (UNSUPPORTED_TYPE,)
#: 七个子命令（顺序与 REQ-127 原文一致）。
SUBCOMMANDS = ("run", "check", "status", "request", "tick", "argue", "waive")
#: 可声明的执行者角色；与账本 ``ROLES`` 的流程角色一致。
ROLE_NAMES = ("operator", "reviewer", "supervisor", "worker")
#: 子命令可写的目标种类；``artifact`` 不在其中，且永远被拒。
WRITE_KINDS = ("argue", "ledger", "report", "waiver")
WRITE_LABELS = {
    "argue": "argue 反证文件",
    "artifact": "被评制品",
    "ledger": "账本",
    "report": "报告文件",
    "waiver": "豁免记录",
}
#: 本模块会返回的拒绝码（都已在既有的图纸/账本码表里登记）。
CODES = frozenset({
    "E_CAPABILITY",
    "E_CMD_NOT_PORTABLE",
    "E_FIELD_MISSING",
    "E_FIELD_OUT_OF_RANGE",
    "E_LEDGER_MISSING",
    "E_PLACEHOLDER_SHAPE",
    "E_TYPE_MISMATCH",
})
#: 账本角色表之外的码表并集，只用于导入时自查，不复制码的定义。
_KNOWN = frozenset(DRAWING_CODES) | frozenset(LEDGER_CODES)
assert CODES <= _KNOWN, f"review_schema 用了未登记的码：{sorted(CODES - _KNOWN)}"


def finding(code: str, path: str, message: str) -> dict[str, str]:
    """构造一条拒绝；未知码在导入时就被上面的断言挡住。"""
    if code not in CODES:
        raise ValueError(f"review_schema 不许返回未登记的码：{code}")
    return {"code": code, "severity": "block", "path": path, "message": message}


@dataclass(frozen=True, slots=True)
class Capability:
    """一个子命令的能力事实；``event`` 非空即“经账本落账”。"""

    name: str
    roles: tuple[str, ...]
    writes: tuple[str, ...]
    event: str | None
    summary: str

    @property
    def writes_ledger(self) -> bool:
        return "ledger" in self.writes

    @property
    def writes_report(self) -> bool:
        return "report" in self.writes

    @property
    def writes_artifact(self) -> bool:
        """评审者只读：任何子命令都不许写制品。"""
        return False


#: 只读观察角色：能看，但不落账、不写报告。
READ_ROLES = ("operator", "reviewer", "supervisor", "worker")


def _ledger_roles(event: str) -> tuple[str, ...]:
    """取 REQ-03 账本能力表里的角色；空集意味着“没人能写”，导入即失败。"""
    roles = tuple(sorted(allowed_roles(event)))
    if not roles:
        raise RuntimeError(f"{event} 在账本能力表里没有允许角色；review 不得放行")
    return roles


#: 子命令 → 能力（一处判定）。
CAPABILITIES: dict[str, Capability] = {
    "run": Capability(
        "run", ("reviewer", "supervisor"), ("report",), None,
        "跑一轮评审：只写 <root>/reviews/ 下的报告文件，不写制品/账本",
    ),
    "check": Capability(
        "check", READ_ROLES, (), None,
        "只读校验指定 type 的评审记录/占位",
    ),
    "status": Capability(
        "status", READ_ROLES, (), None,
        "只读状态汇总：占位、评审记录、报告",
    ),
    "request": Capability(
        "request", _ledger_roles("review.requested"), ("ledger",),
        "review.requested", "督导申请一轮评审（落 review.requested）",
    ),
    "tick": Capability(
        "tick", _ledger_roles("review.requested"), ("ledger",),
        "review.requested", "督导按退避到期重试（落 review.requested）",
    ),
    "argue": Capability(
        "argue", _ledger_roles("finding.disputed"), ("ledger", "argue"),
        "finding.disputed", "worker 经 argue 入口申请（落 finding.disputed + 反证文件）",
    ),
    "waive": Capability(
        "waive", _ledger_roles("review.waived"), ("ledger", "waiver"),
        "review.waived", "督导按 operator 授权落豁免（落 review.waived）",
    ),
}

#: 每条子命令的默认执行者；显式 ``--actor`` 可覆盖，但仍过同一张表。
DEFAULT_ACTOR = {
    "run": "reviewer",
    "check": "reviewer",
    "status": "reviewer",
    "request": "supervisor",
    "tick": "supervisor",
    "argue": "worker",
    "waive": "supervisor",
}

assert tuple(CAPABILITIES) == SUBCOMMANDS, "能力表必须恰好覆盖七个子命令"
assert all(actor in CAPABILITIES[name].roles for name, actor in DEFAULT_ACTOR.items())


def is_supported_type(value: Any) -> bool:
    """闭集判定；``custom`` 与未知值都不是受支持的 type。"""
    return isinstance(value, str) and value in TYPES


def check_type(value: Any, *, path: str = "/type") -> list[dict[str, str]]:
    """type 的唯一判据：闭集之外直接拒，``custom`` 给“不支持”而不是默认值。"""
    if not isinstance(value, str) or not value.strip():
        return [finding(
            "E_FIELD_OUT_OF_RANGE", path,
            f"type 必填，闭集是 {'|'.join(TYPES)}；custom 只留字段位、运行时明确不支持",
        )]
    if value == UNSUPPORTED_TYPE:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", path,
            "type=custom 只留字段位，运行时明确不支持：REQ-127 的闭集是 "
            f"{'|'.join(TYPES)}；不会落到默认 type，也不会静默通过",
        )]
    if value not in TYPES:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", path,
            f"未知 type {value!r}：闭集是 {'|'.join(TYPES)}；custom 只留字段位、不支持",
        )]
    return []


def capability(name: str) -> Capability | None:
    """按子命令取能力；未登记返回 ``None``（调用方必须拒，不许默认放行）。"""
    return CAPABILITIES.get(name) if isinstance(name, str) else None


def check_actor(actor: Any, *, path: str = "/actor") -> list[dict[str, str]]:
    """执行者角色必须是流程角色闭集之一。"""
    if not isinstance(actor, str) or actor not in ROLE_NAMES:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", path,
            f"actor 必须是 {'|'.join(ROLE_NAMES)} 之一，实际 {actor!r}",
        )]
    return []


def check_capability(
    name: str, actor: str, *, path: str = "/"
) -> list[dict[str, str]]:
    """子命令 + 角色是否被同一张能力表允许；越权/未知子命令都拒。"""
    entry = capability(name)
    if entry is None:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", f"{path}command",
            f"未登记的子命令 {name!r}；闭集是 {'|'.join(SUBCOMMANDS)}",
        )]
    problems = check_actor(actor, path=f"{path}actor")
    if problems:
        return problems
    if actor not in entry.roles:
        event = entry.event or "不落账"
        return [finding(
            "E_CAPABILITY", f"{path}actor",
            f"{actor} 无权执行 review {name}（{event}）：能力表只允许 "
            f"{'|'.join(entry.roles)}；写入目标 {list(entry.writes)} 只对这些人开放",
        )]
    return []


def check_write_target(
    name: str, target: str, *, path: str = "/write"
) -> list[dict[str, str]]:
    """写入目标必须在能力表里；``artifact`` 一律拒（评审只读）。"""
    entry = capability(name)
    if entry is None:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", f"{path}/command",
            f"未登记的子命令 {name!r}",
        )]
    if target == "artifact":
        return [finding(
            "E_CAPABILITY", path,
            f"review {name} 不得写{WRITE_LABELS['artifact']}：评审者只读，"
            f"只允许写 {list(entry.writes)}；报告只能是 <root>/reviews/ 下的文件",
        )]
    if target not in WRITE_KINDS:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", path,
            f"未知写入目标 {target!r}；闭集是 {list(WRITE_KINDS)} + artifact(永远拒)",
        )]
    if target not in entry.writes:
        return [finding(
            "E_CAPABILITY", path,
            f"review {name} 不能写{WRITE_LABELS[target]}（{target}）："
            f"只允许 {list(entry.writes)}",
        )]
    return []


def ledger_event(name: str) -> str | None:
    """子命令要落的事件类型；``None`` 表示不落账。"""
    entry = capability(name)
    return entry.event if entry is not None else None


def actor_for(name: str, override: str = "") -> str:
    """显式 ``--actor`` 优先，否则用每条子命令的默认执行者。"""
    return override or DEFAULT_ACTOR.get(name, "")
