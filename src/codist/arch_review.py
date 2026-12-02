"""ADR 五段、评审先验事实、棘轮（REQ-88）、架构契合（REQ-79）与非专家问答（REQ-89）。

``fit_findings`` / ``novice_choice`` / ``minimal_mode`` 都是纯判定：不读盘、不取墙钟，
返回既有码的 finding（不新增 ``E_REVIEW_*``），message 里点名本图的判据。
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from datetime import date
import re
from typing import Any

from . import debt_due
from .arch_schema import finding

ADR_FIELDS = ("gap", "options", "decision", "owner", "revisit")

#: 本仓随 AGENTS.md 沿用的架构清单编号（REQ-79）；评审记录的 rules[] 只能引用它。
ARCH_RULES: tuple[str, ...] = tuple(f"R{number}" for number in range(1, 23))
#: REQ-89 的五个领域问题（规模/并发/集成/部署运维/未来变化）。
NOVICE_DOMAINS: tuple[str, ...] = ("scale", "concurrency", "integration", "deploy", "future")
#: 上档次模式：没有 driver + 成本卡 + ADR 不得引入。
HIGH_TIER_PATTERNS: tuple[str, ...] = ("service", "cqrs", "event-sourcing")
#: 非专家问答最多问几个问题。
MAX_QUESTIONS = 5
#: minimal 模式的上限。
MINIMAL_MAX_COMPONENTS = 3
#: minimal 模式「无并发」的显式表示闭集；缺字段不是“默认无并发”，而是没写清。
NO_CONCURRENCY: tuple[Any, ...] = (False, 0, "single", "none")
#: minimal 模式「单部署」的显式表示闭集。
SINGLE_DEPLOYMENT: tuple[Any, ...] = (1, "single")

CODE_REF = re.compile(r"`(E_[A-Z_]+)`")
MODULE_REF = re.compile(r"模块\s*`([^`]+)`")
LAYER_REF = re.compile(r"层\s*`([^`]+)`")
LAYER_AFTER_REF = re.compile(r"`([^`]+)`\s*层")
DOTTED_REF = re.compile(r"`(codist\.[a-z_][a-z0-9_.]*)`")


def _warn(code: str, path: str, message: str) -> dict[str, str]:
    # E_REQ_REF_UNKNOWN 在 PRD 码表里是 warn；这里显式保留 warning 语义（不拒）。
    return {"code": code, "severity": "warn", "path": path, "message": message}


def fit_findings(
    requirements: list[dict[str, Any]],
    modules: Any,
    layers: Any,
    codes: Any,
) -> list[dict[str, str]]:
    """REQ-79：REQ 显式引用的模块/层/码不存在时给 warning，不作门禁。

    ``modules`` / ``layers`` / ``codes`` 是当前已确认架构与码表的闭集（可传
    ``drawing_codes.DRAWING_CODES`` 的键）。每条 warning 的 message 点名 REQ-79。
    """
    known_modules = {str(item) for item in modules}
    known_layers = {str(item) for item in layers}
    known_codes = {str(item) for item in codes}
    findings: list[dict[str, str]] = []
    for req in requirements:
        if not isinstance(req, dict) or not isinstance(req.get("req_id"), str):
            continue
        req_id = req["req_id"]
        statement = req.get("statement")
        if not isinstance(statement, str):
            continue
        path = f"/requirements/{req_id}/statement"
        for module in sorted(set(MODULE_REF.findall(statement)) | set(DOTTED_REF.findall(statement))):
            if module not in known_modules and module.split(".")[-1] not in known_modules:
                findings.append(
                    _warn("E_REQ_REF_UNKNOWN", path,
                          f"REQ-79：{req_id} 引用的模块 {module} 不在已确认架构 rev3 的 modules 里")
                )
        for layer in sorted(set(LAYER_REF.findall(statement))
                            | set(LAYER_AFTER_REF.findall(statement))):
            if layer not in known_layers:
                findings.append(
                    _warn("E_REQ_REF_UNKNOWN", path,
                          f"REQ-79：{req_id} 引用的层 {layer} 不在 ARCH 的六层闭集里")
                )
        for code in sorted(set(CODE_REF.findall(statement))):
            if code not in known_codes:
                findings.append(
                    _warn("E_REQ_REF_UNKNOWN", path,
                          f"REQ-79：{req_id} 引用的错误码 {code} 不在码表里")
                )
    return findings


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _name(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict) and isinstance(value.get("name"), str):
        return value["name"].strip()
    return ""


def novice_choice(record: dict[str, Any] | None) -> list[dict[str, str]]:
    """REQ-89：≤5 问、一个推荐 + 至多一个备选 + 成本卡 + 默认假设 + 上档次门槛。"""
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict):
        return [finding("E_DECISION_MISSING", "/architecture_novice",
                        "REQ-89：评审记录缺非专家问答段")]
    questions = record.get("questions")
    if not isinstance(questions, list):
        findings.append(finding("E_DECISION_MISSING", "/architecture_novice/questions",
                                "REQ-89：必须记录问过的领域问题（最多 5 个）"))
        questions = []
    if len(questions) > MAX_QUESTIONS:
        findings.append(finding(
            "E_FIELD_OUT_OF_RANGE", f"/architecture_novice/questions/{MAX_QUESTIONS}",
            f"REQ-89：领域问题最多 {MAX_QUESTIONS} 个，实际 {len(questions)} 个"))
    for index, item in enumerate(questions):
        domain = item.get("domain") if isinstance(item, dict) else item
        if domain not in NOVICE_DOMAINS:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"/architecture_novice/questions/{index}",
                f"REQ-89：问题领域只能是 {' / '.join(NOVICE_DOMAINS)}，实际 {domain!r}"))
    recommendation = _name(record.get("recommendation"))
    if not recommendation:
        findings.append(finding("E_DECISION_MISSING", "/architecture_novice/recommendation",
                                "REQ-89：必须给一个推荐方案"))
    alternatives = record.get("alternatives")
    if not isinstance(alternatives, list):
        alternatives = []
    if len(alternatives) > 1:
        findings.append(finding(
            "E_FIELD_OUT_OF_RANGE", "/architecture_novice/alternatives/1",
            "REQ-89：至多一个备选方案"))
    card = record.get("cost_card")
    if not isinstance(card, dict):
        findings.append(finding("E_DECISION_MISSING", "/architecture_novice/cost_card",
                                "REQ-89：必须给成本卡（容易什么/难什么/何时推翻）"))
    else:
        for key, label in (("easy", "容易什么"), ("hard", "难什么"), ("revisit", "何时推翻")):
            if not _text(card.get(key)):
                findings.append(finding(
                    "E_DECISION_INCOMPLETE", f"/architecture_novice/cost_card/{key}",
                    f"REQ-89：成本卡缺「{label}」"))
    if record.get("unknown_answer") is True:
        assumptions = record.get("assumptions")
        rows = assumptions if isinstance(assumptions, list) else []
        if not rows:
            findings.append(finding(
                "E_DECISION_INCOMPLETE", "/architecture_novice/assumptions",
                "REQ-89：用户说不知道时必须落默认并记录假设与推翻条件"))
        for index, item in enumerate(rows):
            if not isinstance(item, dict) or not _text(item.get("assumption")) \
                    or not _text(item.get("revisit")):
                findings.append(finding(
                    "E_DECISION_INCOMPLETE", f"/architecture_novice/assumptions/{index}",
                    "REQ-89：每条默认假设都要写推翻条件"))
    patterns = record.get("high_tier")
    if patterns is not None and not isinstance(patterns, list):
        findings.append(finding("E_TYPE_MISMATCH", "/architecture_novice/high_tier",
                                "high_tier 必须是数组"))
        patterns = []
    for index, item in enumerate(patterns or []):
        if not isinstance(item, dict):
            findings.append(finding("E_TYPE_MISMATCH", f"/architecture_novice/high_tier/{index}",
                                    "high_tier 条目必须是对象"))
            continue
        pattern = item.get("pattern")
        if pattern not in HIGH_TIER_PATTERNS:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", f"/architecture_novice/high_tier/{index}/pattern",
                f"REQ-89：上档次模式只能是 {' / '.join(HIGH_TIER_PATTERNS)}"))
        for key, label in (("driver", "driver"), ("cost", "成本"), ("adr", "ADR")):
            if not _text(item.get(key)):
                findings.append(finding(
                    "E_DECISION_INCOMPLETE", f"/architecture_novice/high_tier/{index}/{key}",
                    f"REQ-89：上档次模式缺 {label}，不得引入"))
    chosen = recommendation + " " + " ".join(_name(item) for item in alternatives)
    for pattern in HIGH_TIER_PATTERNS:
        if pattern in chosen.lower() and not any(
                isinstance(item, dict) and item.get("pattern") == pattern for item in patterns or []):
            findings.append(finding(
                "E_DECISION_MISSING", "/architecture_novice/high_tier",
                f"REQ-89：推荐/备选用了 {pattern}，必须补 driver、成本与 ADR"))
    return findings


def minimal_mode(record: dict[str, Any] | None) -> list[dict[str, str]]:
    """REQ-89：minimal 模式 ≤3 组件、无并发、单部署，且豁免理由可复核。

    ``concurrency`` 与 ``deployments`` 都是**必填**：缺字段不是“默认无并发/单部署”，
    而是没写清。无并发必须是显式 ``false`` / ``0`` / ``"single"`` / ``"none"``，
    单部署必须是 ``1`` / ``"single"``；类型不在布尔/整数/字符串闭集内即拒。
    """
    findings: list[dict[str, str]] = []
    if not isinstance(record, dict) or record.get("mode") != "minimal":
        return findings
    components = record.get("components")
    count = len(components) if isinstance(components, list) else 0
    if count == 0:
        findings.append(finding("E_DECISION_MISSING", "/architecture_novice/minimal/components",
                                "REQ-89：minimal 必须列出组件"))
    elif count > MINIMAL_MAX_COMPONENTS:
        findings.append(finding(
            "E_FIELD_OUT_OF_RANGE", f"/architecture_novice/minimal/components/{MINIMAL_MAX_COMPONENTS}",
            f"REQ-89：minimal 最多 {MINIMAL_MAX_COMPONENTS} 个组件，实际 {count} 个"))
    if "concurrency" not in record:
        findings.append(finding(
            "E_DECISION_MISSING", "/architecture_novice/minimal/concurrency",
            "REQ-89：minimal 必须显式写 concurrency（无并发写 false / 0 / single / none），"
            "缺字段不等于无并发"))
    else:
        concurrency = record["concurrency"]
        if not isinstance(concurrency, (bool, int, str)):
            findings.append(finding(
                "E_TYPE_MISMATCH", "/architecture_novice/minimal/concurrency",
                "REQ-89：concurrency 只能是布尔 / 整数 / 字符串"))
        elif concurrency not in NO_CONCURRENCY:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/architecture_novice/minimal/concurrency",
                "REQ-89：minimal 不得有并发；无并发只能写 "
                f"{' / '.join(repr(item) for item in NO_CONCURRENCY)}"))
    if "deployments" not in record:
        findings.append(finding(
            "E_DECISION_MISSING", "/architecture_novice/minimal/deployments",
            "REQ-89：minimal 必须显式写 deployments（单部署写 1 / single），缺字段不等于单部署"))
    else:
        deployments = record["deployments"]
        if not isinstance(deployments, (int, str)) or isinstance(deployments, bool):
            findings.append(finding(
                "E_TYPE_MISMATCH", "/architecture_novice/minimal/deployments",
                "REQ-89：deployments 只能是整数 / 字符串"))
        elif deployments not in SINGLE_DEPLOYMENT:
            findings.append(finding(
                "E_FIELD_OUT_OF_RANGE", "/architecture_novice/minimal/deployments",
                "REQ-89：minimal 只允许单部署（1 / single）"))
    if not _text(record.get("waiver_reason")):
        findings.append(finding("E_DECISION_MISSING", "/architecture_novice/minimal/waiver_reason",
                                "REQ-89：minimal 必须写豁免理由"))
    return findings



def check_adrs(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for index, adr in enumerate(block.get("adrs") or []):
        if not isinstance(adr, dict):
            findings.append(finding("E_ARCH_ADR", f"/adrs/{index}", "ADR 必须是对象"))
            continue
        for key in ADR_FIELDS:
            if not adr.get(key):
                findings.append(finding("E_ARCH_ADR", f"/adrs/{index}/{key}", f"ADR 缺 {key}"))
        revisit = adr.get("revisit")
        if isinstance(revisit, str) and revisit.strip() and not any(
                word in revisit for word in ("当", "若", "如果", "when", "if")):
            findings.append(finding("E_ARCH_ADR_REVISIT", f"/adrs/{index}/revisit",
                                    "revisit 必须可证伪（写清触发条件）"))
    return findings


def check_review(record: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    if record.get("facts_checked") is not True:
        findings.append(finding("E_ARCH_REVIEW_FACTS", "/facts_checked", "评审必须先核对现状事实"))
    boundaries = record.get("boundaries") or []
    if not isinstance(boundaries, list) or not boundaries:
        findings.append(finding("E_ARCH_REVIEW_BOUNDARY", "/boundaries", "每个边界至少一个反例或明确无反对"))
    for index, item in enumerate(boundaries if isinstance(boundaries, list) else []):
        if not isinstance(item, dict) or not (item.get("counterexample") or item.get("no_objection_reason")):
            findings.append(finding("E_ARCH_REVIEW_BOUNDARY", f"/boundaries/{index}",
                                    "边界必须给反例或「无反对 + 理由」"))
    return findings


LINE_LIMIT = 400


def valid_baseline_row(row: Any) -> bool:
    return (isinstance(row, dict) and set(row) - {"due", "approval"} == {"owner", "lines"}
            and isinstance(row["owner"], str) and bool(row["owner"].strip())
            and type(row["lines"]) is int and row["lines"] > LINE_LIMIT)


class HeadroomError(ValueError):
    def __init__(self, detail: str, *, fix: str) -> None:
        self.fix = fix
        super().__init__(f"{detail}; fix: {fix}")


LineLimitError = HeadroomError


def resolve_line_limit(section: Mapping[str, Any], *, non_exempt_max: int = 0) -> int:
    """Resolve the line limit; the stock floor applies only to an explicit setting."""
    if not isinstance(section, Mapping) or set(section) - {"line_limit"}:
        raise LineLimitError("arch must be an object with only the optional line_limit key",
                             fix=f'in .codist/agents.json use "arch": {{"line_limit": {LINE_LIMIT}}}, or omit arch')
    if "line_limit" not in section:
        return LINE_LIMIT
    limit = section["line_limit"]
    minimum = max(1, non_exempt_max)
    if type(limit) is not int or limit < minimum:
        raise LineLimitError(f"arch.line_limit must be an integer >= {minimum}",
                             fix=f"set arch.line_limit to {minimum} or more in .codist/agents.json, or omit it")
    return limit


def check_ratchet(
    entries: list[dict[str, Any]],
    measured: dict[str, int],
    current_rev: int,
    *,
    closed_milestones: Collection[str] = (),
    today: date | None = None,
    legacy_identities: Collection[debt_due.LegacyDueIdentity] | None = None,
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for entry in entries:
        path = entry.get("path") if isinstance(entry, dict) else None
        lines = entry.get("lines") if isinstance(entry, dict) else None
        if not isinstance(path, str) or type(lines) is not int:
            findings.append(finding("E_ARCH_RATCHET", "/ratchet", "棘轮条目必须写 path 与 lines"))
            continue
        if "due" in entry:
            due, err = debt_due.parse_due(
                entry["due"],
                path=f"/ratchet/{path}/due",
                identity=debt_due.entry_identity("ratchet", entry, path_key=path),
                legacy_identities=legacy_identities,
            )
            if err is not None:
                code = "E_DEBT_DUE_BINDS_REV" if err["code"] == "E_DEBT_DUE_BINDS_REV" else "E_ARCH_RATCHET"
                findings.append(finding(code, f"/ratchet/{path}/due", err["message"]))
            elif due is not None and debt_due.is_overdue(due, closed_milestones, today, current_rev=current_rev):
                findings.append(finding(
                    "E_ARCH_RATCHET",
                    f"/ratchet/{path}/due",
                    f"{path} 的规模例外 {debt_due.overdue_label(due, closed_milestones, today)}",
                ))
        actual = measured.get(path, 0)
        if actual > lines:
            approval = entry.get("approval")
            if (isinstance(approval, dict) and type(approval.get("lines")) is int
                    and approval["lines"] >= actual and isinstance(approval.get("capability_ref"), str)
                    and approval["capability_ref"].strip()):
                findings.append({"code": "W_ARCH_RATCHET_APPROVED", "severity": "warn", "path": f"/ratchet/{path}",
                                 "message": f"{path} 从 {lines} 增到 {actual}，审批上限 {approval['lines']}。复核审批依据与行数上限"})
            else:
                findings.append(finding("E_ARCH_RATCHET_GROWTH", f"/ratchet/{path}",
                                        f"{path} 从 {lines} 增到 {actual}，无足额增长审批"))
    return findings
