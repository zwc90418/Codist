"""``codist.review`` 的 type 闭集、子命令能力表与报告契约（REQ-127/128/130）。

**唯一权威**（``review_schema#check_type`` / ``review_schema#check_capability``）：

- type 闭集是 :data:`TYPES`（``prd`` / ``arch`` / ``milestones`` / ``drawing`` /
  ``code``）；``custom`` 只留字段位（``--type custom`` 能解析），运行时由
  :func:`check_type` **明确拒绝**，不落到默认 type。
- ``code`` 与四类制品走**同一份** ``codist/review@2`` 报告契约与同一张能力表：
  :func:`check_type` 放行、:func:`validate_report` 逐字段判。它的 artifact 是
  **代码评审对象**（仓库相对路径 + 字节哈希），不引入新的注册表，也没有
  ``.rev<n>`` 版本轴（语义见 :data:`CODE_ARTIFACT_NOTE`）。
- 七个子命令 :data:`SUBCOMMANDS` 的允许角色、可写目标、落账事件只在
  :data:`CAPABILITIES` 判定一次。落账类子命令的角色**不在这里另写一份**：它们
  直接取 REQ-03 的账本能力表（``ledger_core.allowed_roles``），导入时校验非空。
- 评审者只读：任何能力都不许写制品（:func:`check_write_target` 对 ``artifact``
  一律拒）；``ledger`` / ``argue`` / ``waiver`` 也按能力表逐项判定。

报告契约 ``codist/review@2``（REQ-130 / T08）也在这里判定一次：

- 形状由 :data:`REPORT_FIELDS` 等闭集定义，上限是 :data:`MAX_REPORT_BYTES`
  （64 KB）/ :data:`MAX_FINDINGS`（40 条）/ :data:`MAX_BRIEF_CHARS`（600 字）；
  **超限即拒，不删 findings、不截断 brief**。
- :func:`validate_report` 返回 ``(findings, canonical_bytes)``：同一份报告内容
  （含同一输入快照）反复校验与序列化，字节完全相同（列表先排序，键序固定）。
- ``@1`` 只读兼容：:func:`parse_report` 能读、能查，:func:`validate_report` 与
  :func:`check_release_basis` 都**拒绝**把 ``@1`` 当放行依据。

本模块是纯判定：不读盘、不写盘、不看墙钟；拒绝码只用已登记的码
（``E_FIELD_OUT_OF_RANGE`` / ``E_FIELD_MISSING`` / ``E_CAPABILITY`` /
``E_TYPE_MISMATCH`` / ``E_REVIEW_RECORD_STALE`` / ``E_SEGMENT_TAMPERED``）。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Mapping

from .canonical import canonical_bytes

from .drawing_codes import DRAWING_CODES
from .ledger_codes import LEDGER_CODES
from .ledger_core import allowed_roles

#: REQ-127 的 type 闭集（顺序即帮助文本顺序；``code`` 是 AC-152/c2 的第五类）。
TYPES = ("prd", "arch", "milestones", "drawing", "code")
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
    "E_REVIEW_RECORD_STALE",
    "E_SEGMENT_TAMPERED",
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


# --------------------------------------------------------------------------- #
# codist/review@2 报告契约（REQ-130 / AC-155，DRW-0016/T08）
# --------------------------------------------------------------------------- #

#: 当前报告契约；``@1`` 只读兼容，不得作为放行依据。
SCHEMA = "codist/review@2"
#: 报告里记的 rubric 版本（唯一常量；``review.py`` 从这里取，不另写一份）。
RUBRIC = "codist/review-rubric@1"
#: 只读兼容的历史 schema：能读、能查，但不参与注册/派工/放行判定。
LEGACY_SCHEMAS = frozenset({"codist/review@1", "codist/prd-review@1"})
#: mode 闭集（REQ-128）：首版 baseline，有已注册上一版才允许 delta。
MODES = ("baseline", "delta")
#: stage 闭集（REQ-128）：无架构 / 架构完成 / 里程碑已确认 / 已出图未开工 / 已开工 / 已完工。
STAGES = ("无架构", "架构完成", "里程碑已确认", "已出图未开工", "已开工", "已完工")
#: 结论闭集。
CONCLUSIONS = ("pass", "pass-with-notes", "fail")
#: 可放行的结论（``fail`` 只能登记成债）。
PASSING_CONCLUSIONS = frozenset({"pass", "pass-with-notes"})
#: findings 分级闭集（REQ-131）。
SEVERITIES = ("P0", "P1", "P2", "P3")
#: 单份报告的上限（最终写盘字节：canonical JSON + 行尾换行）。
MAX_REPORT_BYTES = 64 * 1024
#: findings 条数上限；超限即拒，不许删条目。
MAX_FINDINGS = 40
#: brief 字数上限（Unicode 码点）；超限即拒，不许截断。
MAX_BRIEF_CHARS = 600
#: 未注入时钟时的显式标记。它**不是**放行依据（见 :func:`is_release_bearing`）。
AT_UNSPECIFIED = "unspecified"
#: 报告的顶层字段闭集（缺一即拒；未登记键也拒）。
REPORT_FIELDS = (
    "schema", "type", "mode", "stage", "input", "coverage", "findings",
    "exits", "conclusion", "reviewer", "at", "brief",
)
#: 可选的题面段（T10/T11）：缺省不出现；出现时形状由本模块只做**容器级**校验，
#: 逐题判定归 ``review_rubric``（码表也只有那一处）。加字段不破坏 ``@2`` 既有报告。
OPTIONAL_REPORT_FIELDS = ("rubric",)
#: ``coverage.lines`` 的闭集（ARCH 双线，REQ-134）：出现时必须两条都有。
COVERAGE_LINES = ("macro", "micro")
#: ``input`` 的字段闭集（REQ-129）：制品字节、上游 pin、rubric 版本、材料清单哈希。
INPUT_FIELDS = ("artifact", "pins", "rubric", "materials")
#: ``input.artifact`` 的字段闭集。
ARTIFACT_FIELDS = ("kind", "id", "rev", "label", "sha256", "bytes_len", "path")
#: 上游 pin 的字段闭集。
PIN_FIELDS = ("kind", "id", "rev", "hash")
#: ``coverage`` 的四个面（REQ-129）：锚点 / REQ / AC / task。
COVERAGE_FIELDS = ("anchors", "req_refs", "ac_refs", "tasks")
#: ``reviewer`` 的必填面：身份 + 独立性声明。
REVIEWER_FIELDS = ("by", "role", "independence_declared")
#: ``review.input.artifact.kind`` 闭集；与 :data:`TYPES` 同名（里程碑计划是单文件）。
#: ``code`` 是第五类：被评对象是代码评审对象，不引入注册表。
ARTIFACT_KINDS = ("prd", "arch", "drawing", "milestones", "code")
#: ``code`` 的 artifact 语义（最小实现，写清取舍）：
#:
#: - ``kind=code`` 的 ``id`` 是代码评审对象的稳定标签（通常取文件 stem），
#:   ``rev`` 固定为 ``1``：代码没有注册版本轴，``mode`` 因此恒为 ``baseline``；
#: - 绑定凭据是 ``label`` / ``path``（仓库相对 POSIX 路径）与 ``sha256``（被评字节），
#:   **不**进 ``prd/`` / ``arch/`` / ``drawings/`` 任一注册表，也不参与注册门；
#: - 上游 ``pins`` 仍只指向已注册制品（``prd`` / ``arch`` / ``milestones`` /
#:   ``drawing``）；代码评审对象之间不建立 pin 关系。
CODE_ARTIFACT_NOTE = (
    "code 的 artifact 是代码评审对象（仓库相对路径 + 字节哈希）；"
    "id 取文件 stem、rev 固定 1，不引入注册表，mode 恒为 baseline"
)

_HEX64 = re.compile(r"[0-9a-f]{64}\Z")


def _is_hex64(value: Any) -> bool:
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None


def is_offset_time(value: Any) -> bool:
    """带时区的 ISO-8601；没有时区就判不了时点，按不可核处理（fail-closed）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def parse_report(value: Any) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """只做“能不能读”的解析：``@1`` 与 ``@2`` 都读得出来，不判放行。

    ``@1`` 是只读兼容面：读出来只用于展示/查询；是否可作为注册或派工依据由
    :func:`validate_report` / :func:`check_release_basis` 判。
    """
    if isinstance(value, (bytes, bytearray)):
        try:
            value = json.loads(bytes(value).decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            return None, [finding("E_TYPE_MISMATCH", "/", f"报告不是合法 UTF-8 JSON：{exc}")]
    elif isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError as exc:
            return None, [finding("E_TYPE_MISMATCH", "/", f"报告不是合法 JSON：{exc}")]
    if not isinstance(value, dict):
        return None, [finding("E_TYPE_MISMATCH", "/", "报告必须是 JSON 对象")]
    schema = value.get("schema")
    if schema not in (SCHEMA, *LEGACY_SCHEMAS):
        return None, [finding(
            "E_FIELD_OUT_OF_RANGE", "/schema",
            f"报告的 schema 必须是 {SCHEMA}（只读兼容 "
            f"{'|'.join(sorted(LEGACY_SCHEMAS))}），实际 {schema!r}",
        )]
    return dict(value), []


def _canonical_text(value: Any) -> str:
    """任意 JSON 值的稳定文本；只用于排序键，失败时退回 ``str``。"""
    try:
        return canonical_bytes(value).decode("utf-8")
    except (TypeError, ValueError):
        return str(value)


def _finding_key(item: Any) -> tuple[str, str, str, str, str, str]:
    """findings 的稳定排序键：先分级（P0 在前），再按路径/码/文案，最后比整条内容。

    最后的 canonical 文本是必要的：两条 finding 的核心字段可以完全相同而 extra
    字段不同；只比核心字段会保留输入顺序，反序输入就得到不同字节。
    """
    if not isinstance(item, dict):
        return ("", "", "", "", "", str(item))
    severity = str(item.get("severity", ""))
    rank = SEVERITIES.index(severity) if severity in SEVERITIES else len(SEVERITIES)
    return (
        f"{rank:02d}", str(item.get("id", "")), str(item.get("path", "")),
        str(item.get("code", "")), str(item.get("message", "")),
        _canonical_text(item),
    )


def _exit_key(item: Any) -> tuple[str, str]:
    """exits 的稳定排序键：用类型标签区分字符串与对象（``"{}"`` ≠ ``{}``）。"""
    if isinstance(item, str):
        return ("s", item)
    return ("j", _canonical_text(item))


def _coverage_view(value: Any) -> dict[str, list[Any]]:
    """``coverage`` 的四个面：其余键原样保留，四个面各自稳定排序。

    ``coverage.lines``（ARCH 双线，T11）也稳定排序：``focus`` / ``evidence`` 是
    集合语义的声明，同一份声明换序不得改变写盘字节。
    """
    coverage = dict(value) if isinstance(value, dict) else {}
    for field in COVERAGE_FIELDS:
        items = coverage.get(field)
        coverage[field] = (
            sorted(items, key=_exit_key) if isinstance(items, list) else items
        )
    lines = coverage.get("lines")
    if isinstance(lines, dict):
        view = dict(lines)
        for line in COVERAGE_LINES:
            item = view.get(line)
            if not isinstance(item, dict):
                continue
            entry = dict(item)
            for key in ("focus", "evidence"):
                values = entry.get(key)
                if isinstance(values, list):
                    entry[key] = sorted(values, key=_exit_key)
            view[line] = entry
        coverage["lines"] = view
    return coverage


#: 题面段里**集合语义**的列表：只有这些键做稳定排序。
#: ``delta.exits``（``conflict_first`` 必须排第一）与 ``questions.*.tasks`` /
#: ``after`` / ``downstream_reconfirmed`` 是**有序**声明，排序会改变判定。
RUBRIC_SET_LISTS = {
    "omissions", "drawing_advice",
}


def _rubric_view(value: dict[str, Any]) -> dict[str, Any]:
    """题面段（``rubric``）的稳定视图：只排序集合语义的列表。

    对象的键序由 canonical JSON（``sort_keys=True``）固定，不需要在这里重排；
    有序列表（出口优先级、任务顺序、after 边、下游重确认）**原样保留**。
    ``delta`` / ``milestone`` 里的集合语义列表按同一份名单排序。
    """
    view = dict(value)
    for key in sorted(RUBRIC_SET_LISTS):
        items = view.get(key)
        if isinstance(items, list):
            view[key] = sorted(items, key=_exit_key)
    for key in ("delta", "milestone"):
        section = view.get(key)
        if not isinstance(section, dict):
            continue
        section_view = dict(section)
        for name in sorted(RUBRIC_SET_LISTS):
            items = section_view.get(name)
            if isinstance(items, list):
                section_view[name] = sorted(items, key=_exit_key)
        view[key] = section_view
    return view


def normalize_report(report: Mapping[str, Any]) -> dict[str, Any]:
    """把报告整理成**唯一**的序列化视图：列表稳定排序、键序固定。

    只调整顺序/去重，不改任何值：同一份输入快照下，两份只有列表顺序不同的报告
    会得到同一串字节；反过来，任何内容差异都会让字节不同。
    """
    normalized = dict(report)
    findings = normalized.get("findings")
    if isinstance(findings, list):
        normalized["findings"] = sorted(findings, key=_finding_key)
    exits = normalized.get("exits")
    if isinstance(exits, list):
        normalized["exits"] = sorted(exits, key=_exit_key)
    input_value = normalized.get("input")
    if isinstance(input_value, dict):
        view = dict(input_value)
        pins = view.get("pins")
        if isinstance(pins, list):
            view["pins"] = sorted(
                pins,
                key=lambda item: (
                    (
                        str(item.get("kind", "")), str(item.get("id", "")),
                        item.get("rev") if isinstance(item.get("rev"), int) else -1,
                        str(item.get("hash", "")), _canonical_text(item),
                    ) if isinstance(item, dict)
                    else ("", str(item), -1, "", str(item))
                ),
            )
        materials = view.get("materials")
        if isinstance(materials, dict):
            view["materials"] = {key: materials[key] for key in sorted(materials)}
        normalized["input"] = view
    if isinstance(normalized.get("coverage"), dict):
        normalized["coverage"] = _coverage_view(normalized["coverage"])
    if isinstance(normalized.get("rubric"), dict):
        normalized["rubric"] = _rubric_view(normalized["rubric"])
    if isinstance(normalized.get("reviewer"), dict):
        normalized["reviewer"] = {
            key: normalized["reviewer"][key] for key in sorted(normalized["reviewer"])
        }
    return normalized


def _validate_artifact(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, dict):
        return [finding("E_TYPE_MISMATCH", "/input/artifact", "input.artifact 必须是对象")]
    problems: list[dict[str, str]] = []
    missing = [key for key in ARTIFACT_FIELDS if key not in value]
    if missing:
        problems.append(finding(
            "E_FIELD_MISSING", "/input/artifact",
            f"input.artifact 缺 {missing}：制品绑定必须带 (kind,id,rev) 与字节哈希"
            "（AC-154/c1）",
        ))
        return problems
    if value["kind"] not in ARTIFACT_KINDS:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/input/artifact/kind",
            f"kind 必须是 {'|'.join(ARTIFACT_KINDS)} 之一，实际 {value['kind']!r}",
        ))
    if not isinstance(value["id"], str) or not value["id"].strip():
        problems.append(finding("E_FIELD_MISSING", "/input/artifact/id", "id 必须是非空字符串"))
    if not isinstance(value["rev"], int) or isinstance(value["rev"], bool) or value["rev"] < 1:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/input/artifact/rev", "rev 必须是 ≥1 的整数",
        ))
    if not _is_hex64(value["sha256"]):
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/input/artifact/sha256",
            "sha256 必须是 64 位小写十六进制：缺字节哈希的报告不得进入放行路径（AC-154/c1）",
        ))
    if not isinstance(value["bytes_len"], int) or isinstance(value["bytes_len"], bool) or value["bytes_len"] < 0:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/input/artifact/bytes_len", "bytes_len 必须是非负整数",
        ))
    for key in ("label", "path"):
        if not isinstance(value[key], str) or not value[key].strip():
            problems.append(finding(
                "E_FIELD_MISSING", f"/input/artifact/{key}", f"{key} 必须是非空字符串",
            ))
    return problems


def _validate_pins(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return [finding("E_TYPE_MISMATCH", "/input/pins", "input.pins 必须是数组（无上游也要写 []）")]
    problems: list[dict[str, str]] = []
    for index, pin in enumerate(value):
        path = f"/input/pins/{index}"
        if not isinstance(pin, dict):
            problems.append(finding("E_TYPE_MISMATCH", path, "每条 pin 必须是对象"))
            continue
        missing = [key for key in PIN_FIELDS if key not in pin]
        if missing:
            problems.append(finding(
                "E_FIELD_MISSING", path,
                f"pin 缺 {missing}：上游绑定必须是 (kind,id,rev,hash)",
            ))
            continue
        if pin["kind"] not in ARTIFACT_KINDS:
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"{path}/kind",
                f"pin.kind 必须是 {'|'.join(ARTIFACT_KINDS)} 之一，实际 {pin['kind']!r}",
            ))
        if not isinstance(pin["id"], str) or not pin["id"].strip():
            problems.append(finding("E_FIELD_MISSING", f"{path}/id", "pin.id 必须是非空字符串"))
        if not isinstance(pin["rev"], int) or isinstance(pin["rev"], bool) or pin["rev"] < 1:
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"{path}/rev", "pin.rev 必须是 ≥1 的整数",
            ))
        if not _is_hex64(pin["hash"]):
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"{path}/hash",
                "pin.hash 必须是 64 位小写十六进制",
            ))
    return problems


def _validate_materials(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, dict) or not value:
        return [finding(
            "E_FIELD_MISSING", "/input/materials",
            "input.materials 必须是非空对象（材料清单的 label→sha256）",
        )]
    problems: list[dict[str, str]] = []
    for label in sorted(value):
        if not isinstance(label, str) or not label.strip():
            problems.append(finding("E_FIELD_MISSING", "/input/materials", "材料 label 必须是非空字符串"))
            continue
        if not _is_hex64(value[label]):
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"/input/materials/{label}",
                "材料哈希必须是 64 位小写十六进制",
            ))
    return problems


def _validate_rubric(value: Any) -> list[dict[str, str]]:
    """可选题面段的**容器级**形状；逐题判定与码表归 ``review_rubric``。

    只判“这个容器能不能解析”：题面段必须是对象，``questions``/``delta``/
    ``milestone``/``ac_verdicts``/``lines_disagreement`` 是对象，``omissions``/
    ``drawing_advice`` 是数组。容器对了但字段语义不对，由 rubric 用自己的码拒。
    """
    if not isinstance(value, dict):
        return [finding(
            "E_TYPE_MISMATCH", "/rubric",
            "rubric 必须是对象（题面段：questions/delta/milestone/…）",
        )]
    problems: list[dict[str, str]] = []
    for key in ("questions", "delta", "milestone", "ac_verdicts", "lines_disagreement"):
        if key in value and not isinstance(value[key], dict):
            problems.append(finding(
                "E_TYPE_MISMATCH", f"/rubric/{key}",
                f"rubric.{key} 必须是对象（容器级形状；逐项语义归 review_rubric）",
            ))
    for key in ("omissions", "drawing_advice"):
        if key in value and not isinstance(value[key], list):
            problems.append(finding(
                "E_TYPE_MISMATCH", f"/rubric/{key}",
                f"rubric.{key} 必须是数组",
            ))
    if "fundamental" in value and not isinstance(value["fundamental"], bool):
        problems.append(finding(
            "E_TYPE_MISMATCH", "/rubric/fundamental",
            "rubric.fundamental 必须是布尔：fundamental 是声明出来的可核事实",
        ))
    return problems


def _validate_input(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, dict):
        return [finding(
            "E_FIELD_MISSING", "/input",
            "缺 input 哈希：报告必须绑定制品字节、上游 pin、rubric 版本与材料清单（AC-154/c1）",
        )]
    problems: list[dict[str, str]] = []
    missing = [key for key in INPUT_FIELDS if key not in value]
    if missing:
        problems.append(finding(
            "E_FIELD_MISSING", "/input",
            f"input 缺 {missing}：制品字节 / 上游 pin / rubric / 材料清单缺一即拒",
        ))
    if "artifact" in value:
        problems.extend(_validate_artifact(value["artifact"]))
    if "pins" in value:
        problems.extend(_validate_pins(value["pins"]))
    if "rubric" in value:
        if not isinstance(value["rubric"], str) or not value["rubric"].strip():
            problems.append(finding(
                "E_FIELD_MISSING", "/input/rubric", "rubric 版本必须是非空字符串",
            ))
    if "materials" in value:
        problems.extend(_validate_materials(value["materials"]))
    return problems


def _validate_coverage(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, dict):
        return [finding(
            "E_FIELD_MISSING", "/coverage",
            "缺 coverage：报告必须声明看了哪些锚点/REQ/AC/task（AC-154/c3）",
        )]
    problems: list[dict[str, str]] = []
    for field in COVERAGE_FIELDS:
        if field not in value:
            problems.append(finding(
                "E_FIELD_MISSING", f"/coverage/{field}",
                f"coverage 缺 {field}：四个面（锚点/REQ/AC/task）都要写，没有也写 []",
            ))
            continue
        items = value[field]
        if not isinstance(items, list) or any(
            not isinstance(item, str) or not item.strip() for item in items
        ):
            problems.append(finding(
                "E_TYPE_MISMATCH", f"/coverage/{field}",
                f"coverage.{field} 必须是非空字符串数组（没有也写 []）",
            ))
    if "lines" in value:
        problems.extend(_validate_coverage_lines(value["lines"]))
    return problems


def _validate_coverage_lines(value: Any) -> list[dict[str, str]]:
    """``coverage.lines`` 的容器级形状（ARCH 双线，REQ-134）。

    逐题判定（结论是否一致、候选是否判级、fundamental 是否降级）归
    ``review_rubric``；这里只保证“两条线都在、字段形状可解析”，让同一份报告先
    过契约再进题面。
    """
    if not isinstance(value, dict):
        return [finding(
            "E_TYPE_MISMATCH", "/coverage/lines",
            "coverage.lines 必须是对象（macro/micro 双线）",
        )]
    problems: list[dict[str, str]] = []
    unknown = sorted(set(value) - set(COVERAGE_LINES))
    if unknown:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/coverage/lines",
            f"出现未登记的双线 {unknown}：闭集是 {list(COVERAGE_LINES)}",
        ))
    for line in COVERAGE_LINES:
        item = value.get(line)
        path = f"/coverage/lines/{line}"
        if not isinstance(item, dict):
            problems.append(finding(
                "E_FIELD_MISSING", path,
                f"coverage.lines 缺 {line} 线：ARCH 双线必须两条都有（AC-159/c1）",
            ))
            continue
        conclusion = item.get("conclusion")
        if not isinstance(conclusion, str) or not conclusion.strip():
            problems.append(finding(
                "E_FIELD_MISSING", f"{path}/conclusion",
                f"{line} 线必须写 conclusion（{'|'.join(CONCLUSIONS)}）",
            ))
        evidence = item.get("evidence")
        if (
            not isinstance(evidence, list) or not evidence
            or any(not isinstance(entry, str) or not entry.strip() for entry in evidence)
        ):
            problems.append(finding(
                "E_FIELD_MISSING", f"{path}/evidence",
                f"{line} 线的证据必须是非空字符串数组（锚点/REQ）",
            ))
        focus = item.get("focus")
        if focus is not None and (
            not isinstance(focus, list)
            or any(not isinstance(entry, str) or not entry.strip() for entry in focus)
        ):
            problems.append(finding(
                "E_TYPE_MISMATCH", f"{path}/focus",
                f"{line} 线的 focus 必须是字符串数组（该线的固定关注点）",
            ))
    return problems


def _validate_findings(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return [finding("E_TYPE_MISMATCH", "/findings", "findings 必须是数组")]
    if len(value) > MAX_FINDINGS:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/findings",
            f"findings 有 {len(value)} 条，超过上限 {MAX_FINDINGS}："
            "超限即拒；不许为过上限删 findings，也不许把 P0/P1 合并成一条",
        )]
    problems: list[dict[str, str]] = []
    for index, item in enumerate(value):
        path = f"/findings/{index}"
        if not isinstance(item, dict):
            problems.append(finding("E_TYPE_MISMATCH", path, "每条 finding 必须是对象"))
            continue
        for key in ("severity", "code", "path", "message"):
            if key not in item:
                problems.append(finding("E_FIELD_MISSING", path, f"finding 缺 {key}"))
        if "severity" in item and item["severity"] not in SEVERITIES:
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"{path}/severity",
                f"severity 必须是 {'|'.join(SEVERITIES)} 之一，实际 {item['severity']!r}",
            ))
        for key in ("code", "path", "message"):
            if key in item and (not isinstance(item[key], str) or not item[key].strip()):
                problems.append(finding(
                    "E_FIELD_MISSING", f"{path}/{key}", f"{key} 必须是非空字符串",
                ))
    return problems


def _validate_exits(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return [finding("E_TYPE_MISMATCH", "/exits", "exits 必须是数组（没有出口也写 []）")]
    problems: list[dict[str, str]] = []
    for index, item in enumerate(value):
        if not isinstance(item, (str, dict)):
            problems.append(finding(
                "E_TYPE_MISMATCH", f"/exits/{index}", "每条 exit 必须是字符串或对象",
            ))
        elif isinstance(item, str) and not item.strip():
            problems.append(finding("E_FIELD_MISSING", f"/exits/{index}", "exit 不能是空字符串"))
    return problems


def _validate_reviewer(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, dict):
        return [finding("E_FIELD_MISSING", "/reviewer", "缺 reviewer：必须写身份与独立性声明")]
    problems: list[dict[str, str]] = []
    for key in REVIEWER_FIELDS:
        if key not in value:
            problems.append(finding(
                "E_FIELD_MISSING", f"/reviewer/{key}", f"reviewer 缺 {key}（身份 + 独立性声明）",
            ))
    for key in ("by", "role"):
        if key in value and (not isinstance(value[key], str) or not value[key].strip()):
            problems.append(finding(
                "E_FIELD_MISSING", f"/reviewer/{key}", f"reviewer.{key} 必须是非空字符串",
            ))
    if "independence_declared" in value and not isinstance(value["independence_declared"], bool):
        problems.append(finding(
            "E_TYPE_MISMATCH", "/reviewer/independence_declared",
            "independence_declared 必须是布尔：独立性是声明出来的可核事实",
        ))
    return problems


def validate_report(report: Any) -> tuple[list[dict[str, str]], bytes]:
    """校验 ``codist/review@2``；返回 ``(findings, canonical_bytes)``。

    - 有 findings 时 ``canonical_bytes`` 是 ``b""``：不给出可被误用的序列化结果；
    - 无 findings 时返回**稳定排序后**的 canonical JSON 字节（键序固定、列表排序、
    不带墙钟），同一份内容重复调用逐字节相同。
    """
    problems: list[dict[str, str]] = []
    if not isinstance(report, dict):
        return [finding("E_TYPE_MISMATCH", "/", "报告必须是 JSON 对象")], b""
    schema = report.get("schema")
    if schema in LEGACY_SCHEMAS:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/schema",
            f"schema={schema} 只读兼容：能读、能查，但不得作为注册/派工/放行依据；"
            f"放行必须用 {SCHEMA}（AC-155/c4）",
        )], b""
    if schema != SCHEMA:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/schema",
            f"schema 必须是 {SCHEMA}，实际 {schema!r}",
        )], b""
    unknown = sorted(set(report) - set(REPORT_FIELDS) - set(OPTIONAL_REPORT_FIELDS))
    if unknown:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/",
            f"出现未登记字段 {unknown}：报告字段闭集是 "
            f"{list(REPORT_FIELDS)} + 可选 {list(OPTIONAL_REPORT_FIELDS)}",
        ))
    missing = [field for field in REPORT_FIELDS if field not in report]
    for field in missing:
        problems.append(finding(
            "E_FIELD_MISSING", f"/{field}",
            f"报告缺必填字段 {field}：codist/review@2 的字段闭集是 {list(REPORT_FIELDS)}",
        ))
    if "rubric" in report:
        problems.extend(_validate_rubric(report["rubric"]))
    if "type" in report:
        problems.extend(check_type(report["type"]))
    if "mode" in report and report["mode"] not in MODES:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/mode",
            f"mode 必须是 {'|'.join(MODES)} 之一，实际 {report['mode']!r}",
        ))
    if "stage" in report and report["stage"] not in STAGES:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/stage",
            f"stage 必须是 {'|'.join(STAGES)} 之一，实际 {report['stage']!r}",
        ))
    if "input" in report:
        problems.extend(_validate_input(report["input"]))
    if "coverage" in report:
        problems.extend(_validate_coverage(report["coverage"]))
    if "findings" in report:
        problems.extend(_validate_findings(report["findings"]))
    if "exits" in report:
        problems.extend(_validate_exits(report["exits"]))
    if "conclusion" in report and report["conclusion"] not in CONCLUSIONS:
        problems.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/conclusion",
            f"conclusion 必须是 {'|'.join(CONCLUSIONS)} 之一，实际 {report['conclusion']!r}",
        ))
    if "reviewer" in report:
        problems.extend(_validate_reviewer(report["reviewer"]))
    if "at" in report:
        value = report["at"]
        if value != AT_UNSPECIFIED and not is_offset_time(value):
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/at",
                f"at={value!r} 必须是带时区的 ISO-8601（时点判不了就不许当作已评审）",
            ))
    if "brief" in report:
        brief = report["brief"]
        if not isinstance(brief, str) or not brief.strip():
            problems.append(finding("E_FIELD_MISSING", "/brief", "brief 必须是非空字符串"))
        elif len(brief) > MAX_BRIEF_CHARS:
            problems.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/brief",
                f"brief 有 {len(brief)} 字，超过上限 {MAX_BRIEF_CHARS}："
                "超限即拒；不许截断 brief",
            ))
    if problems:
        return problems, b""
    data = canonical_bytes(normalize_report(report))
    final_bytes = len(data) + 1  # serialize_report 固定加一个行尾换行
    if final_bytes > MAX_REPORT_BYTES:
        return [finding(
            "E_FIELD_OUT_OF_RANGE", "/",
            f"报告最终有 {final_bytes} 字节（canonical + 行尾换行），超过上限 "
            f"{MAX_REPORT_BYTES}：超限即拒；不许为过上限删 findings 或截断 brief",
        )], b""
    return [], data


def serialize_report(report: Any) -> bytes:
    """写盘用的唯一序列化：校验通过后返回 canonical 字节 + 行尾换行。

    校验不过时返回 ``b""``（调用方必须按 findings 拒，不得落盘）。
    """
    problems, data = validate_report(report)
    if problems:
        return b""
    return data + b"\n"


def is_release_bearing(report: Any) -> bool:
    """一份报告能不能当放行依据。唯一判据是 :func:`check_release_basis`。

    单独暴露布尔入口只是给调用方省一次展开；它**不维护第二套条件**，所以缺三轴、
    缺 brief、超限、``@1`` 都会在这里得到 ``False``。
    """
    return not check_release_basis(report)


def check_release_basis(report: Any) -> list[dict[str, str]]:
    """注册/派工门用的“能不能放行”判定；与 :func:`validate_report` 同一份上限。

    先过完整形状（含 ``@2``/上限），再要求放行所需的事实：结论可放行、绑定了制品
    字节、覆盖了 scope、声明了独立性、时点带时区。``@1`` 在读入处就被拒。
    """
    problems, _data = validate_report(report)
    if problems:
        return problems
    assert isinstance(report, dict)
    extra: list[dict[str, str]] = []
    if report["conclusion"] not in PASSING_CONCLUSIONS:
        extra.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/conclusion",
            f"conclusion={report['conclusion']!r} 不能作为放行依据："
            "fail 只能登记为债，pass/pass-with-notes 才可放行",
        ))
    if not any(report["coverage"].get(field) for field in COVERAGE_FIELDS):
        extra.append(finding(
            "E_FIELD_MISSING", "/coverage",
            "coverage 四个面全空：没有覆盖任何锚点/REQ/AC/task 的报告不能放行",
        ))
    if report["reviewer"].get("independence_declared") is not True:
        extra.append(finding(
            "E_CAPABILITY", "/reviewer/independence_declared",
            "没有声明独立性的报告不能作为放行依据",
        ))
    if not is_offset_time(report["at"]):
        extra.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/at",
            f"at={report['at']!r} 不是带时区时点（{AT_UNSPECIFIED} 只是运行记录）：不能放行",
        ))
    return extra
