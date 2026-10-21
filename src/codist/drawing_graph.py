"""图纸的图与追溯检查：依赖、入口、可达、集成、PRD 引用与 scope 覆盖。

只读机器块；排序与短路由 ``drawing.validate_machine`` 负责。
契约见 ``reqdiscuss/codist/DRAWING.draft.md`` §3.3、§6、§8.3–8.4。
"""

from __future__ import annotations

from typing import Any

from .drawing_schema import (
    add,
    arch_of,
    e2e_ok,
    is_dict,
    is_list,
    is_str,
    items,
    run_ok,
    strings,
    tasks_of,
)


def _positions(tasks: list[dict[str, Any]]) -> dict[str, int]:
    positions: dict[str, int] = {}
    for index, task in enumerate(tasks):
        task_id = task.get("task_id")
        if is_str(task_id):
            positions.setdefault(task_id, index)
    return positions


def check_graph(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """依赖边：入口唯一、引用存在、无环、可达、集成任务收口。"""
    tasks = tasks_of(block)
    index: dict[str, dict[str, Any]] = {}
    for task in tasks:
        task_id = task.get("task_id")
        if is_str(task_id):
            index.setdefault(task_id, task)
    entry = block.get("entry")
    skipped = _check_entry(tasks, index, entry, findings)
    _check_dep_unknown(tasks, index, findings)
    _check_cycles(tasks, index, findings)
    if is_str(entry) and entry in index:
        _check_reach(tasks, index, entry, skipped, findings)
    _check_integration(tasks, block, findings)


def _check_entry(
    tasks: list[dict[str, Any]],
    index: dict[str, dict[str, Any]],
    entry: Any,
    findings: list[dict[str, str]],
) -> set[int]:
    reported: set[int] = set()
    if not is_str(entry) or entry not in index:
        add(findings, "E_ENTRY_UNREACHABLE", "/entry", "entry 必须是某个已声明任务的 task_id")
        return reported
    deps = index[entry].get("depends_on")
    if is_list(deps) and deps:
        add(findings, "E_ENTRY_UNREACHABLE", "/entry", f"entry={entry} 有依赖；入口必须是唯一无依赖任务")
        reported.add(_positions(tasks).get(entry, -1))
    for position, task in enumerate(tasks):
        deps = task.get("depends_on")
        if is_list(deps) and not deps and task.get("task_id") != entry:
            add(
                findings,
                "E_ENTRY_UNREACHABLE",
                f"/tasks/{position}/depends_on",
                f"{task.get('task_id')} 也没有依赖；入口只能有一个",
            )
            reported.add(position)
    return reported


def _check_dep_unknown(
    tasks: list[dict[str, Any]],
    index: dict[str, dict[str, Any]],
    findings: list[dict[str, str]],
) -> None:
    for position, task in enumerate(tasks):
        deps = task.get("depends_on")
        for offset, dep in enumerate(deps if is_list(deps) else []):
            if not is_str(dep) or dep not in index:
                add(
                    findings,
                    "E_DEPENDS_UNKNOWN",
                    f"/tasks/{position}/depends_on/{offset}",
                    f"依赖了不存在的任务：{dep}",
                )


def _check_cycles(
    tasks: list[dict[str, Any]],
    index: dict[str, dict[str, Any]],
    findings: list[dict[str, str]],
) -> None:
    positions = _positions(tasks)
    state: dict[str, int] = {}
    reported: set[str] = set()

    def walk(task_id: str, trail: list[str]) -> None:
        state[task_id] = 1
        trail.append(task_id)
        deps = index[task_id].get("depends_on")
        for dep in deps if is_list(deps) else []:
            if not is_str(dep) or dep not in index:
                continue
            if state.get(dep) == 1:
                cycle = trail[trail.index(dep):] + [dep]
                label = " → ".join(cycle)
                if label not in reported:
                    reported.add(label)
                    add(
                        findings,
                        "E_DEPENDS_CYCLE",
                        f"/tasks/{positions.get(task_id, 0)}/depends_on",
                        f"依赖成环：{label}",
                    )
            elif state.get(dep, 0) == 0:
                walk(dep, trail)
        trail.pop()
        state[task_id] = 2

    for task_id in sorted(index):
        if state.get(task_id, 0) == 0:
            walk(task_id, [])


def _check_reach(
    tasks: list[dict[str, Any]],
    index: dict[str, dict[str, Any]],
    entry: str,
    skipped: set[int],
    findings: list[dict[str, str]],
) -> None:
    dependents: dict[str, list[str]] = {}
    for task_id, task in index.items():
        deps = task.get("depends_on")
        for dep in deps if is_list(deps) else []:
            if is_str(dep) and dep in index:
                dependents.setdefault(dep, []).append(task_id)
    seen = {entry}
    queue = [entry]
    while queue:
        node = queue.pop()
        for nxt in dependents.get(node, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    for position, task in enumerate(tasks):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id in index and task_id not in seen and position not in skipped:
            add(
                findings,
                "E_ENTRY_UNREACHABLE",
                f"/tasks/{position}",
                f"{task_id} 从 entry={entry} 不可达",
            )


def _check_integration(
    tasks: list[dict[str, Any]], block: dict[str, Any], findings: list[dict[str, str]]
) -> None:
    integrations = [(i, task) for i, task in enumerate(tasks) if task.get("kind") == "integration"]
    if len(integrations) > 1:
        for position, _ in integrations[1:]:
            add(findings, "E_INTEGRATION_MULTIPLE", f"/tasks/{position}/kind", "全图最多一个 integration 任务")
        return
    if not integrations:
        return
    position, task = integrations[0]
    deps = task.get("depends_on") if is_list(task.get("depends_on")) else []
    others = sorted(
        t.get("task_id") for i, t in enumerate(tasks) if i != position and is_str(t.get("task_id"))
    )
    missing = [task_id for task_id in others if task_id not in deps]
    if missing:
        add(
            findings,
            "E_INTEGRATION_NOT_LAST",
            f"/tasks/{position}/depends_on",
            f"集成任务没有直接依赖：{'、'.join(missing)}",
        )
    commands = {
        (run.get("cmd"), run.get("expect_exit"))
        for step in items(task.get("steps"))
        for run in [step.get("run")]
        if run_ok(run)
    }
    for entrypoint in items(arch_of(block).get("entrypoints")):
        e2e = entrypoint.get("e2e")
        if e2e_ok(e2e) and (e2e["cmd"], e2e["expect_exit"]) not in commands:
            add(
                findings,
                "E_INTEGRATION_NOT_LAST",
                f"/tasks/{position}/steps",
                f"steps 没有覆盖入口 {entrypoint.get('id')} 的 e2e",
            )


def _prd_ids(prd_block: Any) -> tuple[set[str], set[str]] | None:
    if not is_dict(prd_block):
        return None
    reqs = {ref for ref in (item.get("req_id") for item in items(prd_block.get("requirements"))) if is_str(ref)}
    acs = {ref for ref in (item.get("ac_id") for item in items(prd_block.get("acceptance"))) if is_str(ref)}
    return reqs, acs


def check_traces(
    block: dict[str, Any], prd_block: Any, findings: list[dict[str, str]]
) -> None:
    """追溯：至少 1 req + 1 ac，存在、在 scope 内，且 scope 被全覆盖。"""
    scope = block.get("scope") if is_dict(block.get("scope")) else {}
    scope_reqs = strings(scope.get("req_refs"))
    scope_acs = strings(scope.get("ac_refs"))
    prd_ids = _prd_ids(prd_block)
    covered_reqs: set[str] = set()
    covered_acs: set[str] = set()
    for position, task in enumerate(tasks_of(block)):
        traces = task.get("traces")
        if not is_dict(traces):
            add(findings, "E_TRACE_EMPTY", f"/tasks/{position}/traces", "任务必须写 traces")
            continue
        reqs = strings(traces.get("req_refs"))
        acs = strings(traces.get("ac_refs"))
        if not reqs or not acs:
            add(
                findings,
                "E_TRACE_EMPTY",
                f"/tasks/{position}/traces",
                "traces 至少 1 个 req_ref + 1 个 ac_ref",
            )
        _check_trace_prd(block, traces.get("prd"), f"/tasks/{position}/traces/prd", findings)
        _check_refs(position, "req_refs", reqs, scope_reqs, prd_ids, 0, covered_reqs, findings)
        _check_refs(position, "ac_refs", acs, scope_acs, prd_ids, 1, covered_acs, findings)
    for offset, ref in enumerate(scope_reqs):
        if ref not in covered_reqs:
            add(findings, "E_TRACE_REQ_UNCOVERED", f"/scope/req_refs/{offset}", f"scope 内的 {ref} 没有任务覆盖")
    for offset, ref in enumerate(scope_acs):
        if ref not in covered_acs:
            add(findings, "E_TRACE_AC_UNCOVERED", f"/scope/ac_refs/{offset}", f"scope 内的 {ref} 没有任务覆盖")


def _check_refs(
    position: int,
    key: str,
    refs: list[str],
    scope_refs: list[str],
    prd_ids: tuple[set[str], set[str]] | None,
    group: int,
    covered: set[str],
    findings: list[dict[str, str]],
) -> None:
    for offset, ref in enumerate(refs):
        path = f"/tasks/{position}/traces/{key}/{offset}"
        if prd_ids is not None and ref not in prd_ids[group]:
            add(findings, "E_TRACE_UNKNOWN", path, f"PRD 里没有 {ref}")
        if ref not in scope_refs:
            add(findings, "E_TRACE_OUT_OF_SCOPE", path, f"{ref} 不在本图 scope 内")
        else:
            covered.add(ref)


def _check_trace_prd(
    block: dict[str, Any], trace_prd: Any, path: str, findings: list[dict[str, str]]
) -> None:
    top = block.get("prd")
    if not is_dict(trace_prd):
        add(findings, "E_PRD_HASH_MISMATCH", path, "traces.prd 必须是 {id,rev,hash}")
    elif trace_prd != top:
        add(
            findings,
            "E_PRD_HASH_MISMATCH",
            path,
            f"traces.prd 必须与顶层 prd 完全一致（{top.get('id')} rev{top.get('rev')}）",
        )
