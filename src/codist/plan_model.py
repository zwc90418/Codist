"""派生施工进度：读 PRD、图纸、账本与编辑判断，输出可渲染的事实。

只读、不写状态、不取墙钟。事实来自 machine block 与事件流水；里程碑归属、
缺口与未决项来自 ``docs/plan.*.json``，是编辑判断而非派生值。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from . import ledger_store

PRD_PATTERN = re.compile(r"```codist-prd\s*\n(.*?)\n```", re.S)
DRAWING_PATTERN = re.compile(r"```codist-drawing\s*\n(.*?)\n```", re.S)
ID_PATTERN = re.compile(r"^(?P<prefix>[A-Za-z]*-?)(?P<number>\d+)$")
ORIGIN_LABELS = {"user": "用户", "inferred": "推断"}


def _machine_block(path: Path, pattern: re.Pattern[str]) -> dict[str, Any] | None:
    match = pattern.search(path.read_text(encoding="utf-8"))
    if match is None:
        return None
    block = json.loads(match.group(1))
    return block if isinstance(block, dict) else None


def load_prd(root: Path) -> dict[str, Any]:
    for path in sorted((root / "prd").glob("*.md")):
        block = _machine_block(path, PRD_PATTERN)
        if block is not None:
            return block
    raise ValueError("prd/ 下没有带 codist-prd 机器块的文件")


def load_drawings(root: Path) -> list[dict[str, Any]]:
    blocks = []
    for path in sorted((root / "drawings").glob("*.md")):
        block = _machine_block(path, DRAWING_PATTERN)
        if block is not None:
            blocks.append(block)
    return blocks


def load_events(root: Path) -> list[dict[str, Any]]:
    return ledger_store.events(root)


def load_editorial(root: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    docs = root / "docs"
    milestones = json.loads((docs / "plan.milestones.json").read_text(encoding="utf-8"))
    gaps_path = docs / "plan.gaps.json"
    gaps = json.loads(gaps_path.read_text(encoding="utf-8")) if gaps_path.exists() else {}
    return milestones, gaps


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


def _event_owner(event: dict[str, Any], drawing_id: str | None) -> str | None:
    owner = _payload(event).get("drawing_id")
    if isinstance(owner, str):
        return owner
    return drawing_id


def fold_skips(
    events: list[dict[str, Any]], drawing_id: str | None = None
) -> dict[str, dict[str, Any]]:
    """按事件顺序 fold ``task.skipped`` / ``task.resumed``，返回未复活的 skip 记录。

    key 是 ``DRW-xxxx/Txx``；值是最近一次 ``task.skipped`` 的 payload。``deferred`` 被
    ``task.resumed`` 复活后从表里移除；``superseded`` 永久不可复活，遇到就会
    ``SkipStateError``。授权字段（``capability_ref`` / ``reason``）与 ``superseded_by``
    的形状也在这里复核——账本封套只判字段，不判“这条边是不是真的能改指”。
    """
    skips: dict[str, dict[str, Any]] = {}
    for event in events:
        kind = event.get("type")
        if kind not in ("task.skipped", "task.resumed"):
            continue
        payload = _payload(event)
        task_id = payload.get("task_id")
        owner = _event_owner(event, drawing_id)
        if not isinstance(task_id, str) or not isinstance(owner, str):
            raise SkipStateError(f"{kind} 缺 task_id / drawing_id")
        key = qualified(owner, task_id)
        if kind == "task.skipped":
            skip_kind = payload.get("kind")
            if skip_kind not in SKIP_KINDS:
                raise SkipStateError(
                    f"{key} 的 task.skipped.kind 必须是 superseded / deferred，实际 {skip_kind!r}"
                )
            for field in ("capability_ref", "reason"):
                value = payload.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise SkipStateError(f"{key} 的 task.skipped 缺授权字段 {field}")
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
            raise SkipStateError(f"{key} 没有可复活的 skip 记录；task.resumed 只能复活 skipped 任务")
        if record.get("kind") != "deferred":
            raise SkipStateError(
                f"{key} 是 {record.get('kind')}，永久不可复活；superseded 只能靠下游改指"
            )
        for field in ("capability_ref", "reason"):
            value = payload.get(field)
            if not isinstance(value, str) or not value.strip():
                raise SkipStateError(f"{key} 的 task.resumed 缺授权字段 {field}")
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
        if payload.get("drawing_id") not in (None, drawing_id):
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


def task_ids(events: list[dict[str, Any]], event_type: str) -> set[str]:
    found = set()
    for event in events:
        if event.get("type") != event_type:
            continue
        payload = event.get("payload") or {}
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
    drawings: list[dict[str, Any]], registered: dict[str, dict[str, Any]]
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
    prd: dict[str, Any],
    *,
    prd_ok: bool,
    current: str | None,
    req_owner: dict[str, list[str]],
    active_tasks: set[str],
    editorial: dict[str, Any],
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
                "milestone_display": display_map.get(
                    req_id, milestone_map.get(req_id, "未定")
                ),
                "state": _requirement_state(
                    prd_ok=prd_ok,
                    current=current,
                    covering=covering,
                    active_tasks=active_tasks,
                ),
                "delivery": delivery_override.get(req_id, " ".join(covering) or "—"),
                "acceptance": list(item.get("acceptance") or []),
            }
        )
    return rows


def milestone_rows(
    editorial: dict[str, Any],
    requirements: list[dict[str, Any]],
    drawings: list[dict[str, Any]],
    active: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    rows = []
    for spec in editorial.get("milestones") or []:
        milestone_id = spec.get("id")
        owned = [row for row in requirements if row["milestone"] == milestone_id]
        acs = [ac for row in owned for ac in row["acceptance"]]
        drawing = next(
            (
                row
                for row in drawings
                if row["milestone"] == milestone_id and row["registered"]
            ),
            None,
        )
        if spec.get("status"):
            status = spec["status"]
        elif drawing is not None:
            status = "当前实施" if active is not None and drawing is active else "已注册"
        else:
            status = "未出图"
        rows.append(
            {
                "id": milestone_id,
                "scope": spec.get("scope"),
                "drawing": f"{drawing['id']} rev{drawing['revision']}" if drawing else "无",
                "reqs": len(owned),
                "acs": len(acs),
                "status": status,
            }
        )
    return rows


def derive(root: Path) -> dict[str, Any]:
    prd = load_prd(root)
    drawings = load_drawings(root)
    events = load_events(root)
    editorial, gaps = load_editorial(root)

    prd_ok = (prd.get("prd_id"), prd.get("revision")) in registered_prd(events)
    tables = drawing_table(drawings, registered_drawings(events))
    accepted = task_ids(events, "task.accepted")
    activated = task_ids(events, "task.activated")
    active = next(
        (
            row
            for row in tables
            if row["registered"]
            and any(task.get("task_id") not in accepted for task in row["tasks"])
        ),
        None,
    )
    current = current_task(active, accepted)
    ac_owner, req_owner = owners(drawings)
    active_tasks = {task.get("task_id") for task in (active["tasks"] if active else [])}
    requirements = requirement_rows(
        prd,
        prd_ok=prd_ok,
        current=current,
        req_owner=req_owner,
        active_tasks=active_tasks,
        editorial=editorial,
    )

    return {
        "prd": prd,
        "prd_registered": prd_ok,
        "drawings": tables,
        "active": active,
        "current_task": current,
        "tasks": task_rows(
            active, current=current, accepted=accepted, activated=activated
        ),
        "requirements": requirements,
        "ac_owner": ac_owner,
        "accepted": accepted,
        "milestones": milestone_rows(editorial, requirements, tables, active),
        "gaps": gaps,
        "editorial": editorial,
    }
