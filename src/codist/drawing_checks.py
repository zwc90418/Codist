"""图纸语义检查入口：图、追溯、架构、接线、步骤一次跑全。

实现按变更理由分三个模块：

- ``drawing_graph``：依赖图、入口可达、集成任务、PRD 追溯与 scope 覆盖；
- ``drawing_arch``：层 / 模块 / 上限 / 触发器声明 / authority / 接线；
- ``drawing_task``：任务交付物、可判定断言与语义禁区；
- ``drawing_selfproof``：``@3`` 的交付物追溯与自证一致性；
- ``drawing_artifact``：``@3`` 的产物闭包（L1.5，谁生产/谁消费/顺序）；
- 本模块：步骤、done_when、命令可移植性、forbidden，并负责汇总。

契约见 ``reqdiscuss/codist/DRAWING.draft.md`` §7.4 与 §8。
"""

from __future__ import annotations

import re
from typing import Any, Callable, Iterable, Mapping

from .drawing_arch import check_architecture, check_wiring
from .drawing_artifact import check_artifacts
from .drawing_graph import check_graph, check_traces
from .drawing_selfproof import (
    check_deliverable_trace,
    check_entrypoint_relabels,
    check_references,
    check_selfproof,
)
from .drawing_schema import (
    add,
    arch_of,
    is_dict,
    is_int,
    is_list,
    items,
    nonempty,
    run_ok,
    tasks_of,
)
from .drawing_task import check_task_contracts
from .declarations import schema_version

__all__ = [
    "check_all",
    "check_architecture",
    "check_artifacts",
    "check_graph",
    "check_references",
    "check_steps",
    "check_task_contracts",
    "check_traces",
    "check_wiring",
    "run_checks",
]


def run_checks(
    block: dict[str, Any],
    prd_block: Any,
    findings: list[dict[str, str]],
    *,
    prd_versions: set[int] | None = None,
    referenced_drawings: Mapping[str, dict] | None = None,
    registry_entries: Iterable[dict] | None = None,
    registered_entrypoints: Iterable[Mapping[str, object]] | None = None,
    milestone_ranks: Mapping[str, int] | None = None,
    as_if_version: int | None = None,
    resolve_target: Callable[[str], Any] | None = None,
) -> None:
    """按“图 → 追溯 → 架构 → 接线 → 步骤”顺序执行全部语义检查。

    ``@3`` 起再跑严判层（REQ-62 交付物追溯、REQ-69 自证一致性）；``@2`` 及更早
    只读兼容（C-1）。``@4`` 再加引用校验（``referenced_drawings`` 是被引用图的
    可读产物，``registry_entries`` 是 ``drawings/REGISTRY.json`` 的条目；后者为
    ``None`` 时跳过“已注册”核对，表驱动测试用）。

    ``as_if_version`` 只改**版本门**：``audit`` 用它给 ``@2`` 老图按 ``@4`` 规则体检，
    块本身（含 ``schema`` 与 ``drawing_hash``）一字不动。
    """
    check_graph(block, findings)
    check_traces(block, prd_block, findings)
    check_architecture(block, findings)
    check_wiring(block, findings)
    check_steps(block, findings)
    check_task_contracts(block, findings, as_if_version=as_if_version)
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    if version is not None and version >= 3:
        check_deliverable_trace(block, prd_block, findings, resolve_target=resolve_target)
        check_selfproof(
            block, prd_block, findings,
            prd_versions=prd_versions,
            referenced=referenced_drawings,
            registry_entries=registry_entries,
            as_if_version=as_if_version,
        )
        check_references(
            block,
            findings,
            referenced=referenced_drawings,
            registry_entries=registry_entries,
            milestone_ranks=milestone_ranks,
            as_if_version=as_if_version,
        )
        check_entrypoint_relabels(
            block,
            findings,
            registered_entrypoints=registered_entrypoints,
            as_if_version=as_if_version,
        )
        check_artifacts(block, findings)


check_all = run_checks


def check_steps(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """步骤、done_when、命令可移植性与 forbidden 形状。"""
    for position, task in enumerate(tasks_of(block)):
        steps = items(task.get("steps"))
        if not steps:
            add(
                findings,
                "E_STEP_NO_RUN",
                f"/tasks/{position}/steps",
                "任务至少要有 1 个可执行步骤",
            )
        numbers = [step.get("n") for step in steps if is_int(step.get("n"))]
        if sorted(numbers) != list(range(1, len(steps) + 1)):
            add(
                findings,
                "E_STEP_NON_CONTIGUOUS",
                f"/tasks/{position}/steps",
                f"steps.n 必须是 1..{len(steps)} 连续",
            )
        run_ids: set[str] = set()
        for offset, step in enumerate(steps):
            run = step.get("run")
            if not run_ok(run):
                add(
                    findings,
                    "E_STEP_NO_RUN",
                    f"/tasks/{position}/steps/{offset}/run",
                    "每步必须有 run{id,cmd,expect_exit}",
                )
                continue
            run_ids.add(run["id"])
            _check_portable(run.get("cmd"), f"/tasks/{position}/steps/{offset}/run/cmd", findings)
            _check_red_step(step, run, position, offset, findings)
        _check_done_when(task.get("done_when"), run_ids, position, findings)
    _check_commands(block, findings)
    _check_forbidden(block.get("forbidden"), findings)


def _check_red_step(
    step: Any,
    run: dict[str, Any],
    position: int,
    offset: int,
    findings: list[dict[str, str]],
) -> None:
    """``intent=red`` 的收据是失败且原因匹配（REQ-42），退出 0 与缺原因都不算。"""
    if not is_dict(step) or step.get("intent") != "red":
        return
    if run.get("expect_exit") == 0:
        add(
            findings,
            "E_RED_EXPECT_ZERO",
            f"/tasks/{position}/steps/{offset}/run/expect_exit",
            "intent=red 的收据是失败，expect_exit 不能是 0",
        )
    if not nonempty(step.get("expect")):
        add(
            findings,
            "E_RED_NO_EXPECT",
            f"/tasks/{position}/steps/{offset}/expect",
            "intent=red 必须写 expect 说明失败原因，否则证明不了“原因匹配”",
        )


def _check_done_when(
    value: Any, run_ids: set[str], position: int, findings: list[dict[str, str]]
) -> None:
    if not is_dict(value):
        add(findings, "E_DONE_WHEN_NO_FAIL", f"/tasks/{position}/done_when", "缺 done_when.fail")
        return
    fail = value.get("fail")
    if not is_list(fail) or not fail or not all(nonempty(item) for item in fail):
        add(
            findings,
            "E_DONE_WHEN_NO_FAIL",
            f"/tasks/{position}/done_when/fail",
            "fail 至少 1 条“看着绿但不算过”的断言",
        )
    evidence = value.get("evidence")
    if not is_list(evidence) or not evidence:
        add(
            findings,
            "E_FIELD_MISSING",
            f"/tasks/{position}/done_when/evidence",
            "done_when.evidence 至少列出 1 个 step 的 run.id",
        )
    elif is_list(evidence):
        for offset, ref in enumerate(evidence):
            if ref not in run_ids:
                add(
                    findings,
                    "E_EVIDENCE_UNKNOWN",
                    f"/tasks/{position}/done_when/evidence/{offset}",
                    f"引用了不存在的 run.id：{ref}",
                )


def _check_commands(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    arch = arch_of(block)
    for position, entrypoint in enumerate(items(arch.get("entrypoints"))):
        _check_portable(
            entrypoint.get("invoke"),
            f"/architecture/entrypoints/{position}/invoke",
            findings,
        )
        e2e = entrypoint.get("e2e")
        _check_portable(
            e2e.get("cmd") if is_dict(e2e) else None,
            f"/architecture/entrypoints/{position}/e2e/cmd",
            findings,
        )
    for position, edge in enumerate(items(arch.get("wiring"))):
        for key in ("e2e", "negative"):
            value = edge.get(key)
            _check_portable(
                value.get("cmd") if is_dict(value) else None,
                f"/architecture/wiring/{position}/{key}/cmd",
                findings,
            )


def _portable(command: str) -> bool:
    tokens = command.split()
    if not tokens or tokens[0] != "{python}":
        return False
    if "~" in command:
        return False
    for token in tokens:
        if token.startswith("/") or token.startswith("\\") or re.search(r"[A-Za-z]:[\\/]", token):
            return False
        if ".." in token.split("/"):
            return False
    return True


def _check_portable(command: Any, path: str, findings: list[dict[str, str]]) -> None:
    if not nonempty(command):
        return
    if not _portable(command):
        add(
            findings,
            "E_CMD_NOT_PORTABLE",
            path,
            "命令必须以 {python} 开头，路径用仓库相对 POSIX，不含盘符、绝对路径、~ 或裸 python/pytest",
        )


def _check_forbidden(value: Any, findings: list[dict[str, str]]) -> None:
    if not is_list(value):
        return
    for offset, item in enumerate(value):
        if not _repo_relative(item):
            add(
                findings,
                "E_FORBIDDEN_INVALID",
                f"/forbidden/{offset}",
                "forbidden 只能是仓库相对 POSIX glob（无盘符、无前导 /、无 ..）",
            )


def _repo_relative(value: Any) -> bool:
    if not nonempty(value) or "\\" in value or "~" in value:
        return False
    if value.startswith("/") or re.match(r"[A-Za-z]:", value):
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))
