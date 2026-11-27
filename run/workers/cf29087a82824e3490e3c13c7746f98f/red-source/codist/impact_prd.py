"""PRD 侧影响候选：两版 REQ/AC 的确定性 diff 与 scope→模块/组件映射（REQ-107）。

本模块是 **domain 纯函数**：输入是两版机器块、已注册图纸的 scope 与
``模块 -> 组件`` 映射，输出候选集与 affected 下限。不读盘、不写账本。

映射口径：

- 变更的 REQ/AC 按 id 命中图纸的 ``scope.req_refs`` / ``scope.ac_refs``；
- 命中的图纸把它声明的模块全部放进候选集；
- 模块经 ARCH 的模块表映射到组件（映射不到的模块不猜组件）；
- 有变更但没有任何图纸命中时，``message`` 显式写「无图纸可映射」，不返回
  空数组冒充无影响。
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

SCHEMA = "codist/prd-candidates@1"
NO_MAPPING = "无图纸可映射"
NO_CHANGES = "两版 PRD 的 REQ/AC 无变化"

ID_FIELDS = {"requirements": "req_id", "acceptance": "ac_id"}
AFFECTED_KEYS = ("components", "modules", "milestones", "drawings")


def _items(block: Any, section: str) -> list[dict[str, Any]]:
    if not isinstance(block, Mapping):
        return []
    value = block.get(section)
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _index(block: Any, section: str) -> dict[str, dict[str, Any]]:
    key = ID_FIELDS[section]
    index: dict[str, dict[str, Any]] = {}
    for item in _items(block, section):
        identifier = item.get(key)
        if isinstance(identifier, str) and identifier:
            index[identifier] = item
    return index


def _section_diff(base: Any, head: Any, section: str) -> dict[str, Any]:
    key = ID_FIELDS[section]
    left, right = _index(base, section), _index(head, section)
    changed: list[dict[str, Any]] = []
    for identifier in sorted(set(left) & set(right)):
        fields = sorted(
            field
            for field in set(left[identifier]) | set(right[identifier])
            if left[identifier].get(field) != right[identifier].get(field)
        )
        if fields:
            changed.append({"id": identifier, "fields": fields})
    return {
        "added": sorted(set(right) - set(left)),
        "removed": sorted(set(left) - set(right)),
        "changed": changed,
        "id_field": key,
    }


def diff_blocks(base: Any, head: Any) -> dict[str, Any]:
    """REQ/AC 的增删改；每个列表按 id 排序，changed 带字段级差异。"""
    return {
        "requirements": _section_diff(base, head, "requirements"),
        "acceptance": _section_diff(base, head, "acceptance"),
    }


def changed_ids(diff: Mapping[str, Any]) -> tuple[set[str], set[str]]:
    """把 diff 摊成 ``(变更的 REQ id, 变更的 AC id)``。"""
    reqs: set[str] = set()
    acs: set[str] = set()
    for section, bucket in (("requirements", reqs), ("acceptance", acs)):
        value = diff.get(section) if isinstance(diff, Mapping) else None
        if not isinstance(value, Mapping):
            continue
        for key in ("added", "removed"):
            bucket.update(
                item for item in value.get(key) or [] if isinstance(item, str)
            )
        for item in value.get("changed") or []:
            if isinstance(item, Mapping) and isinstance(item.get("id"), str):
                bucket.add(item["id"])
    return reqs, acs


def candidates(
    diff: Mapping[str, Any],
    drawings: Sequence[Mapping[str, Any]],
    components: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """由 diff 与已注册图纸 scope 生成候选集；无映射时写显式文案。"""
    reqs, acs = changed_ids(diff)
    changed_any = bool(reqs or acs)
    mapped: list[str] = []
    modules: set[str] = set()
    for drawing in drawings:
        if not isinstance(drawing, Mapping):
            continue
        drawing_id = drawing.get("drawing_id")
        if not isinstance(drawing_id, str) or not drawing_id:
            continue
        scope = drawing.get("scope") if isinstance(drawing.get("scope"), dict) else {}
        req_scope = {item for item in scope.get("req_refs") or [] if isinstance(item, str)}
        ac_scope = {item for item in scope.get("ac_refs") or [] if isinstance(item, str)}
        if not (reqs & req_scope or acs & ac_scope):
            continue
        mapped.append(drawing_id)
        modules.update(
            item
            for item in drawing.get("modules") or []
            if isinstance(item, str) and item
        )

    component_map = components if isinstance(components, Mapping) else {}
    component_ids = sorted(
        {
            component_map[module]
            for module in modules
            if isinstance(component_map.get(module), str) and component_map[module]
        }
    )
    if not changed_any:
        message = NO_CHANGES
    elif not mapped:
        message = NO_MAPPING
    else:
        message = ""
    return {
        "schema": SCHEMA,
        "diff": diff,
        "changed": {
            "requirements": sorted(reqs),
            "acceptance": sorted(acs),
        },
        "drawings": sorted(set(mapped)),
        "modules": sorted(modules),
        "components": component_ids,
        "no_drawing_mapping": bool(changed_any and not mapped),
        "message": message,
    }


def affected_floor(document: Mapping[str, Any]) -> dict[str, list[str]]:
    """候选集对应的 affected 下限（里程碑不可由 PRD diff 推导，留空）。"""
    values = {}
    for key in AFFECTED_KEYS:
        raw = document.get(key) if isinstance(document, Mapping) else None
        values[key] = sorted(
            item
            for item in (raw or [])
            if isinstance(item, str) and item
        )
    return values


def floor_findings(
    record: Mapping[str, Any] | None, floor: Mapping[str, Any]
) -> list[dict[str, str]]:
    """影响记录的 affected 不得低于候选集；漏项逐项点名。"""
    if not any(floor.get(key) for key in ("components", "modules", "drawings")):
        return []
    if not isinstance(record, Mapping):
        return [
            {
                "code": "E_IMPACT_PRD_FLOOR",
                "severity": "block",
                "path": "/affected",
                "message": "缺影响面记录，无法证明 affected 不低于 PRD 候选集",
            }
        ]
    affected = record.get("affected") if isinstance(record.get("affected"), dict) else {}
    findings: list[dict[str, str]] = []
    for key in ("components", "modules", "drawings"):
        have = {item for item in affected.get(key) or [] if isinstance(item, str)}
        missing = sorted(set(floor.get(key) or []) - have)
        if missing:
            findings.append(
                {
                    "code": "E_IMPACT_PRD_FLOOR",
                    "severity": "block",
                    "path": f"/affected/{key}",
                    "message": (
                        f"PRD 候选集里的 {missing} 不在 affected.{key}："
                        "affected 只能加宽，不能低于候选集"
                    ),
                }
            )
    return findings


def module_components(modules: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """ARCH ``modules[]`` → ``{module_id: component_id}``；缺组件的不猜。"""
    mapping: dict[str, str] = {}
    for item in modules:
        if not isinstance(item, Mapping):
            continue
        module_id = item.get("id")
        component = item.get("component")
        if isinstance(module_id, str) and isinstance(component, str):
            mapping[module_id] = component
    return mapping
