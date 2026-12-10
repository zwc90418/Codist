"""PRD 注册产物：``prd/REGISTRY.json`` 与 ``prd/<id>.rev<n>.json``。

两个文件都是校验器独占写的**派生物**：真值仍是 PRD 的 md 与账本事件。
写入用临时文件 + 原子替换，内容用 canonical 形式，重复注册不产生新字节。
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from . import drawing_archive, ledger_store, prd_checks, prd_schema, projection_lock, projection_publication
from .canonical import canonical_bytes, prd_digest, prd_hash, sha256_hex
from .codes import finding
from .ledger_codes import LedgerError
from .prd_parse import parse_document
from .projection_publication import BootstrapResult, Endpoint

REGISTRY_SCHEMA = "codist/prd-registry@1"
ARTIFACT_SCHEMA = "codist/prd-artifact@1"
REGISTRY_PATH = Path("prd") / "REGISTRY.json"


def read_source(
    path: str | Path,
) -> tuple[str | None, dict[str, Any] | None, list[dict[str, str]]]:
    """读文件并切出机器块；同时返回原文（术语表判定要看正文）。"""
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, None, [finding("E_BLOCK_NOT_JSON", "/", "文件不是合法 UTF-8，无法解析机器块")]
    block, findings = parse_document(text)
    return text, block, findings


def read_document(
    path: str | Path,
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """旧调用面的两个返回值；需要正文时用 :func:`read_source`。"""
    _, block, findings = read_source(path)
    return block, findings


def _write_atomic(path: Path, data: bytes) -> None:
    drawing_archive.atomic_replace(path, data)


def load_registry(root: str | Path = ".") -> list[dict[str, Any]]:
    """读 ``prd/REGISTRY.json``；不存在视为空。"""
    path = Path(root) / REGISTRY_PATH
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"registry 不是合法 JSON：{path}") from exc
    if not isinstance(data, dict) or data.get("schema") != REGISTRY_SCHEMA:
        raise RuntimeError(f"registry schema 必须是 {REGISTRY_SCHEMA}：{path}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise RuntimeError(f"registry entries 必须是数组：{path}")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("prd_id"), str):
            raise RuntimeError(f"registry 条目缺 prd_id：{path}")
        if not isinstance(entry.get("revision"), int) or not isinstance(
            entry.get("prd_hash"), str
        ):
            raise RuntimeError(f"registry 条目缺 revision / prd_hash：{path}")
    return entries


def find_entry(
    entries: list[dict[str, Any]], prd_id: str, revision: int
) -> dict[str, Any] | None:
    for entry in entries:
        if entry.get("prd_id") == prd_id and entry.get("revision") == revision:
            return entry
    return None


def append_registry(root: str | Path, entry: dict[str, Any]) -> None:
    """追加一条登记；同版本同哈希视为已登记，同版本不同哈希报错。"""
    entries = load_registry(root)
    existing = find_entry(entries, entry["prd_id"], entry["revision"])
    if existing is not None:
        if existing.get("prd_hash") == entry.get("prd_hash"):
            return
        raise RuntimeError(
            f"{entry['prd_id']} rev{entry['revision']} 已登记为 {existing.get('prd_hash')}"
        )
    entries.append(entry)
    data = canonical_bytes({"schema": REGISTRY_SCHEMA, "entries": entries}) + b"\n"
    _write_atomic(Path(root) / REGISTRY_PATH, data)


def artifact_path(root: str | Path, block: dict[str, Any]) -> Path:
    return Path(root) / "prd" / f"{block['prd_id']}.rev{block['revision']}.json"


def artifact_bytes(
    block: dict[str, Any], prd_hash_value: str, digest: str
) -> bytes:
    wrapper = {
        "schema": ARTIFACT_SCHEMA,
        "prd_id": block["prd_id"],
        "revision": block["revision"],
        "prd_hash": prd_hash_value,
        "digest": digest,
        "machine": block,
    }
    return canonical_bytes(wrapper) + b"\n"


def write_artifact(
    root: str | Path, block: dict[str, Any], prd_hash_value: str, digest: str
) -> Path:
    path = artifact_path(root, block)
    _write_atomic(path, artifact_bytes(block, prd_hash_value, digest))
    return path


def write_immutable_artifact(
    root: str | Path, block: dict[str, Any], prd_hash_value: str, digest: str
) -> tuple[Path, str, bool]:
    """Write pre-event immutable PRD artifact snapshot under prd/.lock."""
    base = Path(root)
    path = artifact_path(base, block)
    data = artifact_bytes(block, prd_hash_value, digest)
    written, created = drawing_archive.write_immutable_bytes(
        path, data, lock_path=base / "prd" / ".lock", conflict_code="E_REVISION_REWRITTEN",
    )
    return written, sha256_hex(data), created


def replace_prd_text_cas(target: Path, expected_raw: bytes, new_bytes: bytes) -> None:
    """Serialize PRD confirmation body update under a stable sidecar lock with CAS + fsync."""
    lock_path = target.resolve().parent / ".lock"
    with drawing_archive.sidecar_lock(lock_path):
        try:
            current = target.read_bytes()
        except OSError as exc:
            raise LedgerError(f"PRD 正文不可读，拒绝覆盖：{exc}", code="E_HEAD_MISMATCH") from exc
        if current != expected_raw:
            raise LedgerError("签署期间 PRD 原文已漂移；拒绝覆盖", code="E_HEAD_MISMATCH")
        drawing_archive.atomic_replace(target, new_bytes)


def verify_snapshot_artifact(
    root: str | Path,
    prd_id: str,
    revision: int,
    expected_prd_hash: str,
    expected_digest: str,
    *,
    event_payload: Mapping[str, Any] | None = None,
    sha_out: dict[str, str] | None = None,
) -> tuple[bool, str]:
    """Verify immutable PRD rev snapshot: canonical bytes + prd_hash/digest + first-registration signature."""
    path = Path(root) / "prd" / f"{prd_id}.rev{revision}.json"
    try:
        info = path.lstat()
    except OSError:
        return False, f"PRD 不可变快照缺失：{path.name}"
    if info.st_size > drawing_archive.MAX_SNAPSHOT_BYTES or not path.is_file() or path.is_symlink():
        return False, f"PRD 不可变快照无效：{path.name}"
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return False, f"PRD 不可变快照损坏（{path.name}）：{exc}"
    machine = data.get("machine") if isinstance(data, dict) else None
    if (
        not isinstance(data, dict)
        or data.get("schema") != ARTIFACT_SCHEMA
        or data.get("prd_id") != prd_id
        or data.get("revision") != revision
        or data.get("prd_hash") != expected_prd_hash
        or data.get("digest") != expected_digest
        or not isinstance(machine, dict)
        or prd_hash(machine) != expected_prd_hash
        or prd_digest(machine.get("requirements", []), machine.get("acceptance", [])) != expected_digest
    ):
        return False, f"PRD 不可变快照内容与已注册事件不符：{path.name}"
    if raw != artifact_bytes(machine, expected_prd_hash, expected_digest):
        return False, f"PRD 不可变快照字节形态非规范 canonical：{path.name}"
    has_ev_sig = event_payload is not None and any(k in event_payload for k in ("confirmed_by", "confirmed_at", "authorization"))
    if "confirmation" in machine or has_ev_sig:
        conf_findings: list[dict[str, str]] = []
        if isinstance(machine.get("confirmation"), dict):
            prd_schema._check_confirmation(machine["confirmation"], "/confirmation", conf_findings)
        prd_checks.check_consistency(machine, conf_findings)
        if conf_findings:
            primary = next((item for item in conf_findings if item.get("code") == "E_CONFIRMATION_STALE"), conf_findings[0])
            return False, f"{primary['code']}: {primary['message']}：{path.name}"
    if has_ev_sig:
        conf = machine.get("confirmation")
        if not isinstance(conf, dict):
            return False, f"PRD 不可变快照缺少 confirmation：{path.name}"
        for ev_k, conf_k in (("confirmed_by", "by"), ("confirmed_at", "at")):
            if ev_k in event_payload and conf.get(conf_k) != event_payload.get(ev_k):
                return False, f"PRD 不可变快照 {ev_k} 与首注册事件不符：{path.name}"
        if conf.get("authorization") != event_payload.get("authorization") or conf.get("digest") != expected_digest:
            return False, f"PRD 不可变快照签字授权或摘要与首注册事件不符：{path.name}"
    if sha_out is not None:
        sha_out["sha256"] = sha256_hex(raw)
    return True, ""


def _prd_truth_rows(events: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], Endpoint]:
    entries: list[dict[str, Any]] = []
    seen: dict[tuple[str, int], dict[str, Any]] = {}
    last_ep = Endpoint(0, None)
    for ev in events:
        if not isinstance(ev, Mapping) or ev.get("type") != "prd.registered":
            continue
        payload = ev.get("payload")
        if not isinstance(payload, Mapping):
            continue
        pid, rev = payload.get("prd_id"), payload.get("revision")
        phash, dig = payload.get("prd_hash"), payload.get("digest")
        if not isinstance(pid, str) or type(rev) is not int or not isinstance(phash, str) or not isinstance(dig, str):
            continue
        if type(ev.get("seq")) is int and isinstance(ev.get("hash"), str):
            last_ep = Endpoint(ev["seq"], ev["hash"])
        key = (pid, rev)
        if key in seen:
            if seen[key]["prd_hash"] != phash or seen[key]["digest"] != dig:
                raise LedgerError(f"{pid} rev{rev} 存在冲突的 prd.registered 事件", code="E_HEAD_MISMATCH")
            continue
        entry = {"prd_id": pid, "revision": rev, "prd_hash": phash, "digest": dig, "at": ev["at"]}
        seen[key] = entry
        entries.append(entry)
    return entries, last_ep


def _read_existing_prd_entries(base: Path) -> tuple[str, list[dict[str, Any]], str]:
    reg_path = base / REGISTRY_PATH
    if not os.path.lexists(reg_path):
        return "missing", [], ""
    try:
        projection_publication.reject_unsafe_file(reg_path)
        doc = json.loads(reg_path.read_bytes().decode("utf-8"))
    except (LedgerError, OSError, UnicodeDecodeError, ValueError) as exc:
        return "corrupt", [], f"prd/REGISTRY.json 损坏：{exc}"
    if not isinstance(doc, dict) or doc.get("schema") != REGISTRY_SCHEMA or not isinstance(doc.get("entries"), list):
        return "corrupt", [], "prd/REGISTRY.json 结构非法"
    return "ok", doc["entries"], ""


def _bootstrap_prd_endpoint(base: Path, physical: Sequence[Mapping[str, Any]]) -> BootstrapResult:
    state, existing, err = _read_existing_prd_entries(base)
    if state != "ok":
        return BootstrapResult(state, detail=err)
    truth, last_ep = _prd_truth_rows(physical)
    status, detail = projection_publication.check_existing_rows(
        existing, truth, key_fn=lambda r: (r.get("prd_id"), r.get("revision")), label="prd/REGISTRY.json",
    )
    if status == "exact":
        return BootstrapResult("unique", last_ep)
    if status == "subset":
        return BootstrapResult("ambiguous", detail=detail)
    return BootstrapResult("orphan_or_conflict", detail=detail)


def rebuild_registry_from_events(
    root: str | Path,
    visible_events: Sequence[Mapping[str, Any]],
    *,
    target_id: str,
    target_rev: int,
    min_cutoff: datetime | None = None,
    read_clock: Callable[[], datetime] | None = None,
    read_verified_ledger: Callable[[Path], list[dict[str, Any]]] | None = None,
) -> Path:
    """Phase C deterministic rebuild of prd/REGISTRY.json via persistent publication record."""
    base = Path(root)
    reader = read_verified_ledger or (lambda b: ledger_store._LedgerHead.verified_events(ledger_store.Ledger(b)))
    with projection_lock.sidecar_lock(base / "prd" / ".lock"):
        plan = projection_publication.prepare_plan(
            base, "prd", visible_events, min_cutoff=min_cutoff, read_clock=read_clock,
            read_verified_ledger=reader, bootstrap_fn=_bootstrap_prd_endpoint,
        )
        entries, _ = _prd_truth_rows(plan.selected)
        target_payload = next(
            (ev["payload"] for ev in plan.selected
             if ev.get("type") == "prd.registered" and isinstance(ev.get("payload"), Mapping)
             and ev["payload"].get("prd_id") == target_id and ev["payload"].get("revision") == target_rev),
            None,
        )
        if target_payload is None:
            raise LedgerError(f"可见账本缺少 {target_id} rev{target_rev} 的 prd.registered", code="E_HEAD_MISMATCH")
        target_sha: dict[str, str] = {}
        ok, reason = verify_snapshot_artifact(
            base, target_id, target_rev, target_payload["prd_hash"], target_payload["digest"],
            event_payload=target_payload, sha_out=target_sha,
        )
        if not ok:
            raise LedgerError(reason, code="E_HEAD_MISMATCH")
        if plan.has_trusted_record:
            ex_state, ex_rows, _ = _read_existing_prd_entries(base)
            if ex_state == "ok":
                row_status, row_detail = projection_publication.check_existing_rows(
                    ex_rows, entries, key_fn=lambda r: (r.get("prd_id"), r.get("revision")), label="prd/REGISTRY.json",
                )
                if row_status == "orphan_or_conflict":
                    raise LedgerError(row_detail, code="E_HEAD_MISMATCH")
        snap_path = base / "prd" / f"{target_id}.rev{target_rev}.json"
        snapshots: list[tuple[str, str]] = []
        for row in entries:
            r_id, r_rev = row["prd_id"], row["revision"]
            rel = f"prd/{r_id}.rev{r_rev}.json"
            if r_id == target_id and r_rev == target_rev:
                snapshots.append((rel, target_sha["sha256"]))
                continue
            row_sha: dict[str, str] = {}
            ok_r, reason_r = verify_snapshot_artifact(
                base, r_id, r_rev, row["prd_hash"], row["digest"], event_payload=None, sha_out=row_sha,
            )
            if not ok_r:
                raise LedgerError(reason_r, code="E_HEAD_MISMATCH")
            snapshots.append((rel, row_sha["sha256"]))
        data = canonical_bytes({"schema": REGISTRY_SCHEMA, "entries": entries}) + b"\n"
        def _old_prd_targets(rec: dict[str, Any]) -> dict[str, str]:
            old_entries, _ = _prd_truth_rows(plan.physical[:rec["endpoint"]["seq"]])
            old_bytes = canonical_bytes({"schema": REGISTRY_SCHEMA, "entries": old_entries}) + b"\n"
            return {REGISTRY_PATH.as_posix(): sha256_hex(old_bytes)}
        projection_publication.commit_publication(
            base, plan, [(REGISTRY_PATH.as_posix(), data)], snapshots,
            verify_existing_targets=_old_prd_targets,
        )
        return snap_path
