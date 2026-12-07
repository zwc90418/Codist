"""Drawing revision activation for manual dispatch and supervisor ticks."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
import json
import stat
from datetime import datetime
from hashlib import file_digest
from pathlib import Path

from typing import Any

from . import arch_schema, arch_snapshot, clock, drawing_inputs, drawing_parse, drawing_registry, ledger_time_view, next_model, ownership, plan_model, prd_parse, supervisor_loop, supervisor_queue
from .canonical import content_hash
from .ledger_core import DRAWING_ACTIVATED, DRAWING_ACTIVATION_ID, LedgerBusy, LedgerError, allowed_roles, validate_append_at
from .ledger_store import FUTURE_AT_TOLERANCE, Ledger


_REGISTERED_SPEC = {"prd.registered": ("prd", "prd_id", prd_parse.parse_document), "arch.registered": ("arch", "arch_id", arch_schema.parse), "drawing.validated": ("drawings", "drawing_id", drawing_parse.parse_document)}


class ActivationError(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def activation_events(root: str | Path) -> list[dict]:
    return [event for event in Ledger(root).verified_events() if event["type"] == DRAWING_ACTIVATED]


def _find_activation(events: Iterable[dict], drawing_id: str, revision: int) -> dict | None:
    identity = {"id": drawing_id, "rev": revision}
    return next((event for event in events
                 if event["type"] == DRAWING_ACTIVATED and event["payload"]["drawing"] == identity), None)


def _is_registered(events: Iterable[dict], drawing_id: str, revision: int) -> bool:
    return any(
        event["type"] == "drawing.validated"
        and event["payload"]["drawing_id"] == drawing_id
        and event["payload"]["revision"] == revision
        for event in events
    )


def _find(store: Ledger, drawing_id: str | None, revision: int | None) -> dict | None:
    if not isinstance(drawing_id, str) or type(revision) is not int:
        return None
    events = store.verified_events()
    if not _is_registered(events, drawing_id, revision):
        return None
    return _find_activation(events, drawing_id, revision)


def is_active(root: str | Path, drawing_id: str | None, revision: int | None) -> bool:
    return _find(Ledger(root), drawing_id, revision) is not None


def require_active(
    root: str | Path, drawing_id: str | None, revision: int | None, *, mode: str = "dispatch",
) -> dict | None:
    if mode == "dry_run":
        return None
    event = _find(Ledger(root), drawing_id, revision)
    if event is None:
        raise ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not active")
    return event


def _check_legacy_at(at: str | None, now: Callable[[], datetime] | None) -> None:
    if at in (None, ""):
        raise ActivationError("E_FIELD_MISSING", "--at is required before DRW-0064 activation")
    validate_append_at(at)
    current = clock.utc_now() if now is None else now()
    if not ledger_time_view.within_future_tolerance(at, clock_read=current):
        raise ActivationError("E_FIELD_OUT_OF_RANGE", f"at exceeds future tolerance ({FUTURE_AT_TOLERANCE.total_seconds():g}s)")


def activate(
    root: str | Path, drawing_id: str, revision: int, *, actor: dict[str, str], at: str | None = None,
    ledger: Ledger | None = None, now: Callable[[], datetime] | None = None,
    _planned_at: datetime | None = None,
) -> dict:
    """Record activation for a registered revision selected by the supervisor."""
    if drawing_id is None or drawing_id == "" or revision is None:
        raise ActivationError("E_FIELD_MISSING", "drawing_id and revision are required")
    if not isinstance(drawing_id, str) or DRAWING_ACTIVATION_ID.fullmatch(drawing_id) is None:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "drawing_id must match DRW-<digits>")
    if type(revision) is not int or revision < 1:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "revision must be a positive integer")
    store = ledger if ledger is not None else Ledger(root, clock_source=now)
    obj = {"kind": "drawing", "id": drawing_id}
    payload = {"drawing": {"id": drawing_id, "rev": revision}}
    try:
        validate_append_at(at)
        if at is not None:
            _check_legacy_at(at, now)
        elif not store.dir.exists():
            _check_legacy_at(_planned_at.isoformat() if _planned_at is not None else None, now)
        with store.locked():
            store.check_explicit_at(at)
            if at is None and _planned_at is not None:
                at = store.legacy_stamp(_planned_at.isoformat())
            if not store.monotonic_writes():
                _check_legacy_at(at, now)
            if actor.get("role") not in allowed_roles(DRAWING_ACTIVATED):
                return store.append(DRAWING_ACTIVATED, actor, obj, payload, at=at, locked=True)
            events = store.verified_events()
            if not _is_registered(events, drawing_id, revision):
                raise ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not registered")
            existing = _find_activation(events, drawing_id, revision)
            if existing is not None:
                return existing
            return store.append(DRAWING_ACTIVATED, actor, obj, payload, at=at, locked=True)
    except LedgerBusy:
        raise
    except LedgerError as exc:
        raise ActivationError(exc.code, exc.detail) from exc


def registered_contract(root: Path, registration: dict) -> dict:
    drawing_id, revision = registration["drawing_id"], registration["revision"]
    current = drawing_inputs.read_repo_drawing(root, drawing_id, strict_io=True)
    if current is None or current.get("revision") != revision:
        current = drawing_inputs._read_historical_block(root, drawing_id, revision)
    if (current is None or current.get("drawing_id") != drawing_id
            or not drawing_inputs._block_authentic(current, [registration])):
        raise ValueError(f"cannot verify registered drawing {drawing_id} rev{revision}")
    return current

def registered_core_targets(root: Path, events: Sequence[Mapping[str, Any]]) -> dict[str, tuple[str, Any, set[tuple[str, int]], bool]]:
    targets: dict[str, tuple[str, Any, set[tuple[str, int]], bool]] = {}
    for ev in events:
        if not (spec := _REGISTERED_SPEC.get(ev.get("type", ""))) or not isinstance(name := (pay := ev.get("payload") or {}).get(spec[1]), str) or type(rev := pay.get("revision")) is not int: continue
        folder, key, parser = spec; ident = (name, rev); targets.setdefault(f"{folder}/{name}.md", (key, parser, set(), False))[2].add(ident); targets[arch_snapshot.snapshot_path(root, name, rev).relative_to(root).as_posix() if folder == "arch" else f"{folder}/archive/{name}.rev{rev}.md"] = (key, parser, {ident}, True)
        if folder in ("prd", "drawings"): targets[f"{folder}/{name}.rev{rev}.json"] = (key, None if folder == "prd" else (lambda _t, p=dict(pay): ((r := drawing_registry._artifact_matches(root, p))[0], [r[1]] if r[1] else [])), {ident}, True)
    return targets


def file_sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def task_write_contract(
    root: Path, pin: supervisor_queue.DrawingPin, task_id: str, normalize: Callable[..., str],
) -> tuple[frozenset[str], dict[str, dict[str, Any]]] | None:
    block = drawing_registry._registered_text_block(root, pin.drawing_id, pin.revision, pin.drawing_hash)
    if block is None or not isinstance(block.get("tasks"), list):
        return None
    task = next((row for row in block["tasks"] if isinstance(row, Mapping) and row.get("task_id") == task_id), None)
    if task is None:
        return None

    declarations = task.get("declarations")
    declarations = declarations if isinstance(declarations, Mapping) else {}
    scope = set()
    rules = {}
    for kind in ("modified", "created", "retires", "writes"):
        for entry in declarations.get(kind) or ():
            if isinstance(entry, Mapping) and isinstance(entry.get("path"), str):
                path = entry["path"]
            elif kind == "writes" and isinstance(entry, str):
                path = entry
            else:
                continue
            relative = normalize(path, "/adhoc/write_authority", allow_dir=kind in ("created", "writes"))
            scope.add(relative)
            if kind == "modified" and (ownership._line_ranges(entry) or entry.get("fields")):
                rules[relative] = dict(entry)
    for item in task.get("deliverables") or ():
        if isinstance(item, Mapping) and item.get("kind") == "artifact" and isinstance(item.get("name"), str):
            scope.add(normalize(item["name"], "/adhoc/write_authority"))
    return frozenset(scope), rules


def fingerprint_core(root: Path, rel: str, conf: tuple[str, Any, set[tuple[str, int]], bool] | None) -> str | None:
    path = root / rel
    if any(anc != Path(".") and supervisor_loop._is_link((root / anc).lstat()) for anc in reversed(path.relative_to(root).parents)) or supervisor_loop._is_link(path.lstat()): raise ValueError("core protected path or ancestor is linked")
    if stat.S_ISDIR(mode := path.lstat().st_mode) and conf is None: return "dir"
    if not stat.S_ISREG(mode): raise ValueError("core protected path is not a regular file")
    if rel == "ledger/.lock":
        return "lock"
    digest = file_sha256(path)
    if conf is None:
        return "file:" + digest
    key, parser, idents, fixed = conf; blk, findings = parser(path.read_text(encoding="utf-8")) if parser else (json.loads(path.read_text(encoding="utf-8"))["machine"], [])
    return (_ for _ in ()).throw(ValueError("corrupt registered confirmation")) if not isinstance(blk, dict) or findings else (("conf:" + content_hash([ident, {k: blk[k] for k in ("confirmation",) if k in blk}, digest])) if (ident := (blk.get(key), blk.get("revision"))) in idents else ((_ for _ in ()).throw(ValueError("registered archive identity mismatch")) if fixed else None))


def ready_task_preview(root: Path, events: Sequence[Mapping[str, Any]], pin: supervisor_queue.DrawingPin) -> str | None:
    if (block := drawing_registry._registered_text_block(root, pin.drawing_id, pin.revision, pin.drawing_hash)) is None or not isinstance(block.get("tasks"), list): return None
    ev_list, tasks = list(events), block["tasks"]
    if (act := next((t["task_id"] for t in tasks if plan_model.task_state(ev_list, pin.drawing_id, t["task_id"]) == "active"), None)) is not None: return f"{pin.drawing_id}/{act}"
    try: skips = plan_model.fold_skips(ev_list, pin.drawing_id)
    except plan_model.SkipStateError: skips = {}
    return f"{pin.drawing_id}/{nxt['task_id']}" if (nxt := next_model._ready_task({"drawing": {"id": pin.drawing_id, "tasks": tasks}, "task_states": {t["task_id"]: plan_model.task_state(ev_list, pin.drawing_id, t["task_id"]) for t in tasks}, "accepted_tasks": {ev["object"]["id"] for ev in ev_list if ev.get("type") == "task.accepted" and isinstance(ev.get("object"), Mapping) and isinstance(ev["object"].get("id"), str)}, "skips": skips})) is not None else None
