"""``codist.next``：只读账本与注册事实，输出阶段、唯一动作、skill 与阻塞原因。

``--preflight`` 一次列全该阶段缺口。只读，不写盘、不取墙钟。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Iterable, Mapping
from datetime import datetime

from . import deferred_resume, drawing_parse, flow_model, ledger_core, ledger_store, ledger_view, plan_model, prd_parse, review_placeholder, supervisor_preview, ledger_time_view
from .alignment import is_safe_rel_path
from .arch_schema import parse as parse_arch
from .drawing_schema import drawing_hash
from .ledger_core import LedgerError
from .ledger_store import Ledger
from .next_model import _default_blocker as _local_blocker
from .next_model import STAGES, preflight_document, render_text, route_fields, select_stage as _local_stage, skill_for, unique_action as _local_action
from .plan_model import TASK_STATES, SkipStateError


_DEFAULT_DRAWING_BYTES = MAX_DRAWING_BYTES = supervisor_preview.MAX_DRAWING_BYTES

class NextError(RuntimeError):
    """只读事实读不了：按输入错误处理，不输出猜测的阶段。"""
    def __init__(self, message: str, *, code: str = "E_LEDGER") -> None:
        self.code = code; super().__init__(message)


def _events(root: Path) -> list[dict[str, Any]]:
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

def _role_allowed(event: Mapping[str, Any]) -> bool:
    actor = event.get("actor")
    return isinstance(actor, Mapping) and actor.get("role") in ledger_core.allowed_roles(str(event.get("type")))


def _event_owner(event: Mapping[str, Any], payload: Mapping[str, Any]) -> str | None:
    if "object" in event:
        return deferred_resume.task_fact_drawing(event["object"], payload, "") if isinstance(event["object"], Mapping) else None
    owner = payload.get("drawing_id")
    return "" if owner is None else (owner if isinstance(owner, str) and owner else None)


def _latest_drawing_for(
    events: Iterable[Mapping[str, Any]], milestone: str | None = None
) -> dict[str, Any] | None:
    validated, registered, last_seq, closed, fallback = {}, set(), {}, set(), None
    for index, event in enumerate(events):
        kind, payload = event.get("type"), _payload(event)
        if not _role_allowed(event):
            continue
        order = (event["seq"] if type(event.get("seq")) is int else index, index)
        if kind == "drawing.validated":
            did, rev = payload.get("drawing_id"), payload.get("revision")
            if isinstance(did, str) and type(rev) is int:
                validated[did], last_seq[did] = payload, max(last_seq.get(did, order), order)
                registered.add((did, rev))
                if milestone is None or payload.get("milestone") == milestone:
                    fallback = payload
        elif kind == "drawing.activated":
            drawing = payload.get("drawing")
            did, rev = (drawing.get("id"), drawing.get("rev")) if isinstance(drawing, dict) else (None, None)
            if isinstance(did, str) and type(rev) is int and (did, rev) in registered:
                last_seq[did] = max(last_seq.get(did, order), order)
        elif kind == "drawing.closed" and isinstance(payload.get("drawing_id"), str):
            closed.add(payload["drawing_id"])
        elif kind == "drawing.reopened" and isinstance(payload.get("drawing_id"), str):
            closed.discard(payload["drawing_id"])
    candidates = [
        (last_seq[did], payload) for did, payload in validated.items()
        if did not in closed and (milestone is None or payload.get("milestone") == milestone)
    ]
    return max(candidates, key=lambda item: item[0])[1] if candidates else fallback

def _read_drawing(root: Path, payload: Mapping[str, Any], *, max_bytes: int | None = None) -> dict[str, Any]:
    drawing_id = payload.get("drawing_id"); path = root / "drawings" / f"{drawing_id}.md"
    limit = max_bytes if max_bytes is not None else (MAX_DRAWING_BYTES if MAX_DRAWING_BYTES != _DEFAULT_DRAWING_BYTES else supervisor_preview.MAX_DRAWING_BYTES)
    try:
        with path.open("rb") as fh: raw = fh.read(max(0, limit) + 1)
        if len(raw) > max(0, limit): raise NextError(f"E_FIELD_OUT_OF_RANGE: /drawings/{drawing_id}.md: drawing file exceeds {limit} bytes", code="E_FIELD_OUT_OF_RANGE")
        block, findings = drawing_parse.parse_document(raw.decode("utf-8"))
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
        "hash": payload.get("drawing_hash"),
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


def _task_events(events: Iterable[Mapping[str, Any]]):
    for event in events:
        kind = str(event.get("type"))
        if (state := TASK_STATES.get(kind)) is None or not _role_allowed(event):
            continue
        payload = _payload(event)
        task_id, owner = payload.get("task_id"), _event_owner(event, payload)
        if isinstance(task_id, str) and owner is not None:
            yield kind, state, owner, task_id


def _task_states(events: Iterable[Mapping[str, Any]], drawing_id: str) -> dict[str, str]:
    return {
        task_id: state for kind, state, owner, task_id in _task_events(events)
        if owner == drawing_id or (owner == "" and kind not in ("task.skipped", "task.resumed"))
    }


def _accepted_tasks(events: Iterable[Mapping[str, Any]]) -> list[str]:
    states = {(owner, task_id): state for _, state, owner, task_id in _task_events(events) if owner}
    return sorted(plan_model.qualified(owner, tid) for (owner, tid), st in states.items() if st == "accepted")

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


def _current_task(root: Path, events: list[dict[str, Any]]) -> tuple[dict | None, dict | None]:
    verified = [event for event in events if _role_allowed(event)]
    active, registration, task_drawings, activations = ledger_view._drawing(verified)
    if active is None:
        return None, None
    scopes = deferred_resume.task_scopes(verified, {event["seq"] for event in verified})
    selected, states, _, _ = ledger_view._task_snapshot(verified, active, scopes, task_drawings, activations)
    if states.get(selected) != flow_model.CURRENT:
        return None, None
    try:
        block = ledger_view._registered_contract(root, registration)
    except (ValueError, OSError, RecursionError):
        return None, None
    return block, next((task for task in block["tasks"] if task["task_id"] == selected), None)


def collect_facts(root: str | Path = ".", *, events: list[dict[str, Any]] | None = None, now: datetime | None = None) -> dict[str, Any]:
    """只读地收集阶段判定所需的全部事实；不写盘、不取墙钟。"""
    base = Path(root)
    events = ledger_time_view.visible_prefix(_events(base) if events is None else events, now)
    prd_event = _latest(events, "prd.registered")
    arch_event = _latest(events, "arch.registered")
    milestones_event = _latest(events, "milestones.confirmed")
    plan_milestones = _plan_milestones(base)
    closed_milestones = _closed_milestones(events)
    current_milestone = next(
        (item for item in plan_milestones if item not in closed_milestones), None
    )
    if current_milestone is None:
        latest = _latest_drawing_for(events)
        current_milestone = latest.get("milestone") if isinstance(latest, dict) else None
    drawing_event = _latest_drawing_for(events, current_milestone)
    if drawing_event is None and not plan_milestones:
        drawing_event = _latest_drawing_for(events)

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
            key: milestones_event.get(key) for key in ("prd_id", "prd_rev", "arch", "plan_digest")
        }

    drawing = _read_drawing(base, drawing_event) if isinstance(drawing_event, dict) else None
    milestone = current_milestone or (
        drawing.get("milestone") if isinstance(drawing, dict) else None
    )
    verified = [event for event in events if _role_allowed(event)]
    states = (
        _task_states(verified, str(drawing["id"]))
        if isinstance(drawing, dict) and isinstance(drawing.get("id"), str)
        else {}
    )
    try:
        skips = dict(sorted(plan_model.fold_skips(verified).items()))
    except SkipStateError as exc:
        raise NextError(str(exc)) from exc

    pins: dict[str, bool | None] = {"prd": None, "arch": None, "milestones": None}
    if isinstance(milestones, dict) and isinstance(prd, dict):
        pins["milestones"] = (
            milestones.get("prd_id") == prd.get("id")
            and milestones.get("prd_rev") == prd.get("revision")
        )
    if isinstance(arch, dict) and isinstance(prd, dict):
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
    active_contract, current_task = _current_task(base, events)
    return {
        "prd": prd,
        "arch": arch, "arch_candidate": arch_candidate,
        "milestones": milestones,
        "drawing": drawing,
        "drawing_candidate": drawing_candidate,
        "drawing_drift": bool(isinstance(drawing, dict) and drawing.get("drift")),
        "drawing_drift_reason": (
            drawing.get("drift") if isinstance(drawing, dict) else ""
        ),
        "milestone": milestone,
        "task_states": states, "accepted_tasks": _accepted_tasks(verified), "skips": skips,
        "current_task": current_task, "active_contract": active_contract,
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


def _local_document(facts: Mapping[str, Any]) -> dict[str, Any]:
    stage = _local_stage(facts)
    return {
        "stage": stage,
        "action": _local_action(stage, facts),
        "skill": skill_for(stage),
        "blocked_by": [_local_blocker(stage, facts)],
        **route_fields(stage, facts),
    }


recommendation = _local_document


_HEADER = re.compile(r"<!-- preflight: task=(\S+) (drawing|order)=(\S+) stage=(\S+) write=(\S*) -->")
_HEADER_EXAMPLE = "<!-- preflight: task=DRW-0024/T05 drawing=DRW-0024 stage=build write=src/codist/a.py -->"
_TEST_MODULE = re.compile(r"tests\.(test_[A-Za-z0-9_]+)")
_ENTRY = re.compile(r"(?<!\w)-m[ \t]+codist\.\w+(?:\.\w+)*(?:[ \t]+[a-z][a-z0-9_-]*(?![\w./-]))?")
_ROUTE_KEYS = ("worker_type", "artifact_kind", "stage", "target", "task_kind")


def _preflight_path(path):
    return (is_safe_rel_path(path) and not re.search(r'[<>|?*"]', path)
            and not any(part.endswith((".", " ")) for part in path.split("/")))


def _preflight_authority(root, facts, events, task, mode, source):
    if mode == "order":
        path = (root / source).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("order 必须位于仓库内")
        order = json.loads(path.read_text(encoding="utf-8"))
        if (not isinstance(order, dict) or order.get("schema") != "codist/repair-order@1"
                or order.get("task") != task or not _preflight_path(order.get("spec"))
                or not isinstance(order.get("write"), list) or not all(map(_preflight_path, order["write"]))
                or not isinstance(order.get("no_write"), list) or not all(map(is_safe_rel_path, order["no_write"]))):
            raise ValueError(f"order 形状无效，或 order.task 与 {task} 不同")
        if denied := sorted({path for path in order["write"] if any(
                fnmatchcase(path.casefold(), pattern.casefold()) for pattern in order["no_write"])}):
            raise ValueError(f"order.write 与 no_write 冲突：{denied}")
        return set(order["write"])
    contract = facts.get("active_contract")
    if not contract or contract.get("drawing_id") != source:
        registration = _latest_drawing_for(event for event in events if _payload(event).get("drawing_id") == source
                                           and _role_allowed(event))
        contract = ledger_view._registered_contract(root, registration) if registration else {}
    declarations = next((item.get("declarations", {}) for item in contract.get("tasks", [])
                         if item["task_id"] == task.split("/")[1]), {})
    return {entry["path"] for key in ("created", "modified") for entry in declarations.get(key, [])}


def preflight(prompt_file: str | Path, root: str | Path = ".", *, text: str | None = None) -> dict[str, Any]:
    """Gate a dispatch without writing; the launcher can supply the exact text it will send."""
    root, prompt = Path(root), Path(prompt_file)
    blocks, warns, route = [], [], {}
    result = {"ok": False, "blocks": blocks, "warns": warns, "route": route, "task": None}

    def add(code, message, path=prompt.as_posix(), *, issues=blocks):
        issues.append({"code": code, "message": message, "path": path})

    def invalid(message):
        add("E_FIELD_OUT_OF_RANGE", message)
        return result

    try:
        if text is None:
            text = (root / prompt).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return invalid(f"读不到 UTF-8 prompt：{exc}")
    headers = [line for line in text.splitlines()[:10] if line.startswith("<!-- preflight:")]
    if not headers:
        add("E_PREFLIGHT_HEADER_MISSING", f"请在前 10 行加入机器头：{_HEADER_EXAMPLE}")
        return result
    if len(headers) != 1 or not (header := _HEADER.fullmatch(headers[0])):
        return invalid(f"前 10 行必须有唯一合法机器头：{_HEADER_EXAMPLE}")
    task, mode, source, stage, write = header.groups()
    result["task"] = task
    writes = set(write.split(",")) if write else set()
    if (mode == "drawing" and (not re.fullmatch(r"DRW-[0-9]{4}/T[0-9]{2}", task) or task.split("/")[0] != source)
            or mode == "order" and (not re.fullmatch(r"REPAIR-01/F0[1-9]", task)
                                    or not _preflight_path(source) or not source.endswith(".json"))
            or not all(map(_preflight_path, writes)) or (stage not in STAGES and stage != "build")):
        return invalid("task、drawing/order、stage 或 write 不合法；路径必须是安全的仓库相对 POSIX 路径")
    try:
        facts = collect_facts(root, events=(events := _events(root)))
    except NextError as exc:
        add(exc.code, str(exc))
        return result
    recommended = recommendation(facts)
    route.update({key: recommended[key] for key in _ROUTE_KEYS})
    declared_stage = "dispatch" if stage == "build" else stage
    repair_dispatch = mode == "order" and route["stage"] == "dispatch"
    if (declared_stage != route["stage"] or (mode == "drawing" and task != route["target"])
            or not (route["worker_type"] or repair_dispatch)):
        add("BLOCK_ROUTE_MISMATCH", f"expected next route {route}; prompt task={task}, stage={stage}")
    missing = sorted(name for name in set(_TEST_MODULE.findall(text)) if not (root / "tests" / f"{name}.py").is_file())
    if missing:
        add("E_PREFLIGHT_TEST_MISSING", "缺失测试模块：" + ", ".join(f"tests.{name}" for name in missing))
    authority_error = ""
    try:
        authority = _preflight_authority(root, facts, events, task, mode, source)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as exc:
        authority_error = f"；不能核验写集权威 {source}：{exc}"
        if mode == "order" or not writes:
            return invalid(authority_error[1:])
        authority = set()
    if unauthorized := sorted(writes - authority):
        add("E_PREFLIGHT_WRITE_UNAUTHORIZED", f"越权路径：{unauthorized}；{source} 已核验授权：{sorted(authority)}" + authority_error)
    if entries := set(_ENTRY.findall(text)):
        pattern = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(entries))) + r")(?![\w.-])")
        try:
            for path in sorted((root / "tests").glob("*.py")):
                relative = path.relative_to(root).as_posix()
                if relative not in writes and path.is_file() and pattern.search(path.read_text(encoding="utf-8", errors="replace")):
                    add("W_AFFECTED_TEST_OUTSIDE_WRITES", "命令入口关联的测试不在 write 中", relative, issues=warns)
        except OSError as exc:
            return invalid(f"不能扫描受影响测试：{exc}")
    result["ok"] = not blocks
    return result


def _preflight_cli(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.next preflight", description="只读派工预检")
    parser.add_argument("--prompt-file", required=True)
    parser.add_argument("--json", action="store_true", help="输出确定性 JSON")
    args = parser.parse_args(argv)
    document = preflight(args.prompt_file)
    if args.json:
        print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        for item in document["blocks"] + document["warns"]:
            print(f"{item['code']} {item['path']}: {item['message']}")
    return 0 if document["ok"] else 2


def _emit(document: Mapping[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render_text(document), end="")


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["preflight"]:
        return _preflight_cli(argv[1:])
    parser = argparse.ArgumentParser(prog="python -m codist.next", description="只读阶段判定；preflight 子命令检查派工 prompt")
    parser.add_argument("--preflight", action="store_true", help="一次列全阶段缺口")
    parser.add_argument("--json", action="store_true", help="输出确定性 JSON")
    args = parser.parse_args(argv)

    try:
        facts = collect_facts(".")
    except NextError as exc:
        msg = str(exc)
        print(msg if msg.startswith(f"{exc.code}: ") else f"{exc.code}: {msg}", file=sys.stderr)
        return 3

    document = preflight_document(facts) if args.preflight else recommendation(facts)
    _emit(document, as_json=args.json or args.preflight)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
