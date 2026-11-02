"""ARCH 驱动：优先级、冲突裁决、预算告警与确定性（REQ-84）。"""

from __future__ import annotations

import json
from typing import Any

from .arch_schema import finding

FIELDS = ("id", "priority", "scenario", "budget")


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    drivers = block.get("drivers") or []
    if not isinstance(drivers, list):
        return [finding("E_ARCH_DRIVERS", "/drivers", "drivers 必须是数组")]
    if drivers and not isinstance(block.get("conflict_rule"), str):
        findings.append(finding("E_ARCH_CONFLICT_RULE", "/conflict_rule", "有驱动就必须写冲突裁决规则"))
    seen: dict[int, str] = {}
    for index, driver in enumerate(drivers):
        if not isinstance(driver, dict):
            findings.append(finding("E_ARCH_DRIVER", f"/drivers/{index}", "驱动必须是对象"))
            continue
        for key in FIELDS:
            if key not in driver:
                findings.append(finding("E_ARCH_DRIVER", f"/drivers/{index}/{key}", f"驱动缺 {key}"))
        priority = driver.get("priority")
        if isinstance(priority, int) and not isinstance(priority, bool):
            if priority in seen:
                findings.append(finding("E_ARCH_PRIORITY", f"/drivers/{index}/priority",
                                        f"优先级 {priority} 与 {seen[priority]} 重复"))
            seen[priority] = str(driver.get("id"))
        if isinstance(driver.get("budget"), str) and driver["budget"].strip():
            continue
        findings.append(finding("E_ARCH_BUDGET", f"/drivers/{index}/budget", "预算必须写成可测文本"))
    return findings


def stable_view(block: dict[str, Any], today: str) -> str:
    """同一输入（含注入时钟）两次输出逐字节相同；不读系统时钟。"""
    return json.dumps({"today": today, "drivers": block.get("drivers") or [],
                       "conflict_rule": block.get("conflict_rule", "")},
                      ensure_ascii=False, sort_keys=True, separators=(",", ":"))
