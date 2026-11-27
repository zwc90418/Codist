"""产物闭包（L1.5，REQ-71 / AC-90）：谁生产、谁消费、顺序是否成立。

设计见 ``docs/M2-EXECUTABILITY-DESIGN.md`` §3.8。四类索引互相独立：

- **生产者**：显式 ``deliverables[].produces`` 最权威；``architecture.entrypoints``
  的每个入口隐式生产 ``{kind:"entrypoint", ref:EP-xx}``（生产者是 ``created_by``）；
  任务的 ``declarations.authority_of`` 隐式生产 ``{kind:"symbol", ref:模块#符号}``
  与 ``{kind:"module", ref:模块id}``（生产者是该任务）。隐式生产者只用来回答
  “这个消费找得到生产者”，**不参与**“产物无人消费”判定——否则每个入口/符号都会
  被报成无人消费。
- **消费者**：显式 ``deliverables[].consumes`` / ``entrypoints[].consumes`` 永远参与；
  步骤消费从 ``run.cmd`` 派生（``unittest`` 的测试目标 → ``test``；``-m 模块`` →
  ``module`` 与归一化后的 ``command``）。派生消费只在图里**已有同名生产者**时才
  参与依赖/顺序判定，避免把“跑了一个普通测试”误报成“消费了无人生产的产物”。
- **顺序**：跨任务看 ``depends_on`` 依赖闭包（生产者必须在闭包里）；同任务自证
  必须有 ``produces[].step`` 证据——派生步骤消费要求 step **严格早于**消费步骤，
  显式交付物级消费要求存在任意 step 证据；同一步既生产又消费不算证据。
  每个消费事实至少要有一个“闭包内其他任务”或“本任务合规 step”的生产者。
- **豁免**：``deliverables[].not_consumed{owner,reason}`` 只能豁免“该交付物的产物
  没有消费者”，且豁免本身必须作为 warning 露出，不许静默放过。

只读机器块；``@2`` 及更早版本不跑这一层（C-1：新规则不回溯旧图）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .drawing_schema import (
    add,
    arch_of,
    is_dict,
    is_int,
    is_list,
    is_str,
    items,
    nonempty,
    tasks_of,
)
from .drawing_selfproof import command_key

#: 产物类别的闭集；``produces`` / ``consumes`` 的 ``kind`` 只能取这些值。
ARTIFACT_KINDS = frozenset(
    {"symbol", "module", "entrypoint", "command", "error_code", "test"}
)
_UNITTEST = "unittest"

_ArtifactKey = tuple[str, Any]


@dataclass(frozen=True, slots=True)
class Producer:
    """一个产物的生产者：哪个任务、哪一步（可选）、是否显式声明。"""

    task: str
    step: int | None
    explicit: bool


@dataclass(frozen=True, slots=True)
class Consumer:
    """一个消费事实：哪个任务、消费什么、来自哪一行。

    ``task`` 为 ``None`` 表示消费方无法归属到本图任务（例如入口的 ``created_by``
    不是合法 task_id）；这类消费仍参与“无人生产”判定，但不参与依赖闭包判定。
    """

    task: str | None
    kind: str
    ref: str
    explicit: bool
    derived: bool
    step: int | None
    path: str


def artifact_key(kind: Any, ref: Any) -> _ArtifactKey | None:
    """把 ``{kind, ref}`` 归一化成索引键；形状不合法返回 ``None``。

    ``command`` 用与步骤覆盖一致的 :func:`codist.drawing_selfproof.command_key`
    归一化（去掉 ``{python} -m``、可选段 ``[...]``），其他类别只去首尾空白。
    """
    if not is_str(kind) or kind not in ARTIFACT_KINDS:
        return None
    if not nonempty(ref):
        return None
    text = ref.strip()
    if kind == "command":
        key = command_key(text)
        return (kind, key if key else text)
    return (kind, text)


def _step_number(step: dict[str, Any]) -> int | None:
    value = step.get("n")
    return value if is_int(value) else None


def check_artifact_entries(
    value: Any,
    path: str,
    findings: list[dict[str, str]],
    *,
    allow_step: bool,
    run_ids: set[str] | frozenset[str] = frozenset(),
) -> None:
    """``{kind, ref[, step?]}`` 数组的结构检查；deliverable 与 entrypoint 共用。

    结构错只报结构码（``E_FIELD_MISSING`` / ``E_TYPE_MISMATCH`` /
    ``E_FIELD_UNKNOWN`` / ``E_EVIDENCE_UNKNOWN``），不短路后续条目。
    调用方只在字段**存在**时调用；``null`` 会落到类型检查并报 ``E_TYPE_MISMATCH``。
    """
    if not is_list(value):
        add(findings, "E_TYPE_MISMATCH", path, "产物字段必须是对象数组")
        return
    if not value:
        add(
            findings,
            "E_FIELD_OUT_OF_RANGE",
            path,
            "声明了产物字段就至少写 1 条；没有产物就删掉这个键",
        )
        return
    allowed = {"kind", "ref", "step"} if allow_step else {"kind", "ref"}
    for offset, entry in enumerate(value):
        sub = f"{path}/{offset}"
        if not is_dict(entry):
            add(findings, "E_TYPE_MISMATCH", sub, "产物条目必须是对象 {kind, ref}")
            continue
        for key in entry:
            if key not in allowed:
                add(findings, "E_FIELD_UNKNOWN", f"{sub}/{key}", f"未定义字段 {key}")
        for key in ("kind", "ref"):
            if key not in entry:
                add(findings, "E_FIELD_MISSING", f"{sub}/{key}", f"缺少字段 {key}")
        kind = entry.get("kind")
        if "kind" in entry:
            if not is_str(kind):
                add(findings, "E_TYPE_MISMATCH", f"{sub}/kind", "kind 必须是字符串")
            elif kind not in ARTIFACT_KINDS:
                add(
                    findings,
                    "E_TYPE_MISMATCH",
                    f"{sub}/kind",
                    "kind 只能是 " + " / ".join(sorted(ARTIFACT_KINDS)),
                )
        ref = entry.get("ref")
        if "ref" in entry:
            if not is_str(ref):
                add(findings, "E_TYPE_MISMATCH", f"{sub}/ref", "ref 必须是字符串")
            elif not ref.strip():
                add(findings, "E_FIELD_MISSING", f"{sub}/ref", "ref 不能为空")
        if allow_step and "step" in entry:
            step = entry.get("step")
            if not is_str(step) or not step.strip():
                add(findings, "E_TYPE_MISMATCH", f"{sub}/step", "step 必须是 step.run.id 字符串")
            elif step not in run_ids:
                add(
                    findings,
                    "E_EVIDENCE_UNKNOWN",
                    f"{sub}/step",
                    f"step 引用了本任务不存在的 run.id：{step}",
                )


def _task_map(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for task in tasks_of(block):
        task_id = task.get("task_id")
        if is_str(task_id) and task_id.strip() and task_id not in result:
            result[task_id] = task
    return result


def _depends(task: dict[str, Any]) -> list[str]:
    raw = task.get("depends_on")
    return [item for item in raw if is_str(item)] if is_list(raw) else []


def _closure(task_id: str, tasks: dict[str, dict[str, Any]]) -> set[str]:
    """仅沿 ``depends_on`` 的传递闭包（含自己）；``task_accepted`` 不参与。"""
    result = {task_id}
    pending = list(_depends(tasks.get(task_id, {})))
    while pending:
        current = pending.pop()
        if current in result:
            continue
        result.add(current)
        pending.extend(_depends(tasks.get(current, {})))
    return result


def _sorted_producers(values: set[Producer]) -> tuple[Producer, ...]:
    return tuple(sorted(
        values,
        key=lambda item: (item.task, -1 if item.step is None else item.step, item.explicit),
    ))


def _run_step_numbers(task: dict[str, Any]) -> dict[str, int]:
    """``step.run.id`` → ``steps[].n``；用于把 ``produces[].step`` 换成序号。"""
    result: dict[str, int] = {}
    for step in items(task.get("steps")):
        run = step.get("run") if is_dict(step.get("run")) else {}
        run_id, number = run.get("id"), step.get("n")
        if nonempty(run_id) and is_int(number) and run_id not in result:
            result[run_id] = number
    return result


def producer_index(block: dict[str, Any]) -> dict[_ArtifactKey, tuple[Producer, ...]]:
    """图里全部生产者：显式 ``produces`` + 入口 / 符号 / 模块的隐式生产者。"""
    found: dict[_ArtifactKey, set[Producer]] = {}

    def record(key: _ArtifactKey | None, producer: Producer) -> None:
        if key is not None:
            found.setdefault(key, set()).add(producer)

    for task in tasks_of(block):
        task_id = task.get("task_id")
        if not is_str(task_id) or not task_id.strip():
            continue
        step_numbers = _run_step_numbers(task)
        for deliverable in items(task.get("deliverables")):
            for entry in items(deliverable.get("produces")):
                raw_step = entry.get("step")
                step = step_numbers.get(raw_step) if is_str(raw_step) else None
                record(
                    artifact_key(entry.get("kind"), entry.get("ref")),
                    Producer(task_id, step, True),
                )
        declarations = task.get("declarations") if is_dict(task.get("declarations")) else {}
        symbols = declarations.get("authority_of")
        for symbol in symbols if is_list(symbols) else []:
            if not nonempty(symbol):
                continue
            text = symbol.strip()
            record(artifact_key("symbol", text), Producer(task_id, None, False))
            module = text.split("#", 1)[0].strip()
            if module:
                record(artifact_key("module", module), Producer(task_id, None, False))
    for entry in items(arch_of(block).get("entrypoints")):
        entry_id, creator = entry.get("id"), entry.get("created_by")
        if not nonempty(entry_id) or not nonempty(creator):
            continue
        record(
            artifact_key("entrypoint", entry_id),
            Producer(creator.strip(), None, False),
        )
    return {key: _sorted_producers(values) for key, values in found.items()}


def consumer_index(block: dict[str, Any]) -> list[Consumer]:
    """图里全部消费事实：显式 ``consumes`` + 从步骤命令派生的消费。"""
    result: list[Consumer] = []
    task_ids = set(_task_map(block))

    def record(
        task: str | None,
        kind: Any,
        ref: Any,
        path: str,
        *,
        explicit: bool,
        derived: bool,
        step: int | None,
    ) -> None:
        if artifact_key(kind, ref) is None:
            return
        result.append(Consumer(
            task=task,
            kind=kind,
            ref=ref.strip() if is_str(ref) else str(ref),
            explicit=explicit,
            derived=derived,
            step=step,
            path=path,
        ))

    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id")
        owner = task_id if is_str(task_id) and task_id.strip() else None
        for offset, deliverable in enumerate(items(task.get("deliverables"))):
            for index, entry in enumerate(items(deliverable.get("consumes"))):
                record(
                    owner,
                    entry.get("kind"),
                    entry.get("ref"),
                    f"/tasks/{position}/deliverables/{offset}/consumes/{index}",
                    explicit=True,
                    derived=False,
                    step=None,
                )
        for offset, step in enumerate(items(task.get("steps"))):
            run = step.get("run") if is_dict(step.get("run")) else {}
            command = run.get("cmd")
            if not nonempty(command):
                continue
            key = command_key(command)
            if not key:
                continue
            module, targets, _options = key
            path = f"/tasks/{position}/steps/{offset}/run/cmd"
            number = _step_number(step)
            if module == _UNITTEST:
                for target in targets:
                    record(owner, "test", target, path,
                           explicit=False, derived=True, step=number)
            else:
                record(owner, "module", module, path,
                       explicit=False, derived=True, step=number)
            record(owner, "command", command, path,
                   explicit=False, derived=True, step=number)

    for position, entry in enumerate(items(arch_of(block).get("entrypoints"))):
        creator = entry.get("created_by")
        owner = creator.strip() if nonempty(creator) and creator.strip() in task_ids else None
        for index, item in enumerate(items(entry.get("consumes"))):
            record(
                owner,
                item.get("kind"),
                item.get("ref"),
                f"/architecture/entrypoints/{position}/consumes/{index}",
                explicit=True,
                derived=False,
                step=None,
            )
    return result


def _traced(task: dict[str, Any], key: str) -> list[str]:
    traces = task.get("traces") if is_dict(task.get("traces")) else {}
    value = traces.get(key)
    return [item for item in value if is_str(item)] if is_list(value) else []


def _exemption(deliverable: dict[str, Any]) -> tuple[str, str] | None:
    """有效豁免：``not_consumed`` 是对象且 owner/reason 都非空。形状错由结构层报。"""
    value = deliverable.get("not_consumed")
    if not is_dict(value):
        return None
    owner, reason = value.get("owner"), value.get("reason")
    if not nonempty(owner) or not nonempty(reason):
        return None
    return owner.strip(), reason.strip()


def _check_unproduced(
    consumers: list[Consumer],
    producers: dict[_ArtifactKey, tuple[Producer, ...]],
    findings: list[dict[str, str]],
) -> None:
    """显式消费必须找得到生产者；派生消费找不到生产者时保持沉默。"""
    seen: set[tuple[str, _ArtifactKey]] = set()
    for consumer in consumers:
        if not consumer.explicit:
            continue
        key = artifact_key(consumer.kind, consumer.ref)
        if key is None or key in producers:
            continue
        if (consumer.path, key) in seen:
            continue
        seen.add((consumer.path, key))
        who = consumer.task if consumer.task is not None else "入口"
        add(
            findings,
            "E_ARTIFACT_UNPRODUCED",
            consumer.path,
            f"{who} 显式消费的产物 {consumer.kind}:{consumer.ref} 在图里没有生产者"
            "（显式 produces / 入口 / authority 符号都没有它）",
        )


def _same_task_evidence(consumer: Consumer, same: list[Producer]) -> bool:
    """本任务的生产者是否给出合规的 ``produces[].step`` 证据。

    派生步骤消费要求 ``step`` **严格早于**消费步骤；显式交付物级消费没有步骤号，
    落在全部步骤之后，只要有任意 ``produces[].step`` 即成立。隐式生产者没有 step，
    不算证据。
    """
    steps = [owner.step for owner in same if owner.explicit and owner.step is not None]
    if consumer.derived:
        if consumer.step is None:
            return False
        return any(step < consumer.step for step in steps)
    return bool(steps)


def _check_consumption(
    block: dict[str, Any],
    consumers: list[Consumer],
    producers: dict[_ArtifactKey, tuple[Producer, ...]],
    findings: list[dict[str, str]],
) -> None:
    """每个消费事实至少要有**一个真正可用的生产者**，多生产者时逐个候选判定。

    - 闭包内的其他任务生产者 → 通过；
    - 否则本任务有合规 ``produces[].step`` 证据 → 通过；
    - 否则若有闭包外的其他任务生产者 → ``E_CONSUME_OUTSIDE_DEPENDENCY``；
    - 否则（只有本任务生产者、没有合规证据）→ ``E_STEP_CONSUMES_BEFORE_PRODUCE``。

    每个 consumer 只报一条：不会因为“本任务也生产”就跳过外部依赖，也不会因为
    “外部也生产”就跳过同任务自证。
    """
    tasks = _task_map(block)
    closures = {task_id: _closure(task_id, tasks) for task_id in tasks}
    seen: set[tuple[str, _ArtifactKey]] = set()
    for consumer in consumers:
        if consumer.task is None or consumer.task not in tasks:
            continue
        key = artifact_key(consumer.kind, consumer.ref)
        if key is None:
            continue
        owners = producers.get(key, ())
        if not owners:
            continue  # 无人生产由显式消费的 E_ARTIFACT_UNPRODUCED 报；派生消费不报
        closure = closures[consumer.task]
        same = [owner for owner in owners if owner.task == consumer.task]
        outside = [
            owner for owner in owners
            if owner.task != consumer.task and owner.task not in closure
        ]
        if any(owner.task != consumer.task and owner.task in closure for owner in owners):
            continue
        if _same_task_evidence(consumer, same):
            continue
        if (consumer.path, key) in seen:
            continue
        seen.add((consumer.path, key))
        if outside:
            names = "、".join(sorted({owner.task for owner in outside}))
            if consumer.derived:
                message = (
                    f"任务 {consumer.task} 的步骤消费了后置任务 {names} 才生产的产物 "
                    f"{consumer.kind}:{consumer.ref}；把 {names} 加进 depends_on，"
                    "或把该步骤移到它之后"
                )
            else:
                message = (
                    f"任务 {consumer.task} 消费的产物 {consumer.kind}:{consumer.ref} 由 {names} 生产，"
                    "但生产者不在 depends_on 闭包里"
                )
            add(findings, "E_CONSUME_OUTSIDE_DEPENDENCY", consumer.path, message)
            continue
        if consumer.derived:
            where = f"步骤 {consumer.step}"
            evidence = "没有早于消费步骤的 produces[].step 证据"
        else:
            where = "交付物 consumes"
            evidence = "同一任务自证，且没有 produces[].step 证据"
        add(
            findings,
            "E_STEP_CONSUMES_BEFORE_PRODUCE",
            consumer.path,
            f"任务 {consumer.task} 的{where}消费本任务自己生产的 "
            f"{consumer.kind}:{consumer.ref}：{evidence}；先生产再消费，或把该产物交给"
            "上游任务生产",
        )


def _check_unused(
    block: dict[str, Any],
    consumers: list[Consumer],
    findings: list[dict[str, str]],
) -> None:
    """显式 ``produces`` 的产物必须有消费者，否则拒；有效豁免降为 warning。"""
    consumed = {
        key
        for consumer in consumers
        if (key := artifact_key(consumer.kind, consumer.ref)) is not None
    }
    for position, task in enumerate(tasks_of(block)):
        for offset, deliverable in enumerate(items(task.get("deliverables"))):
            unused: list[tuple[int, dict[str, Any], _ArtifactKey]] = []
            for index, entry in enumerate(items(deliverable.get("produces"))):
                key = artifact_key(entry.get("kind"), entry.get("ref"))
                if key is None or key in consumed:
                    continue
                unused.append((index, entry, key))
            if not unused:
                continue
            exemption = _exemption(deliverable)
            if exemption is not None:
                owner, reason = exemption
                label = deliverable.get("id") if nonempty(deliverable.get("id")) else f"#{offset}"
                add(
                    findings,
                    "W_ARTIFACT_UNUSED_EXEMPT",
                    f"/tasks/{position}/deliverables/{offset}/not_consumed",
                    f"交付物 {label} 的产物无人消费已豁免：owner={owner}，reason={reason}",
                )
                continue
            for index, entry, key in unused:
                label = deliverable.get("id") if nonempty(deliverable.get("id")) else f"#{offset}"
                add(
                    findings,
                    "E_ARTIFACT_UNUSED",
                    f"/tasks/{position}/deliverables/{offset}/produces/{index}",
                    f"交付物 {label} 生产的产物 {entry.get('kind')}:{entry.get('ref')} "
                    "没有任何消费者（显式 consumes / 步骤派生 / 入口 consumes）",
                )


def _check_trace_without_artifact(
    block: dict[str, Any], findings: list[dict[str, str]]
) -> None:
    """声明了显式 ``produces`` 的任务，traces 的每条 REQ 都要被某个产出交付物回指。"""
    for position, task in enumerate(tasks_of(block)):
        producers = [
            deliverable
            for deliverable in items(task.get("deliverables"))
            if any(
                artifact_key(entry.get("kind"), entry.get("ref")) is not None
                for entry in items(deliverable.get("produces"))
            )
        ]
        if not producers:
            continue
        claimed: set[str] = set()
        for deliverable in producers:
            refs = deliverable.get("req_refs")
            if is_list(refs):
                claimed.update(item.strip() for item in refs if nonempty(item))
        task_id = task.get("task_id") if nonempty(task.get("task_id")) else f"#{position}"
        for offset, req in enumerate(_traced(task, "req_refs")):
            if req.strip() in claimed:
                continue
            add(
                findings,
                "E_TRACE_WITHOUT_ARTIFACT",
                f"/tasks/{position}/traces/req_refs/{offset}",
                f"任务 {task_id} 认领了 {req}，但没有任何带 produces 的交付物回指它；"
                "要么给它加一条产物，要么把这条 REQ 从 traces 摘掉",
            )


def _declares_artifacts(task: dict[str, Any]) -> bool:
    for deliverable in items(task.get("deliverables")):
        for key in ("produces", "consumes"):
            value = deliverable.get(key)
            if is_list(value) and any(is_dict(entry) for entry in value):
                return True
    return False


def _check_order_declared_only(
    block: dict[str, Any],
    consumers: list[Consumer],
    producers: dict[_ArtifactKey, tuple[Producer, ...]],
    findings: list[dict[str, str]],
) -> None:
    """``depends_on`` 的边应当有产物消费背书；只对声明了产物字段的任务判。"""
    tasks = _task_map(block)
    for position, task in enumerate(tasks_of(block)):
        task_id = task.get("task_id")
        if not is_str(task_id) or not task_id.strip() or not _declares_artifacts(task):
            continue
        consumed = {
            key
            for consumer in consumers
            if consumer.task == task_id
            and (key := artifact_key(consumer.kind, consumer.ref)) is not None
        }
        for offset, dep in enumerate(_depends(task)):
            if dep not in tasks:
                continue  # E_DEPENDS_UNKNOWN 已报
            produced = {
                key
                for key, owners in producers.items()
                if any(owner.task == dep for owner in owners)
            }
            if consumed & produced:
                continue
            add(
                findings,
                "W_ORDER_DECLARED_ONLY",
                f"/tasks/{position}/depends_on/{offset}",
                f"任务 {task_id} 依赖 {dep} 只写在 depends_on 里，没有对应的产物消费关系；"
                "声明顺序不能自证，补一条 consumes 或在评审里说明",
            )


def check_artifacts(block: dict[str, Any], findings: list[dict[str, str]]) -> None:
    """REQ-71：产物闭包的六条判定，逐条独立报。"""
    for position, entry in enumerate(items(arch_of(block).get("entrypoints"))):
        if "consumes" not in entry:
            continue
        check_artifact_entries(
            entry["consumes"],
            f"/architecture/entrypoints/{position}/consumes",
            findings,
            allow_step=False,
        )
    producers = producer_index(block)
    consumers = consumer_index(block)
    _check_unproduced(consumers, producers, findings)
    _check_consumption(block, consumers, producers, findings)
    _check_unused(block, consumers, findings)
    _check_trace_without_artifact(block, findings)
    _check_order_declared_only(block, consumers, producers, findings)
