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
}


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
