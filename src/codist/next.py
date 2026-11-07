"""``codist.next``：只读账本与注册事实，输出阶段、唯一动作、skill 与阻塞原因。

默认路径的阶段判定在本模块（T01 交付时 ``next_model`` 还不存在）；``--preflight``
分支在 T02 交付后懒加载 :mod:`codist.next_model`，一次列全该阶段缺的制品。

只读：不写账本、不写缓存、不取墙钟。空目录/缺注册事实都按“事实不足”推进，
不以退出码冒充“没有缺口”。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import drawing_parse, ledger_store, prd_parse, review_placeholder
from .arch_schema import parse as parse_arch
from .drawing_schema import drawing_hash
from .ledger_core import LedgerError
from .ledger_store import Ledger
from .plan_model import TASK_STATES

_SKILLS = {
    "prd": "codist-prd",
    "arch": "codist-arch",
    "milestones": "codist-milestones",
    "drawing": "codist-drawing",
    "dispatch": "codist-supervisor",
    "close": "codist-supervisor",
    "done": "codist-supervisor",
}


class NextError(RuntimeError):
    """只读事实读不了：按输入错误处理，不输出猜测的阶段。"""


def _events(root: Path) -> list[dict[str, Any]]:
    # ``codist init`` 建的空骨架不写账本事件（AC-127）：按"零事件"处理，
    # 只有真损坏（有 HEAD/归档段却缺当前段、段里非 JSON）才拒绝。
    if ledger_store.empty_skeleton(root):
        return []
    try:
        return list(Ledger(root).verified_events())
    except (LedgerError, OSError, ValueError) as exc:
        raise NextError(str(exc)) from exc


def _payload(event: Mapping[str, Any]) -> dict[str, Any]:
    value = event.get("payload")
    return value if isinstance(value, dict) else {}


def _latest(events: Iterable[Mapping[str, Any]], event_type: str) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None
    for event in events:
        if event.get("type") == event_type:
            found = _payload(event)
    return found


def _latest_drawing(events: Iterable[Mapping[str, Any]]) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None
    for event in events:
        if event.get("type") != "drawing.validated":
            continue
        payload = _payload(event)
        if isinstance(payload.get("drawing_id"), str) and isinstance(
            payload.get("revision"), int
        ):
            found = payload
    return found


def _latest_drawing_for(
    events: Iterable[Mapping[str, Any]], milestone: str | None
) -> dict[str, Any] | None:
    found: dict[str, Any] | None = None
    for event in events:
        if event.get("type") != "drawing.validated":
            continue
        payload = _payload(event)
        if milestone is not None and payload.get("milestone") != milestone:
            continue
        if isinstance(payload.get("drawing_id"), str) and isinstance(
            payload.get("revision"), int
        ):
            found = payload
    return found


def _read_drawing(root: Path, payload: Mapping[str, Any]) -> dict[str, Any]:
    drawing_id = payload.get("drawing_id")
    path = root / "drawings" / f"{drawing_id}.md"
    try:
        block, findings = drawing_parse.parse_document(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        block, findings = None, ["读不到图纸正文"]
    drift = ""
    if block is None or findings:
        drift = f"图纸正文读不到或机器块不可解析：{path.as_posix()}"
        block = {}
    elif block.get("revision") != payload.get("revision"):
        drift = (
            f"图纸正文 revision={block.get('revision')} 与注册事件 "
            f"rev{payload.get('revision')} 不一致"
        )
    else:
        try:
            actual_hash = drawing_hash(block)
        except (TypeError, ValueError, KeyError):
            actual_hash = ""
        if actual_hash != payload.get("drawing_hash"):
            drift = "图纸正文 drawing_hash 与 drawing.validated 事件不一致"
    tasks = [
        {
            "task_id": item.get("task_id"),
            "title": item.get("title"),
            "kind": item.get("kind"),
            "depends_on": list(item.get("depends_on") or []),
        }
        for item in block.get("tasks") or []
        if isinstance(item, dict) and isinstance(item.get("task_id"), str)
    ]
    scope = block.get("scope") if isinstance(block.get("scope"), dict) else {}
    return {
        "id": drawing_id,
        "revision": payload.get("revision"),
        "milestone": payload.get("milestone") or block.get("milestone"),
        "tasks": tasks,
        "scope": {
            "req_refs": sorted(
                item for item in scope.get("req_refs") or [] if isinstance(item, str)
            ),
            "ac_refs": sorted(
                item for item in scope.get("ac_refs") or [] if isinstance(item, str)
            ),
        },
        "prd_pin": block.get("prd") if isinstance(block.get("prd"), dict) else None,
        "arch_pin": (
            block.get("architecture", {}).get("arch")
            if isinstance(block.get("architecture"), dict)
            else None
        ),
        "drift": drift,
    }


def _task_states(
    events: Iterable[Mapping[str, Any]], drawing_id: str
) -> dict[str, str]:
    states: dict[str, str] = {}
    for event in events:
        state = TASK_STATES.get(str(event.get("type")))
        if state is None:
            continue
        payload = _payload(event)
        task_id = payload.get("task_id")
        if not isinstance(task_id, str):
            continue
        if payload.get("drawing_id") not in (None, drawing_id):
            continue
        states[task_id] = state
    return states


def _milestone_closed(events: Iterable[Mapping[str, Any]], milestone: Any) -> bool:
    if not isinstance(milestone, str) or not milestone:
        return False
    for event in events:
        if event.get("type") != "milestone.closed":
            continue
        payload = _payload(event)
        if payload.get("milestone_id") == milestone:
            return True
    return False


def _review_fact(
    root: Path, artifact_id: Any, revision: Any
) -> dict[str, Any] | None:
    if not isinstance(artifact_id, str) or not isinstance(revision, int):
        return None
    return {
        "id": artifact_id,
        "revision": revision,
        "record": review_placeholder.review_path(root, artifact_id, revision).is_file(),
        "placeholder": review_placeholder.placeholder_path(
            root, artifact_id, revision
        ).is_file(),
    }


def _impact_record_exists(root: Path, prd: Any, arch: Any) -> bool:
    if not isinstance(prd, dict) or not isinstance(arch, dict):
        return False
    prd_id, prd_rev = prd.get("id"), prd.get("revision")
    arch_id, arch_rev = arch.get("id"), arch.get("revision")
    if not all(isinstance(value, (str, int)) for value in (prd_id, prd_rev, arch_id, arch_rev)):
        return False
    path = (
        root
        / "arch"
        / "impacts"
        / f"{prd_id}.rev{prd_rev}__{arch_id}.rev{arch_rev}.json"
    )
    return path.is_file()


def _drawing_pin_ok(drawing: Mapping[str, Any], prd: Any, arch: Any) -> bool:
    prd_pin = drawing.get("prd_pin")
    arch_pin = drawing.get("arch_pin")
    if not isinstance(prd_pin, dict) or not isinstance(arch_pin, dict):
        return False
    if not isinstance(prd, dict) or not isinstance(arch, dict):
        return False
    return (
        prd_pin.get("id") == prd.get("id")
        and prd_pin.get("rev") == prd.get("revision")
        and prd_pin.get("hash") == prd.get("hash")
        and arch_pin.get("arch_id") == arch.get("id")
        and arch_pin.get("revision") == arch.get("revision")
        and arch_pin.get("hash") == arch.get("hash")
    )


def _plan_milestones(root: Path) -> list[str]:
    """已确认计划里的里程碑顺序；文件缺失返回空表，不猜。"""
    path = root / "docs" / "plan.milestones.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = data.get("milestones") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    return [
        row.get("id")
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    ]


def _closed_milestones(events: Iterable[Mapping[str, Any]]) -> set[str]:
    closed: set[str] = set()
    for event in events:
        if event.get("type") != "milestone.closed":
            continue
        payload = _payload(event)
        if isinstance(payload.get("milestone_id"), str):
            closed.add(payload["milestone_id"])
    return closed


def _prd_candidate(root: Path) -> dict[str, Any] | None:
    for path in sorted((root / "prd").glob("*.md")):
        try:
            block, findings = prd_parse.parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        if isinstance(block.get("prd_id"), str) and isinstance(block.get("revision"), int):
            return {"id": block["prd_id"], "revision": block["revision"]}
    return None


def _arch_candidate(root: Path) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    for path in sorted((root / "arch").glob("ARCH-*.md")):
        try:
            block, findings = parse_arch(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError):
            continue
        if block is None or findings:
            continue
        if (
            isinstance(block.get("arch_id"), str)
            and isinstance(block.get("revision"), int)
            and (best is None or block["revision"] > best["revision"])
        ):
            best = {"id": block["arch_id"], "revision": block["revision"]}
    return best


def _drawing_candidate(
    root: Path, milestone: str | None = None
) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    for path in sorted((root / "drawings").glob("DRW-*.md")):
        try:
            block, findings = drawing_parse.parse_document(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            continue
        if block is None or findings:
            continue
        if milestone is not None and block.get("milestone") != milestone:
            continue
        if (
            isinstance(block.get("drawing_id"), str)
            and isinstance(block.get("revision"), int)
            and (best is None or block["revision"] > best["revision"])
        ):
            best = {"id": block["drawing_id"], "revision": block["revision"]}
    return best


def collect_facts(root: str | Path = ".") -> dict[str, Any]:
    """只读地收集阶段判定所需的全部事实；不写盘、不取墙钟。"""
    base = Path(root)
    events = _events(base)
    prd_event = _latest(events, "prd.registered")
    arch_event = _latest(events, "arch.registered")
    milestones_event = _latest(events, "milestones.confirmed")
    plan_milestones = _plan_milestones(base)
    closed_milestones = _closed_milestones(events)
    current_milestone = next(
        (item for item in plan_milestones if item not in closed_milestones), None
    )
    if current_milestone is None:
        latest = _latest_drawing(events)
        current_milestone = latest.get("milestone") if isinstance(latest, dict) else None
    drawing_event = _latest_drawing_for(events, current_milestone)
    if drawing_event is None and not plan_milestones:
        drawing_event = _latest_drawing(events)

    prd = None
    if isinstance(prd_event, dict):
        prd = {
            "id": prd_event.get("prd_id"),
            "revision": prd_event.get("revision"),
            "hash": prd_event.get("prd_hash"),
        }
    arch = None
    if isinstance(arch_event, dict):
        arch = {
            "id": arch_event.get("arch_id"),
            "revision": arch_event.get("revision"),
            "hash": arch_event.get("arch_hash"),
        }
    milestones = None
    if isinstance(milestones_event, dict):
        milestones = {
            "prd_id": milestones_event.get("prd_id"),
            "prd_rev": milestones_event.get("prd_rev"),
            "arch": milestones_event.get("arch"),
        }

    drawing = _read_drawing(base, drawing_event) if isinstance(drawing_event, dict) else None
    milestone = current_milestone or (
        drawing.get("milestone") if isinstance(drawing, dict) else None
    )
    states = (
        _task_states(events, str(drawing["id"]))
        if isinstance(drawing, dict) and isinstance(drawing.get("id"), str)
        else {}
    )

    pins: dict[str, bool | None] = {"prd": None, "arch": None, "milestones": None}
    if isinstance(milestones, dict) and isinstance(prd, dict):
        pins["milestones"] = (
            milestones.get("prd_id") == prd.get("id")
            and milestones.get("prd_rev") == prd.get("revision")
        )
    if isinstance(arch, dict) and isinstance(prd, dict):
        # ARCH 事件里的 prd pin 是 {id, rev, hash}；用事件自身的事实比较。
        arch_prd = arch_event.get("prd") if isinstance(arch_event, dict) else None
        pins["prd"] = (
            isinstance(arch_prd, dict)
            and arch_prd.get("id") == prd.get("id")
            and arch_prd.get("rev") == prd.get("revision")
            and arch_prd.get("hash") == prd.get("hash")
        )
    if isinstance(milestones, dict) and isinstance(arch, dict):
        pin_arch = milestones.get("arch")
        pins["arch"] = (
            isinstance(pin_arch, dict)
            and pin_arch.get("id") == arch.get("id")
            and pin_arch.get("rev") == arch.get("revision")
            and pin_arch.get("hash") == arch.get("hash")
        )
    if isinstance(drawing, dict):
        pins["prd"] = pins["prd"] is not False and _drawing_pin_ok(drawing, prd, arch)
        pins["arch"] = pins["arch"] is not False and _drawing_pin_ok(drawing, prd, arch)

    # 候选制品：即使还没注册，也要能按正文 id/revision 查评审记录/占位。
    prd_candidate = prd or _prd_candidate(base)
    arch_candidate = arch or _arch_candidate(base)
    drawing_candidate = drawing or _drawing_candidate(base, current_milestone)
    dry_run_id = None
    if isinstance(drawing, dict) and isinstance(drawing.get("id"), str):
        dry_run_id = drawing["id"]
    elif isinstance(drawing_candidate, dict) and isinstance(drawing_candidate.get("id"), str):
        dry_run_id = drawing_candidate["id"]
    reviews = {
        "prd": _review_fact(
            base,
            prd_candidate.get("id") if prd_candidate else None,
            prd_candidate.get("revision") if prd_candidate else None,
        ),
        "arch": _review_fact(
            base,
            arch_candidate.get("id") if arch_candidate else None,
            arch_candidate.get("revision") if arch_candidate else None,
        ),
        "drawing": _review_fact(
            base,
            drawing_candidate.get("id") if drawing_candidate else None,
            drawing_candidate.get("revision") if drawing_candidate else None,
        ),
    }
    prd_documents = sorted((base / "prd").glob("*.md"))
    prd_document = (
        prd_documents[0].relative_to(base).as_posix() if prd_documents else None
    )
    return {
        "prd": prd,
        "arch": arch,
        "milestones": milestones,
        "drawing": drawing,
        "drawing_candidate": drawing_candidate,
        "drawing_drift": bool(isinstance(drawing, dict) and drawing.get("drift")),
        "drawing_drift_reason": (
            drawing.get("drift") if isinstance(drawing, dict) else ""
        ),
        "milestone": milestone,
        "task_states": states,
        "milestone_closed": _milestone_closed(events, milestone),
        "reviews": reviews,
        "dry_run": bool(
            isinstance(dry_run_id, str)
            and (base / "dispatch" / dry_run_id / "dry-run.md").is_file()
        ),
        "impact_record": _impact_record_exists(base, prd, arch),
        "pins": pins,
        "prd_document": prd_document,
    }


# ---------------------------------------------------------------- 默认路径（T01）

def _local_pending(facts: Mapping[str, Any]) -> dict[str, Any] | None:
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    states = facts.get("task_states") if isinstance(facts.get("task_states"), dict) else {}
    for task in drawing.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        task_id = task.get("task_id")
        if isinstance(task_id, str) and states.get(task_id) not in ("accepted", "skipped"):
            return task
    return None


def _dep_done(dep: Any, done: set[str], drawing_id: str) -> bool:
    if not isinstance(dep, str):
        return False
    if dep in done:
        return True
    prefix = f"{drawing_id}/"
    if dep.startswith(prefix):
        return dep[len(prefix):] in done
    return False


def _local_ready(facts: Mapping[str, Any]) -> dict[str, Any] | None:
    """按 ``depends_on`` 选第一个真正可派工的任务；依赖未受理的不算。"""
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else ""
    states = facts.get("task_states") if isinstance(facts.get("task_states"), dict) else {}
    done = {task_id for task_id, state in states.items() if state in ("accepted", "skipped")}
    for task in drawing.get("tasks") or []:
        if not isinstance(task, dict):
            continue
        task_id = task.get("task_id")
        if not isinstance(task_id, str) or task_id in done:
            continue
        deps = task.get("depends_on") or []
        if all(_dep_done(dep, done, drawing_id) for dep in deps):
            return task
    return None


def _missing_deps(facts: Mapping[str, Any], task: Mapping[str, Any]) -> list[str]:
    drawing = facts.get("drawing") if isinstance(facts.get("drawing"), dict) else {}
    drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else ""
    states = facts.get("task_states") if isinstance(facts.get("task_states"), dict) else {}
    done = {task_id for task_id, state in states.items() if state in ("accepted", "skipped")}
    return sorted(
        dep for dep in task.get("depends_on") or []
        if isinstance(dep, str) and not _dep_done(dep, done, drawing_id)
    )


def _local_stage(facts: Mapping[str, Any]) -> str:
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
    if _local_pending(facts) is not None:
        return "dispatch"
    return "close"


def _local_action(stage: str, facts: Mapping[str, Any]) -> str:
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
    drawing_id = drawing.get("id") if isinstance(drawing.get("id"), str) else "图纸"
    if stage == "drawing":
        milestone = facts.get("milestone") or "当前里程碑"
        return f"写 {milestone} 的第一张图纸并用 {{python}} -m codist.drawing check 注册"
    if stage == "dispatch":
        if facts.get("drawing_drift") is True:
            return f"修复图纸漂移并重新注册：{{python}} -m codist.drawing check drawings/{drawing_id}.md"
        task = _local_ready(facts)
        if isinstance(task, dict):
            task_id = task.get("task_id")
            title = task.get("title")
            suffix = f"「{title}」" if isinstance(title, str) and title else ""
            return f"派工 {drawing_id}/{task_id}{suffix}"
        pending = _local_pending(facts)
        if isinstance(pending, dict) and isinstance(pending.get("task_id"), str):
            deps = _missing_deps(facts, pending)
            return (
                f"先完成 {pending['task_id']} 的依赖 {', '.join(deps)}"
                if deps
                else f"{drawing_id} 当前没有可派工任务"
            )
        return f"派工 {drawing_id} 的下一个未受理任务"
    if stage == "close":
        milestone = facts.get("milestone") or "当前里程碑"
        return f"收口 {milestone}：完成剩余任务后跑 {{python}} -m codist.milestones check"
    return "读取下一个里程碑的下一步，或开始新一轮需求"


def _local_blocker(stage: str, facts: Mapping[str, Any]) -> str:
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
        if facts.get("drawing_drift") is True:
            return str(facts.get("drawing_drift_reason") or "图纸正文与注册事件不一致")
        task = _local_ready(facts)
        if isinstance(task, dict) and isinstance(task.get("task_id"), str):
            return (
                f"{drawing_id}/{task['task_id']} 尚未受理"
                "（账本缺 task.completed / task.accepted 事件）"
            )
        pending = _local_pending(facts)
        if isinstance(pending, dict) and isinstance(pending.get("task_id"), str):
            deps = _missing_deps(facts, pending)
            return (
                f"{drawing_id}/{pending['task_id']} 依赖 {', '.join(deps)} 尚未受理"
            )
        return f"{drawing_id} 还有未受理任务"
    if stage == "close":
        return f"{drawing_id} 的任务已全部受理，但里程碑尚未收口（缺 milestone.closed 事件）"
    return "当前里程碑已收口，没有新的可执行任务"


def _local_document(facts: Mapping[str, Any]) -> dict[str, Any]:
    stage = _local_stage(facts)
    return {
        "stage": stage,
        "action": _local_action(stage, facts),
        "skill": _SKILLS[stage],
        "blocked_by": [_local_blocker(stage, facts)],
    }


# ---------------------------------------------------------------- CLI

def _render(document: Mapping[str, Any]) -> str:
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


def _emit(document: Mapping[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(_render(document), end="")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.next", description="只读阶段判定")
    parser.add_argument("--preflight", action="store_true", help="一次列全阶段缺口")
    parser.add_argument("--json", action="store_true", help="输出确定性 JSON")
    args = parser.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    try:
        facts = collect_facts(".")
    except NextError as exc:
        print(f"E_LEDGER: {exc}", file=sys.stderr)
        return 3

    if args.preflight:
        from . import next_model  # T02 的纯判定；默认路径不依赖它

        document = next_model.preflight_document(facts)
    else:
        document = _local_document(facts)
    _emit(document, as_json=args.json or args.preflight)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
