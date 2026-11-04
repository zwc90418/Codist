"""图纸的架构检查：层 / 模块 / 上限 / 触发器声明 / authority / 接线。

契约见 ``reqdiscuss/codist/DRAWING.draft.md`` §3.1、§5、§6、§8.5–8.6。
"""

from __future__ import annotations

from typing import Any

from .drawing_schema import (
    add,
    arch_of,
    e2e_ok,
    is_bool,
    is_dict,
    is_int,
    is_list,
    is_str,
    items,
    nonempty,
    strings,
    tasks_of,
)

DECL_TRIGGERS = {
    "persistence": "idempotency",
    "concurrency": "concurrency",
    "time": "time",
    "config": "config",
    "state": "states",
    "output": "determinism",
    "typing": "new_types",
    "errors": "error_taxonomy",
    "retire": "retire",
    "contract": "contracts",
}
_SIMPLE_DECLS = {
    "idempotency": (("key", is_list), ("unique", is_list), ("transaction", is_str)),
    "concurrency": (("invariants", is_list), ("strategy", is_str), ("lock_scope", is_str)),
    "time": (("clock", is_str), ("tz", is_str), ("snapshot", is_str)),
    "determinism": (("sort_keys", is_bool), ("clock", is_str), ("input_hash", is_str)),
}
_LIST_DECLS = {
    "config": ("name", "source", "default", "runtime"),
    "states": ("from", "to", "authority"),
    "new_types": ("name", "kind"),
    "retire": ("path", "deadline_event"),
    "contracts": ("name", "version", "breaking"),
}
ERROR_CLASSES = frozenset({"input", "conflict", "not_found", "business_reject", "system", "retryable"})


def check_architecture(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """层 / 模块 / 上限 / 触发器声明 / authority 唯一性。"""
    arch = arch_of(block)
    _check_ceilings(arch.get("ceilings"), findings)
    layers = {item.get("id") for item in items(arch.get("layers")) if is_str(item.get("id"))}
    for position, module in enumerate(items(arch.get("modules"))):
        if module.get("layer") not in layers:
            add(
                findings,
                "E_ARCH_REF_UNKNOWN",
                f"/architecture/modules/{position}/layer",
                f"模块 {module.get('id')} 的 layer={module.get('layer')} 未在 layers 声明",
            )
    tasks = tasks_of(block)
    _check_declarations(tasks, findings)
    _check_authority_duplicates(tasks, findings)


def _check_ceilings(value: Any, findings: list[dict[str, str]]) -> None:
    ceilings = value if is_dict(value) else {}
    for key in ("file_lines", "type_members", "method_lines"):
        number = ceilings.get(key)
        if not is_int(number) or number < 1:
            add(
                findings,
                "E_CEILING_INVALID",
                f"/architecture/ceilings/{key}",
                f"{key} 必须是正整数（缺失或 ≤0 都不行）",
            )


def _decl_ok(key: str, value: Any) -> bool:
    if key == "error_taxonomy":
        return is_list(value) and bool(value) and all(is_str(x) and x in ERROR_CLASSES for x in value)
    fields = _SIMPLE_DECLS.get(key)
    if fields is not None:
        return is_dict(value) and all(name in value and check(value[name]) for name, check in fields)
    spec = _LIST_DECLS.get(key)
    if spec is None:
        return False
    return (
        is_list(value)
        and bool(value)
        and all(is_dict(item) and all(name in item for name in spec) for item in value)
    )


def _check_declarations(tasks: list[dict[str, Any]], findings: list[dict[str, str]]) -> None:
    for position, task in enumerate(tasks):
        path = f"/tasks/{position}/declarations"
        declarations = task.get("declarations") if is_dict(task.get("declarations")) else {}
        for touch in strings(task.get("touches")):
            key = DECL_TRIGGERS.get(touch)
            if key is None:
                continue
            value = declarations.get(key)
            if value is None:
                add(
                    findings,
                    "E_ARCH_DECL_MISSING",
                    f"{path}/{key}",
                    f"touches 含 {touch}，但缺少 {key} 声明",
                )
            elif is_dict(value) and value.get("status") == "na":
                if not nonempty(value.get("reason")):
                    add(
                        findings,
                        "E_ARCH_DECL_NA_NO_REASON",
                        f"{path}/{key}/reason",
                        f'{key} 写 {{"status":"na"}} 时必须补 reason',
                    )
            elif not _decl_ok(key, value):
                add(
                    findings,
                    "E_ARCH_DECL_MISSING",
                    f"{path}/{key}",
                    f"{key} 形状不对，按 §5 的表补全字段",
                )
        authorities = declarations.get("authority_of")
        complete = (
            is_list(authorities)
            and bool(authorities)
            and all(nonempty(authority) for authority in authorities)
        )
        if task.get("kind") in {"build", "fix", "repair", "fix-only"} and not complete:
            add(
                findings,
                "E_AUTHORITY_EMPTY",
                f"{path}/authority_of",
                "build/fix/repair 任务必须声明至少 1 个 authority_of",
            )


def _authorities(tasks: list[dict[str, Any]]) -> list[tuple[str, int]]:
    result: list[tuple[str, int]] = []
    for position, task in enumerate(tasks):
        declarations = task.get("declarations")
        values = declarations.get("authority_of") if is_dict(declarations) else None
        result.extend((value, position) for value in strings(values) if value)
    return result


def _check_authority_duplicates(
    tasks: list[dict[str, Any]], findings: list[dict[str, str]]
) -> None:
    seen: dict[str, int] = {}
    for authority, position in _authorities(tasks):
        if authority in seen:
            add(
                findings,
                "E_AUTHORITY_DUPLICATE",
                f"/tasks/{position}/declarations/authority_of",
                f"{authority} 已被 /tasks/{seen[authority]} 声明；一项能力只能有一个属主",
            )
        else:
            seen[authority] = position


def check_wiring(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """接线：节点可解析、正负例齐全、authority 被消费、层依赖不越界。"""
    arch = arch_of(block)
    entrypoints = items(arch.get("entrypoints"))
    wiring = items(arch.get("wiring"))
    for position, entrypoint in enumerate(entrypoints):
        if not e2e_ok(entrypoint.get("e2e")):
            add(
                findings,
                "E_ENTRYPOINT_NO_E2E",
                f"/architecture/entrypoints/{position}/e2e",
                "每个入口必须有 e2e{cmd,expect_exit}",
            )
    authorities = _authorities(tasks_of(block))
    valid = {f"entrypoint:{entrypoint.get('id')}" for entrypoint in entrypoints} | {
        authority for authority, _ in authorities
    }
    modules = {item.get("id"): item for item in items(arch.get("modules")) if is_str(item.get("id"))}
    layers = {item.get("id"): item for item in items(arch.get("layers")) if is_str(item.get("id"))}
    forbidden = {
        (item.get("from"), item.get("to"))
        for item in items(arch.get("forbidden_edges"))
        if is_str(item.get("from")) and is_str(item.get("to"))
    }
    to_nodes: set[str] = set()
    for position, edge in enumerate(wiring):
        for side in ("from", "to"):
            node = edge.get(side)
            if not is_str(node) or node not in valid:
                add(
                    findings,
                    "E_WIRING_DANGLING",
                    f"/architecture/wiring/{position}/{side}",
                    f"{side}={node} 解析不到 entrypoint:EP-xx 或 模块id#符号",
                )
        if not e2e_ok(edge.get("e2e")):
            add(
                findings,
                "E_WIRING_NO_E2E",
                f"/architecture/wiring/{position}/e2e",
                "每条 wiring 必须有 e2e{cmd,expect_exit}",
            )
        if not e2e_ok(edge.get("negative")):
            add(
                findings,
                "E_WIRING_NO_NEGATIVE",
                f"/architecture/wiring/{position}/negative",
                "每条 wiring 必须有 negative{cmd,expect_exit}",
            )
        if is_str(edge.get("to")):
            to_nodes.add(edge["to"])
        _check_layer_edge(edge, position, modules, layers, forbidden, findings)
    for authority, position in authorities:
        if authority not in to_nodes:
            add(
                findings,
                "E_ORPHAN_AUTHORITY",
                f"/tasks/{position}/declarations/authority_of",
                f"{authority} 没有任何 wiring 的 to 引用",
            )


def _module_of(node: Any, modules: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    if not is_str(node) or "#" not in node:
        return None
    return modules.get(node.split("#", 1)[0])


def _check_layer_edge(
    edge: dict[str, Any],
    position: int,
    modules: dict[str, dict[str, Any]],
    layers: dict[str, dict[str, Any]],
    forbidden: set[tuple[Any, Any]],
    findings: list[dict[str, str]],
) -> None:
    source = _module_of(edge.get("from"), modules)
    target = _module_of(edge.get("to"), modules)
    if source is None or target is None:
        return
    from_layer = source.get("layer")
    to_layer = target.get("layer")
    if from_layer not in layers or to_layer not in layers:
        return
    rules = layers[from_layer]
    may = strings(rules.get("may_depend_on"))
    must_not = strings(rules.get("must_not_depend_on"))
    source_id = source.get("id")
    target_id = target.get("id")
    if (
        to_layer in must_not
        or (to_layer != from_layer and to_layer not in may)
        or (from_layer, to_layer) in forbidden
        or (source_id, target_id) in forbidden
    ):
        add(
            findings,
            "E_LAYER_VIOLATION",
            f"/architecture/wiring/{position}/to",
            f"{from_layer} 不得依赖 {to_layer}：违反 may_depend_on / must_not_depend_on / forbidden_edges",
        )
