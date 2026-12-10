"""图纸注册归档快照（T04b）：首次注册原子落盘，已存在不重写。"""
from __future__ import annotations

import errno, json, os
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Any

from . import ledger_store, projection_lock, projection_publication
from .canonical import sha256_hex
from .ledger_codes import LedgerError
from .ledger_core import LedgerBusy
from .projection_publication import (
    BootstrapResult, Endpoint, MAX_RECORD_BYTES as MAX_SNAPSHOT_BYTES,
    SnapshotConflictError as SnapshotConflictError, verify_bounded_sha256 as verify_bounded_sha256,
)

ARCHIVE_DIR = Path("drawings") / "archive"
_OWNERS_CAPTURE: ContextVar[list[bytes] | None] = ContextVar("codist_owners_capture", default=None)

def _read_verified_ledger(base: Path) -> list[dict[str, Any]]:
    return ledger_store._LedgerHead.verified_events(ledger_store.Ledger(base))

@contextmanager
def sidecar_lock(lock_path: Path) -> Iterator[None]:
    """Serialize projection and snapshot updates using the OS-confirmed projection lock domain."""
    with projection_lock.sidecar_lock(lock_path):
        yield

def assert_lock_available(lock_path: Path) -> None:
    """Non-mutating shared-lock probe: raise LedgerBusy iff an exclusive writer holds ledger/.lock."""
    if not lock_path.is_file():
        return
    fd = os.open(lock_path, os.O_RDONLY)
    try:
        if os.fstat(fd).st_size == 0:
            return
        if os.name == "nt":
            import ctypes, ctypes.wintypes as wt, msvcrt
            class _Ov(ctypes.Structure):
                _fields_ = [("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("lo", wt.DWORD), ("hi", wt.DWORD), ("ev", wt.HANDLE)]
            k32, h, ov = ctypes.WinDLL("kernel32", use_last_error=True), wt.HANDLE(msvcrt.get_osfhandle(fd)), _Ov()
            k32.LockFileEx.argtypes, k32.LockFileEx.restype = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.POINTER(_Ov)], wt.BOOL
            k32.UnlockFileEx.argtypes, k32.UnlockFileEx.restype = [wt.HANDLE, wt.DWORD, wt.DWORD, wt.DWORD, ctypes.POINTER(_Ov)], wt.BOOL
            if not k32.LockFileEx(h, 0x1, 0, 1, 0, ctypes.byref(ov)):
                lock_error = ctypes.get_last_error()
                if lock_error == 33:
                    raise LedgerBusy("另一个写者正持有账本锁")
                raise ctypes.WinError(lock_error)
            k32.UnlockFileEx(h, 0, 1, 0, ctypes.byref(ov))
            return
        fcntl = __import__("fcntl")
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EAGAIN, errno.EACCES, errno.EDEADLK):
                raise LedgerBusy("另一个写者正持有账本锁") from exc
            raise
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)

def atomic_replace(
    path: Path, data: bytes, *, replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None = None
) -> None:
    """Write via a unique sibling temp file + fsync + atomic os.replace."""
    capture = _OWNERS_CAPTURE.get()
    if capture is not None and path.name == "OWNERS.json":
        capture.append(data)
        return
    projection_publication.atomic_replace(path, data, replace_fn=replace_fn)

def _capture_owners(fn: Callable[[], Any]) -> list[bytes]:
    box: list[bytes] = []
    token = _OWNERS_CAPTURE.set(box)
    try:
        fn()
    finally:
        _OWNERS_CAPTURE.reset(token)
    return box

def _capture_owners_bytes(rebuild_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any], blocks: Sequence[dict[str, Any]], base: Path) -> bytes:
    """Invoke ownership.rebuild_owners purely in-memory by intercepting OWNERS.json atomic_replace."""
    box = _capture_owners(lambda: rebuild_owners_fn(blocks, base / ".codist-owners-capture-nonexistent"))
    if len(box) != 1:
        raise LedgerError("无法在发布前确定 OWNERS.json 目标字节", code="E_HEAD_MISMATCH")
    return box[0]

def write_immutable_bytes(
    path: Path, data: bytes, *, lock_path: Path, conflict_code: str = "E_REVISION_REWRITTEN",
    replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None = None,
) -> tuple[Path, bool]:
    """Same-bytes reuse; different-bytes refuse without overwriting or deleting."""
    with sidecar_lock(lock_path):
        return projection_publication.write_immutable_bytes_locked(
            path, data, conflict_code=conflict_code, write_fn=lambda target, raw: atomic_replace(target, raw, replace_fn=replace_fn),
        )

def signed_archive_matches(events, drawing_id, revision, reviewed_sha, archive_sha) -> bool:
    """Accept a signed derivative only when registration bound both byte sequences."""
    identity = {"kind": "drawing", "id": drawing_id, "rev": revision}
    return any(ev["type"] == "drawing.validated" and ev["object"] == identity and ev["actor"].get("reviewed_source_sha256") == reviewed_sha and ev["actor"].get("signed_archive_sha256") == archive_sha for ev in events)

def archive_matches(events, drawing_id, revision, reviewed, archived) -> bool:
    return True if reviewed is None or reviewed == archived else signed_archive_matches(events(), drawing_id, revision, sha256_hex(reviewed), sha256_hex(archived))

def _check_archive_args(drawing_id: str, revision: int, source: bytes) -> None:
    if (not isinstance(drawing_id, str) or not drawing_id.strip() or drawing_id in (".", "..")
            or "/" in drawing_id or "\\" in drawing_id or "\0" in drawing_id or Path(drawing_id).name != drawing_id):
        raise ValueError(f"invalid drawing_id: {drawing_id!r}")
    if type(revision) is not int or revision < 1:
        raise ValueError(f"invalid revision: {revision!r}")
    if not isinstance(source, bytes):
        raise TypeError("source must be bytes")

def archive_snapshot(root: str | Path, drawing_id: str, revision: int, source: bytes) -> Path | None:
    """将注册时的原始图纸字节原子写入 ``drawings/archive/<id>.rev<rev>.md``。"""
    _check_archive_args(drawing_id, revision, source)
    target = Path(root) / ARCHIVE_DIR / f"{drawing_id}.rev{revision}.md"
    if os.path.lexists(target):
        return None
    atomic_replace(target, source)
    return target

def write_immutable_archive(root: str | Path, drawing_id: str, revision: int, source: bytes) -> tuple[Path, bool]:
    _check_archive_args(drawing_id, revision, source)
    base = Path(root)
    return write_immutable_bytes(base / ARCHIVE_DIR / f"{drawing_id}.rev{revision}.md", source, lock_path=base / "drawings" / ".lock", conflict_code="E_REVISION_REWRITTEN")

def write_immutable_drawing_json(root: str | Path, drawing_id: str, revision: int, data: bytes) -> tuple[Path, bool]:
    base = Path(root)
    return write_immutable_bytes(base / "drawings" / f"{drawing_id}.rev{revision}.json", data, lock_path=base / "drawings" / ".lock", conflict_code="E_REVISION_REWRITTEN")

def _event_archive_binding(event: Mapping[str, Any]) -> tuple[bool, str | None, str]:
    actor = event.get("actor") if isinstance(event, Mapping) else None
    if not isinstance(actor, Mapping):
        return True, None, ""
    prim = [actor[k] for k in ("signed_archive_sha256", "apply_source_sha256", "archive_sha256") if k in actor]
    if any(not projection_publication.is_hex64(v) for v in prim) or ("reviewed_source_sha256" in actor and not projection_publication.is_hex64(actor["reviewed_source_sha256"])):
        return False, None, "归档绑定摘要格式非法"
    if len(set(prim)) > 1:
        return False, None, "同一事件存在多个冲突的归档绑定摘要"
    return True, (prim[0] if prim else actor.get("reviewed_source_sha256")), ""

def bound_archive_sha(event: Mapping[str, Any]) -> str | None:
    ok, bound, _ = _event_archive_binding(event)
    return bound if ok else None

def archive_binding_findings(events: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    ordered = sorted((ev for ev in events if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated"),
                     key=lambda ev: ev.get("seq") if type(ev.get("seq")) is int else -1)
    seen: dict[tuple[str, int], str | None] = {}
    findings: list[dict[str, str]] = []
    for ev in ordered:
        payload = ev.get("payload")
        if not isinstance(payload, Mapping) or not isinstance(payload.get("drawing_id"), str) or type(payload.get("revision")) is not int:
            continue
        key = (payload["drawing_id"], payload["revision"])
        ok, bound, err = _event_archive_binding(ev)
        if not ok:
            findings.append({"code": "E_REGISTRY_DRIFT", "severity": "block", "path": "drawings/REGISTRY.json", "message": f"{key[0]} rev{key[1]} {err}（seq={ev.get('seq')}）"})
        elif key in seen and seen[key] != bound:
            findings.append({"code": "E_REGISTRY_DRIFT", "severity": "block", "path": "drawings/REGISTRY.json", "message": f"{key[0]} rev{key[1]} 重复事件归档绑定冲突（seq={ev.get('seq')}）"})
        elif key not in seen:
            seen[key] = bound
    return findings

def _blocks_declare_owners(blocks: Sequence[Mapping[str, Any]]) -> bool:
    return any(
        isinstance(t, Mapping) and isinstance(d := t.get("declarations"), Mapping) and isinstance(raw := d.get("owners"), list) and bool(raw)
        for blk in blocks for t in (blk.get("tasks") if isinstance(blk.get("tasks"), list) else ())
    )

def _drawing_truth_rows(physical: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], Endpoint]:
    rows, seen, last_ep = [], set(), Endpoint(0, None)
    for ev in physical:
        if not isinstance(ev, Mapping) or ev.get("type") != "drawing.validated" or not isinstance(p := ev.get("payload"), Mapping):
            continue
        if not isinstance(p.get("drawing_id"), str) or type(p.get("revision")) is not int:
            continue
        prd_obj = p.get("prd") if isinstance(p.get("prd"), Mapping) else {}
        if type(ev.get("seq")) is int and isinstance(ev.get("hash"), str):
            last_ep = Endpoint(ev["seq"], ev["hash"])
        key = (p["drawing_id"], p["revision"])
        if key not in seen:
            seen.add(key)
            rows.append({"drawing_id": p["drawing_id"], "revision": p["revision"], "drawing_hash": p.get("drawing_hash"), "prd_hash": prd_obj.get("hash"), "at": ev.get("at")})
    return rows, last_ep

def _bootstrap_drawing_endpoint(base: Path, physical: Sequence[Mapping[str, Any]]) -> BootstrapResult:
    from .drawing_registry import REGISTRY_PATH, REGISTRY_SCHEMA, _artifact_matches

    reg_path = base / REGISTRY_PATH
    if not os.path.lexists(reg_path):
        return BootstrapResult("missing")
    try:
        projection_publication.reject_unsafe_file(reg_path)
        doc = json.loads(reg_path.read_bytes().decode("utf-8"))
    except (LedgerError, OSError, UnicodeDecodeError, ValueError) as exc:
        return BootstrapResult("corrupt", detail=f"drawings/REGISTRY.json 损坏，无法首次迁移引导：{exc}")
    if not isinstance(doc, dict) or doc.get("schema") != REGISTRY_SCHEMA or not isinstance(doc.get("entries"), list):
        return BootstrapResult("corrupt", detail="drawings/REGISTRY.json 结构非法，无法首次迁移引导")
    truth, last_ep = _drawing_truth_rows(physical)
    status, detail = projection_publication.check_existing_rows(doc["entries"], truth, key_fn=lambda r: (r.get("drawing_id"), r.get("revision")), label="drawings/REGISTRY.json")
    if status == "exact":
        if not os.path.lexists(base / "OWNERS.json"):
            blocks = [blk for ev in physical if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated" and isinstance(ev.get("payload"), Mapping)
                      for blk, err in [_artifact_matches(base, dict(ev["payload"]))] if err is None and blk is not None]
            if _blocks_declare_owners(blocks):
                return BootstrapResult("ambiguous", detail="drawings/REGISTRY.json 存在但 OWNERS.json 缺失，无法证明共享端点已完整发布")
        return BootstrapResult("unique", last_ep)
    return BootstrapResult("ambiguous" if status == "subset" else "orphan_or_conflict", detail=detail)

def _nonempty_owners_exists(base: Path) -> bool:
    owners = base / "OWNERS.json"
    if not os.path.lexists(owners):
        return False
    try:
        data = json.loads(owners.read_bytes().decode("utf-8"))
        return not isinstance(data, dict) or bool(data.get("entries"))
    except (OSError, UnicodeDecodeError, ValueError):
        return True

def _collect_drawing_artifacts(
    base: Path, current: Sequence[Mapping[str, Any]], *,
    target_id: str | None, target_rev: int | None, archive_source: bytes | None, replayed: bool, verify_archives: bool,
) -> tuple[list[dict[str, Any]], list[tuple[str, str]], tuple[str, bytes] | None]:
    from .drawing_registry import _artifact_matches

    ordered = sorted((ev for ev in current if isinstance(ev, Mapping) and ev.get("type") == "drawing.validated"),
                     key=lambda ev: ev.get("seq") if type(ev.get("seq")) is int else -1)
    seen_keys: set[tuple[str, int]] = set()
    ordered_blocks, snapshots, target_found, restore_archive = [], [], target_id is None, None
    for ev in ordered:
        if not isinstance(payload := ev.get("payload"), Mapping):
            continue
        key = (payload["drawing_id"], payload["revision"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        did, rev = key
        if target_id is not None and key == (target_id, target_rev):
            target_found = True
        parsed_block, err = _artifact_matches(base, dict(payload))
        if err is not None or parsed_block is None:
            raise LedgerError(f"E_REGISTRY_ARTIFACT: {err or f'快照不可核验：{did} rev{rev}'}", code="E_HEAD_MISMATCH")
        ordered_blocks.append(parsed_block)
        snapshots.append((f"drawings/{did}.rev{rev}.json", payload["json_hash"]))
        if not verify_archives or (bound := bound_archive_sha(ev)) is None:
            continue
        arch_rel, arch_path = f"{ARCHIVE_DIR.as_posix()}/{did}.rev{rev}.md", base / f"{ARCHIVE_DIR.as_posix()}/{did}.rev{rev}.md"
        if os.path.lexists(arch_path):
            ok_a, msg_a = verify_bounded_sha256(arch_path, bound)
            if not ok_a:
                raise LedgerError(f"归档快照 {arch_path.name} 已被篡改（{msg_a}）", code="E_HEAD_MISMATCH")
            snapshots.append((arch_rel, bound))
        elif key == (target_id, target_rev) and replayed and archive_source is not None and sha256_hex(archive_source) == bound:
            restore_archive = (arch_rel, archive_source)
            snapshots.append((arch_rel, bound))
        else:
            raise LedgerError(f"缺事件绑定归档快照 {arch_path.name}", code="E_HEAD_MISMATCH")
    if not target_found:
        raise LedgerError(f"可见账本缺少 {target_id} rev{target_rev} 的 drawing.validated", code="E_HEAD_MISMATCH")
    return ordered_blocks, snapshots, restore_archive

def _owners_bytes(
    base: Path, blocks: Sequence[dict[str, Any]], *,
    rebuild_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any] | None,
    write_owners_fn: Callable[..., Any] | None = None,
) -> bytes | None:
    if rebuild_owners_fn is not None:
        return _capture_owners_bytes(rebuild_owners_fn, blocks, base)
    if write_owners_fn is not None:
        box = _capture_owners(lambda: [write_owners_fn(blk, base) for blk in blocks])
        return box[-1] if box else None
    return None

def _append_owners_target(
    base: Path, targets: list[tuple[str, bytes]], blocks: Sequence[dict[str, Any]], rec: dict[str, Any] | None, *,
    rebuild_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any] | None,
    write_owners_fn: Callable[..., Any] | None = None,
) -> None:
    if (data := _owners_bytes(base, blocks, rebuild_owners_fn=rebuild_owners_fn, write_owners_fn=write_owners_fn)) is not None:
        targets.append(("OWNERS.json", data))
        return
    rec_paths = {t["path"] for t in rec["targets"]} if rec is not None else set()
    if "OWNERS.json" in rec_paths or _blocks_declare_owners(blocks) or _nonempty_owners_exists(base):
        raise LedgerError("drawings 可见事件含属主声明、发布记录含 OWNERS 或既有非空 OWNERS，缺少属主构建器，拒绝仅推进 REGISTRY", code="E_HEAD_MISMATCH")

def _old_drawing_targets_verifier(
    base: Path, physical: Sequence[Mapping[str, Any]], *,
    rebuild_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any] | None,
    write_owners_fn: Callable[..., Any] | None = None,
) -> Callable[[dict[str, Any]], dict[str, str]]:
    from .drawing_registry import REGISTRY_PATH, rebuild_entries, registry_bytes

    def _verify(rec: dict[str, Any]) -> dict[str, str]:
        old_events = physical[:rec["endpoint"]["seq"]]
        old_entries, old_findings = rebuild_entries(base, old_events, allow_corrupt_existing=True)
        if old_blocking := list(old_findings) + archive_binding_findings(old_events):
            raise LedgerError(f"{old_blocking[0]['code']}: {old_blocking[0]['message']}", code="E_HEAD_MISMATCH")
        old_blocks, _, _ = _collect_drawing_artifacts(base, old_events, target_id=None, target_rev=None, archive_source=None, replayed=False, verify_archives=False)
        expected = {REGISTRY_PATH.as_posix(): sha256_hex(registry_bytes(old_entries))}
        rec_paths = {t["path"] for t in rec["targets"]}
        if "OWNERS.json" in rec_paths or _blocks_declare_owners(old_blocks):
            if (own := _owners_bytes(base, old_blocks, rebuild_owners_fn=rebuild_owners_fn, write_owners_fn=write_owners_fn)) is None:
                raise LedgerError("drawings 旧发布记录包含 OWNERS.json，缺少属主核验构建器", code="E_HEAD_MISMATCH")
            expected["OWNERS.json"] = sha256_hex(own)
        bound_by_rel = {f"{ARCHIVE_DIR.as_posix()}/{ev['payload']['drawing_id']}.rev{ev['payload']['revision']}.md": b
                        for ev in old_events if ev.get("type") == "drawing.validated" and isinstance(ev.get("payload"), Mapping) and (b := bound_archive_sha(ev)) is not None}
        for rel in rec_paths:
            if rel.startswith("drawings/archive/") and rel in bound_by_rel:
                expected[rel] = bound_by_rel[rel]
        return expected

    return _verify

def publish_drawing_projections(
    root: str | Path, visible_events: Sequence[Mapping[str, Any]], *,
    target_id: str, target_rev: int, archive_source: bytes | None = None, replayed: bool = False,
    write_owners_fn: Callable[..., Any] | None = None, rebuild_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any] | None = None,
    min_cutoff: datetime | None = None, read_clock: Callable[[], datetime] | None = None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> None:
    """Phase C deterministic publish of drawings/REGISTRY.json, OWNERS.json, and bound archives via publication record."""
    from .drawing_registry import REGISTRY_PATH, rebuild_entries, registry_bytes

    base = Path(root)
    with sidecar_lock(base / "drawings" / ".lock"):
        plan = projection_publication.prepare_plan(
            base, "drawing", visible_events, min_cutoff=min_cutoff, read_clock=read_clock,
            read_verified_ledger=read_verified_ledger or _read_verified_ledger,
            bootstrap_fn=_bootstrap_drawing_endpoint, extra_existing_check=_nonempty_owners_exists,
        )
        entries, findings = rebuild_entries(base, plan.selected, allow_corrupt_existing=plan.has_trusted_record)
        if blocking := list(findings) + archive_binding_findings(plan.selected):
            raise LedgerError(f"{blocking[0]['code']}: {blocking[0]['message']}", code="E_HEAD_MISMATCH")
        ordered_blocks, snapshots, restore_archive = _collect_drawing_artifacts(
            base, plan.selected, target_id=target_id, target_rev=target_rev, archive_source=archive_source, replayed=replayed, verify_archives=True,
        )
        targets: list[tuple[str, bytes]] = [(REGISTRY_PATH.as_posix(), registry_bytes(entries))]
        if restore_archive is not None:
            targets.append(restore_archive)
        _append_owners_target(base, targets, ordered_blocks, plan.existing_record, rebuild_owners_fn=rebuild_owners_fn, write_owners_fn=write_owners_fn)
        projection_publication.commit_publication(
            base, plan, targets, snapshots,
            verify_existing_targets=_old_drawing_targets_verifier(base, plan.physical, rebuild_owners_fn=rebuild_owners_fn, write_owners_fn=write_owners_fn),
        )

def rebuild_drawing_registry(
    root: str | Path, visible_events: Sequence[Mapping[str, Any]], *,
    min_cutoff: datetime | None = None, read_clock: Callable[[], datetime] | None = None,
    recover_owners_fn: Callable[[Sequence[dict[str, Any]], Path], Any] | None = None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]], bool]:
    """Explicit drawing registry rebuild unified under drawings/.lock and the publication record protocol."""
    from .drawing_registry import REGISTRY_PATH, rebuild_entries, registry_bytes

    base = Path(root)
    with sidecar_lock(base / "drawings" / ".lock"):
        try:
            plan = projection_publication.prepare_plan(
                base, "drawing", visible_events, min_cutoff=min_cutoff, read_clock=read_clock,
                read_verified_ledger=read_verified_ledger or _read_verified_ledger,
                bootstrap_fn=_bootstrap_drawing_endpoint, extra_existing_check=_nonempty_owners_exists,
            )
        except LedgerBusy:
            raise
        except LedgerError:
            entries, findings = rebuild_entries(base, list(visible_events))
            if blocking := list(findings) + archive_binding_findings(visible_events):
                return entries, blocking, False
            raise
        entries, findings = rebuild_entries(base, plan.selected, allow_corrupt_existing=plan.has_trusted_record)
        if blocking := list(findings) + archive_binding_findings(plan.selected):
            return entries, blocking, False
        ordered_blocks, snapshots, _ = _collect_drawing_artifacts(
            base, plan.selected, target_id=None, target_rev=None, archive_source=None, replayed=False, verify_archives=True,
        )
        targets: list[tuple[str, bytes]] = [(REGISTRY_PATH.as_posix(), registry_bytes(entries))]
        _append_owners_target(base, targets, ordered_blocks, plan.existing_record, rebuild_owners_fn=recover_owners_fn)
        changed = projection_publication.commit_publication(
            base, plan, targets, snapshots,
            verify_existing_targets=_old_drawing_targets_verifier(base, plan.physical, rebuild_owners_fn=recover_owners_fn),
        )
        return entries, [], changed
