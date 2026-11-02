"""层闭包、允许清单与检查器上下文（REQ-85）。"""

from __future__ import annotations

from typing import Any

from .arch_model import LAYERS
from .arch_schema import finding


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    declared = {item.get("id") for item in block.get("layers") or [] if isinstance(item, dict)}
    if not declared <= LAYERS:
        findings.append(finding("E_ARCH_LAYER_UNKNOWN", "/layers", f"未知层：{sorted(declared - LAYERS)}"))
    seen: set[str] = set()
    for index, module in enumerate(block.get("modules") or []):
        if not isinstance(module, dict):
            continue
        name = module.get("id")
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", f"/modules/{index}/id", f"{name} 重复"))
        seen.add(name)
        if module.get("layer") not in declared:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", f"/modules/{index}/layer",
                                    f"{name} 的层没有声明"))
    for index, violation in enumerate(block.get("violations") or []):
        if not isinstance(violation, dict):
            findings.append(finding("E_ARCH_VIOLATION", f"/violations/{index}", "违反项必须是对象"))
            continue
        for key in ("module", "owner", "due"):
            if not violation.get(key):
                findings.append(finding("E_ARCH_VIOLATION", f"/violations/{index}/{key}",
                                        f"违反项缺 {key}"))
    return findings
