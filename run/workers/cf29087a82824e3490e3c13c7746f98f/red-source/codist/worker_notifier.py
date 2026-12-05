"""Publish a worker's terminal notification without scheduling supervisor work."""

from __future__ import annotations

import json, math
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path, PureWindowsPath
from typing import Protocol

from .canonical import canonical_bytes


class TerminalState(StrEnum):
    READY_TO_ACCEPT = "ready_to_accept"
    MAX_ROUNDS_REACHED = "max_rounds_reached"
    ARGUE_PENDING = "argue_pending"
    PROPOSE_PENDING = "propose_pending"
    CHANNEL_DEFERRED = "channel_deferred"
    FAILED = "failed"
    TIMED_OUT = "timed_out"


PENDING_STATES = frozenset({TerminalState.ARGUE_PENDING, TerminalState.PROPOSE_PENDING, TerminalState.MAX_ROUNDS_REACHED})


@dataclass(frozen=True, slots=True)
class DoneEnvelope:
    """Caller-supplied terminal facts; use None for artifacts not produced."""

    run_id: str
    terminal_state: TerminalState | str
    duration_s: float
    receipt_path: str | None
    report_path: str | None
    suggested_action: str
    dispatch_id: str | None = None
    notes: tuple[str, ...] = ()
    evidence: dict[str, str] | None = None


class SupervisorNotifier(Protocol):
    def __call__(self, envelope: DoneEnvelope, /) -> None: ...


class NotificationInputError(ValueError):
    code = "E_FIELD_OUT_OF_RANGE"


class NotificationConflictError(RuntimeError):
    """A terminal notification already exists for this run_id."""


def report_destination(dispatch_id: str) -> str:
    return f"reviews/{dispatch_id}.json"


def declared_pause(run_dir: Path, dispatch_id: str, run_id: str):
    path = run_dir / "terminal.json"
    try:
        if path.lstat().st_size > 8192 or path.resolve(strict=True) != path or not path.is_file():
            raise NotificationInputError("unsafe terminal result")
    except FileNotFoundError:
        return None
    data = json.loads(path.read_bytes())
    if (not isinstance(data, dict) or data.keys() != {"dispatch_id", "run_id", "terminal_state"}
            or (data["dispatch_id"], data["run_id"]) != (dispatch_id, run_id)
            or data["terminal_state"] not in PENDING_STATES):
        raise NotificationInputError("terminal result does not declare a pending state for this dispatch and run")
    return TerminalState(data["terminal_state"])


def _target_name(envelope: DoneEnvelope) -> str:
    if not isinstance(envelope, DoneEnvelope):
        raise NotificationInputError("expected a DoneEnvelope")
    if not isinstance(envelope.run_id, str) or not re.fullmatch(r"[a-z0-9_-]+", envelope.run_id):
        raise NotificationInputError("run_id must be a single lowercase ASCII filename token")
    name = f"{envelope.run_id}.done.json"
    if PureWindowsPath(name).is_reserved():
        raise NotificationInputError("run_id produces a reserved filename")
    try:
        TerminalState(envelope.terminal_state)
    except ValueError as exc:
        raise NotificationInputError("unknown worker terminal_state") from exc
    if type(envelope.duration_s) not in (int, float) or not 0 <= envelope.duration_s < math.inf:
        raise NotificationInputError("duration_s must be finite and non-negative")
    for field in ("receipt_path", "report_path", "suggested_action"):
        value = getattr(envelope, field)
        if value is None and field != "suggested_action":
            continue
        if not isinstance(value, str) or not value.strip() or "\0" in value:
            raise NotificationInputError(f"{field} must be non-empty text")
    if envelope.dispatch_id is not None and not re.fullmatch(r"D-[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}", envelope.dispatch_id):
        raise NotificationInputError("invalid dispatch_id")
    return name


def deliver(run_dir: Path, envelope: DoneEnvelope, notifier: SupervisorNotifier | None = None) -> Path:
    """Publish to run_dir/inbox, then call the optional notifier with the original envelope.

    The caller owns the run directory and supplies the duration and suggested action.
    Only the first publication for a run_id may invoke its configured callback.
    Repeated attempts are conflicts, not acknowledgments of callback delivery.
    If the callback raises, the error propagates and the published envelope remains;
    this seam does not retry or reconcile delivery after an interruption.
    """
    target = run_dir / "inbox" / _target_name(envelope)
    if notifier is not None and not callable(notifier):
        raise NotificationInputError("notifier must be callable")
    data = canonical_bytes({key: value for key, value in asdict(envelope).items()
                            if key not in ("dispatch_id", "notes", "evidence") or value})
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, filename = tempfile.mkstemp(prefix=".done-", dir=target.parent)
    temporary = Path(filename)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, target)
        except FileExistsError as exc:
            raise NotificationConflictError(f"run_id {envelope.run_id!r} already has an envelope") from exc
        if notifier is not None:
            notifier(envelope)
    except BaseException as error:
        try:
            temporary.unlink(missing_ok=True)
        except OSError as cleanup_error:
            error.add_note(f"temporary notification cleanup failed: {cleanup_error}")
        raise
    temporary.unlink(missing_ok=True)
    return target
