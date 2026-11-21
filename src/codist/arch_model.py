"""ARCH 组件/层映射：每个模块恰好一个组件与一个合法层（REQ-85 / REQ-94）。

``@3`` 起「合法层」= 该 ARCH **自己声明**的层集合（``arch_layers.declared_layers``），
不再拿本模块的 :data:`LAYERS` 常量当门。常量仍保留，它表示 **codist 自身**声明的
六层（REQ-94 的"codist 不借这条给自己加层"），只给无声明可读的历史块兜底。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .arch_schema import finding, warning

#: codist 自己声明的六层；历史块（``@1``/``@2``）没有角色/定义时的兜底闭集。
LAYERS = frozenset({"domain", "service", "io", "cli", "adapter", "agent"})


def _declared(block: dict[str, Any]) -> set[str]:
    declared = {
        item.get("id")
        for item in block.get("layers") or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    # 没有声明集合可读时才回落到 codist 的六层（历史块只读兼容）。
    return declared or set(LAYERS)


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    layers = _declared(block)
    components = {item["id"] for item in block.get("components") or []
                  if isinstance(item, dict) and isinstance(item.get("id"), str)}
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
        if not isinstance(component, str) or component not in components:
            findings.append(finding("E_ARCH_COMPONENT_UNKNOWN", f"/modules/{index}/component",
                                    f"{name} 的组件 {component!r} 不在 components 里"))
        if not isinstance(layer, str) or layer not in layers:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", f"/modules/{index}/layer",
                                    f"{name} 的层 {layer!r} 不在声明集合 {sorted(layers)} 里"))
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", f"/modules/{index}/id",
                                    f"{name} 映射了两次（组件 {seen[name]}）"))
        seen[name] = str(component)
    return findings


def check_completeness(
    block: dict[str, Any], root: str | Path, *, allow_planned_on_disk: bool = False
) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    try:
        files = {path.stem for path in (Path(root) / "src/codist").iterdir()
                 if path.suffix == ".py" and path.name != "__init__.py" and path.is_file()}
    except OSError:
        files = set()
    if not files:
        return [finding("E_ARCH_MODULE_UNREADABLE", "/modules", "src/codist 无可确认的 Python 模块")]
    targets = {name for row in block["target_state"] for name in row["modules"]}
    existing: set[str] = set()
    planned_in_target: set[str] = set()
    seen: set[str] = set()
    for index, module in enumerate(block["modules"]):
        if not isinstance(module, dict) or not isinstance(module.get("id"), str):
            continue
        name = module["id"]
        path = f"/modules/{index}/id"
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", path, f"{name} 重复映射"))
        seen.add(name)
        if module["status"] == "existing":
            existing.add(name)
            if name not in files:
                findings.append(finding("E_ARCH_MODULE_MISSING_FILE", path,
                                        f"没有 src/codist/{name}.py"))
        elif name not in targets:
            findings.append(finding("E_ARCH_MODULE_GHOST", path, f"{name} 未列入 target_state"))
        else:
            planned_in_target.add(name)
    for name in sorted(files - existing):
        if allow_planned_on_disk and name in planned_in_target:
            findings.append(warning(
                "W_ARCH_PLANNED_MATERIALIZED",
                "/modules",
                f"src/codist/{name}.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）",
            ))
        else:
            findings.append(finding("E_ARCH_MODULE_UNMAPPED", "/modules", f"src/codist/{name}.py 未映射为 existing"))
    return findings
