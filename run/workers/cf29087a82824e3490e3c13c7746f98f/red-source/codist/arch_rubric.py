"""ARCH 题面与证据下限：只消费调用方已读入的报告与历史清单。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from . import review_schema


ReportSource = tuple[str, str]
LENS_PATH = "/rubric/lenses/arch"
LENS_PROBLEM = "E_RUBRIC_ARCH_LENS"
FUNDAMENTAL_CODE = "E_RUBRIC_ARCH_FUNDAMENTAL"

#: ARCH 双线闭集（REQ-134）。
ARCH_LINES: tuple[str, ...] = ("macro", "micro")
#: 每条线必须逐条判的固定关注点。
ARCH_LINE_FOCUS: dict[str, tuple[str, ...]] = {
    "macro": ("technology", "build_buy", "structure"),
    "micro": ("components", "layers", "lifecycle", "dependencies"),
}


@dataclass(frozen=True)
class Trigger:
    code: str
    message: str
    fields: tuple[str, ...]
    severities: tuple[str, ...] = ("P1",)


@dataclass(frozen=True)
class Guard:
    line: str
    fields: tuple[str, ...]
    triggers: tuple[Trigger, ...]


GUARDS = {
    "entry_smoke": Guard("macro", ("real_entry_e2e", "offline_external_isolation"), (
        Trigger("E_RUBRIC_ARCH_SMOKE", "缺真实入口到本地存储的自动冒烟或离线窄隔离", ()),
    )),
    "startup_config": Guard("micro", ("centralized", "startup_validated"), (
        Trigger("E_RUBRIC_ARCH_CONFIG", "可变参数未收敛到类型化配置，或缺启动校验", ()),
    )),
    "narrow_design": Guard("micro", ("narrow_flat", "responsibility_sliced", "io_separated", "speculative_framework"), (
        Trigger("E_RUBRIC_ARCH_NARROW", "接口未窄口平铺、职责/IO 未分离，或无变化先造框架", ()),
    )),
    "simple_stack": Guard("macro", ("overlapping_libraries", "unneeded_reimplementation", "unneeded_distributed_components"), (
        Trigger("E_RUBRIC_ARCH_OVERLAP", "同一职责并存两套重叠库", ("overlapping_libraries",)),
        Trigger("E_RUBRIC_ARCH_REINVENT", "标准库或主流库二十行内可解却自研", ("unneeded_reimplementation",)),
        Trigger("E_RUBRIC_ARCH_DISTRIBUTED", "单机低并发却无必要地引入分布式锁、队列或微服务", ("unneeded_distributed_components",)),
    )),
    "shared_writes": Guard("micro", ("concurrent_shared_writes", "protected"), (
        Trigger("E_RUBRIC_ARCH_SHARED_WRITE", "共享并发写缺必要事务、锁或 CAS", (), ("P0", "P1")),
    )),
}


def _object(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _proofs(evidence: Any) -> set[tuple[str, str, str]]:
    if not isinstance(evidence, list):
        return set()
    proofs = set()
    for item in evidence:
        if not isinstance(item, Mapping) or not _text(item.get("observation")):
            continue
        if any(key in item and not _text(item[key]) for key in ("module", "design_point")):
            continue
        module = item.get("module", "").strip()
        design_point = item.get("design_point", "").strip()
        observation = item["observation"].strip()
        if (module or design_point) and observation not in (module, design_point):
            proofs.add((module, design_point, observation))
    return proofs


def _has_lens_evidence(value: Any) -> bool:
    return _text(value) or isinstance(value, list) and any(_text(item) for item in value)


def _violations(key: str, guard: Guard, answer: Mapping[str, Any]) -> tuple[Trigger, ...]:
    if key == "shared_writes":
        return guard.triggers if answer["concurrent_shared_writes"] and not answer["protected"] else ()
    if key == "simple_stack":
        return tuple(trigger for trigger in guard.triggers if any(answer[field] for field in trigger.fields))
    if any(answer[field] != (field != "speculative_framework") for field in guard.fields):
        return guard.triggers
    return ()


def history(manifest: Any, source: ReportSource | None) -> bool:
    """只有可信清单中的仓库相对路径和同次读取的原字节 SHA-256 全等才不追溯。"""
    value = _object(manifest)
    if source is None or value.get("schema") != "codist/arch-history@1":
        return False
    for field in ("entries", "pre_gate_entries"):
        entries = value.get(field)
        if isinstance(entries, list) and any(
            (_object(entry).get("path"), _object(entry).get("sha256")) == source for entry in entries
        ):
            return True
    return False


class ArchRubric:
    """解析五条结构化事实，输出判据问题与有证据的建议 findings；不做放行判决。"""

    def __init__(self, report: Any):
        self.report = _object(report)
        self.lenses = _object(_object(self.report.get("rubric")).get("lenses"))
        findings = self.report.get("findings")
        self.findings = [_object(item) for item in findings] if isinstance(findings, list) else []

    def assess(self, inactive_statuses: frozenset[str], *, line: str | None = None) -> tuple[dict, list, list]:
        if self.report.get("type") != "arch":
            return {}, [], []
        problems = []
        arch = _object(self.lenses.get("arch"))
        for lens in ("arch", "biz", "break"):
            section = _object(self.lenses.get(lens))
            if not section or lens != "arch" and not _has_lens_evidence(section.get("evidence")):
                problems.append((LENS_PROBLEM, f"/rubric/lenses/{lens}", "新 ARCH 报告必须结构化作答三栏并提供证据，不能留空"))
        guards = _object(arch.get("guards"))
        for index, item in enumerate(self.findings):
            proofs = _proofs(item.get("evidence"))
            if item.get("severity") == "P1" and not proofs:
                problems.append(("E_FIELD_MISSING", f"/findings/{index}/evidence", "P1 必须带模块或设计点及观察证据"))
            if item.get("action") == "add-abstraction" and (item.get("basis") != "observed" or not proofs):
                problems.append((LENS_PROBLEM, f"/findings/{index}/basis", "仅凭假设不得要求新增抽象层"))
        if not arch:
            return {}, problems, []
        answered, findings = {}, []
        for key, guard in GUARDS.items():
            if line is not None and guard.line != line:
                continue
            path = f"{LENS_PATH}/guards/{key}"
            answer = _object(guards.get(key))
            if any(type(answer.get(field)) is not bool for field in guard.fields):
                problems.append((LENS_PROBLEM, path, f"{guard.line} 必须逐项填写布尔事实：{', '.join(guard.fields)}"))
                continue
            evidence = answer.get("evidence")
            proofs = _proofs(evidence)
            if not proofs:
                problems.append((LENS_PROBLEM, f"{path}/evidence", "护城河作答必须带模块或设计点及观察证据"))
                continue
            answered[key] = {field: answer[field] for field in guard.fields}
            for trigger in _violations(key, guard, answer):
                matches = [item["severity"] for item in self.findings if item.get("code") == trigger.code
                           and item.get("severity") in trigger.severities
                           and str(item.get("status")) not in inactive_statuses and proofs & _proofs(item.get("evidence"))]
                if not matches:
                    problems.append((LENS_PROBLEM, path, f"{trigger.code} 必须有未关闭、未自报豁免且引用同一观察的 {'/'.join(trigger.severities)} finding"))
                findings.append((trigger, path, min(matches, default="P1"), evidence))
        return answered, problems, findings


def check_line(
    report: Any, line: str, findings_list: list[dict[str, str]], finding, check_evidence,
) -> str | None:
    """单线判定（macro/micro 各自独立入口）：在、结论合法、关注点逐条、证据可解析。"""
    coverage = _object(report).get("coverage")
    lines = coverage.get("lines") if isinstance(coverage, Mapping) else None
    value = lines.get(line) if isinstance(lines, Mapping) else None
    path = f"/coverage/lines/{line}"
    if not isinstance(value, Mapping):
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", path,
            f"ARCH 双线缺 {line} 线：coverage.lines 必须同时有 macro 与 micro，"
            "双线独立判、缺一不得出结论（AC-159/c1）",
        ))
        return None
    conclusion = value.get("conclusion")
    if conclusion not in review_schema.CONCLUSIONS:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", f"{path}/conclusion",
            f"{line} 线的 conclusion={conclusion!r}：只能是 "
            f"{review_schema.CONCLUSIONS}",
        ))
    focus = value.get("focus")
    focus_items = (
        [item for item in focus if isinstance(item, str)] if isinstance(focus, list) else []
    )
    missing_focus = [item for item in ARCH_LINE_FOCUS[line] if item not in focus_items]
    if missing_focus:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_LINE_MISSING", f"{path}/focus",
            f"{line} 线没逐条判固定关注点 {missing_focus}（该线关注 "
            f"{ARCH_LINE_FOCUS[line]}）：只判一侧不算双线",
        ))
    check_evidence(findings_list, f"{path}/evidence", value.get("evidence"))
    return conclusion if isinstance(conclusion, str) else None


def check_fundamental(
    report: Any, findings_list: list[dict[str, str]], finding,
) -> bool:
    """fundamental：必须 fail + P0 + fundamental:true + operator 决策，禁止 P2 债。"""
    rubric = ArchRubric(report)
    value = rubric.report
    fundamental = _object(value.get("rubric")).get("fundamental")
    flagged = [
        item for item in rubric.findings
        if item.get("fundamental") is True or item.get("code") == FUNDAMENTAL_CODE
    ]
    if not fundamental and not flagged:
        return False
    path = "/rubric/fundamental"
    if value.get("conclusion") != "fail":
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", path,
            f"架构根本性不成立必须 conclusion=fail，实际 {value.get('conclusion')!r}："
            "禁止把 fundamental 做成 pass-with-notes 或 P2 债；只能 operator 决策"
            "（AC-159/c4）",
        ))
        return True
    downgraded = [item for item in flagged if item.get("severity") != "P0"]
    if not flagged or downgraded:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/findings",
            "fundamental 必须有一条 severity=P0 且 fundamental:true 的 finding："
            "降成 P2/P3 债就是绕开「只能 operator 决策」的出口",
        ))
    # ``fundamental:true`` 是合同的一项，不能靠固定码蒙混：码对了但布尔缺/false 也拒。
    unmarked = [item for item in flagged if item.get("fundamental") is not True]
    if unmarked:
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/findings",
            "fundamental finding 必须显式写 ``fundamental: true``"
            "（缺字段或 false 都不成立）：四项强制合同缺一不可（AC-159/c4）",
        ))
    decision = _object(value.get("rubric")).get("operator_decision")
    if not isinstance(decision, str) or not decision.strip():
        findings_list.append(finding(
            "E_RUBRIC_ARCH_FUNDAMENTAL_DOWNGRADED", "/rubric/operator_decision",
            "fundamental 只能由 operator 决策：补 rubric.operator_decision"
            "（谁、依据、结论），评审者不能自行降级或放行",
        ))
    return True
