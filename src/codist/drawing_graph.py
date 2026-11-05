"""图纸的图与追溯检查：依赖、入口、可达、集成、PRD 引用与 scope 覆盖。

只读机器块；排序与短路由 ``drawing.validate_machine`` 负责。
契约见 ``reqdiscuss/codist/DRAWING.draft.md`` §3.3、§6、§8.3–8.4。
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from .drawing_schema import (
    add,
    arch_of,
    dependency_ref,
    e2e_ok,
    is_dict,
    is_list,
    is_str,
    items,
    run_ok,
    strings,
    tasks_of,
)
from .plan_model import qualified, resolve_dependency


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
            parsed = dependency_ref(dep)
            if parsed is None:
                continue  # 形状错已由结构层报 E_ID_FORMAT，这里不重复
            target_drawing, task_id = parsed
            if target_drawing is not None:
                continue  # 跨图边的目标存在性归 check_cross_dependency
            if task_id not in index:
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
            parsed = dependency_ref(dep)
            local = parsed[1] if parsed is not None and parsed[0] is None else None
            if local is None or local not in index:
                continue
            if state.get(local) == 1:
                cycle = trail[trail.index(local):] + [local]
                label = " → ".join(cycle)
                if label not in reported:
                    reported.add(label)
                    add(
                        findings,
                        "E_DEPENDS_CYCLE",
                        f"/tasks/{positions.get(task_id, 0)}/depends_on",
                        f"依赖成环：{label}",
                    )
            elif state.get(local, 0) == 0:
                walk(local, trail)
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


# ---------------------------------------------------------------- 跨图依赖（REQ-36 / AC-53）
# 纯判定：``cross_drawings`` 由调用方（``drawing.check_file``）从已注册产物 + 账本事件读出来，
# 本模块不碰文件系统（architecture.layers 把本模块钉在 domain 层）。

def _task_ids(tasks: Any) -> set[str]:
    return {task.get("task_id") for task in items(tasks) if is_str(task.get("task_id"))}


def _edge_nodes(drawing_id: str, task: Any) -> list[str]:
    """一个任务出边的目标节点（qualified ``DRW-xxxx/Txx``）；本图依赖也写成 qualified。"""
    nodes: list[str] = []
    deps = task.get("depends_on") if is_dict(task) else None
    for dep in deps if is_list(deps) else []:
        parsed = dependency_ref(dep)
        if parsed is None:
            continue
        target, task_id = parsed
        nodes.append(f"{target or drawing_id}/{task_id}")
    return nodes


def _graph_nodes(
    block: dict[str, Any], cross_drawings: Mapping[str, Mapping[str, Any]]
) -> dict[str, list[str]]:
    """全局节点表：所有已注册图的任务 + 本块（本块覆盖自己在 registry 里的旧版）。"""
    nodes: dict[str, list[str]] = {}
    for drawing_id, data in cross_drawings.items():
        if not is_str(drawing_id):
            continue
        for task in items(data.get("tasks")):
            task_id = task.get("task_id")
            if is_str(task_id):
                nodes[f"{drawing_id}/{task_id}"] = _edge_nodes(drawing_id, task)
    own = block.get("drawing_id")
    if is_str(own):
        for task in tasks_of(block):
            task_id = task.get("task_id")
            if is_str(task_id):
                nodes[f"{own}/{task_id}"] = _edge_nodes(own, task)
    return nodes


def _cycles(nodes: Mapping[str, Sequence[str]]) -> list[list[str]]:
    """DFS 找环；每个环归一化成“从字典序最小节点起步”的标签，避免重复报告。"""
    state: dict[str, int] = {}
    found: dict[str, list[str]] = {}

    def rotate(cycle: list[str]) -> list[str]:
        start = min(range(len(cycle)), key=lambda index: cycle[index])
        return cycle[start:] + cycle[:start]

    def walk(node: str, trail: list[str]) -> None:
        state[node] = 1
        trail.append(node)
        for dep in nodes.get(node, ()):
            if dep not in nodes:
                continue
            if state.get(dep) == 1:
                cycle = rotate(trail[trail.index(dep):])
                found.setdefault(" → ".join(cycle), cycle)
            elif state.get(dep, 0) == 0:
                walk(dep, trail)
        trail.pop()
        state[node] = 2

    for node in sorted(nodes):
        if state.get(node, 0) == 0:
            walk(node, [])
    return list(found.values())


def check_cross_dependency(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
) -> None:
    """REQ-36：``DRW-xxxx/Txx`` 的目标图必须已注册、目标任务必须存在，且参与全局环判定。

    ``cross_drawings`` 是 ``drawing_id -> {revision, tasks}``（已注册且可核验的内容）；
    ``None`` 表示调用方没有可核验数据，目标存在性不猜（形状与自引用仍然判）。
    """
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    for position, task in enumerate(tasks_of(block)):
        deps = task.get("depends_on")
        for offset, dep in enumerate(deps if is_list(deps) else []):
            parsed = dependency_ref(dep)
            if parsed is None or parsed[0] is None:
                continue
            target, task_id = parsed
            path = f"/tasks/{position}/depends_on/{offset}"
            if target == drawing_id:
                add(
                    findings,
                    "E_DEPEND_UNKNOWN_DRAWING",
                    path,
                    f"跨图依赖 {dep} 指向本图；本图任务直接写 {task_id}，跨图写法只用于别的图",
                )
                continue
            if cross_drawings is None:
                continue
            data = cross_drawings.get(target)
            if data is None:
                add(
                    findings,
                    "E_DEPEND_UNKNOWN_DRAWING",
                    path,
                    f"依赖了未注册的图：{target}（{dep}）；先把那张图注册，或改用已注册的图",
                )
                continue
            if task_id not in _task_ids(data.get("tasks")):
                add(
                    findings,
                    "E_DEPEND_UNKNOWN_DRAWING",
                    path,
                    f"{target} 里没有任务 {task_id}（{dep}）；跨图依赖要指向真实存在的任务",
                )
    if cross_drawings is None:
        return
    positions = _positions(tasks_of(block))
    for cycle in _cycles(_graph_nodes(block, cross_drawings)):
        mine = [node for node in cycle if node.startswith(f"{drawing_id}/")]
        if not mine:
            continue
        if len(mine) == len(cycle):
            # 纯本图环由 check_graph 报，这里不重复。
            continue
        task_id = mine[0].split("/", 1)[1]
        add(
            findings,
            "E_DEPENDS_CYCLE",
            f"/tasks/{positions.get(task_id, 0)}/depends_on",
            f"跨图依赖成环：{' → '.join(cycle + [cycle[0]])}；顺序只能由依赖决定，环必须断开",
        )


# ---------------------------------------------------------------- skipped 依赖（REQ-40 / AC-56）

def _resolve_task_ref(value: Any, drawing_id: str) -> str | None:
    """把 ``Txx`` / ``DRW-xxxx/Txx`` 归一成 qualified 节点；形状非法返回 ``None``。"""
    parsed = dependency_ref(value)
    if parsed is None:
        return None
    target, task_id = parsed
    return f"{target or drawing_id}/{task_id}"


def check_skipped_dependency(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    skips: Mapping[str, Mapping[str, Any]] | None = None,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
) -> None:
    """REQ-40：任何 revision 的 ``depends_on`` 都不许指向 skipped 任务。

    ``skips`` 是 ``plan_model.fold_skips`` 的结果（qualified 节点 → skip 记录）。
    改指走 ``plan_model.resolve_dependency`` 的**同一条链**（与调度一致）：``deferred``
    未 resume 时就是违规；``superseded`` 必须一路改指到真实、未终止的任务，改指后
    自环或成环同样拒绝——不能靠改指把非法依赖洗成合法。
    """
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id) or skips is None:
        return
    own_tasks = _task_ids(block.get("tasks"))
    cross_ids: dict[str, set[str]] = {}
    for key, data in (cross_drawings or {}).items():
        if is_dict(data):
            cross_ids[key] = _task_ids(data.get("tasks"))
    retargeted: dict[str, list[str]] = {}
    changed = False
    self_loops: set[str] = set()
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id")
        deps = task.get("depends_on")
        for offset, dep in enumerate(deps if is_list(deps) else []):
            target_node = _resolve_task_ref(dep, drawing_id)
            if target_node is None:
                continue
            final, error = resolve_dependency(dep, drawing_id, dict(skips))
            final_node = _resolve_task_ref(final, drawing_id) or target_node
            path = f"/tasks/{position}/depends_on/{offset}"
            if error is not None:
                add(findings, "E_DEPEND_SKIPPED", path, error)
                continue
            record = skips.get(final_node)
            if record is not None and record.get("kind") != "superseded":
                add(
                    findings,
                    "E_DEPEND_SKIPPED",
                    path,
                    f"{final_node} 是 skipped（{record.get('kind')}）；skipped 任务不是已清账的"
                    "依赖，要等它 resume 或改用承接任务",
                )
                continue
            if record is not None:
                add(
                    findings,
                    "E_DEPEND_SKIPPED",
                    path,
                    f"{final_node} 仍是 superseded，改指没有落到可执行任务",
                )
                continue
            target_drawing, target_task = final_node.split("/", 1)
            exists = (
                target_task in own_tasks
                if target_drawing == drawing_id
                else target_task in cross_ids.get(target_drawing, set())
            )
            if not exists:
                add(
                    findings,
                    "E_DEPEND_SKIPPED",
                    path,
                    f"{target_node} 的承接任务 {final_node} 不存在；改指必须落到真实任务",
                )
                continue
            if final_node != target_node:
                changed = True
                if is_str(task_id):
                    node = qualified(drawing_id, task_id)
                    if final_node == node:
                        add(
                            findings,
                            "E_DEPEND_SKIPPED",
                            path,
                            f"{target_node} 的承接任务就是自己（{final_node}）；改指后成自环",
                        )
                        self_loops.add(node)
                        continue
                    if target_drawing == drawing_id:
                        retargeted.setdefault(node, []).append(final_node)
    if not changed and not cross_drawings:
        return
    # 改指后的有效依赖仍须无环——**跨图**也一样：把所有相关图的边统一改指后按强连通
    # 分量判环（DFS 只列部分环，不能拿来算“原始环集合”）。只报“含改指边的新环”，
    # 原始环由 check_cross_dependency / check_graph 报。
    positions = _positions(tasks_of(block))
    raw = _edge_graph(block, drawing_id, cross_drawings, None)
    effective = _edge_graph(block, drawing_id, cross_drawings, skips)
    moved = {
        (node, target)
        for node, edges in effective.items()
        for target in edges
        if target not in raw.get(node, [])
    }
    if not moved:
        return
    for component in _strongly_connected(effective):
        inside = set(component)
        cyclic = len(component) > 1 or (
            len(component) == 1 and component[0] in effective.get(component[0], [])
        )
        if not cyclic:
            continue
        if len(component) == 1 and component[0] in self_loops:
            continue  # 逐依赖检查已经报过
        if not any(node in inside for node in component if node.startswith(f"{drawing_id}/")):
            continue
        fresh = [
            (node, target)
            for node in inside
            for target in effective.get(node, [])
            if target in inside
            and (node, target) in moved
            # 已经由逐依赖检查报过的自环不再当“新环”重复报一次。
            and not (node == target and node in self_loops)
        ]
        if not fresh:
            continue
        ordered = sorted(component)
        task_id = next(
            node.split("/", 1)[1] for node in ordered if node.startswith(f"{drawing_id}/")
        )
        add(
            findings,
            "E_DEPEND_SKIPPED",
            f"/tasks/{positions.get(task_id, 0)}/depends_on",
            f"改指后依赖成环（强连通分量 {'、'.join(ordered)}）："
            "superseded 的承接边不能把图绕回原处",
        )


def _strongly_connected(nodes: Mapping[str, Sequence[str]]) -> list[list[str]]:
    """Tarjan 强连通分量：每个含 ≥2 节点或自环的分量就是一个可达环。"""
    counter = [0]
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    result: list[list[str]] = []

    def visit(node: str) -> None:
        index[node] = low[node] = counter[0]
        counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for target in nodes.get(node, ()):
            if target not in nodes:
                continue
            if target not in index:
                visit(target)
                low[node] = min(low[node], low[target])
            elif target in on_stack:
                low[node] = min(low[node], index[target])
        if low[node] == index[node]:
            component: list[str] = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                component.append(member)
                if member == node:
                    break
            result.append(component)

    for node in sorted(nodes):
        if node not in index:
            visit(node)
    return result


def _edge_graph(
    block: dict[str, Any],
    drawing_id: str,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None,
    skips: Mapping[str, Mapping[str, Any]] | None,
) -> dict[str, list[str]]:
    """本图 + 相关已注册图的出边（qualified）。``skips`` 非空时按替代链改指。"""
    sources: dict[str, list[dict[str, Any]]] = {drawing_id: tasks_of(block)}
    for key, data in (cross_drawings or {}).items():
        if is_str(key) and key != drawing_id and is_dict(data):
            sources[key] = items(data.get("tasks"))
    graph: dict[str, list[str]] = {}
    for owner, tasks in sources.items():
        for task in tasks:
            task_id = task.get("task_id")
            if not is_str(task_id):
                continue
            deps = task.get("depends_on") if is_list(task.get("depends_on")) else []
            edges: list[str] = []
            for dep in deps:
                if skips is None:
                    target = _resolve_task_ref(dep, owner)
                else:
                    final, error = resolve_dependency(dep, owner, dict(skips))
                    target = None if error is not None else _resolve_task_ref(final, owner)
                if target is not None:
                    edges.append(target)
            graph[qualified(owner, task_id)] = edges
    return graph
