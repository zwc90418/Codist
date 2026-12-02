"""Authorized drawing amendment and supervisor startup rituals."""
from __future__ import annotations

import os
import re
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from . import clock, deferred_resume, flow_model, supervisor_authority, supervisor_loop
from .drawing_codes import is_blocking
from .drawing_parse import parse_document_bytes
from .drawing_registry import REGISTRY_PATH, artifact_bytes, load_registry
from .drawing_schema import drawing_hash
from .ledger_store import CURRENT_SEGMENT, Ledger


@dataclass(frozen=True)
class ApplyRequest:
    capability_ref: str | None
    task_id: str | None


class RitualError(ValueError):
    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(detail)


def safe_path(root: Path, path: Path) -> Path:
    """Reject links, reparse points, traversal and non-regular targets."""
    path = path.absolute()
    if not path.is_relative_to(root) or path == root or ".." in path.parts:
        raise RitualError("E_INPUT", "path must be inside the project root")
    for part in (root, *(parent for parent in reversed(path.parents) if parent.is_relative_to(root) and parent != root), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        directory = part != path
        if (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or (not stat.S_ISDIR(info.st_mode) if directory else not stat.S_ISREG(info.st_mode) or info.st_nlink != 1)):
            raise RitualError("E_INPUT", f"unsafe path: {part.relative_to(root)}")
    return path


def replace_bytes(path: Path, content: bytes) -> None:
    if path.is_file() and path.read_bytes() == content:
        return
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as stream:
            temp = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _preflight(root, candidate, request, reason, base, ledger):
    source = safe_path(root, candidate).read_bytes()
    block, findings = parse_document_bytes(source)
    if block is None or findings:
        return findings, None
    owner, revision = block.get("drawing_id"), block.get("revision")
    if not isinstance(owner, str) or not re.fullmatch(r"DRW-[0-9]+", owner, flags=re.ASCII) or type(revision) is not int or base < 1 or revision != base + 1:
        raise RitualError("E_REVISION_NOT_MONOTONIC", "candidate must match --of + 1 and identify a drawing")
    if not re.fullmatch(r"T[0-9]+", request.task_id or "", flags=re.ASCII):
        raise RitualError("E_FIELD_MISSING", "apply requires a task ID")
    if not request.capability_ref:
        raise RitualError("E_FIELD_MISSING", "apply requires --capability-ref")
    canonical = safe_path(root, root / "drawings" / f"{owner}.md")
    if canonical == candidate:
        raise RitualError("E_INPUT", "apply requires a separate candidate")
    artifact = canonical.with_name(f"{owner}.rev{revision}.json")
    archive = canonical.parent / "archive" / f"{owner}.rev{revision}.md"
    for target in (artifact, artifact.with_suffix(".json.tmp"), root / REGISTRY_PATH,
                   root / REGISTRY_PATH.with_suffix(".json.tmp"), archive, root / "OWNERS.json", root / "OWNERS.json.tmp",
                   ledger.path, ledger.head_path, ledger.lock_path, ledger.head_path.with_suffix(".json.tmp")):
        safe_path(root, target)
    if not ledger.lock_path.is_file() or not ledger.lock_path.stat().st_size:
        raise RitualError("E_INPUT", "apply requires an existing initialized ledger lock")
    ledger_path = root / "ledger" / "archive"
    if ledger_path.exists():
        safe_path(root, ledger_path / "sentinel")
    events = ledger.verified_events()
    moment = clock.utc_now()
    visible = supervisor_authority._ordered_events(events, now=moment)
    if reason != "repair" or not supervisor_authority._repair_grant_matches(
        visible, request.capability_ref, drawing_id=owner, base_rev=base, cand_rev=revision, moment=moment,
    ):
        raise RitualError("E_CAPABILITY", "apply requires a current repair-amend grant for this drawing and revision")
    context = deferred_resume.DrawingContext()
    for event in visible:
        context.record(event)
    active, _ = context.active_registration()
    matching = [row for row in events if row["type"] == "drawing.validated" and row["payload"]["drawing_id"] == owner]
    latest = max(matching, key=lambda row: row["payload"]["revision"], default=None)
    if latest is None or active not in ({"id": owner, "rev": base}, {"id": owner, "rev": revision}):
        raise RitualError("E_DRAWING_NOT_ACTIVE", "apply requires the active drawing and base revision")
    pin = latest["payload"]
    digest = drawing_hash(block)
    recorded = pin["revision"] == revision and pin["drawing_hash"] == digest and pin.get("reason") == reason
    if not recorded and pin["revision"] != base:
        raise RitualError("E_REVISION_NOT_MONOTONIC", "candidate conflicts with the latest registration")
    if not recorded and supervisor_authority._drawing_work_facts(visible, owner)[1] >= supervisor_authority.effective_amend_budget(visible, owner):
        raise RitualError("E_SCOPE_FROZEN", "repair amend budget exhausted")
    old = next((row["payload"] for row in matching if row["payload"]["revision"] == base), None)
    raw = canonical.read_bytes()
    live, problems = parse_document_bytes(raw)
    if not old or problems or live is None or (live.get("revision"), drawing_hash(live)) not in (
        ((base, old["drawing_hash"]), (revision, digest)) if recorded else ((base, old["drawing_hash"]),)
    ) or (live.get("revision") == revision and raw != source):
        raise RitualError("E_SCOPE_FROZEN", "canonical drawing does not match the registered base or this exact candidate")
    if archive.exists() and archive.read_bytes() != source:
        raise RitualError("E_SCOPE_FROZEN", "candidate differs from the archived revision")
    materialized = artifact.exists()
    if materialized and artifact.read_bytes() != artifact_bytes(block):
        raise RitualError("E_SCOPE_FROZEN", "registered artifact differs from the candidate")
    if not any(isinstance(task, dict) and task.get("task_id") == request.task_id for task in block.get("tasks", ())):
        raise RitualError("E_SCOPE_FROZEN", "candidate must retain the active task")
    task_obj = {"kind": "task", "id": f"{owner}/{request.task_id}", "rev": revision}
    activation = next((row for row in events if row["type"] == "task.activated" and row["object"] == task_obj), None)
    group = {"id": owner, "rev": revision}
    drawing_activation = next((row for row in events if row["type"] == "drawing.activated" and row["payload"]["drawing"] == group), None)
    if activation:
        activated_at = supervisor_authority._parse_iso_aware(activation["at"])
        preceding = [row for row in visible if row["seq"] < activation["seq"]]
        if (not recorded or activation["seq"] <= latest["seq"] or activated_at is None
                or activation["actor"]["role"] != "supervisor"
                or not supervisor_authority._repair_grant_matches(
                    supervisor_authority._ordered_events(preceding, now=activated_at), activation["payload"].get("capability_ref"),
                    drawing_id=owner, base_rev=base, cand_rev=revision, moment=activated_at)):
            raise RitualError("E_SCOPE_FROZEN", "task activation was not issued for this registered amendment")
    if drawing_activation and (not recorded or drawing_activation["seq"] <= latest["seq"]):
        raise RitualError("E_SCOPE_FROZEN", "drawing activation precedes this registered amendment")
    snap = supervisor_authority._derive_snapshot(visible, ledger_segment=CURRENT_SEGMENT, drawing_id=owner, task_id=None)
    if active["rev"] == base and (snap.task_id != request.task_id or snap.task_state not in (flow_model.CURRENT, flow_model.REPAIRING, flow_model.BLOCKED)):
        raise RitualError("E_SCOPE_FROZEN", "apply requires the active, non-terminal task on the base")
    if active["rev"] == revision and not activation:
        raise RitualError("E_SCOPE_FROZEN", "active candidate lacks its amendment task activation")
    if activation and not drawing_activation and active["rev"] != base:
        raise RitualError("E_SCOPE_FROZEN", "partial apply no longer targets the active base")
    registered = recorded and materialized and archive.exists() and any(
        entry.get("drawing_id") == owner and entry.get("revision") == revision and entry.get("drawing_hash") == digest
        for entry in load_registry(root)
    )
    return [], (source, block, events, canonical, registered, activation, drawing_activation, task_obj, group)


def amend_apply(path, *, root, request, reason, of, validate, commit, archive, dropped=None):
    """Recheck the write plan under the ledger lock before advancing any durable state."""
    root, path = Path(root).resolve(strict=True), Path(path).absolute()
    ledger = Ledger(root, retry_busy=True)
    def prepare():
        findings, facts = _preflight(root, path, request, reason, of, ledger)
        if facts is None:
            return findings, None, None, []
        findings, record, drops = validate(facts[1], facts[2])
        return findings, facts, record, drops
    try:
        findings, facts, _, _ = prepare()
        if facts is None or is_blocking(findings):
            return findings
        expected = facts[0]
        with ledger.locked():
            findings, facts, record, drops = prepare()
            if facts is None or is_blocking(findings):
                return findings
            if facts[0] != expected:
                raise RitualError("E_SCOPE_FROZEN", "candidate changed while taking the ledger lock")
            source, block, _, canonical, registered, activation, drawing_activation, task_obj, group = facts
            if registered and activation and drawing_activation and canonical.read_bytes() == source:
                return findings
            commit(block, ledger, record)
            archive(root, group["id"], group["rev"], source)
            replace_bytes(canonical, source)
            actor = {"role": "supervisor", "id": "codist.supervisor"}
            if not activation:
                ledger.append("task.activated", actor, task_obj,
                              {"drawing_id": group["id"], "task_id": request.task_id, "capability_ref": request.capability_ref},
                              locked=True, at=clock.utc_now().isoformat())
            if not drawing_activation:
                ledger.append("drawing.activated", actor, {"kind": "drawing", "id": group["id"]},
                              {"drawing": group}, locked=True, at=clock.utc_now().isoformat())
        if dropped is not None:
            dropped.extend(drops)
        return findings
    except RitualError as exc:
        return [{"code": exc.code, "severity": "block", "path": "/apply", "message": str(exc)}]


@contextmanager
def archive_wake(verify_live, name: str, writer_lock):
    """Snapshot the old packet before recovery and archive only that packet after it."""
    logical = f"/run/supervisor/{name}"

    def snapshot(pinned):
        try:
            fd = supervisor_loop._open_file_fd(pinned, name, "read", logical)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if info.st_nlink != 1:
                raise RitualError("E_INPUT", "wake packet must be a single-link file")
            data = handle.read(65537)
            if len(data) > 65536:
                raise RitualError("E_INPUT", "wake packet exceeds the 64 KiB read limit")
            return (info.st_dev, info.st_ino), data

    with writer_lock():
        original = snapshot(verify_live())
    yield
    if original is not None:
        with writer_lock():
            pinned = verify_live()
            archived = f"wake_packet.archived-{uuid4().hex}.json"
            if snapshot(pinned) == original:
                supervisor_loop._rotate_file(pinned, name, archived, logical)
            else:
                supervisor_loop._write_atomic_pinned(pinned, archived, original[1], logical)
