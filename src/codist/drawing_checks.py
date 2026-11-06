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

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from .canonical import sha256_hex
from .drawing_arch import check_architecture, check_wiring
from .drawing_arch_pin import check_arch_pin, check_impact_gate
from .drawing_artifact import check_artifacts
from .drawing_graph import (
    check_cross_dependency,
    check_graph,
    check_skipped_dependency,
    check_traces,
)
from .drawing_parse import parse_document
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
    is_str,
    items,
    nonempty,
    run_ok,
    tasks_of,
    drawing_hash,
)
from .drawing_task import check_task_contracts
from .declarations import schema_version
from .ownership import handover_entries, modules_of, registered_ids
from .plan_model import SkipStateError, fold_skips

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
    ledger_events: Iterable[dict[str, Any]] | None = None,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
    as_if_version: int | None = None,
    resolve_target: Callable[[str], Any] | None = None,
    root: str | Path = ".",
    advisories: list[str] | None = None,
) -> None:
    """按“图 → 追溯 → 架构 → 接线 → 步骤”顺序执行全部语义检查。

    ``@3`` 起再跑严判层（REQ-62 交付物追溯、REQ-69 自证一致性）；``@2`` 及更早
    只读兼容（C-1）。``@4`` 再加引用校验（``referenced_drawings`` 是被引用图的
    可读产物，``registry_entries`` 是 ``drawings/REGISTRY.json`` 的条目；后者为
    ``None`` 时跳过“已注册”核对，表驱动测试用）。

    ``as_if_version`` 只改**版本门**：``audit`` 用它给 ``@2`` 老图按 ``@4`` 规则体检，
    块本身（含 ``schema`` 与 ``drawing_hash``）一字不动。``ledger_events`` 是已校验
    事件；重开后只许 repair/fix-only、已受理任务的 traces/断言不可改（REQ-74）这条
    判据只读它，``None`` 表示“没有可核验事件”，规则不猜。

    ``root`` 是仓库根；RUN-DEBT 只从它定位。``advisories`` 收集
    ``drawing check`` 的豁免提示行（stdout 提示，不是 finding，不改退出码）。
    """
    check_graph(block, findings)
    # REQ-36 / AC-53：跨图依赖的目标图/任务存在性与全局环；REQ-40 / AC-56：skipped 依赖。
    check_cross_dependency(block, findings, cross_drawings)
    check_skip_state(block, findings, ledger_events, cross_drawings)
    check_traces(block, prd_block, findings)
    check_architecture(block, findings)
    check_wiring(block, findings)
    check_steps(block, findings)
    check_task_contracts(
        block,
        findings,
        as_if_version=as_if_version,
        root=root,
        advisories=advisories,
    )
    version = (
        as_if_version if as_if_version is not None else schema_version(block.get("schema"))
    )
    # REQ-82 / AC-101：@6 的 ARCH pin 是语义门；@1–@5 没有 pin，整段不判（只读兼容）。
    check_arch_pin(
        block, findings, root=root, events=ledger_events, as_if_version=version
    )
    # REQ-98 / REQ-100：影响面 hold、评审占位、复验债务（只在生效点之后判）。
    check_impact_gate(
        block, findings, root=root, events=ledger_events, as_if_version=version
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
    # REQ-74：重开后的写权边界与普通注册不是同一套门，事件为 ``None`` 时整段不判。
    check_reopen(block, findings, ledger_events, root)


check_all = run_checks


def check_skip_state(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    events: Iterable[dict[str, Any]] | None = None,
    cross_drawings: Mapping[str, Mapping[str, Any]] | None = None,
) -> None:
    """REQ-40：``task.skipped`` / ``task.resumed`` 的 fold 与 skipped 依赖。

    ``events`` 为 ``None`` 时没有可核验事实，整段不判；事件 fold 不了（复活
    superseded、缺 ``superseded_by`` 或授权字段）就是把 skip 语义写坏了，报
    ``E_DEPEND_SKIPPED`` 并停在结构化的拒绝上，不让坏序列静默过关。
    """
    if events is None:
        return
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    try:
        skips = fold_skips(list(events), drawing_id)
    except SkipStateError as exc:
        add(
            findings,
            "E_DEPEND_SKIPPED",
            "/ledger",
            f"skip/resume 事件无法 fold：{exc}",
        )
        return
    check_skipped_dependency(block, findings, skips, cross_drawings)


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


# ---------------------------------------------------------------- 重开（REQ-74）

#: 重开后允许新增的任务类别。``fix`` 是重开前就有的旧拼写，重开后必须写
#: ``fix-only`` 或 ``repair``，让“这是冻结后的修复”在机器块里可判。
REOPEN_TASK_KINDS = frozenset({"repair", "fix-only"})


@dataclass(frozen=True, slots=True)
class ReopenState:
    """一张图在事件流水里的收口/重开状态快照（按事件顺序，不按 seq 猜）。"""

    closed: bool
    reopened: bool
    closed_revision: int | None
    reopen_count: int
    closed_event: Mapping[str, Any] | None
    reopened_event: Mapping[str, Any] | None


def reopen_state(
    block: Mapping[str, Any], events: Iterable[dict[str, Any]] | None
) -> ReopenState:
    """``drawing.closed`` / ``drawing.reopened`` 的最后一次先后关系。

    只看本图 ``drawing_id`` 的事件；``reopened`` 表示“最近一次收口之后又发生了重开”，
    也就是本图重新取得写权。重开次数用于 REQ-39 的预算（默认 3）。
    """
    drawing_id = block.get("drawing_id") if is_dict(block) else None
    if not is_str(drawing_id):
        return ReopenState(False, False, None, 0, None, None)
    last_close: tuple[int, Mapping[str, Any]] | None = None
    last_reopen: tuple[int, Mapping[str, Any]] | None = None
    reopens = 0
    for index, event in enumerate(events or ()):
        if not is_dict(event):
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        # 账本事件带 seq；测试/调用方给的事件可能没有 seq，退回列表顺序。
        # 取**最大** order，而不是最后一个元素：列表顺序与 seq 不一致时也要按 seq 判。
        order = event.get("seq") if is_int(event.get("seq")) else index
        if event.get("type") == "drawing.closed":
            if last_close is None or order >= last_close[0]:
                last_close = (order, payload)
        elif event.get("type") == "drawing.reopened":
            if last_reopen is None or order >= last_reopen[0]:
                last_reopen = (order, payload)
            reopens += 1
    reopened = last_reopen is not None and (
        last_close is None or last_reopen[0] > last_close[0]
    )
    revision = last_close[1].get("revision") if last_close is not None else None
    return ReopenState(
        closed=last_close is not None,
        reopened=reopened,
        closed_revision=revision if is_int(revision) else None,
        reopen_count=reopens,
        closed_event=last_close[1] if last_close is not None else None,
        reopened_event=last_reopen[1] if last_reopen is not None else None,
    )


def _task_map(tasks: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in items(tasks):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id not in result:
            result[task_id] = task
    return result


def _canonical(value: Any) -> str:
    """字段比较口径：键序无关、数组顺序有关；缺失与 ``null`` 视为同一形状。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _validated_payloads(
    events: Iterable[dict[str, Any]] | None, drawing_id: str, revision: int
) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for event in events or ():
        if not is_dict(event) or event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload")
        if (
            is_dict(payload)
            and payload.get("drawing_id") == drawing_id
            and payload.get("revision") == revision
        ):
            result.append(payload)
    return result


def _closed_tasks(
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    drawing_id: str,
    revision: int | None,
) -> dict[str, dict[str, Any]] | None:
    """收口 revision 的已注册任务表；产物缺失/不可信时返回 ``None``（fail-closed）。

    只认 ``drawings/<id>.rev<rev>.json``，并且字节 ``sha256`` 与 ``drawing_hash`` 都必须
    对得上该 ``(id, rev)`` 的 ``drawing.validated``，不能拿改过的产物当“收口版本”。
    """
    if not is_int(revision):
        return None
    path = Path(root) / "drawings" / f"{drawing_id}.rev{revision}.json"
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return None
    if (
        not is_dict(data)
        or data.get("drawing_id") != drawing_id
        or data.get("revision") != revision
        or not is_str(data.get("drawing_hash"))
    ):
        return None
    digest = sha256_hex(raw)
    payloads = _validated_payloads(events, drawing_id, revision)
    if not any(
        payload.get("json_hash") == digest
        and payload.get("drawing_hash") == data["drawing_hash"]
        for payload in payloads
    ):
        return None
    return _task_map(data.get("tasks"))


def _accepted_task_ids(
    events: Iterable[dict[str, Any]] | None, drawing_id: str
) -> set[str]:
    """已受理任务（``task.accepted``）；缺 ``drawing_id`` 时按 plan_model 的旧口径归本图。"""
    result: set[str] = set()
    for event in events or ():
        if not is_dict(event) or event.get("type") != "task.accepted":
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        task_id = payload.get("task_id")
        if not is_str(task_id):
            task_id = (event.get("object") or {}).get("id") if is_dict(event.get("object")) else None
        owner = payload.get("drawing_id")
        if is_str(task_id) and owner in (None, drawing_id):
            result.add(task_id)
    return result


def _authentic_closed_handover(
    root: str | Path,
    events: Iterable[dict[str, Any]] | None,
    drawing_id: str,
    revision: int | None,
) -> list[dict[str, Any]] | None:
    """旧收口事件没有 ``handover`` 快照时，从**已注册正文**补回写权去向。

    只认 ``drawing_hash`` 与该 ``(id, rev)`` 的 ``drawing.validated`` 相符的正文：
    ``drawings/<id>.md``（未升版）或 ``drawings/archive/<id>.rev<rev>.md``（历史快照）。
    两处都拿不到可信正文时返回 ``None``，由调用方 fail-closed。
    """
    if not is_int(revision):
        return None
    payloads = _validated_payloads(events, drawing_id, revision)
    if not payloads:
        return None
    candidates = [
        Path(root) / "drawings" / f"{drawing_id}.md",
        Path(root) / "drawings" / "archive" / f"{drawing_id}.rev{revision}.md",
    ]
    for path in candidates:
        try:
            block, errors = parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if block is None or errors:
            continue
        if block.get("drawing_id") != drawing_id or block.get("revision") != revision:
            continue
        try:
            digest = drawing_hash(block)
        except (TypeError, ValueError, KeyError):
            continue
        if not any(payload.get("drawing_hash") == digest for payload in payloads):
            continue
        return [
            {
                "module": entry.module,
                "to_drawing": entry.to_drawing,
                "to_task": entry.to_task,
                "capability_ref": entry.capability_ref,
            }
            for entry in handover_entries(block)
        ]
    return None


def _reclaim_modules(
    block: Mapping[str, Any],
    state: ReopenState,
    events: Iterable[dict[str, Any]] | None,
    root: str | Path,
    drawing_id: str,
) -> tuple[dict[str, Mapping[str, Any]], bool]:
    """收口时已交给别的图/任务的模块 → ``(移交条目, 是否可证)``。

    首选收口事件里的 ``handover`` 快照；旧事件没有快照时只从**已注册正文**补，
    补不到就返回 ``verified=False``，由调用方 fail-closed（不拿本图自述当依据）。
    """
    handed: dict[str, Mapping[str, Any]] = {}
    snapshot = state.closed_event.get("handover") if is_dict(state.closed_event) else None
    source: list[Any]
    if isinstance(snapshot, list):
        source = snapshot
        verified = True
    else:
        historical = _authentic_closed_handover(
            root, events, drawing_id, state.closed_revision
        )
        if historical is None:
            return handed, False
        source = historical
        verified = True
    try:
        registered = registered_ids(root)
    except (OSError, RuntimeError, ValueError):  # pragma: no cover - 防御性
        registered = set()
    for item in source:
        if not is_dict(item):
            continue
        module, target = item.get("module"), item.get("to_drawing")
        # 只有承接图已注册，移交才真的生效（与 ownership 的规则一致）。
        if is_str(module) and is_str(target) and target != drawing_id and target in registered:
            handed.setdefault(module, item)
    return handed, verified


def _approved_reclaims(
    events: Iterable[dict[str, Any]] | None, drawing_id: str, revision: int | None
) -> set[str]:
    """账本里为“收回已移交模块”发出的 operator 批准（``operator.override``）。

    形状：``payload.scope = {drawing_id, module[, revision]}``，且 ``reason`` /
    ``capability_ref`` 非空。只认**最近一次重开之后**的批准（之前的批准已用掉/过期）。
    图内自述的 ``capability_ref`` 不是批准事实，只有账本事件才是。
    """
    events = list(events or ())
    reopen_order: int | None = None
    for index, event in enumerate(events):
        if not is_dict(event) or event.get("type") != "drawing.reopened":
            continue
        payload = event.get("payload")
        if not is_dict(payload) or payload.get("drawing_id") != drawing_id:
            continue
        order = event.get("seq") if is_int(event.get("seq")) else index
        reopen_order = order if reopen_order is None else max(reopen_order, order)
    approved: set[str] = set()
    for index, event in enumerate(events):
        if not is_dict(event) or event.get("type") != "operator.override":
            continue
        order = event.get("seq") if is_int(event.get("seq")) else index
        if reopen_order is not None and order <= reopen_order:
            continue
        payload = event.get("payload")
        if not is_dict(payload):
            continue
        scope = payload.get("scope")
        if not is_dict(scope) or scope.get("drawing_id") != drawing_id:
            continue
        scoped_revision = scope.get("revision")
        if is_int(scoped_revision) and scoped_revision != revision:
            continue
        module = scope.get("module")
        if not is_str(module) or not module.strip():
            continue
        if not is_str(payload.get("reason")) or not payload["reason"].strip():
            continue
        if not is_str(payload.get("capability_ref")) or not payload["capability_ref"].strip():
            continue
        approved.add(module)
    return approved


def _check_reclaim(
    block: Mapping[str, Any],
    findings: list[dict[str, str]],
    state: ReopenState,
    events: Iterable[dict[str, Any]] | None,
    root: str | Path,
) -> None:
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    handed, verified = _reclaim_modules(block, state, events, root, drawing_id)
    modules = modules_of(dict(block))
    if not verified:
        if modules:
            add(
                findings,
                "E_REOPEN_OWNER_RECLAIM",
                "/handover",
                "收口事件没有写权去向快照，且找不到该收口 revision 的可信正文；"
                "无法证明重开后没有抢回已交模块。先补 handover 快照或写 operator 新移交记录",
            )
        return
    if not handed:
        return
    current = handover_entries(dict(block))
    by_module: dict[str, list[Any]] = {}
    for entry in current:
        by_module.setdefault(entry.module, []).append(entry)
    approved = _approved_reclaims(events, drawing_id, state.closed_revision)
    for module in sorted(modules):
        if module not in handed:
            continue
        target = handed[module].get("to_drawing")
        # handover_map 的口径是“同一模块后写的覆盖先写的”：只看最后一条生效条目。
        entries = by_module.get(module, [])
        effective = entries[-1] if entries else None
        if effective is not None and effective.to_drawing != drawing_id:
            # 仍把写权留在别的图（无论承接图是谁）就不是抢回。
            continue
        # 显式收回必须两件齐：账本里的 operator 批准 + 指回本图的新 handover。
        if effective is not None and module in approved:
            continue
        add(
            findings,
            "E_REOPEN_OWNER_RECLAIM",
            f"/architecture/modules/{module}",
            f"模块 {module} 已移交给 {target}，重开的图不能直接抢回；"
            "要收回必须写新的 handover（to_drawing=本图）并留一条 "
            "operator.override（scope={drawing_id, module}，含 reason/capability_ref）",
        )


def check_reopen(
    block: dict[str, Any],
    findings: list[dict[str, str]],
    events: Iterable[dict[str, Any]] | None = None,
    root: str | Path = ".",
) -> None:
    """REQ-74 的重开后写权边界：repair/fix-only、已受理不可改、不抢回已交模块。

    ``events`` 为 ``None`` 时整段不判（调用方没有可核验的账本事实）。``root`` 只用于
    读收口 revision 的已注册产物与 ``handover``；不看进程 cwd。
    """
    if events is None:
        return
    state = reopen_state(block, events)
    if not state.reopened:
        return
    drawing_id = block.get("drawing_id")
    if not is_str(drawing_id):
        return
    previous = _closed_tasks(root, events, drawing_id, state.closed_revision)
    accepted = _accepted_task_ids(events, drawing_id)
    current = _task_map(block.get("tasks"))
    if previous is None:
        add(
            findings,
            "E_REOPEN_ACCEPTED_CHANGED",
            "/tasks",
            f"读不到收口版本 {drawing_id} rev{state.closed_revision} 的已注册产物，"
            "无法证明重开后没有改写已受理任务",
        )
    else:
        for task_id in sorted(accepted):
            if task_id not in current:
                add(
                    findings,
                    "E_REOPEN_ACCEPTED_CHANGED",
                    "/tasks",
                    f"已受理任务 {task_id} 在重开后的图纸里被删掉；已受理任务不能删",
                )
        positions = {
            task.get("task_id"): position
            for position, task in enumerate(items(block.get("tasks")))
            if is_str(task.get("task_id"))
        }
        for task_id, task in current.items():
            position = positions.get(task_id)
            if task_id not in previous:
                kind = task.get("kind")
                if kind not in REOPEN_TASK_KINDS:
                    add(
                        findings,
                        "E_REOPEN_TASK_KIND",
                        f"/tasks/{position}/kind",
                        f"重开后新增任务 {task_id} 的 kind={kind!r}；"
                        "重开只允许加 repair / fix-only 任务",
                    )
                continue
            if task_id not in accepted:
                continue
            previous_task = previous[task_id]
            changed = sorted(
                key
                for key in set(previous_task) | set(task)
                if _canonical(previous_task.get(key)) != _canonical(task.get(key))
            )
            if changed:
                add(
                    findings,
                    "E_REOPEN_ACCEPTED_CHANGED",
                    f"/tasks/{position}",
                    f"已受理任务 {task_id} 的 {' / '.join(changed)} 与收口版本不同；"
                    "重开后被受理任务整体冻结（traces/断言/步骤/交付物都不能改）",
                )
    _check_reclaim(block, findings, state, events, root)

