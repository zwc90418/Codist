"""ARCH @4 字段形状；不读文件和系统时钟。"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

MODULE_STATUSES = ("existing", "planned")
EVIDENCE_KINDS = ("code", "migration", "dependency", "artifact")
MIGRATION_PHASES = ("A4", "A5", "B2", "B3", "B5", "M3")


def finding(code: str, path: str, message: str) -> dict[str, str]:
    return {"code": code, "severity": "block", "path": path, "message": message}


def _rows(block: dict[str, Any], key: str) -> list[Any]:
    value = block.get(key)
    return value if isinstance(value, list) else []


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _strings(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(_text(item) for item in value)


def _deadline(value: Any) -> tuple[str, int] | None:
    if not isinstance(value, str):
        return None
    try:
        if re.fullmatch(r"M[0-9]+", value):
            return "milestone", int(value[1:])
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return "date", date.fromisoformat(value).toordinal()
    except ValueError:
        pass
    return None


def _check_mode(block: dict[str, Any]) -> list[dict[str, str]]:
    mode = block.get("mode")
    if mode not in ("standard", "minimal"):
        return [finding("E_ARCH_MODE", "/mode", "mode 必须是 standard 或 minimal")]
    if mode == "standard":
        return []
    findings = []
    if len(_rows(block, "components")) > 3:
        findings.append(finding("E_ARCH_MINIMAL_LIMIT", "/components", "minimal 最多允许三个组件"))
    waiver = block.get("minimal_waiver")
    if not isinstance(waiver, dict):
        return findings + [finding("E_ARCH_MINIMAL_WAIVER", "/minimal_waiver", "minimal 必须声明豁免")]
    if not _text(waiver.get("reason")):
        findings.append(finding("E_ARCH_MINIMAL_WAIVER", "/minimal_waiver/reason", "必须填写豁免理由"))
    if type(waiver.get("deployments")) is not int or waiver["deployments"] != 1:
        findings.append(finding("E_ARCH_MINIMAL_LIMIT", "/minimal_waiver/deployments", "minimal 只允许单部署"))
    if waiver.get("concurrency") is not False:
        findings.append(finding("E_ARCH_MINIMAL_LIMIT", "/minimal_waiver/concurrency", "minimal 不允许并发"))
    return findings


def check_v4(block: dict[str, Any]) -> list[dict[str, str]]:
    findings = _check_mode(block)
    for index, component in enumerate(_rows(block, "components")):
        if not isinstance(component, dict) or not _strings(component.get("rejects")):
            findings.append(finding("E_ARCH_BOUNDARY_MISSING", f"/components/{index}/rejects",
                                    "每个组件必须写至少一条边界反例"))
    for index, module in enumerate(_rows(block, "modules")):
        status = module.get("status") if isinstance(module, dict) else None
        if status not in MODULE_STATUSES:
            findings.append(finding("E_ARCH_MODULE_STATUS", f"/modules/{index}/status",
                                    "status 必须是 existing 或 planned"))
    for index, driver in enumerate(_rows(block, "drivers")):
        if not isinstance(driver, dict) or not isinstance(driver.get("calibrated"), bool):
            findings.append(finding("E_ARCH_DRIVER", f"/drivers/{index}/calibrated",
                                    "calibrated 必须是布尔值"))
    for key in ("current_state", "violations"):
        if key in block and not isinstance(block[key], list):
            findings.append(finding("E_ARCH_TYPE", f"/{key}", f"{key} 必须是数组"))
    if not _rows(block, "current_state"):
        findings.append(finding("E_ARCH_EVIDENCE_MISSING", "/current_state", "必须声明至少一条现状断言"))
    for index, claim in enumerate(_rows(block, "current_state")):
        if not isinstance(claim, dict):
            continue
        for offset, evidence in enumerate(_rows(claim, "evidence")):
            kind = evidence.get("kind") if isinstance(evidence, dict) else None
            path = f"/current_state/{index}/evidence/{offset}/kind"
            if kind in ("plan", "docs"):
                findings.append(finding("E_ARCH_PLAN_ONLY_CLAIM", path, "计划或设计文档不是现状证据"))
            elif kind not in EVIDENCE_KINDS:
                findings.append(finding("E_ARCH_EVIDENCE_KIND", path, "现状证据必须声明合法 kind"))
    return findings + _check_transition(block)


def _check_transition(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for key, code in (("target_state", "E_ARCH_TARGET_MISSING"), ("gaps", "E_ARCH_GAP_MISSING"),
                      ("migrations", "E_ARCH_MIGRATION_STEP")):
        if not _rows(block, key):
            findings.append(finding(code, f"/{key}", f"{key} 必须是非空数组"))
    for index, target in enumerate(_rows(block, "target_state")):
        if (not isinstance(target, dict) or set(target) != {"id", "statement", "modules", "req_refs"}
                or not all(_text(target[key]) for key in ("id", "statement"))
                or not all(_strings(target[key]) for key in ("modules", "req_refs"))):
            findings.append(finding("E_ARCH_TARGET_MISSING", f"/target_state/{index}",
                                    "目标必须写 id、statement、modules 与 req_refs"))
    for index, gap in enumerate(_rows(block, "gaps")):
        path = f"/gaps/{index}"
        if not isinstance(gap, dict):
            findings.append(finding("E_ARCH_GAP_INCOMPLETE", path, "差距必须是对象"))
            continue
        for key in ("id", "from", "to", "owner", "retire_at"):
            value = gap.get(key)
            valid = (_deadline(value) is not None or value in MIGRATION_PHASES
                     if key == "retire_at" else _text(value))
            if not valid:
                findings.append(finding("E_ARCH_GAP_INCOMPLETE", f"{path}/{key}", f"差距缺合法 {key}"))
    previous = None
    migrations = _rows(block, "migrations")
    phase_axis = any(isinstance(row, dict) and row.get("retire_at") in MIGRATION_PHASES[:-1]
                     for row in migrations)
    for index, row in enumerate(migrations):
        path = f"/migrations/{index}"
        if not isinstance(row, dict):
            findings.append(finding("E_ARCH_MIGRATION_STEP", path, "切片必须是对象"))
            continue
        for key in ("id", "owner", "step"):
            value = row.get(key)
            valid = type(value) is int and value == index + 1 if key == "step" else _text(value)
            if not valid:
                findings.append(finding("E_ARCH_MIGRATION_STEP", f"{path}/{key}",
                                        f"切片缺合法 {key}；step 从 1 连续编号"))
        value = row.get("retire_at")
        deadline = (("phase", MIGRATION_PHASES.index(value)) if value in MIGRATION_PHASES else None
                    ) if phase_axis else _deadline(value)
        if deadline is None or (previous and (deadline[0] != previous[0] or deadline[1] < previous[1])):
            findings.append(finding("E_ARCH_MIGRATION_ORDER", f"{path}/retire_at",
                                    "切片退役日期必须合法、同一时间轴且单调不减"))
        if deadline is not None:
            previous = deadline
    return findings
