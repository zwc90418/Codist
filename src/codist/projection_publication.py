"""Persistent publication endpoints and crash recovery protocol (R-25/R-28/R-31/R-32)."""

from __future__ import annotations

import json, os, re, stat, tempfile
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import clock, ledger_time_view
from .canonical import canonical_bytes, sha256_hex
from .ledger_codes import LedgerError

SCHEMA = "codist/projection-publication@1"
MAX_RECORD_BYTES = 16 * 1024 * 1024
_SPECS: dict[str, tuple[Path, Path, str, Path]] = {
    "plan": (Path("docs") / ".plan-publication.json", Path("docs") / ".lock", "milestones.confirmed", Path("docs") / "plan.milestones.json"),
    "prd": (Path("prd") / ".registration-publication.json", Path("prd") / ".lock", "prd.registered", Path("prd") / "REGISTRY.json"),
    "arch": (Path("arch") / ".registration-publication.json", Path("arch") / ".lock", "arch.registered", Path("arch") / "REGISTRY.json"),
    "drawing": (Path("drawings") / ".projection-publication.json", Path("drawings") / ".lock", "drawing.validated", Path("drawings") / "REGISTRY.json"),
}
RECORD_PATHS = {k: v[0] for k, v in _SPECS.items()}
LOCK_PATHS = {k: v[1] for k, v in _SPECS.items()}
RELEVANT_EVENT_TYPE = {k: v[2] for k, v in _SPECS.items()}
PRIMARY_PROJECTION_PATH = {k: v[3] for k, v in _SPECS.items()}
_RECORD_KEYS = frozenset({"schema", "kind", "state", "chain", "previous", "endpoint", "targets", "input"})
_ARCHIVE_TARGET_RE = re.compile(r"drawings/archive/[A-Za-z0-9_.-]+\.rev[1-9][0-9]*\.md\Z")
_ARCH_ORPHAN_RE = re.compile(r"(?:ratchet-baselines/)?ARCH-\d{4}\.rev[0-9]+\.(?:md|json)\Z")

class SnapshotConflictError(RuntimeError):
    """Fixed-revision immutable snapshot already exists with different bytes."""
    def __init__(self, detail: str, *, code: str = "E_REVISION_REWRITTEN") -> None:
        self.code, self.detail = code, detail
        super().__init__(detail)

@dataclass(frozen=True)
class Endpoint:
    seq: int
    hash: str | None
    def to_dict(self) -> dict[str, Any]:
        return {"seq": self.seq, "hash": self.hash}

@dataclass(frozen=True)
class BootstrapResult:
    status: str
    endpoint: Endpoint | None = None
    detail: str = ""

@dataclass(frozen=True)
class PublicationPlan:
    kind: str
    physical: list[dict[str, Any]]
    selected: list[dict[str, Any]]
    hidden: list[dict[str, Any]]
    previous: Endpoint
    endpoint: Endpoint
    caller_endpoint: Endpoint
    existing_record: dict[str, Any] | None
    has_trusted_record: bool

def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(ch in "0123456789abcdef" for ch in value)

def _is_unsafe_regular(info: os.stat_result) -> bool:
    return bool(getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT) or not stat.S_ISREG(info.st_mode)

def atomic_replace(
    path: Path, data: bytes, *, replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None = None
) -> None:
    """Write via a unique sibling temp file + fsync + atomic os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", prefix=f".{path.name}.", suffix=".tmp", dir=path.parent, delete=False) as handle:
            tmp_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        (replace_fn or os.replace)(tmp_path, path)
    except BaseException:
        if tmp_path is not None:
            with suppress(OSError):
                tmp_path.unlink()
        raise

def reject_unsafe_file(path: Path, *, max_bytes: int = MAX_RECORD_BYTES) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if _is_unsafe_regular(info):
        raise LedgerError(f"不安全的投影或发布记录目标：{path.name}", code="E_HEAD_MISMATCH")
    if info.st_size > max_bytes:
        raise LedgerError(f"投影或发布记录超过有界上限：{path.name}", code="E_HEAD_MISMATCH")

def write_immutable_bytes_locked(
    path: Path, data: bytes, *, conflict_code: str = "E_REVISION_REWRITTEN",
    replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None = None,
    write_fn: Callable[[Path, bytes], None] | None = None,
) -> tuple[Path, bool]:
    """Same-bytes reuse; different-bytes refuse without overwriting or deleting (caller holds sidecar lock)."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        info = None
    if info is not None and _is_unsafe_regular(info):
        raise SnapshotConflictError(f"不安全的快照目标：{path.name}", code="E_REGISTRY_MISMATCH")
    if info is not None:
        if path.read_bytes() == data:
            return path, False
        raise SnapshotConflictError(f"不可变快照 {path.name} 已存在且内容不同，拒绝覆盖", code=conflict_code)
    (write_fn or (lambda p, d: atomic_replace(p, d, replace_fn=replace_fn)))(path, data)
    return path, True

def verify_bounded_sha256(path: Path, expected_sha256: str, *, max_bytes: int = MAX_RECORD_BYTES) -> tuple[bool, str]:
    """Bounded stat + SHA-256 verification permitted during Phase B commit check."""
    try:
        info = path.lstat()
    except OSError:
        return False, f"不可变快照不存在：{path.name}"
    if _is_unsafe_regular(info):
        return False, f"不可变快照不是常规文件：{path.name}"
    if info.st_size > max_bytes:
        return False, f"不可变快照超过有界上限：{path.name}"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return False, f"无法读取不可变快照 {path.name}：{exc}"
    return (True, "") if sha256_hex(raw) == expected_sha256 else (False, f"不可变快照哈希漂移：{path.name}")

def _safe_rel_path(rel_path: Any) -> bool:
    return (isinstance(rel_path, str) and bool(rel_path) and "\\" not in rel_path and "\0" not in rel_path
            and not rel_path.startswith("/") and all(p not in ("", ".", "..") for p in rel_path.split("/")))

def allowed_target_path(kind: str, rel_path: Any) -> bool:
    if not _safe_rel_path(rel_path):
        return False
    if kind == "drawing":
        return rel_path in ("drawings/REGISTRY.json", "OWNERS.json") or _ARCHIVE_TARGET_RE.fullmatch(rel_path) is not None
    return kind in PRIMARY_PROJECTION_PATH and rel_path == PRIMARY_PROJECTION_PATH[kind].as_posix()

def prefix_identity_sha256(kind: str, prefix: Sequence[Mapping[str, Any]]) -> str:
    rel_type = RELEVANT_EVENT_TYPE[kind]
    rows = [[ev["seq"], ev["hash"]] for ev in prefix if ev.get("type") == rel_type]
    tail = [prefix[-1]["seq"], prefix[-1]["hash"]] if prefix else None
    return sha256_hex(canonical_bytes({"kind": kind, "tail": tail, "events": rows}))

def verify_caller_prefix(physical: Sequence[Mapping[str, Any]], caller_events: Sequence[Mapping[str, Any]]) -> Endpoint:
    """Verify caller-provided visible events are an exact contiguous prefix of verified physical L."""
    if not caller_events:
        return Endpoint(0, None)
    if len(caller_events) > len(physical):
        raise LedgerError("调用方可见事件长度超出已验证物理账本（错链或伪造数据）", code="E_HEAD_MISMATCH")
    for idx, ev in enumerate(caller_events):
        real = physical[idx]
        if not isinstance(ev, Mapping) or ev.get("seq") != real["seq"] or ev.get("hash") != real["hash"]:
            raise LedgerError("调用方可见事件与已验证账本不符（错链或伪造数据）", code="E_HEAD_MISMATCH")
        if (ev if isinstance(ev, dict) else ledger_time_view.thaw_value(ev)) != real:
            raise LedgerError("调用方可见事件内容与已验证账本不符（伪造 caller 数据）", code="E_HEAD_MISMATCH")
    last = physical[len(caller_events) - 1]
    return Endpoint(last["seq"], last["hash"])

def _parse_endpoint(obj: Any, physical: Sequence[Mapping[str, Any]], label: str) -> Endpoint:
    if not isinstance(obj, dict) or set(obj) != {"seq", "hash"} or type(obj["seq"]) is not int or obj["seq"] < 0:
        raise LedgerError(f"发布记录 {label} 结构非法", code="E_HEAD_MISMATCH")
    seq, digest = obj["seq"], obj["hash"]
    if seq == 0:
        if digest is not None:
            raise LedgerError(f"发布记录 {label} seq=0 时 hash 必须为空", code="E_HEAD_MISMATCH")
        return Endpoint(0, None)
    if not is_hex64(digest) or seq > len(physical) or physical[seq - 1]["hash"] != digest:
        raise LedgerError(f"发布记录 {label} 与已验证账本链不符（错链或被篡改）", code="E_HEAD_MISMATCH")
    return Endpoint(seq, digest)

def _check_manifest(entries: Any, *, kind: str, require_nonempty: bool, target_mode: bool) -> None:
    if not isinstance(entries, list) or (require_nonempty and not entries):
        raise LedgerError("发布记录文件清单非法", code="E_HEAD_MISMATCH")
    seen: list[str] = []
    for item in entries:
        if not isinstance(item, dict) or set(item) != {"path", "sha256"}:
            raise LedgerError("发布记录清单条目结构非法", code="E_HEAD_MISMATCH")
        rel, sha = item["path"], item["sha256"]
        if not (allowed_target_path(kind, rel) if target_mode else _safe_rel_path(rel)) or not is_hex64(sha):
            raise LedgerError(f"发布记录清单条目路径或摘要非法：{rel!r}", code="E_HEAD_MISMATCH")
        seen.append(rel)
    if len(set(seen)) != len(seen) or seen != sorted(seen):
        raise LedgerError("发布记录清单路径必须唯一且有序", code="E_HEAD_MISMATCH")

def _check_arch_orphans(orphans: Any, rec_name: str) -> None:
    if (not isinstance(orphans, list)
            or any(not isinstance(item, str) or _ARCH_ORPHAN_RE.fullmatch(item) is None for item in orphans)
            or len(set(orphans)) != len(orphans) or orphans != sorted(orphans)):
        raise LedgerError(f"发布记录 ARCH orphans 列表非法：{rec_name}", code="E_HEAD_MISMATCH")

def load_and_verify_record(base: Path, kind: str, physical: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """Read and strictly verify the publication record against kind and verified physical ledger L."""
    rec_path = base / RECORD_PATHS[kind]
    if not os.path.lexists(rec_path):
        return None
    reject_unsafe_file(rec_path)
    try:
        doc = json.loads(rec_path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise LedgerError(f"发布记录损坏（{rec_path.name}）：{exc}", code="E_HEAD_MISMATCH") from exc
    if (not isinstance(doc, dict) or set(doc) != _RECORD_KEYS or doc["schema"] != SCHEMA
            or doc["kind"] != kind or doc["state"] not in ("prepared", "committed")):
        raise LedgerError(f"发布记录 schema/kind/state 非法或错对象：{rec_path.name}", code="E_HEAD_MISMATCH")
    if not isinstance(chain := doc["chain"], dict) or set(chain) != {"genesis_hash"}:
        raise LedgerError(f"发布记录 chain 字段非法：{rec_path.name}", code="E_HEAD_MISMATCH")
    prev_ep, end_ep = _parse_endpoint(doc["previous"], physical, "previous"), _parse_endpoint(doc["endpoint"], physical, "endpoint")
    if end_ep.seq < prev_ep.seq:
        raise LedgerError(f"发布记录 endpoint.seq 不得小于 previous.seq：{rec_path.name}", code="E_HEAD_MISMATCH")
    genesis = chain["genesis_hash"]
    if (end_ep.seq > 0 or genesis is not None) and (not physical or not is_hex64(genesis) or physical[0]["hash"] != genesis):
        raise LedgerError(f"发布记录创世链锚与当前账本不符：{rec_path.name}", code="E_HEAD_MISMATCH")
    if end_ep.seq > 0 and physical[end_ep.seq - 1].get("type") != RELEVANT_EVENT_TYPE[kind]:
        raise LedgerError(f"发布记录终点事件类型与 {kind} 不符：{rec_path.name}", code="E_HEAD_MISMATCH")
    _check_manifest(doc["targets"], kind=kind, require_nonempty=True, target_mode=True)
    inp = doc["input"]
    expected_keys = {"kind", "prefix_sha256", "snapshots", "orphans"} if kind == "arch" else {"kind", "prefix_sha256", "snapshots"}
    if (not isinstance(inp, dict) or set(inp) != expected_keys or inp["kind"] != kind
            or inp["prefix_sha256"] != prefix_identity_sha256(kind, physical[:end_ep.seq])):
        raise LedgerError(f"发布记录 input 身份或前缀摘要不符：{rec_path.name}", code="E_HEAD_MISMATCH")
    _check_manifest(inp["snapshots"], kind=kind, require_nonempty=False, target_mode=False)
    if kind == "arch":
        _check_arch_orphans(inp["orphans"], rec_path.name)
    return doc

def prepare_plan(
    base: Path, kind: str, caller_events: Sequence[Mapping[str, Any]] | None, *,
    min_cutoff: datetime | None, read_clock: Callable[[], datetime] | None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]],
    bootstrap_fn: Callable[[Path, Sequence[Mapping[str, Any]]], BootstrapResult],
    extra_existing_check: Callable[[Path], bool] | None = None,
) -> PublicationPlan:
    """Compute Q = min(W.seq, last_seq(visible_prefix(L, C))), N = max(P.seq, Q) under projection lock."""
    if not callable(read_verified_ledger):
        raise LedgerError("缺少锁内已验证物理账本只读回调", code="E_HEAD_MISMATCH")
    physical = read_verified_ledger(base)
    moment = (read_clock or clock.utc_now)()
    cutoff = ledger_time_view.completion_at(min_cutoff, moment) if min_cutoff is not None else moment
    vis_c = ledger_time_view.visible_prefix(physical, cutoff)
    vis_c_seq = vis_c[-1]["seq"] if vis_c else 0
    caller_ep = Endpoint(vis_c_seq, vis_c[-1]["hash"] if vis_c else None) if caller_events is None else verify_caller_prefix(physical, caller_events)
    q_seq, rel_type = min(caller_ep.seq, vis_c_seq), RELEVANT_EVENT_TYPE[kind]
    max_rel_seq = max((ev["seq"] for ev in physical if ev.get("type") == rel_type), default=0)
    record = load_and_verify_record(base, kind, physical)
    if record is not None:
        prev_ep, has_trusted = Endpoint(record["endpoint"]["seq"], record["endpoint"]["hash"]), True
    else:
        has_trusted, boot = False, bootstrap_fn(base, physical)
        if boot.status == "unique" and boot.endpoint is not None:
            prev_ep = boot.endpoint
        elif boot.status == "missing":
            if q_seq < max_rel_seq:
                raise LedgerError(f"{kind} 投影与发布记录缺失且 Q({q_seq}) 未覆盖全部相关物理事件({max_rel_seq})，拒绝降级发布", code="E_HEAD_MISMATCH")
            if extra_existing_check is not None and extra_existing_check(base) and max_rel_seq == 0:
                raise LedgerError(f"{kind} 主投影与发布记录缺失但派生文件存在，拒绝覆盖", code="E_HEAD_MISMATCH")
            prev_ep = Endpoint(0, None)
        elif boot.status == "ambiguous":
            if q_seq < max_rel_seq:
                raise LedgerError(boot.detail or f"{kind} 首次迁移引导歧义，保留可疑文件并拒绝陈旧视图覆盖", code="E_HEAD_MISMATCH")
            prev_ep = Endpoint(0, None)
        else:
            raise LedgerError(boot.detail or f"{kind} 现有投影损坏或含孤儿/冲突条目，保留可疑文件并拒绝覆盖", code="E_HEAD_MISMATCH")
    n_seq = max(prev_ep.seq, q_seq)
    rel_evs = [ev for ev in physical[:n_seq] if ev.get("type") == rel_type]
    end_ep = Endpoint(rel_evs[-1]["seq"], rel_evs[-1]["hash"]) if rel_evs else Endpoint(0, None)
    return PublicationPlan(kind, physical, physical[:end_ep.seq], physical[end_ep.seq:], prev_ep, end_ep, caller_ep, record, has_trusted)

def _replace_order_key(rel_path: str) -> tuple[int, str]:
    return (0, rel_path) if rel_path.startswith("drawings/archive/") else ((2, rel_path) if rel_path == "OWNERS.json" else (1, rel_path))

def _disk_matches_sha(base: Path, rel: str, expected_sha: str) -> bool:
    tp = base / rel
    reject_unsafe_file(tp)
    return os.path.lexists(tp) and sha256_hex(tp.read_bytes()) == expected_sha

def _verify_old_manifest(rec: dict[str, Any], verify_fn: Callable[[dict[str, Any]], dict[str, str]] | None, label: str) -> None:
    if verify_fn is None:
        raise LedgerError(f"{label} 缺少旧端点核验回调", code="E_HEAD_MISMATCH")
    if {t["path"]: t["sha256"] for t in rec["targets"]} != verify_fn(rec):
        raise LedgerError(f"{label} 旧端点目标清单或摘要与重算结果不符", code="E_HEAD_MISMATCH")

def _verify_existing_record(
    base: Path, plan: PublicationPlan, rec: dict[str, Any], target_sha_map: dict[str, str], snap_map: dict[str, str], *,
    verify_existing_targets: Callable[[dict[str, Any]], dict[str, str]] | None,
    replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None,
) -> dict[str, Any]:
    """Verify existing prepared/committed record against its own endpoint before any write or advance (R-28)."""
    advancing, state, rec_paths = plan.endpoint.seq > plan.previous.seq, rec["state"], {t["path"] for t in rec["targets"]}
    for snap in rec["input"]["snapshots"]:
        sp, ssha = snap["path"], snap["sha256"]
        if sp in snap_map:
            if snap_map[sp] != ssha:
                raise LedgerError("发布记录快照摘要与已验证快照不符", code="E_HEAD_MISMATCH")
        elif not (state == "prepared" and not advancing and sp in rec_paths):
            ok_s, msg_s = verify_bounded_sha256(base / sp, ssha)
            if not ok_s:
                raise LedgerError(f"发布记录绑定快照核验失败：{sp}（{msg_s}）", code="E_HEAD_MISMATCH")
    if advancing:
        if state == "prepared":
            for old_t in rec["targets"]:
                if not _disk_matches_sha(base, old_t["path"], old_t["sha256"]):
                    raise LedgerError(f"存在未完成 prepared 发布记录，旧目标 {old_t['path']} 尚未按旧清单落盘，须先按原端点恢复", code="E_HEAD_MISMATCH")
            _verify_old_manifest(rec, verify_existing_targets, "prepared 发布记录")
            atomic_replace(base / RECORD_PATHS[plan.kind], canonical_bytes({**rec, "state": "committed"}) + b"\n", replace_fn=replace_fn)
        else:
            _verify_old_manifest(rec, verify_existing_targets, "committed 发布记录")
        return plan.previous.to_dict()
    if plan.kind == "drawing" and "OWNERS.json" in target_sha_map and "OWNERS.json" not in rec_paths:
        _verify_old_manifest(rec, verify_existing_targets, f"{state} 发布记录")
    expected_old: dict[str, str] | None = None
    for old_t in rec["targets"]:
        old_path, old_sha = old_t["path"], old_t["sha256"]
        if old_path in target_sha_map:
            if target_sha_map[old_path] == old_sha:
                continue
            if state == "committed" and verify_existing_targets is not None:
                expected_old = expected_old if expected_old is not None else verify_existing_targets(rec)
                if expected_old.get(old_path) == old_sha and _disk_matches_sha(base, old_path, old_sha):
                    continue
            raise LedgerError(f"{state} 发布记录目标摘要与重算结果不符：{old_path}", code="E_HEAD_MISMATCH")
        if old_path.startswith("drawings/archive/") and _disk_matches_sha(base, old_path, old_sha):
            continue
        raise LedgerError(f"{state} 发布记录目标缺失或尚未恢复：{old_path}", code="E_HEAD_MISMATCH")
    return rec["previous"] if state == "prepared" else plan.previous.to_dict()

def commit_publication(
    base: Path, plan: PublicationPlan, targets: Sequence[tuple[str, bytes]], snapshots: Sequence[tuple[str, str]], *,
    replace_fn: Callable[[os.PathLike[str] | str, os.PathLike[str] | str], None] | None = None,
    extra_input: Mapping[str, Any] | None = None,
    verify_existing_targets: Callable[[dict[str, Any]], dict[str, str]] | None = None,
) -> bool:
    """Write prepared record -> atomically replace changed targets -> write committed record."""
    if not targets:
        raise LedgerError("发布目标清单不能为空", code="E_HEAD_MISMATCH")
    by_path: dict[str, bytes] = {}
    for rel, data in targets:
        if not allowed_target_path(plan.kind, rel) or rel in by_path:
            raise LedgerError(f"非法或重复的发布目标路径：{rel!r}", code="E_HEAD_MISMATCH")
        by_path[rel] = data
    snap_map: dict[str, str] = {}
    for rel, sha in snapshots:
        if not _safe_rel_path(rel) or not is_hex64(sha) or (rel in snap_map and snap_map[rel] != sha):
            raise LedgerError(f"非法或冲突快照身份：{rel!r}", code="E_HEAD_MISMATCH")
        snap_map[rel] = sha
    sorted_targets = sorted(by_path.items())
    targets_manifest = [{"path": rel, "sha256": sha256_hex(data)} for rel, data in sorted_targets]
    target_sha_map = {row["path"]: row["sha256"] for row in targets_manifest}
    input_obj: dict[str, Any] = {
        "kind": plan.kind, "prefix_sha256": prefix_identity_sha256(plan.kind, plan.selected),
        "snapshots": [{"path": rel, "sha256": sha} for rel, sha in sorted(snap_map.items())],
        **(dict(extra_input) if extra_input else {}),
    }
    if plan.kind == "arch":
        _check_arch_orphans(input_obj.get("orphans"), RECORD_PATHS["arch"].name)
    prev_field = plan.previous.to_dict()
    if plan.existing_record is not None:
        prev_field = _verify_existing_record(base, plan, plan.existing_record, target_sha_map, snap_map, verify_existing_targets=verify_existing_targets, replace_fn=replace_fn)
    base_rec = {
        "schema": SCHEMA, "kind": plan.kind, "chain": {"genesis_hash": plan.physical[0]["hash"] if plan.physical else None},
        "previous": prev_field, "endpoint": plan.endpoint.to_dict(), "targets": targets_manifest, "input": input_obj,
    }
    if (plan.existing_record is not None and plan.existing_record["state"] == "committed"
            and plan.existing_record["chain"] == base_rec["chain"] and plan.existing_record["endpoint"] == base_rec["endpoint"]
            and plan.existing_record["targets"] == targets_manifest and plan.existing_record["input"] == input_obj):
        if all((reject_unsafe_file(base / rel) is None and os.path.lexists(base / rel) and (base / rel).read_bytes() == data) for rel, data in sorted_targets):
            return False
    rec_path, prepared_bytes = base / RECORD_PATHS[plan.kind], canonical_bytes({**base_rec, "state": "prepared"}) + b"\n"
    if not os.path.lexists(rec_path) or rec_path.read_bytes() != prepared_bytes:
        atomic_replace(rec_path, prepared_bytes, replace_fn=replace_fn)
    changed = False
    for rel, data in sorted(by_path.items(), key=lambda pair: _replace_order_key(pair[0])):
        target_path = base / rel
        reject_unsafe_file(target_path)
        if not os.path.lexists(target_path) or target_path.read_bytes() != data:
            atomic_replace(target_path, data, replace_fn=replace_fn)
            changed = True
    atomic_replace(rec_path, canonical_bytes({**base_rec, "state": "committed"}) + b"\n", replace_fn=replace_fn)
    return changed

def check_existing_rows(
    existing_rows: Sequence[Mapping[str, Any]], truth_rows: Sequence[Mapping[str, Any]], *,
    key_fn: Callable[[Mapping[str, Any]], Any], label: str,
) -> tuple[str, str]:
    """Classify existing registry rows against derived truth rows: exact | subset | orphan_or_conflict."""
    truth_map, seen_keys = {key_fn(row): dict(row) for row in truth_rows}, set()
    for row in existing_rows:
        if not isinstance(row, Mapping):
            return "orphan_or_conflict", f"{label} 包含非对象条目"
        key = key_fn(row)
        if key in seen_keys or (expected := truth_map.get(key)) is None or dict(row) != expected:
            return "orphan_or_conflict", f"{label} 包含孤儿、重复或冲突条目：{key}"
        seen_keys.add(key)
    return ("exact", "") if list(existing_rows) == [dict(r) for r in truth_rows] else ("subset", f"{label} 缺少已验证账本中的尾部或中间条目")
