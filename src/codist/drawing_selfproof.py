"""图纸严判层（``@3``）：交付物追溯与自证一致性。

两个需求、两组独立判定：

- REQ-62（AC-81）：交付物必须回指 REQ/AC（或登记 ``infrastructure``）；每条
  command 型 AC 的 ``verify.cmd`` 必须被认领它的任务的某个步骤实际执行。
  比对按归一化后的测试目标集合与命令入口，不按字面字符串；``traces`` 只证明
  引用存在，不证明能力被生产。
- REQ-69（AC-88）：声明必须与事实一致——``created_by`` 是该入口 authority 的
  属主或显式 ``resolution_by``；``task_accepted(X)`` 的 X 在 ``depends_on``
  闭包里且不是自己；``prd_registered(PRD, N)`` 的版本真实；每条步骤命令能解析
  到入口 invoke、已声明模块或运行器白名单；每条 wiring 的 from 入口被创建者
  下游步骤走到；``e2e.cmd`` 与 ``invoke`` 同一签名。

只判输入（机器块 + PRD 块 + 显式版本表），不读工作树；``@2`` 及更早版本只读
兼容，不跑这一层（C-1：新规则不回溯旧图）。
"""

from __future__ import annotations

import re
from typing import Any, Iterable

from .drawing_schema import add, arch_of, is_dict, is_list, is_str, items, nonempty, tasks_of
from .prd_consistency import _unittest_targets
from . import entry_authority

_TASK_ACCEPTED = re.compile(r"task_accepted\(\s*([^)]+?)\s*\)")
_PRD_REGISTERED = re.compile(r"prd_registered\(\s*([^,]+?)\s*,\s*(\d+)\s*\)")
_OPTIONAL_SEGMENT = re.compile(r"\[[^\]]*\]")

#: 运行器白名单：``unittest`` 由解释器直接执行，目标由参数给出，不属于图纸模块。
RUNNER_WHITELIST = frozenset({"unittest"})


def command_key(command: Any) -> tuple[str, frozenset[str]]:
    """把命令归一化成 ``(入口模块, 目标集合)``。

    ``{python} -m unittest -v tests.test_x`` 与
    ``{python} -m unittest tests.test_x`` 得到同一个键；可选段 ``[-v]`` 不参与
    比较。``unittest`` 的目标是测试模块集合，其余命令的目标是第一个位置参数。
    """
    if not is_str(command):
        return ()
    stripped = _OPTIONAL_SEGMENT.sub(" ", command).strip()
    if not stripped:
        return ()
    tokens = stripped.split()
    if tokens and tokens[0] == "{python}":
        tokens = tokens[1:]
    if tokens and tokens[0] == "-m":
        tokens = tokens[1:]
    if not tokens:
        return ()
    module = tokens[0]
    if module == "unittest":
        targets = frozenset(_unittest_targets(stripped))
        if targets:
            return (module, targets)
        rest = [token for token in tokens[1:] if not token.startswith("-")]
        return (module, frozenset(rest[:1]))
    rest = [token for token in tokens[1:] if not token.startswith("-")]
    return (module, frozenset(rest[:1]))


def _covers(step: tuple[str, frozenset[str]], target: tuple[str, frozenset[str]]) -> bool:
    """步骤是否执行了目标命令：同一入口，且测试目标集合被步骤覆盖。"""
    if not step or not target:
        return False
    return step[0] == target[0] and target[1] <= step[1]


def _task_map(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in tasks_of(block):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _depends(task: dict[str, Any]) -> list[str]:
    result: list[str] = []
    raw = task.get("depends_on")
    if is_list(raw):
        result.extend(item for item in raw if is_str(item))
    return result


def _accepted_refs(task: dict[str, Any]) -> list[str]:
    result: list[str] = []
    raw = task.get("prerequisite")
    if is_list(raw):
        for item in raw:
            if not is_str(item):
                continue
            match = _TASK_ACCEPTED.fullmatch(item.strip())
            if match:
                result.append(match.group(1))
    return result


def _depends_closure(task_id: str, tasks: dict[str, dict[str, Any]]) -> set[str]:
    """仅沿 ``depends_on`` 的传递闭包；``task_accepted`` 不参与，否则自证成立。"""
    result: set[str] = set()
    pending = list(_depends(tasks.get(task_id, {})))
    while pending:
        current = pending.pop()
        if current in result:
            continue
        result.add(current)
        task = tasks.get(current)
        if task is not None:
            pending.extend(_depends(task))
    return result


def _cycle_edge(task_id: str, task: dict[str, Any]) -> list[str]:
    return _depends(task) + _accepted_refs(task)


def _has_cycle(tasks: dict[str, dict[str, Any]], *, with_prerequisites: bool = True) -> bool:
    """``depends_on`` 与 ``task_accepted`` 合起来判环（05a 的隐藏环）。"""
    state: dict[str, int] = {}

    def visit(task_id: str) -> bool:
        current = state.get(task_id, 0)
        if current == 1:
            return True
        if current == 2:
            return False
        state[task_id] = 1
        task = tasks.get(task_id, {})
        neighbours = _depends(task)
        if with_prerequisites:
            neighbours = neighbours + _accepted_refs(task)
        for neighbour in neighbours:
            if neighbour == task_id:
                continue  # 自证由 E_PREREQUISITE_UNKNOWN 报，不重复算环
            if neighbour in tasks and visit(neighbour):
                return True
        state[task_id] = 2
        return False

    return any(visit(task_id) for task_id in tasks)


def _step_keys(task: dict[str, Any]) -> list[tuple[str, frozenset[str]]]:
    result: list[tuple[str, frozenset[str]]] = []
    for step in items(task.get("steps")):
        run = step.get("run") if is_dict(step.get("run")) else {}
        key = command_key(run.get("cmd"))
        if key:
            result.append(key)
    return result


def _ac_index(prd_block: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    if not is_dict(prd_block):
        return result
    for item in items(prd_block.get("acceptance")):
        ac_id = item.get("ac_id")
        if is_str(ac_id) and ac_id not in result:
            result[ac_id] = item
    return result


def _ac_command(ac: dict[str, Any]) -> str | None:
    verify = ac.get("verify") if is_dict(ac.get("verify")) else {}
    if verify.get("kind") != "command":
        return None
    cmd = verify.get("cmd")
    return cmd if is_str(cmd) and cmd.strip() else None


def _traced(task: dict[str, Any], key: str) -> list[str]:
    traces = task.get("traces") if is_dict(task.get("traces")) else {}
    value = traces.get(key)
    return [item for item in value if is_str(item)] if is_list(value) else []


def _deliverable_refs(deliverable: dict[str, Any]) -> list[str]:
    value = deliverable.get("req_refs")
    return [item for item in value if is_str(item) and item.strip()] if is_list(value) else []


def _infrastructure(deliverable: dict[str, Any]) -> bool:
    infrastructure = deliverable.get("infrastructure")
    return (is_dict(infrastructure)
            and nonempty(infrastructure.get("owner"))
            and nonempty(infrastructure.get("reason")))


def _requirement_ids(prd_block: Any) -> set[str]:
    if not is_dict(prd_block):
        return set()
    return {
        item.get("req_id")
        for item in items(prd_block.get("requirements"))
        if is_str(item.get("req_id"))
    }


def check_deliverable_trace(
    block: dict[str, Any], prd_block: Any, findings: list[dict[str, str]]
) -> None:
    """REQ-62：交付物回指与 command 型 AC 的步骤覆盖。"""
    ac_index = _ac_index(prd_block)
    requirements = _requirement_ids(prd_block)
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        deliverables = items(task.get("deliverables"))
        traced: set[str] = set()
        for offset, deliverable in enumerate(deliverables):
            refs = _deliverable_refs(deliverable)
            if refs:
                traced.update(refs)
                for ref_offset, req in enumerate(refs):
                    if requirements and req not in requirements:
                        add(
                            findings,
                            "E_TRACE_UNKNOWN",
                            f"/tasks/{position}/deliverables/{offset}/req_refs/{ref_offset}",
                            f"交付物回指的 {req} 在 PRD 里不存在",
                        )
            elif _infrastructure(deliverable):
                continue
            else:
                add(
                    findings,
                    "E_DELIVERABLE_NO_REQ",
                    f"/tasks/{position}/deliverables/{offset}",
                    f"任务 {task_id} 的交付物既没有 req_refs，也没有 infrastructure{{owner,reason}}",
                )
        for offset, req in enumerate(_traced(task, "req_refs")):
            if req not in traced:
                add(
                    findings,
                    "E_DELIVERABLE_NO_REQ",
                    f"/tasks/{position}/traces/req_refs/{offset}",
                    f"任务 {task_id} 认领了 {req}，但没有任何交付物回指它",
                )
        keys = _step_keys(task)
        for offset, ac_id in enumerate(_traced(task, "ac_refs")):
            ac = ac_index.get(ac_id)
            if ac is None:
                continue  # E_TRACE_UNKNOWN 已报，避免重复
            cmd = _ac_command(ac)
            if cmd is None:
                continue
            target = command_key(cmd)
            if any(_covers(key, target) for key in keys):
                continue
            add(
                findings,
                "E_AC_NOT_EXECUTED",
                f"/tasks/{position}/traces/ac_refs/{offset}",
                f"任务 {task_id} 认领了 {ac_id}，但没有任何步骤执行它的验收命令 {cmd}",
            )


def _authority_owners(tasks: dict[str, dict[str, Any]]) -> dict[str, str]:
    result: dict[str, str] = {}
    for task_id, task in tasks.items():
        declarations = task.get("declarations") if is_dict(task.get("declarations")) else {}
        symbols = declarations.get("authority_of")
        if not is_list(symbols):
            continue
        for symbol in symbols:
            if is_str(symbol) and symbol not in result:
                result[symbol] = task_id
    return result


def _module_names(block: dict[str, Any]) -> set[str]:
    result: set[str] = set()
    for module in items(arch_of(block).get("modules")):
        prefix = module.get("path_prefix")
        if not is_str(prefix) or not prefix.strip():
            continue
        parts = [part for part in prefix.strip("/").split("/") if part]
        if parts and parts[0] == "src":
            parts = parts[1:]
        if parts:
            result.add(".".join(parts))
    return result


def _resolves(
    key: tuple[str, frozenset[str]],
    entrypoints: set[tuple[str, frozenset[str]]],
    modules: set[str],
) -> bool:
    if not key:
        return True  # 空命令由 E_STEP_NO_RUN 报
    if key[0] in RUNNER_WHITELIST:
        return True
    if key in entrypoints:
        return True
    return any(key[0] == name or key[0].startswith(name + ".") for name in modules)


def _walked(
    creator: str,
    invoke: tuple[str, frozenset[str]],
    tasks: dict[str, dict[str, Any]],
) -> bool:
    """创建者本人或其下游任务，是否有步骤执行该入口的 invoke。"""
    for task_id, task in tasks.items():
        if task_id != creator and creator not in _depends_closure(task_id, tasks):
            continue
        if any(_covers(key, invoke) for key in _step_keys(task)):
            return True
    return False


def check_selfproof(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    prd_versions: Iterable[int] | None = None,
) -> None:
    """REQ-69：六条声明与事实一致性判定，逐条独立报。"""
    tasks = _task_map(block)
    architecture = arch_of(block)
    wiring = items(architecture.get("wiring"))
    entrypoints = items(architecture.get("entrypoints"))
    owners = _authority_owners(tasks)
    versions = set(prd_versions or ())

    if _has_cycle(tasks) and not _has_cycle(tasks, with_prerequisites=False):
        add(
            findings,
            "E_DEPENDS_CYCLE",
            "/tasks",
            "depends_on 与 task_accepted 合起来成环（隐藏环会让闭包自证）；"
            "单独的 depends_on 环由图检查报",
        )

    prd = block.get("prd") if is_dict(block.get("prd")) else {}
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        closure = _depends_closure(task_id, tasks)
        prerequisites = task.get("prerequisite")
        if not is_list(prerequisites):
            continue
        for offset, item in enumerate(prerequisites):
            if not is_str(item):
                continue
            text = item.strip()
            accepted = _TASK_ACCEPTED.fullmatch(text)
            if accepted:
                target = accepted.group(1)
                if target == task_id or target not in closure:
                    add(
                        findings,
                        "E_PREREQUISITE_UNKNOWN",
                        f"/tasks/{position}/prerequisite/{offset}",
                        f"{task_id} 的 {text} 不在 depends_on 闭包里或指向自己；"
                        "prerequisite 不能自证先后",
                    )
                continue
            registered = _PRD_REGISTERED.fullmatch(text)
            if registered:
                prd_id, version = registered.group(1), int(registered.group(2))
                if prd_id != prd.get("id") or (
                    version != prd.get("rev") and version not in versions
                ):
                    add(
                        findings,
                        "E_PREREQUISITE_UNKNOWN",
                        f"/tasks/{position}/prerequisite/{offset}",
                        f"{text} 的版本不真实：本图钉住的是 {prd.get('id')} rev{prd.get('rev')}，"
                        "registry 里也没有该版本",
                    )

    entry_keys = {
        command_key(entry.get("invoke"))
        for entry in entrypoints
        if command_key(entry.get("invoke"))
    }
    modules = _module_names(block)
    for position, entry in enumerate(entrypoints):
        entry_id = entry.get("id") if is_str(entry.get("id")) else f"#{position}"
        creator = entry.get("created_by")
        resolution = entry.get("resolution_by")
        if not is_str(creator) or creator not in tasks:
            add(
                findings,
                "E_ENTRY_CREATOR_UNKNOWN",
                f"/architecture/entrypoints/{position}/created_by",
                f"入口 {entry_id} 的 created_by 不是本图任务：{creator}",
            )
            continue
        targets = [
            edge.get("to") for edge in wiring
            if edge.get("from") == f"entrypoint:{entry_id}"
        ]
        target_owners = {
            owners[target] for target in targets if is_str(target) and target in owners
        }
        if target_owners and creator not in target_owners and not nonempty(resolution):
            add(
                findings,
                "E_ENTRY_CREATOR_NOT_AUTHORITY",
                f"/architecture/entrypoints/{position}/created_by",
                f"入口 {entry_id} 由 {creator} 创建，但 wiring.to 的 authority 属主是 "
                f"{' / '.join(sorted(target_owners))}；补 resolution_by 或改 created_by",
            )
        else:
            for item in entry_authority.check(
                entry_id,
                creator,
                entry_authority.chain(entry_id, wiring),
                owners,
                f"/architecture/entrypoints/{position}",
                resolution_by=resolution,
            ):
                add(findings, item["code"], item["path"], item["message"])
        e2e = entry.get("e2e") if is_dict(entry.get("e2e")) else {}
        invoke = command_key(entry.get("invoke"))
        if e2e and is_str(e2e.get("cmd")) and invoke and command_key(e2e.get("cmd")) != invoke:
            add(
                findings,
                "E_E2E_MISMATCH",
                f"/architecture/entrypoints/{position}/e2e/cmd",
                f"入口 {entry_id} 的 e2e 命令与 invoke 不是同一个签名："
                f"{e2e.get('cmd')} != {entry.get('invoke')}",
            )

    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id") if is_str(task.get("task_id")) else f"#{position}"
        for offset, step in enumerate(items(task.get("steps"))):
            run = step.get("run") if is_dict(step.get("run")) else {}
            key = command_key(run.get("cmd"))
            if key and not _resolves(key, entry_keys, modules):
                add(
                    findings,
                    "E_STEP_CMD_UNRESOLVED",
                    f"/tasks/{position}/steps/{offset}/run/cmd",
                    f"步骤命令 {run.get('cmd')} 既不是某入口的 invoke，也不在已声明模块下，"
                    "也不是运行器白名单里的命令",
                )

    by_entry = {
        entry.get("id"): entry for entry in entrypoints if is_str(entry.get("id"))
    }
    for position, edge in enumerate(wiring):
        source = edge.get("from")
        if not is_str(source) or not source.startswith("entrypoint:"):
            continue
        entry = by_entry.get(source.split(":", 1)[1])
        if entry is None:
            continue  # E_WIRING_DANGLING 已报
        creator = entry.get("created_by")
        invoke = command_key(entry.get("invoke"))
        if not is_str(creator) or creator not in tasks or not invoke:
            continue  # 未知创建者已由 E_ENTRY_CREATOR_UNKNOWN 报
        if _walked(creator, invoke, tasks):
            continue
        add(
            findings,
            "E_WIRING_UNWALKED",
            f"/architecture/wiring/{position}/from",
            f"wiring {edge.get('id')} 从入口 {source} 出发，但创建者 {creator} 及其下游"
            "没有任何步骤执行该入口的 invoke",
        )
