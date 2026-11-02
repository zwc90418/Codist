"""ARCH 组件/层映射：42 模块到恰好一个组件与一个合法层（REQ-85）。"""

from __future__ import annotations

from typing import Any

from .arch_schema import finding

LAYERS = frozenset({"domain", "service", "io", "cli", "adapter", "agent"})


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    layers = {item.get("id") for item in block.get("layers") or [] if isinstance(item, dict)}
    unknown = layers - LAYERS
    if unknown:
        findings.append(finding("E_ARCH_LAYER_UNKNOWN", "/layers", f"未知层：{sorted(unknown)}"))
    components = {item.get("id") for item in block.get("components") or [] if isinstance(item, dict)}
    seen: dict[str, str] = {}
    for index, module in enumerate(block.get("modules") or []):
        if not isinstance(module, dict):
            findings.append(finding("E_ARCH_MODULE", f"/modules/{index}", "模块必须是对象"))
            continue
        name = module.get("id")
        component = module.get("component")
        layer = module.get("layer")
        if not isinstance(name, str) or not name:
            findings.append(finding("E_ARCH_MODULE", f"/modules/{index}/id", "模块缺 id"))
            continue
        if component not in components:
            findings.append(finding("E_ARCH_COMPONENT_UNKNOWN", f"/modules/{index}/component",
                                    f"{name} 的组件 {component!r} 不在 components 里"))
        if layer not in layers:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", f"/modules/{index}/layer",
                                    f"{name} 的层 {layer!r} 不在 layers 里"))
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", f"/modules/{index}/id",
                                    f"{name} 映射了两次"))
        seen[name] = str(component)
    return findings
