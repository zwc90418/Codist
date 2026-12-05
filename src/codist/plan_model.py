"""将 PRD、图纸、账本事件与编辑判断折叠为可渲染的施工进度。"""

from __future__ import annotations

import re
from graphlib import CycleError, TopologicalSorter
from typing import Any, Mapping, Sequence

from .canonical import content_hash
from .deferred_resume import lifecycle_owner

PLAN_SCHEMA = "codist/plan-milestones@2"
ID_PATTERN = re.compile(r"^(?P<prefix>[A-Za-z]*-?)(?P<number>\d+)$")
MILESTONE_ID_RE, HEX64_RE = re.compile(r"M[0-9]{1,2}[A-Z]?"), re.compile(r"[0-9a-f]{64}")
CLOSED_ENVELOPE_KEYS = frozenset({"v", "seq", "event_id", "type", "at", "actor", "object", "cause_seq", "payload", "prev_hash", "hash"})
ORIGIN_LABELS = {"user": "用户", "inferred": "推断"}


TASK_STATES = {
    "task.activated": "active",
    "task.completed": "completed",
    "task.accepted": "accepted",
    "task.repairing": "repairing",
    "task.blocked": "blocked",
    "task.unblocked": "active",
    "task.skipped": "skipped",
    "task.resumed": "pending",
}

#: ``task.skipped`` 的两种终态（REQ-40）：只有 ``deferred`` 能被 ``task.resumed`` 复活。
SKIP_KINDS = frozenset({"superseded", "deferred"})


class SkipStateError(ValueError):
    """skip/resume 事件序列 fold 不了：复活 superseded、缺 superseded_by 或授权字段。"""


def milestone_ancestors(after: Mapping[str, Sequence[str]]) -> dict[str, set[str]] | None:
    """求里程碑的前置闭包。未声明的前置或依赖环使顺序无效。"""
    if any(dep not in after for dependencies in after.values() for dep in dependencies):
        return None
    ancestors: dict[str, set[str]] = {}
    try:
        for milestone in TopologicalSorter(after).static_order():
            ancestors[milestone] = set(after[milestone])
            for dep in after[milestone]:
                ancestors[milestone].update(ancestors[dep])
    except CycleError:
        return None
    return ancestors


def qualified(drawing_id: str, task_id: str) -> str:
    """任务的跨图稳定标识 ``DRW-xxxx/Txx``（与 ``depends_on`` 的跨图写法同一口径）。"""
    return f"{drawing_id}/{task_id}"


def split_ref(value: object, drawing_id: str | None = None) -> tuple[str, str] | None:
    """把 ``Txx`` 或 ``DRW-xxxx/Txx`` 解析成 ``(图号, 任务号)``；形状非法返回 ``None``。

    ``drawing_id`` 是本图号，用于把本图依赖的 ``Txx`` 补成完整坐标；不给就只认跨图写法。
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    match = re.fullmatch(r"(DRW-\d{4})/(T\d{2})", text)
    if match is not None:
        return (match.group(1), match.group(2))
    if drawing_id is not None and re.fullmatch(r"T\d{2}", text):
        return (drawing_id, text)
    return None


def _payload(event: dict[str, Any]) -> dict[str, Any]:
    payload = event.get("payload")
    return payload if isinstance(payload, dict) else {}


def fold_skips(events: list[dict[str, Any]], drawing_id: str | None = None) -> dict[str, dict[str, Any]]:
    """按顺序折叠跳过与恢复，返回从 ``DRW-xxxx/Txx`` 到仍生效的 skip payload。
    仅 deferred 可复活；复核授权与改指字段，不为旧账补归属或将其用于依赖判定。
    """
    skips: dict[str, dict[str, Any]] = {}
    ambiguous_deferrals: dict[str, int] = {}
    for event in events:
        kind = event.get("type")
        if kind not in ("task.skipped", "task.resumed"):
            continue
        payload = _payload(event)
        task_id = payload.get("task_id")
        if not isinstance(task_id, str):
            raise SkipStateError(f"{kind} 缺 task_id")
        owner = lifecycle_owner(event)
        if owner is None:
            continue
        key = qualified(owner, task_id) if owner else task_id
        for field in ("capability_ref", "reason"):
            value = payload.get(field)
            if not isinstance(value, str) or not value.strip():
                raise SkipStateError(f"{key} 的 {kind} 缺授权字段 {field}")
        if not owner:
            if kind == "task.skipped" and payload.get("kind") == "deferred":
                ambiguous_deferrals[task_id] = ambiguous_deferrals.get(task_id, 0) + 1
            elif kind == "task.resumed" and ambiguous_deferrals.get(task_id, 0):
                ambiguous_deferrals[task_id] -= 1
            continue
        if kind == "task.skipped":
            skip_kind = payload.get("kind")
            if skip_kind not in SKIP_KINDS:
                raise SkipStateError(
                    f"{key} 的 task.skipped.kind 必须是 superseded / deferred，实际 {skip_kind!r}"
                )
            if skip_kind == "superseded":
                replacement = payload.get("superseded_by")
                if not isinstance(replacement, str) or not replacement.strip():
                    raise SkipStateError(f"{key} 是 superseded，必须带 superseded_by 指向接手任务")
            existing = skips.get(key)
            if existing is not None and existing.get("kind") == "superseded":
                raise SkipStateError(
                    f"{key} 已是 superseded 终态（不可复活），不能再 skip 成 {skip_kind}；"
                    "要接手就改下游依赖"
                )
            skips[key] = dict(payload)
            continue
        record = skips.get(key)
        if record is None:
            if ambiguous_deferrals.get(task_id, 0):
                ambiguous_deferrals[task_id] -= 1
                continue
            raise SkipStateError(f"{key} 没有可复活的 skip 记录；task.resumed 只能复活 skipped 任务")
        if record.get("kind") != "deferred":
            raise SkipStateError(
                f"{key} 是 {record.get('kind')}，永久不可复活；superseded 只能靠下游改指"
            )
        del skips[key]
    return skips


def resolve_dependency(
    dep: object, drawing_id: str, skips: dict[str, dict[str, Any]]
) -> tuple[object, str | None]:
    """按 ``superseded`` 链把依赖改指到最终目标；返回 ``(最终依赖, 错误说明或 None)``。

    改指目标与失效任务**同一张图**：``superseded_by`` 是本图/本任务坐标里的写法
    （``T07`` 或 ``DRW-xxxx/T07``），所以解析时用失效任务自己的图号，不看调用方。
    多跳时一路跟到底；成环、``superseded_by`` 缺失或形状非法都返回错误说明，
    由调用方报 ``E_DEPEND_SKIPPED``（改指必须落到真实、未终止的任务）。
    """
    node = split_ref(dep, drawing_id)
    if node is None:
        return dep, None
    seen: set[str] = set()
    owner, task_id = node
    while True:
        key = qualified(owner, task_id)
        record = skips.get(key)
        if record is None or record.get("kind") != "superseded":
            return (f"{owner}/{task_id}" if owner != drawing_id else task_id), None
        if key in seen:
            return dep, f"superseded_by 链成环（{key} 又回到自己）"
        seen.add(key)
        target = split_ref(record.get("superseded_by"), owner)
        if target is None:
            return dep, f"{key} 是 superseded，但没有合法的 superseded_by 可改指"
        owner, task_id = target


def retarget(dep: object, drawing_id: str, skips: dict[str, dict[str, Any]]) -> object:
    """``superseded`` 的下游边按 ``superseded_by`` 自动改指（可多跳，防环）。"""
    return resolve_dependency(dep, drawing_id, skips)[0]


def dependency_met(dep: object, drawing_id: str, accepted: set[str]) -> bool:
    """依赖是否已满足：本图 ``Txx`` 看 bare 或 qualified，跨图只看 qualified。"""
    node = split_ref(dep, drawing_id)
    if node is None:
        return False
    owner, task_id = node
    if qualified(owner, task_id) in accepted:
        return True
    return owner == drawing_id and task_id in accepted


def ready_tasks(
    drawings: dict[str, dict[str, Any]],
    accepted: set[str],
    *,
    skips: dict[str, dict[str, Any]] | None = None,
) -> list[tuple[str, str]]:
    """按依赖排出的就绪任务（qualified ``DRW-xxxx/Txx``）：图号不参与排序。

    每轮按调用方给的图顺序扫一遍，只发出“依赖已满足”的任务；于是 ``DRW-0002/T02``
    依赖 ``DRW-9999/T01`` 时，即使 0002 < 9999，也要等 9999 先发出。``skips`` 用来
    把 ``superseded`` 的边自动改指。
    """
    skips = skips or {}
    order: list[tuple[str, str, dict[str, Any]]] = []
    for drawing_id, drawing in drawings.items():
        for task in drawing.get("tasks") or []:
            task_id = task.get("task_id")
            if isinstance(task_id, str):
                order.append((drawing_id, task_id, task))
    emitted: list[tuple[str, str]] = []
    satisfied = set(accepted)
    while True:
        progressed = False
        for drawing_id, task_id, task in order:
            key = qualified(drawing_id, task_id)
            if key in skips:
                # deferred / superseded 的任务不在“就绪”集合里：跳过不是完成，
                # 也不能用它去满足下游（下游应当已经被改指或该被拒）。
                continue
            if any(key == qualified(*item) for item in emitted):
                continue
            deps = task.get("depends_on") or []
            resolved = [retarget(dep, drawing_id, skips) for dep in deps]
            if all(dependency_met(dep, drawing_id, satisfied) for dep in resolved):
                emitted.append((drawing_id, task_id))
                satisfied.add(key)
                progressed = True
        if not progressed:
            break
    return emitted


def task_state(events: list[dict[str, Any]], drawing_id: str, task_id: str) -> str:
    """从事件重放一个任务的状态；跨图任务号按 drawing_id + task_id 精确匹配。"""
    state = "pending"
    for event in events:
        kind = TASK_STATES.get(event.get("type"))
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        if kind is None or payload.get("task_id") != task_id:
            continue
        if event["type"] in ("task.skipped", "task.resumed"):
            if lifecycle_owner(event) != drawing_id:
                continue
        elif payload.get("drawing_id") not in (None, drawing_id):
            continue
        state = kind
    return state


def registered_prd(events: list[dict[str, Any]]) -> set[tuple[str, int]]:
    seen = set()
    for event in events:
        if event.get("type") != "prd.registered":
            continue
        payload = event.get("payload") or {}
        if isinstance(payload.get("prd_id"), str) and isinstance(payload.get("revision"), int):
            seen.add((payload["prd_id"], payload["revision"]))
    return seen


def registered_drawings(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """drawing_id -> 最新一条 drawing.validated 的 revision 与 seq。"""
    latest: dict[str, dict[str, Any]] = {}
    for event in events:
        if event.get("type") != "drawing.validated":
            continue
        payload = event.get("payload") or {}
        drawing_id = payload.get("drawing_id")
        revision = payload.get("revision")
        if not isinstance(drawing_id, str) or not isinstance(revision, int):
            continue
        seq = event.get("seq")
        previous = latest.get(drawing_id)
        if previous is None or (isinstance(seq, int) and seq >= previous.get("seq", -1)):
            latest[drawing_id] = {"revision": revision, "seq": seq}
    return latest


def task_ids(events: list[dict[str, Any]], event_type: str, drawing_id: str | None = None) -> set[str]:
    found = set()
    for event in events:
        payload = event.get("payload") or {}
        if event.get("type") != event_type or (drawing_id is not None and payload.get("drawing_id")
                                               not in (None, drawing_id)):
            continue
        task_id = payload.get("task_id")
        if not isinstance(task_id, str):
            task_id = (event.get("object") or {}).get("id")
        if isinstance(task_id, str):
            found.add(task_id)
    return found


def compress(ids: list[str], *, min_run: int, separator: str, truncate: bool) -> str:
    """把 id 串压成 ``REQ-02 … 06`` 或 ``T01–T03``；不满足条件就逐个列。"""
    if not ids:
        return "—"
    parts = [ID_PATTERN.match(item) for item in ids]
    if any(part is None for part in parts):
        return " ".join(ids)
    matched = [part for part in parts if part is not None]
    numbers = [int(part.group("number")) for part in matched]
    prefixes = {part.group("prefix") for part in matched}
    consecutive = all(
        later - earlier == 1 for earlier, later in zip(numbers, numbers[1:])
    )
    if len(ids) >= min_run and consecutive and len(prefixes) == 1:
        tail = matched[-1].group("number") if truncate else ids[-1]
        return f"{ids[0]}{separator}{tail}"
    if not truncate:
        return " ".join(ids)
    return " ".join([ids[0]] + [match.group("number") for match in matched[1:]])


def current_task(drawing: dict[str, Any] | None, accepted: set[str]) -> str | None:
    if drawing is None:
        return None
    for task in drawing.get("tasks") or []:
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or task_id in accepted:
            continue
        deps = task.get("depends_on") or []
        if all(isinstance(dep, str) and dep in accepted for dep in deps):
            return task_id
    return None


def drawing_table(
    drawings: list[dict[str, Any]], registered: dict[str, dict[str, Any]], events: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    rows = []
    for drawing in drawings:
        drawing_id = drawing.get("drawing_id")
        revision = drawing.get("revision")
        entry = registered.get(drawing_id, {}) if isinstance(drawing_id, str) else {}
        rows.append(
            {
                "id": drawing_id,
                "revision": revision,
                "milestone": drawing.get("milestone"),
                "registered": entry.get("revision") == revision,
                "seq": entry.get("seq"),
                "entry": drawing.get("entry"),
                "tasks": drawing.get("tasks") or [],
                "accepted": task_ids(events, "task.accepted", drawing_id),
            }
        )
    return rows


def _task_state(
    task: dict[str, Any],
    *,
    current: str | None,
    accepted: set[str],
    activated: set[str],
) -> str:
    task_id = task.get("task_id")
    if task_id in accepted:
        return "已完成"
    if task_id == current:
        return "当前任务"
    if task_id in activated:
        return "进行中"
    deps = [dep for dep in (task.get("depends_on") or []) if isinstance(dep, str)]
    if deps:
        return "等 " + compress(deps, min_run=3, separator="–", truncate=False)
    return "未开工"


def task_rows(
    active: dict[str, Any] | None,
    *,
    current: str | None,
    accepted: set[str],
    activated: set[str],
) -> list[dict[str, Any]]:
    if active is None:
        return []
    rows = []
    for task in active["tasks"]:
        traces = task.get("traces") or {}
        rows.append(
            {
                "id": task.get("task_id"),
                "title": task.get("title"),
                "deps": [dep for dep in (task.get("depends_on") or []) if isinstance(dep, str)],
                "reqs": list(traces.get("req_refs") or []),
                "acs": list(traces.get("ac_refs") or []),
                "deliverables": len(task.get("deliverables") or []),
                "expected": len(task.get("expected") or []),
                "state": _task_state(
                    task, current=current, accepted=accepted, activated=activated
                ),
            }
        )
    return rows


def owners(
    drawings: list[dict[str, Any]],
) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """依次返回 ac -> 任务、req -> 任务。"""
    ac_owner: dict[str, list[str]] = {}
    req_owner: dict[str, list[str]] = {}
    for drawing in drawings:
        for task in drawing.get("tasks") or []:
            task_id = task.get("task_id")
            if not isinstance(task_id, str):
                continue
            traces = task.get("traces") or {}
            for ac in traces.get("ac_refs") or []:
                ac_owner.setdefault(ac, [])
                if task_id not in ac_owner[ac]:
                    ac_owner[ac].append(task_id)
            for req in traces.get("req_refs") or []:
                req_owner.setdefault(req, [])
                if task_id not in req_owner[req]:
                    req_owner[req].append(task_id)
    return ac_owner, req_owner


def _requirement_state(
    *,
    prd_ok: bool,
    current: str | None,
    covering: list[str],
    active_tasks: set[str],
) -> str:
    if not prd_ok:
        return "需求明确"
    if current is not None and current in covering:
        return "当前任务"
    if set(covering) & active_tasks:
        return "当前实施图纸"
    if covering:
        return "图纸已注册"
    return "PRD 已注册"


def requirement_rows(
    prd: dict[str, Any], *, prd_ok: bool, current: str | None,
    req_owner: dict[str, list[str]], active_tasks: set[str], editorial: dict[str, Any],
) -> list[dict[str, Any]]:
    short_map = editorial.get("requirement_short") or {}
    milestone_map = editorial.get("requirement_milestone") or {}
    display_map = editorial.get("milestone_display") or {}
    delivery_override = editorial.get("delivery_override") or {}
    rows = []
    for item in prd.get("requirements") or []:
        req_id = item.get("req_id")
        covering = req_owner.get(req_id, [])
        rows.append(
            {
                "id": req_id,
                "short": short_map.get(req_id, item.get("statement")),
                "origin": ORIGIN_LABELS.get(item.get("origin"), item.get("origin")),
                "milestone": milestone_map.get(req_id, "未定"),
                "milestone_display": display_map.get(req_id, milestone_map.get(req_id, "未定")),
                "state": _requirement_state(
                    prd_ok=prd_ok, current=current, covering=covering, active_tasks=active_tasks
                ),
                "delivery": delivery_override.get(req_id, " ".join(covering) or "—"),
                "acceptance": list(item.get("acceptance") or []),
            }
        )
    return rows


def closed_milestones(events: list[dict[str, Any]]) -> tuple[dict[str, dict[str, Any]], list[tuple[dict[str, Any], bool]]]:
    """从事件流水折叠已验证的 ``milestone.closed``，校验前序哈希链与封套；无效项记入拒绝清单。"""
    last_idx = max((i for i, e in enumerate(events) if isinstance(e, dict) and e.get("type") == "milestone.closed"), default=-1)
    if last_idx < 0: return {}, []
    closed, invalid, chain_ok, exp_prev = {}, [], True, "0" * 64
    for idx, event in enumerate(events[:last_idx + 1]):
        ev_hash = event.get("hash") if isinstance(event, dict) else None
        step_ok = (
            isinstance(event, dict) and event.get("seq") == idx + 1 and event.get("prev_hash") == exp_prev
            and isinstance(ev_hash, str) and HEX64_RE.fullmatch(ev_hash) is not None
            and content_hash({k: v for k, v in event.items() if k != "hash"}) == ev_hash
        )
        chain_ok, exp_prev = chain_ok and step_ok, (ev_hash if step_ok else "")
        if not isinstance(event, dict) or event.get("type") != "milestone.closed":
            continue
        payload, actor, obj = event.get("payload"), event.get("actor"), event.get("object")
        valid = (
            chain_ok and set(event) == CLOSED_ENVELOPE_KEYS and event.get("v") == 1
            and isinstance(event.get("event_id"), str) and bool(event["event_id"].strip())
            and isinstance(event.get("at"), str) and bool(event["at"].strip())
            and (event.get("cause_seq") is None or (type(event.get("cause_seq")) is int and event["cause_seq"] >= 1))
            and isinstance(actor, dict) and actor.get("role") == "validator"
            and isinstance(payload, dict) and set(payload) == {"milestone_id", "evidence_digest"}
            and isinstance(payload["milestone_id"], str) and MILESTONE_ID_RE.fullmatch(payload["milestone_id"]) is not None
            and isinstance(payload["evidence_digest"], str) and HEX64_RE.fullmatch(payload["evidence_digest"]) is not None
            and isinstance(obj, dict) and obj.get("kind") == "milestone" and obj.get("id") == payload["milestone_id"]
        )
        if valid:
            closed[payload["milestone_id"]] = event
        else:
            invalid.append((event, chain_ok))
    return closed, invalid


def milestone_rows(
    editorial: dict[str, Any], requirements: list[dict[str, Any]],
    drawings: list[dict[str, Any]], active: dict[str, Any] | None,
    closed: Mapping[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    rows, closed_map = [], closed or {}
    for spec in editorial.get("milestones") or []:
        milestone_id = spec.get("id")
        owned = [row for row in requirements if row["milestone"] == milestone_id]
        acs = [ac for row in owned for ac in row["acceptance"]]
        drawing = (active if active is not None and active["milestone"] == milestone_id
                   else next((row for row in drawings if row["milestone"] == milestone_id and row["registered"]), None))
        status = (
            "已收口" if milestone_id in closed_map
            else spec["status"] if spec.get("status")
            else "当前实施" if active is not None and active["milestone"] == milestone_id
            else "已注册" if drawing is not None else "未出图"
        )
        rows.append({"id": milestone_id, "scope": spec.get("scope"),
                     "drawing": f"{drawing['id']} rev{drawing['revision']}" if drawing else "无",
                     "reqs": len(owned), "acs": len(acs), "status": status})
    return rows


def fold(
    events: list[dict[str, Any]], prd: dict[str, Any], drawings: list[dict[str, Any]],
    editorial_inputs: tuple[dict[str, Any], dict[str, Any]],
) -> dict[str, Any]:
    editorial, gaps = editorial_inputs
    prd_ok = (prd.get("prd_id"), prd.get("revision")) in registered_prd(events)
    tables = drawing_table(drawings, registered_drawings(events), events)
    closed, invalid_closed = closed_milestones(events)
    activated = task_ids(events, "task.activated")
    incomplete = (row for row in tables if row["registered"] and row["milestone"] not in closed
                  and any(task.get("task_id") not in row["accepted"] for task in row["tasks"]))
    active = next(incomplete, None)
    accepted = active["accepted"] if active else set()
    current = current_task(active, accepted)
    ac_owner, req_owner = owners(drawings)
    active_tasks = {task.get("task_id") for task in (active["tasks"] if active else [])}
    requirements = requirement_rows(prd, prd_ok=prd_ok, current=current, req_owner=req_owner,
                                    active_tasks=active_tasks, editorial=editorial)
    return {
        "prd": prd, "prd_registered": prd_ok, "drawings": tables, "active": active,
        "current_task": current,
        "tasks": task_rows(active, current=current, accepted=accepted, activated=activated),
        "requirements": requirements, "ac_owner": ac_owner, "accepted": accepted,
        "milestones": milestone_rows(editorial, requirements, tables, active, closed),
        "closed_milestones": closed, "invalid_closed": invalid_closed,
        "gaps": gaps, "editorial": editorial,
    }
