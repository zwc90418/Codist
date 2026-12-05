"""``next`` 的纯判定：阶段、唯一建议动作、skill 与阶段缺口（REQ-32 / REQ-102）。

本模块是 **domain 纯函数**：不读文件、不取墙钟、不写账本。调用方把只读事实
整理成 ``facts``，这里只按事实排序与判定，因此同一份事实两次输出的字节相同。

``facts`` 由 ``next.collect_facts`` 提供，缺省值按“未知”处理。

阶段判定只按已注册事实的前后顺序推进；预检一次性返回该阶段全部缺口，按
``(kind, object, reason)`` 排序，不依赖目录遍历顺序或当前时间。
"""

from __future__ import annotations

from typing import Any, Mapping

from . import plan_model

PREFLIGHT_SCHEMA = "codist/next-preflight@1"

#: 阶段只有这七档；``done`` 表示当前里程碑已收口。
STAGES = ("prd", "arch", "milestones", "drawing", "dispatch", "close", "done")

#: 五片 skill + 路由片（REQ-30）的阶段归属。skill 文件尚未全部落盘时，
#: 这里给出的仍是稳定路由 id，由 doctor 将来核对 skill 与工具是否漂移。
SKILLS = {
    "prd": "codist-prd",
    "arch": "codist-arch",
    "milestones": "codist-milestones",
    "drawing": "codist-drawing",
    "dispatch": "codist-supervisor",
    "close": "codist-supervisor",
    "done": "codist-supervisor",
}

#: 缺口的五类制品（REQ-102）：评审记录、占位、干跑、上游 pin、影响面记录。
MISSING_KINDS = (
    "review_record",
    "placeholder",
    "dry_run",
    "upstream_pin",
    "impact_record",
)

def _sequence(value: Any) -> list[Any]:
    return list(value) if isinstance(value, (list, tuple)) else []


def _task_done(state: Any) -> bool:
    return state in ("accepted", "skipped")


def _dep_context(facts: Mapping[str, Any]) -> tuple[dict[str, Any], str, dict[str, Any], set[str], dict[str, dict[str, Any]]]:
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else ""
    states = facts.get("task_states") if isinstance(facts.get("task_states"), dict) else {}
    accepted = {ref for tid, st in states.items() if isinstance(tid, str) and st == "accepted"
                for ref in ((tid, plan_model.qualified(drawing_id, tid)) if drawing_id else (tid,))}
    if isinstance(raw := facts.get("accepted_tasks"), (list, tuple, set, frozenset)):
        accepted.update(item for item in raw if isinstance(item, str))
    skips = {k: v for k, v in raw_s.items() if isinstance(k, str) and isinstance(v, dict)} if isinstance(raw_s := facts.get("skips"), dict) else {}
    return drawing, drawing_id, states, accepted, skips


def _pending_task(facts: Mapping[str, Any]) -> dict[str, Any] | None:
    drawing, drawing_id, states, _, skips = _dep_context(facts)
    for task in _sequence(drawing.get("tasks")):
        task_id = task.get("task_id") if isinstance(task, dict) else None
        if isinstance(task_id, str) and not _task_done(states.get(task_id)) and not (drawing_id and plan_model.qualified(drawing_id, task_id) in skips):
            return task
    return None


def _dep_done(dep: Any, accepted: set[str], drawing_id: str, skips: dict[str, dict[str, Any]]) -> bool:
    target, err = plan_model.resolve_dependency(dep, drawing_id, skips)
    node = plan_model.split_ref(target, drawing_id) if err is None else None
    return bool(node) and plan_model.qualified(*node) not in skips and plan_model.dependency_met(target, drawing_id, accepted)


def _ready_task(facts: Mapping[str, Any]) -> dict[str, Any] | None:
    """按 ``depends_on`` 选第一个真正可派工的任务；依赖未受理的不算。"""
    drawing, drawing_id, states, accepted, skips = _dep_context(facts)
    done = {task_id for task_id, state in states.items() if _task_done(state)}
    for task in _sequence(drawing.get("tasks")):
        task_id = task.get("task_id") if isinstance(task, dict) else None
        if not isinstance(task_id, str) or task_id in done or (drawing_id and plan_model.qualified(drawing_id, task_id) in skips):
            continue
        if all(_dep_done(dep, accepted, drawing_id, skips) for dep in task.get("depends_on") or []):
            return task
    return None


def _missing_deps(facts: Mapping[str, Any], task: Mapping[str, Any]) -> list[str]:
    _, drawing_id, _, accepted, skips = _dep_context(facts)
    return sorted(
        dep for dep in task.get("depends_on") or []
        if isinstance(dep, str) and not _dep_done(dep, accepted, drawing_id, skips)
    )


def select_stage(facts: Mapping[str, Any]) -> str:
    """按已注册事实的前后顺序选阶段；不读墙钟、不缓存。"""
    if not isinstance(facts.get("prd"), dict):
        return "prd"
    if not isinstance(facts.get("arch"), dict):
        return "arch"
    if not isinstance(facts.get("milestones"), dict):
        return "milestones"
    if not isinstance(facts.get("drawing"), dict):
        return "drawing"
    if facts.get("drawing_drift") is True:
        return "dispatch"
    if facts.get("milestone_closed") is True:
        return "done"
    if facts.get("current_task") or _pending_task(facts) is not None:
        return "dispatch"
    return "close"


def skill_for(stage: str) -> str:
    """阶段对应的 skill 路由 id；未知阶段按督导片处理，不静默返回空。"""
    return SKILLS.get(stage, "codist-supervisor")


def unique_action(stage: str, facts: Mapping[str, Any]) -> str:
    """唯一建议动作：一句话、一个动词，不同时给多个可执行下一步。"""
    if stage == "prd":
        target = facts.get("prd_document")
        if isinstance(target, str) and target:
            return f"写并注册 PRD：{{python}} -m codist.prd register {target}"
        return "创建 prd/PRD-0001.md 并用 {python} -m codist.prd register 注册"
    if stage == "arch":
        return "写并注册 ARCH：{python} -m codist.arch register arch/ARCH-0001.md"
    if stage == "milestones":
        return (
            "写 docs/MILESTONES.draft.md 并用 "
            "{python} -m codist.milestones confirm docs/MILESTONES.draft.md 确认"
        )
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    if stage == "drawing":
        milestone = facts.get("milestone") or "当前里程碑"
        return (
            f"写 {milestone} 的第一张图纸并用 "
            "{python} -m codist.drawing check 校验后显式用 {python} -m codist.drawing register 注册"
        )
    if stage == "dispatch":
        drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else "图纸"
        if target := route_fields(stage, facts)["target"]:
            title = facts["current_task"].get("title")
            return f"派工 {target}" + (f"「{title}」" if isinstance(title, str) and title else "")
        if facts.get("drawing_drift") is True:
            return f"修复图纸漂移，校验后显式注册：{{python}} -m codist.drawing register drawings/{drawing_id}.md"
        task = _ready_task(facts)
        if isinstance(task, dict):
            return f"激活候选 {drawing_id}/{task['task_id']}"
        pending = _pending_task(facts)
        if isinstance(pending, dict) and isinstance(pending.get("task_id"), str):
            deps = _missing_deps(facts, pending)
            return (
                f"先完成 {pending['task_id']} 的依赖 {', '.join(deps)}"
                if deps
                else f"{drawing_id} 当前没有可派工任务"
            )
        return f"确认 {drawing_id} 的下一个未受理任务"
    if stage == "close":
        milestone = facts.get("milestone") or "当前里程碑"
        return f"收口 {milestone}：完成剩余任务后跑 {{python}} -m codist.milestones check"
    return "读取下一个里程碑的下一步，或开始新一轮需求"


def _review_entry(facts: Mapping[str, Any], key: str) -> dict[str, Any] | None:
    reviews = facts.get("reviews") if isinstance(facts.get("reviews"), dict) else {}
    entry = reviews.get(key)
    return entry if isinstance(entry, dict) else None


def _review_missing(facts: Mapping[str, Any], key: str, kind: str) -> list[dict[str, str]]:
    entry = _review_entry(facts, key)
    if entry is None:
        return [
            {
                "kind": "review_record",
                "object": kind,
                "reason": f"{kind} 缺评审记录，也找不到可核对的 id/revision",
            },
            {
                "kind": "placeholder",
                "object": kind,
                "reason": f"{kind} 缺占位记录，也找不到可核对的 id/revision",
            },
        ]
    if entry.get("record") is True or entry.get("placeholder") is True:
        return []
    artifact = f"{entry.get('id')} rev{entry.get('revision')}"
    return [
        {
            "kind": "review_record",
            "object": artifact,
            "reason": f"{kind} {artifact} 缺评审记录 reviews/{entry.get('id')}.rev{entry.get('revision')}.review.json",
        },
        {
            "kind": "placeholder",
            "object": artifact,
            "reason": f"{kind} {artifact} 缺占位记录 reviews/{entry.get('id')}.rev{entry.get('revision')}.placeholder.json",
        },
    ]


def _pin_missing(facts: Mapping[str, Any]) -> list[dict[str, str]]:
    pins = facts.get("pins") if isinstance(facts.get("pins"), dict) else {}
    items: list[dict[str, str]] = []
    for key, label in (
        ("prd", "PRD"),
        ("arch", "ARCH"),
        ("milestones", "里程碑→PRD"),
    ):
        if pins.get(key) is False:
            items.append(
                {
                    "kind": "upstream_pin",
                    "object": label,
                    "reason": f"上游 {label} pin 与当前已注册事实不一致，按缺口处理",
                }
            )
    return items


def missing_artifacts(facts: Mapping[str, Any]) -> list[dict[str, str]]:
    """一次列出当前阶段还缺的全部制品，按 ``(kind, object, reason)`` 排序。"""
    stage = select_stage(facts)
    items: list[dict[str, str]] = []

    if stage == "prd":
        target = facts.get("prd_document")
        if not isinstance(target, str) or not target:
            items.append(
                {
                    "kind": "artifact",
                    "object": "PRD",
                    "reason": "缺 PRD 文档：prd/PRD-0001.md 尚不存在，评审记录无从产生",
                }
            )
        else:
            items.extend(_review_missing(facts, "prd", "PRD"))
    elif stage in ("arch", "milestones"):
        if _review_entry(facts, "arch") is None:
            items.append(
                {
                    "kind": "artifact",
                    "object": "ARCH",
                    "reason": "缺 ARCH 文档/注册事实：评审记录与占位无从核对",
                }
            )
        else:
            items.extend(_review_missing(facts, "arch", "ARCH"))
    elif stage in ("drawing", "dispatch", "close"):
        if _review_entry(facts, "drawing") is None:
            items.append(
                {
                    "kind": "artifact",
                    "object": "图纸",
                    "reason": "缺图纸文档/注册事实：评审记录与占位无从核对",
                }
            )
        else:
            items.extend(_review_missing(facts, "drawing", "图纸"))

    if stage in ("drawing", "dispatch", "close"):
        if facts.get("drawing_drift") is True:
            drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
            drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else "图纸"
            items.append(
                {
                    "kind": "artifact",
                    "object": drawing_id,
                    "reason": str(facts.get("drawing_drift_reason") or "图纸正文与注册事件不一致"),
                }
            )
        if facts.get("dry_run") is not True:
            drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
            if not drawing:
                drawing = (
                    facts.get("drawing_candidate")
                    if isinstance(facts.get("drawing_candidate"), dict)
                    else {}
                )
            drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else "图纸"
            items.append(
                {
                    "kind": "dry_run",
                    "object": drawing_id,
                    "reason": f"缺干跑记录 dispatch/{drawing_id}/dry-run.md",
                }
            )
        if facts.get("impact_record") is not True:
            items.append(
                {
                    "kind": "impact_record",
                    "object": "当前 (PRD, ARCH) 对",
                    "reason": "缺影响面记录 arch/impacts/<PRD>__<ARCH>.json",
                }
            )

    if stage in ("arch", "milestones", "drawing", "dispatch", "close"):
        items.extend(_pin_missing(facts))

    return sorted(items, key=lambda item: (item["kind"], item["object"], item["reason"]))


def _default_blocker(stage: str, facts: Mapping[str, Any]) -> str:
    if stage == "prd":
        return "账本没有 prd.registered 事件"
    if stage == "arch":
        return "账本没有 arch.registered 事件"
    if stage == "milestones":
        return "账本没有 milestones.confirmed 事件"
    if stage == "drawing":
        return "账本没有当前里程碑的 drawing.validated 事件"
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else "图纸"
    if stage == "dispatch":
        if target := route_fields(stage, facts)["target"]:
            return f"{target} 尚未受理（账本缺 task.completed / task.accepted 事件）"
        if facts.get("drawing_drift") is True:
            return str(facts.get("drawing_drift_reason") or "图纸正文与注册事件不一致")
        task = _ready_task(facts)
        if isinstance(task, dict) and isinstance(task.get("task_id"), str):
            return f"{drawing_id}/{task['task_id']} 尚未激活为 current_task"
        pending = _pending_task(facts)
        if isinstance(pending, dict) and isinstance(pending.get("task_id"), str):
            deps = _missing_deps(facts, pending)
            return f"{drawing_id}/{pending['task_id']} 依赖 {', '.join(deps)} 尚未受理"
        return f"{drawing_id} 还有未受理任务"
    if stage == "close":
        return f"{drawing_id} 的任务已全部受理，但里程碑尚未收口（缺 milestone.closed 事件）"
    return "当前里程碑已收口，没有新的可执行任务"


def blocked_reasons(stage: str, facts: Mapping[str, Any]) -> list[str]:
    """阻塞原因：先列实际缺口，再无缺口时给出阶段自身的阻塞事实。"""
    reasons = [item["reason"] for item in missing_artifacts(facts)]
    if not reasons:
        reasons = [_default_blocker(stage, facts)]
    return sorted(dict.fromkeys(reasons))


def route_fields(stage: str, facts: Mapping[str, Any]) -> dict[str, Any]:
    """Project the executable route separately from the suggested action."""
    roles = {
        "prd": "requirements", "arch": "arch", "milestones": "management", "drawing": "management",
    }
    role, artifact, target = roles.get(stage), None, None
    task = facts.get("current_task")
    if role is not None:
        artifact = stage
    elif stage == "dispatch" and isinstance(task, dict):
        role, artifact = "code", "code"
        target = f"{facts['active_contract']['drawing_id']}/{task['task_id']}"
    return {"worker_type": role, "artifact_kind": artifact, "target": target,
            "task_kind": task.get("kind") if target else None}


def preflight_document(facts: Mapping[str, Any]) -> dict[str, Any]:
    """阶段预检文档；JSON 序列化时由调用方固定 ``sort_keys`` / 缩进。"""
    stage = select_stage(facts)
    document = {
        "schema": PREFLIGHT_SCHEMA,
        "stage": stage,
        "action": unique_action(stage, facts),
        "skill": skill_for(stage),
        "missing": missing_artifacts(facts),
        "blocked_by": blocked_reasons(stage, facts),
        **route_fields(stage, facts),
    }
    return document


def render_text(document: Mapping[str, Any]) -> str:
    """人类可读的单段确定性输出（不包含时间戳）。"""
    lines = [
        f"阶段: {document.get('stage')}",
        f"建议动作: {document.get('action')}",
        f"skill: {document.get('skill')}",
        "阻塞原因:",
    ]
    blocked = document.get("blocked_by")
    if isinstance(blocked, list) and blocked:
        lines.extend(f"- {item}" for item in blocked if isinstance(item, str))
    else:
        lines.append("- —")
    missing = document.get("missing")
    if isinstance(missing, list) and missing:
        lines.append("缺口:")
        lines.extend(
            f"- [{item['kind']}] {item['object']}: {item['reason']}"
            for item in missing
            if isinstance(item, dict)
        )
    return "\n".join(lines) + "\n"


def sort_document_keys(value: Any) -> Any:
    """测试与调用方共用的确定性视图：列表保持原序，映射按键排序。"""
    if isinstance(value, dict):
        return {key: sort_document_keys(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [sort_document_keys(item) for item in value]
    return value
