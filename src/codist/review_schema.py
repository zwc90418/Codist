"""``codist.review`` 的 type 闭集、子命令能力表与报告契约（REQ-127/128/130）。

纯判定模块（不读盘、不写盘、不看墙钟）：唯一权威判定 type 闭集、七子命令能力表、
``codist/review@2`` 形状/上限/稳定序列化、放行判据以及三透镜运行摘要汇总。
``@1`` 只读兼容，不得作为放行依据；拒绝码只用已登记码表。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping, Sequence

from .canonical import canonical_bytes
from .drawing_codes import DRAWING_CODES
from .ledger_codes import LEDGER_CODES
from .ledger_core import allowed_roles

TYPES = ("prd", "arch", "milestones", "drawing", "code")
UNSUPPORTED_TYPE = "custom"
TYPE_CHOICES = TYPES + (UNSUPPORTED_TYPE,)
SUBCOMMANDS = ("run", "check", "status", "request", "tick", "argue", "waive")
ROLE_NAMES = ("operator", "reviewer", "supervisor", "worker")
WRITE_KINDS = ("argue", "ledger", "report", "waiver")
WRITE_LABELS = {
    "argue": "argue 反证文件", "artifact": "被评制品",
    "ledger": "账本", "report": "报告文件", "waiver": "豁免记录",
}
CODES = frozenset({
    "E_CAPABILITY", "E_CMD_NOT_PORTABLE", "E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE",
    "E_LEDGER_MISSING", "E_PLACEHOLDER_SHAPE", "E_REVIEW_RECORD_STALE",
    "E_SEGMENT_TAMPERED", "E_TYPE_MISMATCH",
})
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
        return False


READ_ROLES = ("operator", "reviewer", "supervisor", "worker")


def _ledger_roles(event: str) -> tuple[str, ...]:
    roles = tuple(sorted(allowed_roles(event)))
    if not roles:
        raise RuntimeError(f"{event} 在账本能力表里没有允许角色；review 不得放行")
    return roles


CAPABILITIES: dict[str, Capability] = {
    "run": Capability("run", ("reviewer", "supervisor"), ("report",), None,
                      "跑一轮评审：只写 <root>/reviews/ 下的报告文件，不写制品/账本"),
    "check": Capability("check", READ_ROLES, (), None, "只读校验指定 type 的评审记录/占位"),
    "status": Capability("status", READ_ROLES, (), None, "只读状态汇总：占位、评审记录、报告"),
    "request": Capability("request", _ledger_roles("review.requested"), ("ledger",),
                          "review.requested", "督导申请一轮评审（落 review.requested）"),
    "tick": Capability("tick", _ledger_roles("review.requested"), ("ledger",),
                       "review.requested", "督导按退避到期重试（落 review.requested）"),
    "argue": Capability("argue", _ledger_roles("finding.disputed"), ("ledger", "argue"),
                        "finding.disputed", "worker 经 argue 入口申请（落 finding.disputed + 反证文件）"),
    "waive": Capability("waive", _ledger_roles("review.waived"), ("ledger", "waiver"),
                        "review.waived", "督导按 operator 授权落豁免（落 review.waived）"),
}
DEFAULT_ACTOR = {
    "run": "reviewer", "check": "reviewer", "status": "reviewer",
    "request": "supervisor", "tick": "supervisor", "argue": "worker", "waive": "supervisor",
}
assert tuple(CAPABILITIES) == SUBCOMMANDS, "能力表必须恰好覆盖七个子命令"
assert all(actor in CAPABILITIES[name].roles for name, actor in DEFAULT_ACTOR.items())


def is_supported_type(value: Any) -> bool:
    return isinstance(value, str) and value in TYPES


def check_type(value: Any, *, path: str = "/type") -> list[dict[str, str]]:
    if not isinstance(value, str) or not value.strip():
        return [finding("E_FIELD_OUT_OF_RANGE", path, f"type 必填，闭集是 {'|'.join(TYPES)}；custom 只留字段位、运行时明确不支持")]
    if value == UNSUPPORTED_TYPE:
        return [finding("E_FIELD_OUT_OF_RANGE", path, f"type=custom 只留字段位，运行时明确不支持：REQ-127 的闭集是 {'|'.join(TYPES)}；不会落到默认 type，也不会静默通过")]
    if value not in TYPES:
        return [finding("E_FIELD_OUT_OF_RANGE", path, f"未知 type {value!r}：闭集是 {'|'.join(TYPES)}；custom 只留字段位、不支持")]
    return []


def capability(name: str) -> Capability | None:
    return CAPABILITIES.get(name) if isinstance(name, str) else None


def check_actor(actor: Any, *, path: str = "/actor") -> list[dict[str, str]]:
    if not isinstance(actor, str) or actor not in ROLE_NAMES:
        return [finding("E_FIELD_OUT_OF_RANGE", path, f"actor 必须是 {'|'.join(ROLE_NAMES)} 之一，实际 {actor!r}")]
    return []


def check_capability(name: str, actor: str, *, path: str = "/") -> list[dict[str, str]]:
    entry = capability(name)
    if entry is None:
        return [finding("E_FIELD_OUT_OF_RANGE", f"{path}command", f"未登记的子命令 {name!r}；闭集是 {'|'.join(SUBCOMMANDS)}")]
    problems = check_actor(actor, path=f"{path}actor")
    if problems:
        return problems
    if actor not in entry.roles:
        event = entry.event or "不落账"
        return [finding("E_CAPABILITY", f"{path}actor", f"{actor} 无权执行 review {name}（{event}）：能力表只允许 {'|'.join(entry.roles)}；写入目标 {list(entry.writes)} 只对这些人开放")]
    return []


def check_write_target(name: str, target: str, *, path: str = "/write") -> list[dict[str, str]]:
    entry = capability(name)
    if entry is None:
        return [finding("E_FIELD_OUT_OF_RANGE", f"{path}/command", f"未登记的子命令 {name!r}")]
    if target == "artifact":
        return [finding("E_CAPABILITY", path, f"review {name} 不得写{WRITE_LABELS['artifact']}：评审者只读，只允许写 {list(entry.writes)}；报告只能是 <root>/reviews/ 下的文件")]
    if target not in WRITE_KINDS:
        return [finding("E_FIELD_OUT_OF_RANGE", path, f"未知写入目标 {target!r}；闭集是 {list(WRITE_KINDS)} + artifact(永远拒)")]
    if target not in entry.writes:
        return [finding("E_CAPABILITY", path, f"review {name} 不能写{WRITE_LABELS[target]}（{target}）：只允许 {list(entry.writes)}")]
    return []


def ledger_event(name: str) -> str | None:
    entry = capability(name)
    return entry.event if entry is not None else None


def actor_for(name: str, override: str = "") -> str:
    return override or DEFAULT_ACTOR.get(name, "")


# codist/review@2 报告契约（REQ-130 / AC-155，DRW-0016/T08）
SCHEMA = "codist/review@2"
RUBRIC = "codist/review-rubric@1"
LEGACY_SCHEMAS = frozenset({"codist/review@1", "codist/prd-review@1"})
MODES = ("baseline", "delta")
STAGES = ("无架构", "架构完成", "里程碑已确认", "已出图未开工", "已开工", "已完工")
CONCLUSIONS = ("pass", "pass-with-notes", "fail")
PASSING_CONCLUSIONS = frozenset({"pass", "pass-with-notes"})
SEVERITIES = ("P0", "P1", "P2", "P3")
MAX_REPORT_BYTES = 64 * 1024
MAX_FINDINGS = 40
MAX_BRIEF_CHARS = 600
AT_UNSPECIFIED = "unspecified"
REPORT_FIELDS = (
    "schema", "type", "mode", "stage", "input", "coverage", "findings",
    "exits", "conclusion", "reviewer", "at", "brief",
)
OPTIONAL_REPORT_FIELDS = ("rubric",)
COVERAGE_LINES = ("macro", "micro")
INPUT_FIELDS = ("artifact", "pins", "rubric", "materials")
ARTIFACT_FIELDS = ("kind", "id", "rev", "label", "sha256", "bytes_len", "path")
PIN_FIELDS = ("kind", "id", "rev", "hash")
COVERAGE_FIELDS = ("anchors", "req_refs", "ac_refs", "tasks")
REVIEWER_FIELDS = ("by", "role", "independence_declared")
ARTIFACT_KINDS = ("prd", "arch", "drawing", "milestones", "code")
CODE_ARTIFACT_NOTE = (
    "code 的 artifact 是代码评审对象（仓库相对路径 + 字节哈希）；"
    "id 取文件 stem、rev 固定 1，不引入注册表，mode 恒为 baseline"
)
_HEX64 = re.compile(r"[0-9a-f]{64}\Z")
_READONLY_PROOFS = frozenset({"declared", "argv"})
_LENS_NAMES = ("biz", "break", "arch")
_WORKER_RUN_OUTPUT = re.compile(r"run/workers/([A-Za-z0-9_-]+)/.+")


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

    只调整顺序和去重。带文档收据的 pins 保持题面顺序，其余按各字段的规则规范化。
    规范化视图中的任何内容差异都会改变序列化字节。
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
        if isinstance(pins, list) and "doc_receipt" not in view:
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
        problems.append(finding("E_FIELD_OUT_OF_RANGE", "/mode", f"mode 必须是 {'|'.join(MODES)} 之一，实际 {report['mode']!r}"))
    if "stage" in report and report["stage"] not in STAGES:
        problems.append(finding("E_FIELD_OUT_OF_RANGE", "/stage", f"stage 必须是 {'|'.join(STAGES)} 之一，实际 {report['stage']!r}"))
    if "input" in report:
        problems.extend(_validate_input(report["input"]))
    if "coverage" in report:
        problems.extend(_validate_coverage(report["coverage"]))
    if "findings" in report:
        problems.extend(_validate_findings(report["findings"]))
    if "exits" in report:
        problems.extend(_validate_exits(report["exits"]))
    if "conclusion" in report and report["conclusion"] not in CONCLUSIONS:
        problems.append(finding("E_FIELD_OUT_OF_RANGE", "/conclusion", f"conclusion 必须是 {'|'.join(CONCLUSIONS)} 之一，实际 {report['conclusion']!r}"))
    if "reviewer" in report:
        problems.extend(_validate_reviewer(report["reviewer"]))
    if "at" in report:
        value = report["at"]
        if value != AT_UNSPECIFIED and not is_offset_time(value):
            problems.append(finding("E_FIELD_OUT_OF_RANGE", "/at", f"at={value!r} 必须是带时区的 ISO-8601（时点判不了就不许当作已评审）"))
    if "brief" in report:
        brief = report["brief"]
        if not isinstance(brief, str) or not brief.strip():
            problems.append(finding("E_FIELD_MISSING", "/brief", "brief 必须是非空字符串"))
        elif len(brief) > MAX_BRIEF_CHARS:
            problems.append(finding("E_FIELD_OUT_OF_RANGE", "/brief", f"brief 有 {len(brief)} 字，超过上限 {MAX_BRIEF_CHARS}：超限即拒；不许截断 brief"))
    if problems:
        return problems, b""
    data = canonical_bytes(normalize_report(report))
    final_bytes = len(data) + 1  # serialize_report 固定加一个行尾换行
    if final_bytes > MAX_REPORT_BYTES:
        return [finding("E_FIELD_OUT_OF_RANGE", "/", f"报告最终有 {final_bytes} 字节（canonical + 行尾换行），超过上限 {MAX_REPORT_BYTES}：超限即拒；不许为过上限删 findings 或截断 brief")], b""
    return [], data


def serialize_report(report: Any) -> bytes:
    """写盘用的唯一序列化：校验通过后返回 canonical 字节 + 行尾换行。"""
    problems, data = validate_report(report)
    return b"" if problems else data + b"\n"


def is_release_bearing(report: Any) -> bool:
    """一份报告能不能当放行依据。唯一判据是 :func:`check_release_basis`。"""
    return not check_release_basis(report)


def check_release_basis(report: Any) -> list[dict[str, str]]:
    """注册/派工门用的“能不能放行”判定；与 :func:`validate_report` 同一份上限。"""
    problems, _data = validate_report(report)
    if problems:
        return problems
    assert isinstance(report, dict)
    extra: list[dict[str, str]] = []
    if report["conclusion"] not in PASSING_CONCLUSIONS:
        extra.append(finding("E_FIELD_OUT_OF_RANGE", "/conclusion", f"conclusion={report['conclusion']!r} 不能作为放行依据：fail 只能登记为债，pass/pass-with-notes 才可放行"))
    if not any(report["coverage"].get(field) for field in COVERAGE_FIELDS):
        extra.append(finding("E_FIELD_MISSING", "/coverage", "coverage 四个面全空：没有覆盖任何锚点/REQ/AC/task 的报告不能放行"))
    if report["reviewer"].get("independence_declared") is not True:
        extra.append(finding("E_CAPABILITY", "/reviewer/independence_declared", "没有声明独立性的报告不能作为放行依据"))
    if not is_offset_time(report["at"]):
        extra.append(finding("E_FIELD_OUT_OF_RANGE", "/at", f"at={report['at']!r} 不是带时区时点（{AT_UNSPECIFIED} 只是运行记录）：不能放行"))
    return extra


def _add_text(bucket: set[str], value: Any) -> None:
    if isinstance(value, str) and value.strip():
        bucket.add(value.strip())


def _add_texts(bucket: set[str], values: Any) -> None:
    if isinstance(values, Iterable) and not isinstance(values, (str, bytes, Mapping)):
        for item in values:
            _add_text(bucket, item)


def coverage_from_lenses(
    lenses: Any, *, task_id: str = "", anchors: Iterable[str] = (),
) -> dict[str, list[str]]:
    """只从三栏（biz/break/arch）lens 的 coverage 汇总 REQ/AC；tasks/anchors 仅取可信入参。"""
    sections = lenses["answer"] if isinstance(lenses, Mapping) and isinstance(lenses.get("answer"), Mapping) else lenses
    sections = sections["lenses"] if isinstance(sections, Mapping) and isinstance(sections.get("lenses"), Mapping) else sections
    req_refs: set[str] = set()
    ac_refs: set[str] = set()
    task_set: set[str] = set()
    anchor_set: set[str] = set()
    if isinstance(sections, Mapping):
        for name in _LENS_NAMES:
            section = sections.get(name)
            if not isinstance(section, Mapping):
                continue
            cov = section.get("coverage")
            if isinstance(cov, list):
                for row in cov:
                    if isinstance(row, Mapping):
                        _add_text(req_refs, row.get("req"))
                        _add_texts(req_refs, row.get("req_refs"))
                        _add_text(ac_refs, row.get("ac"))
                        _add_texts(ac_refs, row.get("ac_refs"))
            elif isinstance(cov, Mapping):
                _add_texts(req_refs, cov.get("req_refs"))
                _add_texts(ac_refs, cov.get("ac_refs"))
    _add_text(task_set, task_id)
    _add_texts(anchor_set, anchors)
    return {"anchors": sorted(anchor_set), "req_refs": sorted(req_refs), "ac_refs": sorted(ac_refs), "tasks": sorted(task_set)}


def _channel_pair(entry: Any) -> tuple[str, str] | None:
    if not isinstance(entry, Mapping):
        return None
    provider = entry.get("provider") or entry.get("vendor")
    model = entry.get("model")
    if isinstance(provider, str) and provider.strip() and isinstance(model, str) and model.strip():
        return provider.strip(), model.strip()
    return None


def _bundle_run_id(code_facts: Any) -> tuple[str | None, bool]:
    if not isinstance(code_facts, Mapping):
        return None, False
    outputs: list[str] = []
    arch_check = code_facts.get("arch_check")
    if isinstance(arch_check, Mapping) and isinstance(arch_check.get("output"), str):
        outputs.append(arch_check["output"])
    tests = code_facts.get("tests")
    if isinstance(tests, Mapping) and isinstance(tests.get("gates"), list):
        for gate in tests["gates"]:
            if isinstance(gate, Mapping) and isinstance(gate.get("output"), str):
                outputs.append(gate["output"])
    found = {match.group(1) for path in outputs if (match := _WORKER_RUN_OUTPUT.fullmatch(path))}
    if len(found) > 1:
        return None, True
    return (next(iter(found)), False) if len(found) == 1 else (None, False)


def worker_channel_from_context(
    events: Any, code_facts: Any = None, *, dispatch_id: str = "", task_id: str = "",
) -> Any:
    """只从已验账本 dispatch.started 取实际 worker runner：优先精确 dispatch_id，其次由 code_facts 唯一 run_id 绑定。"""
    bundle_run_id, ambiguous = _bundle_run_id(code_facts)
    if ambiguous:
        return None
    requested: dict[str, Mapping[str, Any]] = {}
    started: dict[str, Mapping[str, Any]] = {}
    for ev in events or ():
        if not isinstance(ev, Mapping):
            continue
        payload = ev.get("payload")
        if not isinstance(payload, Mapping) or not isinstance(payload.get("dispatch_id"), str):
            continue
        if ev.get("type") == "dispatch.requested":
            requested[payload["dispatch_id"]] = payload
        elif ev.get("type") == "dispatch.started":
            started[payload["dispatch_id"]] = payload
    if dispatch_id and (dispatch_id in requested or dispatch_id in started):
        req, st = requested.get(dispatch_id), started.get(dispatch_id)
        if not isinstance(req, Mapping) or req.get("kind") != "worker" or (task_id and req.get("target") != task_id):
            return None
        runner = st.get("runner") if isinstance(st, Mapping) else None
        if not isinstance(runner, Mapping):
            return None
        if bundle_run_id and runner.get("run_id") != bundle_run_id:
            return None
        return runner
    if bundle_run_id:
        matches: list[Mapping[str, Any]] = []
        for did, st in started.items():
            runner = st.get("runner")
            req = requested.get(did)
            if (isinstance(runner, Mapping) and runner.get("run_id") == bundle_run_id
                    and isinstance(req, Mapping) and req.get("kind") == "worker"
                    and (not task_id or req.get("target") == task_id)):
                matches.append(runner)
        if len(matches) == 1:
            return matches[0]
    return None


_CLOSED_FINDING_STATUSES = frozenset({"cleared", "closed", "resolved", "fixed"})


def conclusion_from_findings(findings: Any) -> str:
    """存在未核销的 P0/P1 阻断发现或 status=argued 时结论为 fail，否则为 pass-with-notes。"""
    if isinstance(findings, list) and any(isinstance(i, Mapping) and (i.get("status") == "argued" or (i.get("status", "open") not in _CLOSED_FINDING_STATUSES and i.get("severity") in ("P0", "P1"))) for i in findings):
        return "fail"
    return "pass-with-notes"


def independence_from_proof(
    proof: Any, worker_channel: Any, *, role: str = "reviewer",
) -> tuple[bool, str]:
    """仅当只读证明、reviewer 角色与实际 worker 异通道三者均可证时返回 True，否则逐条说明缺口。"""
    missing: list[str] = []
    if role != "reviewer":
        missing.append("角色非 reviewer")
    read_only = proof.get("read_only") if isinstance(proof, Mapping) else None
    if read_only not in _READONLY_PROOFS:
        missing.append("通道未证明只读")
    reviewer_pair = _channel_pair(proof)
    if reviewer_pair is None:
        missing.append("评审通道缺 provider/model")
    worker_pairs: list[tuple[str, str]] = []
    if isinstance(worker_channel, Mapping):
        pair = _channel_pair(worker_channel)
        if pair is None:
            missing.append("worker 通道缺 provider/model")
        else:
            worker_pairs.append(pair)
    elif isinstance(worker_channel, (list, tuple)) and worker_channel:
        pairs = [_channel_pair(item) for item in worker_channel]
        if any(pair is None for pair in pairs):
            missing.append("worker 通道缺 provider/model")
        else:
            worker_pairs = [pair for pair in pairs if pair is not None]
    else:
        missing.append("缺 worker 通道事实")
    if reviewer_pair is not None and worker_pairs:
        rev_key = (reviewer_pair[0].casefold(), reviewer_pair[1].casefold())
        if rev_key in {(wp.casefold(), wm.casefold()) for wp, wm in worker_pairs}:
            missing.append("评审通道与 worker 通道相同")
    if missing:
        return False, "未声明独立性（" + "；".join(missing) + "）"
    assert reviewer_pair is not None
    label = f"{reviewer_pair[0]}/{reviewer_pair[1]}"
    detail = f"评审 {label}≠worker" if len(label) <= 60 else "评审与 worker 异通道"
    return True, f"独立性已声明（read_only={read_only}，role=reviewer，{detail}）"


def _brief_items(items: Sequence[str], limit: int = 6) -> str:
    if not items:
        return "无"
    head = ",".join(items[:limit])
    return f"{head} 等{len(items)}项" if len(items) > limit else head


def run_brief(
    artifact_type: str, mode: str, stage: str, *, has_lenses: bool,
    coverage: Mapping[str, Any], independent: bool, independence_note: str,
    at: str = AT_UNSPECIFIED, conclusion: str = "pass-with-notes",
) -> str:
    """按实际汇总陈述 coverage 与独立性；超长回退时保留完整独立性缺失说明并严守 MAX_BRIEF_CHARS。"""
    facets = sum(bool(coverage.get(field)) for field in COVERAGE_FIELDS)
    req_list, ac_list = list(coverage.get("req_refs") or ()), list(coverage.get("ac_refs") or ())
    if conclusion not in PASSING_CONCLUSIONS:
        tail = "存在阻断发现，暂不作为放行依据。"
    elif facets and independent:
        tail = "可作为放行依据。" if is_offset_time(at) else "coverage 与独立性已满足（缺带时区 at 时点）。"
    else:
        tail = "暂不作为放行依据。"
    phase = "三透镜作答已校验" if has_lenses else "通道探针已完成"
    note = independence_note if len(independence_note) <= 180 else ("独立性已声明" if independent else "未声明独立性")
    cov_full = f"coverage 覆盖 {facets}/4 面（REQ:{_brief_items(req_list)}；AC:{_brief_items(ac_list)}）" if facets else "coverage 为空（0/4 面）"
    text = f"{artifact_type} 评审运行记录：mode={mode} stage={stage}；{phase}，{cov_full}，{note}，{tail}"
    if len(text) <= MAX_BRIEF_CHARS:
        return text
    cov_short = f"coverage 覆盖 {facets}/4 面（REQ:{len(req_list)}项；AC:{len(ac_list)}项）" if facets else "coverage 为空（0/4 面）"
    return f"{artifact_type} 评审运行记录：mode={mode} stage={stage}；{phase}，{cov_short}，{note}，{tail}"
