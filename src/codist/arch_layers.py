"""层集合由项目在 ARCH 内声明（REQ-94，取代 REQ-85 的六层闭集）。

``@3`` 起，``layers`` 是对象数组：每层给 ``id`` / ``role`` / ``definition`` /
``depends_on`` / ``rejects``（至少一条"会被它拒绝"的反例）。检查器只读**声明集合**，
不再拿 :data:`codist.arch_model.LAYERS` 当门；模块的 ``layer`` 必须落在声明集合里。

``@1``/``@2`` 只读兼容：老块只有 ``layers[].id``，按历史六层闭集判（不追溯判红）。
codist 自己仍声明六层（``arch_model.LAYERS`` 就是它的声明），不借这条给自己加层。
"""

from __future__ import annotations

from typing import Any

from .arch_model import LAYERS
from .arch_schema import (
    LAYER_KEYS,
    LAYER_REQUIRED_ROLES,
    LAYER_ROLES,
    DECLARED_SCHEMAS,
    finding,
)


def declared_layers(block: dict[str, Any]) -> set[str]:
    """块里声明的层 id 集合（不看 schema；形状非法时尽力收集）。"""
    return {
        item.get("id")
        for item in block.get("layers") or []
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }


def is_declared_schema(block: dict[str, Any]) -> bool:
    """是否按项目声明的层集合判。"""
    return block.get("schema") in DECLARED_SCHEMAS


def check(block: dict[str, Any]) -> list[dict[str, str]]:
    declared = declared_layers(block)
    if is_declared_schema(block):
        findings = _check_declarations(block, declared)
    else:
        findings = []
        unknown = declared - LAYERS
        if unknown:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", "/layers", f"未知层：{sorted(unknown)}"))
    findings.extend(_check_modules(block, declared))
    findings.extend(_check_violations(block))
    return findings


def _check_declarations(
    block: dict[str, Any], declared: set[str]
) -> list[dict[str, str]]:
    """``@3`` 的层声明：形状、角色覆盖、依赖规则与反例。"""
    findings: list[dict[str, str]] = []
    rows = block.get("layers")
    if not isinstance(rows, list) or not rows:
        return [finding("E_ARCH_LAYER_DEFINITION", "/layers",
                        "layers 必须是非空数组：每层给定义与依赖规则")]
    seen: dict[str, int] = {}
    roles: set[str] = set()
    for index, layer in enumerate(rows):
        path = f"/layers/{index}"
        if not isinstance(layer, dict):
            findings.append(finding("E_ARCH_LAYER_DEFINITION", path, "层必须是对象"))
            continue
        extra = sorted(set(layer) - LAYER_KEYS)
        if extra:
            findings.append(finding(
                "E_ARCH_LAYER_DEFINITION", path,
                f"@3 的层只允许 {sorted(LAYER_KEYS)}，多了 {extra}",
            ))
        layer_id = layer.get("id")
        if not isinstance(layer_id, str) or not layer_id.strip():
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/id", "层缺 id"))
        elif layer_id in seen:
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/id",
                                    f"层 {layer_id} 重复（第 {seen[layer_id]} 项已声明）"))
        else:
            seen[layer_id] = index
        role = layer.get("role")
        if not isinstance(role, str) or role not in LAYER_ROLES:
            findings.append(finding(
                "E_ARCH_LAYER_ROLE", f"{path}/role",
                f'role 必须是 {sorted(LAYER_ROLES)} 之一；实际 {role!r}',
            ))
        else:
            roles.add(role)
        definition = layer.get("definition")
        if not isinstance(definition, str) or not definition.strip():
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/definition",
                                    "每层都要写 definition：这一层放什么、不放什么"))
        depends = layer.get("depends_on")
        if not isinstance(depends, list):
            findings.append(finding("E_ARCH_LAYER_DEFINITION", f"{path}/depends_on",
                                    "depends_on 必须是数组（可以为空）"))
        else:
            for target in depends:
                if not isinstance(target, str) or target not in declared:
                    findings.append(finding(
                        "E_ARCH_LAYER_DEFINITION", f"{path}/depends_on",
                        f"depends_on 只能引用已声明的层；{target!r} 不在 {sorted(declared)} 里",
                    ))
        rejects = layer.get("rejects")
        if not isinstance(rejects, list) or not rejects or any(
            not isinstance(item, str) or not item.strip() for item in rejects
        ):
            findings.append(finding(
                "E_ARCH_LAYER_DEFINITION", f"{path}/rejects",
                "每层都要有至少一条 rejects 反例：什么样的模块会被这一层拒绝",
            ))
    for role in LAYER_REQUIRED_ROLES:
        if role not in roles:
            findings.append(finding(
                "E_ARCH_LAYER_ROLE", "/layers",
                f"层集合缺 role={role} 的层：至少要覆盖领域层与交付层",
            ))
    return findings


def _check_modules(block: dict[str, Any], declared: set[str]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    seen: set[str] = set()
    for index, module in enumerate(block.get("modules") or []):
        if not isinstance(module, dict):
            continue
        name = module.get("id")
        if not isinstance(name, str):
            continue
        if name in seen:
            findings.append(finding("E_ARCH_MODULE_DUPLICATE", f"/modules/{index}/id",
                                    f"{name} 重复"))
        seen.add(name)
        if not isinstance(module.get("layer"), str) or module["layer"] not in declared:
            findings.append(finding("E_ARCH_LAYER_UNKNOWN", f"/modules/{index}/layer",
                                    f"{name} 的层 {module.get('layer')!r} 没有声明"))
    return findings


def _check_violations(block: dict[str, Any]) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    for index, violation in enumerate(block.get("violations") or []):
        if not isinstance(violation, dict):
            findings.append(finding("E_ARCH_VIOLATION", f"/violations/{index}", "违反项必须是对象"))
            continue
        for key in ("module", "owner", "due"):
            if not violation.get(key):
                findings.append(finding("E_ARCH_VIOLATION", f"/violations/{index}/{key}",
                                        f"违反项缺 {key}"))
    return findings
